const statusEl = document.querySelector("#status");
const authEl = document.querySelector("#auth");
const lobbyEl = document.querySelector("#lobby");
const jogoEl = document.querySelector("#jogo");
const logEl = document.querySelector("#log");
const fichaDialog = document.querySelector("#ficha-dialog");
let token = localStorage.getItem("token") || "";
let sagaId = "";
let fichaAtual = null;
let buildConhecido = null;
let origemBuildFicha = "";
let referenciaFicha = null;
let referenciaConteudo = null;

function say(text) {
  statusEl.textContent = text || "";
}

function renderizarReferencias(resultados, raiz, escolher) {
  raiz.replaceChildren();
  if (!resultados.length) {
    const empty = document.createElement("p");
    empty.className = "muted";
    empty.textContent = "Nenhum personagem encontrado.";
    raiz.append(empty);
    return;
  }
  resultados.forEach((referencia) => {
    const card = document.createElement("article");
    card.className = "reference-card";
    const nome = document.createElement("strong");
    nome.textContent = referencia.nome;
    const obras = document.createElement("p");
    obras.textContent = (referencia.obras || []).map((obra) => obra.titulo).join(" · ")
      || "Obra não informada";
    const link = document.createElement("a");
    link.href = referencia.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Abrir no AniList";
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Vincular referência";
    button.addEventListener("click", () => escolher(referencia));
    card.append(nome, obras, link, button);
    raiz.append(card);
  });
}

async function buscarReferenciasAnilist(query) {
  const result = await api("/api/referencias/anilist?q=" + encodeURIComponent(query));
  return result.resultados || [];
}

async function carregarBiblioteca() {
  const contents = await api("/api/biblioteca");
  const list = document.querySelector("#biblioteca-lista");
  list.replaceChildren();
  contents.forEach((content) => {
    const card = document.createElement("article");
    card.className = "card";
    const title = document.createElement("h3");
    title.textContent = (content.tipo === "item" ? "Item · " : "Habilidade · ") + content.nome;
    const summary = document.createElement("p");
    summary.textContent = content.resumo;
    const effect = document.createElement("p");
    effect.textContent = content.efeito;
    const status = document.createElement("small");
    status.className = "muted";
    status.textContent = "Rascunho privado · efeito não executado pelo motor";
    card.append(title, summary, effect, status);
    if (content.referenciaAnilistId) {
      const source = document.createElement("a");
      source.href = "https://anilist.co/character/" + encodeURIComponent(content.referenciaAnilistId);
      source.target = "_blank";
      source.rel = "noopener noreferrer";
      source.textContent = "Referência AniList";
      card.append(source);
    }
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Excluir";
    remove.addEventListener("click", async () => {
      try {
        await api("/api/biblioteca/" + encodeURIComponent(content.id), { method: "DELETE" });
        await carregarBiblioteca();
      } catch (error) {
        say(error.message);
      }
    });
    card.append(remove);
    list.append(card);
  });
}

async function api(path, options = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  if (token) headers.Authorization = "Bearer " + token;
  const response = await fetch(path, Object.assign({}, options, { headers }));
  const type = response.headers.get("content-type") || "";
  if (type.includes("text/event-stream")) return response;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.mensagem || "Falha na requisição.");
    error.data = data;
    error.status = response.status;
    throw error;
  }
  return data;
}

function atributos() {
  const names = ["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"];
  const values = {};
  names.forEach((name) => {
    values[name] = Number(document.getElementById(name).value);
  });
  return values;
}

let bonusOrigem = { forca: 2, agilidade: 1 };
let fichaRevisada = false;

function invalidarRevisao() {
  if (!fichaRevisada) return;
  fichaRevisada = false;
  document.querySelector("#quero-revisao").hidden = true;
  document.querySelector("#confirmar-ficha").textContent = "Revisar ficha";
}

function dadosPersonagem() {
  return {
    nome: document.querySelector("#nome").value,
    origem: document.querySelector("#origem").value,
    origemId: document.querySelector("#origem-id").value,
    arquetipo: document.querySelector("#classe").selectedOptions[0].textContent,
    classe: document.querySelector("#classe").value,
    subclasse: document.querySelector("#subclasse").value,
    raca: document.querySelector("#raca").value,
    via: document.querySelector("#traco").value === "nulo" ? "" : document.querySelector("#via").value,
    traco: document.querySelector("#traco").value,
    variante: document.querySelector("#variante").hidden ? "" : document.querySelector("#variante").value,
    conceito: document.querySelector("#conceito").value,
    atributos: atributos(),
    bonusOrigem: bonusOrigem,
    buildId: buildConhecido ? buildConhecido.id : "",
    referenciaAnilistId: referenciaFicha ? referenciaFicha.id : "",
  };
}

function estadoBuildAtual() {
  const body = dadosPersonagem();
  return {
    raca: body.raca,
    variante: body.variante,
    origemId: body.origemId,
    classe: body.classe,
    subclasse: body.subclasse,
    via: body.via,
    traco: body.traco,
    conceito: body.conceito,
    atributos: body.atributos,
    bonusOrigem: Object.keys(bonusOrigem).sort().map((name) => [name, bonusOrigem[name]]),
  };
}

function atualizarAvisoBuild() {
  const warning = document.querySelector("#build-warning");
  warning.hidden = !buildConhecido
    || !buildConhecido.snapshot
    || JSON.stringify(estadoBuildAtual()) === JSON.stringify(buildConhecido.snapshot);
}

