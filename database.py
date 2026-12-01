import os
from peewee import SqliteDatabase, Model

DEFAULT_DB_PATH = 'inventario_estoque.db'
LEGACY_DB_PATH = 'amarvets_estoque.db'

db = SqliteDatabase(None)

def resolve_db_path():
    """Resolve o caminho do banco.

    Prioridade:
    1. variável de ambiente DATABASE_PATH;
    2. banco novo (inventario_estoque.db);
    3. banco legado, mantido apenas para não quebrar instalações existentes.

    Para migrar o arquivo legado, pare a aplicação, renomeie o arquivo e
    defina DATABASE_PATH (ou apenas use o nome novo).
    """
    configured = os.environ.get('DATABASE_PATH')
    if configured:
        return configured
    if os.path.exists(DEFAULT_DB_PATH):
        return DEFAULT_DB_PATH
    if os.path.exists(LEGACY_DB_PATH):
        return LEGACY_DB_PATH
    return DEFAULT_DB_PATH

def init_db(db_path, pragmas=None):
    if pragmas is None:
        pragmas = {}
    db.init(db_path, pragmas=pragmas)

class BaseModel(Model):
    class Meta:
        database = db