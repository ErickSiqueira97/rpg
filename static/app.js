const statusEl = document.querySelector("#status");
const authEl = document.querySelector("#auth");
const lobbyEl = document.querySelector("#lobby");
const jogoEl = document.querySelector("#jogo");
const logEl = document.querySelector("#log");
const fichaDialog = document.querySelector("#ficha-dialog");
let token = localStorage.getItem("token") || "";
let sagaId = "";
let fichaAtual = null;
let mundoAtual = null;
let resumoSagaAtual = "";
let jogadorId = "";
let ultimoTextoQuero = "";
let sugestaoAtual = null;
let referenciaFicha = null;
let referenciaConteudo = null;
let cidadePersonagemId = "";
let cidadeData = null;
let missoesCatalogo = null;
let fichasAtuais = [];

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
    procedencia: document.querySelector("#procedencia").value,
    passado: document.querySelector("#passado").value,
    motivacoes: document.querySelector("#motivacoes").value,
    objetivosPersonagem: document.querySelector("#objetivos-personagem").value,
    tracosPersonalidade: document.querySelector("#tracos-personalidade").value,
    caracteristicasComportamentais: document.querySelector("#comportamento").value,
    atributos: atributos(),
    bonusOrigem: bonusOrigem,
    referenciaAnilistId: referenciaFicha ? referenciaFicha.id : "",
    retrato: retratoEscolha && retratoEscolha.galeria ? retratoEscolha.galeria : "",
  };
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
  return amounts === "2,1" || amounts === "1,1,1";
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
  if (type === "subclasse" && item && typeof item === "object" && item.foco) {
    const marco = item.marco || {};
    return item.resumo + " Foco: " + item.foco + ". Nv " + marco.nivel + ": "
      + marco.nome + " — " + marco.efeito;
  }
  return item && typeof item === "object" ? item.resumo || "" : "";
}

function atualizarResumoSelecionado(type, selected, element) {
  element.replaceChildren();
  if (!selected) return;
  if (type !== "subclasse" || !selected.dadosHerdados) {
    element.textContent = resumoOpcao(type, selected);
    return;
  }
  const summary = document.createElement("span");
  summary.textContent = resumoOpcao(type, selected);
  const inherited = document.createElement("small");
  inherited.textContent = "Dados herdados da classe: " + selected.dadosHerdados;
  element.append(summary, inherited);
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
    atualizarResumoSelecionado(type, selected, selectedSummary);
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

function sincronizarOrigem(manterBonus) {
  const origem = catalogo.origens.find((item) => item.id === document.querySelector("#origem-id").value);
  document.querySelector("#origem").value = origem.nome;
  if (!manterBonus) {
    bonusOrigem = {};
    bonusOrigem[origem.atributos[0]] = 2;
    bonusOrigem[origem.atributos[1]] = 1;
  }
  atualizarPontos();
  atualizarDicaVia();
}

function atualizarDicaVia(data) {
  const dica = document.querySelector("#via-dica");
  if (!dica) return;
  const vazia = !document.querySelector("#via").value;
  dica.hidden = !vazia;
  if (!vazia) return;
  let texto = "Classes marciais podem escolher uma Via para ganhar Pontos de Energia.";
  const sugerida = data && data.viaSugerida;
  if (sugerida) {
    const via = catalogo.vias.find((item) => item.id === sugerida);
    if (via) texto += " Para esta ficha, " + via.nome + " combina, mas Sem Via também vale.";
  }
  dica.textContent = texto;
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
document.querySelector("#via").addEventListener("change", () => atualizarDicaVia(sugestaoAtual));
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
  });
});

function mostrarOpcoesArquetipo(opcoes) {
  const container = document.querySelector("#arquetipo-opcoes");
  container.replaceChildren();
  opcoes.forEach((opcao) => {
    const button = document.createElement("button");
    button.type = "button";
    const name = document.createElement("strong");
    name.textContent = opcao.nome;
    const description = document.createElement("span");
    description.textContent = opcao.descricao;
    button.append(name, description);
    button.addEventListener("click", () => resolverQuero({ arquetipo_id: opcao.id }).catch((error) => say(error.message)));
    container.append(button);
  });
  container.hidden = false;
}

function preencherFichaSugerida(data) {
  document.querySelector("#nome").value = data.nome;
  document.querySelector("#conceito").value = data.conceito || "";
  document.querySelector("#raca").value = data.raca;
  document.querySelector("#raca").dispatchEvent(new Event("change", { bubbles: true }));
  if (data.variante) document.querySelector("#variante").value = data.variante;
  document.querySelector("#classe").value = data.classe;
  sincronizarClasse();
  renderCatalogPicker("classe", catalogo.classes);
  document.querySelector("#subclasse").value = data.subclasse;
  renderCatalogPicker("subclasse", catalogo.classes.find((item) => item.id === data.classe).subclasseDetalhes);
  if (data.origemId) {
    document.querySelector("#origem-id").value = data.origemId;
    sincronizarOrigem();
  }
  document.querySelector("#via").value = data.via || "";
  document.querySelector("#via").dispatchEvent(new Event("change", { bubbles: true }));
  efeitoDomSingular = null;
  document.querySelector("#traco").value = data.traco || "";
  document.querySelector("#traco").dispatchEvent(new Event("change", { bubbles: true }));
  Object.entries(data.atributos || {}).forEach(([name, value]) => {
    const input = document.getElementById(name);
    if (input) input.value = String(value);
  });
  if (data.bonusOrigem) {
    bonusOrigem = Object.assign({}, data.bonusOrigem);
    sincronizarOrigem(true);
  }
  sugestaoAtual = data;
  atualizarDicaVia(data);
  document.querySelector("#arquetipo-opcoes").hidden = true;
  document.querySelector("#nao-e-isso").hidden = !data.podeCorrigir;
  const stages = {
    apelido: "Arquétipo reconhecido pelo apelido.",
    aprendido: "Sugestão baseada na sua escolha anterior.",
    llm: "Arquétipo sugerido para o conceito.",
    botoes: "Arquétipo escolhido.",
  };
  document.querySelector("#quero-resultado").textContent =
    "Sugestão: " + data.nome + ". " + (stages[data.fonte] || "") + " O nome pedido não entra na ficha.";
  invalidarRevisao();
  atualizarPontos();
}

