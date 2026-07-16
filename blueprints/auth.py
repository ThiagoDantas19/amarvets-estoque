from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from models import Usuario
from werkzeug.security import check_password_hash
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        senha = request.form['senha']
        user = Usuario.select().where(Usuario.nome == nome, Usuario.ativo == True).first()
        if user and check_password_hash(user.senha_hash, senha):
            login_user(user)
            user.ultimo_acesso = datetime.now()
            user.save()
            flash('Login realizado com sucesso.', 'success')
            return redirect(url_for('dashboard.index'))
        flash('Usuário ou senha inválidos.', 'danger')
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Você saiu do sistema.', 'info')
    return redirect(url_for('auth.login'))