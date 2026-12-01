import io
from datetime import datetime
from functools import wraps

from flask import (
    Blueprint, abort, flash, redirect, render_template, request,
    send_file, url_for,
)
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from models import Configuracao

configuracoes_bp = Blueprint('configuracoes', __name__, url_prefix='/admin/configuracoes')

MAX_LOGO_BYTES = 2 * 1024 * 1024
ALLOWED_LOGO_TYPES = {
    'png': ('image/png', (b'\x89PNG\r\n\x1a\n',)),
    'jpg': ('image/jpeg', (b'\xff\xd8\xff',)),
    'jpeg': ('image/jpeg', (b'\xff\xd8\xff',)),
    'webp': ('image/webp', ()),
}


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.perfil != 'admin':
            flash('Acesso restrito a administradores.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated


def _validar_logo(arquivo):
    """Valida extensão, tamanho e assinatura binária do arquivo."""
    nome = arquivo.filename or ''
    extensao = nome.rsplit('.', 1)[-1].lower() if '.' in nome else ''
    if extensao not in ALLOWED_LOGO_TYPES:
        return None, None, 'Formato inválido. Envie uma imagem PNG, JPG ou WebP.'

    dados = arquivo.read(MAX_LOGO_BYTES + 1)
    if not dados:
        return None, None, 'O arquivo enviado está vazio.'
    if len(dados) > MAX_LOGO_BYTES:
        return None, None, 'A logo deve ter no máximo 2 MB.'

    mimetype, assinaturas = ALLOWED_LOGO_TYPES[extensao]
    if extensao == 'webp':
        if len(dados) < 12 or dados[:4] != b'RIFF' or dados[8:12] != b'WEBP':
            return None, None, 'O arquivo não é um WebP válido.'
    elif not any(dados.startswith(assinatura) for assinatura in assinaturas):
        return None, None, 'O conteúdo do arquivo não corresponde ao formato informado.'

    return dados, mimetype, None


@configuracoes_bp.route('/', methods=['GET', 'POST'])
@admin_required
def index():
    config = Configuracao.get_or_none()
    if config is None:
        config = Configuracao(nome_empresa='Minha Empresa')

    if request.method == 'POST':
        nome = request.form.get('nome_empresa', '').strip()
        if not nome:
            flash('Informe o nome da empresa.', 'danger')
            return render_template('admin/configuracoes.html', config=config)

        config.nome_empresa = nome[:120]

        if request.form.get('remover_logo') == '1':
            config.logo = None
            config.logo_mimetype = None
            config.logo_nome = None

        arquivo = request.files.get('logo')
        if arquivo and arquivo.filename:
            dados, mimetype, erro = _validar_logo(arquivo)
            if erro:
                flash(erro, 'danger')
                return render_template('admin/configuracoes.html', config=config)
            config.logo = dados
            config.logo_mimetype = mimetype
            config.logo_nome = secure_filename(arquivo.filename)[:255]

        config.atualizado_em = datetime.now()
        config.save()
        flash('Configurações da empresa atualizadas.', 'success')
        return redirect(url_for('configuracoes.index'))

    return render_template('admin/configuracoes.html', config=config)


@configuracoes_bp.route('/logo')
def logo():
    """Serve a logo publicamente para que ela apareça também no login."""
    config = Configuracao.get_or_none()
    if not config or not config.logo:
        abort(404)
    return send_file(
        io.BytesIO(config.logo),
        mimetype=config.logo_mimetype or 'image/png',
        download_name=config.logo_nome or 'logo',
        max_age=3600,
    )
