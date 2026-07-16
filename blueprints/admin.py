from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import Usuario, Produto, Inventario, InventarioItem, Setor, UsuarioSetor, EstoqueSetor, Importacao
from database import db
from datetime import datetime
from werkzeug.security import generate_password_hash
from functools import wraps
from estoque_service import get_estoque_atual
import openpyxl

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.perfil != 'admin':
            flash('Acesso restrito a administradores.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated


# --- Usuários ---

@admin_bp.route('/usuarios')
@admin_required
def listar_usuarios():
    usuarios = Usuario.select().order_by(Usuario.nome)
    return render_template('admin/listar_usuarios.html', usuarios=usuarios)

@admin_bp.route('/usuarios/novo', methods=['GET', 'POST'])
@admin_required
def criar_usuario():
    setores = Setor.select().order_by(Setor.nome)
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        perfil = request.form['perfil']
        senha = request.form['senha']
        setores_ids = request.form.getlist('setores')  # lista de IDs
        if not nome or not senha:
            flash('Nome e senha são obrigatórios.', 'danger')
            return render_template('admin/form_usuario.html', usuario=None, setores=setores, setores_selecionados=setores_ids)
        if Usuario.select().where(Usuario.nome == nome).exists():
            flash('Nome já existe.', 'danger')
            return render_template('admin/form_usuario.html', usuario=None, setores=setores, setores_selecionados=setores_ids)
        with db.atomic():
            usuario = Usuario.create(
                nome=nome,
                perfil=perfil,
                senha_hash=generate_password_hash(senha),
                ativo=True
            )
            for setor_id in setores_ids:
                setor = Setor.get_or_none(Setor.id == int(setor_id))
                if setor:
                    UsuarioSetor.create(usuario=usuario, setor=setor)
        flash(f'Usuário "{nome}" criado.', 'success')
        return redirect(url_for('admin.listar_usuarios'))
    return render_template('admin/form_usuario.html', usuario=None, setores=setores, setores_selecionados=[])

@admin_bp.route('/usuarios/<int:user_id>/editar', methods=['GET', 'POST'])
@admin_required
def editar_usuario(user_id):
    usuario = Usuario.get_or_none(Usuario.id == user_id)
    if not usuario:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('admin.listar_usuarios'))
    setores = Setor.select().order_by(Setor.nome)
    # IDs dos setores atuais do usuário
    setores_selecionados = [str(us_setor.setor_id) for us_setor in usuario.setores_associados]
    
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        perfil = request.form['perfil']
        senha = request.form.get('senha', '')
        novos_setores_ids = request.form.getlist('setores')
        if Usuario.select().where(Usuario.nome == nome, Usuario.id != user_id).exists():
            flash('Nome já existe.', 'danger')
            return render_template('admin/form_usuario.html', usuario=usuario, setores=setores, setores_selecionados=novos_setores_ids)
        with db.atomic():
            usuario.nome = nome
            usuario.perfil = perfil
            if senha:
                usuario.senha_hash = generate_password_hash(senha)
            usuario.save()
            # Atualizar associações de setores: remover todas e recriar
            UsuarioSetor.delete().where(UsuarioSetor.usuario == usuario).execute()
            for setor_id in novos_setores_ids:
                setor = Setor.get_or_none(Setor.id == int(setor_id))
                if setor:
                    UsuarioSetor.create(usuario=usuario, setor=setor)
        flash(f'Usuário "{nome}" atualizado.', 'success')
        return redirect(url_for('admin.listar_usuarios'))
    return render_template('admin/form_usuario.html', usuario=usuario, setores=setores, setores_selecionados=setores_selecionados)

@admin_bp.route('/usuarios/<int:user_id>/toggle', methods=['POST'])
@admin_required
def toggle_usuario(user_id):
    usuario = Usuario.get_or_none(Usuario.id == user_id)
    if not usuario or usuario.id == current_user.id:
        flash('Operação inválida.', 'danger')
        return redirect(url_for('admin.listar_usuarios'))
    usuario.ativo = not usuario.ativo
    usuario.save()
    flash(f'Usuário "{usuario.nome}" {"ativado" if usuario.ativo else "desativado"}.', 'success')
    return redirect(url_for('admin.listar_usuarios'))