function renderizarMarcosSaga(marcos) {
  const section = document.querySelector("#quero-marcos");
  const list = document.querySelector("#quero-marcos-list");
  list.replaceChildren();
  (marcos || []).forEach((milestone) => {
    const item = document.createElement("li");
    const heading = document.createElement("strong");
    heading.textContent = (milestone.bloqueado ? "Bloqueado · " : "")
      + "Nível " + milestone.nivel + " — " + milestone.habilidade;
    const condition = document.createElement("small");
    condition.textContent = milestone.descricao;
    item.append(heading, condition);
    list.append(item);
  });
  section.hidden = !list.childElementCount;
}

function renderizarDetalhamento(detalhamento, raiz) {
  const atributosLista = raiz.querySelector("[data-detalhamento-atributos]");
  const estatisticasLista = raiz.querySelector("[data-detalhamento-estatisticas]");
  const periciasLista = raiz.querySelector("[data-detalhamento-pericias]");
  atributosLista.replaceChildren();
  (detalhamento.atributos || []).forEach((atributo) => {
    const item = document.createElement("li");
    const valor = document.createElement("strong");
    valor.textContent = atributo.nome + " " + atributo.total;
    const fontes = document.createElement("small");
    fontes.textContent = atributo.resumo;
    item.append(valor, fontes);
    atributosLista.append(item);
  });
  estatisticasLista.replaceChildren();
  (detalhamento.estatisticas || []).forEach((estatistica) => {
    const item = document.createElement("li");
    const valor = document.createElement("strong");
    valor.textContent = estatistica.valor == null
      ? estatistica.nome
      : estatistica.nome + " " + estatistica.valor;
    const formula = document.createElement("small");
    formula.textContent = estatistica.formula;
    item.append(valor, formula);
    estatisticasLista.append(item);
  });
  periciasLista.replaceChildren();
  (detalhamento.pericias || []).forEach((pericia) => {
    const item = document.createElement("li");
    item.textContent = pericia.nome + " — fonte: " + pericia.fontes.join(", ");
    periciasLista.append(item);
  });
  if (!periciasLista.childElementCount) {
    const item = document.createElement("li");
    item.textContent = "Nenhuma perícia proficiente.";
    periciasLista.append(item);
  }
}

function custoCompra(values = atributos()) {
  const costs = catalogo ? catalogo.custosAtributos : {};
  return Object.values(values).reduce((sum, value) => {
    const cost = costs[String(value)];
    return sum + (Number.isInteger(value) && cost !== undefined ? cost : Number.POSITIVE_INFINITY);
  }, 0);
}

function bonusOrigemValido() {
  const origin = catalogo && catalogo.origens.find(
    (item) => item.id === document.querySelector("#origem-id").value
  );
  if (!origin) return false;
  const entries = Object.entries(bonusOrigem);
  if (entries.some(([name, value]) => !origin.atributos.includes(name) || ![1, 2].includes(value))) {
    return false;
  }
  const amounts = entries.map(([, value]) => value).sort((a, b) => b - a).join(",");
  return amounts === "2,1" || (origin.bonusTresUm && amounts === "1,1,1");
}

function atualizarPontos() {
  const budget = catalogo ? catalogo.orcamentoAtributos : 0;
  const cost = custoCompra();
  const validAttributes = Number.isFinite(cost) && cost <= budget;
  document.querySelector("#pontos").textContent = Number.isFinite(cost)
    ? "Pontos restantes: " + (budget - cost)
    : "Pontos restantes: inválido";
  document.querySelectorAll("[data-step][data-dir='1']").forEach((button) => {
    const input = document.getElementById(button.dataset.step);
    const next = Number(input.value) + 1;
    const nextCost = custoCompra({ ...atributos(), [button.dataset.step]: next });
    button.disabled = next > 15 || !Number.isFinite(nextCost) || nextCost > budget;
  });
  document.querySelectorAll("[data-step][data-dir='-1']").forEach((button) => {
    button.disabled = Number(document.getElementById(button.dataset.step).value) <= 8;
  });
  document.querySelectorAll("[data-bonus]").forEach((button) => {
    button.textContent = "+" + (bonusOrigem[button.dataset.bonus] || 0);
    const origin = catalogo && catalogo.origens.find(
      (item) => item.id === document.querySelector("#origem-id").value
    );
    button.disabled = !origin || !origin.atributos.includes(button.dataset.bonus);
  });
  document.querySelector("#confirmar-ficha").disabled = !validAttributes || !bonusOrigemValido();
}

document.querySelectorAll("[data-attr]").forEach((input) => {
  input.addEventListener("input", atualizarPontos);
});

let catalogo = null;
let efeitoDomSingular = null;

function preencherSelecao(select, items, label) {
  select.replaceChildren();
  items.forEach((item) => {
    const option = document.createElement("option");
    option.value = typeof item === "string" ? item : item.id;
    const name = label(item);
    option.textContent = name;
    if (item && typeof item === "object") option.dataset.summary = item.resumo || "";
    select.append(option);
  });
}

function resumoOpcao(type, item) {
  if (type === "traco" && item && typeof item === "object"
      && item.id === "dom_singular" && efeitoDomSingular) {
    return "Benefício: " + efeitoDomSingular.beneficio + " Custo: " + efeitoDomSingular.custo;
  }
  return item && typeof item === "object" ? item.resumo || "" : "";
}

