from flask import Blueprint, render_template
from flask_login import login_required, current_user
from models import Inventario, InventarioItem
from peewee import fn

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@login_required
def index():
    progresso_inventarios = []
    if current_user.perfil == 'admin':
        inventarios_ativos = (Inventario
                              .select()
                              .where(Inventario.status.in_(['em andamento']))
                              .order_by(Inventario.data_inicio.desc())
                              .limit(4))
        for inv in inventarios_ativos:
            total_itens = InventarioItem.select().where(InventarioItem.inventario == inv).count()
            contados = (InventarioItem
                        .select()
                        .where(InventarioItem.inventario == inv, InventarioItem.qtd_contada.is_null(False))
                        .count())
            porcentagem = round((contados / total_itens * 100) if total_itens > 0 else 0, 1)
            progresso_inventarios.append({
                'id': inv.id,
                'referencia': inv.referencia,
                'setor': inv.setor.nome,
                'porcentagem': porcentagem,
                'total_itens': total_itens,
                'contados': contados
            })
    return render_template('dashboard/index.html', progresso_inventarios=progresso_inventarios)