# --- Inventários ---


@admin_bp.route('/inventarios')
@admin_required
def listar_inventarios():
    status = request.args.get('status', '')
    setor_id = request.args.get('setor_id', '')

    query = Inventario.select().order_by(Inventario.data_inicio.desc())
    if status:
        query = query.where(Inventario.status == status)
    if setor_id:
        query = query.where(Inventario.setor == int(setor_id))

    inventarios = query
    setores = Setor.select().order_by(Setor.nome)

    # Calcular progresso para cada inventário
    inventarios_com_progresso = []
    for inv in inventarios:
        total = InventarioItem.select().where(InventarioItem.inventario == inv).count()
        contados = (InventarioItem
                    .select()
                    .where(InventarioItem.inventario == inv, InventarioItem.qtd_contada.is_null(False))
                    .count())
        pct = round((contados / total * 100) if total > 0 else 0, 1)
        inventarios_com_progresso.append({
            'inventario': inv,
            'porcentagem': pct,
            'total_itens': total,
            'contados': contados
        })

    return render_template('admin/listar_inventarios.html',
                           inventarios=inventarios_com_progresso,
                           setores=setores,
                           filtro_status=status,
                           filtro_setor_id=setor_id)

@admin_bp.route('/inventarios/novo', methods=['GET', 'POST'])
@admin_required
def criar_inventario():
    setores = Setor.select().order_by(Setor.nome)
    # Mês atual como sugestão
    hoje = datetime.now()
    mes_atual = hoje.strftime('%Y-%m')

    if request.method == 'POST':
        setor_id = request.form.get('setor_id')
        mes_ano = request.form.get('mes_ano', '').strip()

        if not setor_id:
            flash('Selecione um setor.', 'danger')
            return render_template('admin/form_inventario.html', setores=setores, mes_atual=mes_atual)
        setor = Setor.get_or_none(Setor.id == int(setor_id))
        if not setor:
            flash('Setor inválido.', 'danger')
            return render_template('admin/form_inventario.html', setores=setores, mes_atual=mes_atual)

        # Valida o formato do mês/ano
        try:
            datetime.strptime(mes_ano, '%Y-%m')
        except ValueError:
            flash('Formato de mês/ano inválido. Use AAAA-MM.', 'danger')
            return render_template('admin/form_inventario.html', setores=setores, mes_atual=mes_atual)

        # Gera a referência padronizada
        referencia = f"{setor.nome} - {mes_ano}"

        if Inventario.select().where(Inventario.referencia == referencia).exists():
            flash(f'Já existe um inventário com a referência "{referencia}".', 'danger')
            return render_template('admin/form_inventario.html', setores=setores, mes_atual=mes_atual)

        # Verifica se há estoque para este setor
        tem_estoque = EstoqueSetor.select().where(EstoqueSetor.setor == setor).exists()
        if not tem_estoque:
            flash(f'Não há estoque importado para o setor "{setor.nome}". Importe uma planilha antes de criar o inventário.', 'danger')
            return render_template('admin/form_inventario.html', setores=setores, mes_atual=mes_atual)

        with db.atomic():
            inv = Inventario.create(
                referencia=referencia,
                criado_por=current_user.id,
                setor=setor,
                status='aberto'
            )

            produtos_com_estoque = (Produto
                                    .select()
                                    .join(EstoqueSetor)
                                    .where(EstoqueSetor.setor == setor,
                                           Produto.status == 'ativo')
                                    .distinct())
            for produto in produtos_com_estoque:
                estoque_item = EstoqueSetor.get(
                    EstoqueSetor.produto == produto,
                    EstoqueSetor.setor == setor
                )
                InventarioItem.create(
                    inventario=inv,
                    produto=produto,
                    qtd_sistema=estoque_item.quantidade
                )

        flash(f'Inventário "{referencia}" criado com sucesso.', 'success')
        return redirect(url_for('admin.listar_inventarios'))

    return render_template('admin/form_inventario.html', setores=setores, mes_atual=mes_atual)


