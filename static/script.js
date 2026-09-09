const hoje = new Date().toISOString().split("T")[0];
const mesAtualStr = hoje.slice(0, 7);

const el = (id) => document.getElementById(id);
const formatarMoeda = (v) =>
  "R$ " + Number(v || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

function formatarDataExibicao(dataISO) {
  if (!dataISO) return "";
  const partes = dataISO.split("-");
  if (partes.length !== 3) return dataISO;
  return `${partes[2]}/${partes[1]}/${partes[0]}`;
}


el("data").value = hoje;
el("data-filtro").value = hoje;
el("mes-filtro").value = mesAtualStr;
el("carimbo-data").textContent = formatarDataExibicao(hoje);

let chartFluxo = null;
let chartCategorias = null;
let lancamentoIdParaExcluir = null;


function mostrarToast(mensagem, tipo = "sucesso") {
  const container = el("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast ${tipo === "erro" ? "erro" : ""}`;
  toast.innerHTML = `${tipo === "erro" ? "⚠️" : "✅"} <span>${escapeHtml(mensagem)}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 3000);
}


document.querySelectorAll(".btn-tipo").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".btn-tipo").forEach((b) => b.classList.remove("ativo"));
    btn.classList.add("ativo");
    el("tipo").value = btn.dataset.tipo;
  });
});


document.querySelectorAll(".btn-preset").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tipo = btn.dataset.tipo;
    const categoria = btn.dataset.categoria;
    const desc = btn.dataset.desc;

    document.querySelectorAll(".btn-tipo").forEach((b) => b.classList.remove("ativo"));
    const btnAlvo = document.querySelector(`.btn-tipo[data-tipo="${tipo}"]`);
    if (btnAlvo) btnAlvo.classList.add("ativo");
    el("tipo").value = tipo;

    if (categoria) el("categoria").value = categoria;
    if (desc) el("descricao").value = desc;

    el("valor").focus();
  });
});

async function carregarSaldo() {
  const resp = await fetch("/api/saldo");
  const dados = await resp.json();
  const valorEl = el("valor-saldo");
  valorEl.textContent = formatarMoeda(dados.saldo_atual);
  valorEl.classList.toggle("negativo", dados.saldo_atual < 0);
}

async function carregarResumoHoje() {
  const resp = await fetch(`/api/resumo-dia?data=${hoje}`);
  const dados = await resp.json();
  el("resumo-entradas").textContent = formatarMoeda(dados.total_entradas);
  el("resumo-saidas").textContent = formatarMoeda(dados.total_saidas);
  const resultadoEl = el("resumo-resultado");
  resultadoEl.textContent = formatarMoeda(dados.resultado_dia);
  resultadoEl.style.color = dados.resultado_dia < 0 ? "var(--vermelho)" : "var(--tinta-clara)";
}


async function carregarRelatorioMensal() {
  const mes = el("mes-filtro").value || mesAtualStr;
  const resp = await fetch(`/api/relatorio-mensal?mes=${mes}`);
  const dados = await resp.json();

  el("mes-total-entradas").textContent = formatarMoeda(dados.total_entradas);
  el("mes-total-saidas").textContent = formatarMoeda(dados.total_saidas);
  
  const resultadoEl = el("mes-resultado");
  resultadoEl.textContent = formatarMoeda(dados.resultado_mes);
  resultadoEl.className = `metrica-valor ${dados.resultado_mes < 0 ? "saida" : "entrada"}`;
  
  el("mes-total-qtd").textContent = dados.total_lancamentos;

  renderizarChartFluxo(dados.dias);
  renderizarChartCategorias(dados.categorias_saida);
}

function renderizarChartFluxo(dias) {
  const ctx = el("chart-fluxo-diario").getContext("2d");
  const labels = dias.map((d) => d.data.split("-")[2]); 
  const entradas = dias.map((d) => d.entradas);
  const saidas = dias.map((d) => d.saidas);

  if (chartFluxo) chartFluxo.destroy();

  chartFluxo = new Chart(ctx, {
    type: "bar",
    data: {
      labels: labels.length ? labels : ["Sem lançamentos"],
      datasets: [
        {
          label: "Entradas",
          data: entradas.length ? entradas : [0],
          backgroundColor: "#2F5A40",
          borderRadius: 4,
        },
        {
          label: "Saídas",
          data: saidas.length ? saidas : [0],
          backgroundColor: "#9C3B34",
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "top", labels: { font: { family: "Inter", size: 11 } } },
        tooltip: {
          callbacks: {
            label: (item) => `${item.dataset.label}: ${formatarMoeda(item.raw)}`,
          },
        },
      },
      scales: {
        x: { grid: { display: false } },
        y: {
          ticks: {
            callback: (val) => "R$ " + val,
            font: { family: "IBM Plex Mono", size: 10 },
          },
        },
      },
    },
  });
}

function renderizarChartCategorias(categorias) {
  const ctx = el("chart-categorias-saida").getContext("2d");

  const labels = categorias.length ? categorias.map((c) => c.categoria) : ["Nenhuma saída"];
  const totais = categorias.length ? categorias.map((c) => c.total) : [1];

  const paletaCores = [
    "#9C3B34",
    "#B8862C",
    "#1F3D2B",
    "#5C4033",
    "#708090",
    "#A0522D",
    "#8B0000",
  ];

  if (chartCategorias) chartCategorias.destroy();

  chartCategorias = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: labels,
      datasets: [
        {
          data: totais,
          backgroundColor: categorias.length ? paletaCores.slice(0, labels.length) : ["#E7DFC9"],
          borderWidth: 2,
          borderColor: "#FFFDF8",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { font: { family: "Inter", size: 11 } } },
        tooltip: {
          callbacks: {
            label: (item) => `${item.label}: ${formatarMoeda(item.raw)}`,
          },
        },
      },
    },
  });
}

async function carregarLista() {
  const dataAlvo = el("data-filtro").value;
  const tipo = el("filtro-tipo").value;
  const categoria = el("filtro-categoria").value;

  let url = "/api/lancamentos?1=1";
  if (dataAlvo) url += `&data=${dataAlvo}`;
  if (tipo) url += `&tipo=${tipo}`;
  if (categoria) url += `&categoria=${encodeURIComponent(categoria)}`;

  const resp = await fetch(url);
  const lancamentos = await resp.json();

  const corpo = el("corpo-tabela");
  corpo.innerHTML = "";

  if (lancamentos.length === 0) {
    el("lista-vazia").style.display = "block";
    return;
  }
  el("lista-vazia").style.display = "none";

  for (const l of lancamentos) {
    const hora = l.criado_em.split("T")[1]?.slice(0, 5) || "";
    const dataFormatada = formatarDataExibicao(l.data);
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="col-hora">${dataFormatada} <small style="opacity:0.7;">(${hora})</small></td>
      <td>${escapeHtml(l.descricao)}</td>
      <td>${l.categoria ? `<span class="tag-categoria">${escapeHtml(l.categoria)}</span>` : "-"}</td>
      <td><span class="badge-tipo ${l.tipo}">${l.tipo === "entrada" ? "Entrada" : "Saída"}</span></td>
      <td class="col-valor ${l.tipo}">${l.tipo === "entrada" ? "+" : "−"} ${formatarMoeda(l.valor)}</td>
      <td><button class="btn-excluir" data-id="${l.id}" title="Excluir lançamento">✕</button></td>
    `;
    corpo.appendChild(tr);
  }

  corpo.querySelectorAll(".btn-excluir").forEach((btn) => {
    btn.addEventListener("click", () => {
      lancamentoIdParaExcluir = btn.dataset.id;
      el("modal-confirm-excluir").classList.add("ativo");
    });
  });
}

function escapeHtml(texto) {
  if (!texto) return "";
  const div = document.createElement("div");
  div.textContent = texto;
  return div.innerHTML;
}

async function atualizarTudo() {
  await Promise.all([
    carregarSaldo(),
    carregarResumoHoje(),
    carregarRelatorioMensal(),
    carregarLista(),
  ]);
}

el("form-lancamento").addEventListener("submit", async (e) => {
  e.preventDefault();

  const corpo = {
    data: el("data").value,
    tipo: el("tipo").value,
    descricao: el("descricao").value.trim(),
    categoria: el("categoria").value,
    valor: el("valor").value,
  };

  const resp = await fetch("/api/lancamentos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo),
  });

  if (!resp.ok) {
    const erro = await resp.json();
    mostrarToast("Erro: " + (erro.erro || "não foi possível salvar."), "erro");
    return;
  }

  mostrarToast("Lançamento adicionado com sucesso!");

  el("descricao").value = "";
  el("valor").value = "";
  el("categoria").value = "";

  await atualizarTudo();
});


