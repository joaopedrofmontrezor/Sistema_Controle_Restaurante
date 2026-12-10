"use strict";

// ---------------------------------------------------------------------------
// Utilitários
// ---------------------------------------------------------------------------

const el = (id) => document.getElementById(id);

/** Data local no formato AAAA-MM-DD.
 *  (toISOString() usa UTC: no Brasil, depois das 21h, ele já devolve o dia seguinte.) */
function hojeISO() {
  const d = new Date();
  const mes = String(d.getMonth() + 1).padStart(2, "0");
  const dia = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${mes}-${dia}`;
}

const formatarMoeda = (v) =>
  Number(v || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

function formatarDataExibicao(dataISO) {
  if (!dataISO) return "";
  const partes = dataISO.split("-");
  if (partes.length !== 3) return dataISO;
  return `${partes[2]}/${partes[1]}/${partes[0]}`;
}

function escapeHtml(texto) {
  if (texto === null || texto === undefined) return "";
  const div = document.createElement("div");
  div.textContent = String(texto);
  return div.innerHTML;
}

function mostrarToast(mensagem, tipo = "sucesso") {
  const toast = document.createElement("div");
  toast.className = `toast ${tipo === "erro" ? "erro" : ""}`;
  toast.innerHTML = `${tipo === "erro" ? "⚠️" : "✅"} <span>${escapeHtml(mensagem)}</span>`;
  el("toast-container").appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

/** Chamada à API. Lança Error com a mensagem do servidor em caso de falha. */
async function api(caminho, { method = "GET", corpo, params } = {}) {
  let url = caminho;
  if (params) {
    const query = new URLSearchParams(
      Object.entries(params).filter(([, valor]) => valor !== "" && valor != null)
    ).toString();
    if (query) url += `?${query}`;
  }

  const opcoes = { method };
  if (corpo !== undefined) {
    opcoes.headers = { "Content-Type": "application/json" };
    opcoes.body = JSON.stringify(corpo);
  }

  let resp;
  try {
    resp = await fetch(url, opcoes);
  } catch {
    throw new Error("Sem conexão com o sistema. Verifique se a janela do servidor está aberta.");
  }

  const dados = await resp.json().catch(() => null);
  if (!resp.ok) {
    throw new Error((dados && dados.erro) || `Erro inesperado (${resp.status}).`);
  }
  return dados;
}

const filtrosAtuais = () => ({
  data: el("data-filtro").value,
  tipo: el("filtro-tipo").value,
  categoria: el("filtro-categoria").value,
});

// ---------------------------------------------------------------------------
// Estado inicial
// ---------------------------------------------------------------------------

const hojeInicial = hojeISO();
el("data").value = hojeInicial;
el("data-filtro").value = hojeInicial;
el("mes-filtro").value = hojeInicial.slice(0, 7);

let chartFluxo = null;
let chartCategorias = null;
let lancamentoIdParaExcluir = null;

const CORES = {
  entrada: "#2F5A40",
  saida: "#9C3B34",
  vazio: "#E7DFC9",
  borda: "#FFFDF8",
  categorias: ["#9C3B34", "#B8862C", "#1F3D2B", "#5C4033", "#708090", "#A0522D", "#8B0000"],
};

// ---------------------------------------------------------------------------
// Carregamento dos painéis
// ---------------------------------------------------------------------------

async function carregarSaldo() {
  const dados = await api("/api/saldo");
  const valorEl = el("valor-saldo");
  valorEl.textContent = formatarMoeda(dados.saldo_atual);
  valorEl.classList.toggle("negativo", dados.saldo_atual < 0);
}

async function carregarResumoHoje() {
  const hoje = hojeISO();
  el("carimbo-data").textContent = formatarDataExibicao(hoje);
  const dados = await api("/api/resumo-dia", { params: { data: hoje } });
  el("resumo-entradas").textContent = formatarMoeda(dados.total_entradas);
  el("resumo-saidas").textContent = formatarMoeda(dados.total_saidas);
  const resultadoEl = el("resumo-resultado");
  resultadoEl.textContent = formatarMoeda(dados.resultado_dia);
  resultadoEl.style.color = dados.resultado_dia < 0 ? "var(--vermelho)" : "var(--tinta-clara)";
}

async function carregarRelatorioMensal() {
  const mes = el("mes-filtro").value || hojeISO().slice(0, 7);
  const dados = await api("/api/relatorio-mensal", { params: { mes } });

  el("mes-total-entradas").textContent = formatarMoeda(dados.total_entradas);
  el("mes-total-saidas").textContent = formatarMoeda(dados.total_saidas);
  const resultadoEl = el("mes-resultado");
  resultadoEl.textContent = formatarMoeda(dados.resultado_mes);
  resultadoEl.className = `metrica-valor ${dados.resultado_mes < 0 ? "saida" : "entrada"}`;
  el("mes-total-qtd").textContent = dados.total_lancamentos;

  renderizarChartFluxo(dados.dias);
  renderizarChartCategorias(dados.categorias_saida);
}

async function carregarLista() {
  const lancamentos = await api("/api/lancamentos", { params: filtrosAtuais() });

  const corpo = el("corpo-tabela");
  corpo.innerHTML = "";
  el("lista-vazia").style.display = lancamentos.length === 0 ? "block" : "none";

  for (const l of lancamentos) {
    const hora = l.criado_em.split("T")[1]?.slice(0, 5) || "";
    const ehEntrada = l.tipo === "entrada";
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="col-hora">${formatarDataExibicao(l.data)} <small style="opacity:0.7;">(${hora})</small></td>
      <td>${escapeHtml(l.descricao)}</td>
      <td>${l.categoria ? `<span class="tag-categoria">${escapeHtml(l.categoria)}</span>` : "-"}</td>
      <td><span class="badge-tipo ${ehEntrada ? "entrada" : "saida"}">${ehEntrada ? "Entrada" : "Saída"}</span></td>
      <td class="col-valor ${ehEntrada ? "entrada" : "saida"}">${ehEntrada ? "+" : "−"} ${formatarMoeda(l.valor)}</td>
      <td><button class="btn-excluir" data-id="${Number(l.id)}" title="Excluir lançamento">✕</button></td>
    `;
    corpo.appendChild(tr);
  }
}

