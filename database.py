from peewee import SqliteDatabase, Model

db = SqliteDatabase(None)

def init_db(db_path, pragmas=None):
    if pragmas is None:
        pragmas = {}
    db.init(db_path, pragmas=pragmas)

class BaseModel(Model):
    class Meta:
        database = db