async function resolverQuero(extra = {}) {
  if (!catalogo) await prepararCatalogo();
  const input = document.querySelector("#quero-texto").value.trim();
  ultimoTextoQuero = "quero ser " + input;
  const data = await api("/api/quero", {
    method: "POST",
    body: JSON.stringify(Object.assign({ texto: ultimoTextoQuero }, extra)),
  });
  if (data.precisaEscolha) {
    document.querySelector("#arquetipo-opcoes").hidden = true;
    mostrarOpcoesArquetipo(data.opcoes || []);
    document.querySelector("#nao-e-isso").hidden = true;
    document.querySelector("#quero-resultado").textContent =
      "Não encontramos uma correspondência confiável. Escolha um arquétipo; nenhum atributo será gerado pela IA.";
    return;
  }
  preencherFichaSugerida(data);
}

document.querySelector("#quero").addEventListener("click", () => {
  resolverQuero().catch((error) => say(error.message));
});

document.querySelector("#nao-e-isso").addEventListener("click", async () => {
  try {
    const data = await api("/api/quero", {
      method: "POST",
      body: JSON.stringify({ texto: ultimoTextoQuero, nao_e_isso: true }),
    });
    mostrarOpcoesArquetipo(data.opcoes || []);
    document.querySelector("#nao-e-isso").hidden = true;
    document.querySelector("#quero-resultado").textContent = "Aprendizado removido. Escolha o arquétipo correto.";
  } catch (error) {
    say(error.message);
  }
});

document.querySelector("#ficha").addEventListener("input", () => {
  invalidarRevisao();
});
document.querySelector("#ficha").addEventListener("change", () => {
  invalidarRevisao();
});

document.querySelectorAll("[data-step]").forEach((button) => {
  button.addEventListener("click", () => {
    const input = document.getElementById(button.dataset.step);
    const next = Number(input.value) + Number(button.dataset.dir);
    if (next < 8 || next > 15) return;
    input.value = String(next);
    invalidarRevisao();
    atualizarPontos();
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
  jogadorId = "";
  localStorage.removeItem("token");
  localStorage.removeItem("sagaId");
  jogoEl.hidden = true;
  lobbyEl.hidden = true;
  authEl.hidden = false;
  say("Você saiu.");
});

function mostrarJogador(jogador) {
  jogadorId = jogador.id;
  const limite = jogador.turnosLimite == null ? "sem teto" : jogador.turnosUsados + "/" + jogador.turnosLimite;
  const teste = jogador.plano === "trial" ? " · teste: " + jogador.diasDeTeste + " dia(s)" : "";
  const texto = "Plano " + jogador.plano + " · turnos hoje " + limite + teste;
  document.querySelector("#meta").textContent = texto;
  document.querySelector("#meta-jogo").textContent = texto;
  // A tinta salva na conta vale em qualquer aparelho.
  if (jogador.preferencias && window.rpgTema) window.rpgTema.aplicarTinta(jogador.preferencias.tinta);
}

document.addEventListener("rpg:tinta", (event) => {
  if (!token) return;
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ tinta: event.detail.tinta }) })
    .catch((error) => say(error.message));
});

function mostrarLobby() {
  authEl.hidden = true;
  jogoEl.hidden = true;
  document.querySelector("#duelo").hidden = true;
  lobbyEl.hidden = false;
}

async function abrirJogo(jogador) {
  authEl.hidden = true;
  if (!jogador) jogador = await api("/api/eu");
  mostrarJogador(jogador);
  await carregarFichas();
  await carregarMissoes().catch(() => {});
  await carregarCidade().catch((error) => say(error.message));
  const features = await api("/api/saude");
  const oficinaEnabled = Boolean(features.oficina);
  document.querySelector("#estudio").hidden = !oficinaEnabled;
  if (oficinaEnabled) await carregarBiblioteca();
  if (window.rpgDuelos) await rpgDuelos.carregar().catch((error) => say(error.message));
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
  fichasAtuais = fichas;
  if (window.rpgDuelos) rpgDuelos.personagens(fichas);
  const grade = document.querySelector("#personagens");
  grade.replaceChildren();
  if (!fichas.length) {
    cidadePersonagemId = "";
    localStorage.removeItem("hubPersonagemId");
  } else if (!fichas.some((ficha) => ficha.id === cidadePersonagemId)) {
    const salvo = localStorage.getItem("hubPersonagemId");
    cidadePersonagemId = fichas.some((ficha) => ficha.id === salvo) ? salvo : fichas[0].id;
  }
  fichas.forEach((ficha) => {
    const card = document.createElement("article");
    card.className = "card card-personagem";
    card.dataset.id = ficha.id;
    if (window.rpgRetrato) {
      const figura = document.createElement("figure");
      figura.className = "retrato retrato-cartao";
      const identidade = (ficha.detalhamento && ficha.detalhamento.identidade) || {};
      rpgRetrato.mostrar(figura, (ficha.ficha || {}).retrato || null, {
        nome: ficha.nome,
        racaId: ficha.racaId,
        racaNome: identidade.raca || "",
        classeId: ficha.classeId,
        classeNome: identidade.classe || ficha.arquetipo,
      });
      card.append(figura);
    }
    const info = document.createElement("div");
    info.className = "ficha-info";
    const titulo = document.createElement("h3");
    // O nome é o controle de seleção (antes o cartão inteiro era um "botão" com botões dentro).
    const seletor = document.createElement("button");
    seletor.type = "button";
    seletor.className = "ficha-nome";
    seletor.textContent = ficha.nome;
    seletor.setAttribute("aria-label", "Selecionar " + ficha.nome);
    seletor.addEventListener("click", (event) => {
      event.stopPropagation();
      selecionarPersonagem(ficha.id);
    });
    titulo.append(seletor);
    const arq = document.createElement("p");
    arq.className = "ficha-arquetipo";
    arq.textContent = ficha.arquetipo + " · nível " + (ficha.nivel || 1);
    const vida = document.createElement("p");
    vida.className = "ficha-vida";
    vida.textContent = "Vida " + ficha.vida + "/" + ficha.vidaMax;
    info.append(titulo, arq, vida);
    const sourceReference = ficha.ficha && ficha.ficha.referenciaAnilist;
    if (sourceReference && sourceReference.url) {
      const source = document.createElement("a");
      source.href = sourceReference.url;
      source.target = "_blank";
      source.rel = "noopener noreferrer";
      source.textContent = "Referência AniList";
      info.append(source);
    }
    card.append(info);
    const mochila = document.createElement("button");
    mochila.type = "button";
    mochila.className = "botao-secundario";
    mochila.title = "Mochila de " + ficha.nome;
    mochila.setAttribute("aria-label", "Abrir mochila de " + ficha.nome);
    mochila.textContent = "Mochila";
    mochila.addEventListener("click", (event) => {
      event.stopPropagation();
      selecionarPersonagem(ficha.id, "hub-tab-mochila");
    });
    const jogar = document.createElement("button");
    jogar.type = "button";
    jogar.className = "botao-contorno";
    jogar.textContent = "Nova missão";
    jogar.addEventListener("click", (event) => {
      event.stopPropagation();
      selecionarPersonagem(ficha.id, "hub-tab-missao");
    });
    const perfil = document.createElement("button");
    perfil.type = "button";
    perfil.className = "link";
    perfil.setAttribute("aria-label", "Perfil de " + ficha.nome);
    perfil.textContent = "Perfil";
    perfil.addEventListener("click", (event) => {
      event.stopPropagation();
      if (window.rpgDuelos) rpgDuelos.perfilPersonagem(ficha.id);
    });
    const acoes = document.createElement("div");
    acoes.className = "ficha-acoes";
    acoes.append(jogar, mochila, perfil);
    card.append(acoes);
    card.addEventListener("click", () => selecionarPersonagem(ficha.id));
    grade.append(card);
  });
  destacarSelecionado();
  renderizarHub();
  return fichas;
}