@admin_bp.route('/inventarios/<int:inv_id>/abrir', methods=['POST'])
@admin_required
def abrir_inventario(inv_id):
    inv = Inventario.get_or_none(Inventario.id == inv_id)
    if inv and inv.status == 'aberto':
        inv.status = 'em andamento'
        inv.save()
        flash('Inventário aberto para contagem.', 'success')
    return redirect(url_for('admin.listar_inventarios'))

@admin_bp.route('/inventarios/<int:inv_id>/fechar', methods=['POST'])
@admin_required
def fechar_inventario(inv_id):
    inv = Inventario.get_or_none(Inventario.id == inv_id)
    if inv and inv.status == 'em andamento':
        inv.status = 'fechado'
        inv.data_fechamento = datetime.now()
        inv.save()
        flash('Inventário fechado.', 'success')
    return redirect(url_for('admin.listar_inventarios'))

@admin_bp.route('/inventarios/<int:inv_id>/itens')
@admin_required
def ver_itens(inv_id):
    inv = Inventario.get_or_none(Inventario.id == inv_id)
    if not inv:
        flash('Inventário não encontrado.', 'danger')
        return redirect(url_for('admin.listar_inventarios'))

    busca = request.args.get('busca', '').strip()
    status_contagem = request.args.get('status_contagem', 'todos')

    # Query base dos itens (sem filtro ainda, para cálculos)
    itens_query = (InventarioItem
                   .select()
                   .join(Produto)
                   .where(InventarioItem.inventario == inv)
                   .order_by(Produto.nome))

    # Aplica filtros para exibição
    itens_filtrados = itens_query.clone()  # copia para não afetar consulta original
    if busca:
        itens_filtrados = itens_filtrados.where(
            (Produto.nome.contains(busca)) | (Produto.codigo_externo.contains(busca))
        )
    if status_contagem == 'contados':
        itens_filtrados = itens_filtrados.where(InventarioItem.qtd_contada.is_null(False))
    elif status_contagem == 'nao_contados':
        itens_filtrados = itens_filtrados.where(InventarioItem.qtd_contada.is_null())

    # --- Cálculos para os cards e gráficos (usando TODOS os itens, sem filtro) ---
    total_itens = itens_query.count()
    itens_contados = itens_query.where(InventarioItem.qtd_contada.is_null(False)).count()
    itens_nao_contados = total_itens - itens_contados

    total_sobra = 0.0
    total_falta = 0.0
    valor_sobra = 0.0
    valor_falta = 0.0

    for item in itens_query:
        if item.qtd_contada is not None:
            diff = item.qtd_contada - item.qtd_sistema
            if diff > 0:
                total_sobra += diff
                if item.produto.valor_custo is not None:
                    valor_sobra += item.produto.valor_custo * diff
            elif diff < 0:
                total_falta += abs(diff)
                if item.produto.valor_custo is not None:
                    valor_falta += item.produto.valor_custo * abs(diff)

    # Dados para gráficos
    labels_pizza = ['Contados', 'Não Contados']
    data_pizza = [itens_contados, itens_nao_contados]
    labels_barras = ['Sobra', 'Falta']
    data_barras = [round(total_sobra, 2), round(total_falta, 2)]

    return render_template('admin/itens_inventario.html',
                           inventario=inv,
                           itens=itens_filtrados,
                           busca=busca,
                           status_contagem=status_contagem,
                           total_itens=total_itens,
                           itens_contados=itens_contados,
                           itens_nao_contados=itens_nao_contados,
                           total_sobra=round(total_sobra, 2),
                           total_falta=round(total_falta, 2),
                           valor_sobra=round(valor_sobra, 2),
                           valor_falta=round(valor_falta, 2),
                           labels_pizza=labels_pizza,
                           data_pizza=data_pizza,
                           labels_barras=labels_barras,
                           data_barras=data_barras)


