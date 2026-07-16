from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from models import Inventario, InventarioItem, Produto, Setor
from peewee import fn
import openpyxl 
from fpdf import FPDF
import io
from datetime import datetime

relatorios_bp = Blueprint('relatorios', __name__, url_prefix='/relatorios')

@relatorios_bp.route('/')
@login_required
def index():
    if current_user.perfil not in ('admin', 'visualizador'):
        flash('Acesso não autorizado.', 'danger')
        return redirect(url_for('dashboard.index'))

    
    inventarios = (Inventario
                   .select()
                   .where(Inventario.status == 'fechado')
                   .order_by(Inventario.data_inicio.asc()))  

    
    labels_datas = []
    total_itens_list = []
    divergentes_list = []
    percentuais_list = []

    for inv in inventarios:
        total = InventarioItem.select().where(InventarioItem.inventario == inv).count()
        divergentes = (InventarioItem
                       .select()
                       .where(InventarioItem.inventario == inv,
                              InventarioItem.qtd_contada.is_null(False),
                              InventarioItem.divergencia != 0)
                       .count())
        # Também podemos considerar apenas os itens contados para o percentual?
        # O percentual será sobre o total de itens, não apenas os contados.
        percentual = round((divergentes / total * 100) if total > 0 else 0, 1)

        labels_datas.append(inv.referencia)  # ex: "Farmácia - 2025-06"
        total_itens_list.append(total)
        divergentes_list.append(divergentes)
        percentuais_list.append(percentual)

    return render_template('relatorios/index.html',
                           inventarios=inventarios,
                           labels_datas=labels_datas,
                           total_itens=total_itens_list,
                           itens_divergentes=divergentes_list,
                           percentuais=percentuais_list)

@relatorios_bp.route('/<int:inventario_id>')
@login_required
def detalhe(inventario_id):
    if current_user.perfil not in ('admin', 'visualizador'):
        flash('Acesso não autorizado.', 'danger')
        return redirect(url_for('dashboard.index'))

    inv = Inventario.get_or_none(Inventario.id == inventario_id)
    if not inv or inv.status != 'fechado':
        flash('Inventário não encontrado ou não está fechado.', 'danger')
        return redirect(url_for('relatorios.index'))

    # Buscar todos os itens contados (com produto) para calcular valores
    itens = (InventarioItem
             .select()
             .join(Produto)
             .where(InventarioItem.inventario == inv)
             .order_by(Produto.nome))

    total_itens = itens.count()
    itens_contados = itens.where(InventarioItem.qtd_contada.is_null(False)).count()
    itens_nao_contados = total_itens - itens_contados

    # Calcular totais de divergência em Python
    total_sobra = 0.0
    total_falta = 0.0
    valor_sobra = 0.0
    valor_falta = 0.0

    for item in itens:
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

    total_divergencia = total_sobra - total_falta  # positivo = sobra líquida

    # Dados para gráficos
    labels_pizza = ['Contados', 'Não Contados']
    data_pizza = [itens_contados, itens_nao_contados]
    labels_barras = ['Sobra', 'Falta']
    data_barras = [round(total_sobra, 2), round(total_falta, 2)]

    return render_template('relatorios/detalhe.html',
                           inv=inv,
                           total_itens=total_itens,
                           itens_contados=itens_contados,
                           itens_nao_contados=itens_nao_contados,
                           total_divergencia=round(total_divergencia, 2),
                           total_sobra=round(total_sobra, 2),
                           total_falta=round(total_falta, 2),
                           valor_sobra=round(valor_sobra, 2),
                           valor_falta=round(valor_falta, 2),
                           labels_pizza=labels_pizza,
                           data_pizza=data_pizza,
                           labels_barras=labels_barras,
                           data_barras=data_barras)

@relatorios_bp.route('/<int:inventario_id>/itens')
@login_required
def itens_detalhe(inventario_id):
    if current_user.perfil not in ('admin', 'visualizador'):
        flash('Acesso não autorizado.', 'danger')
        return redirect(url_for('dashboard.index'))

    inv = Inventario.get_or_none(Inventario.id == inventario_id)
    if not inv:
        flash('Inventário não encontrado.', 'danger')
        return redirect(url_for('relatorios.index'))

    busca = request.args.get('busca', '').strip()
    status_contagem = request.args.get('status_contagem', 'todos')

    # Query base
    itens_query = (InventarioItem
                   .select()
                   .join(Produto)
                   .where(InventarioItem.inventario == inv)
                   .order_by(Produto.nome))

    # Filtros para exibição
    itens_filtrados = itens_query.clone()
    if busca:
        itens_filtrados = itens_filtrados.where(
            (Produto.nome.contains(busca)) | (Produto.codigo_externo.contains(busca))
        )
    if status_contagem == 'contados':
        itens_filtrados = itens_filtrados.where(InventarioItem.qtd_contada.is_null(False))
    elif status_contagem == 'nao_contados':
        itens_filtrados = itens_filtrados.where(InventarioItem.qtd_contada.is_null())

    # Cálculos para cards e gráficos (todos os itens, sem filtro)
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
                           data_barras=data_barras,
                           origem='relatorios')   # <-- indica que veio dos relatórios
    
    
#exportação de relatorios

@relatorios_bp.route('/<int:inventario_id>/exportar/excel')
@login_required
def exportar_excel(inventario_id):
    if current_user.perfil not in ('admin', 'visualizador'):
        flash('Acesso não autorizado.', 'danger')
        return redirect(url_for('dashboard.index'))

    inv = Inventario.get_or_none(Inventario.id == inventario_id)
    if not inv:
        flash('Inventário não encontrado.', 'danger')
        return redirect(url_for('relatorios.index'))

    itens = (InventarioItem
             .select()
             .join(Produto)
             .where(InventarioItem.inventario == inv)
             .order_by(Produto.nome))

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Inventario {inv.referencia}"

    headers = ['Código', 'Produto', 'Unid. Estoque', 'Unid. Consumo', 'Qtd Sistema', 
               'Contagem 1', 'Contagem 2', 'Divergência', 'Valor Custo', 'Perda/Ganho', 'Observação']
    ws.append(headers)

    for item in itens:
        diff = item.qtd_contada - item.qtd_sistema if item.qtd_contada is not None else None
        valor_div = (diff * item.produto.valor_custo) if diff is not None and item.produto.valor_custo is not None else None
        row = [
            item.produto.codigo_externo,
            item.produto.nome,
            item.produto.unidade,
            item.produto.unidade_consumo or '',
            item.qtd_sistema,
            item.qtd_contada if item.qtd_contada is not None else '',
            item.qtd_contada2 if item.qtd_contada2 is not None else '',
            diff if diff is not None else '',
            item.produto.valor_custo if item.produto.valor_custo is not None else '',
            valor_div if valor_div is not None else '',
            item.observacao or ''
        ]
        ws.append(row)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"inventario_{inv.referencia}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                     as_attachment=True, download_name=filename)