function renderCatalogPicker(type, items) {
  const picker = document.querySelector(`[data-picker-for="${type}"]`);
  const select = document.getElementById(type);
  const options = picker.querySelector(".catalog-options");
  options.replaceChildren();
  items.forEach((item) => {
    const value = typeof item === "string" ? item : item.id;
    const name = typeof item === "string" ? item : item.nome;
    const card = document.createElement("article");
    card.className = "catalog-option";
    card.dataset.value = value;
    card.setAttribute("aria-current", select.value === value ? "true" : "false");
    const title = document.createElement("h4");
    title.textContent = name;
    card.append(title);
    const summaryText = resumoOpcao(type, item);
    if (summaryText) {
      const summary = document.createElement("p");
      summary.textContent = summaryText;
      card.append(summary);
    }
    const preview = document.createElement("ul");
    preview.className = "catalog-preview";
    preview.setAttribute("aria-live", "polite");
    card.addEventListener("click", () => previewCatalogChoice(type, item, preview));
    const choose = document.createElement("button");
    choose.type = "button";
    choose.textContent = "Escolher";
    choose.addEventListener("focus", () => previewCatalogChoice(type, item, preview));
    choose.addEventListener("click", (event) => {
      event.stopPropagation();
      select.value = value;
      select.dispatchEvent(new Event("change", { bubbles: true }));
      picker.querySelector("summary").textContent = "Selecionado: " + name;
      picker.open = false;
      renderCatalogPicker(type, items);
    });
    card.append(preview, choose);
    options.append(card);
  });
  const selected = items.find((item) =>
    (typeof item === "string" ? item : item.id) === select.value
  );
  const selectedSummary = document.querySelector(`[data-selected-summary-for="${type}"]`);
  if (selectedSummary) {
    selectedSummary.textContent = selected ? resumoOpcao(type, selected) : "";
  }
  picker.querySelector("summary").textContent = selected
    ? "Selecionado: " + (typeof selected === "string" ? selected : selected.nome)
    : "Ver opções";
}

async function previewCatalogChoice(type, item, previewElement) {
  const body = dadosPersonagem();
  const value = typeof item === "string" ? item : item.id;
  const name = typeof item === "string" ? item : item.nome;
  if (type === "origem-id") {
    body.origemId = value;
    body.origem = name;
    body.bonusOrigem = null;
  } else if (type === "classe") {
    body.classe = value;
    body.arquetipo = name;
    body.subclasse = item.subclasses[0];
  } else if (type === "subclasse") {
    body.subclasse = value;
  } else if (type === "raca") {
    body.raca = value;
  } else if (type === "via") {
    body.via = value;
  } else if (type === "traco") {
    body.traco = value;
  }
  try {
    const result = await api("/api/personagens/detalhamento", {
      method: "POST",
      body: JSON.stringify(body),
    });
    previewElement.replaceChildren();
    const changed = (result.previsaoAtributos || []).filter(
      (attribute) => attribute.antes !== attribute.depois
    );
    if (!changed.length) {
      const itemLine = document.createElement("li");
      itemLine.textContent = "Atributos sem alteração para esta opção.";
      previewElement.append(itemLine);
      return;
    }
    changed.forEach((attribute) => {
      const itemLine = document.createElement("li");
      itemLine.textContent = `${attribute.nome} ${attribute.antes} → ${attribute.depois}`;
      previewElement.append(itemLine);
    });
  } catch (error) {
    previewElement.textContent = error.message;
  }
}

async function prepararCatalogo(signal) {
  if (!catalogo) catalogo = await api("/api/catalogo", signal ? { signal } : {});
  preencherSelecao(document.querySelector("#raca"), catalogo.racas, (item) => item.nome);
  preencherSelecao(document.querySelector("#origem-id"), catalogo.origens, (item) => item.nome);
  preencherSelecao(document.querySelector("#classe"), catalogo.classes, (item) => item.nome);
  preencherSelecao(document.querySelector("#via"), [{ id: "", nome: "Sem Via", resumo: "Sem atributo principal ou fraqueza de Via." }, ...catalogo.vias], (item) => item.nome);
  preencherSelecao(document.querySelector("#traco"), [{ id: "", nome: "Nenhum", resumo: "Sem benefício ou custo adicional." }, ...catalogo.tracos], (item) => item.nome);
  sincronizarClasse();
  sincronizarOrigem();
  sincronizarRaca();
  renderCatalogPicker("raca", catalogo.racas);
  renderCatalogPicker("origem-id", catalogo.origens);
  renderCatalogPicker("classe", catalogo.classes);
  renderCatalogPicker("via", [{ id: "", nome: "Sem Via", resumo: "Sem atributo principal ou fraqueza de Via." }, ...catalogo.vias]);
  renderCatalogPicker("traco", [{ id: "", nome: "Nenhum", resumo: "Sem benefício ou custo adicional." }, ...catalogo.tracos]);
  atualizarPontos();
}

function sincronizarClasse() {
  const classe = catalogo.classes.find((item) => item.id === document.querySelector("#classe").value);
  const subclasses = classe.subclasseDetalhes || [];
  preencherSelecao(document.querySelector("#subclasse"), subclasses, (item) => item.nome);
  renderCatalogPicker("subclasse", subclasses);
}

function sincronizarOrigem() {
  const origem = catalogo.origens.find((item) => item.id === document.querySelector("#origem-id").value);
  document.querySelector("#origem").value = origem.nome;
  bonusOrigem = Object.assign({}, origem.bonusAtributos);
  renderCatalogPicker("origem-id", catalogo.origens);
  atualizarPontos();
}

function sincronizarRaca() {
  const raca = catalogo.racas.find((item) => item.id === document.querySelector("#raca").value);
  const select = document.querySelector("#variante");
  select.replaceChildren();
  (raca.variantes || ["—"]).forEach((nome) => {
    const option = document.createElement("option");
    option.value = nome;
    option.textContent = nome;
    select.append(option);
  });
  select.hidden = !raca.variantes;
  select.previousElementSibling.hidden = !raca.variantes;
}