/** Recarrega todos os painéis. Um painel com erro não impede os demais. */
async function atualizarTudo() {
  const resultados = await Promise.allSettled([
    carregarSaldo(),
    carregarResumoHoje(),
    carregarRelatorioMensal(),
    carregarLista(),
  ]);
  const falha = resultados.find((r) => r.status === "rejected");
  if (falha) mostrarToast(falha.reason.message, "erro");
}

/** Executa uma carga isolada mostrando o erro (se houver) num toast. */
const comAviso = (fn) => () => fn().catch((e) => mostrarToast(e.message, "erro"));

// ---------------------------------------------------------------------------
// Gráficos
// ---------------------------------------------------------------------------

const chartDisponivel = () => typeof Chart !== "undefined";

function renderizarChartFluxo(dias) {
  if (!chartDisponivel()) return;
  const vazio = dias.length === 0;

  if (chartFluxo) chartFluxo.destroy();
  chartFluxo = new Chart(el("chart-fluxo-diario"), {
    type: "bar",
    data: {
      labels: vazio ? ["Sem lançamentos"] : dias.map((d) => d.data.split("-")[2]),
      datasets: [
        { label: "Entradas", data: vazio ? [0] : dias.map((d) => d.entradas), backgroundColor: CORES.entrada, borderRadius: 4 },
        { label: "Saídas", data: vazio ? [0] : dias.map((d) => d.saidas), backgroundColor: CORES.saida, borderRadius: 4 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "top", labels: { font: { size: 11 } } },
        tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${formatarMoeda(item.raw)}` } },
      },
      scales: {
        x: { grid: { display: false } },
        y: { ticks: { callback: (val) => formatarMoeda(val), font: { size: 10 } } },
      },
    },
  });
}

function renderizarChartCategorias(categorias) {
  if (!chartDisponivel()) return;
  const vazio = categorias.length === 0;

  if (chartCategorias) chartCategorias.destroy();
  chartCategorias = new Chart(el("chart-categorias-saida"), {
    type: "doughnut",
    data: {
      labels: vazio ? ["Nenhuma saída"] : categorias.map((c) => c.categoria),
      datasets: [{
        data: vazio ? [1] : categorias.map((c) => c.total),
        backgroundColor: vazio
          ? [CORES.vazio]
          : categorias.map((_, i) => CORES.categorias[i % CORES.categorias.length]),
        borderWidth: 2,
        borderColor: CORES.borda,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { font: { size: 11 } } },
        tooltip: {
          enabled: !vazio,
          callbacks: { label: (item) => `${item.label}: ${formatarMoeda(item.raw)}` },
        },
      },
    },
  });
}

// ---------------------------------------------------------------------------
// Formulário de lançamento
// ---------------------------------------------------------------------------

function selecionarTipo(tipo) {
  document.querySelectorAll(".btn-tipo").forEach((b) => {
    b.classList.toggle("ativo", b.dataset.tipo === tipo);
  });
  el("tipo").value = tipo;
}

document.querySelectorAll(".btn-tipo").forEach((btn) => {
  btn.addEventListener("click", () => selecionarTipo(btn.dataset.tipo));
});

document.querySelectorAll(".btn-preset").forEach((btn) => {
  btn.addEventListener("click", () => {
    selecionarTipo(btn.dataset.tipo);
    if (btn.dataset.categoria) el("categoria").value = btn.dataset.categoria;
    if (btn.dataset.desc) el("descricao").value = btn.dataset.desc;
    el("valor").focus();
  });
});

el("form-lancamento").addEventListener("submit", async (e) => {
  e.preventDefault();
  const botao = e.submitter || el("form-lancamento").querySelector("[type=submit]");
  if (botao.disabled) return; // evita lançamento duplicado em clique duplo
  botao.disabled = true;

  try {
    await api("/api/lancamentos", {
      method: "POST",
      corpo: {
        data: el("data").value,
        tipo: el("tipo").value,
        descricao: el("descricao").value.trim(),
        categoria: el("categoria").value,
        valor: el("valor").value,
      },
    });
    mostrarToast("Lançamento adicionado com sucesso!");
    el("descricao").value = "";
    el("valor").value = "";
    el("categoria").value = "";
    await atualizarTudo();
  } catch (erro) {
    mostrarToast(`Erro: ${erro.message}`, "erro");
  } finally {
    botao.disabled = false;
  }
});

// ---------------------------------------------------------------------------
// Filtros e exportação
// ---------------------------------------------------------------------------

el("data-filtro").addEventListener("change", comAviso(carregarLista));
el("filtro-tipo").addEventListener("change", comAviso(carregarLista));
el("filtro-categoria").addEventListener("change", comAviso(carregarLista));
el("mes-filtro").addEventListener("change", comAviso(carregarRelatorioMensal));

el("btn-exportar-csv").addEventListener("click", () => {
  const params = new URLSearchParams(
    Object.entries(filtrosAtuais()).filter(([, valor]) => valor)
  ).toString();
  window.location.href = `/api/exportar-csv${params ? `?${params}` : ""}`;
  mostrarToast("Download do relatório CSV iniciado.");
});

// ---------------------------------------------------------------------------
// Modais
// ---------------------------------------------------------------------------

const abrirModal = (id) => el(id).classList.add("ativo");
const fecharModal = (id) => el(id).classList.remove("ativo");

function fecharModalExclusao() {
  lancamentoIdParaExcluir = null;
  fecharModal("modal-confirm-excluir");
}

document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  fecharModal("modal-config");
  fecharModalExclusao();
});

el("btn-config").addEventListener("click", async () => {
  try {
    const dados = await api("/api/saldo-inicial");
    el("input-saldo-inicial").value = dados.valor;
    abrirModal("modal-config");
    el("input-saldo-inicial").focus();
  } catch (erro) {
    mostrarToast(erro.message, "erro");
  }
});

el("btn-cancelar-config").addEventListener("click", () => fecharModal("modal-config"));

el("btn-salvar-config").addEventListener("click", async () => {
  try {
    await api("/api/saldo-inicial", {
      method: "POST",
      corpo: { valor: el("input-saldo-inicial").value || 0 },
    });
    fecharModal("modal-config");
    mostrarToast("Saldo inicial em caixa atualizado!");
    await atualizarTudo();
  } catch (erro) {
    mostrarToast(`Erro: ${erro.message}`, "erro");
  }
});

// Delegação: um único listener atende todos os botões de excluir da tabela
el("corpo-tabela").addEventListener("click", (e) => {
  const botao = e.target.closest(".btn-excluir");
  if (!botao) return;
  lancamentoIdParaExcluir = botao.dataset.id;
  abrirModal("modal-confirm-excluir");
});

el("btn-cancelar-exclusao").addEventListener("click", fecharModalExclusao);

el("btn-confirmar-exclusao").addEventListener("click", async () => {
  if (!lancamentoIdParaExcluir) return;
  const id = lancamentoIdParaExcluir;
  fecharModalExclusao();
  try {
    await api(`/api/lancamentos/${id}`, { method: "DELETE" });
    mostrarToast("Lançamento removido com sucesso!");
    await atualizarTudo();
  } catch (erro) {
    mostrarToast(`Não foi possível excluir: ${erro.message}`, "erro");
  }
});

// ---------------------------------------------------------------------------

if (!chartDisponivel()) {
  mostrarToast("Gráficos indisponíveis: biblioteca Chart.js não carregou.", "erro");
}
atualizarTudo();