el("btn-exportar-csv").addEventListener("click", () => {
  const dataAlvo = el("data-filtro").value;
  const tipo = el("filtro-tipo").value;
  const categoria = el("filtro-categoria").value;

  let url = "/api/exportar-csv?1=1";
  if (dataAlvo) url += `&data_inicio=${dataAlvo}&data_fim=${dataAlvo}`;
  if (tipo) url += `&tipo=${tipo}`;
  if (categoria) url += `&categoria=${encodeURIComponent(categoria)}`;

  window.location.href = url;
  mostrarToast("Download do relatório CSV iniciado.");
});


el("data-filtro").addEventListener("change", carregarLista);
el("filtro-tipo").addEventListener("change", carregarLista);
el("filtro-categoria").addEventListener("change", carregarLista);
el("mes-filtro").addEventListener("change", carregarRelatorioMensal);


el("btn-config").addEventListener("click", async () => {
  const resp = await fetch("/api/saldo-inicial");
  const dados = await resp.json();
  el("input-saldo-inicial").value = dados.valor;
  el("modal-config").classList.add("ativo");
});

el("btn-cancelar-config").addEventListener("click", () => {
  el("modal-config").classList.remove("ativo");
});

el("btn-salvar-config").addEventListener("click", async () => {
  const valor = parseFloat(el("input-saldo-inicial").value) || 0;
  await fetch("/api/saldo-inicial", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ valor }),
  });
  el("modal-config").classList.remove("ativo");
  mostrarToast("Saldo inicial em caixa atualizado!");
  await atualizarTudo();
});


el("btn-cancelar-exclusao").addEventListener("click", () => {
  lancamentoIdParaExcluir = null;
  el("modal-confirm-excluir").classList.remove("ativo");
});

el("btn-confirmar-exclusao").addEventListener("click", async () => {
  if (!lancamentoIdParaExcluir) return;
  const resp = await fetch(`/api/lancamentos/${lancamentoIdParaExcluir}`, { method: "DELETE" });
  el("modal-confirm-excluir").classList.remove("ativo");
  
  if (resp.ok) {
    mostrarToast("Lançamento removido com sucesso!");
    await atualizarTudo();
  } else {
    mostrarToast("Não foi possível excluir o registro.", "erro");
  }
  lancamentoIdParaExcluir = null;
});


atualizarTudo();