function destacarSelecionado() {
  document.querySelectorAll("#personagens .card-personagem").forEach((card) => {
    const selecionado = card.dataset.id === cidadePersonagemId;
    card.classList.toggle("selecionado", selecionado);
    const nome = card.querySelector(".ficha-nome");
    if (nome) nome.setAttribute("aria-pressed", selecionado ? "true" : "false");
  });
}

function renderizarHub() {
  const hub = document.querySelector("#hub");
  const ficha = fichasAtuais.find((item) => item.id === cidadePersonagemId);
  hub.hidden = !ficha;
  if (!ficha) return;
  document.querySelector("#hub-nome").textContent = ficha.nome;
  const identidade = cidadeData && cidadeData.detalhamento && cidadeData.detalhamento.identidade;
  document.querySelector("#hub-classe").textContent = (identidade && identidade.classe) || ficha.arquetipo || "";
  document.querySelector("#treinar").disabled = !cidadePersonagemId;
  document.querySelector("#arena").disabled = !cidadePersonagemId;
}

function selecionarPersonagem(id, aba) {
  if (!id) return;
  const trocou = id !== cidadePersonagemId;
  cidadePersonagemId = id;
  localStorage.setItem("hubPersonagemId", id);
  destacarSelecionado();
  renderizarHub();
  if (trocou) carregarCidade().catch((error) => say(error.message));
  if (aba) ativarAba(aba);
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
  if (window.rpgDuelos) rpgDuelos.aventuras(sagas);
  return sagas;
}

async function criarMissao(personagemId, roteiroId) {
  const body = { personagemId: personagemId };
  if (roteiroId) body.roteiroId = roteiroId;
  const saga = await api("/api/sagas", {
    method: "POST",
    body: JSON.stringify(body),
  });
  await carregarSagas();
  await abrirSaga(saga.id);
  if (!saga.mensagens || saga.mensagens.length === 0) {
    await enviarTurno({ abertura: true });
  }
}

async function carregarMissoes() {
  if (missoesCatalogo) return missoesCatalogo;
  const data = await api("/api/missoes");
  missoesCatalogo = data.missoes || [];
  const select = document.querySelector("#prep-missao");
  select.replaceChildren();
  missoesCatalogo.forEach((missao) => {
    const option = document.createElement("option");
    option.value = missao.id;
    option.textContent = missao.titulo + " · " + missao.lugar;
    select.append(option);
  });
  renderizarPreparacao();
  return missoesCatalogo;
}

async function carregarCidade() {
  if (!cidadePersonagemId) {
    cidadeData = null;
    renderizarCidade();
    return;
  }
  cidadeData = await api("/api/personagens/" + cidadePersonagemId + "/cidade");
  renderizarCidade();
}

function renderizarCidade() {
  const data = cidadeData;
  document.querySelector("#cidade-saldo").textContent = data
    ? data.runas + " runas" + (data.casa ? " · casa própria" : "")
    : "";
  const loja = document.querySelector("#cidade-loja");
  loja.replaceChildren();
  (data ? data.loja : []).forEach((item) => {
    const card = document.createElement("article");
    card.className = "card";
    const nome = document.createElement("h3");
    nome.textContent = item.nome;
    const descricao = document.createElement("p");
    descricao.textContent = item.descricao;
    const preco = document.createElement("p");
    preco.textContent = item.preco + " runas";
    const comprar = document.createElement("button");
    comprar.type = "button";
    comprar.textContent = "Comprar";
    comprar.disabled = !data || data.runas < item.preco;
    comprar.addEventListener("click", () => comprarNaCidade(item).catch((error) => say(error.message)));
    card.append(nome, descricao, preco, comprar);
    loja.append(card);
  });
  document.querySelector("#cidade-loja-vazia").hidden = loja.childElementCount > 0;

  const mochila = document.querySelector("#cidade-mochila");
  mochila.replaceChildren();
  ((data && data.inventario) || []).forEach((nome) => {
    const item = document.createElement("li");
    item.append(document.createTextNode(nome));
    const option = ((data.equipados || {}).paraEquipar || []).find((entry) => entry.nome === nome);
    if (option) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Equipar como " + option.slotNome;
      button.addEventListener("click", () => alterarEquipamentoCidade("equipar", option));
      item.append(" ", button);
    }
    mochila.append(item);
  });
  document.querySelector("#cidade-mochila-vazio").hidden = mochila.childElementCount > 0;

  const equipados = document.querySelector("#cidade-equipados");
  equipados.replaceChildren();
  ((data && data.equipados && data.equipados.equipados) || []).forEach((entry) => {
    const item = document.createElement("li");
    item.append(document.createTextNode(entry.slotNome + ": " + entry.nome
      + (entry.bonusCA ? " (+" + entry.bonusCA + " CA)" : "")));
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Desequipar";
    button.addEventListener("click", () => alterarEquipamentoCidade("desequipar", entry));
    item.append(" ", button);
    equipados.append(item);
  });
  document.querySelector("#cidade-equipados-vazio").hidden = equipados.childElementCount > 0;
  renderizarPreparacao();
  renderizarHub();
}