document.querySelector("#classe").addEventListener("change", sincronizarClasse);
document.querySelector("#origem-id").addEventListener("change", sincronizarOrigem);
document.querySelector("#raca").addEventListener("change", sincronizarRaca);
document.querySelectorAll("select.catalog-choice").forEach((select) => {
  select.addEventListener("change", () => {
    const type = select.id;
    let items = [];
    if (type === "raca") items = catalogo.racas;
    else if (type === "origem-id") items = catalogo.origens;
    else if (type === "classe") items = catalogo.classes;
    else if (type === "subclasse") {
      const classe = catalogo.classes.find((item) => item.id === document.querySelector("#classe").value);
      items = classe ? classe.subclasseDetalhes : [];
    } else if (type === "via") {
      items = [{ id: "", nome: "Sem Via", resumo: "Sem atributo principal ou fraqueza de Via." }, ...catalogo.vias];
    } else if (type === "traco") {
      items = [{ id: "", nome: "Nenhum", resumo: "Sem benefício ou custo adicional." }, ...catalogo.tracos];
      if (select.value !== "dom_singular") efeitoDomSingular = null;
    }
    renderCatalogPicker(type, items);
  });
});

document.querySelectorAll("[data-bonus]").forEach((button) => {
  button.addEventListener("click", () => {
    const origem = catalogo.origens.find((item) => item.id === document.querySelector("#origem-id").value);
    if (!origem.atributos.includes(button.dataset.bonus)) return;
    const current = bonusOrigem[button.dataset.bonus] || 0;
    const next = current === 2 ? 0 : current + 1;
    if (next === 2) {
      Object.keys(bonusOrigem).forEach((name) => {
        if (bonusOrigem[name] === 2) delete bonusOrigem[name];
      });
    }
    if (next) bonusOrigem[button.dataset.bonus] = next;
    else delete bonusOrigem[button.dataset.bonus];
    invalidarRevisao();
    atualizarPontos();
    atualizarAvisoBuild();
  });
});

document.querySelector("#quero").addEventListener("click", async () => {
  const button = document.querySelector("#quero");
  const label = button.textContent;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 135000);
  button.disabled = true;
  button.textContent = "Carregando sugestão...";
  try {
    if (!catalogo) await prepararCatalogo(controller.signal);
    const data = await api("/api/quero", {
      method: "POST",
      signal: controller.signal,
      body: JSON.stringify({
        texto: "quero ser " + document.querySelector("#quero-texto").value,
        referenciaAnilistId: referenciaFicha ? String(referenciaFicha.id) : "",
      }),
    });
    document.querySelector("#nome").value = data.nome;
    document.querySelector("#conceito").value = data.conceito || "";
    document.querySelector("#raca").value = data.raca;
    document.querySelector("#raca").dispatchEvent(new Event("change", { bubbles: true }));
    if (data.variante) document.querySelector("#variante").value = data.variante;
    document.querySelector("#classe").value = data.classe;
    sincronizarClasse();
    renderCatalogPicker("classe", catalogo.classes);
    document.querySelector("#subclasse").value = data.subclasse;
    if (data.origemId) {
      document.querySelector("#origem-id").value = data.origemId;
      sincronizarOrigem();
    }
    document.querySelector("#via").value = data.via || "";
    document.querySelector("#via").dispatchEvent(new Event("change", { bubbles: true }));
    efeitoDomSingular = data.efeitoTraco || null;
    document.querySelector("#traco").value = data.traco || "";
    document.querySelector("#traco").dispatchEvent(new Event("change", { bubbles: true }));
    Object.entries(data.atributosIniciais || {}).forEach(([name, value]) => {
      const input = document.getElementById(name);
      if (input) input.value = String(value);
    });
    renderizarMarcosSaga(data.marcosSaga);
    buildConhecido = data.buildId ? { id: data.buildId, snapshot: null } : null;
    origemBuildFicha = data.origemBuild || "Sugerida pelo narrador (sem referência)";
    if (buildConhecido) buildConhecido.snapshot = estadoBuildAtual();
    invalidarRevisao();
    atualizarPontos();
    atualizarAvisoBuild();
    const singular = data.efeitoTraco
      ? " Dom Singular: " + data.efeitoTraco.beneficio + " Custo: " + data.efeitoTraco.custo
      : "";
    document.querySelector("#quero-resultado").textContent = "Sugestão: " + data.nome + ". " + origemBuildFicha + "." + singular + " O nome pedido não entra na ficha.";
  } catch (error) {
    say(error.name === "AbortError"
      ? "A sugestão excedeu o tempo limite. Tente novamente."
      : error.message);
  } finally {
    clearTimeout(timeout);
    button.disabled = false;
    button.textContent = label;
  }
});

document.querySelector("#ficha").addEventListener("input", () => {
  invalidarRevisao();
  atualizarAvisoBuild();
});
document.querySelector("#ficha").addEventListener("change", () => {
  invalidarRevisao();
  atualizarAvisoBuild();
});

document.querySelectorAll("[data-step]").forEach((button) => {
  button.addEventListener("click", () => {
    const input = document.getElementById(button.dataset.step);
    const next = Number(input.value) + Number(button.dataset.dir);
    if (next < 8 || next > 15) return;
    input.value = String(next);
    invalidarRevisao();
    atualizarPontos();
    atualizarAvisoBuild();
  });
});

async function entrar(path) {
  const data = await api(path, {
    method: "POST",
    body: JSON.stringify({
      usuario: document.querySelector("#usuario").value.trim(),
      senha: document.querySelector("#senha").value,
    }),
  });
  token = data.token;
  localStorage.setItem("token", token);
  say("");
  await abrirJogo(data.jogador);
}

document.querySelector("#auth-form").addEventListener("submit", (event) => {
  event.preventDefault();
  entrar("/api/entrar").catch((error) => say(error.message));
});

