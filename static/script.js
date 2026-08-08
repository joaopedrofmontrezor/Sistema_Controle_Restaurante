const hoje = new Date().toISOString().split("T")[0];

const el = (id) => document.getElementById(id);
const formatarMoeda = (v) =>
  "R$ " + Number(v).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

function formatarDataExibicao(dataISO) {
  const [ano, mes, dia] = dataISO.split("-");
  return `${dia}/${mes}/${ano}`;
}

// ---------- Inicialização ----------
el("data").value = hoje;
el("data-filtro").value = hoje;
el("carimbo-data").textContent = formatarDataExibicao(hoje);

// ---------- Alternar tipo (entrada / saída) ----------
document.querySelectorAll(".btn-tipo").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".btn-tipo").forEach((b) => b.classList.remove("ativo"));
    btn.classList.add("ativo");
    el("tipo").value = btn.dataset.tipo;
  });
});

// ---------- Carregar saldo geral ----------
async function carregarSaldo() {
  const resp = await fetch("/api/saldo");
  const dados = await resp.json();
  const valorEl = el("valor-saldo");
  valorEl.textContent = formatarMoeda(dados.saldo_atual);
  valorEl.classList.toggle("negativo", dados.saldo_atual < 0);
}

// ---------- Carregar resumo do dia atual (hoje, sempre no topo) ----------
async function carregarResumoHoje() {
  const resp = await fetch(`/api/resumo-dia?data=${hoje}`);
  const dados = await resp.json();
  el("resumo-entradas").textContent = formatarMoeda(dados.total_entradas);
  el("resumo-saidas").textContent = formatarMoeda(dados.total_saidas);
  const resultadoEl = el("resumo-resultado");
  resultadoEl.textContent = formatarMoeda(dados.resultado_dia);
  resultadoEl.style.color = dados.resultado_dia < 0 ? "var(--vermelho)" : "var(--tinta-clara)";
}

// ---------- Carregar lista de lançamentos (por data escolhida no filtro) ----------
async function carregarLista() {
  const dataAlvo = el("data-filtro").value || hoje;
  const resp = await fetch(`/api/lancamentos?data=${dataAlvo}`);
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
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="col-hora">${hora}</td>
      <td>${escapeHtml(l.descricao)}</td>
      <td>${l.categoria ? `<span class="tag-categoria">${escapeHtml(l.categoria)}</span>` : ""}</td>
      <td><span class="badge-tipo ${l.tipo}">${l.tipo === "entrada" ? "Entrada" : "Saída"}</span></td>
      <td class="col-valor ${l.tipo}">${l.tipo === "entrada" ? "+" : "−"} ${formatarMoeda(l.valor)}</td>
      <td><button class="btn-excluir" data-id="${l.id}" title="Excluir lançamento">✕</button></td>
    `;
    corpo.appendChild(tr);
  }

  corpo.querySelectorAll(".btn-excluir").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!confirm("Excluir este lançamento?")) return;
      await fetch(`/api/lancamentos/${btn.dataset.id}`, { method: "DELETE" });
      await atualizarTudo();
    });
  });
}

function escapeHtml(texto) {
  const div = document.createElement("div");
  div.textContent = texto;
  return div.innerHTML;
}

async function atualizarTudo() {
  await Promise.all([carregarSaldo(), carregarResumoHoje(), carregarLista()]);
}

// ---------- Envio do formulário ----------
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
    alert("Erro: " + (erro.erro || "não foi possível salvar."));
    return;
  }

  el("descricao").value = "";
  el("valor").value = "";
  el("categoria").value = "";

  // se o lançamento foi feito para a data que está sendo visualizada, atualiza a lista
  if (el("data").value === el("data-filtro").value) {
    await carregarLista();
  }
  await Promise.all([carregarSaldo(), carregarResumoHoje()]);
});

el("data-filtro").addEventListener("change", carregarLista);

// ---------- Modal de saldo inicial ----------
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
  await carregarSaldo();
});

// ---------- Início ----------
atualizarTudo();
