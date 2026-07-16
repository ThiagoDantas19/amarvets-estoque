from database import db, init_db
from models import Usuario, Setor, UsuarioSetor
from werkzeug.security import generate_password_hash

init_db('amarvets_estoque.db', pragmas={'foreign_keys': 1, 'journal_mode': 'wal'})
db.connect()

# Cria tabelas (caso não existam, mas o app cria antes; aqui garantimos)
db.create_tables([Usuario, Setor, UsuarioSetor], safe=True)

# Cria setores se não existirem
setores_nomes = ['Administrativo', 'Farmácia', 'Laboratório', 'Recepção']
setores = {}
for nome in setores_nomes:
    setor, created = Setor.get_or_create(nome=nome)
    setores[nome] = setor
    if created:
        print(f'Setor "{nome}" criado.')

# Cria admin se não existir
if not Usuario.select().where(Usuario.nome == 'admin').exists():
    admin = Usuario.create(
        nome='admin',
        senha_hash=generate_password_hash('admin123'),
        perfil='admin',
        ativo=True
    )
    # Associa admin a todos os setores
    for setor in setores.values():
        UsuarioSetor.get_or_create(usuario=admin, setor=setor)
    print('Usuário admin criado (senha: admin123) e associado a todos os setores.')

# Cria operador de exemplo (se não existir)
if not Usuario.select().where(Usuario.nome == 'operador1').exists():
    operador = Usuario.create(
        nome='operador1',
        senha_hash=generate_password_hash('operador123'),
        perfil='operador',
        ativo=True
    )
    # Associa operador apenas a Farmácia e Laboratório, por exemplo
    UsuarioSetor.get_or_create(usuario=operador, setor=setores['Farmácia'])
    UsuarioSetor.get_or_create(usuario=operador, setor=setores['Laboratório'])
    print('Usuário operador1 criado (senha: operador123) e associado a Farmácia e Laboratório.')

db.close()
print('Seed concluído.')