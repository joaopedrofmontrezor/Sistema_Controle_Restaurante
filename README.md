
# Livro Caixa — Sistema de Controle Financeiro para Restaurante

Sistema web simples para substituir o controle de caixa que era feito em
caderno, no dia a dia de um restaurante familiar. Registra entradas e
saídas de dinheiro, mantém o histórico entre os dias e mostra o saldo
de caixa disponível em tempo real.

> Projeto desenvolvido a partir de uma necessidade real: um restaurante
> que controlava tudo em papel e precisava de algo simples, sem custo de
> hospedagem, e que qualquer funcionário conseguisse usar sem
> treinamento.

## Por quê

O negócio já tinha um processo funcionando (o caderno) — o objetivo não
era "reinventar", e sim digitalizar sem adicionar fricção: sem
cadastro complicado, sem depender de internet, sem mensalidade de
sistema de gestão. Rodando localmente com SQLite, o dono só precisa
ligar o computador e abrir o navegador.

## Funcionalidades

- Registro de entradas e saídas de caixa, com categoria e descrição
- Saldo de caixa atualizado automaticamente a cada lançamento
- Histórico consultável por data
- Resumo do dia (total de entradas, saídas e resultado)
- Configuração de saldo inicial (para migrar o valor que já existia no caderno)
- Dados persistidos localmente em SQLite — funcionam offline e sobrevivem a reinicializações do computador

## Tech stack

| Camada         | Tecnologia               |
|----------------|---------------------------|
| Backend        | Python + Flask            |
| Banco de dados | SQLite                    |
| Frontend       | HTML, CSS e JavaScript puro (sem frameworks) |
| Testes         | Pytest                    |

**Por que SQLite:** o sistema roda em um único computador, local, sem
necessidade de múltiplos usuários simultâneos ou acesso remoto — um
banco de arquivo único elimina a necessidade de instalar e manter um
servidor de banco de dados separado, e simplifica o backup (é só um
arquivo).

## Rodando o projeto localmente

```bash
git clone https://github.com/SEU-USUARIO/NOME-DO-REPO.git
cd NOME-DO-REPO
pip install -r requirements.txt
python app.py
```

Depois é só abrir `http://localhost:5000` no navegador.

Instruções detalhadas de instalação e uso (voltadas para quem vai operar
o sistema no dia a dia) estão em [`docs/COMO-USAR.md`](docs/COMO-USAR.md).

## Rodando os testes

```bash
pip install -r requirements-dev.txt
pytest
```

## Estrutura do projeto

```
.
├── app.py                  # backend Flask + rotas da API
├── templates/
│   └── index.html          # interface do sistema
├── static/
│   ├── style.css
│   └── script.js
├── tests/
│   └── test_app.py         # testes automatizados da API
├── docs/
│   └── COMO-USAR.md         # guia operacional para o restaurante
├── requirements.txt
└── requirements-dev.txt
```

## Possíveis evoluções

- Relatórios mensais e gráficos de entrada x saída
- Exportação para Excel/PDF
- Login por funcionário, para saber quem lançou cada movimentação
- Versão multiusuário hospedada na nuvem, caso o restaurante precise de acesso remoto no futuro