document.querySelector("#cadastrar").addEventListener("click", () => {
  entrar("/api/cadastro").catch((error) => say(error.message));
});

document.querySelector("#sair").addEventListener("click", () => {
  token = "";
  sagaId = "";
  localStorage.removeItem("token");
  localStorage.removeItem("sagaId");
  jogoEl.hidden = true;
  lobbyEl.hidden = true;
  authEl.hidden = false;
  say("Você saiu.");
});

function mostrarJogador(jogador) {
  const limite = jogador.turnosLimite == null ? "sem teto" : jogador.turnosUsados + "/" + jogador.turnosLimite;
  const teste = jogador.plano === "trial" ? " · teste: " + jogador.diasDeTeste + " dia(s)" : "";
  const texto = "Plano " + jogador.plano + " · turnos hoje " + limite + teste;
  document.querySelector("#meta").textContent = texto;
  document.querySelector("#meta-jogo").textContent = texto;
}

function mostrarLobby() {
  authEl.hidden = true;
  jogoEl.hidden = true;
  lobbyEl.hidden = false;
}

async function abrirJogo(jogador) {
  authEl.hidden = true;
  if (!jogador) jogador = await api("/api/eu");
  mostrarJogador(jogador);
  await carregarFichas();
  const features = await api("/api/saude");
  const oficinaEnabled = Boolean(features.oficina);
  document.querySelector("#estudio").hidden = !oficinaEnabled;
  if (oficinaEnabled) await carregarBiblioteca();
  const sagas = await carregarSagas();
  const escolhida = escolherSaga(sagas, localStorage.getItem("sagaId"));
  const salva = localStorage.getItem("sagaId");
  if (salva && escolhida && escolhida.id === salva) {
    await abrirSaga(escolhida.id);
    return;
  }
  mostrarLobby();
}

async function carregarFichas() {
  const fichas = await api("/api/personagens");
  const select = document.querySelector("#personagem-escolha");
  const grade = document.querySelector("#personagens");
  if (select) select.replaceChildren();
  grade.replaceChildren();
  const treino = document.querySelector("#treino-personagem");
  if (treino) treino.replaceChildren();
  fichas.forEach((ficha) => {
    if (select) {
      const option = document.createElement("option");
      option.value = ficha.id;
      option.textContent = ficha.nome + " · " + ficha.arquetipo;
      select.append(option);
    }
    const card = document.createElement("article");
    card.className = "card";
    const titulo = document.createElement("h3");
    titulo.textContent = ficha.nome;
    const arq = document.createElement("p");
    arq.textContent = ficha.arquetipo;
    const vida = document.createElement("p");
    vida.textContent = "Vida " + ficha.vida + "/" + ficha.vidaMax;
    const sourceReference = ficha.ficha && ficha.ficha.referenciaAnilist;
    if (sourceReference && sourceReference.url) {
      const source = document.createElement("a");
      source.href = sourceReference.url;
      source.target = "_blank";
      source.rel = "noopener noreferrer";
      source.textContent = "Referência AniList";
      card.append(titulo, arq, vida, source);
    } else {
      card.append(titulo, arq, vida);
    }
    const jogar = document.createElement("button");
    jogar.type = "button";
    jogar.textContent = "Nova missão";
    jogar.addEventListener("click", () => criarMissao(ficha.id).catch((error) => say(error.message)));
    card.append(jogar);
    card.dataset.id = ficha.id;
    grade.append(card);
    const option = document.createElement("option");
    option.value = ficha.id;
    option.textContent = ficha.nome;
    document.querySelector("#treino-personagem").append(option);
  });
  return fichas;
}

function escolherSaga(sagas, salvaId) {
  if (!sagas || !sagas.length) return null;
  const unicas = [];
  const vistas = new Set();
  sagas.forEach((saga) => {
    if (vistas.has(saga.id)) return;
    vistas.add(saga.id);
    unicas.push(saga);
  });
  return unicas.find((saga) => saga.id === salvaId) || unicas[0];
}

function cartaoAventura(saga, arquivar) {
  const card = document.createElement("article");
  card.className = "card";
  const titulo = document.createElement("h3");
  titulo.textContent = saga.titulo;
  const quem = document.createElement("p");
  quem.textContent = saga.personagemNome || "Personagem";
  const quando = document.createElement("p");
  const data = saga.atualizadaEm ? new Date(saga.atualizadaEm * 1000).toLocaleString("pt-BR") : "";
  quando.textContent = (saga.objetivoStatus || "ativa") + (data ? " · " + data : "");
  card.append(titulo, quem, quando);
  if (!arquivar) {
    const abrir = document.createElement("button");
    abrir.type = "button";
    abrir.dataset.id = saga.id;
    abrir.textContent = "Continuar";
    abrir.addEventListener("click", () => abrirSaga(saga.id).catch((error) => say(error.message)));
    card.append(abrir);
  } else {
    const guardar = document.createElement("button");
    guardar.type = "button";
    guardar.textContent = "Arquivar";
    guardar.addEventListener("click", () => arquivarSaga(saga.id).catch((error) => say(error.message)));
    card.append(guardar);
  }
  return card;
}

async function carregarSagas() {
  const sagas = await api("/api/sagas");
  const ativas = document.querySelector("#aventuras");
  const vazias = document.querySelector("#aventuras-vazias");
  ativas.replaceChildren();
  vazias.replaceChildren();
  const vistas = new Set();
  sagas.forEach((saga) => {
    if (vistas.has(saga.id)) return;
    vistas.add(saga.id);
    if (saga.vazia) vazias.append(cartaoAventura(saga, true));
    else ativas.append(cartaoAventura(saga, false));
  });
  document.querySelector("#vazias").hidden = vazias.childElementCount === 0;
  return sagas;
}

