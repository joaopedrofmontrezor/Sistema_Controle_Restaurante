"""
Sistema de Caixa - Restaurante
------------------------------
Aplicação local de controle financeiro diário e relatórios operacionais.

Use ``create_app()`` para obter uma instância configurada do Flask. O ponto
de entrada para uso no restaurante continua sendo ``python app.py``.
"""

import os

from flask import Flask, render_template

from . import db
from .api import bp as api_bp
from .categorias import CATEGORIAS_ENTRADA, CATEGORIAS_SAIDA

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def create_app(config=None):
    """Cria e configura a aplicação.

    ``config`` sobrescreve as configurações padrão (útil nos testes, por
    exemplo para apontar ``DB_PATH`` para um banco temporário).
    """
    app = Flask(__name__)
    app.config.from_mapping(
        # Pode ser sobrescrito via variável de ambiente CAIXA_DB_PATH
        DB_PATH=os.environ.get("CAIXA_DB_PATH", os.path.join(BASE_DIR, "caixa.db")),
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    app.register_blueprint(api_bp)

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            categorias_entrada=CATEGORIAS_ENTRADA,
            categorias_saida=CATEGORIAS_SAIDA,
        )

    return app