function renderizarPreparacao() {
  const detail = cidadeData && cidadeData.detalhamento;
  const identity = (detail && detail.identidade) || {};
  const progress = (detail && detail.progresso) || {};
  const poderes = (detail && detail.poderes) || {};
  document.querySelector("#prep-resumo").textContent = detail
    ? [identity.nome, "Nível " + (identity.nivel || 1), identity.classe, identity.raca]
        .filter(Boolean).join(" · ")
    : "Escolha um personagem para preparar a missão.";
  const stats = (detail && detail.estatisticas) || [];
  const pv = stats.find((stat) => stat.id === "pv");
  const ca = stats.find((stat) => stat.id === "ca");
  const xpNext = progress.xpProximoNivel == null ? "nível máximo" : "faltam " + (progress.xpRestante || 0) + " XP";
  document.querySelector("#prep-atributos").textContent = detail
    ? "XP " + (progress.xp || 0) + " (" + xpNext + ")"
      + (pv ? " · PV " + pv.valor : "")
      + (ca ? " · CA " + ca.valor : "")
    : "";
  const techniques = ((poderes.tecnicas && poderes.tecnicas.itens) || []);
  document.querySelector("#prep-tecnicas").textContent = techniques.length
    ? "Técnicas: " + techniques.map((technique) => technique.nome).join(", ")
    : "";
  const missao = missoesCatalogo && missoesCatalogo.find(
    (item) => item.id === document.querySelector("#prep-missao").value
  );
  document.querySelector("#prep-objetivo").textContent = missao
    ? "Objetivo: " + missao.objetivo + " · " + missao.lugar
      + (missao.nivelSugerido ? " · nível sugerido " + missao.nivelSugerido : "")
    : "";
  document.querySelector("#prep-iniciar").disabled = !cidadePersonagemId;
}

async function comprarNaCidade(item) {
  if (!cidadePersonagemId) return;
  const chave = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
  const data = await api("/api/personagens/" + cidadePersonagemId + "/loja", {
    method: "POST",
    body: JSON.stringify({ item: item.id, chave }),
  });
  cidadeData = data.cidade;
  renderizarCidade();
  say((data.linhas || []).join(" "));
}

async function alterarEquipamentoCidade(action, item) {
  if (!cidadePersonagemId) return;
  try {
    const data = await api("/api/personagens/" + cidadePersonagemId + "/equipamento", {
      method: "POST",
      body: JSON.stringify(action === "equipar"
        ? { acao: action, item: item.nome }
        : { acao: action, slot: item.slot }),
    });
    cidadeData = data.cidade;
    renderizarCidade();
    say((data.linhas || []).join(" "));
  } catch (error) {
    say(error.message);
  }
}

document.querySelector("#prep-missao").addEventListener("change", renderizarPreparacao);
document.querySelector("#prep-iniciar").addEventListener("click", () => {
  const roteiroId = document.querySelector("#prep-missao").value;
  criarMissao(cidadePersonagemId, roteiroId).catch((error) => say(error.message));
});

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
    retratoEscolha = null;
    atualizarRetratoCriacao();
    fichaDialog.showModal();
    document.querySelector("#nome").focus();
  }).catch((error) => say(error.message));
});
document.querySelector("#fechar-ficha").addEventListener("click", () => fichaDialog.close());

// ---------- Retrato (galeria em gravura ou imagem própria) ----------
let retratoEscolha = null;
let retratoPreviaUrl = "";

function contextoRetratoCriacao() {
  const raca = document.querySelector("#raca");
  const classe = document.querySelector("#classe");
  return {
    nome: document.querySelector("#nome").value,
    racaId: raca.value,
    racaNome: raca.selectedOptions[0] ? raca.selectedOptions[0].textContent : "",
    classeId: classe.value,
    classeNome: classe.selectedOptions[0] ? classe.selectedOptions[0].textContent : "",
  };
}

function atualizarRetratoCriacao() {
  if (!window.rpgRetrato) return;
  const ctx = contextoRetratoCriacao();
  const previa = document.querySelector("#ficha-retrato");
  if (retratoEscolha && retratoEscolha.arquivo) {
    if (retratoPreviaUrl) URL.revokeObjectURL(retratoPreviaUrl);
    retratoPreviaUrl = URL.createObjectURL(retratoEscolha.arquivo);
    rpgRetrato.mostrar(previa, { tipo: "upload", url: retratoPreviaUrl }, ctx);
  } else {
    const galeria = retratoEscolha && retratoEscolha.galeria;
    rpgRetrato.mostrar(previa, galeria ? { tipo: "galeria", id: galeria } : null, ctx);
  }
  const atual = retratoEscolha && retratoEscolha.galeria ? { tipo: "galeria", id: retratoEscolha.galeria } : null;
  rpgRetrato.montarSeletor(document.querySelector("#ficha-retrato-seletor"), ctx, atual, (escolha) => {
    retratoEscolha = escolha;
    atualizarRetratoCriacao();
  });
}
document.querySelector("#raca").addEventListener("change", atualizarRetratoCriacao);
document.querySelector("#classe").addEventListener("change", atualizarRetratoCriacao);

async function enviarRetrato(personagemId, escolha) {
  if (escolha.arquivo) {
    if (escolha.arquivo.size > 2 * 1024 * 1024) throw new Error("Imagem grande demais (máximo 2 MB).");
    const response = await fetch("/api/personagens/" + personagemId + "/retrato", {
      method: "POST",
      headers: { "Content-Type": escolha.arquivo.type || "application/octet-stream", Authorization: "Bearer " + token },
      body: escolha.arquivo,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.mensagem || "Não foi possível enviar o retrato.");
    return data;
  }
  return api("/api/personagens/" + personagemId + "/retrato", {
    method: "POST",
    body: JSON.stringify({ galeria: escolha.galeria }),
  });
}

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
      document.querySelector("#quero-origem-build").textContent = sugestaoAtual && sugestaoAtual.build
        ? "Arquétipo: " + sugestaoAtual.build
        : "";
      document.querySelector("#quero-revisao").hidden = false;
      fichaRevisada = true;
      button.textContent = "Confirmar e criar";
      return;
    }
    const criado = await api("/api/personagens", {
      method: "POST",
      body: JSON.stringify(body),
    });
    if (retratoEscolha && retratoEscolha.arquivo) {
      await enviarRetrato(criado.id, retratoEscolha).catch((error) => say("Ficha criada, mas o retrato falhou: " + error.message));
    }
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
  const personagem = cidadePersonagemId;
  if (!personagem) {
    say("Selecione um personagem no hub antes de treinar.");
    return;
  }
  const aulaKey = "treino-aula-vista:" + jogadorId;
  const aula = path.endsWith("professor") && localStorage.getItem(aulaKey) !== "true";
  const data = await api(path, {
    method: "POST",
    body: JSON.stringify({
      personagemId: personagem,
      nivel: Number(document.querySelector("#treino-nivel").value),
      dificuldade: document.querySelector("#treino-dif").value,
      oponente: document.querySelector("#treino-tipo").value,
      aula: aula,
    }),
  });
  if (aula) localStorage.setItem(aulaKey, "true");
  document.querySelector("#treino-log").textContent = (data.resultado || data.vencedor) + "\n" + (data.linhas || []).join("\n");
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
    if (data.mundo) {
      document.querySelector("#mundo").textContent = resumoMundo(data.mundo);
      if (fichaAtual && data.detalhamentoFicha) fichaAtual.detalhamento = data.detalhamentoFicha;
      preencherPainel(data.mundo, resumoSagaAtual, fichaAtual);
    }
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
    if (saga.detalhamentoFicha) fichaAtual.detalhamento = saga.detalhamentoFicha;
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
    if (sagaId) {
      const saga = await api("/api/sagas/" + sagaId);
      if (saga.detalhamentoFicha) fichaAtual.detalhamento = saga.detalhamentoFicha;
      preencherPainel(saga.mundo, saga.resumo, fichaAtual);
    }
  } catch (error) {
    say(error.message);
  }
});

