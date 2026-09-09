"""
Testes automatizados do sistema de caixa.

Como rodar:
    pip install -r requirements-dev.txt
    pytest
"""

import os
import tempfile
import pytest

import app as caixa_app


@pytest.fixture
def client():
    """Cria um banco de dados temporário e isolado para cada teste,
    para não misturar com o caixa.db real do restaurante."""
    fd, caminho_temp = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    caixa_app.DB_PATH = caminho_temp
    caixa_app.init_db()
    caixa_app.app.config["TESTING"] = True

    with caixa_app.app.test_client() as client:
        yield client

    os.remove(caminho_temp)


def test_pagina_inicial_carrega(client):
    resposta = client.get("/")
    assert resposta.status_code == 200


def test_saldo_comeca_zerado(client):
    resposta = client.get("/api/saldo")
    dados = resposta.get_json()
    assert dados["saldo_atual"] == 0
    assert dados["saldo_inicial"] == 0


def test_definir_saldo_inicial(client):
    resposta = client.post("/api/saldo-inicial", json={"valor": 500})
    assert resposta.status_code == 200

    resposta = client.get("/api/saldo")
    dados = resposta.get_json()
    assert dados["saldo_inicial"] == 500
    assert dados["saldo_atual"] == 500


def test_criar_lancamento_entrada(client):
    resposta = client.post("/api/lancamentos", json={
        "data": "2026-08-08",
        "tipo": "entrada",
        "descricao": "Venda do almoço",
        "categoria": "Vendas",
        "valor": 100.0,
    })
    assert resposta.status_code == 200
    assert resposta.get_json()["ok"] is True

    resposta = client.get("/api/saldo")
    assert resposta.get_json()["saldo_atual"] == 100.0


def test_criar_lancamento_saida_reduz_saldo(client):
    client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "entrada",
        "descricao": "Venda", "valor": 300.0,
    })
    client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "saida",
        "descricao": "Compra de insumos", "valor": 80.0,
    })

    resposta = client.get("/api/saldo")
    dados = resposta.get_json()
    assert dados["total_entradas"] == 300.0
    assert dados["total_saidas"] == 80.0
    assert dados["saldo_atual"] == 220.0


def test_lancamento_sem_campo_obrigatorio_retorna_erro(client):
    resposta = client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "entrada", "valor": 50.0,
        # faltando "descricao" de propósito
    })
    assert resposta.status_code == 400


def test_lancamento_com_tipo_invalido_retorna_erro(client):
    resposta = client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "deposito",
        "descricao": "teste", "valor": 10.0,
    })
    assert resposta.status_code == 400


def test_lancamento_com_valor_negativo_retorna_erro(client):
    resposta = client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "entrada",
        "descricao": "teste", "valor": -10.0,
    })
    assert resposta.status_code == 400


def test_listar_lancamentos_filtrando_por_data(client):
    client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "entrada",
        "descricao": "Venda dia 08", "valor": 50.0,
    })
    client.post("/api/lancamentos", json={
        "data": "2026-08-09", "tipo": "entrada",
        "descricao": "Venda dia 09", "valor": 70.0,
    })

    resposta = client.get("/api/lancamentos?data=2026-08-08")
    dados = resposta.get_json()
    assert len(dados) == 1
    assert dados[0]["descricao"] == "Venda dia 08"


def test_excluir_lancamento(client):
    resposta = client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "entrada",
        "descricao": "Lançamento a excluir", "valor": 40.0,
    })
    id_lancamento = resposta.get_json()["id"]

    resposta_delete = client.delete(f"/api/lancamentos/{id_lancamento}")
    assert resposta_delete.status_code == 200

    resposta = client.get("/api/lancamentos?data=2026-08-08")
    assert resposta.get_json() == []


def test_resumo_do_dia(client):
    client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "entrada",
        "descricao": "Venda", "valor": 200.0,
    })
    client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "saida",
        "descricao": "Despesa", "valor": 50.0,
    })

    resposta = client.get("/api/resumo-dia?data=2026-08-08")
    dados = resposta.get_json()
    assert dados["total_entradas"] == 200.0
    assert dados["total_saidas"] == 50.0
    assert dados["resultado_dia"] == 150.0