async function criarMissao(personagemId) {
  const saga = await api("/api/sagas", {
    method: "POST",
    body: JSON.stringify({ personagemId: personagemId }),
  });
  await carregarSagas();
  await abrirSaga(saga.id);
  if (!saga.mensagens || saga.mensagens.length === 0) {
    await enviarTurno({ abertura: true });
  }
}

async function arquivarSaga(id) {
  await api("/api/sagas/" + id + "/arquivar", { method: "POST", body: "{}" });
  if (sagaId === id) {
    sagaId = "";
    localStorage.removeItem("sagaId");
  }
  await carregarSagas();
  say("Missão arquivada.");
}

document.querySelector("#abrir-ficha").addEventListener("click", () => {
  prepararCatalogo().then(() => {
    referenciaFicha = null;
    document.querySelector("#ficha-referencia-query").value = "";
    document.querySelector("#ficha-referencia-resultados").replaceChildren();
    document.querySelector("#ficha-referencia-selecionada").hidden = true;
    fichaDialog.showModal();
    document.querySelector("#nome").focus();
  }).catch((error) => say(error.message));
});
document.querySelector("#fechar-ficha").addEventListener("click", () => fichaDialog.close());

document.querySelector("#ficha-referencia-buscar").addEventListener("click", async () => {
  const query = document.querySelector("#ficha-referencia-query").value.trim();
  referenciaFicha = null;
  document.querySelector("#ficha-referencia-selecionada").hidden = true;
  try {
    const results = await buscarReferenciasAnilist(query);
    renderizarReferencias(results, document.querySelector("#ficha-referencia-resultados"), (reference) => {
      referenciaFicha = reference;
      const selected = document.querySelector("#ficha-referencia-selecionada");
      selected.textContent = "Referência selecionada: " + reference.nome;
      selected.hidden = false;
    });
  } catch (error) {
    say(error.message);
  }
});

document.querySelector("#biblioteca-busca").addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = document.querySelector("#biblioteca-query").value.trim();
  const results = document.querySelector("#biblioteca-resultados");
  referenciaConteudo = null;
  document.querySelector("#conteudo-ref-id").value = "";
  document.querySelector("#biblioteca-referencia-selecionada").hidden = true;
  try {
    const references = await buscarReferenciasAnilist(query);
    renderizarReferencias(references, results, (reference) => {
      referenciaConteudo = reference;
      document.querySelector("#conteudo-ref-id").value = String(reference.id);
      const selected = document.querySelector("#biblioteca-referencia-selecionada");
      selected.textContent = "Referência selecionada: " + reference.nome;
      selected.hidden = false;
    });
  } catch (error) {
    say(error.message);
  }
});

document.querySelector("#biblioteca-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  try {
    await api("/api/biblioteca", {
      method: "POST",
      body: JSON.stringify({
        tipo: document.querySelector("#conteudo-tipo").value,
        nome: document.querySelector("#conteudo-nome").value,
        resumo: document.querySelector("#conteudo-resumo").value,
        efeito: document.querySelector("#conteudo-efeito").value,
        referenciaAnilistId: referenciaConteudo ? String(referenciaConteudo.id) : "",
      }),
    });
    form.reset();
    referenciaConteudo = null;
    document.querySelector("#conteudo-ref-id").value = "";
    document.querySelector("#biblioteca-referencia-selecionada").hidden = true;
    document.querySelector("#biblioteca-resultados").replaceChildren();
    await carregarBiblioteca();
    say("Rascunho privado salvo.");
  } catch (error) {
    say(error.message);
  } finally {
    button.disabled = false;
  }
});

document.querySelector("#ficha").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.target.querySelector("button[type=submit]");
  button.disabled = true;
  try {
    const body = dadosPersonagem();
    if (!fichaRevisada) {
      const preview = await api("/api/personagens/detalhamento", {
        method: "POST",
        body: JSON.stringify(body),
      });
      renderizarDetalhamento(preview.detalhamento, document.querySelector("#quero-revisao"));
      document.querySelector("#quero-origem-build").textContent = origemBuildFicha;
      document.querySelector("#quero-revisao").hidden = false;
      fichaRevisada = true;
      button.textContent = "Confirmar e criar";
      return;
    }
    await api("/api/personagens", {
      method: "POST",
      body: JSON.stringify(body),
    });
    fichaDialog.close();
    fichaRevisada = false;
    document.querySelector("#quero-revisao").hidden = true;
    button.textContent = "Revisar ficha";
    say("Ficha criada.");
    await carregarFichas();
  } catch (error) {
    say(error.message);
  } finally {
    button.disabled = false;
  }
});

async function lutar(path) {
  const personagem = document.querySelector("#treino-personagem").value;
  if (!personagem) {
    say("Crie um personagem antes de treinar.");
    return;
  }
  const data = await api(path, {
    method: "POST",
    body: JSON.stringify({
      personagemId: personagem,
      nivel: Number(document.querySelector("#treino-nivel").value),
      dificuldade: document.querySelector("#treino-dif").value,
      oponente: document.querySelector("#treino-tipo").value,
      aula: path.endsWith("professor"),
    }),
  });
  document.querySelector("#treino-log").textContent = data.vencedor + "\n" + (data.linhas || []).join("\n");
  say(data.vencedor === "jogador" ? "Vitória." : "Derrota.");
}

document.querySelector("#treinar").addEventListener("click", () => {
  lutar("/api/professor").catch((error) => say(error.message));
});
document.querySelector("#arena").addEventListener("click", () => {
  lutar("/api/arena").catch((error) => say(error.message));
});

