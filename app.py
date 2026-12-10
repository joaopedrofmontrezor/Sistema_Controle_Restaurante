"""
Sistema de Caixa - Restaurante
------------------------------
Ponto de entrada para uso no restaurante.

Como rodar:
    python app.py
Depois abra no navegador: http://localhost:5000

Variáveis de ambiente opcionais:
    CAIXA_DB_PATH  caminho do arquivo do banco (padrão: caixa.db nesta pasta)
    CAIXA_HOST     endereço de escuta (padrão: 127.0.0.1, só este computador).
                   Use 0.0.0.0 para acessar de outros aparelhos da rede, ciente
                   de que o sistema não tem login.
    CAIXA_PORT     porta (padrão: 5000)
"""

import os

from caixa import create_app

app = create_app()


if __name__ == "__main__":
    host = os.environ.get("CAIXA_HOST", "127.0.0.1")
    port = int(os.environ.get("CAIXA_PORT", "5000"))
    print("=" * 50)
    print(" Sistema de Caixa do Restaurante")
    print(f" Abra no navegador: http://localhost:{port}")
    print(" Para encerrar, feche esta janela ou aperte Ctrl+C")
    print("=" * 50)
    app.run(host=host, port=port, debug=False)