def test_dados_persistem_entre_reconexoes_no_mesmo_arquivo(client):
    """Simula 'desligar e ligar o sistema no dia seguinte': os dados
    continuam disponíveis porque estão gravados no arquivo do banco,
    não em memória."""
    client.post("/api/lancamentos", json={
        "data": "2026-08-08", "tipo": "entrada",
        "descricao": "Venda de ontem", "valor": 150.0,
    })

    # reabre uma conexão nova com o mesmo arquivo de banco, como se
    # o programa tivesse sido reiniciado
    conexao = caixa_app.get_db()
    linha = conexao.execute(
        "SELECT COUNT(*) as total FROM lancamentos"
    ).fetchone()
    conexao.close()

    assert linha["total"] == 1


def test_relatorio_mensal_estatisticas_e_agrupamento(client):
    client.post("/api/lancamentos", json={
        "data": "2026-08-05", "tipo": "entrada",
        "categoria": "Vendas", "descricao": "Almoço", "valor": 500.0
    })
    client.post("/api/lancamentos", json={
        "data": "2026-08-10", "tipo": "saida",
        "categoria": "Fornecedores", "descricao": "Carne", "valor": 200.0
    })
    client.post("/api/lancamentos", json={
        "data": "2026-08-15", "tipo": "saida",
        "categoria": "Salários", "descricao": "Adiantamento", "valor": 100.0
    })

    resposta = client.get("/api/relatorio-mensal?mes=2026-08")
    assert resposta.status_code == 200
    dados = resposta.get_json()

    assert dados["mes"] == "2026-08"
    assert dados["total_entradas"] == 500.0
    assert dados["total_saidas"] == 300.0
    assert dados["resultado_mes"] == 200.0
    assert dados["total_lancamentos"] == 3
    assert len(dados["dias"]) == 3
    assert len(dados["categorias_saida"]) == 2


def test_exportar_csv_cabecalhos_e_linhas(client):
    client.post("/api/lancamentos", json={
        "data": "2026-08-10", "tipo": "entrada",
        "categoria": "Vendas", "descricao": "Venda Teste CSV", "valor": 150.50
    })

    resposta = client.get("/api/exportar-csv?data_inicio=2026-08-01&data_fim=2026-08-31")
    assert resposta.status_code == 200
    assert resposta.mimetype == "text/csv"
    assert "attachment; filename=caixa_relatorio_" in resposta.headers["Content-Disposition"]

    conteudo = resposta.data.decode("utf-8")
    assert "ID;Data;Hora;Tipo;Categoria;Descrição;Valor (R$)" in conteudo
    assert "Venda Teste CSV" in conteudo
    assert "150,50" in conteudo


def test_listar_lancamentos_filtros_combinados(client):
    client.post("/api/lancamentos", json={
        "data": "2026-08-01", "tipo": "entrada",
        "categoria": "Vendas", "descricao": "Venda 1", "valor": 100.0
    })
    client.post("/api/lancamentos", json={
        "data": "2026-08-05", "tipo": "saida",
        "categoria": "Fornecedores", "descricao": "Insumo 1", "valor": 50.0
    })
    client.post("/api/lancamentos", json={
        "data": "2026-08-10", "tipo": "saida",
        "categoria": "Salários", "descricao": "Salário", "valor": 200.0
    })

    # Filtrar apenas saídas de fornecedores
    resposta = client.get("/api/lancamentos?tipo=saida&categoria=Fornecedores")
    dados = resposta.get_json()
    assert len(dados) == 1
    assert dados[0]["descricao"] == "Insumo 1"

    # Filtrar por intervalo de datas
    resposta_data = client.get("/api/lancamentos?data_inicio=2026-08-01&data_fim=2026-08-06")
    dados_data = resposta_data.get_json()
    assert len(dados_data) == 2


def test_excluir_lancamento_inexistente_retorna_404(client):
    resposta = client.delete("/api/lancamentos/99999")
    assert resposta.status_code == 404
    assert resposta.get_json()["erro"] == "Lançamento não encontrado"

