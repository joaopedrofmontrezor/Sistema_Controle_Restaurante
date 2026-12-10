"""Testes da migração de bancos criados pela versão antiga do sistema."""

import glob
import os
import sqlite3

from caixa import create_app
from caixa.db import VERSAO_ATUAL


def criar_banco_legado(caminho):
    """Reproduz o esquema e os dados gravados pela versão antiga (valores REAL)."""
    conn = sqlite3.connect(caminho)
    conn.executescript("""
        CREATE TABLE lancamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL, tipo TEXT NOT NULL, categoria TEXT,
            descricao TEXT NOT NULL, valor REAL NOT NULL, criado_em TEXT NOT NULL
        );
        CREATE TABLE configuracao (chave TEXT PRIMARY KEY, valor TEXT);
        CREATE INDEX idx_lancamentos_data ON lancamentos(data);
        CREATE INDEX idx_lancamentos_tipo ON lancamentos(tipo);
        INSERT INTO lancamentos (data, tipo, categoria, descricao, valor, criado_em) VALUES
            ('2026-08-01', 'entrada', 'Vendas', 'Almoço', 150.1, '2026-08-01T12:00:00'),
            ('2026-08-01', 'saida', '', 'Gás', 80.2, '2026-08-01T15:00:00'),
            ('2026-08-02', 'entrada', NULL, 'Troco', 0.3, '2026-08-02T09:00:00');
        INSERT INTO configuracao (chave, valor) VALUES ('saldo_inicial', '200.55');
    """)
    conn.commit()
    conn.close()


def test_banco_legado_e_migrado_sem_perder_dados(tmp_path):
    caminho = str(tmp_path / "caixa.db")
    criar_banco_legado(caminho)

    app = create_app({"TESTING": True, "DB_PATH": caminho})
    client = app.test_client()

    lancamentos = client.get("/api/lancamentos").get_json()
    assert len(lancamentos) == 3
    assert sorted(item["valor"] for item in lancamentos) == [0.3, 80.2, 150.1]

    saldo = client.get("/api/saldo").get_json()
    assert saldo["saldo_inicial"] == 200.55
    assert saldo["saldo_atual"] == 270.75  # 200,55 + 150,10 + 0,30 - 80,20

    conn = sqlite3.connect(caminho)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == VERSAO_ATUAL
    indices = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
    conn.close()
    assert {"idx_lancamentos_data", "idx_lancamentos_tipo"} <= indices


def test_migracao_faz_backup_do_banco_legado(tmp_path):
    caminho = str(tmp_path / "caixa.db")
    criar_banco_legado(caminho)

    create_app({"TESTING": True, "DB_PATH": caminho})

    backups = glob.glob(str(tmp_path / "caixa-backup-v0-*.db"))
    assert len(backups) == 1
    conn = sqlite3.connect(backups[0])
    assert conn.execute("SELECT COUNT(*) FROM lancamentos").fetchone()[0] == 3
    conn.close()


def test_banco_novo_nao_gera_backup_e_reabrir_nao_migra_de_novo(tmp_path):
    caminho = str(tmp_path / "caixa.db")
    create_app({"TESTING": True, "DB_PATH": caminho})
    create_app({"TESTING": True, "DB_PATH": caminho})
    assert os.listdir(tmp_path) == ["caixa.db"]
