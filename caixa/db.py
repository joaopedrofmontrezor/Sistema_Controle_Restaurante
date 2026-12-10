"""Acesso ao banco SQLite e migrações de esquema.

- Cada requisição usa uma única conexão (guardada em ``flask.g``), que é
  sempre fechada ao final, mesmo se ocorrer erro. Transações não confirmadas
  são desfeitas no fechamento, então um erro nunca deixa o banco travado.
- O esquema é versionado com ``PRAGMA user_version``. Para mudar o banco,
  acrescente uma função ao final de ``MIGRACOES``; nunca altere as antigas.
  Antes de migrar um banco que já tem dados, é feita uma cópia de segurança.
"""

import os
import sqlite3
from datetime import datetime

from flask import current_app, g


def conectar(caminho):
    conn = sqlite3.connect(caminho)
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    """Conexão da requisição atual (criada sob demanda)."""
    if "db" not in g:
        g.db = conectar(current_app.config["DB_PATH"])
    return g.db


def close_db(_erro=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_app(app):
    app.teardown_appcontext(close_db)
    init_db(app.config["DB_PATH"])


# --------------------------------------------------------------------------
# Migrações
# --------------------------------------------------------------------------

def _migracao_1_esquema_inicial(conn):
    """Esquema original do sistema (valores em REAL)."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lancamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            tipo TEXT NOT NULL,
            categoria TEXT,
            descricao TEXT NOT NULL,
            valor REAL NOT NULL,
            criado_em TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS configuracao (
            chave TEXT PRIMARY KEY,
            valor TEXT
        )
    """)


def _migracao_2_valores_em_centavos(conn):
    """Guarda valores como centavos inteiros, eliminando erros de
    arredondamento de ponto flutuante (ex: 0,10 + 0,20 = 0,30000000000000004)."""
    conn.execute("""
        CREATE TABLE lancamentos_novo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,                  -- data do lançamento (AAAA-MM-DD)
            tipo TEXT NOT NULL CHECK (tipo IN ('entrada', 'saida')),
            categoria TEXT,                      -- ex: Vendas, Fornecedores...
            descricao TEXT NOT NULL,
            valor_centavos INTEGER NOT NULL,     -- R$ 12,34 -> 1234
            criado_em TEXT NOT NULL              -- data/hora exata do registro
        )
    """)
    conn.execute("""
        INSERT INTO lancamentos_novo
            (id, data, tipo, categoria, descricao, valor_centavos, criado_em)
        SELECT id, data, tipo, categoria, descricao,
               CAST(ROUND(valor * 100) AS INTEGER), criado_em
        FROM lancamentos
    """)
    conn.execute("DROP TABLE lancamentos")
    conn.execute("ALTER TABLE lancamentos_novo RENAME TO lancamentos")
    conn.execute("CREATE INDEX idx_lancamentos_data ON lancamentos(data)")
    conn.execute("CREATE INDEX idx_lancamentos_tipo ON lancamentos(tipo)")

    row = conn.execute(
        "SELECT valor FROM configuracao WHERE chave = 'saldo_inicial'"
    ).fetchone()
    if row is not None:
        try:
            centavos = round(float(row["valor"] or 0) * 100)
        except ValueError:
            centavos = 0
        conn.execute(
            "INSERT OR REPLACE INTO configuracao (chave, valor) VALUES ('saldo_inicial_centavos', ?)",
            (str(centavos),),
        )
        conn.execute("DELETE FROM configuracao WHERE chave = 'saldo_inicial'")


MIGRACOES = [
    _migracao_1_esquema_inicial,
    _migracao_2_valores_em_centavos,
]
VERSAO_ATUAL = len(MIGRACOES)


def _fazer_backup(conn, caminho_db, versao):
    base, ext = os.path.splitext(caminho_db)
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = f"{base}-backup-v{versao}-{carimbo}{ext or '.db'}"
    with sqlite3.connect(destino) as copia:
        conn.backup(copia)
    copia.close()
    return destino


def init_db(caminho_db):
    """Cria o banco (se não existir) e aplica as migrações pendentes."""
    conn = conectar(caminho_db)
    conn.isolation_level = None  # transações controladas manualmente abaixo
    try:
        versao = conn.execute("PRAGMA user_version").fetchone()[0]
        if versao >= VERSAO_ATUAL:
            return

        tem_dados = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'lancamentos'"
        ).fetchone()
        if tem_dados:
            destino = _fazer_backup(conn, caminho_db, versao)
            print(f"[caixa] Backup do banco antes da atualização: {destino}")

        conn.execute("BEGIN IMMEDIATE")
        try:
            for numero in range(versao, VERSAO_ATUAL):
                MIGRACOES[numero](conn)
            conn.execute(f"PRAGMA user_version = {VERSAO_ATUAL}")
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()
