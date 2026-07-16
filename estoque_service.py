from models import EstoqueSetor

def get_estoque_atual(setor_id):
    """Retorna dicionário {produto_id: quantidade} para um setor."""
    registros = EstoqueSetor.select().where(EstoqueSetor.setor == setor_id)
    return {r.produto_id: r.quantidade for r in registros}