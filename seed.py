import os
import secrets

from database import db, init_db, resolve_db_path
from models import Usuario, Setor, UsuarioSetor, Configuracao
from werkzeug.security import generate_password_hash

init_db(resolve_db_path(), pragmas={'foreign_keys': 1, 'journal_mode': 'wal'})
db.connect()

# Cria tabelas (caso não existam, mas o app cria antes; aqui garantimos)
db.create_tables([Usuario, Setor, UsuarioSetor, Configuracao], safe=True)

# Cria setores se não existirem
setores_nomes = ['Administrativo', 'Farmácia', 'Laboratório', 'Recepção']
setores = {}
for nome in setores_nomes:
    setor, created = Setor.get_or_create(nome=nome)
    setores[nome] = setor
    if created:
        print(f'Setor "{nome}" criado.')

# Configuração inicial da empresa (pode ser alterada em Admin > Empresa)
Configuracao.get_or_create(id=1, defaults={'nome_empresa': 'Minha Empresa'})


def senha_de(env_var):
    """Retorna (senha, foi_gerada). Nunca usa senha padrão no código."""
    valor = os.environ.get(env_var)
    if valor:
        return valor, False
    return secrets.token_urlsafe(12), True


# Cria admin se não existir
if not Usuario.select().where(Usuario.nome == 'admin').exists():
    senha, gerada = senha_de('ADMIN_PASSWORD')
    admin = Usuario.create(
        nome='admin',
        senha_hash=generate_password_hash(senha),
        perfil='admin',
        ativo=True
    )
    # Associa admin a todos os setores
    for setor in setores.values():
        UsuarioSetor.get_or_create(usuario=admin, setor=setor)
    if gerada:
        print(f'Usuário admin criado. Senha gerada (guarde-a agora): {senha}')
    else:
        print('Usuário admin criado com a senha definida em ADMIN_PASSWORD.')

# Cria operador de exemplo (se não existir)
if not Usuario.select().where(Usuario.nome == 'operador1').exists():
    senha, gerada = senha_de('OPERATOR_PASSWORD')
    operador = Usuario.create(
        nome='operador1',
        senha_hash=generate_password_hash(senha),
        perfil='operador',
        ativo=True
    )
    # Associa operador apenas a Farmácia e Laboratório, por exemplo
    UsuarioSetor.get_or_create(usuario=operador, setor=setores['Farmácia'])
    UsuarioSetor.get_or_create(usuario=operador, setor=setores['Laboratório'])
    if gerada:
        print(f'Usuário operador1 criado. Senha gerada (guarde-a agora): {senha}')
    else:
        print('Usuário operador1 criado com a senha definida em OPERATOR_PASSWORD.')

db.close()
print('Seed concluído.')
