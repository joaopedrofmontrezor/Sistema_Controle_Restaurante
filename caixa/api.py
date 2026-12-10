"""Rotas REST da aplicação (prefixo /api)."""

import calendar
import csv
import io
from datetime import date, datetime

from flask import Blueprint, Response, jsonify, request
from werkzeug.exceptions import HTTPException

from . import validacao as v
from .db import get_db

bp = Blueprint("api", __name__, url_prefix="/api")

TIPOS = ("entrada", "saida")

_SOMA_POR_TIPO = """
    COALESCE(SUM(CASE WHEN tipo = 'entrada' THEN valor_centavos ELSE 0 END), 0) AS entradas,
    COALESCE(SUM(CASE WHEN tipo = 'saida' THEN valor_centavos ELSE 0 END), 0) AS saidas
"""


# --------------------------------------------------------------------------
# Tratamento de erros: a API sempre responde JSON no formato {"erro": "..."}
# --------------------------------------------------------------------------

@bp.errorhandler(v.ErroValidacao)
def _erro_validacao(e):
    return jsonify({"erro": str(e)}), 400


@bp.errorhandler(HTTPException)
def _erro_http(e):
    return jsonify({"erro": e.description}), e.code


# --------------------------------------------------------------------------
# Auxiliares
# --------------------------------------------------------------------------

def _json_do_corpo():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        raise v.ErroValidacao("Corpo da requisição deve ser um objeto JSON")
    return dados


def _serializar_lancamento(row):
    return {
        "id": row["id"],
        "data": row["data"],
        "tipo": row["tipo"],
        "categoria": row["categoria"] or "",
        "descricao": row["descricao"],
        "valor": v.para_reais(row["valor_centavos"]),
        "criado_em": row["criado_em"],
    }


def _filtros_lancamentos(args):
    """Monta a cláusula WHERE a partir dos parâmetros de query.

    Aceita ``data`` (dia exato) ou o intervalo ``data_inicio``/``data_fim``,
    além de ``tipo`` e ``categoria``.
    """
    condicoes, params = [], []

    if args.get("data"):
        condicoes.append("data = ?")
        params.append(v.data_iso(args["data"]))
    else:
        if args.get("data_inicio"):
            condicoes.append("data >= ?")
            params.append(v.data_iso(args["data_inicio"], "data_inicio"))
        if args.get("data_fim"):
            condicoes.append("data <= ?")
            params.append(v.data_iso(args["data_fim"], "data_fim"))

    if args.get("tipo") in TIPOS:
        condicoes.append("tipo = ?")
        params.append(args["tipo"])

    if args.get("categoria"):
        condicoes.append("categoria = ?")
        params.append(args["categoria"])

    where = " AND ".join(condicoes) if condicoes else "1 = 1"
    return where, params


def _buscar_lancamentos(args):
    where, params = _filtros_lancamentos(args)
    return get_db().execute(
        f"SELECT * FROM lancamentos WHERE {where} "
        "ORDER BY data DESC, criado_em DESC, id DESC",
        params,
    ).fetchall()


def _saldo_inicial_centavos():
    row = get_db().execute(
        "SELECT valor FROM configuracao WHERE chave = 'saldo_inicial_centavos'"
    ).fetchone()
    return int(row["valor"]) if row and row["valor"] else 0


def _intervalo_do_mes(mes):
    ano, num_mes = map(int, mes.split("-"))
    ultimo_dia = calendar.monthrange(ano, num_mes)[1]
    return f"{mes}-01", f"{mes}-{ultimo_dia:02d}"


# --------------------------------------------------------------------------
# Rotas
# --------------------------------------------------------------------------

@bp.get("/saldo-inicial")
def obter_saldo_inicial():
    return jsonify({"valor": v.para_reais(_saldo_inicial_centavos())})


@bp.post("/saldo-inicial")
def definir_saldo_inicial():
    dados = _json_do_corpo()
    centavos = v.para_centavos(dados.get("valor", 0), permitir_zero_ou_negativo=True)
    conn = get_db()
    conn.execute(
        "INSERT INTO configuracao (chave, valor) VALUES ('saldo_inicial_centavos', ?) "
        "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
        (str(centavos),),
    )
    conn.commit()
    return jsonify({"ok": True, "valor": v.para_reais(centavos)})


@bp.get("/lancamentos")
def listar_lancamentos():
    return jsonify([_serializar_lancamento(r) for r in _buscar_lancamentos(request.args)])


