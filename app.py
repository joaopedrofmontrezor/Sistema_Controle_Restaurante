"""
Sistema de Caixa - Restaurante
--------------------------------
Aplicação local (roda no próprio computador do restaurante).
Usa SQLite como banco de dados: um único arquivo (caixa.db) que fica
salvo na pasta do sistema. Os dados NÃO se perdem quando o computador
é desligado - eles ficam gravados nesse arquivo, então no dia seguinte
é só abrir o sistema de novo que tudo continua lá.

Como rodar:
    python app.py
Depois abra no navegador: http://localhost:5000
"""

from flask import Flask, request, jsonify, render_template
import sqlite3
import os
from datetime import datetime, date

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Pode ser sobrescrito (ex: nos testes automatizados) via variável de ambiente
DB_PATH = os.environ.get("CAIXA_DB_PATH", os.path.join(BASE_DIR, "caixa.db"))

app = Flask(__name__)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lancamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,             -- data do lançamento (AAAA-MM-DD)
            tipo TEXT NOT NULL,             -- 'entrada' ou 'saida'
            categoria TEXT,                 -- ex: vendas, fornecedor, salario, etc
            descricao TEXT NOT NULL,
            valor REAL NOT NULL,
            criado_em TEXT NOT NULL         -- data/hora exata do registro
        )
    """)
    # saldo inicial do caixa (dinheiro que já existia antes de usar o sistema)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS configuracao (
            chave TEXT PRIMARY KEY,
            valor TEXT
        )
    """)
    conn.commit()
    conn.close()


def get_saldo_inicial():
    conn = get_db()
    row = conn.execute(
        "SELECT valor FROM configuracao WHERE chave = 'saldo_inicial'"
    ).fetchone()
    conn.close()
    return float(row["valor"]) if row else 0.0


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/saldo-inicial", methods=["GET", "POST"])
def saldo_inicial():
    conn = get_db()
    if request.method == "POST":
        dados = request.get_json()
        valor = float(dados.get("valor", 0))
        conn.execute(
            "INSERT INTO configuracao (chave, valor) VALUES ('saldo_inicial', ?) "
            "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
            (str(valor),),
        )
        conn.commit()
        conn.close()
        return jsonify({"ok": True, "valor": valor})
    else:
        conn.close()
        return jsonify({"valor": get_saldo_inicial()})


@app.route("/api/lancamentos", methods=["GET", "POST"])
def lancamentos():
    conn = get_db()
    if request.method == "POST":
        dados = request.get_json()
        obrigatorios = ["data", "tipo", "descricao", "valor"]
        for campo in obrigatorios:
            if campo not in dados or dados[campo] in ("", None):
                conn.close()
                return jsonify({"erro": f"Campo obrigatório faltando: {campo}"}), 400

        if dados["tipo"] not in ("entrada", "saida"):
            conn.close()
            return jsonify({"erro": "tipo deve ser 'entrada' ou 'saida'"}), 400

        try:
            valor = float(dados["valor"])
            if valor <= 0:
                raise ValueError
        except ValueError:
            conn.close()
            return jsonify({"erro": "valor inválido"}), 400

        cur = conn.execute(
            """INSERT INTO lancamentos (data, tipo, categoria, descricao, valor, criado_em)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                dados["data"],
                dados["tipo"],
                dados.get("categoria", ""),
                dados["descricao"],
                valor,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        novo_id = cur.lastrowid
        conn.close()
        return jsonify({"ok": True, "id": novo_id})

    else:
        data_filtro = request.args.get("data")
        if data_filtro:
            rows = conn.execute(
                "SELECT * FROM lancamentos WHERE data = ? ORDER BY criado_em DESC",
                (data_filtro,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM lancamentos ORDER BY data DESC, criado_em DESC"
            ).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])


@app.route("/api/lancamentos/<int:lancamento_id>", methods=["DELETE"])
def deletar_lancamento(lancamento_id):
    conn = get_db()
    conn.execute("DELETE FROM lancamentos WHERE id = ?", (lancamento_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/saldo")
def saldo():
    conn = get_db()
    row = conn.execute(
        """SELECT
             COALESCE(SUM(CASE WHEN tipo = 'entrada' THEN valor ELSE 0 END), 0) as total_entradas,
             COALESCE(SUM(CASE WHEN tipo = 'saida' THEN valor ELSE 0 END), 0) as total_saidas
           FROM lancamentos"""
    ).fetchone()
    conn.close()
    saldo_inicial = get_saldo_inicial()
    total_entradas = row["total_entradas"]
    total_saidas = row["total_saidas"]
    saldo_atual = saldo_inicial + total_entradas - total_saidas
    return jsonify({
        "saldo_inicial": saldo_inicial,
        "total_entradas": total_entradas,
        "total_saidas": total_saidas,
        "saldo_atual": saldo_atual,
    })


@app.route("/api/resumo-dia")
def resumo_dia():
    data_alvo = request.args.get("data", date.today().isoformat())
    conn = get_db()
    row = conn.execute(
        """SELECT
             COALESCE(SUM(CASE WHEN tipo = 'entrada' THEN valor ELSE 0 END), 0) as total_entradas,
             COALESCE(SUM(CASE WHEN tipo = 'saida' THEN valor ELSE 0 END), 0) as total_saidas
           FROM lancamentos WHERE data = ?""",
        (data_alvo,),
    ).fetchone()
    conn.close()
    return jsonify({
        "data": data_alvo,
        "total_entradas": row["total_entradas"],
        "total_saidas": row["total_saidas"],
        "resultado_dia": row["total_entradas"] - row["total_saidas"],
    })


if __name__ == "__main__":
    init_db()
    print("=" * 50)
    print(" Sistema de Caixa do Restaurante")
    print(" Abra no navegador: http://localhost:5000")
    print(" Para encerrar, feche esta janela ou aperte Ctrl+C")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5000, debug=False)