document.querySelector("#inicio").addEventListener("click", async () => {
  mostrarLobby();
  if (window.rpgDuelos) rpgDuelos.carregar().catch((error) => say(error.message));
  await carregarSagas();
  await carregarFichas();
  await carregarMissoes().catch(() => {});
  await carregarCidade().catch((error) => say(error.message));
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

// O motor escreve as linhas mecânicas com emoji; na tela viram ornamentos tipográficos
// monocromáticos, que herdam a cor da tinta (nenhuma informação é removida).
const GLIFOS_GRAVURA = [
  ["⚔️", "⚔︎"], ["⚔", "⚔︎"], ["🛡️", "◈"], ["🛡", "◈"], ["🎲", "⚂"], ["✨", "✦"], ["💀", "☠︎"],
  ["🎯", "◎"], ["👁️", "◉"], ["👁", "◉"], ["🔥", "✷"], ["💨", "≋"], ["⚡", "↯"],
];
function semEmoji(texto) {
  let saida = String(texto == null ? "" : texto);
  GLIFOS_GRAVURA.forEach(([de, para]) => { saida = saida.split(de).join(para); });
  return saida.split("︎︎").join("︎");
}

function paragrafo(className, text) {
  const el = document.createElement("p");
  el.className = className;
  el.textContent = semEmoji(text);
  return el;
}

async function abrirSaga(id) {
  const saga = await api("/api/sagas/" + id);
  sagaId = saga.id;
  localStorage.setItem("sagaId", saga.id);
  fichaAtual = (await api("/api/personagens")).find((item) => item.id === saga.personagemId) || null;
  if (fichaAtual && saga.detalhamentoFicha) fichaAtual.detalhamento = saga.detalhamentoFicha;
  authEl.hidden = true;
  lobbyEl.hidden = true;
  document.querySelector("#duelo").hidden = true;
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
  document.querySelector("#comecar").hidden = saga.mensagens.length > 0 || missaoEncerrada(saga.mundo);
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

async function atualizarFichaAventura() {
  if (!fichaAtual) return;
  const characterId = fichaAtual.id;
  const fichas = await api("/api/personagens");
  fichaAtual = fichas.find((item) => item.id === characterId) || fichaAtual;
  if (sagaId) {
    const saga = await api("/api/sagas/" + sagaId);
    if (saga.detalhamentoFicha) fichaAtual.detalhamento = saga.detalhamentoFicha;
    preencherPainel(saga.mundo, saga.resumo, fichaAtual);
  } else if (mundoAtual) {
    preencherPainel(mundoAtual, resumoSagaAtual, fichaAtual);
  }
}

const MISSAO_ENCERRADA = new Set(["concluida", "falhou", "abandonada"]);

function missaoEncerrada(mundo) {
  if (!mundo) return false;
  const status = String(mundo.objetivoStatus || "").toLowerCase();
  return MISSAO_ENCERRADA.has(status) || Boolean(mundo.derrota) || Boolean(mundo.morto);
}

function atualizarEstadoMissao(mundo) {
  const encerrada = missaoEncerrada(mundo);
  const loja = document.querySelector("#loja-contexto");
  loja.hidden = encerrada || !mundo || !mundo.loja;
  const form = document.querySelector("#acao");
  const campo = form.querySelector("textarea");
  const enviar = form.querySelector("button[type=submit]");
  campo.disabled = encerrada;
  enviar.disabled = encerrada;
  if (encerrada) document.querySelector("#comecar").hidden = true;
  document.querySelector("#abandonar").hidden = encerrada || jogoEl.hidden;
  if (encerrada && !jogoEl.hidden) {
    say("Missão encerrada — volte à cidade para continuar.");
  }
}

function preencherPainel(mundo, resumo, ficha) {
  mundoAtual = mundo;
  resumoSagaAtual = resumo || "";
  atualizarEstadoMissao(mundo);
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
  preencherVitais(mundo);
  const equipamento = (ficha && ficha.detalhamento && ficha.detalhamento.equipamento) || {};
  const equipados = document.querySelector("#painel-equipados");
  equipados.replaceChildren();
  (equipamento.equipados || []).forEach((entry) => {
    const item = document.createElement("li");
    const dado = entry.dado ? " · d" + (entry.dadoVersatil ? entry.dado + "/d" + entry.dadoVersatil : entry.dado) + " " + (entry.tipoDano || "") : "";
    const ca = entry.bonusCA ? " · +" + entry.bonusCA + " CA" : "";
    item.append(document.createTextNode(entry.slotNome + ": " + entry.nome + dado + ca));
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Desequipar";
    button.addEventListener("click", () => alterarEquipamento("desequipar", entry));
    item.append(" ", button);
    equipados.append(item);
  });
  document.querySelector("#painel-equipados-vazio").hidden = equipados.childElementCount > 0;
  const itens = document.querySelector("#inventario");
  itens.replaceChildren();
  (mundo.inventario || []).forEach((nome) => {
    const item = document.createElement("li");
    item.append(document.createTextNode(nome));
    const option = (equipamento.paraEquipar || []).find((entry) => entry.nome === nome);
    if (option) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Equipar";
      button.title = "Equipar como " + option.slotNome;
      button.addEventListener("click", () => alterarEquipamento("equipar", option));
      item.append(" ", button);
    }
    itens.append(item);
  });
  document.querySelector("#inventario-vazio").hidden = itens.childElementCount > 0;
  const pistas = document.querySelector("#painel-pistas");
  pistas.replaceChildren();
  (mundo.pistas || []).forEach((texto) => {
    const item = document.createElement("li");
    item.textContent = texto;
    pistas.append(item);
  });
  document.querySelector("#painel-pistas-vazio").hidden = pistas.childElementCount > 0;
  const diario = document.querySelector("#diario");
  diario.replaceChildren();
  String(resumo || "").split("\n").map((linha) => linha.replace(/^\s*-\s*/, "").trim()).filter(Boolean).forEach((linha) => {
    const item = document.createElement("li");
    item.textContent = linha;
    diario.append(item);
  });
  document.querySelector("#diario-vazio").hidden = diario.childElementCount > 0;
  if (!ficha) return;
  preencherFichaAventura(ficha, mundo);
}

const MARCOS_ROTULOS = {
  causaDescoberta: "Causa do farol descoberta",
  guardiaoDerrotado: "Guardião superado",
  escolhaFinal: "Escolha final",
};

function preencherVitais(mundo) {
  const vitais = document.querySelector("#painel-vitais");
  vitais.replaceChildren();
  const vida = Number(mundo.vida || 0);
  const vidaMax = Math.max(1, Number(mundo.vidaMax || 1));
  const linha = document.createElement("p");
  const pe = mundo.peMax ? " · PE " + (mundo.pe ?? mundo.energia ?? 0) + "/" + mundo.peMax : "";
  const temp = mundo.vidaTemp ? " (+" + mundo.vidaTemp + " temp.)" : "";
  linha.textContent = "Vida " + vida + "/" + vidaMax + temp + pe;
  const barra = document.createElement("div");
  barra.className = "barra-vida";
  barra.setAttribute("role", "meter");
  barra.setAttribute("aria-label", "Vida");
  barra.setAttribute("aria-valuemin", "0");
  barra.setAttribute("aria-valuemax", String(vidaMax));
  barra.setAttribute("aria-valuenow", String(vida));
  const cheio = document.createElement("span");
  cheio.style.width = Math.max(0, Math.min(100, (vida / vidaMax) * 100)) + "%";
  barra.append(cheio);
  vitais.append(linha, barra);
  document.querySelector("#painel-local").textContent = mundo.local ? "Você está em: " + mundo.local : "";
  const marcos = document.querySelector("#painel-marcos");
  marcos.replaceChildren();
  const progresso = mundo.progressoConclusao || {};
  const legado = { causa_descoberta: "causaDescoberta", guardiao_derrotado: "guardiaoDerrotado", escolha_final: "escolhaFinal" };
  const lista = (mundo.marcosConclusao && mundo.marcosConclusao.length)
    ? mundo.marcosConclusao
    : (mundo.marcosConclusaoRequeridos || []).filter((marco) => legado[marco]).map((marco) => ({ id: legado[marco], rotulo: MARCOS_ROTULOS[legado[marco]] }));
  lista.forEach((marco) => {
    const chave = marco.id;
    const item = document.createElement("li");
    const feito = Boolean(progresso[chave]);
    item.dataset.feito = feito ? "true" : "false";
    item.textContent = (marco.rotulo || MARCOS_ROTULOS[chave] || chave) + (typeof progresso[chave] === "string" && progresso[chave] ? ": " + progresso[chave] : "");
    marcos.append(item);
  });
}

function rotuloEstado(estado) {
  return ({
    definido: "definido",
    descoberto: "descoberto",
    bloqueado: "bloqueado",
    nao_definido: "não definido",
    desconhecido: "desconhecido",
    registrado: "registrado",
    em_andamento: "em andamento",
    concluido: "concluído",
    abandonado: "abandonado",
    falhou: "falhou",
  })[estado] || "não definido";
}

function textoCampo(field, label) {
  if (!field) return label + ": não definido.";
  if (field.valor != null && field.valor !== "") {
    return label + ": " + field.valor + " · " + rotuloEstado(field.estado) + ".";
  }
  return label + ": " + rotuloEstado(field.estado) + ".";
}

function preencherFichaAventura(ficha, mundo) {
  const detail = ficha.detalhamento || {};
  const identity = detail.identidade || {};
  const progress = detail.progresso || {};
  const story = detail.historia || {};
  const powers = detail.poderes || {};
  const personality = detail.personalidade || {};
  const level = Number(identity.nivel || ficha.nivel || 1);
  const name = ficha.nome || "Personagem";
  document.querySelector("#ficha-aventura-titulo").textContent = name;
  if (window.rpgRetrato) {
    const ctxRetrato = {
      nome: name,
      racaId: ficha.racaId,
      racaNome: identity.raca || "",
      classeId: ficha.classeId,
      classeNome: identity.classe || "",
    };
    const retratoAtual = (ficha.ficha || {}).retrato || null;
    rpgRetrato.mostrar(document.querySelector("#ficha-aventura-retrato"), retratoAtual, ctxRetrato);
    rpgRetrato.montarSeletor(document.querySelector("#ficha-aventura-retrato-seletor"), ctxRetrato, retratoAtual, (escolha) => {
      enviarRetrato(ficha.id, escolha)
        .then((atualizada) => {
          fichaAtual = atualizada;
          preencherFichaAventura(atualizada, mundo);
          say("Retrato atualizado.");
        })
        .catch((error) => say(error.message));
    });
  }
  document.querySelector("#ficha-aventura-conceito").textContent =
    identity.conceito && identity.conceito.valor
      ? "Conceito: " + identity.conceito.valor
      : "";
  document.querySelector("#ficha-aventura-identidade").textContent = [
    identity.raca,
    identity.origemEstado === "definido" ? identity.origem : "",
    [identity.classe, identity.subclasse].filter(Boolean).join(" / "),
    identity.via && identity.via !== "Nenhuma" ? "Via " + identity.via : "",
    identity.traco && identity.traco !== "Nenhum" ? "Traço " + identity.traco : "",
    "Nível " + level,
  ].filter(Boolean).join(" · ");
  const xpText = progress.xpProximoNivel == null
    ? "XP " + (progress.xp || 0) + " · nível máximo"
    : "XP " + (progress.xp || 0) + " · faltam " + (progress.xpRestante || 0)
      + " para o nível " + progress.nivelSeguinte + " (" + progress.xpProximoNivel + " XP)";
  document.querySelector("#ficha-aventura-xp").textContent = xpText;

  const currentHp = mundo && mundo.vida != null ? mundo.vida : ficha.vida;
  const maxHp = mundo && mundo.vidaMax != null ? mundo.vidaMax : ficha.vidaMax;
  document.querySelector("#ficha-aventura-vida").textContent = "PV atuais: " + currentHp + "/" + maxHp + ".";
  const currentPe = mundo && mundo.pe != null ? mundo.pe : ficha.peMax;
  const maxPe = mundo && mundo.peMax != null ? mundo.peMax : detail.recursos && detail.recursos.peMax;
  const reserve = detail.recursos && detail.recursos.reserva;
  document.querySelector("#ficha-aventura-pe").textContent =
    "PE: " + (currentPe || 0) + "/" + (maxPe || 0) + (reserve ? " · reserva " + reserve : "");
  const characterSheet = ficha.ficha || {};
  const pending = Boolean(ficha.pendente);
  document.querySelector("#subir").hidden = !pending;
  document.querySelector("#asi").hidden = !pending;
  document.querySelector("#asi-rotulo").hidden = !pending;
  document.querySelector("#rito").hidden = !characterSheet.ritoPronto;

  document.querySelector("#ficha-aventura-passado").textContent =
    textoCampo(story.passado, "Passado");
  document.querySelector("#ficha-aventura-procedencia").textContent =
    textoCampo(story.procedencia, "Procedência");
  document.querySelector("#ficha-aventura-motivacoes").textContent =
    textoLista(story.motivacoes, "Motivações");
  const recordedHistory = story.acontecimentos && story.acontecimentos.itens || [];
  document.querySelector("#ficha-aventura-historico").textContent = recordedHistory.length
    ? textoAcontecimentos(story.acontecimentos)
    : "Acontecimentos: nenhum registrado.";
  const currentObjective = story.objetivoAtual || {};
  document.querySelector("#ficha-aventura-objetivo").textContent = currentObjective.valor
    ? "Objetivo atual: " + currentObjective.valor + " · " + rotuloEstado(currentObjective.estado) + "."
    : textoLista(story.objetivos, "Objetivos pessoais");

  const energy = powers.energia || {};
  document.querySelector("#ficha-aventura-energia").textContent =
    "Energia: " + (energy.fonte || rotuloEstado(energy.estado))
      + (energy.fonte ? " · " + (energy.peMax || 0) + " PE (" + (energy.reserva || "sem reserva") + ")" : "");
  document.querySelector("#ficha-aventura-especializacao").textContent =
    textoLista(powers.especializacao, "Especializações");
  const abilities = (powers.habilidadesNivel1 && powers.habilidadesNivel1.itens || []).map((ability) => ({
    nome: ability.nome
      + (ability.pendente ? " · escolha pendente" + (ability.escolha ? ": " + ability.escolha : "") : "")
      + (ability.descricao ? " — " + ability.descricao : ""),
  }));
  preencherLista("#ficha-aventura-habilidades", "#ficha-aventura-habilidades-vazio", abilities);
  const techniques = (powers.tecnicas && powers.tecnicas.itens || []).map((technique) => ({
    nome: (technique.nome || "Técnica") + (technique.disponivel ? " · disponível" : " · registrado; uso não validado pelo motor"),
  }));
  preencherLista("#ficha-aventura-tecnicas", "#ficha-aventura-tecnicas-vazio", techniques);
  const deck = (powers.deck && powers.deck.itens || []).map((entry) => ({
    nome: (typeof entry === "string" ? entry : entry.nome || "Técnica")
      + " · registro, não valida disponibilidade",
  }));
  preencherLista("#ficha-aventura-deck", "#ficha-aventura-deck-vazio", deck);
  const availableForms = powers.transformacoes && powers.transformacoes.itens || [];
  const activeForms = mundo && mundo.formas || [];
  const activeIds = new Set(activeForms.map((form) => form.id));
  const forms = availableForms.map((form) => ({
    nome: form.nome + (activeIds.has(form.id) ? " · ativa" : " · desbloqueada"),
  }));
  activeForms.forEach((form) => {
    if (!availableForms.some((option) => option.id === form.id)) {
      forms.push({ nome: form.nome + " · ativa" });
    }
  });
  preencherLista("#ficha-aventura-transformacoes", "#ficha-aventura-transformacoes-vazio", forms);

  document.querySelector("#ficha-aventura-tracos").textContent =
    textoLista(personality.tracos, "Traços de personalidade");
  document.querySelector("#ficha-aventura-comportamento").textContent =
    textoCampo(personality.comportamento, "Características comportamentais");
  const relations = personality.relations || personality.relacoes || {};
  document.querySelector("#ficha-aventura-relacoes").textContent =
    relations.itens && relations.itens.length
      ? textoLista(relations, "Relações importantes")
      : "Nenhuma relação registrada.";

  const stats = (detail.estatisticas || []).map((stat) => {
    if (stat.id !== "pv") return stat;
    return { ...stat, valor: currentHp + "/" + maxHp };
  });
  renderizarDetalhamento({ ...detail, estatisticas: stats }, document.querySelector("#ficha-aventura"));
  renderizarEquipamentos(mundo, detail.equipamento || {});

  const track = document.querySelector("#ficha-aventura-trilha");
  track.replaceChildren();
  (detail.trilhaNiveis || []).forEach((entry) => {
    const item = document.createElement("li");
    item.dataset.unlocked = entry.desbloqueado ? "true" : "false";
    item.textContent = "Nível " + entry.nivel + (entry.desbloqueado ? " · desbloqueado" : " · bloqueado");
    (entry.marcos || []).forEach((milestone) => {
      const description = document.createElement("small");
      description.textContent = milestone.nome + ": " + milestone.descricao
        + (milestone.pendente
          ? " — escolha pendente" + (milestone.escolha ? ": " + milestone.escolha : "")
          : "");
      item.append(description);
    });
    track.append(item);
  });
}

function textoLista(field, label) {
  const entries = field && Array.isArray(field.itens) ? field.itens : [];
  if (entries.length) {
    return label + ": " + entries.map((entry) => typeof entry === "string"
      ? entry
      : entry && typeof entry === "object" ? (entry.nome || entry.descricao || JSON.stringify(entry))
        : String(entry)).join(", ") + " · " + rotuloEstado(field.estado) + ".";
  }
  return label + ": " + rotuloEstado(field && field.estado) + ".";
}

function textoAcontecimentos(field) {
  const entries = field && Array.isArray(field.itens) ? field.itens : [];
  const descriptions = entries.map((entry) => {
    if (!entry || typeof entry !== "object") return String(entry);
    const title = entry.titulo || entry.nome || entry.descricao || "Acontecimento";
    const detail = entry.titulo && entry.descricao ? " — " + entry.descricao : "";
    const context = [entry.quando, entry.local].filter(Boolean).join(" · ");
    return title + detail + (context ? " (" + context + ")" : "");
  });
  return "Acontecimentos: " + descriptions.join("; ") + " · "
    + rotuloEstado(field && field.estado) + ".";
}

function preencherLista(listSelector, emptySelector, entries) {
  const list = document.querySelector(listSelector);
  list.replaceChildren();
  (Array.isArray(entries) ? entries : entries ? [entries] : []).forEach((entry) => {
    const item = document.createElement("li");
    item.textContent = typeof entry === "string" ? entry
      : entry && typeof entry === "object" ? (entry.nome || entry.name || JSON.stringify(entry))
        : String(entry);
    list.append(item);
  });
  document.querySelector(emptySelector).hidden = list.childElementCount > 0;
}

function renderizarEquipamentos(mundo, equipment) {
  const inventory = document.querySelector("#ficha-aventura-inventario");
  inventory.replaceChildren();
  (mundo && mundo.inventario || []).forEach((name) => {
    const item = document.createElement("li");
    item.append(document.createTextNode(name));
    const option = (equipment.paraEquipar || []).find((entry) => entry.nome === name);
    if (option) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Equipar como " + option.slotNome;
      button.addEventListener("click", () => alterarEquipamento("equipar", option));
      item.append(" ", button);
    }
    inventory.append(item);
  });
  document.querySelector("#ficha-aventura-inventario-vazio").hidden = inventory.childElementCount > 0;

  const equipped = document.querySelector("#ficha-aventura-equipamento");
  equipped.replaceChildren();
  (equipment.equipados || []).forEach((entry) => {
    const item = document.createElement("li");
    item.append(document.createTextNode(entry.slotNome + ": " + entry.nome
      + (entry.bonusCA ? " (+" + entry.bonusCA + " CA)" : "")));
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Desequipar";
    button.addEventListener("click", () => alterarEquipamento("desequipar", entry));
    item.append(" ", button);
    equipped.append(item);
  });
  document.querySelector("#ficha-aventura-equipamento-vazio").hidden = equipped.childElementCount > 0;
}

async function alterarEquipamento(action, item) {
  if (!sagaId) return;
  try {
    const data = await api("/api/sagas/" + sagaId + "/equipamento", {
      method: "POST",
      body: JSON.stringify(action === "equipar"
        ? { acao: action, item: item.nome }
        : { acao: action, slot: item.slot }),
    });
    if (fichaAtual && data.detalhamentoFicha) fichaAtual.detalhamento = data.detalhamentoFicha;
    document.querySelector("#mundo").textContent = resumoMundo(data.mundo);
    preencherPainel(data.mundo, resumoSagaAtual, fichaAtual);
    say((data.linhas || []).join(" "));
  } catch (error) {
    say(error.message);
  }
}

document.querySelector("#abrir-ficha-aventura").addEventListener("click", () => {
  if (fichaAtual) document.querySelector("#ficha-aventura").showModal();
});
document.querySelector("#fechar-ficha-aventura").addEventListener("click", () => {
  document.querySelector("#ficha-aventura").close();
});

function ativarAba(id) {
  // Cada lista de abas é independente (hub do lobby x painel da aventura).
  const escolhida = document.getElementById(id);
  const lista = (escolhida && escolhida.closest("[role=tablist]")) || document;
  lista.querySelectorAll("[role=tab]").forEach((tab) => {
    const selected = tab.id === id;
    tab.setAttribute("aria-selected", selected ? "true" : "false");
    document.getElementById(tab.getAttribute("aria-controls")).hidden = !selected;
  });
}

document.querySelectorAll("[role=tab]").forEach((tab) => {
  tab.addEventListener("click", () => ativarAba(tab.id));
});
document.querySelectorAll("[role=tablist]").forEach((list) => {
  list.addEventListener("keydown", (event) => {
    const tabs = [...list.querySelectorAll("[role=tab]")];
    const index = tabs.indexOf(document.activeElement);
    if (index < 0) return;
    let next = null;
    if (event.key === "ArrowRight") next = tabs[(index + 1) % tabs.length];
    else if (event.key === "ArrowLeft") next = tabs[(index - 1 + tabs.length) % tabs.length];
    else if (event.key === "Home") next = tabs[0];
    else if (event.key === "End") next = tabs[tabs.length - 1];
    if (next) {
      event.preventDefault();
      next.focus();
      next.click();
    }
  });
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
        let fichaRefreshError = "";
        atual.textContent = semEmoji(data.narrativa || atual.textContent);
        document.querySelector("#objetivo").textContent = textoObjetivo(data);
        document.querySelector("#mundo").textContent = resumoMundo(data.mundo);
        document.querySelector("#saga-titulo").textContent = data.titulo || document.querySelector("#saga-titulo").textContent;
        preencherPainel(data.mundo, data.resumo, fichaAtual);
        try {
          await atualizarFichaAventura();
        } catch (error) {
          fichaRefreshError = error.message;
        }
        if (data.cota) {
          const limite = data.cota.limite == null ? "sem teto" : data.cota.usados + "/" + data.cota.limite;
          const texto = "Plano " + data.cota.plano + " · turnos hoje " + limite;
          document.querySelector("#meta").textContent = texto;
          document.querySelector("#meta-jogo").textContent = texto;
        }
        document.querySelector("#comecar").hidden = true;
        document.querySelector("#texto").value = "";
        say(fichaRefreshError
          ? "A cena foi atualizada, mas não foi possível atualizar a ficha: " + fichaRefreshError
          : "");
        settled = true;
        await carregarSagas();
      } else if (event === "troca") {
        atual.textContent = semEmoji(data.texto || "");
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

document.querySelector("#abandonar").addEventListener("click", async () => {
  if (!sagaId) return;
  try {
    const data = await api("/api/sagas/" + sagaId + "/abandonar", { method: "POST", body: "{}" });
    sagaId = "";
    localStorage.removeItem("sagaId");
    say((data.linhas || []).join(" "));
    mostrarLobby();
    await carregarSagas();
    await carregarFichas();
    await carregarCidade().catch(() => {});
  } catch (error) {
    say(error.message);
  }
});

if (token) {
  abrirJogo().catch(() => {
    token = "";
    localStorage.removeItem("token");
    say("Entre de novo.");
  });
}