document.querySelector("#comprar").addEventListener("click", async () => {
  if (!sagaId) return;
  try {
    const data = await api("/api/sagas/" + sagaId + "/loja", {
      method: "POST",
      body: JSON.stringify({ item: document.querySelector("#loja-item").value }),
    });
    say((data.linhas || []).join(" "));
    if (data.mundo) document.querySelector("#mundo").textContent = resumoMundo(data.mundo);
  } catch (error) {
    say(error.message);
  }
});

document.querySelector("#subir").addEventListener("click", async () => {
  if (!fichaAtual) return;
  try {
    fichaAtual = await api("/api/personagens/" + fichaAtual.id + "/subir", {
      method: "POST",
      body: JSON.stringify({ modo: "um", atributo: document.querySelector("#asi").value }),
    });
    say("Nível atualizado.");
    const saga = await api("/api/sagas/" + sagaId);
    preencherPainel(saga.mundo, saga.resumo, fichaAtual);
  } catch (error) {
    say(error.message);
  }
});

document.querySelector("#rito").addEventListener("click", async () => {
  if (!fichaAtual) return;
  try {
    fichaAtual = await api("/api/personagens/" + fichaAtual.id + "/rito", { method: "POST", body: "{}" });
    say("Estágio " + (fichaAtual.estagio || (fichaAtual.ficha && fichaAtual.ficha.estagio)));
  } catch (error) {
    say(error.message);
  }
});

document.querySelector("#inicio").addEventListener("click", async () => {
  mostrarLobby();
  await carregarSagas();
  await carregarFichas();
});

function mostrarErro(node, message) {
  node.className = "erro-chat";
  node.textContent = message;
  say(message);
}

function erroNoLog(message) {
  const node = paragrafo("erro-chat", message);
  logEl.append(node);
  say(message);
}

function paragrafo(className, text) {
  const el = document.createElement("p");
  el.className = className;
  el.textContent = text;
  return el;
}

async function abrirSaga(id) {
  const saga = await api("/api/sagas/" + id);
  sagaId = saga.id;
  localStorage.setItem("sagaId", saga.id);
  fichaAtual = (await api("/api/personagens")).find((item) => item.id === saga.personagemId) || null;
  authEl.hidden = true;
  lobbyEl.hidden = true;
  jogoEl.hidden = false;
  document.querySelector("#saga-titulo").textContent = saga.titulo;
  logEl.replaceChildren();
  saga.mensagens.forEach((mensagem) => {
    const mine = mensagem.papel === "player";
    logEl.append(paragrafo(mine ? "jogador" : "narrador", (mine ? "Você: " : "") + mensagem.texto));
  });
  document.querySelector("#objetivo").textContent = textoObjetivo(saga);
  document.querySelector("#mundo").textContent = resumoMundo(saga.mundo);
  preencherPainel(saga.mundo, saga.resumo, fichaAtual);
  document.querySelector("#comecar").hidden = saga.mensagens.length > 0;
  say("");
  logEl.focus();
}

function textoObjetivo(data) {
  if (!data || !data.objetivo) return "";
  const status = data.objetivoStatus && data.objetivoStatus !== "ativa" ? data.objetivoStatus + " — " : "";
  let line = "Objetivo: " + status + data.objetivo;
  if (data.objetivoOriginal && data.objetivoOriginal !== data.objetivo) {
    line += " (fim do roteiro: " + data.objetivoOriginal + ")";
  }
  return line;
}

function resumoMundo(mundo) {
  const stars = mundo.procurado ? " · procurado " + mundo.procurado : "";
  const runas = mundo.runas ? " · " + mundo.runas + " runas" : "";
  return "Lugar: " + (mundo.lugar || "—") + " · " + (mundo.quando || "—") + stars + runas;
}

function preencherPainel(mundo, resumo, ficha) {
  const npcs = document.querySelector("#npcs");
  npcs.replaceChildren();
  (mundo.npcs || []).forEach((npc) => {
    const item = document.createElement("li");
    item.textContent = npc.nome + (npc.notas ? " — " + npc.notas : "");
    npcs.append(item);
  });
  if (!npcs.childElementCount) {
    const item = document.createElement("li");
    item.textContent = "Nenhum NPC conhecido.";
    npcs.append(item);
  }
  const itens = document.querySelector("#inventario");
  itens.replaceChildren();
  (mundo.inventario || []).forEach((nome) => {
    const item = document.createElement("li");
    item.textContent = nome;
    itens.append(item);
  });
  document.querySelector("#inventario-vazio").hidden = itens.childElementCount > 0;
  const diario = document.querySelector("#diario");
  diario.replaceChildren();
  String(resumo || "").split("\n").map((linha) => linha.replace(/^\s*-\s*/, "").trim()).filter(Boolean).forEach((linha) => {
    const item = document.createElement("li");
    item.textContent = linha;
    diario.append(item);
  });
  document.querySelector("#diario-vazio").hidden = diario.childElementCount > 0;
  if (!ficha) return;
  const extra = ficha.ficha || {};
  document.querySelector("#ficha-resumo").textContent = ficha.nome + " · " + ficha.arquetipo + " · nível " + (ficha.nivel || 1);
  document.querySelector("#ficha-extra").textContent = [
    "PE " + (mundo.pe != null ? mundo.pe : extra.peMax || 0) + "/" + (mundo.peMax || extra.peMax || 0),
    extra.subclasse || "",
    "estágio " + (extra.estagio || 0),
    (mundo.formas || []).map((forma) => forma.nome).join(", "),
  ].filter(Boolean).join(" · ");
  const pendente = Boolean(ficha.pendente);
  document.querySelector("#subir").hidden = !pendente;
  document.querySelector("#asi").hidden = !pendente;
  document.querySelector("#asi-rotulo").hidden = !pendente;
  document.querySelector("#rito").hidden = !(extra.ritoPronto);
  const vida = mundo.vida != null ? mundo.vida : ficha.vida;
  const maximo = mundo.vidaMax || ficha.vidaMax || vida;
  document.querySelector("#vida-rotulo").textContent = "Vida " + vida + "/" + maximo;
  document.querySelector("#vida-barra").style.width = Math.max(0, Math.min(100, (vida / maximo) * 100)) + "%";
  const lista = document.querySelector("#atributos-lista");
  lista.replaceChildren();
  lista.hidden = true;
  renderizarDetalhamento(
    ficha.detalhamento || { atributos: [], estatisticas: [], pericias: [] },
    document.querySelector("#ficha-detalhamento"),
  );
}

