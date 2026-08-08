# Sistema de Caixa — Restaurante

Sistema simples para controlar, todo dia, quanto entrou e quanto saiu de
dinheiro no restaurante, e saber sempre quanto tem de caixa disponível.

Os dados ficam gravados em um arquivo (`caixa.db`) na pasta do sistema.
Isso significa: **pode desligar o computador tranquilo** — quando ligar
de novo e abrir o sistema, todo o histórico continua lá, exatamente como
estava.

---

## 1. Instalação (só precisa fazer uma vez)

Você vai precisar ter o **Python** instalado no computador do restaurante.

1. Baixe o Python em: https://www.python.org/downloads/
   - No instalador do Windows, marque a caixinha **"Add Python to PATH"**
     antes de clicar em instalar.
2. Copie a pasta inteira `restaurante-caixa` para o computador do
   restaurante (pode ser para a Área de Trabalho, por exemplo).
3. Abra o "Prompt de Comando" (Windows) ou "Terminal" (Mac), navegue até
   a pasta e rode:

   ```
   pip install -r requirements.txt
   ```

   (no Mac/Linux pode ser `pip3` em vez de `pip`)

Pronto, a instalação está feita.

---

## 2. Uso do dia a dia

### Windows
Dê duplo clique no arquivo **`abrir_sistema_windows.bat`**.
Uma janela preta vai abrir (é o "motor" do sistema — não feche ela
enquanto estiver usando) e o navegador vai abrir sozinho com o sistema.

### Mac / Linux
Dê duplo clique em **`abrir_sistema_mac_linux.sh`** (ou rode
`./abrir_sistema_mac_linux.sh` pelo terminal). Na primeira vez talvez
seja preciso rodar `chmod +x abrir_sistema_mac_linux.sh` para liberar a
permissão de execução.

### Para fechar
Quando terminar o expediente, é só fechar a janela preta do terminal
(ou apertar Ctrl+C nela) e desligar o computador normalmente. Os dados
já estão salvos automaticamente a cada lançamento — não precisa "salvar"
nada manualmente.

### No dia seguinte
Ligue o computador e abra o sistema do mesmo jeito (duplo clique). Tudo
que foi lançado nos dias anteriores estará lá, e o "Caixa disponível"
já vai mostrar o valor atualizado.

---

## 3. Como usar o sistema

- **Caixa disponível**: é o saldo total, considerando tudo que já entrou
  e saiu desde que vocês começaram a usar o sistema (mais o "caixa
  inicial", se vocês informarem — ver abaixo).
- **Novo lançamento**: toda vez que entrar ou sair dinheiro, é só
  escolher "Entrada" ou "Saída", preencher o valor e uma descrição
  curta (ex: "Venda do almoço", "Compra de gás", "Pagamento do
  fornecedor de carne") e clicar em "Lançar no caixa".
- **Lançamentos do dia**: mostra tudo o que foi lançado no dia
  selecionado. Dá pra trocar a data lá em cima da lista para consultar
  dias anteriores.
- **Ajustar caixa inicial**: se, no dia que vocês começarem a usar o
  sistema, já existir algum dinheiro em caixa (o que estava anotado no
  caderno), informem esse valor uma vez em "Ajustar caixa inicial" lá
  embaixo da página. Isso garante que o saldo mostrado bate com a
  realidade.

---

## 4. Tecnologias usadas (e por quê)

- **Python + Flask**: um "servidor" bem leve que roda no próprio
  computador do restaurante, sem precisar de internet nem de hospedar
  nada em site nenhum.
- **SQLite**: banco de dados que é só um arquivo (`caixa.db`) salvo na
  pasta do sistema. Não precisa instalar nenhum banco de dados separado
  — é o mesmo tipo de banco usado, por exemplo, dentro de apps de
  celular. Ótimo para esse cenário de "um computador, dados locais".
  Não é necessário e nem recomendado hospedar isso em um site por
  enquanto — funciona 100% localmente, sem depender de internet.
- **HTML/CSS/JavaScript**: a tela que vocês veem e usam no navegador.

Se no futuro o restaurante quiser acessar o sistema de mais de um
computador ao mesmo tempo (ex: caixa e escritório), ou acessar de fora
do restaurante, aí sim valeria pensar em hospedar o sistema em um
servidor na nuvem — mas para o uso atual (um computador, uso local),
isso não é necessário.

---

## 5. Backup (recomendado)

De vez em quando, copie o arquivo **`caixa.db`** para um pen-drive, HD
externo, e-mail ou Google Drive/Dropbox. Ele é só um arquivo e contém
*todo* o histórico do caixa. Se o computador quebrar, basta colocar esse
arquivo de volta na pasta do sistema (substituindo o `caixa.db` antigo)
em um computador novo com o sistema instalado, que tudo volta ao normal.
