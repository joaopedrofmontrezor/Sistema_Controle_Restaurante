# 📖 Guia Operacional — Sistema de Caixa do Restaurante

Sistema simples e completo para controlar, no dia a dia, todas as movimentações financeiras de dinheiro no restaurante, consultar relatórios mensais em gráficos e exportar dados para a contabilidade.

Os dados ficam salvos de forma segura em um único arquivo (`caixa.db`) na pasta do sistema.
Isso significa: **pode desligar o computador tranquilo** — quando ligar de novo e abrir o sistema, todo o histórico continua lá.

---

## 1. Instalação (apenas na primeira vez)

Você precisará do **Python** instalado no computador do restaurante:

1. Baixe o Python em: [https://www.python.org/downloads/](https://www.python.org/downloads/)
   - No instalador do Windows, marque obrigatoriamente a caixinha **"Add Python to PATH"** antes de clicar em instalar.
2. Copie a pasta do projeto para o computador do restaurante (ex: Área de Trabalho).
3. Abra o Prompt de Comando (Windows) ou Terminal (Mac/Linux), acesse a pasta do sistema e rode:

   ```bash
   pip install -r requirements.txt
   ```

Pronto, a instalação está concluída.

---

## 2. Uso no Dia a Dia

### Windows

Dê duplo clique no arquivo **`abrir_sistema_windows.bat`**.
O sistema abrirá automaticamente o navegador na tela do caixa. Mantenha a janela preta aberta enquanto estiver utilizando o sistema.

### Mac / Linux

Dê duplo clique em **`abrir_sistema_mac_linux.sh`** (ou rode `./abrir_sistema_mac_linux.sh` no Terminal).

### Para Fechar o Expediente

Feche a janela do navegador e a janela preta do terminal. Todos os lançamentos são gravados instantaneamente a cada clique — não há necessidade de salvar nada manualmente antes de desligar.

---

## 3. Funcionalidades do Sistema

- **Caixa Disponível Acumulado**: Saldo total em dinheiro vivo considerando todas as entradas, saídas e o saldo inicial configurado.
- **Novo Lançamento**:
  - Selecione **+ Entrada** ou **− Saída**.
  - Informe a **Data**, **Valor** e a **Descrição** (ex: "Venda do almoço", "Compra de carne").
  - Selecione a **Categoria** para organizar os gastos.
- **Atalhos Rápidos**:
  - Clique em **🍽️ Almoço**, **🛵 Delivery** ou **🥬 Insumos** no topo do formulário para preencher os campos instantaneamente.
- **Relatório & Dashboard Mensal**:
  - Escolha o mês desejado no campo "Mês" para visualizar o gráfico de **Fluxo de Caixa Diário** (comparação entre entradas e saídas) e a **Distribuição de Despesas por Categoria** (gráfico de rosca).
- **Filtros & Busca**:
  - Na lista de lançamentos, filtre por Tipo (Entradas/Saídas), Categoria específica ou por Data.
- **Exportação CSV para Excel**:
  - Clique em **📥 Exportar CSV** para baixar um relatório completo formatado em formato CSV compatível com Excel e Google Sheets.
- **Ajustar Saldo Inicial**:
  - Clique em **⚙️ Saldo Inicial**, no topo da página, para registrar o valor que já existia em caixa no primeiro dia de uso do sistema.

---

## 4. Backup dos Dados (Recomendado)

Recomenda-se realizar backups periódicos do arquivo **`caixa.db`** (salvando-o em um pen-drive, e-mail ou nuvem). Ele armazena todo o histórico do caixa do restaurante. Em caso de troca de computador, basta mover este arquivo para a pasta do sistema no novo computador.

Quando o sistema é atualizado para uma versão nova, ele faz sozinho uma cópia de segurança do banco antes de qualquer mudança, com nome parecido com `caixa-backup-v0-20261210-135503.db`, na mesma pasta. Depois de conferir que tudo está certo, essas cópias podem ser guardadas em outro lugar ou apagadas.