@admin_bp.route('/importar', methods=['GET', 'POST'])
@admin_required
def importar_excel():
    setores = Setor.select().order_by(Setor.nome)
    if request.method == 'POST':
        setor_id = request.form.get('setor_id')
        file = request.files.get('arquivo')
        
        if not setor_id:
            flash('Selecione um setor para importação.', 'danger')
            return render_template('admin/importar.html', setores=setores)
        setor = Setor.get_or_none(Setor.id == int(setor_id))
        if not setor:
            flash('Setor inválido.', 'danger')
            return render_template('admin/importar.html', setores=setores)
        if not file or not file.filename.endswith(('.xlsx', '.xls')):
            flash('Envie um arquivo Excel válido (.xlsx).', 'danger')
            return render_template('admin/importar.html', setores=setores)

        try:
            wb = openpyxl.load_workbook(file)
            ws = wb.active
        except Exception as e:
            flash(f'Erro ao abrir o arquivo: {e}', 'danger')
            return render_template('admin/importar.html', setores=setores)

        rows = list(ws.iter_rows(min_row=2, values_only=True))
        novos = 0
        inativos = 0
        total = 0

        with db.atomic():
            for row in rows:
                if not row[2]:  # id_produto (coluna C)
                    continue

                codigo = str(row[2]).strip()
                nome = str(row[3]).strip() if row[3] else ''
                categoria = str(row[8]).strip() if len(row) > 8 and row[8] else None
                unidade = str(row[10]).strip() if len(row) > 10 and row[10] else 'UN'  # sigla_estoque (K)
                # Novos campos
                unidade_consumo = str(row[11]).strip() if len(row) > 11 and row[11] else None  # sigla_consumo (L)
                situacao = str(row[5]).strip() if len(row) > 5 and row[5] else ''
                status = 'ativo' if situacao.upper() == 'AP' else 'pendente'

                # Valor de custo (coluna R, índice 17)
                valor_custo = None
                if len(row) > 17 and row[17] is not None:
                    try:
                        valor_custo = float(row[17])
                    except (ValueError, TypeError):
                        valor_custo = None

                # Quantidade do depósito atual (coluna AA, índice 26)
                qtd = 0.0
                if len(row) > 26 and row[26] is not None:
                    try:
                        qtd = float(row[26])
                    except (ValueError, TypeError):
                        qtd = 0.0

                # Criar ou atualizar produto
                produto, created = Produto.get_or_create(
                    codigo_externo=codigo,
                    defaults={
                        'nome': nome,
                        'categoria': categoria,
                        'unidade': unidade,
                        'unidade_consumo': unidade_consumo,
                        'valor_custo': valor_custo,
                        'status': status
                    }
                )
                if not created:
                    # Verifica se algo mudou e atualiza
                    if (produto.nome != nome or produto.categoria != categoria or
                        produto.unidade != unidade or produto.unidade_consumo != unidade_consumo or
                        produto.valor_custo != valor_custo):
                        produto.nome = nome
                        produto.categoria = categoria
                        produto.unidade = unidade
                        produto.unidade_consumo = unidade_consumo
                        produto.valor_custo = valor_custo
                        produto.save()
                    # Reativa se estava inativo e agora está ativo
                    if produto.status != 'ativo' and status == 'ativo':
                        produto.status = 'ativo'
                        produto.save()
                        inativos += 1
                    elif produto.status != status:
                        produto.status = status
                        produto.save()
                else:
                    novos += 1

                # Atualiza/cria estoque no setor escolhido
                estoque, _ = EstoqueSetor.get_or_create(
                    produto=produto,
                    setor=setor,
                    defaults={'quantidade': qtd}
                )
                if estoque.quantidade != qtd:
                    estoque.quantidade = qtd
                    estoque.save()

                total += 1

            Importacao.create(
                nome_arquivo=file.filename,
                total_linhas=total,
                novos=novos,
                inativos=inativos,
                removidos=0,
                importado_por=current_user.id
            )
            
            # Atualiza data da última importação do setor
            setor.ultima_importacao = datetime.now()
            setor.save()

        flash(f'Importação para o setor "{setor.nome}" concluída: {total} produtos processados, {novos} novos.', 'success')
        return redirect(url_for('admin.listar_produtos'))

    return render_template('admin/importar.html', setores=setores)

# --- Produtos ---