function ativarAba(id) {
  document.querySelectorAll("[role=tab]").forEach((tab) => {
    const selected = tab.id === id;
    tab.setAttribute("aria-selected", selected ? "true" : "false");
    document.getElementById(tab.getAttribute("aria-controls")).hidden = !selected;
  });
}

document.querySelectorAll("[role=tab]").forEach((tab) => {
  tab.addEventListener("click", () => ativarAba(tab.id));
});

async function enviarTurno(payload) {
  if (!sagaId) {
    say("Abra ou crie uma saga.");
    return;
  }
  const button = document.querySelector("#acao button[type=submit]");
  const comecar = document.querySelector("#comecar");
  button.disabled = true;
  comecar.disabled = true;
  logEl.querySelectorAll(".erro-chat").forEach((node) => node.remove());
  const atual = paragrafo("narrando", "Narrando…");
  logEl.append(atual);
  say("Narrando…");
  try {
    const response = await api("/api/sagas/" + sagaId + "/turnos", {
      method: "POST",
      headers: { Accept: "text/event-stream" },
      signal: AbortSignal.timeout(70000),
      body: JSON.stringify(payload),
    });
    await lerEventos(response, atual, payload.texto);
  } catch (error) {
    const interrompido = error.name === "TimeoutError" || error.name === "AbortError";
    mostrarErro(atual, interrompido ? "A narração demorou demais e foi interrompida. Tente de novo." : error.message);
  } finally {
    button.disabled = false;
    comecar.disabled = false;
  }
}

async function lerEventos(response, atual, acao) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let playerNode = null;
  let settled = false;
  while (true) {
    const chunk = await reader.read();
    if (chunk.done) break;
    buffer += decoder.decode(chunk.value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop();
    for (const part of parts) {
      const event = (part.match(/^event: (.+)$/m) || [])[1];
      const dataLine = part.split("\n").filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trim()).join("\n");
      const data = dataLine ? JSON.parse(dataLine) : {};
      if (event === "token") {
        if (atual.className !== "narrador") {
          atual.className = "narrador";
          atual.textContent = "";
        }
        if (acao && !playerNode) {
          playerNode = paragrafo("jogador", "Você: " + acao);
          logEl.insertBefore(playerNode, atual);
        }
        atual.textContent += data.texto || "";
      } else if (event === "done") {
        atual.textContent = data.narrativa || atual.textContent;
        document.querySelector("#objetivo").textContent = textoObjetivo(data);
        document.querySelector("#mundo").textContent = resumoMundo(data.mundo);
        document.querySelector("#saga-titulo").textContent = data.titulo || document.querySelector("#saga-titulo").textContent;
        preencherPainel(data.mundo, data.resumo, fichaAtual);
        if (data.cota) {
          const limite = data.cota.limite == null ? "sem teto" : data.cota.usados + "/" + data.cota.limite;
          const texto = "Plano " + data.cota.plano + " · turnos hoje " + limite;
          document.querySelector("#meta").textContent = texto;
          document.querySelector("#meta-jogo").textContent = texto;
        }
        document.querySelector("#comecar").hidden = true;
        document.querySelector("#texto").value = "";
        say("");
        settled = true;
        await carregarSagas();
      } else if (event === "troca") {
        atual.textContent = data.texto || "";
      } else if (event === "erro" || event === "cota") {
        if (playerNode) playerNode.remove();
        mostrarErro(atual, data.mensagem || "Não foi possível narrar.");
        settled = true;
      }
    }
  }
  if (!settled) mostrarErro(atual, "A narração parou antes de terminar. Tente de novo.");
}

function textoObjetivo(data) {
  if (!data || !data.objetivo) return "";
  const status = data.objetivoStatus && data.objetivoStatus !== "ativa" ? data.objetivoStatus + " — " : "";
  let line = "Objetivo: " + status + data.objetivo;
  if (data.objetivoOriginal && data.objetivoOriginal !== data.objetivo) {
    line += " (fim do roteiro: " + data.objetivoOriginal + ")";
  }
  return line;
}

document.querySelector("#acao").addEventListener("submit", (event) => {
  event.preventDefault();
  const texto = document.querySelector("#texto").value.trim();
  if (!texto) {
    say("Escreva o que você faz.");
    return;
  }
  enviarTurno({ texto });
});

document.querySelector("#texto").addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.shiftKey) return;
  event.preventDefault();
  if (event.isComposing || event.keyCode === 229) return;
  document.querySelector("#acao").requestSubmit();
});

document.querySelector("#comecar").addEventListener("click", () => {
  enviarTurno({ abertura: true });
});

if (token) {
  abrirJogo().catch(() => {
    token = "";
    localStorage.removeItem("token");
    say("Entre de novo.");
  });
}
