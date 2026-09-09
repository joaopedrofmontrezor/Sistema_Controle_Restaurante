"""
Sistema de Caixa - Restaurante
--------------------------------
Aplicação local de controle financeiro diário e relatórios operacionais.
Usa SQLite como banco de dados persistente em arquivo local (caixa.db).

Como rodar:
    python app.py
Depois abra no navegador: http://localhost:5000
"""

from flask import Flask, request, jsonify, render_template, Response
import sqlite3
import os
import csv
import io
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
    conn.execute("""
        CREATE TABLE IF NOT EXISTS configuracao (
            chave TEXT PRIMARY KEY,
            valor TEXT
        )
    """)
    # Criar índices para otimização de busca por data e tipo
    conn.execute("CREATE INDEX IF NOT EXISTS idx_lancamentos_data ON lancamentos(data)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_lancamentos_tipo ON lancamentos(tipo)")
    conn.commit()
    conn.close()


def get_saldo_inicial():
    conn = get_db()
    row = conn.execute(
        "SELECT valor FROM configuracao WHERE chave = 'saldo_inicial'"
    ).fetchone()
    conn.close()
    return float(row["valor"]) if row and row["valor"] else 0.0


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/saldo-inicial", methods=["GET", "POST"])
def saldo_inicial():
    conn = get_db()
    if request.method == "POST":
        dados = request.get_json() or {}
        try:
            valor = float(dados.get("valor", 0))
        except (ValueError, TypeError):
            conn.close()
            return jsonify({"erro": "valor inválido"}), 400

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
        dados = request.get_json() or {}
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
        except (ValueError, TypeError):
            conn.close()
            return jsonify({"erro": "valor inválido"}), 400

        cur = conn.execute(
            """INSERT INTO lancamentos (data, tipo, categoria, descricao, valor, criado_em)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                dados["data"],
                dados["tipo"],
                dados.get("categoria", ""),
                dados["descricao"].strip(),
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
        data_inicio = request.args.get("data_inicio")
        data_fim = request.args.get("data_fim")
        tipo = request.args.get("tipo")
        categoria = request.args.get("categoria")

        query = "SELECT * FROM lancamentos WHERE 1=1"
        params = []

        if data_filtro:
            query += " AND data = ?"
            params.append(data_filtro)
        else:
            if data_inicio:
                query += " AND data >= ?"
                params.append(data_inicio)
            if data_fim:
                query += " AND data <= ?"
                params.append(data_fim)

        if tipo in ("entrada", "saida"):
            query += " AND tipo = ?"
            params.append(tipo)

        if categoria:
            query += " AND categoria = ?"
            params.append(categoria)

        query += " ORDER BY data DESC, criado_em DESC"
        rows = conn.execute(query, params).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])


@app.route("/api/lancamentos/<int:lancamento_id>", methods=["DELETE"])
def deletar_lancamento(lancamento_id):
    conn = get_db()
    cur = conn.execute("DELETE FROM lancamentos WHERE id = ?", (lancamento_id,))
    conn.commit()
    deletados = cur.rowcount
    conn.close()
    if deletados == 0:
        return jsonify({"erro": "Lançamento não encontrado"}), 404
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
    s_inicial = get_saldo_inicial()
    total_entradas = row["total_entradas"]
    total_saidas = row["total_saidas"]
    saldo_atual = s_inicial + total_entradas - total_saidas
    return jsonify({
        "saldo_inicial": s_inicial,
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


@app.route("/api/relatorio-mensal")
def relatorio_mensal():
    mes_alvo = request.args.get("mes", datetime.now().strftime("%Y-%m"))
    conn = get_db()

    # Totais do mês
    totais = conn.execute(
        """SELECT
             COALESCE(SUM(CASE WHEN tipo = 'entrada' THEN valor ELSE 0 END), 0) as total_entradas,
             COALESCE(SUM(CASE WHEN tipo = 'saida' THEN valor ELSE 0 END), 0) as total_saidas,
             COUNT(*) as total_lancamentos
           FROM lancamentos
           WHERE strftime('%Y-%m', data) = ?""",
        (mes_alvo,),
    ).fetchone()

    # Agrupamento diário
    dias = conn.execute(
        """SELECT
             data,
             COALESCE(SUM(CASE WHEN tipo = 'entrada' THEN valor ELSE 0 END), 0) as entradas,
             COALESCE(SUM(CASE WHEN tipo = 'saida' THEN valor ELSE 0 END), 0) as saidas
           FROM lancamentos
           WHERE strftime('%Y-%m', data) = ?
           GROUP BY data
           ORDER BY data ASC""",
        (mes_alvo,),
    ).fetchall()

    # Agrupamento por categoria (saídas)
    categorias_saida = conn.execute(
        """SELECT
             COALESCE(NULLIF(categoria, ''), 'Sem categoria') as categoria,
             SUM(valor) as total
           FROM lancamentos
           WHERE tipo = 'saida' AND strftime('%Y-%m', data) = ?
           GROUP BY categoria
           ORDER BY total DESC""",
        (mes_alvo,),
    ).fetchall()

    # Agrupamento por categoria (entradas)
    categorias_entrada = conn.execute(
        """SELECT
             COALESCE(NULLIF(categoria, ''), 'Sem categoria') as categoria,
             SUM(valor) as total
           FROM lancamentos
           WHERE tipo = 'entrada' AND strftime('%Y-%m', data) = ?
           GROUP BY categoria
           ORDER BY total DESC""",
        (mes_alvo,),
    ).fetchall()

    conn.close()

    total_entradas = totais["total_entradas"]
    total_saidas = totais["total_saidas"]
    resultado_mes = total_entradas - total_saidas

    return jsonify({
        "mes": mes_alvo,
        "total_entradas": total_entradas,
        "total_saidas": total_saidas,
        "resultado_mes": resultado_mes,
        "total_lancamentos": totais["total_lancamentos"],
        "dias": [dict(d) for d in dias],
        "categorias_saida": [dict(c) for c in categorias_saida],
        "categorias_entrada": [dict(c) for c in categorias_entrada],
    })


@app.route("/api/exportar-csv")
def exportar_csv():
    data_inicio = request.args.get("data_inicio")
    data_fim = request.args.get("data_fim")
    tipo = request.args.get("tipo")
    categoria = request.args.get("categoria")

    conn = get_db()
    query = "SELECT * FROM lancamentos WHERE 1=1"
    params = []

    if data_inicio:
        query += " AND data >= ?"
        params.append(data_inicio)
    if data_fim:
        query += " AND data <= ?"
        params.append(data_fim)
    if tipo in ("entrada", "saida"):
        query += " AND tipo = ?"
        params.append(tipo)
    if categoria:
        query += " AND categoria = ?"
        params.append(categoria)

    query += " ORDER BY data DESC, criado_em DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()

    output = io.StringIO()
    # Adicionar BOM UTF-8 (\ufeff) para compatibilidade perfeita com Excel no Windows
    output.write('\ufeff')
    writer = csv.writer(output, delimiter=';')

    writer.writerow(["ID", "Data", "Hora", "Tipo", "Categoria", "Descrição", "Valor (R$)"])

    for r in rows:
        hora = r["criado_em"].split("T")[1][:5] if "T" in r["criado_em"] else ""
        tipo_str = "Entrada" if r["tipo"] == "entrada" else "Saída"
        valor_str = f"{r['valor']:.2f}".replace('.', ',')
        writer.writerow([
            r["id"],
            r["data"],
            hora,
            tipo_str,
            r["categoria"] or "-",
            r["descricao"],
            valor_str
        ])

    csv_data = output.getvalue()
    filename = f"caixa_relatorio_{date.today().strftime('%Y%m%d')}.csv"

    return Response(
        csv_data,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


if __name__ == "__main__":
    init_db()
    print("=" * 50)
    print(" Sistema de Caixa do Restaurante - Modo Produção/Local")
    print(" Abra no navegador: http://localhost:5000")
    print(" Para encerrar, feche esta janela ou aperte Ctrl+C")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5000, debug=False)

