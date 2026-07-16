from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import Usuario, Produto, Inventario, InventarioItem, Setor, UsuarioSetor, EstoqueSetor, Importacao
from functools import wraps

contagem_bp = Blueprint('contagem', __name__, url_prefix='/contagem')

def operador_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.perfil not in ('admin', 'operador'):
            flash('Acesso não autorizado.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated

@contagem_bp.route('/iniciar')
@operador_required
def iniciar_contagem():
    setores_usuario = list(
        UsuarioSetor
        .select(UsuarioSetor.setor_id)
        .where(UsuarioSetor.usuario == current_user.id)
        .tuples()
    )
    setores_usuario = [s[0] for s in setores_usuario]

    if not setores_usuario:
        flash('Você não está associado a nenhum setor.', 'warning')
        return redirect(url_for('dashboard.index'))

    inventarios = (Inventario
                   .select()
                   .where(Inventario.status.in_(['em andamento']),
                          Inventario.setor.in_(setores_usuario))
                   .order_by(Inventario.data_inicio.desc()))

    if not inventarios.exists():
        flash('Nenhum inventário aberto nos seus setores.', 'warning')
        return redirect(url_for('dashboard.index'))

    if inventarios.count() == 1:
        inv = inventarios.first()
        return redirect(url_for('contagem.tela_contagem', inventario_id=inv.id))

    # Prepara dados com progresso para cada inventário
    inventarios_progresso = []
    for inv in inventarios:
        total = InventarioItem.select().where(InventarioItem.inventario == inv).count()
        contados = (InventarioItem
                    .select()
                    .where(InventarioItem.inventario == inv,
                           InventarioItem.qtd_contada.is_null(False))
                    .count())
        pct = round((contados / total * 100) if total > 0 else 0, 1)
        inventarios_progresso.append({
            'inventario': inv,
            'porcentagem': pct,
            'total': total,
            'contados': contados
        })

    return render_template('contagem/selecionar.html', inventarios=inventarios_progresso)

@contagem_bp.route('/<int:inventario_id>')
@operador_required
def tela_contagem(inventario_id):
    inv = Inventario.get_or_none(Inventario.id == inventario_id)
    if not inv or inv.status != 'em andamento':
        flash('Inventário indisponível para contagem.', 'warning')
        return redirect(url_for('dashboard.index'))

    if current_user.perfil != 'admin':
        setores_usuario = [us_setor.setor_id for us_setor in current_user.setores_associados]
        if inv.setor_id not in setores_usuario:
            flash('Você não tem permissão para este inventário.', 'danger')
            return redirect(url_for('contagem.iniciar_contagem'))

    busca = request.args.get('busca', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 25, type=int)
    if per_page not in [25, 30, 50]:
        per_page = 25
    status_contagem = request.args.get('status_contagem', 'todos')

    # ---- Progresso geral (antes dos filtros) ----
    total_geral = InventarioItem.select().where(InventarioItem.inventario == inv).count()
    contados_geral = (InventarioItem
                      .select()
                      .where(InventarioItem.inventario == inv,
                             InventarioItem.qtd_contada.is_null(False))
                      .count())
    pct_geral = round((contados_geral / total_geral * 100) if total_geral > 0 else 0, 1)

    # Query base
    query = (InventarioItem
             .select(InventarioItem, Produto)
             .join(Produto)
             .where(InventarioItem.inventario == inv)
             .order_by(Produto.nome))

    if busca:
        query = query.where(
            (Produto.nome.contains(busca)) | (Produto.codigo_externo.contains(busca))
        )

    if status_contagem == 'contados':
        query = query.where(InventarioItem.qtd_contada.is_null(False))
    elif status_contagem == 'nao_contados':
        query = query.where(InventarioItem.qtd_contada.is_null())

    total_itens_pagina = query.count()  # total após filtros, para paginação
    itens = query.paginate(page, per_page)

    return render_template('contagem/tela.html',
                           inventario=inv,
                           itens=itens,
                           busca=busca,
                           page=page,
                           per_page=per_page,
                           total_itens=total_itens_pagina,
                           status_contagem=status_contagem,
                           total_geral=total_geral,
                           contados_geral=contados_geral,
                           pct_geral=pct_geral)

@contagem_bp.route('/<int:item_id>/lancar', methods=['POST'])
@operador_required
def lancar_item(item_id):
    item = InventarioItem.get_or_none(InventarioItem.id == item_id)
    if not item:
        return jsonify({'success': False, 'message': 'Item não encontrado.'}), 404
    if item.inventario.status not in ('aberto', 'em andamento'):
        return jsonify({'success': False, 'message': 'Inventário não está aberto.'}), 400

    data = request.get_json()
    qtd = data.get('qtd_contada')
    qtd2 = data.get('qtd_contada2')
    obs = data.get('observacao', '')

    # Trata campos vazios como None
    if qtd is not None and qtd != '':
        try:
            qtd = float(qtd)
        except ValueError:
            return jsonify({'success': False, 'message': 'Quantidade 1 inválida.'}), 400
    else:
        qtd = None

    if qtd2 is not None and qtd2 != '':
        try:
            qtd2 = float(qtd2)
        except ValueError:
            return jsonify({'success': False, 'message': 'Quantidade 2 inválida.'}), 400
    else:
        qtd2 = None

    # Validações
    if qtd is not None and qtd < 0:
        return jsonify({'success': False, 'message': 'Quantidade 1 negativa.'}), 400
    if qtd2 is not None and qtd2 < 0:
        return jsonify({'success': False, 'message': 'Quantidade 2 negativa.'}), 400

    # Calcula divergência com base na primeira contagem (ou None se não houver)
    if qtd is not None:
        divergencia = round(qtd - item.qtd_sistema, 2)
    else:
        divergencia = None

    item.qtd_contada = qtd
    item.qtd_contada2 = qtd2
    item.divergencia = divergencia
    item.observacao = obs
    item.lancado_por = current_user.id
    item.save()

    divergente = divergencia is not None and divergencia != 0
    msg = 'Divergência detectada. Revise a contagem.' if divergente else 'Lançamento salvo.'
    return jsonify({'success': True, 'divergente': divergente, 'message': msg})

@contagem_bp.route('/<int:inventario_id>/finalizar', methods=['POST'])
@operador_required
def finalizar_contagem(inventario_id):
    flash('Contagem concluída. Aguarde o administrador fechar o inventário.', 'success')
    return redirect(url_for('dashboard.index'))