@admin_bp.route('/produtos')
@admin_required
def listar_produtos():
    setor_id = request.args.get('setor_id')
    status = request.args.get('status')
    busca = request.args.get('busca', '').strip()
    categoria = request.args.get('categoria')
    unidade = request.args.get('unidade')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)   # padrão 50

    query = Produto.select()

    if setor_id:
        query = (query
                 .join(EstoqueSetor, on=(Produto.id == EstoqueSetor.produto_id))
                 .where(EstoqueSetor.setor == int(setor_id))
                 .distinct())
    if status:
        query = query.where(Produto.status == status)
    if busca:
        query = query.where(
            (Produto.nome.contains(busca)) | (Produto.codigo_externo.contains(busca))
        )
    if categoria:
        query = query.where(Produto.categoria == categoria)
    if unidade:
        query = query.where(Produto.unidade == unidade)

    total_produtos = query.count()
    produtos = query.order_by(Produto.nome).paginate(page, per_page)

    setores = Setor.select().order_by(Setor.nome)
    categorias = Produto.select(Produto.categoria).distinct().order_by(Produto.categoria)
    unidades = Produto.select(Produto.unidade).distinct().order_by(Produto.unidade)

    return render_template(
        'admin/listar_produtos.html',
        produtos=produtos,
        setores=setores,
        categorias=categorias,
        unidades=unidades,
        filtros=request.args,
        page=page,
        per_page=per_page,
        total=total_produtos
    )



# --- Setores ---
@admin_bp.route('/setores')
@admin_required
def listar_setores():
    setores = Setor.select().order_by(Setor.nome)
    return render_template('admin/listar_setores.html', setores=setores)

@admin_bp.route('/setores/novo', methods=['GET', 'POST'])
@admin_required
def criar_setor():
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        if not nome:
            flash('Nome do setor é obrigatório.', 'danger')
            return render_template('admin/form_setor.html', setor=None)
        if Setor.select().where(Setor.nome == nome).exists():
            flash('Já existe um setor com esse nome.', 'danger')
            return render_template('admin/form_setor.html', setor=None)
        Setor.create(nome=nome)
        flash(f'Setor "{nome}" criado.', 'success')
        return redirect(url_for('admin.listar_setores'))
    return render_template('admin/form_setor.html', setor=None)

@admin_bp.route('/setores/<int:setor_id>/editar', methods=['GET', 'POST'])
@admin_required
def editar_setor(setor_id):
    setor = Setor.get_or_none(Setor.id == setor_id)
    if not setor:
        flash('Setor não encontrado.', 'danger')
        return redirect(url_for('admin.listar_setores'))
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        if not nome:
            flash('Nome é obrigatório.', 'danger')
            return render_template('admin/form_setor.html', setor=setor)
        if Setor.select().where(Setor.nome == nome, Setor.id != setor_id).exists():
            flash('Nome já existe.', 'danger')
            return render_template('admin/form_setor.html', setor=setor)
        setor.nome = nome
        setor.save()
        flash('Setor atualizado.', 'success')
        return redirect(url_for('admin.listar_setores'))
    return render_template('admin/form_setor.html', setor=setor)

@admin_bp.route('/setores/<int:setor_id>/excluir', methods=['POST'])
@admin_required
def excluir_setor(setor_id):
    setor = Setor.get_or_none(Setor.id == setor_id)
    if not setor:
        flash('Setor não encontrado.', 'danger')
        return redirect(url_for('admin.listar_setores'))
    # Verificar dependências
    if EstoqueSetor.select().where(EstoqueSetor.setor == setor).exists() or \
       Inventario.select().where(Inventario.setor == setor).exists():
        flash('Setor possui estoque ou inventários vinculados e não pode ser excluído.', 'danger')
        return redirect(url_for('admin.listar_setores'))
    setor.delete_instance()
    flash(f'Setor "{setor.nome}" excluído.', 'success')
    return redirect(url_for('admin.listar_setores'))

#rota logs

@admin_bp.route('/importacoes')
@admin_required
def listar_importacoes():
    importacoes = Importacao.select().order_by(Importacao.importado_em.desc())
    return render_template('admin/listar_importacoes.html', importacoes=importacoes)