@bp.post("/lancamentos")
def criar_lancamento():
    dados = _json_do_corpo()

    for campo in ("data", "tipo", "descricao", "valor"):
        if dados.get(campo) in ("", None):
            raise v.ErroValidacao(f"Campo obrigatório faltando: {campo}")

    if dados["tipo"] not in TIPOS:
        raise v.ErroValidacao("tipo deve ser 'entrada' ou 'saida'")

    data = v.data_iso(dados["data"])
    descricao = v.texto(dados["descricao"], "descricao",
                        obrigatorio=True, tamanho_max=v.TAMANHO_MAX_DESCRICAO)
    categoria = v.texto(dados.get("categoria"), "categoria",
                        obrigatorio=False, tamanho_max=v.TAMANHO_MAX_CATEGORIA)
    centavos = v.para_centavos(dados["valor"])

    conn = get_db()
    cur = conn.execute(
        """INSERT INTO lancamentos (data, tipo, categoria, descricao, valor_centavos, criado_em)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (data, dados["tipo"], categoria, descricao, centavos,
         datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    return jsonify({"ok": True, "id": cur.lastrowid}), 201


@bp.delete("/lancamentos/<int:lancamento_id>")
def deletar_lancamento(lancamento_id):
    conn = get_db()
    cur = conn.execute("DELETE FROM lancamentos WHERE id = ?", (lancamento_id,))
    conn.commit()
    if cur.rowcount == 0:
        return jsonify({"erro": "Lançamento não encontrado"}), 404
    return jsonify({"ok": True})


@bp.get("/saldo")
def saldo():
    row = get_db().execute(f"SELECT {_SOMA_POR_TIPO} FROM lancamentos").fetchone()
    inicial = _saldo_inicial_centavos()
    return jsonify({
        "saldo_inicial": v.para_reais(inicial),
        "total_entradas": v.para_reais(row["entradas"]),
        "total_saidas": v.para_reais(row["saidas"]),
        "saldo_atual": v.para_reais(inicial + row["entradas"] - row["saidas"]),
    })


@bp.get("/resumo-dia")
def resumo_dia():
    data_alvo = v.data_iso(request.args.get("data") or date.today().isoformat())
    row = get_db().execute(
        f"SELECT {_SOMA_POR_TIPO} FROM lancamentos WHERE data = ?", (data_alvo,)
    ).fetchone()
    return jsonify({
        "data": data_alvo,
        "total_entradas": v.para_reais(row["entradas"]),
        "total_saidas": v.para_reais(row["saidas"]),
        "resultado_dia": v.para_reais(row["entradas"] - row["saidas"]),
    })


@bp.get("/relatorio-mensal")
def relatorio_mensal():
    mes = v.mes_iso(request.args.get("mes") or date.today().strftime("%Y-%m"))
    inicio, fim = _intervalo_do_mes(mes)
    conn = get_db()

    totais = conn.execute(
        f"SELECT {_SOMA_POR_TIPO}, COUNT(*) AS qtd FROM lancamentos "
        "WHERE data BETWEEN ? AND ?",
        (inicio, fim),
    ).fetchone()

    dias = conn.execute(
        f"SELECT data, {_SOMA_POR_TIPO} FROM lancamentos "
        "WHERE data BETWEEN ? AND ? GROUP BY data ORDER BY data",
        (inicio, fim),
    ).fetchall()

    def por_categoria(tipo):
        rows = conn.execute(
            """SELECT COALESCE(NULLIF(categoria, ''), 'Sem categoria') AS categoria,
                      SUM(valor_centavos) AS total
               FROM lancamentos
               WHERE tipo = ? AND data BETWEEN ? AND ?
               GROUP BY 1
               ORDER BY total DESC""",
            (tipo, inicio, fim),
        ).fetchall()
        return [{"categoria": r["categoria"], "total": v.para_reais(r["total"])} for r in rows]

    return jsonify({
        "mes": mes,
        "total_entradas": v.para_reais(totais["entradas"]),
        "total_saidas": v.para_reais(totais["saidas"]),
        "resultado_mes": v.para_reais(totais["entradas"] - totais["saidas"]),
        "total_lancamentos": totais["qtd"],
        "dias": [
            {"data": d["data"],
             "entradas": v.para_reais(d["entradas"]),
             "saidas": v.para_reais(d["saidas"])}
            for d in dias
        ],
        "categorias_saida": por_categoria("saida"),
        "categorias_entrada": por_categoria("entrada"),
    })


def _celula_csv_segura(texto):
    """Evita que o Excel interprete textos como fórmulas (CSV injection)."""
    if texto and texto[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + texto
    return texto


@bp.get("/exportar-csv")
def exportar_csv():
    rows = _buscar_lancamentos(request.args)

    output = io.StringIO()
    # BOM UTF-8 para o Excel no Windows reconhecer os acentos
    output.write("﻿")
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["ID", "Data", "Hora", "Tipo", "Categoria", "Descrição", "Valor (R$)"])

    for r in rows:
        hora = r["criado_em"].split("T")[1][:5] if "T" in r["criado_em"] else ""
        centavos = r["valor_centavos"]
        writer.writerow([
            r["id"],
            r["data"],
            hora,
            "Entrada" if r["tipo"] == "entrada" else "Saída",
            _celula_csv_segura(r["categoria"]) or "-",
            _celula_csv_segura(r["descricao"]),
            f"{centavos // 100},{centavos % 100:02d}",
        ])

    filename = f"caixa_relatorio_{date.today().strftime('%Y%m%d')}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
