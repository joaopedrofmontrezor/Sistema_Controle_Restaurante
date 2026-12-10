# 🍽️ Livro Caixa — Sistema de Controle Financeiro para Restaurante

![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue?logo=python)
![Flask](https://img.shields.io/badge/Backend-Flask%203.0.3-green?logo=flask)
![SQLite](https://img.shields.io/badge/Database-SQLite3-003B57?logo=sqlite)
![Chart.js](https://img.shields.io/badge/Frontend-Vanilla%20JS%20%2B%20Chart.js-FF6384?logo=chartdotjs)
![Pytest](https://img.shields.io/badge/Tests-Pytest-brightgreen?logo=pytest)
![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-blue?logo=githubactions)
![License](https://img.shields.io/badge/License-MIT-yellow)

Sistema de gestão financeira local desenvolvido para digitalizar a operação diária de restaurantes familiares. Substitui cadernos de anotações por uma aplicação web ágil, que funciona sem internet e sem custos de mensalidade ou hospedagem.

> 💡 **Caso de Uso Real**: Projetado para solucionar o gargalo operacional de um restaurante que controlava movimentações financeiras em papel. Oferece alta usabilidade sem curva de aprendizado para operadores do caixa.

---

## 📌 Principais Funcionalidades

- **💰 Gestão de Caixa em Tempo Real**: Registro instantâneo de Entradas e Saídas com recalculo automático do saldo líquido acumulado.
- **📊 Dashboard Analítico & Gráficos Interativos**:
  - *Fluxo Diário*: Comparativo gráfico entre receitas e despesas ao longo do mês.
  - *Despesas por Categoria*: Gráfico de rosca detalhando gastos com Fornecedores, Salários, Contas Fixas e Manutenção.
- **📥 Exportação de Relatórios em CSV**: Geração de arquivos CSV formatados com codificação UTF-8 BOM, prontos para importação no Excel / Google Sheets para a contabilidade.
- **🔍 Filtros Avançados**: Consulta histórica dinâmica por tipo de operação (Entrada/Saída), categoria e intervalo de datas.
- **⚡ Presets Rápido (Atalhos de Caixa)**: Botões de lançamento rápido para rotinas comuns do restaurante (ex: *Venda Almoço*, *Delivery iFood*, *Insumos*).
- **🔒 Persistência Local Segura**: Banco de dados SQLite persistido no próprio computador (`caixa.db`). Valores gravados em centavos inteiros (sem erros de arredondamento). Funciona totalmente sem internet, gráficos inclusive.
- **🔔 UX Responsiva & Notificações Toast**: Feedback imediato para ações e confirmação em modal customizado.

---

## 🛠️ Arquitetura & Decisões Técnicas

```
                          ┌───────────────────────────┐
                          │    Interface do Navegador │
                          │  (HTML5 / CSS3 / JS Pure) │
                          └─────────────┬─────────────┘
                                        │ HTTP / JSON REST
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                      Backend Flask (pacote caixa/)                           │
│ ┌──────────────────────────┬─────────────────────────┬────────────────────┐ │
│ │  API Rest (Lançamentos)  │  Dashboard & Analytics  │  Exportador CSV    │ │
│ └────────────┬─────────────┴────────────┬────────────┴──────────┬─────────┘ │
└──────────────│──────────────────────────│───────────────────────│───────────┘
               │                          │                       │
               ▼                          ▼                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          SQLite Database (caixa.db)                          │
│               Índices Otimizados: idx_lancamentos_data & tipo               │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Organização do backend

| Módulo | Responsabilidade |
| :--- | :--- |
| `app.py` | Ponto de entrada (`python app.py`). Lê `CAIXA_HOST`, `CAIXA_PORT`. |
| `caixa/__init__.py` | `create_app()` — monta a aplicação (usado também nos testes). |
| `caixa/api.py` | Rotas REST (`/api/...`). Erros sempre em JSON: `{"erro": "..."}`. |
| `caixa/db.py` | Conexão por requisição e **migrações versionadas** do banco. |
| `caixa/validacao.py` | Conversão/validação de valores, datas e textos. |
| `caixa/categorias.py` | Lista única de categorias usada no formulário e nos filtros. |

### Por que SQLite + Local First?
Para estabelecimentos locais, a infraestrutura deve ser **resiliente a falhas de internet** e **zero manutenção**. O SQLite elimina a complexidade de servidores de banco de dados externos (como PostgreSQL ou MySQL), oferecendo backup extremamente simples (basta copiar o arquivo `caixa.db`) e performance instantânea.

---

## 📑 Documentação da API REST

A aplicação disponibiliza os seguintes endpoints RESTful em formato JSON:

| Método | Endpoint | Descrição | Parâmetros de Query |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/saldo` | Retorna o saldo acumulado total, entradas e saídas totais. | N/A |
| `GET` | `/api/saldo-inicial` | Obtém o saldo inicial configurado. | N/A |
| `POST` | `/api/saldo-inicial` | Define/atualiza o valor do saldo inicial em caixa. | Payload JSON: `{"valor": 500.00}` |
| `GET` | `/api/lancamentos` | Lista lançamentos com suporte a filtros combinados. | `data`, `data_inicio`, `data_fim`, `tipo`, `categoria` |
| `POST` | `/api/lancamentos` | Registra um novo lançamento (responde `201`). | Payload JSON: `{"data", "tipo", "descricao", "valor", "categoria"}` |
| `DELETE`| `/api/lancamentos/<id>` | Remove um lançamento pelo ID. | N/A |
| `GET` | `/api/resumo-dia` | Retorna totais de entradas, saídas e resultado do dia. | `data` (default: hoje) |
| `GET` | `/api/relatorio-mensal` | Retorna agrupamentos analíticos para gráficos. | `mes` (formato YYYY-MM) |
| `GET` | `/api/exportar-csv` | Baixa arquivo CSV com histórico filtrado. | `data`, `data_inicio`, `data_fim`, `tipo`, `categoria` |

Valores monetários trafegam em reais (ex: `12.5`; texto com vírgula, como `"12,50"`, também é aceito). Datas usam `AAAA-MM-DD`. Dados inválidos retornam `400` com a mensagem em `{"erro": "..."}`.

---

## 🚀 Como Rodar o Projeto Localmente

### Pré-requisitos
- Python 3.10+ instalado no computador.

### Passos para Execução:

```bash
# 1. Clonar o repositório
git clone https://github.com/joaopedrofmontrezor/Sistema_Controle_Restaurante.git
cd Sistema_Controle_Restaurante

# 2. (Opcional) Criar e ativar ambiente virtual
python -m venv venv
# No Windows:
venv\Scripts\activate
# No Linux/Mac:
source venv/bin/activate

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Iniciar a aplicação
python app.py
```

Em seguida, acesse no navegador: **`http://localhost:5000`**

Por segurança, o servidor só aceita conexões do próprio computador. Para acessar de outro aparelho da rede (ex: um tablet), inicie com `CAIXA_HOST=0.0.0.0` — lembrando que o sistema não tem login.

#### 🖥️ Scripts de Atalho para Operação no Restaurante:
- **Windows**: Duplo clique em `abrir_sistema_windows.bat`
- **Linux / Mac**: Executar `./abrir_sistema_mac_linux.sh`

Instruções detalhadas para operadores do caixa estão disponíveis em [`docs/COMO-USAR.md`](docs/COMO-USAR.md).

---

## 🧪 Suíte de Testes Automatizados

Os cenários de negócio (saldo, lançamentos, relatórios, CSV), a validação de entradas e a migração de bancos antigos são cobertos por testes com `pytest`.

```bash
# Instalar dependências de desenvolvimento
pip install -r requirements-dev.txt

# Lint e testes (o mesmo que roda no GitHub Actions)
ruff check .
pytest -v
```

Cada teste usa um banco SQLite temporário e isolado, então o `caixa.db` real nunca é tocado.

---

## 🧑‍💻 Guia para Desenvolvimento

- **Mudou o esquema do banco?** Adicione uma nova função ao final de `MIGRACOES` em `caixa/db.py` (nunca edite as antigas). Na próxima inicialização ela é aplicada automaticamente, depois de um backup `caixa-backup-vN-<data>.db` ao lado do banco.
- **Nova categoria?** Edite `caixa/categorias.py`; formulário e filtro são gerados a partir dela.
- **Novo endpoint?** Em `caixa/api.py`, use `get_db()` (a conexão é fechada automaticamente) e as funções de `caixa/validacao.py`; levantar `ErroValidacao` já responde `400` em JSON.
- **Valores monetários** ficam no banco como centavos inteiros (`valor_centavos`). Converta com `para_centavos()` / `para_reais()`.

---

## 📁 Estrutura de Diretórios

```
Sistema_Controle_Restaurante/
├── .github/
│   └── workflows/
│       └── testes.yml          # Pipeline CI/CD GitHub Actions (Python 3.10-3.13)
├── docs/
│   └── COMO-USAR.md            # Manual do usuário para funcionários do restaurante
├── caixa/                      # Pacote da aplicação
│   ├── __init__.py             # create_app()
│   ├── api.py                  # Rotas REST
│   ├── db.py                   # Conexão SQLite e migrações
│   ├── validacao.py            # Validação de entradas
│   ├── categorias.py           # Categorias operacionais
│   ├── static/
│   │   ├── script.js           # Lógica frontend e gráficos
│   │   ├── style.css           # Estilos responsivos
│   │   └── vendor/             # Chart.js local (funciona offline)
│   └── templates/
│       └── index.html          # Interface do usuário
├── tests/
│   ├── conftest.py             # Fixtures (banco temporário por teste)
│   ├── test_app.py             # Regras de negócio da API
│   ├── test_validacao.py       # Validação de entradas e regressões
│   └── test_migracoes.py       # Migração de bancos antigos
├── app.py                      # Ponto de entrada (python app.py)
├── pyproject.toml              # Configuração do pytest e ruff
├── abrir_sistema_windows.bat   # Script de inicialização automática (Windows)
├── abrir_sistema_mac_linux.sh  # Script de inicialização automática (Linux/Mac)
├── requirements.txt            # Dependências de execução (Flask)
├── requirements-dev.txt        # Dependências de desenvolvimento (Pytest, Ruff)
├── LICENSE                     # Licença MIT
└── README.md                   # Documentação do repositório
```

---

## 📄 Licença

Este projeto é distribuído sob a licença **MIT**. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.
