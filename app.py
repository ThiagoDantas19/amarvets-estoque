import os
import secrets
from flask import Flask
from flask_login import LoginManager
from database import db, init_db, resolve_db_path
from models import (
    Usuario, Produto, Inventario, InventarioItem, Setor,
    UsuarioSetor, EstoqueSetor, Importacao, Configuracao
)

login_manager = LoginManager()


def _load_secret_key(app):
    """Usa SECRET_KEY do ambiente ou gera/persiste uma chave local.

    A chave persistida evita logout de todos os usuários a cada reinício.
    """
    env_key = os.environ.get('SECRET_KEY')
    if env_key:
        return env_key

    key_path = os.path.join(app.instance_path, 'secret_key')
    try:
        os.makedirs(app.instance_path, exist_ok=True)
        if os.path.exists(key_path):
            with open(key_path, 'r', encoding='utf-8') as f:
                key = f.read().strip()
            if key:
                return key

        key = secrets.token_hex(32)
        with open(key_path, 'w', encoding='utf-8') as f:
            f.write(key)
        return key
    except OSError:
        app.logger.warning(
            'SECRET_KEY não definida e não foi possível persistir a chave local. '
            'Usando uma chave temporária; as sessões serão encerradas ao reiniciar.'
        )
        return secrets.token_hex(32)


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = _load_secret_key(app)
    init_db(resolve_db_path(), pragmas={
        'foreign_keys': 1,
        'journal_mode': 'wal',
    })
    
    @app.before_request
    def before_request():
        db.connect()
    @app.after_request
    def after_request(response):
        if not db.is_closed():
            db.close()
        return response
    
    with app.app_context():
        db.create_tables([
            Usuario, Setor, UsuarioSetor, Produto, EstoqueSetor,
            Inventario, InventarioItem, Importacao, Configuracao
        ], safe=True)

    @app.context_processor
    def inject_empresa_config():
        try:
            return {'empresa_config': Configuracao.get_or_none()}
        except Exception:
            return {'empresa_config': None}
    
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Faça login para acessar.'
    login_manager.login_message_category = 'warning'
    
    @login_manager.user_loader
    def load_user(user_id):
        return Usuario.get_or_none(Usuario.id == int(user_id))
    
    from blueprints.auth import auth_bp
    from blueprints.dashboard import dashboard_bp
    from blueprints.admin import admin_bp
    from blueprints.contagem import contagem_bp
    from blueprints.relatorios import relatorios_bp
    from blueprints.configuracoes import configuracoes_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(contagem_bp)
    app.register_blueprint(relatorios_bp)
    app.register_blueprint(configuracoes_bp)
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)