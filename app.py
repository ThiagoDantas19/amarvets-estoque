import os
from flask import Flask
from flask_login import LoginManager
from database import db, init_db
from models import Usuario, Produto, Inventario, InventarioItem, Setor, UsuarioSetor, EstoqueSetor, Importacao

login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'chave-temporaria-insegura')
    init_db('amarvets_estoque.db', pragmas={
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
        db.create_tables([Usuario, Setor, UsuarioSetor, Produto, EstoqueSetor, Inventario, InventarioItem, Importacao], safe=True)
    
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
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(contagem_bp)
    app.register_blueprint(relatorios_bp)
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)