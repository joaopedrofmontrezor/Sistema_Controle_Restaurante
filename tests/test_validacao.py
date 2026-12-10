"""Testes de validação de entrada e regressões de bugs corrigidos."""

import pytest

BASE = {"data": "2026-08-08", "tipo": "entrada", "descricao": "Teste", "valor": 10}


def com(**alteracoes):
    return {**BASE, **alteracoes}


@pytest.mark.parametrize("corpo", [
    com(valor="nan"),
    com(valor="inf"),
    com(valor="-inf"),
    com(valor="abc"),
    com(valor=True),
    com(valor=0),
    com(valor="0,001"),          # arredonda para R$ 0,00
    com(valor=10**15),
    com(descricao=123),
    com(descricao="    "),
    com(descricao="x" * 201),
    com(categoria=["Vendas"]),
    com(data="ontem"),
    com(data="2026-02-30"),
    com(data="08/08/2026"),
])
def test_lancamento_invalido_retorna_400_com_mensagem(client, corpo):
    resposta = client.post("/api/lancamentos", json=corpo)
    assert resposta.status_code == 400
    assert resposta.get_json()["erro"]


@pytest.mark.parametrize("corpo", [[1, 2], "texto", None])
def test_corpo_que_nao_e_objeto_json_retorna_400(client, corpo):
    resposta = client.post("/api/lancamentos", json=corpo)
    assert resposta.status_code == 400


def test_corpo_que_nao_e_json_retorna_400(client):
    resposta = client.post("/api/lancamentos", data="valor=10",
                           content_type="application/x-www-form-urlencoded")
    assert resposta.status_code == 400


def test_requisicao_invalida_nao_trava_o_banco(client, lancar):
    """Regressão: um valor NaN causava erro 500 e deixava a conexão aberta no
    meio de uma transação, e todos os lançamentos seguintes falhavam com
    'database is locked'."""
    for _ in range(3):
        client.post("/api/lancamentos", json=com(valor="nan"))
        client.post("/api/lancamentos", json=com(descricao=123))
    lancar(50)
    assert client.get("/api/saldo").get_json()["saldo_atual"] == 50


def test_soma_de_centavos_e_exata(client, lancar):
    """Regressão: com REAL, 0,10 + 0,20 resultava em 0,30000000000000004."""
    lancar(0.1)
    lancar(0.2)
    dados = client.get("/api/resumo-dia?data=2026-08-08").get_json()
    assert dados["total_entradas"] == 0.3


def test_valor_aceita_virgula_e_arredonda_para_centavos(client, lancar):
    lancar("12,345")
    assert client.get("/api/lancamentos").get_json()[0]["valor"] == 12.35


def test_descricao_e_categoria_sao_aparadas(client, lancar):
    lancar(10, descricao="  Venda  ", categoria=" Vendas ")
    item = client.get("/api/lancamentos").get_json()[0]
    assert item["descricao"] == "Venda"
    assert item["categoria"] == "Vendas"


@pytest.mark.parametrize("valor", ["nan", "inf", "abc", True, None])
def test_saldo_inicial_invalido_retorna_400(client, valor):
    resposta = client.post("/api/saldo-inicial", json={"valor": valor})
    assert resposta.status_code == 400


def test_saldo_inicial_aceita_zero(client):
    client.post("/api/saldo-inicial", json={"valor": 300})
    resposta = client.post("/api/saldo-inicial", json={"valor": 0})
    assert resposta.status_code == 200
    assert client.get("/api/saldo-inicial").get_json()["valor"] == 0


@pytest.mark.parametrize("url", [
    "/api/lancamentos?data=ontem",
    "/api/lancamentos?data_inicio=2026-13-01",
    "/api/exportar-csv?data_fim=xyz",
    "/api/resumo-dia?data=08-08-2026",
    "/api/relatorio-mensal?mes=2026-13",
    "/api/relatorio-mensal?mes=agosto",
])
def test_filtros_com_data_invalida_retornam_400(client, url):
    assert client.get(url).status_code == 400


def test_relatorio_agrupa_categoria_vazia_em_sem_categoria(client, lancar):
    lancar(10, tipo="saida", categoria="")
    lancar(20, tipo="saida")
    dados = client.get("/api/relatorio-mensal?mes=2026-08").get_json()
    assert dados["categorias_saida"] == [{"categoria": "Sem categoria", "total": 30.0}]


def test_relatorio_mensal_respeita_limites_do_mes(client, lancar):
    lancar(1, data="2026-07-31")
    lancar(2, data="2026-08-01")
    lancar(4, data="2026-08-31")
    lancar(8, data="2026-09-01")
    dados = client.get("/api/relatorio-mensal?mes=2026-08").get_json()
    assert dados["total_entradas"] == 6
    assert dados["total_lancamentos"] == 2


def test_exportar_csv_aceita_filtro_por_dia(client, lancar):
    lancar(10, data="2026-08-08", descricao="Do dia")
    lancar(10, data="2026-08-09", descricao="Outro dia")
    conteudo = client.get("/api/exportar-csv?data=2026-08-08").data.decode("utf-8")
    assert "Do dia" in conteudo
    assert "Outro dia" not in conteudo


def test_exportar_csv_neutraliza_formulas(client, lancar):
    lancar(10, descricao="=HYPERLINK(\"http://x\")")
    conteudo = client.get("/api/exportar-csv").data.decode("utf-8")
    assert "'=HYPERLINK" in conteudo


def test_pagina_lista_todas_as_categorias_no_filtro(client):
    html = client.get("/").data.decode("utf-8")
    filtro = html.split('id="filtro-categoria"')[1].split("</select>")[0]
    assert 'value="Outros recebimentos"' in filtro
    assert 'value="Fornecedores"' in filtro
