import datetime
from peewee import (
    CharField, TextField, DateTimeField, BooleanField,
    FloatField, ForeignKeyField, Check, IntegerField, BlobField
)
from database import BaseModel

class Usuario(BaseModel):
    nome = CharField(max_length=100, unique=True)
    senha_hash = CharField(max_length=255)
    perfil = CharField(max_length=20, constraints=[
        Check("perfil IN ('admin', 'operador', 'visualizador')")
    ])
    ativo = BooleanField(default=True)
    criado_em = DateTimeField(default=datetime.datetime.now)
    ultimo_acesso = DateTimeField(null=True)

    def is_authenticated(self):
        return True
    def is_active(self):
        return self.ativo
    def is_anonymous(self):
        return False
    def get_id(self):
        return str(self.id)

    class Meta:
        table_name = 'usuarios'

class Setor(BaseModel):
    nome = CharField(max_length=100, unique=True)
    criado_em = DateTimeField(default=datetime.datetime.now)
    ultima_importacao = DateTimeField(null=True)

    class Meta:
        table_name = 'setores'

class UsuarioSetor(BaseModel):
    usuario = ForeignKeyField(Usuario, backref='setores_associados', on_delete='CASCADE')
    setor = ForeignKeyField(Setor, backref='usuarios_associados', on_delete='CASCADE')

    class Meta:
        table_name = 'usuario_setor'
        indexes = (
            (('usuario', 'setor'), True),  # unique together
        )

class Produto(BaseModel):
    codigo_externo = CharField(max_length=50, unique=True)
    nome = CharField(max_length=200)
    categoria = CharField(max_length=100, null=True)
    unidade = CharField(max_length=10, default='UN')
    unidade_consumo = CharField(max_length=10, null=True)       
    valor_custo = FloatField(null=True, default=None)           
    status = CharField(max_length=20, default='pendente', constraints=[
        Check("status IN ('ativo', 'pendente', 'inativo')")
    ])
    criado_em = DateTimeField(default=datetime.datetime.now)

    class Meta:
        table_name = 'produtos'

class EstoqueSetor(BaseModel):
    produto = ForeignKeyField(Produto, backref='estoques_setor', on_delete='CASCADE')
    setor = ForeignKeyField(Setor, backref='estoques', on_delete='CASCADE')
    quantidade = FloatField(default=0.0)
    atualizado_em = DateTimeField(default=datetime.datetime.now)

    class Meta:
        table_name = 'estoque_setor'
        indexes = (
            (('produto', 'setor'), True),
        )

class Inventario(BaseModel):
    referencia = CharField(max_length=20, unique=True)  # ex: '2025-06'
    data_inicio = DateTimeField(default=datetime.datetime.now)
    data_fechamento = DateTimeField(null=True)
    status = CharField(max_length=20, default='aberta', constraints=[
        Check("status IN ('aberto', 'em andamento', 'fechado')")
    ])
    setor = ForeignKeyField(Setor, backref='inventarios', on_delete='RESTRICT')
    criado_por = ForeignKeyField(Usuario, backref='inventarios_criados', on_delete='RESTRICT')

    class Meta:
        table_name = 'inventarios'

class InventarioItem(BaseModel):
    inventario = ForeignKeyField(Inventario, backref='itens', on_delete='CASCADE')
    produto = ForeignKeyField(Produto, backref='itens_inventariados', on_delete='RESTRICT')
    qtd_sistema = FloatField(default=0.0)
    qtd_contada = FloatField(null=True, default=None)
    qtd_contada2 = FloatField(null=True, default=None)
    divergencia = FloatField(null=True)
    observacao = TextField(null=True)
    lancado_por = ForeignKeyField(Usuario, backref='lancamentos', on_delete='RESTRICT', null=True)

    class Meta:
        table_name = 'inventario_itens'
        indexes = (
            (('inventario', 'produto'), True),
        )

class Importacao(BaseModel):
    nome_arquivo = CharField(max_length=255)
    importado_em = DateTimeField(default=datetime.datetime.now)
    total_linhas = IntegerField(default=0)
    novos = IntegerField(default=0)
    inativos = IntegerField(default=0)
    removidos = IntegerField(default=0)
    importado_por = ForeignKeyField(Usuario, backref='importacoes', on_delete='RESTRICT')

    class Meta:
        table_name = 'importacoes'

class Configuracao(BaseModel):
    """Configuração visual da empresa (singleton)."""

    nome_empresa = CharField(max_length=120, default='Minha Empresa')
    logo = BlobField(null=True)
    logo_mimetype = CharField(max_length=50, null=True)
    logo_nome = CharField(max_length=255, null=True)
    atualizado_em = DateTimeField(default=datetime.datetime.now)

    class Meta:
        table_name = 'configuracoes'