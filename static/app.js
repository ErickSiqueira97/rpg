const statusEl = document.querySelector("#status");
const authEl = document.querySelector("#auth");
const lobbyEl = document.querySelector("#lobby");
const jogoEl = document.querySelector("#jogo");
const logEl = document.querySelector("#log");
const fichaDialog = document.querySelector("#ficha-dialog");
const asiEl = document.querySelector("#asi");
// Sessão em cookie HttpOnly: o navegador manda o cookie sozinho e o JS nunca vê o token. Aqui fica só a
// marca "há sessão" (localStorage "sessao"). O "token" antigo do localStorage é trocado pelo cookie uma vez.
let token = localStorage.getItem("sessao") || (localStorage.getItem("token") ? "1" : "");
let sagaId = "";
let fichaAtual = null;
let mundoAtual = null;
let pistasTodasAbertas = false; // Diário: "Ver todas" as pistas achadas
let resumoSagaAtual = "";
let jogadorId = "";
let ultimoTextoQuero = "";
let sugestaoAtual = null;
// Criação livre: peças do kit de poderes que o jogador trocou na revisão (fonte, habilidade, técnica).
// Vazio = o kit do arquétipo, como sempre foi. O motor confere tudo ao criar.
let kitTrocas = {};
// Criação livre (Fase 2): arma inicial escolhida na revisão; vazio = a sugestão da classe/arquétipo.
let itemInicialEscolha = "";
let referenciaFicha = null;
let referenciaConteudo = null;
let cidadePersonagemId = "";
let combateEmCurso = false;
let cidadeData = null;
let missoesCatalogo = null;
let fichasAtuais = [];

// A linha de status pertence à tela em que nasceu (U2): ao trocar de tela (entrada, lobby, missão,
// mesa de grupo, duelo) ou de aba do lobby, a mensagem velha sai, para não aparecer fora de contexto.
const TELAS_STATUS = ["auth", "lobby", "jogo", "grupo-mesa", "duelo"];
function telaAtualDoStatus() {
  const tela = TELAS_STATUS.find((id) => { const el = document.getElementById(id); return el && !el.hidden; }) || "";
  if (tela !== "lobby") return tela;
  const aba = document.querySelector('#lobby [id^="tela-tab-"][aria-selected="true"]');
  return "lobby:" + (aba ? aba.id : "");
}
function say(text) {
  statusEl.textContent = text || "";
  statusEl.dataset.tela = text ? telaAtualDoStatus() : "";
}
function limparStatusDeOutraTela() {
  if (statusEl.textContent && statusEl.dataset.tela !== telaAtualDoStatus()) say("");
}
if (typeof MutationObserver === "function") {
  const vigia = new MutationObserver(limparStatusDeOutraTela);
  TELAS_STATUS.forEach((id) => {
    const el = document.getElementById(id);
    if (el) vigia.observe(el, { attributes: true, attributeFilter: ["hidden"] });
  });
  document.querySelectorAll('#lobby [id^="tela-tab-"]').forEach((aba) => vigia.observe(aba, { attributes: true, attributeFilter: ["aria-selected"] }));
}

// Resultado de ação com item (equipar, desequipar, descartar, comprar, usar, baú): aviso rápido
// visível em qualquer ponto da tela, em vez da linha de status do topo (2c).
function avisarItem(texto, tipo, acao) {
  if (window.rpgAviso) rpgAviso.mostrar(texto, tipo, acao);
  else say(texto);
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

async function api(path, options = {}, repetida = false) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  const response = await fetch(path, Object.assign({}, options, { headers }));
  const type = response.headers.get("content-type") || "";
  if (type.includes("text/event-stream")) return response;
  const data = await response.json().catch(() => ({}));
  // Fase 0 (A1): ação recusada por falta do aceite do termo de conduta. Em vez de um beco sem
  // saída, abre o modal na hora, sem recarregar; aceitou, a mesma ação segue (uma vez só).
  if (response.status === 403 && data.codigo === "termo" && !repetida) {
    if (await exigirTermo()) {
      const outra = Object.assign({}, options);
      // O prazo da ação corria enquanto o jogador lia o termo: a repetição ganha um prazo novo.
      if (outra.signal && outra.signal.aborted) outra.signal = AbortSignal.timeout(95000);
      return api(path, outra, true);
    }
  }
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
// Qualquer mudança no formulário: atualiza o resumo e agenda nova prévia do motor.
function invalidarRevisao() {
  if (typeof agendarPrevia === "function") agendarPrevia();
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
    corpo: (document.querySelector('#ficha-corpo input[name="corpo"]:checked') || {}).value || "masculino",
    // A referência só escolhe o tipo: o servidor usa o arquétipo se bater com a classe; senão, a classe e a subclasse.
    arquetipoId: sugestaoAtual && sugestaoAtual.buildId ? sugestaoAtual.buildId : "",
    idade: document.querySelector("#idade").value.trim(),
    kitPersonalizado: Object.assign({}, kitTrocas),
    itemInicial: itemInicialEscolha,
  };
}

function renderizarDetalhamento(detalhamento, raiz) {
  const atributosLista = raiz.querySelector("[data-detalhamento-atributos]");
  const estatisticasLista = raiz.querySelector("[data-detalhamento-estatisticas]");
  const periciasLista = raiz.querySelector("[data-detalhamento-pericias]");
  atributosLista.replaceChildren();
  // Atributos em grade: nome pequeno, valor grande e o modificador num selo; a conta embaixo.
  atributosLista.classList.add("atributos-grade");
  (detalhamento.atributos || []).forEach((atributo) => {
    const item = document.createElement("li");
    item.className = "atributo-celula";
    const nome = document.createElement("span");
    nome.className = "atributo-nome";
    nome.textContent = atributo.nome;
    const valor = document.createElement("strong");
    valor.className = "atributo-valor";
    valor.textContent = String(atributo.total);
    item.append(nome, valor);
    if (atributo.modificador != null) {
      const mod = document.createElement("span");
      mod.className = "atributo-mod";
      const m = Number(atributo.modificador);
      mod.textContent = (m >= 0 ? "+" : "") + m;
      mod.setAttribute("aria-label", "modificador " + (m >= 0 ? "+" : "") + m);
      item.append(mod);
    }
    const fontes = document.createElement("small");
    fontes.textContent = atributo.resumo;
    item.title = atributo.resumo || "";
    item.append(fontes);
    atributosLista.append(item);
  });
  estatisticasLista.replaceChildren();
  // Estatísticas em tiles (UX5-04, L8): nome pequeno e valor grande; a fórmula aparece no toque.
  estatisticasLista.classList.add("stat-ficha-grade");
  (detalhamento.estatisticas || []).forEach((estatistica, n) => {
    const item = document.createElement("li");
    item.className = "stat-ficha";
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "stat-ficha-botao";
    const nome = document.createElement("span");
    nome.className = "stat-ficha-nome";
    const valor = document.createElement("strong");
    valor.className = "stat-ficha-valor";
    // "CA 11" e "PV 9/9" chegam com o número separado; "Iniciativa +2" pode vir só no nome.
    const partes = estatistica.valor == null ? String(estatistica.nome).match(/^(.*?)\s+([+\-−]?\d[\d/]*)$/) : null;
    nome.textContent = partes ? partes[1] : estatistica.nome;
    const comSinal = ["iniciativa", "proficiencia"].includes(estatistica.id) && typeof estatistica.valor === "number";
    valor.textContent = partes ? partes[2] : estatistica.valor == null ? "—" : comSinal ? (estatistica.valor >= 0 ? "+" : "−") + Math.abs(estatistica.valor) : String(estatistica.valor);
    botao.append(nome, valor);
    const formula = document.createElement("small");
    formula.className = "stat-ficha-formula";
    formula.id = (raiz.id || "ficha") + "-formula-" + n;
    formula.textContent = estatistica.formula || "";
    formula.hidden = true;
    botao.setAttribute("aria-expanded", "false");
    botao.setAttribute("aria-controls", formula.id);
    botao.addEventListener("click", () => {
      const abrir = formula.hidden;
      formula.hidden = !abrir;
      botao.setAttribute("aria-expanded", abrir ? "true" : "false");
    });
    item.append(botao, formula);
    estatisticasLista.append(item);
  });
  periciasLista.replaceChildren();
  (detalhamento.pericias || []).forEach((pericia) => {
    const item = document.createElement("li");
    // O total que a mesa usa, já somado, e a conta logo depois (bug 6 do playtest de 15/12).
    const total = typeof pericia.total === "number" ? " " + (pericia.total >= 0 ? "+" : "") + pericia.total + " (" + pericia.origem + ")" : "";
    item.textContent = pericia.nome + total + " — fonte: " + pericia.fontes.join(", ");
    periciasLista.append(item);
  });
  if (!periciasLista.childElementCount) {
    const item = document.createElement("li");
    item.textContent = "Nenhuma perícia proficiente.";
    periciasLista.append(item);
  }
  // Armas, armaduras e escudo da classe, na mesma lista (texto pronto do servidor).
  (detalhamento.proficiencias || []).forEach((p) => {
    const item = document.createElement("li");
    item.textContent = p.nome + ": " + p.valor;
    periciasLista.append(item);
  });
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
  const aviso = document.querySelector("#atributos-aviso");
  if (aviso) {
    const restantes = budget - cost;
    if (!validAttributes || !bonusOrigemValido()) {
      aviso.textContent = !validAttributes
        ? "A compra passou do limite: reduza algum atributo."
        : "Escolha o bônus da origem: +2 e +1, ou +1 em três dos atributos destacados.";
      aviso.dataset.grave = "true";
      aviso.hidden = false;
    } else if (restantes > 0) {
      aviso.textContent = "Ainda restam " + restantes + " ponto(s). Você pode criar assim, mas pontos não gastos não ficam guardados.";
      aviso.dataset.grave = "false";
      aviso.hidden = false;
    } else {
      aviso.hidden = true;
    }
  }
  document.querySelectorAll("[data-bonus]").forEach((button) => {
    button.dataset.permitido = button.disabled ? "false" : "true";
  });
  const dicaPontos = document.querySelector("#pontos-dica");
  if (dicaPontos) dicaPontos.hidden = !(validAttributes && budget - cost === 0);
  avisarAtributoDaClasse();
  // Resultado da etapa IV acompanha cada + e − na hora; o motor confirma quando a compra fecha.
  if (typeof etapaAtual !== "undefined" && etapaAtual === 4) {
    renderizarResultadoLocal();
    if (validAttributes && bonusOrigemValido() && budget - cost === 0) agendarPreviaAtributos();
  }
}

// Aviso suave (não bloqueia): pontos fora do atributo principal da classe.
function avisarAtributoDaClasse() {
  const aviso = document.querySelector("#atributos-classe-aviso");
  if (!aviso || !catalogo) return;
  const classe = catalogo.classes.find((item) => item.id === document.querySelector("#classe").value);
  const principal = classe && classe.atributo;
  if (!principal) { aviso.hidden = true; return; }
  const valores = atributos();
  const total = (nome) => Number(valores[nome] || 0) + Number(bonusOrigem[nome] || 0);
  const maiorOutro = Math.max(...Object.keys(valores).filter((nome) => nome !== principal).map(total));
  const nomes = catalogo.nomesAtributos || {};
  const nome = nomes[principal] || principal;
  aviso.hidden = total(principal) >= maiorOutro;
  aviso.textContent = aviso.hidden ? "" : "Essa classe usa " + nome + " para atacar; seu " + nome + " está em " + total(principal) + ".";
}

let ultimaPreviaAtributos = null;
let previaAtributosTimer = 0;
function agendarPreviaAtributos() {
  clearTimeout(previaAtributosTimer);
  previaAtributosTimer = setTimeout(() => { if (etapaAtual === 4) renderizarPreviaEtapa(); }, 250);
}

// Tabela de Resultado montada no navegador com os valores atuais (base + bônus da origem); os
// bônus de raça/classe e PV/CA vêm da última prévia do motor.
function renderizarResultadoLocal() {
  if (!catalogo) return;
  const valores = atributos();
  const anteriores = {};
  ((ultimaPreviaAtributos && ultimaPreviaAtributos.atributos) || []).forEach((attr) => { anteriores[attr.id] = attr; });
  const nomes = catalogo.nomesAtributos || {};
  const detalhamento = {
    atributos: Object.keys(valores).map((id) => {
      const antes = anteriores[id] || {};
      const base = Number(valores[id] || 0);
      const origem = Number(bonusOrigem[id] || 0);
      const extra = Number(antes.raca || 0) + Number(antes.classe || 0) + Number(antes.outros || 0);
      const total = base + origem + extra;
      return { id, nome: antes.nome || nomes[id] || id, base, origem, raca: antes.raca || 0, classe: antes.classe || 0,
        outros: antes.outros || 0, total, modificador: Math.floor((total - 10) / 2) };
    }),
    estatisticas: (ultimaPreviaAtributos && ultimaPreviaAtributos.estatisticas) || [],
  };
  renderizarResultadoAtributos({ detalhamento, local: true }, null);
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

const NOMES_ATRIBUTO = {
  forca: "Força", agilidade: "Agilidade", vigor: "Vigor",
  percepcao: "Percepção", intelecto: "Intelecto", essencia: "Essência",
};
function nomeAtributo(id) {
  return (catalogo && catalogo.nomesAtributos && catalogo.nomesAtributos[id]) || NOMES_ATRIBUTO[id] || id;
}
function nomePericia(id) {
  return (catalogo && catalogo.nomesPericias && catalogo.nomesPericias[id]) || String(id).replace(/_/g, " ");
}

// Cada escolha vira um verbete: o que dá, o que custa, o que exige. Nada escondido em tooltip.
function camposDaOpcao(type, item) {
  if (!item || typeof item !== "object") return null;
  if (type === "raca" && item.texto) {
    return [["Papel", item.papel], ["Dons", item.texto], ["Fraqueza", item.fraqueza]];
  }
  if (type === "origem-id" && item.talento) {
    return [
      ["Talento", item.talento],
      ["Perícias", (item.pericias || []).map(nomePericia).join(", ")],
      ["Bônus de atributo em", (item.atributos || []).map(nomeAtributo).join(", ")],
    ];
  }
  if (type === "classe" && item.dado) {
    return [
      ["Dado de vida", item.dado],
      ["Salvaguardas", (item.salvaguardas || []).map(nomeAtributo).join(" e ")],
      ["Perícias da classe", (item.pericias || []).map(nomePericia).join(", ")],
      ["Subclasses", (item.subclasses || []).join(", ")],
    ];
  }
  if (type === "subclasse" && item.foco) {
    const marco = item.marco || {};
    return [
      ["Estilo", item.resumo],
      ["Foco", item.foco],
      [marco.nivel ? "No nível " + marco.nivel : "Marco", marco.nome ? marco.nome + ": " + marco.efeito : ""],
      ["Herda da classe", item.dadosHerdados],
    ];
  }
  if (type === "via" && item.atributo) {
    return [["Atributo", nomeAtributo(item.atributo)], ["Dano", item.dano], ["Fraqueza", item.fraqueza]];
  }
  if (type === "traco" && item.beneficio) {
    if (item.id === "dom_singular" && efeitoDomSingular) {
      return [["Benefício", efeitoDomSingular.beneficio], ["Custo", efeitoDomSingular.custo]];
    }
    return [["Benefício", item.beneficio], ["Custo", item.custo]];
  }
  return null;
}

function atualizarResumoSelecionado(type, selected, element) {
  element.replaceChildren();
  if (!selected) return;
  const campos = camposDaOpcao(type, selected);
  if (!campos) {
    element.textContent = resumoOpcao(type, selected);
    return;
  }
  const lista = document.createElement("dl");
  lista.className = "verbete";
  campos.filter(([, valor]) => valor).forEach(([termo, valor]) => {
    const dt = document.createElement("dt");
    dt.textContent = termo;
    const dd = document.createElement("dd");
    dd.textContent = valor;
    lista.append(dt, dd);
  });
  const titulo = document.createElement("p");
  titulo.className = "verbete-titulo";
  titulo.textContent = typeof selected === "string" ? selected : selected.nome;
  element.append(titulo, lista);
}

// Emblema de cada classe nos cartões da criação: a arma ou o objeto que define o ofício,
// no mesmo medalhão gravado dos itens.
const EMBLEMA_CLASSE = {
  espadachim: "rapieira", furioso: "machado", punho_de_aura: "luvas", sombra: "adaga", cacador: "arco",
  sentinela: "escudo", exorcista: "maca", grimorista: "pergaminho", alquimista: "pocao", desperto: "faixa",
  invocador: "anel", devoto: "mitra", idolo: "plumas", cozinheiro_de_batalha: "frigideira",
};

// Uma linha de descrição por classe, dentro do próprio cartão (UX-2). Só texto de exibição:
// as regras da classe continuam vindo do catálogo.
const DESCRICAO_CLASSE = {
  espadachim: "Duelista de lâmina que vence pela técnica e pelo controle da distância.",
  furioso: "Força bruta na linha de frente: muita vida e golpes pesados.",
  punho_de_aura: "Artista marcial ágil que luta de mãos nuas e libera aura nos golpes.",
  sombra: "Furtivo e veloz: ataca de surpresa e some antes da resposta.",
  cacador: "Rastreador que estuda a presa e acerta de longe.",
  sentinela: "Protetor de escudo que segura a linha e cuida de quem está atrás.",
  exorcista: "Ocultista que canaliza pactos e forças sombrias contra o inimigo.",
  grimorista: "Mago estudioso que molda os elementos em feitiços de área e controle.",
  alquimista: "Inventor de compostos: bombas, remédios e misturas que viram a luta.",
  desperto: "Poder inato que desperta no sangue: sopros, dons e mutações.",
  invocador: "Chama criaturas, sombras e feras para lutar ao seu lado.",
  devoto: "Fé que cura os aliados e queima os inimigos com energia radiante.",
  idolo: "Presença de palco que inspira os aliados e distrai os inimigos.",
  cozinheiro_de_batalha: "Suporte que transforma ingredientes em refeições de vigor e vantagem.",
  artifice: "Engenhoso com armaduras, armas de fogo e autômatos.",
};

// O que cabe no cartão: uma linha curta. O verbete completo aparece só para o escolhido.
function linhaCurta(type, item) {
  if (!item || typeof item !== "object") return "";
  if (type === "classe") return DESCRICAO_CLASSE[item.id] || "";
  if (type === "raca" && item.papel) return item.papel;
  if (type === "origem-id" && item.talento) return "Talento: " + item.talento;
  if (type === "traco" && item.beneficio) {
    return item.id === "dom_singular" && efeitoDomSingular ? efeitoDomSingular.beneficio : item.beneficio;
  }
  if (type === "via" && item.atributo) return nomeAtributo(item.atributo) + " · " + item.dano;
  if (type === "subclasse" && item.foco) return item.resumo || item.foco;
  return item.resumo || "";
}

function emblemaDaOpcao(type, item) {
  const tipoArte = { classe: "classes", via: "vias" }[type];
  const P = window.rpgInventario && rpgInventario.pecas;
  const baseArte = P && tipoArte && typeof item === "object" ? P.arteDe(tipoArte, item.id) : null;
  // Classe e Via com emblema: a gravura aprovada (static/arte-ia.js) ou, na falta dela, o ícone SVG.
  if (P && typeof item === "object" && (type === "classe" || baseArte)) {
    P.garantirIcones();
    const emblema = document.createElement("span");
    emblema.className = "inv-moldura inv-medalha classe-emblema";
    emblema.dataset.raridade = "raro";
    const svgEmblema = () => P.icone(EMBLEMA_CLASSE[item.id] || "espada");
    if (baseArte) {
      emblema.dataset.arte = "ia";
      emblema.append(P.imagemArte(baseArte, 64, "", svgEmblema));
    } else {
      emblema.append(svgEmblema());
    }
    return emblema;
  }
  // Sem gravura: monograma no mesmo medalhão de papel (inicial do nome).
  const nome = typeof item === "string" ? item : item.nome || "";
  const mono = document.createElement("span");
  mono.className = "opcao-monograma";
  mono.setAttribute("aria-hidden", "true");
  mono.textContent = nome.replace(/^(Sem|Nenhum)\b.*/, "—").charAt(0).toUpperCase();
  return mono;
}

// Trilho que rola de lado (celular): o cartão escolhido fica à vista, sem mexer na rolagem vertical.
function rolarParaEscolhido(trilho, cartao) {
  if (!trilho || !cartao || trilho.scrollWidth <= trilho.clientWidth + 1) return;
  const inicio = cartao.offsetLeft - trilho.offsetLeft;
  if (inicio < trilho.scrollLeft || inicio + cartao.offsetWidth > trilho.scrollLeft + trilho.clientWidth) {
    trilho.scrollLeft = Math.max(0, inicio - 16);
  }
}

// Cartão inteiro escolhe (o botão "Escolher" cobre o cartão); o escolhido fica marcado e o
// verbete dele aparece logo abaixo da fileira.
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
    const jaSelecionada = select.value === value;
    card.setAttribute("aria-current", jaSelecionada ? "true" : "false");
    card.append(emblemaDaOpcao(type, item));
    if (type === "classe" || type === "via") card.classList.add("catalog-option-classe");
    const title = document.createElement("h4");
    title.textContent = name;
    if (type === "classe" && typeof item === "object" && item.dado) {
      const dado = document.createElement("span");
      dado.className = "classe-dado";
      dado.textContent = "Vida " + item.dado;
      title.append(" ", dado);
    }
    card.append(title);
    const curta = linhaCurta(type, item);
    if (curta) {
      const summary = document.createElement("p");
      summary.textContent = curta;
      card.append(summary);
    }
    const choose = document.createElement("button");
    choose.type = "button";
    choose.className = "opcao-escolher";
    choose.textContent = jaSelecionada ? "Selecionada" : "Escolher";
    choose.setAttribute("aria-label", (jaSelecionada ? "Selecionada: " : "Escolher ") + name);
    choose.setAttribute("aria-pressed", jaSelecionada ? "true" : "false");
    if (jaSelecionada) {
      choose.classList.add("opcao-selecionada");
      card.classList.add("catalog-option-atual");
    }
    choose.addEventListener("click", (event) => {
      event.stopPropagation();
      if (select.value === value) return;
      select.value = value;
      select.dispatchEvent(new Event("change", { bubbles: true }));
      renderCatalogPicker(type, items);
      const novo = options.querySelector(`[data-value="${CSS.escape(value)}"] .opcao-escolher`);
      if (novo) novo.focus({ preventScroll: true });
    });
    card.append(choose);
    options.append(card);
  });
  const selected = items.find((item) =>
    (typeof item === "string" ? item : item.id) === select.value
  );
  const selectedSummary = document.querySelector(`[data-selected-summary-for="${type}"]`);
  if (selectedSummary) {
    atualizarResumoSelecionado(type, selected, selectedSummary);
  }
  picker.open = true;
  rolarParaEscolhido(options, options.querySelector(".catalog-option-atual"));
  picker.querySelector("summary").textContent = selected
    ? "Selecionado: " + (typeof selected === "string" ? selected : selected.nome)
    : "Ver opções";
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
  atualizarAvisosRegras();
  atualizarResumoVivo();
}

function sincronizarClasse() {
  const classe = catalogo.classes.find((item) => item.id === document.querySelector("#classe").value);
  const subclasses = classe.subclasseDetalhes || [];
  preencherSelecao(document.querySelector("#subclasse"), subclasses, (item) => item.nome);
  renderCatalogPicker("subclasse", subclasses);
}

// Trocar de origem tira o bônus da origem anterior e aplica o padrão da nova (+2 e +1).
// manterBonus só vale como true explícito: o listener de "change" passa o evento como 1º argumento.
function sincronizarOrigem(manterBonus) {
  const origem = catalogo.origens.find((item) => item.id === document.querySelector("#origem-id").value);
  document.querySelector("#origem").value = origem.nome;
  if (manterBonus !== true) {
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
document.querySelector("#origem-id").addEventListener("change", () => sincronizarOrigem());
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
  // O nome que o jogador digitou fica. A sugestão nunca escreve o nome do arquétipo no campo Nome.
  const campoNome = document.querySelector("#nome");
  if (!document.querySelector("#conceito").value.trim()) document.querySelector("#conceito").value = data.conceito || "";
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
    renderCatalogPicker("origem-id", catalogo.origens);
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
  kitTrocas = {};
  itemInicialEscolha = "";
  atualizarDicaVia(data);
  document.querySelector("#arquetipo-opcoes").hidden = true;
  document.querySelector("#nao-e-isso").hidden = !data.podeCorrigir;
  mostrarResumoSugestao(data);
  const aviso = document.querySelector("#nome-protegido");
  if (aviso) {
    aviso.hidden = !data.nomeProtegido;
    aviso.textContent = data.nomeProtegido
      ? "“" + data.nomeProtegido + "” é um personagem de outra obra: o nome dele não pode entrar na ficha (direitos do autor). "
        + "Usei só o estilo. Dê ao seu herói um nome seu."
      : "";
  }
  if (!campoNome.value.trim()) campoNome.placeholder = "Dê um nome"; // curto: cabe inteiro ao lado de "Gerar" em 360 px (D2, regra 5)
  atualizarAvisosRegras();
  invalidarRevisao();
  atualizarPontos();
  renderizarArquetiposRapidos();
  renderizarClasseRapida();
  atualizarArquetipoTraz();
}

// Criação (D2): o arquétipo escolhe raça, classe e origem. A linha diz quais, para o jogador não achar
// que a raça sumiu (ela só aparece como campo na etapa 2).
function textoEscolhido(seletor) {
  const campo = document.querySelector(seletor);
  return campo && campo.selectedOptions && campo.selectedOptions[0] ? campo.selectedOptions[0].textContent.trim() : "";
}
function atualizarArquetipoTraz() {
  const linha = document.querySelector("#arquetipo-traz");
  if (!linha) return;
  const raca = textoEscolhido("#raca");
  const classe = textoEscolhido("#classe");
  const origem = textoEscolhido("#origem-id");
  linha.hidden = !(sugestaoAtual && raca && classe);
  linha.textContent = linha.hidden ? "" : "Com este arquétipo: raça " + raca + ", classe " + classe
    + (origem ? " e origem " + origem : "") + ". A raça e a origem se trocam na etapa 2; a classe, logo abaixo.";
}

// Resumo da sugestão em linguagem clara, com "Trocar" em cada escolha: leva à etapa e abre o
// seletor visível (os cartões do catálogo), sem depender do <select>.
const TROCAS_SUGESTAO = [
  { rotulo: "Classe", campo: "classe", etapa: 3 },
  { rotulo: "Origem", campo: "origem-id", etapa: 2 },
  { rotulo: "Raça", campo: "raca", etapa: 2 },
  { rotulo: "Via", campo: "via", etapa: 3 },
];

function nomeEscolhido(campo) {
  const select = document.getElementById(campo);
  const opcao = select && select.selectedOptions[0];
  return opcao ? opcao.textContent : "";
}

function abrirTroca(campo, etapa) {
  irPara(etapa, false);
  const picker = document.querySelector(`[data-picker-for="${campo}"]`);
  if (!picker) return;
  picker.open = true;
  const atual = picker.querySelector(".catalog-option-atual .opcao-escolher") || picker.querySelector(".opcao-escolher");
  picker.scrollIntoView({ block: "start" });
  if (atual) atual.focus({ preventScroll: true });
}

function mostrarResumoSugestao(data) {
  const caixa = document.querySelector("#quero-resultado");
  caixa.replaceChildren();
  const frase = document.createElement("p");
  frase.className = "sugestao-frase";
  frase.textContent = data.resumo || ("Sugeri: " + nomeEscolhido("classe") + ".");
  const lista = document.createElement("dl");
  lista.className = "sugestao-escolhas";
  TROCAS_SUGESTAO.forEach((troca) => {
    const valor = nomeEscolhido(troca.campo) || "Nenhuma";
    const linha = document.createElement("div");
    const dt = document.createElement("dt");
    dt.textContent = troca.rotulo;
    const dd = document.createElement("dd");
    const nome = document.createElement("span");
    nome.textContent = valor;
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "link sugestao-trocar";
    botao.textContent = "Trocar";
    botao.setAttribute("aria-label", "Trocar " + troca.rotulo.toLowerCase() + " (" + valor + ")");
    botao.addEventListener("click", () => abrirTroca(troca.campo, troca.etapa));
    dd.append(nome, botao);
    linha.append(dt, dd);
    lista.append(linha);
  });
  const nota = document.createElement("p");
  nota.className = "sugestao-nota";
  nota.textContent = "Os atributos já vêm distribuídos para essa classe; dá para mexer na etapa IV.";
  caixa.append(frase, lista, nota);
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
      "Não reconheci uma classe. Escolha um arquétipo abaixo ou cite o estilo (grimório, guerreiro, ladino, curandeira).";
    return;
  }
  preencherFichaSugerida(data);
}

document.querySelector("#quero").addEventListener("click", () => {
  const botao = document.querySelector("#quero");
  botao.disabled = true;
  document.querySelector("#quero-resultado").textContent = "Consultando o registro…";
  resolverQuero()
    .catch((error) => { document.querySelector("#quero-resultado").textContent = error.message; })
    .finally(() => { botao.disabled = false; });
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

// ---------- Caminho rápido (UX-2): nome, arquétipo e classe. O resto fica para depois. ----------
const ARQUETIPOS_DESTAQUE = ["ninja_sombrio", "mago_elemental", "paladino", "arqueiro", "berserker", "curandeiro", "invocador", "alquimista"];
let arquetiposTodos = false;
// Enquanto o jogador não mexe nos atributos à mão, trocar de classe leva o maior valor para o
// atributo da classe (só troca dois valores de lugar: o custo da compra não muda).
let atributosMexidos = false;

// Nomes inventados para o "Gerar" (nenhum é de personagem de outra obra).
const NOMES_GERADOS = {
  masculino: ["Aurélio Vante", "Bento Corvalho", "Caio Brasamar", "Davi Ferrolho", "Elias Montargo", "Fausto Lúmen",
    "Gael Ventura", "Heitor Cinzal", "Ícaro Valdren", "Joaquim Sereno", "Lauro Pedrafria", "Mateus Rubrel",
    "Nuno Ardente", "Otávio Selmar", "Rael Tormenta", "Silas Gavião", "Teo Marbrisa", "Vicente Ocaso"],
  feminino: ["Alba Corvina", "Bia Lunar", "Celeste Ardósia", "Dalila Ventamar", "Elora Brasa", "Flora Cinzel",
    "Graça Montelua", "Helena Vésper", "Íris Pedrafria", "Joana Rubra", "Lara Tempesta", "Maya Selene",
    "Nina Orvalho", "Olívia Ferro", "Rena Aurora", "Sara Valquíria", "Talia Névoa", "Vera Ocaso"],
};

// Último nome que o "Gerar" pôs no campo. Nome digitado pelo jogador nunca é trocado sozinho:
// o "Gerar" só mostra a sugestão ao lado, e ela entra no campo se o jogador tocar nela.
let nomeGerado = "";

function sortearNome(evitar) {
  const corpo = (document.querySelector('#ficha-corpo input[name="corpo"]:checked') || {}).value || "masculino";
  const lista = NOMES_GERADOS[corpo] || NOMES_GERADOS.masculino;
  let nome = evitar;
  for (let tentativa = 0; tentativa < 8 && nome === evitar; tentativa += 1) {
    nome = lista[Math.floor(Math.random() * lista.length)];
  }
  return nome;
}

function usarNome(nome) {
  const campo = document.querySelector("#nome");
  campo.value = nome;
  nomeGerado = nome;
  document.querySelector("#nome-sugestao").hidden = true;
  campo.dispatchEvent(new Event("input", { bubbles: true }));
}

function gerarNome() {
  const atual = document.querySelector("#nome").value.trim();
  const sugestao = document.querySelector("#nome-sugestao");
  const botao = document.querySelector("#nome-sugestao-usar");
  const nome = sortearNome(atual === nomeGerado ? atual : botao.textContent);
  if (!atual || atual === nomeGerado) {
    usarNome(nome);
    return;
  }
  botao.textContent = nome;
  botao.setAttribute("aria-label", "Usar o nome " + nome + " no lugar de " + atual);
  sugestao.hidden = false;
}

function renderizarArquetiposRapidos() {
  const caixa = document.querySelector("#arquetipos-rapidos");
  if (!caixa || !catalogo) return;
  const todos = catalogo.arquetipos || [];
  const escolhido = sugestaoAtual && sugestaoAtual.buildId ? sugestaoAtual.buildId : "";
  let lista = arquetiposTodos ? todos.slice() : ARQUETIPOS_DESTAQUE.map((id) => todos.find((a) => a.id === id)).filter(Boolean);
  if (escolhido && !lista.some((a) => a.id === escolhido)) {
    const atual = todos.find((a) => a.id === escolhido);
    if (atual) lista = [atual, ...lista];
  }
  caixa.replaceChildren();
  lista.forEach((arq) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "arquetipo-cartao";
    botao.dataset.arquetipo = arq.id;
    botao.setAttribute("aria-pressed", arq.id === escolhido ? "true" : "false");
    const nome = document.createElement("strong");
    nome.textContent = arq.nome;
    const classe = catalogo.classes.find((c) => c.id === arq.classe);
    const tipo = document.createElement("small");
    tipo.textContent = classe ? classe.nome : "";
    const descricao = document.createElement("span");
    descricao.textContent = arq.descricao;
    botao.append(nome, tipo, descricao);
    botao.addEventListener("click", () => escolherArquetipoRapido(arq.id, botao));
    caixa.append(botao);
  });
  requestAnimationFrame(() => rolarParaEscolhido(caixa, caixa.querySelector('[aria-pressed="true"]')));
  const mais = document.querySelector("#arquetipos-mais");
  mais.hidden = todos.length <= ARQUETIPOS_DESTAQUE.length;
  mais.textContent = arquetiposTodos ? "Mostrar só os sugeridos" : "Ver todos os " + todos.length + " arquétipos";
  mais.setAttribute("aria-expanded", String(arquetiposTodos));
}

async function escolherArquetipoRapido(id, botao) {
  if (botao) botao.disabled = true;
  try {
    const data = await api("/api/quero", { method: "POST", body: JSON.stringify({ texto: "", arquetipo_id: id }) });
    atributosMexidos = false;
    preencherFichaSugerida(data);
    // Escolha por cartão não aprende apelido: não há o que desfazer com "Não é isso".
    document.querySelector("#nao-e-isso").hidden = true;
    const novo = document.querySelector(`#arquetipos-rapidos [data-arquetipo="${CSS.escape(id)}"]`);
    if (novo) novo.focus({ preventScroll: true });
  } catch (error) {
    document.querySelector("#quero-resultado").textContent = error.message;
    if (botao) botao.disabled = false;
  }
}

function renderizarClasseRapida() {
  const caixa = document.querySelector("#classe-rapida");
  if (!caixa || !catalogo) return;
  const atual = document.querySelector("#classe").value;
  caixa.replaceChildren();
  catalogo.classes.forEach((classe) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "classe-cartao";
    botao.dataset.classe = classe.id;
    botao.setAttribute("aria-pressed", classe.id === atual ? "true" : "false");
    const nome = document.createElement("strong");
    nome.textContent = classe.nome;
    const descricao = document.createElement("span");
    descricao.textContent = DESCRICAO_CLASSE[classe.id] || "";
    botao.append(emblemaDaOpcao("classe", classe), nome, descricao);
    botao.addEventListener("click", () => escolherClasseRapida(classe.id));
    caixa.append(botao);
  });
  requestAnimationFrame(() => rolarParaEscolhido(caixa, caixa.querySelector('[aria-pressed="true"]')));
}

function puxarAtributoDaClasse(id) {
  const classe = catalogo.classes.find((item) => item.id === id);
  if (!classe || !classe.atributo) return;
  const valores = atributos();
  const maior = Object.keys(valores).reduce((a, b) => (valores[b] > valores[a] ? b : a));
  if (valores[maior] === valores[classe.atributo]) return;
  document.getElementById(maior).value = String(valores[classe.atributo]);
  document.getElementById(classe.atributo).value = String(valores[maior]);
}

function escolherClasseRapida(id) {
  const select = document.querySelector("#classe");
  if (select.value === id) return;
  select.value = id;
  if (!atributosMexidos) puxarAtributoDaClasse(id);
  select.dispatchEvent(new Event("change", { bubbles: true }));
  atualizarPontos();
  const novo = document.querySelector(`#classe-rapida [data-classe="${CSS.escape(id)}"]`);
  if (novo) novo.focus({ preventScroll: true });
}

document.querySelector("#classe").addEventListener("change", () => {
  // Cada classe tem as próprias opções de arma: trocar de classe volta à sugestão.
  itemInicialEscolha = "";
  renderizarClasseRapida();
});
// O resumo da sugestão acompanha as trocas (antes ficava mostrando a escolha antiga).
["#classe", "#origem-id", "#raca", "#via"].forEach((seletor) => {
  document.querySelector(seletor).addEventListener("change", () => {
    if (sugestaoAtual && document.querySelector("#quero-resultado .sugestao-escolhas")) mostrarResumoSugestao(sugestaoAtual);
  });
});
document.querySelector("#gerar-nome").addEventListener("click", gerarNome);
document.querySelector("#nome-sugestao-usar").addEventListener("click", (event) => usarNome(event.currentTarget.textContent));
document.querySelector("#arquetipos-mais").addEventListener("click", () => {
  arquetiposTodos = !arquetiposTodos;
  renderizarArquetiposRapidos();
});
document.querySelectorAll("[data-attr]").forEach((input) => {
  input.addEventListener("input", () => { atributosMexidos = true; });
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
    atributosMexidos = true;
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
      termo: path === "/api/cadastro" && document.querySelector("#termo-aceite").checked,
      convite: path === "/api/cadastro" ? new URLSearchParams(location.search).get("convite") || "" : "",
    }),
  });
  token = "1";
  localStorage.setItem("sessao", "1");
  say("");
  await abrirJogo(data.jogador);
}

// Acesso em dois modos (Entrar | Criar conta): o mesmo formulário, com o que muda bem à vista.
const authForm = document.querySelector("#auth-form");
function modoAcesso(modo) {
  const criar = modo === "criar";
  authForm.dataset.modo = criar ? "criar" : "entrar";
  ativarAba(criar ? "auth-tab-criar" : "auth-tab-entrar");
  document.querySelector("#auth-confirmar").hidden = !criar;
  document.querySelector("#senha2").required = criar;
  document.querySelector("#auth-ajuda-linha").hidden = !criar;
  document.querySelector("#auth-esqueci").hidden = criar;
  conferirUsuario();
  document.querySelector("#senha").autocomplete = criar ? "new-password" : "current-password";
  document.querySelector("#auth-enviar").textContent = criar ? "Criar conta e entrar" : "Entrar";
  // Rótulos diferentes para a senha de quem entra e a de quem cria a conta.
  document.querySelector("#senha-rotulo").textContent = criar ? "Crie uma senha (mínimo 6 caracteres)" : "Sua senha";
  document.querySelector("#auth-erro").textContent = "";
}
document.querySelectorAll(".auth-modos [role=tab]").forEach((aba) => aba.addEventListener("click", () => modoAcesso(aba.dataset.modo)));
// Fase 2, item 27: quem chega pelo link de convite já cai em "Criar conta".
if (new URLSearchParams(location.search).get("convite")) modoAcesso("criar");
// Mesma regra do servidor (app/factory.py, USERNAME): avisa no campo, antes do envio (Fase 0, item 12).
const USUARIO_VALIDO = /^[A-Za-z0-9_\u00C0-\u024f]{3,24}$/;
const USUARIO_AVISO = "Use de 3 a 24 letras, números ou _ (sem espaço, hífen ou ponto).";
function conferirUsuario() {
  const campo = document.querySelector("#usuario");
  const valor = campo.value.trim();
  const ruim = authForm.dataset.modo === "criar" && valor && !USUARIO_VALIDO.test(valor);
  const proibido = valor.match(/[^A-Za-z0-9_\u00C0-\u024f]/);
  campo.setCustomValidity(ruim ? USUARIO_AVISO : "");
  campo.setAttribute("aria-invalid", ruim ? "true" : "false");
  const ajuda = document.querySelector("#auth-ajuda");
  ajuda.textContent = ruim && proibido
    ? "O caractere “" + proibido[0] + "” não é aceito. " + USUARIO_AVISO
    : "3–24 caracteres: letras, números ou _";
  ajuda.dataset.erro = ruim ? "true" : "false";
  // Contador no lugar da regra em duas linhas (UX-4): o limite fica à vista enquanto digita.
  const contador = document.querySelector("#usuario-contador");
  contador.textContent = valor.length + "/24";
  contador.dataset.erro = valor.length > 24 || (valor.length > 0 && valor.length < 3) ? "true" : "false";
  return !ruim;
}
document.querySelector("#usuario").addEventListener("input", conferirUsuario);
authForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const erro = document.querySelector("#auth-erro");
  erro.textContent = "";
  const criar = authForm.dataset.modo === "criar";
  if (criar && !conferirUsuario()) {
    erro.textContent = USUARIO_AVISO;
    document.querySelector("#usuario").focus();
    return;
  }
  if (criar && !document.querySelector("#termo-aceite").checked) {
    erro.textContent = "Para criar a conta, aceite o termo de conduta.";
    return;
  }
  if (criar && document.querySelector("#senha").value !== document.querySelector("#senha2").value) {
    erro.textContent = "As duas senhas não são iguais.";
    document.querySelector("#senha2").focus();
    return;
  }
  const botao = document.querySelector("#auth-enviar");
  botao.disabled = true;
  entrar(criar ? "/api/cadastro" : "/api/entrar")
    .catch((error) => { erro.textContent = error.message; })
    .finally(() => { botao.disabled = false; });
});

document.querySelector("#sair").addEventListener("click", () => {
  // Encerra a sessão também no servidor (o token deixa de valer).
  if (token) api("/api/sair", { method: "POST" }).catch(() => {});
  token = "";
  sagaId = "";
  jogadorId = "";
  localStorage.removeItem("sessao");
  localStorage.removeItem("sagaId");
  jogoEl.hidden = true;
  lobbyEl.hidden = true;
  authEl.hidden = false;
  document.querySelector("#abrir-loja").hidden = true;
  document.querySelector("#menu-conta").hidden = true;
  document.querySelector("#avisos").hidden = true;
  document.querySelector("#link-admin").hidden = true;
  say("Você saiu.");
});

// Nome do plano para o jogador. O Pro comprado tem validade; a 3 dias do fim, o topo lembra de renovar.
let proAteAtual = 0;
// cota = { usados, limite, turnosIa, turnosIaLimite }: a parte dos turnos mostra o limite que acaba primeiro
// (o do plano ou o de turnos com narrador, static/cota.js).
function textoPlano(plano, cota, diasDeTeste) {
  const turnos = window.rpgCota.textoTurnos(window.rpgCota.visivel(cota));
  if (plano === "paid" && proAteAtual) {
    const dias = Math.ceil((proAteAtual * 1000 - Date.now()) / 86400000);
    const ate = new Date(proAteAtual * 1000).toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });
    return "Pro até " + ate + (dias <= 3 ? " (renove na Loja)" : "") + " · " + turnos;
  }
  // "Plano teste · 7 dias · turnos ilimitados hoje": quanto falta do teste vem logo depois do nome.
  const dias = plano === "trial" && diasDeTeste != null ? " · " + diasDeTeste + (Number(diasDeTeste) === 1 ? " dia" : " dias") : "";
  return "Plano " + ({ paid: "Pro", trial: "teste", free: "grátis" }[plano] || plano) + dias + " · " + turnos;
}

function mostrarJogador(jogador) {
  jogadorId = jogador.id;
  proAteAtual = jogador.proAte || 0;
  mostrarCota({
    plano: jogador.plano, diasDeTeste: jogador.diasDeTeste, usados: jogador.turnosUsados, limite: jogador.turnosLimite,
    turnosIa: jogador.turnosIa, turnosIaLimite: jogador.turnosIaLimite,
  });
  carregarHudDiamantes();
  // A tinta salva na conta vale em qualquer aparelho.
  if (jogador.preferencias && window.rpgTema) window.rpgTema.aplicarTinta(jogador.preferencias.tinta);
  // Visual da mesa de dados em uso (validado pelo servidor: grátis ou da coleção da conta).
  visualMesa = (jogador.preferencias && jogador.preferencias.mesa) || {};
  ritmoMesa = (jogador.preferencias && jogador.preferencias.ritmoMesa) === "rapido" ? "rapido" : "normal";
  const prefsSom = jogador.preferencias || {};
  somMesa = { volume: Number.isInteger(prefsSom.volumeMesa) ? prefsSom.volumeMesa : 35, mudo: prefsSom.somMudo === true };
  mostrarBotaoSom();
  mostrarVolumeMesa();
  import("/static/mesa/som.js").then((m) => m.configurarSom(somMesa)).catch(() => {});
  aplicarPrefsVoz(prefsSom.voz);
  window.rpgMolduraEmUso = visualMesa.moldura || "padrao";
  document.querySelector("#abrir-loja").hidden = false;
  document.querySelector("#menu-conta").hidden = false;
  document.querySelector("#avisos").hidden = false;
  const nomeConta = String(jogador.usuario || "");
  document.querySelector("#avatar-conta").textContent = (nomeConta.charAt(0) || "?").toUpperCase();
  document.querySelector("#menu-conta-nome").textContent = nomeConta;
  // Link do painel: só a conta admin recebe "admin" no /api/eu (o servidor confere de novo no /api/admin/*).
  document.querySelector("#link-admin").hidden = jogador.admin !== true;
  // Boas-vindas no lobby: o servidor diz se a conta é nova (sem missão encerrada e sem ter fechado).
  boasVindasAtiva = jogador.boasVindas === true && !boasVindasFechadaAgora;
  document.querySelector("#boas-vindas").hidden = !boasVindasAtiva || (fichasAtuais || []).length > 0;
}

// Boas-vindas: some ao fechar (salvo na conta) ou quando a primeira missão termina.
var boasVindasAtiva = false; // var: mostrarJogador pode rodar antes desta linha
var boasVindasFechadaAgora = false;
function esconderBoasVindasSeJogou(sagas) {
  const fim = new Set(["concluida", "falhou", "abandonada"]);
  const jogou = (sagas || []).some((s) => (s.tipo || "missao") === "missao" && fim.has(String(s.objetivoStatus || "").toLowerCase()));
  if (jogou) document.querySelector("#boas-vindas").hidden = true;
}
document.querySelector("#boas-vindas-fechar").addEventListener("click", () => {
  boasVindasFechadaAgora = true;
  document.querySelector("#boas-vindas").hidden = true;
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ boasVindasFechadas: true }) }).catch(() => {});
});

// Mesa de dados: visual em uso; a coleção fica na janela "Loja" (carregada só ao abrir).
var visualMesa = {}; // var: mostrarJogador pode rodar antes desta linha
var ritmoMesa; // preferência do perfil: "normal" ou "rapido" (sem valor inicial: ver visualMesa)
var somMesa; // preferência do perfil: { volume 0-100, mudo }
function visualDaMesa() {
  return { ...visualMesa, ritmo: ritmoMesa || "normal", aoMudarRitmo: salvarRitmoMesa, som: somMesa || { volume: 35, mudo: false }, aoMudarSom: salvarSomMesa };
}
// Som dos dados (volume e mudo) fica no perfil. Nada toca antes do primeiro toque na página.
function salvarSomMesa(mudanca) {
  somMesa = { ...(somMesa || { volume: 35, mudo: false }), ...mudanca };
  mostrarVolumeMesa();
  mostrarBotaoSom();
  import("/static/mesa/som.js").then((m) => m.configurarSom(somMesa)).catch(() => {});
  if (!token) return;
  const corpo = {};
  if ("volume" in mudanca) corpo.volumeMesa = somMesa.volume;
  if ("mudo" in mudanca) corpo.somMudo = somMesa.mudo;
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify(corpo) })
    .catch((error) => say("Não foi possível salvar o som dos dados: " + error.message));
}
// Fase 2, item 28: silenciar todos os sons do jogo (dados, acerto, crítico, recompensa, nível), lembrado na conta.
function mostrarBotaoSom() {
  const b = document.querySelector("#som-alternar");
  if (!b) return;
  const mudo = Boolean(somMesa && somMesa.mudo);
  b.setAttribute("aria-pressed", String(mudo));
  b.textContent = mudo ? "Ligar os sons" : "Silenciar os sons";
}
document.querySelector("#som-alternar").addEventListener("click", () => salvarSomMesa({ mudo: !(somMesa && somMesa.mudo) }));
window.rpgTom = (nome) => import("/static/mesa/som.js").then((m) => m.tocarTom(nome)).catch(() => false);
function mostrarVolumeMesa() {
  const campo = document.querySelector("#mesa-volume");
  if (!campo || !somMesa) return;
  campo.value = String(somMesa.mudo ? 0 : somMesa.volume);
}
(function () {
  const campo = document.querySelector("#mesa-volume");
  if (!campo) return;
  campo.addEventListener("change", () => {
    const volume = Number(campo.value);
    salvarSomMesa({ volume, mudo: volume === 0 });
  });
  // O módulo de som espera o primeiro toque na página para liberar o áudio (regra do iOS).
  import("/static/mesa/som.js").then((m) => m.ouvirPrimeiroToque()).catch(() => {});
})();
// Voz do narrador (Fase 0 do plano de voz, docs/voz-do-narrador.md): a voz do próprio aparelho lê a narração.
// Camada opcional: o módulo static/voz.js só é baixado quando a voz liga (ou ao abrir os ajustes), fica fora
// da primeira tela, e qualquer falha nele é engolida: o turno nunca espera a voz.
var vozPrefs = { ligada: false, voz: "", velocidade: 1, tom: 1, fonte: "kokoro", vozServidor: "santa_narrador", vozFalas: "auto", dramatizar: true }; // var: mostrarJogador pode rodar antes
var vozModulo = null;
const VOZ_SUPORTADA = "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
// Vozes do servidor (edge-tts, Kokoro, Piper) tocam num <audio>: funcionam até sem Web Speech.
const vozDoServidor = () => Boolean(vozPrefs.fonte && vozPrefs.fonte !== "navegador");
const vozPossivel = () => VOZ_SUPORTADA || vozDoServidor();
function carregarVoz() {
  vozModulo = vozModulo || import("/static/voz.js?v=1").then(async (m) => {
    await m.iniciar({
      prefs: vozPrefs,
      ehMecanica: (linha) => ehLinhaMecanica(linha) || LINHA_ZONA.test(linha),
      salvar: salvarPrefsVoz,
      aviso: say,
    });
    return m;
  });
  return vozModulo;
}
// Chama o módulo só se a voz está ligada (e já pedido): rascunho, final e parar do turno.
function voz(acao, ...args) {
  if (!vozModulo) return;
  if (acao !== "parar" && !vozPrefs.ligada) return;
  vozModulo.then((m) => m[acao](...args)).catch(() => {});
}
// O botão e a opção aparecem sempre (mesmo em navegador sem voz, como os de dentro do Discord ou do
// WhatsApp): esconder tudo fazia parecer que a voz não existia. Sem voz, o toque explica o que fazer.
const VOZ_SEM_SUPORTE = "Este navegador não tem voz própria. Em Aparência, escolha uma voz do servidor, ou abra o jogo no Chrome ou no Safari.";
function mostrarBotaoVoz() {
  const ligada = vozPossivel() && vozPrefs.ligada;
  // O alto-falante da missão e o da mesa em grupo mostram o mesmo estado.
  document.querySelectorAll("#voz-alternar, #grupo-voz-alternar, #duelo-voz-alternar").forEach((botao) => {
    botao.hidden = false;
    botao.setAttribute("aria-pressed", String(ligada));
    botao.setAttribute("aria-label", "Voz do narrador: " + (ligada ? "ligada" : "desligada"));
  });
  const caixa = document.querySelector("#voz-ligada");
  if (caixa) caixa.checked = ligada;
  const ajustes = document.querySelector("#voz-ajustes");
  if (ajustes) {
    ajustes.hidden = false;
    ajustes.dataset.suporte = VOZ_SUPORTADA ? "sim" : "nao";
    ajustes.dataset.fonte = vozPrefs.fonte || "navegador";
  }
  const semSuporte = document.querySelector("#voz-sem-suporte");
  if (semSuporte) semSuporte.hidden = VOZ_SUPORTADA;
}
function aplicarPrefsVoz(prefs) {
  vozPrefs = { ...vozPrefs, ...(prefs || {}) };
  mostrarBotaoVoz();
  if (vozPrefs.ligada && vozPossivel()) carregarVoz().then((m) => m.configurar(vozPrefs)).catch(() => {});
  else if (vozModulo) voz("parar");
}
function salvarPrefsVoz(prefs) {
  vozPrefs = { ...vozPrefs, ...prefs };
  mostrarBotaoVoz();
  if (!token) return;
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ voz: vozPrefs }) })
    .catch((error) => say("Não foi possível salvar a voz do narrador: " + error.message));
}
// Safari só libera a fala depois de uma fala dentro de um toque: uma fala vazia, no próprio clique.
// As vozes do servidor tocam num <audio> só, liberado do mesmo jeito com um som vazio no toque (regra do iOS).
const SILENCIO = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA=";
function liberarVoz() {
  if (VOZ_SUPORTADA) {
    try { speechSynthesis.speak(new SpeechSynthesisUtterance("")); } catch (erro) { /* nada */ }
  }
  try {
    window.rpgVozAudio = window.rpgVozAudio || new Audio();
    if (!window.rpgVozAudio.src) {
      window.rpgVozAudio.src = SILENCIO;
      window.rpgVozAudio.play().catch(() => {});
    }
  } catch (erro) { /* nada */ }
}
// Liga ou desliga a voz (botão da missão e caixa do painel Aparência). Precisa vir de um toque.
function alternarVoz(ligada) {
  if (!vozPossivel()) {
    mostrarBotaoVoz();
    say(VOZ_SEM_SUPORTE);
    return;
  }
  if (ligada) liberarVoz();
  salvarPrefsVoz({ ligada });
  if (ligada) {
    carregarVoz().then((m) => {
      m.configurar(vozPrefs);
      // Ligou no meio da missão: lê a última narração já na tela.
      const ultimo = jogoEl.hidden ? null : [...document.querySelectorAll("#log .lance")].pop();
      let falas = ultimo ? [...ultimo.querySelectorAll(".narrador")].map((p) => p.textContent).join("\n") : "";
      // Na mesa em grupo: a última cena do mestre.
      const mesaGrupo = document.querySelector("#grupo-mesa");
      if (!falas && mesaGrupo && !mesaGrupo.hidden) falas = ([...mesaGrupo.querySelectorAll("#grupo-log .grupo-narrador")].pop() || {}).textContent || "";
      const telaDuelo = document.querySelector("#duelo");
      if (!falas && telaDuelo && !telaDuelo.hidden) falas = ([...telaDuelo.querySelectorAll("#duelo-log .narrador")].pop() || {}).textContent || "";
      if (falas) m.final(falas);
    }).catch(() => {});
    say("Voz do narrador ligada. Ela lê a narração da missão, da campanha em grupo e do duelo.");
  } else {
    voz("parar");
    say("Voz do narrador desligada.");
  }
}
(function () {
  mostrarBotaoVoz();
  document.querySelectorAll("#voz-alternar, #grupo-voz-alternar, #duelo-voz-alternar").forEach((botao) =>
    botao.addEventListener("click", () => alternarVoz(!vozPrefs.ligada)));
  const caixa = document.querySelector("#voz-ligada");
  if (caixa) caixa.addEventListener("change", () => alternarVoz(caixa.checked));
  // Voz já ligada no perfil: o primeiro toque na página libera a fala (regra do Safari).
  document.addEventListener("pointerdown", () => { if (vozPrefs.ligada) liberarVoz(); }, { once: true, capture: true });
  // Sair da missão (Início, fim, outra tela) ou esconder a aba: a fala para na hora.
  new MutationObserver(() => { if (jogoEl.hidden) voz("parar"); }).observe(jogoEl, { attributes: true, attributeFilter: ["hidden"] });
  const mesaGrupo = document.querySelector("#grupo-mesa");
  // Sair da mesa em grupo ou do duelo também para a fala.
  [mesaGrupo, document.querySelector("#duelo")].forEach((tela) => {
    if (tela) new MutationObserver(() => { if (tela.hidden) voz("parar"); }).observe(tela, { attributes: true, attributeFilter: ["hidden"] });
  });
  // A mesa em grupo (static/grupo.js) e o duelo (static/duelos.js) leem cada cena nova do mestre pela mesma voz, sem esperar por ela.
  window.rpgVoz = { ler: (texto) => voz("final", texto), parar: () => voz("parar") };
  document.addEventListener("visibilitychange", () => { if (document.hidden) voz("parar"); });
  window.addEventListener("pagehide", () => voz("parar"));
  // Ajustes (voz, velocidade, tom) no painel Aparência: o módulo baixa ao abrir o painel.
  document.querySelectorAll("details.aparencia").forEach((caixaAparencia) => caixaAparencia.addEventListener("toggle", () => {
    if (caixaAparencia.open) carregarVoz().then((m) => m.ajustes()).catch(() => {});
  }));
})();
// Ritmo da rolagem (Normal/Rápido) fica salvo no perfil (vale em qualquer aparelho).
// Só visual: os dados já vêm rolados pelo servidor.
function salvarRitmoMesa(ritmo) {
  ritmoMesa = ritmo === "rapido" ? "rapido" : "normal";
  if (!token) return;
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ ritmoMesa: ritmoMesa }) })
    .catch((error) => say("Não foi possível salvar o ritmo dos dados: " + error.message));
}
// Desempenho da mesa: escolha deste aparelho (não vai para a conta: cada aparelho é diferente).
(function () {
  const seletor = document.querySelector("#mesa-qualidade");
  const ativa = document.querySelector("#mesa-qualidade-ativa");
  // Mostra a qualidade que está valendo agora (no automático, a que a medição escolheu).
  const mostrarAtiva = () => {
    if (!ativa) return;
    import("/static/mesa/mesa.js").then((m) => {
      const a = m.qualidadeAtiva();
      ativa.textContent = "Em uso agora: " + a.nome + (a.automatica ? " (automático)" : "");
    }).catch(() => {});
  };
  try {
    seletor.value = localStorage.getItem("mesaQualidade") || "auto";
  } catch (error) { /* sem armazenamento: fica no automático */ }
  seletor.addEventListener("change", () => {
    try {
      localStorage.setItem("mesaQualidade", seletor.value);
      // Voltar ao automático recomeça a medição do zero.
      if (seletor.value === "auto") {
        for (const chave of ["mesaQualidadeMedida", "mesaQualidadeBons", "mesaQualidadeFalhou"]) localStorage.removeItem(chave);
      }
    } catch (error) { /* ignora */ }
    mostrarAtiva();
  });
  const painel = seletor.closest("details");
  if (painel) painel.addEventListener("toggle", () => { if (painel.open) mostrarAtiva(); });
  mostrarAtiva();
})();
// Loja: uma janela só para tudo que se compra. Dados (visuais da mesa) com Diamantes; as abas
// Equipamentos, Poções, Pergaminhos e Serviços com as Runas do personagem escolhido.
const lojaDialog = document.querySelector("#loja-dialog");
let colecaoModulo = null;

function abaLojaRunas() {
  const aba = lojaDialog.querySelector('[role=tab][data-aba][aria-selected="true"]');
  return aba ? aba.dataset.aba : "equipamentos";
}

// Contexto da Loja: cidade, aventura ou duelo. Na aventura e no duelo as abas de Runas somem e a
// janela abre em Visuais, com o aviso no topo e a prévia do comerciante do lugar (1c).
function planoDaLojaAtual() {
  const naCidade = !lobbyEl.hidden;
  const emDuelo = !naCidade && !document.querySelector("#duelo").hidden;
  let comerciante = null;
  if (!naCidade && !emDuelo) {
    const vende = mundoAtual && mundoAtual.loja && !missaoEncerrada(mundoAtual);
    comerciante = vende ? [...document.querySelectorAll("#loja-item option")].map((o) => o.textContent.trim()) : [];
  }
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  return rpgLoja.planoDaLoja({ naCidade, emDuelo, temPersonagem: Boolean(ficha), comerciante });
}

function aplicarPlanoDaLoja(plano) {
  lojaDialog.querySelectorAll("[role=tab][data-aba]").forEach((aba) => { aba.hidden = !plano.abasRunas; });
  lojaDialog.dataset.contexto = plano.abasRunas ? "cidade" : "fora";
  rpgLoja.renderizarAviso(document.querySelector("#loja-aviso-aventura"), plano, plano.comerciante && plano.comerciante.length ? () => {
    lojaDialog.close();
    ativarAba("tab-missao");
    const caixa = document.querySelector("#loja-contexto");
    caixa.scrollIntoView({ block: "center" });
    document.querySelector("#loja-item").focus();
  } : null);
  if (!plano.abasRunas && lojaDialog.querySelector('[role=tab][data-aba][aria-selected="true"]')) ativarAba(plano.abaInicial);
}

// Cabeçalho da Loja: as duas moedas separadas, cada uma com seu ícone e nota curta; a da aba
// aberta fica em destaque (Visuais e Diamantes = Diamantes; as quatro de Runas = Runas).
function atualizarMoedasLoja() {
  const aba = lojaDialog.querySelector('.loja-abas [role=tab][aria-selected="true"]');
  lojaDialog.dataset.moeda = aba && aba.dataset.aba ? "runas" : "diamantes";
  const runas = document.querySelector("#loja-saldo-runas");
  const chip = runas.closest(".loja-moeda-chip");
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  const temSaldo = !lobbyEl.hidden && ficha && cidadeData && typeof cidadeData.runas === "number";
  chip.hidden = !temSaldo;
  if (!temSaldo) return;
  const antes = runas.dataset.valor;
  runas.textContent = cidadeData.runas + " Runas";
  runas.dataset.valor = String(cidadeData.runas);
  chip.setAttribute("aria-label", cidadeData.runas + " Runas de " + ficha.nome + ", ganhas jogando");
  if (antes != null && antes !== String(cidadeData.runas)) {
    chip.classList.remove("loja-moeda-mudou");
    void chip.offsetWidth;
    chip.classList.add("loja-moeda-mudou");
  }
}

function lojaPrimeiraVisita() {
  try {
    if (localStorage.getItem("lojaAjudaVista")) return false;
    localStorage.setItem("lojaAjudaVista", "1");
  } catch (erro) { /* sem armazenamento: mostra fechado */ return false; }
  return true;
}
let lojaAjudaAberta = null;

function renderizarLojaRunas() {
  if (!window.rpgLoja) return;
  const plano = planoDaLojaAtual();
  aplicarPlanoDaLoja(plano);
  atualizarMoedasLoja();
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  const aviso = plano.aviso;
  const pronto = !aviso && cidadeData && cidadeData.vitrine;
  if (pronto && lojaAjudaAberta === null) lojaAjudaAberta = lojaPrimeiraVisita();
  rpgLoja.renderizar(document.querySelector("#loja-runas"), {
    vitrine: pronto ? cidadeData.vitrine : null,
    aviso: aviso || "Carregando a loja…",
    aba: abaLojaRunas(),
    runas: pronto ? cidadeData.runas : 0,
    casa: pronto ? Boolean(cidadeData.casa) : false,
    personagem: ficha ? ficha.nome : "",
    primeiraVisita: Boolean(lojaAjudaAberta),
    aoComprar: async (oferta) => {
      const ok = await rpgConfirmar({
        titulo: "Comprar " + rpgInventario.pecas.rotulo(oferta.nome) + "?",
        texto: "Custa " + oferta.preco + " Runas. Você fica com " + (cidadeData.runas - oferta.preco) + ".",
        confirmar: "Comprar por " + oferta.preco + " Runas",
        cancelar: "Voltar à loja",
      });
      if (!ok) return;
      comprarNaCidade(oferta).catch((error) => avisarItem(error.message, "erro"));
    },
    aoIrMissao: () => {
      lojaDialog.close();
      irParaPreparacao();
    },
  });
}

// Abas da Loja que não cabem no celular: rolam na horizontal, com sombra no lado que continua.
function atualizarSombrasAbasLoja() {
  const trilho = lojaDialog.querySelector(".loja-abas");
  const max = trilho.scrollWidth - trilho.clientWidth;
  trilho.dataset.continuaEsq = trilho.scrollLeft > 4 ? "true" : "false";
  trilho.dataset.continuaDir = trilho.scrollLeft < max - 4 ? "true" : "false";
}
lojaDialog.querySelector(".loja-abas").addEventListener("scroll", atualizarSombrasAbasLoja, { passive: true });
window.addEventListener("resize", () => { if (lojaDialog.open) atualizarSombrasAbasLoja(); });

// Fase 2: scripts fora da primeira tela (teto de 240 KB). Baixa uma vez, quando a tela precisa; a falha é engolida
// por quem chama (o jogo segue sem o enfeite). Usado pelo Bestiário e pelos módulos novos da Fase 2.
const scriptsTardios = {};
function carregarTardio(src) {
  scriptsTardios[src] = scriptsTardios[src] || new Promise((pronto, falhou) => {
    const script = document.createElement("script");
    script.src = src;
    script.onload = pronto;
    script.onerror = () => { delete scriptsTardios[src]; script.remove(); falhou(new Error("Não deu para carregar agora.")); };
    document.head.append(script);
  });
  return scriptsTardios[src];
}
window.rpgCarregarTardio = carregarTardio;
const BESTIARIO_JS = "/static/bestiario.js?v=2";

// O loja.js só baixa quando a Loja abre (plano de 15/12, item 9: a primeira tela não o usa). Sem ele, a janela abre
// e as abas de Runas mostram o aviso de erro; a aba Visuais (colecao.js) não depende dele.
let lojaJsCarregando = null;
function carregarLojaJs() {
  lojaJsCarregando = lojaJsCarregando || new Promise((pronto, falhou) => {
    const script = document.createElement("script");
    script.src = "/static/loja.js?v=12";
    script.onload = pronto;
    script.onerror = () => { lojaJsCarregando = null; script.remove(); falhou(new Error("Não deu para abrir a Loja agora. Tente de novo.")); };
    document.head.append(script);
  });
  return lojaJsCarregando;
}

// Livro dos Achados (static/achados.js): só baixa quando abre.
document.querySelector("#hub-achados").onclick = () => import("/static/achados.js?v=2").then((m) => m.abrir(api, cidadePersonagemId)).catch((e) => say(e.message));

async function abrirLoja(aba) {
  ativarAba(aba || "loja-tab-mesa");
  await carregarLojaJs().catch((error) => say(error.message));
  renderizarLojaRunas();
  if (!lojaDialog.open) lojaDialog.showModal();
  // A aba escolhida aparece inteira no trilho (no celular, "Diamantes" fica fora da tela).
  const escolhida = lojaDialog.querySelector('.loja-abas [role=tab][aria-selected="true"]');
  if (escolhida) escolhida.scrollIntoView({ block: "nearest", inline: "nearest" });
  atualizarSombrasAbasLoja();
  try {
    colecaoModulo = colecaoModulo || await import("/static/mesa/colecao.js?v=16");
    await colecaoModulo.montarColecao(lojaDialog, {
      api,
      aoMudar: (emUso) => {
        visualMesa = emUso || {};
        // Moldura nova: as cartas dos heróis se redesenham com ela.
        if ((visualMesa.moldura || "padrao") !== window.rpgMolduraEmUso) {
          window.rpgMolduraEmUso = visualMesa.moldura || "padrao";
          carregarFichas().catch(() => {});
        }
      },
      avisar: say,
      ritmo: () => ritmoMesa || "normal",
      // A prévia respeita o som do perfil, e o botão de som dela salva no perfil.
      som: () => somMesa || { volume: 35, mudo: false },
      aoMudarSom: salvarSomMesa,
    });
  } catch (error) {
    say(error.message);
  }
}
// A aba escolhida é marcada antes de desenhar (o ouvinte geral das abas roda depois deste).
lojaDialog.querySelectorAll("[role=tab][data-aba]").forEach((aba) => aba.addEventListener("click", () => {
  ativarAba(aba.id);
  renderizarLojaRunas();
}));
// Qualquer aba (Visuais, Diamantes, Runas): a moeda em destaque acompanha.
lojaDialog.querySelectorAll(".loja-abas [role=tab]").forEach((aba) => aba.addEventListener("click", () => {
  atualizarMoedasLoja();
  aba.scrollIntoView({ block: "nearest", inline: "nearest" });
}));
// Esc com um detalhe aberto fecha só o detalhe; com nada aberto, fecha a Loja.
lojaDialog.addEventListener("cancel", (event) => {
  if (!document.querySelector("#loja-painel-runas").hidden && window.rpgLoja && rpgLoja.fecharDetalhe(document.querySelector("#loja-runas"))) event.preventDefault();
});
document.querySelector("#abrir-loja").addEventListener("click", () => abrirLoja());
// Aba Diamantes: compra com Pix (static/diamantes.js). O saldo da Loja se atualiza quando o servidor credita.
async function atualizarColecaoLoja() {
  if (!colecaoModulo) return;
  try {
    await colecaoModulo.montarColecao(lojaDialog, { api, aoMudar: (emUso) => {
        visualMesa = emUso || {};
        // Moldura nova: as cartas dos heróis se redesenham com ela.
        if ((visualMesa.moldura || "padrao") !== window.rpgMolduraEmUso) {
          window.rpgMolduraEmUso = visualMesa.moldura || "padrao";
          carregarFichas().catch(() => {});
        }
      }, avisar: say, ritmo: () => ritmoMesa || "normal", som: () => somMesa || { volume: 35, mudo: false }, aoMudarSom: salvarSomMesa });
  } catch (error) {
    say(error.message);
  }
}
// O diamantes.js só baixa quando a aba Diamantes abre (a primeira tela não carrega a compra).
let diamantesCarregando = null;
function carregarDiamantes() {
  diamantesCarregando = diamantesCarregando || new Promise((pronto, falhou) => {
    const script = document.createElement("script");
    script.src = "/static/diamantes.js?v=8";
    script.onload = pronto;
    script.onerror = () => { diamantesCarregando = null; script.remove(); falhou(new Error("Não deu para abrir a compra de Diamantes agora. Tente de novo.")); };
    document.head.append(script);
  });
  return diamantesCarregando;
}
document.querySelector("#loja-tab-diamantes").addEventListener("click", () => carregarDiamantes().then(() => {
  rpgDiamantes.montar(document.querySelector("#loja-diamantes"), {
    api,
    aoCreditar: () => { atualizarColecaoLoja(); api("/api/eu").then(mostrarJogador).catch(() => {}); },
    aoVerVisuais: () => ativarAba("loja-tab-mesa"),
  });
}).catch((error) => say(error.message)));

// Relatos dos jogadores: o formulário vive em static/feedback.js, carregado no primeiro toque (fora da primeira tela).
document.querySelector("#abrir-feedback").addEventListener("click", () => import("/static/feedback.js?v=1").then((m) => m.abrir({
  api, say, onde: () => { const emJogo = !jogoEl.hidden && sagaId; return { sagaId: emJogo ? sagaId : "", pagina: emJogo ? "aventura" : (!lobbyEl.hidden ? "lobby" : "outra") }; },
})).catch((error) => say(error.message)));
// Loja: o "?" ao lado de cada saldo abre a explicação daquela moeda (uma vez só, no cabeçalho). UX5-02, R9.
document.querySelectorAll(".loja-moeda-ajuda").forEach((botao) => botao.addEventListener("click", () => {
  const caixa = document.querySelector("#loja-explica");
  const qual = botao.dataset.explica;
  const aberta = !caixa.hidden && caixa.dataset.qual === qual;
  caixa.hidden = aberta;
  caixa.dataset.qual = aberta ? "" : qual;
  caixa.querySelectorAll("section[data-explica]").forEach((sec) => { sec.hidden = sec.dataset.explica !== qual; });
  document.querySelectorAll(".loja-moeda-ajuda").forEach((b) => b.setAttribute("aria-expanded", String(!aberta && b === botao)));
}));

// Menu da conta (UX5-02, R4/R5/B3): avatar redondo no topo com Perfil, Aparência, Feedback, Novidades e
// Sair. Cada item aparece uma vez só; escolher um fecha o menu.
const menuConta = document.querySelector("#menu-conta");
menuConta.querySelectorAll(".menu-conta-lista > :is(button, a)").forEach((item) => item.addEventListener("click", () => { menuConta.open = false; }));
document.querySelector("#menu-aparencia").addEventListener("click", () => {
  const aparencia = document.querySelector(".aparencia");
  if (aparencia) aparencia.open = true;
});
// "Voz do narrador" no menu da conta: abre o painel Aparência já na parte da voz.
document.querySelector("#menu-voz").addEventListener("click", () => {
  const aparencia = document.querySelector(".aparencia");
  if (aparencia) aparencia.open = true;
  menuConta.open = false;
  if (window.rpgTema && window.rpgTema.abaAparencia) window.rpgTema.abaAparencia("voz");
  requestAnimationFrame(() => {
    const ajustes = document.querySelector("#voz-ajustes");
    if (ajustes) ajustes.scrollIntoView({ block: "nearest" });
    const caixa = document.querySelector("#voz-ligada");
    if (caixa) caixa.focus({ preventScroll: true });
  });
});
document.addEventListener("click", (evento) => {
  if (menuConta.open && !menuConta.contains(evento.target)) menuConta.open = false;
  const avisos = document.querySelector("#avisos");
  if (avisos.open && !avisos.contains(evento.target)) avisos.open = false;
  // Sem o "Aparência" solto na barra, o painel fecha ao tocar fora dele (ou com Esc).
  const aparencia = document.querySelector(".aparencia");
  if (aparencia && aparencia.open && !menuConta.hidden && !aparencia.contains(evento.target) && !evento.target.closest("#menu-aparencia, #menu-voz")) aparencia.open = false;
});
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "Escape") return;
  [menuConta, document.querySelector("#avisos"), document.querySelector(".aparencia")].forEach((d) => { if (d && d.open) d.open = false; });
});

// O cartão do herói não mostra "Jogar" quando o card de retomada já leva à aventura dele (UX5-02, R6).
document.querySelector("#fechar-loja").addEventListener("click", () => lojaDialog.close());
lojaDialog.addEventListener("click", (event) => {
  if (event.target === lojaDialog) lojaDialog.close(); // clique no fundo fecha
});
lojaDialog.addEventListener("close", () => {
  if (colecaoModulo) colecaoModulo.fecharPrevia();
  const previa = document.querySelector("#mesa-previa");
  previa.hidden = true;
  previa.replaceChildren();
});
document.addEventListener("rpg:tinta", (event) => {
  if (!token) return;
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ tinta: event.detail.tinta }) })
    .catch((error) => say(error.message));
});

function mostrarLobby() {
  authEl.hidden = true;
  jogoEl.hidden = true;
  document.querySelector("#duelo").hidden = true;
  document.querySelector("#grupo-mesa").hidden = true;
  lobbyEl.hidden = false;
  atualizarTopo();
}

// Fase 2, item 9: o topo do lobby e o da mesa vêm da mesma fonte (/api/topo; a mesa em grupo manda o mesmo pedaço
// a cada rodada): Runas, Diamantes, nível, XP e turnos frescos, sem recarregar a página.
async function atualizarTopo() {
  if (!jogadorId) return;
  try {
    aplicarTopo(await api("/api/topo" + (cidadePersonagemId ? "?personagemId=" + encodeURIComponent(cidadePersonagemId) : "")));
  } catch { /* o topo fica como estava */ }
}
function aplicarTopo(t) {
  if (!t) return;
  if (t.cota && cotaAtual) cotaCom(t.cota.usados, t.cota.limite);
  if (typeof t.diamantes === "number") contarNumero(document.querySelector("#hud-diamantes"), t.diamantes);
  if (typeof t.runas === "number" && cidadeData && (!t.personagemId || t.personagemId === cidadePersonagemId)) cidadeData.runas = t.runas;
  const ficha = (fichasAtuais || []).find((f) => f.id === (t.personagemId || cidadePersonagemId));
  if (ficha && t.nivel) {
    ficha.nivel = t.nivel;
    ficha.detalhamento = ficha.detalhamento || {};
    ficha.detalhamento.progresso = Object.assign({}, ficha.detalhamento.progresso, { xp: t.xp, xpProximoNivel: t.xpProximoNivel });
    atualizarHudHeroi();
  }
  atualizarHudMoedas();
}
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") atualizarTopo(); });

// Bug 11: quem volta do duelo ou da campanha vê nível, XP e PV atuais no saguão, sem recarregar.
window.atualizarSaguao = () => carregarFichas().then(carregarCidade).catch(() => {});

// Fase 2, item 24: termo de conduta (static/termo.js, tardio). Conta antiga aceita no próximo login.
const TERMO_JS = "/static/termo.js?v=2";
async function pedirTermo(termo) {
  await carregarTardio(TERMO_JS);
  return window.rpgTermo.pedir(termo, api);
}
// Fase 0 (A1): o servidor recusou uma ação com o código "termo" (missão, mesa em grupo, duelo).
// Um modal só, mesmo que várias ações caiam juntas. "Agora não" fecha e deixa o aviso fixo com o
// botão "Ler e aceitar o termo": nenhum aviso de bloqueio fica sem saída. Devolve true se aceitou.
let termoEmCurso = null;
function exigirTermo() {
  if (!termoEmCurso) {
    termoEmCurso = (async () => {
      const termo = await api("/api/termo");
      await carregarTardio(TERMO_JS);
      const jogador = await window.rpgTermo.pedir(termo, api, { adiar: true });
      if (jogador) window.rpgTermo.tirarAviso();
      else window.rpgTermo.aviso(() => exigirTermo());
      return Boolean(jogador);
    })().catch(() => false).finally(() => { termoEmCurso = null; });
  }
  return termoEmCurso;
}
window.rpgExigirTermo = exigirTermo;
document.querySelector("#ver-termo").addEventListener("click", async () => {
  await carregarTardio(TERMO_JS);
  window.rpgTermo.mostrar(await api("/api/termo"));
});

async function abrirJogo(jogador) {
  authEl.hidden = true;
  if (!jogador) jogador = await api("/api/eu");
  if (jogador.termo && jogador.termo.pendente) jogador = await pedirTermo(jogador.termo);
  mostrarJogador(jogador);
  await carregarFichas();
  await carregarMissoes().catch(() => {});
  await carregarCidade().catch((error) => say(error.message));
  const features = await api("/api/saude");
  const oficinaEnabled = Boolean(features.oficina);
  document.querySelector("#estudio").hidden = !oficinaEnabled;
  if (oficinaEnabled) await carregarBiblioteca();
  if (window.rpgDuelos) await rpgDuelos.carregar().catch((error) => say(error.message));
  if (window.rpgGrupo) rpgGrupo.carregar().catch(() => {});
  const sagas = await carregarSagas();
  const escolhida = escolherSaga(sagas, localStorage.getItem("sagaId"));
  const salva = localStorage.getItem("sagaId");
  if (salva && escolhida && escolhida.id === salva) {
    await abrirSaga(escolhida.id, { retomando: true });
    return;
  }
  mostrarLobby();
}


// Fase 2, item 25: sem herói, um toque num herói pronto leva direto à primeira cena (static/jogar-agora.js).
function mostrarJogarAgora() {
  carregarTardio("/static/jogar-agora.js?v=1").then(() => window.rpgJogarAgora.montar(document.querySelector("#jogar-agora"), {
    api,
    aoComecar: async (fichaId, missao) => {
      await carregarFichas();
      await criarMissao(fichaId, missao);
    },
  })).catch(() => {});
}

// Fase 2, item 27: recompensa diária e convite de amigo (static/retorno.js), no lobby de quem já tem herói.
function mostrarRetorno() {
  carregarTardio("/static/jogar-agora.js?v=1")
    .then(() => carregarTardio("/static/retorno.js?v=1"))
    .then(() => window.rpgRetorno.montar(document.querySelector("#retorno-diario"), {
      api, personagemId: () => cidadePersonagemId, aoGanhar: () => carregarCidade().catch(() => {}),
    })).catch(() => {});
}

async function carregarFichas() {
  const fichas = await api("/api/personagens");
  fichasAtuais = fichas;
  const aventurasVazio = document.querySelector("#aventuras-vazio");
  if (aventurasVazio && !aventurasVazio.hidden) atualizarAventurasVazio(true);
  if (window.rpgDuelos) rpgDuelos.personagens(fichas);
  if (window.rpgGrupo) rpgGrupo.personagens(fichas);
  const grade = document.querySelector("#personagens");
  grade.replaceChildren();
  document.querySelector("#herois-vazio").hidden = fichas.length > 0;
  if (!fichas.length) mostrarJogarAgora();
  else mostrarRetorno();
  // Personagem adormecido aparece na lista, mas não é escolhido para jogar.
  const ativas = fichas.filter((ficha) => !ficha.adormecido);
  if (!ativas.length) {
    cidadePersonagemId = "";
    localStorage.removeItem("hubPersonagemId");
  } else if (!ativas.some((ficha) => ficha.id === cidadePersonagemId)) {
    const salvo = localStorage.getItem("hubPersonagemId");
    cidadePersonagemId = ativas.some((ficha) => ficha.id === salvo) ? salvo : ativas[0].id;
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
        nome: ficha.rotulo || ficha.nome,
        nivel: ficha.nivel || 1,
        racaId: ficha.racaId,
        racaNome: identidade.raca || "",
        corpo: ficha.corpo || "",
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
    seletor.textContent = ficha.rotulo || ficha.nome;
    seletor.setAttribute("aria-label", "Selecionar " + (ficha.rotulo || ficha.nome));
    seletor.addEventListener("click", (event) => {
      event.stopPropagation();
      selecionarPersonagem(ficha.id);
      // Reteste 10/12: no celular, tocar no nome abre a tela do herói, como o retrato e o cartão.
      if (!ficha.adormecido) mostrarHubNoCelular();
    });
    titulo.append(seletor);
    const arq = document.createElement("p");
    arq.className = "ficha-arquetipo";
    // A classe num span próprio: no celular o cartão vira uma linha (nome, nível e vida) e ela sai.
    const classe = document.createElement("span");
    classe.className = "ficha-classe";
    classe.textContent = ficha.arquetipo + " · ";
    arq.append(classe, document.createTextNode("nível " + (ficha.nivel || 1)));
    const vida = document.createElement("p");
    vida.className = "ficha-vida";
    const barra = document.createElement("span");
    barra.className = "barra-vida";
    barra.setAttribute("aria-hidden", "true");
    const cheio = document.createElement("span");
    cheio.style.width = Math.max(0, Math.min(100, Math.round(100 * (ficha.vida || 0) / Math.max(1, ficha.vidaMax || 1)))) + "%";
    barra.append(cheio);
    vida.append(document.createTextNode("Vida " + ficha.vida + "/" + ficha.vidaMax), barra);
    info.append(titulo, arq, vida);
    // XP em barra cheia, como a vida (UX-3): quanto falta para o próximo nível, sem abrir a ficha.
    const progresso = (ficha.detalhamento && ficha.detalhamento.progresso) || {};
    if (progresso.xpProximoNivel != null) {
      const xp = document.createElement("p");
      xp.className = "ficha-xp";
      const barraXp = document.createElement("span");
      barraXp.className = "barra-vida barra-xp";
      barraXp.setAttribute("aria-hidden", "true");
      const cheioXp = document.createElement("span");
      cheioXp.style.width = Math.max(0, Math.min(100, Math.round(100 * (progresso.xp || 0) / Math.max(1, progresso.xpProximoNivel)))) + "%";
      barraXp.append(cheioXp);
      xp.append(document.createTextNode("XP " + (progresso.xp || 0) + "/" + progresso.xpProximoNivel), barraXp);
      info.append(xp);
    }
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
    // Redesenho de Heróis (19/12): o cartão só escolhe o herói. A missão começa em Aventuras, então o "Jogar"
    // saiu daqui; fica só "Manter ativo" no herói adormecido (o plano tem menos vagas que personagens).
    const acoes = document.createElement("div");
    acoes.className = "ficha-acoes";
    if (ficha.adormecido) {
      // Adormecido: aparece bloqueado, com os dados intactos.
      card.classList.add("adormecido");
      const aviso = document.createElement("p");
      aviso.className = "ficha-adormecido";
      aviso.textContent = "Adormecido: sem vaga ativa no plano atual. Nada foi apagado.";
      info.append(aviso);
      const manter = document.createElement("button");
      manter.type = "button";
      manter.className = "botao-contorno ficha-manter";
      manter.textContent = "Manter ativo";
      manter.setAttribute("aria-label", "Manter " + (ficha.rotulo || ficha.nome) + " ativo");
      manter.addEventListener("click", (event) => {
        event.stopPropagation();
        manterAtivo(ficha).catch((error) => say(error.message));
      });
      acoes.append(manter);
    } else {
      card.addEventListener("click", () => {
        selecionarPersonagem(ficha.id);
        mostrarHubNoCelular();
      });
    }
    if (acoes.childElementCount) card.append(acoes);
    grade.append(card);
  });
  destacarSelecionado();
  renderizarHub();
  // Boas-vindas só para quem ainda não tem herói (UX5-02, R6): com herói, o card de retomada guia.
  if (fichas.length) document.querySelector("#boas-vindas").hidden = true;
  if (fichas.length) carregarAmigosOnline().catch(() => {});
  return fichas;
}

// ---------------------------------------------------------------- Jogar
// "Jogar" leva direto à preparação da missão com o herói escolhido. Se o deck estiver vazio, avisa antes.
const deckAvisado = new Set();

function deckVazio(fichaId) {
  if (tecnicasData && fichaId === cidadePersonagemId && typeof tecnicasData.usaTecnicas === "boolean") {
    return tecnicasData.usaTecnicas && !(tecnicasData.deck || []).length;
  }
  const ficha = fichasAtuais.find((item) => item.id === fichaId);
  const resumo = ficha && ficha.tecnicasDeck;
  return Boolean(resumo && resumo.usaTecnicas && !resumo.deck);
}

// Devolve "montar", "jogar" ou "" (fechou sem escolher).
function perguntarDeckVazio() {
  const dialogo = document.querySelector("#jogar-aviso-deck");
  const quemAbriu = document.activeElement;
  return new Promise((resolver) => {
    let resposta = "";
    const montar = dialogo.querySelector("[data-montar-deck]");
    const jogar = dialogo.querySelector("[data-jogar-assim]");
    montar.onclick = () => { resposta = "montar"; dialogo.close(); };
    jogar.onclick = () => { resposta = "jogar"; dialogo.close(); };
    const fechar = dialogo.querySelector("[data-jogar-fechar]");
    if (fechar) fechar.onclick = () => dialogo.close();
    dialogo.addEventListener("close", () => {
      montar.onclick = null;
      jogar.onclick = null;
      if (!resposta && quemAbriu && quemAbriu.focus) quemAbriu.focus();
      resolver(resposta);
    }, { once: true });
    dialogo.showModal();
    montar.focus();
  });
}

// true = pode seguir para a missão.
async function conferirDeck(fichaId) {
  if (!deckVazio(fichaId) || deckAvisado.has(fichaId)) return true;
  const resposta = await perguntarDeckVazio();
  if (resposta === "montar") {
    // Fase 4.1: a missão se prepara em Aventuras; montar a mão é na tela do herói.
    irParaTela("herois");
    abrirTelaHeroi(true);
    const aba = document.querySelector("#hub-tab-tecnicas");
    if (aba) aba.click();
    return false;
  }
  if (resposta === "jogar") deckAvisado.add(fichaId);
  return resposta === "jogar";
}

// Fase 4.1 (Unificação): preparar uma missão é em Aventuras › Para jogar, não mais na aba Missão do herói.
function irParaPreparacao(porta) {
  const atual = (missoesCatalogo || []).find((m) => m.id === document.querySelector("#prep-missao").value);
  const alvo = porta || (aventurasPorta === "sagas" || aventurasPorta === "tudo" ? (atual ? portaDaMissao(atual) : "tudo") : aventurasPorta);
  irParaAventuras(alvo);
  const painel = document.querySelector("#aventuras-preparar");
  if (painel && painel.scrollIntoView) painel.scrollIntoView({ block: "start" });
  const titulo = document.querySelector("#prep-titulo");
  if (titulo) titulo.focus({ preventScroll: true });
}

// Celular: o hub fica abaixo da lista de heróis. Ao escolher (ou criar) um herói, a rolagem traz o
// hub para o topo, com boneco e espaços de equipamento acima da barra de baixo.
// Tela do Herói (UX5-05, E6): abaixo de 1024 px, tocar no herói troca a lista pela tela dele, com Mochila,
// Técnicas e Missão fixas no topo; "‹ Heróis" volta. No computador a lista e o hub ficam lado a lado.
function abrirTelaHeroi(aberta) {
  const tela = document.querySelector("#tela-herois");
  if (!tela) return;
  tela.dataset.vista = aberta && cidadePersonagemId ? "heroi" : "lista";
  if (window.matchMedia && window.matchMedia("(max-width: 63.99rem)").matches) window.scrollTo({ top: 0, behavior: "auto" });
}
window.rpgAbrirTelaHeroi = abrirTelaHeroi;
function mostrarHubNoCelular() {
  abrirTelaHeroi(true);
}

// Limite de personagens por plano: escolher quem fica ativo e apagar para recriar.
async function manterAtivo(ficha) {
  const ok = await rpgConfirmar({
    titulo: "Manter " + (ficha.rotulo || ficha.nome) + " ativo?",
    texto: "Seu plano tem menos vagas que personagens. Este volta a jogar e outro adormece no lugar, sem perder nada. Dá para trocar depois.",
    confirmar: "Manter ativo",
    cancelar: "Voltar",
  });
  if (!ok) return;
  await api("/api/personagens/" + ficha.id + "/manter-ativo", { method: "POST", body: "{}" });
  say((ficha.rotulo || ficha.nome) + " está ativo.");
  await carregarFichas();
}

document.querySelector("#hub-apagar").addEventListener("click", () => {
  document.querySelector(".hub-menu").open = false;
  const ficha = fichasAtuais.find((item) => item.id === cidadePersonagemId);
  if (ficha) apagarPersonagem(ficha).catch((error) => say(error.message));
});

async function apagarPersonagem(ficha) {
  const ok = await rpgConfirmar({
    titulo: "Apagar " + (ficha.rotulo || ficha.nome) + "?",
    texto: "A ficha, o nível e a trilha deste personagem saem do registro e a vaga fica livre. Diamantes, visuais e conquistas da conta ficam com você.",
    confirmar: "Apagar personagem",
    cancelar: "Manter",
  });
  if (!ok) return;
  await api("/api/personagens/" + ficha.id, { method: "DELETE" });
  if (cidadePersonagemId === ficha.id) {
    cidadePersonagemId = "";
    localStorage.removeItem("hubPersonagemId");
  }
  say((ficha.rotulo || ficha.nome) + " saiu do registro.");
  await carregarFichas();
  await carregarSagas().catch(() => {});
}

// Antes de abrir a criação: se não há vaga, explica o limite sem fazer a pessoa preencher cinco etapas à toa.
async function haVagaParaCriar() {
  const vagas = await api("/api/personagens/vagas").catch(() => null);
  if (!vagas || vagas.podeCriar) return true;
  const verPro = !vagas.assinante;
  const ok = await rpgConfirmar({
    titulo: "Sem vaga de personagem",
    texto: vagas.mensagem,
    confirmar: verPro ? "Ver o Pro" : "Entendi",
    cancelar: "Voltar",
  });
  if (ok && verPro) {
    await abrirLoja("loja-tab-diamantes").catch(() => {});
    document.querySelector("#loja-tab-diamantes").click();
  }
  return false;
}

function destacarSelecionado() {
  document.querySelectorAll("#personagens .card-personagem").forEach((card) => {
    const selecionado = card.dataset.id === cidadePersonagemId;
    card.classList.toggle("selecionado", selecionado);
    const nome = card.querySelector(".ficha-nome");
    if (nome) nome.setAttribute("aria-pressed", selecionado ? "true" : "false");
  });
  atualizarHudHeroi();
  atualizarPortas();
}

// HUD (UX5-05): herói ativo, nível e XP numa linha; o toque abre a tela do Herói.
function atualizarHudHeroi() {
  const botao = document.querySelector("#hud-heroi");
  if (!botao) return;
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  botao.hidden = !ficha;
  if (!ficha) return;
  const progresso = (ficha.detalhamento && ficha.detalhamento.progresso) || {};
  document.querySelector("#hud-heroi-nome").textContent = ficha.nome;
  document.querySelector("#hud-heroi-nivel").textContent = "nv " + (ficha.nivel || 1);
  const pct = progresso.xpProximoNivel == null ? 100 : Math.max(0, Math.min(100, Math.round(100 * (progresso.xp || 0) / Math.max(1, progresso.xpProximoNivel))));
  document.querySelector("#hud-xp-cheio").style.width = pct + "%";
  botao.setAttribute("aria-label", ficha.nome + ", nível " + (ficha.nivel || 1)
    + (progresso.xpProximoNivel == null ? ", nível máximo" : ", XP " + (progresso.xp || 0) + " de " + progresso.xpProximoNivel) + ": abrir o herói");
}

// HUD: turnos do dia num chip; o plano por extenso vai no menu do avatar e no rótulo do chip.
// cotaAtual guarda o último estado (de /api/eu ou do done.cota); cotaTurnosHoje é o limite que o chip mostra
// (o que acaba primeiro, plano ou narrador; null = sem limite). A confirmação de "Preparar e iniciar" usa o mesmo.
let cotaAtual = null;
let cotaTurnosHoje = null;
function mostrarCota(cota) {
  cotaAtual = cota;
  const texto = textoPlano(cota.plano, cota, cota.diasDeTeste);
  document.querySelector("#meta").textContent = texto;
  document.querySelector("#meta-jogo").textContent = texto;
  atualizarHudTurnos(texto, window.rpgCota.visivel(cota));
}

// Evento cota (contador único de turnos, Fase 1d): o servidor barrou o turno no teto; o chip passa a limite/limite.
// "limite_ia" é o código de antes, que ainda pode chegar de uma aba aberta antes do deploy.
function cotaCom(usados, limite) {
  mostrarCota(Object.assign({}, cotaAtual, { usados: +usados, limite, turnosIa: null, turnosIaLimite: null }));
}

function cotaNarradorEsgotada(limite) {
  if (!cotaAtual || limite == null) return;
  cotaCom(limite, limite);
}

// Fase 1d ("Iniciar missão" com 40/40): sem turnos no dia, os botões que gastam turno com IA ("Preparar e iniciar",
// "Jogar o ato") ficam desabilitados e dizem por quê, em vez de abrir e barrar depois.
function travarSemTurnos(botao) {
  // "Continuar missão" só reabre o que já começou: não gasta turno para abrir. O motivo aparece no botão (ux.css).
  const esgotado = window.rpgCota.esgotado(cotaTurnosHoje) && !botao.dataset.sagaId;
  botao.disabled = esgotado;
  if (esgotado) botao.dataset.motivo = window.rpgCota.textoEsgotado(cotaTurnosHoje);
  else delete botao.dataset.motivo;
}
window.rpgTravarSemTurnos = travarSemTurnos;

function travarBotoesSemTurnos() {
  document.querySelectorAll("[data-gasta-turno]").forEach(travarSemTurnos);
}

function atualizarHudTurnos(texto, visivel) {
  cotaTurnosHoje = visivel;
  travarBotoesSemTurnos();
  const chip = document.querySelector("#hud-turnos");
  if (!chip) return;
  chip.hidden = false;
  document.querySelector("#hud-turnos-valor").textContent = window.rpgCota.valorChip(visivel);
  chip.setAttribute("aria-label", texto);
  chip.title = texto;
  document.querySelector("#menu-conta-plano").textContent = texto;
}

// HUD: Diamantes da conta (o mesmo saldo da Loja) e Runas do herói ativo.
// UX5-06: o número do HUD sobe até o valor novo (contador) e o chip brilha quando é ganho; com
// prefers-reduced-motion o valor troca na hora, sem brilho. O valor final fica em data-valor.
function contarNumero(el, alvo) {
  if (!el) return;
  const antes = el.dataset.valor == null ? null : Number(el.dataset.valor);
  el.dataset.valor = String(alvo);
  const quieto = !window.matchMedia || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (antes == null || !(alvo > antes) || quieto) { el.textContent = String(alvo); return; }
  const chip = el.closest(".hud-chip, .loja-moeda-chip");
  if (chip) { chip.removeAttribute("data-brilho"); void chip.offsetWidth; chip.dataset.brilho = ""; setTimeout(() => chip.removeAttribute("data-brilho"), 1000); }
  const inicio = performance.now(), duracao = 600;
  const passo = (agora) => {
    if (el.dataset.valor !== String(alvo)) return;
    const t = Math.min(1, (agora - inicio) / duracao);
    el.textContent = String(Math.round(antes + (alvo - antes) * (1 - Math.pow(1 - t, 3))));
    if (t < 1) requestAnimationFrame(passo);
  };
  requestAnimationFrame(passo);
}
window.rpgContarNumero = contarNumero;

function atualizarHudMoedas() {
  const runas = cidadeData && typeof cidadeData.runas === "number" ? cidadeData.runas : null;
  const chipRunas = document.querySelector("#hud-runas-chip");
  if (chipRunas) {
    chipRunas.hidden = runas == null;
    if (runas != null) contarNumero(document.querySelector("#hud-runas"), runas);
  }
  const elDiamantes = document.querySelector("#hud-diamantes");
  const diamantes = elDiamantes.dataset.valor != null ? elDiamantes.dataset.valor : elDiamantes.textContent;
  document.querySelector("#abrir-loja").setAttribute("aria-label", "Loja: " + diamantes + " Diamantes" + (runas != null ? ", " + runas + " Runas" : ""));
}
async function carregarHudDiamantes() {
  try {
    const dados = await api("/api/mesa/cosmeticos");
    if (dados && typeof dados.diamantes === "number") contarNumero(document.querySelector("#hud-diamantes"), dados.diamantes);
  } catch { /* o chip fica com o traço */ }
  atualizarHudMoedas();
}
window.rpgHudDiamantes = (n) => { contarNumero(document.querySelector("#hud-diamantes"), n); atualizarHudMoedas(); };
// Fase 1d: a resposta da mesa em grupo traz o topo do seu herói (Runas, PV, nível e o contador único de turnos) e o
// HUD atualiza a cada rodada, como no solo. Antes o chip do lobby só mudava no solo (o "17/40" velho).
window.rpgTopoDaMesa = (topo) => aplicarTopo(topo);

function renderizarHub() {
  const hub = document.querySelector("#hub");
  const ficha = fichasAtuais.find((item) => item.id === cidadePersonagemId);
  hub.hidden = !ficha;
  if (!ficha) return;
  document.querySelector("#hub-nome").textContent = ficha.rotulo || ficha.nome;
  const identidade = cidadeData && cidadeData.detalhamento && cidadeData.detalhamento.identidade;
  document.querySelector("#hub-classe").textContent = (identidade && identidade.classe) || ficha.arquetipo || "";
  // Selo da Guilda: "Rank E" ou "Sem rank" (o mesmo formatador do motor, guilda.rotulo_rank, em /cidade).
  const selo = document.querySelector("#hub-rank");
  const guilda = cidadeData && cidadeData.guilda;
  // Na faixa "Guilda do Arremate" o nome já está no título: o selo diz só o rank (sem repetir, regra 7).
  selo.textContent = !guilda ? "" : guilda.rank ? "Rank " + guilda.rank : guilda.rotulo + " · a Prova abre os contratos";
  selo.hidden = !guilda;
  selo.dataset.rank = (guilda && guilda.rank) || "";
  // Achado épico (app/achado_epico.py): do rank B para cima, quantas conclusões faltam para a garantia.
  const achado = document.querySelector("#hub-achado");
  achado.textContent = guilda && "BAS".includes(guilda.rank || "-") && ficha.achadoEpico ? ficha.achadoEpico.texto : "";
  achado.hidden = !achado.textContent;
  // Reavaliação no balcão (Guilda, Fase 4): só aparece quando a Balança já permite subir.
  document.querySelector("#hub-reavaliar").hidden = !(guilda && guilda.reavaliacaoDisponivel);
  // Faixa da Guilda (D1): sem rank, o botão leva à Prova; com rank, ao quadro de contratos.
  document.querySelector("#guilda-ir").textContent = guilda && guilda.rank ? "Ir à Guilda" : "Fazer a Prova";
  document.querySelector("#guilda-ir").dataset.prova = guilda && !guilda.rank ? "true" : "";
  document.querySelector("#treinar").disabled = !cidadePersonagemId;
  document.querySelector("#arena").disabled = !cidadePersonagemId;
  // Treino contra bot (UX5-02): mora em Duelos, com o herói escolhido em Heróis.
  const heroiTreino = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  document.querySelector("#treino-heroi").textContent = heroiTreino ? "Com " + heroiTreino.nome : "Escolha um herói em Heróis para treinar.";
}

function selecionarPersonagem(id, aba) {
  if (!id) return;
  const trocou = id !== cidadePersonagemId;
  cidadePersonagemId = id;
  localStorage.setItem("hubPersonagemId", id);
  destacarSelecionado();
  renderizarHub();
  if (trocou) carregarCidade().catch((error) => say(error.message));
  if (trocou) carregarCampanhas().catch((error) => say(error.message));
  if (aba) {
    irParaTela("herois");
    abrirTelaHeroi(true);
    ativarAba(aba);
  }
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

// Aventuras (UX-3): um cartão horizontal por aventura, com estado, progresso e um botão só:
// "Continuar" (em andamento), "Recomeçar" (abandonada) ou "Rever" (concluída).
const ESTADO_AVENTURA = {
  ativa: "Em andamento", desviada: "Em andamento", abandonada: "Abandonada", concluida: "Concluída",
};
function cartaoAventura(saga, arquivar) {
  const card = document.createElement("article");
  card.className = "card cartao-aventura";
  const status = saga.objetivoStatus || "ativa";
  card.dataset.estado = status;
  const marca = document.createElement("span");
  marca.className = "aventura-marca";
  marca.setAttribute("aria-hidden", "true");
  marca.textContent = (saga.titulo || "?").replace(/^(O|A|Os|As)\s+/, "").charAt(0).toUpperCase();
  const corpo = document.createElement("div");
  corpo.className = "aventura-corpo";
  const titulo = document.createElement("h3");
  titulo.textContent = saga.titulo;
  const quem = document.createElement("p");
  quem.className = "aventura-quem";
  const data = saga.atualizadaEm ? new Date(saga.atualizadaEm * 1000).toLocaleDateString("pt-BR") : "";
  const selo = document.createElement("span");
  selo.className = "aventura-estado";
  selo.textContent = arquivar ? "Sem turnos" : ESTADO_AVENTURA[status] || status;
  quem.append(selo, document.createTextNode(" " + (saga.personagemNome || "Personagem") + (data ? " · " + data : "")));
  corpo.append(titulo, quem);
  const marcos = Object.values(saga.marcos || {});
  if (marcos.length && !arquivar) {
    const feitos = marcos.filter(Boolean).length;
    const barra = document.createElement("span");
    barra.className = "barra-vida aventura-barra";
    barra.setAttribute("role", "img");
    barra.setAttribute("aria-label", feitos + " de " + marcos.length + " marcos");
    const cheio = document.createElement("span");
    cheio.style.width = Math.round((100 * feitos) / marcos.length) + "%";
    barra.append(cheio);
    corpo.append(barra);
  }
  card.append(marca, corpo);
  const botao = document.createElement("button");
  botao.type = "button";
  botao.dataset.id = saga.id;
  if (arquivar) {
    botao.className = "botao-secundario";
    botao.textContent = "Arquivar";
    botao.addEventListener("click", () => arquivarSaga(saga.id).catch((error) => say(error.message)));
  } else if (status === "abandonada" && saga.roteiroId && saga.personagemId) {
    botao.className = "botao-contorno";
    botao.textContent = "Recomeçar";
    botao.addEventListener("click", () => criarMissao(saga.personagemId, saga.roteiroId).catch((error) => say(error.message)));
  } else if (status === "concluida") {
    botao.className = "botao-secundario";
    botao.textContent = "Rever";
    botao.addEventListener("click", () => abrirSaga(saga.id).catch((error) => say(error.message)));
  } else {
    botao.className = "botao-selo";
    botao.textContent = "Continuar";
    botao.addEventListener("click", () => abrirSaga(saga.id, { retomando: true }).catch((error) => say(error.message)));
  }
  botao.setAttribute("aria-label", botao.textContent + " " + saga.titulo);
  card.append(botao);
  return card;
}

async function carregarSagas() {
  const sagas = await api("/api/sagas");
  const vazias = document.querySelector("#aventuras-vazias");
  vazias.replaceChildren();
  const vistas = new Set();
  const ativas = [];
  sagas.forEach((saga) => {
    if (vistas.has(saga.id)) return;
    vistas.add(saga.id);
    if (saga.vazia) vazias.append(cartaoAventura(saga, true));
    else ativas.push(saga);
  });
  document.querySelector("#vazias").hidden = vazias.childElementCount === 0;
  sagasLista = sagas;
  renderizarAventuras(ativas);
  if (window.rpgDuelos) rpgDuelos.aventuras(sagas);
  renderizarCatalogoMissoes(); // status das missões (em andamento, concluída) vem das aventuras
  // O CTA fixo ("Preparar e iniciar" ou "Continuar missão") também depende das aventuras: sem isto, uma missão já
  // começada continuava oferecendo outra aventura nova (reteste do ajuste de 10/12).
  if (document.querySelector("#prep-missao").value) renderizarPreparacao();
  esconderBoasVindasSeJogou(sagas);
  carregarCampanhas().catch((error) => say(error.message));
  return sagas;
}

// =====================================================================
// Fase 4.1 (Unificação): Aventuras é o painel único do conteúdo. Três vistas (Para jogar, Em andamento,
// Histórico) e, em Para jogar, três portas-filtro sobre o catálogo: Missões (avulsas), Guilda (contratos, rotina e
// a Prova) e Sagas (sagas e campanhas em grupo, com o selo "Campanha"). A porta organiza a vitrine; Em andamento e
// Histórico são sempre globais. Nada muda no motor nem nas rotas. As portas, a linha do herói e o carrossel das
// campanhas ficam em static/aventuras.js, que só baixa quando Aventuras abre (a primeira tela é Heróis).
// =====================================================================
var aventurasPorta = "tudo";
var mesasDaConta = []; // as mesas em grupo da conta (static/grupo.js, evento "rpg:mesas")
var modAventuras = null;

function portaDaMissao(m) {
  return m && (m.contrato || m.rotina || m.sugerida || m.id === "prova-da-guilda") ? "guilda" : "missoes";
}

function painelAventuras() {
  return import("/static/aventuras.js?v=1").then((m) => { modAventuras = m; m.atualizar(); return m; });
}

// "Abrir mesa" de uma missão, de um ato ou de uma campanha (Fase 4.2+4.4).
function abrirMesa(roteiroId, titulo) {
  painelAventuras().then((m) => m.abrirMesa(roteiroId, titulo)).catch((e) => say(e.message));
}

function irParaAventuras(porta, vista) {
  irParaTela("aventuras");
  ativarAba("aventuras-vista-" + (vista || "jogar"));
  painelAventuras().then((m) => { if (porta) m.escolherPorta(porta); }).catch((e) => say(e.message));
}

// Contagens das portas, linha do herói e campanhas: só redesenham com o painel já baixado.
function atualizarPortas() {
  if (modAventuras) modAventuras.atualizar();
}
document.addEventListener("rpg:mesas", (evento) => {
  mesasDaConta = evento.detail.mesas;
  contarAventuras();
  atualizarPortas();
});
document.querySelector("#tela-tab-aventuras").addEventListener("click", () => painelAventuras().catch((e) => say(e.message)));

// Aventuras (D3): o mesmo carrossel da Saga e da Campanha, da mais recente para a mais antiga. Cada cartão
// tem a capa da missão ou da saga, o herói, a data, os marcos e o par "Continuar + Detalhes".
var aventuraCarrosselPos = null; // id da aventura no centro, para voltar à aba no mesmo cartão
var sagasDasCampanhas = []; // sagas da última carga da aba Saga: dão a capa aos atos jogados
function capaDaAventura(saga) {
  const missao = (missoesCatalogo || []).find((m) => m.id === saga.roteiroId);
  if (missao && missao.banner) return missao.banner;
  const daSaga = (sagasDasCampanhas || []).find((s) => (s.atos || []).some((a) => a.roteiroId === saga.roteiroId));
  return daSaga ? daSaga.banner : null;
}

function resumoAventura(saga) {
  const estado = saga.objetivoStatus || "ativa";
  const marcos = Object.values(saga.marcos || {});
  return {
    estado,
    status: estado === "concluida" ? "concluida" : estado === "abandonada" ? "disponivel" : "andamento",
    rotuloStatus: ESTADO_AVENTURA[estado] || estado,
    marcos: marcos.length,
    feitos: marcos.filter(Boolean).length,
    data: saga.atualizadaEm ? new Date(saga.atualizadaEm * 1000).toLocaleDateString("pt-BR") : "",
  };
}

function cartaCarrosselAventura(saga, abrirDetalhes, detalhesId) {
  const r = resumoAventura(saga);
  let acao;
  if (r.estado === "abandonada" && saga.roteiroId && saga.personagemId) {
    acao = { texto: "Recomeçar", aoClicar: () => criarMissao(saga.personagemId, saga.roteiroId).catch((error) => say(error.message)) };
  } else if (r.estado === "concluida") {
    acao = { texto: "Rever", aoClicar: () => abrirSaga(saga.id).catch((error) => say(error.message)) };
  } else {
    acao = { texto: "Continuar", aoClicar: () => abrirSaga(saga.id, { retomando: true }).catch((error) => say(error.message)) };
  }
  const carta = rpgCarrossel.carta({
    titulo: saga.titulo,
    antes: [saga.personagemNome || "Personagem", r.data].filter(Boolean).join(" · "),
    banner: capaDaAventura(saga),
    status: r.status,
    rotuloStatus: r.rotuloStatus,
    numeros: [
      r.marcos ? "Marcos " + r.feitos + "/" + r.marcos : "",
      saga.vida != null && saga.vidaMax ? "Vida " + saga.vida + "/" + saga.vidaMax : "",
    ],
    linha: r.estado === "abandonada" ? "Abandonada: recomeçar abre a missão do início." : (r.estado === "concluida" ? "Concluída." : ""),
    acao,
    detalhes: abrirDetalhes,
    detalhesId: detalhesId || "aventura-detalhe",
  });
  carta.classList.add("carta-aventura");
  return carta;
}

function detalheAventura(saga) {
  const r = resumoAventura(saga);
  const card = no("article", "saga-cartao aventura-detalhe-cartao");
  card.append(no("h3", "saga-titulo", saga.titulo));
  card.append(no("p", "saga-premissa", r.rotuloStatus + " com " + (saga.personagemNome || "Personagem") + (r.data ? ", última jogada em " + r.data : "") + "."));
  card.append(no("p", "muted", "Turnos jogados: " + (saga.turnos || 0) + "."));
  if (r.marcos) {
    const barra = no("span", "barra-vida aventura-barra");
    barra.setAttribute("role", "img");
    barra.setAttribute("aria-label", r.feitos + " de " + r.marcos + " marcos");
    const cheio = no("span");
    cheio.style.width = Math.round((100 * r.feitos) / r.marcos) + "%";
    barra.append(cheio);
    card.append(no("p", "muted", "Marcos cumpridos: " + r.feitos + " de " + r.marcos + "."), barra);
  }
  return card;
}

// Vazios com caminho (U3): Saga sem herói leva à criação; Aventuras vazia leva às missões do herói
// (ou à criação, quando ainda não há herói).
function atualizarAventurasVazio(vazio) {
  const caixa = document.querySelector("#aventuras-vazio");
  if (!caixa) return;
  caixa.hidden = !vazio;
  const botao = caixa.querySelector("[data-vazio-acao]");
  const semHeroi = !(fichasAtuais || []).length;
  botao.dataset.vazioAcao = semHeroi ? "criar" : "missoes";
  botao.textContent = semHeroi ? "Criar herói" : "Ver missões";
}
document.querySelectorAll("[data-vazio-acao]").forEach((botao) => botao.addEventListener("click", () => {
  // Sagas, missões e campanhas moram em Aventuras.
  if (botao.dataset.vazioAcao === "sagas") {
    irParaAventuras("sagas");
    return;
  }
  if (botao.dataset.vazioAcao === "aventuras") {
    irParaAventuras(null, "andamento");
    return;
  }
  if (botao.dataset.vazioAcao === "missoes" && cidadePersonagemId) {
    irParaPreparacao("missoes");
    return;
  }
  irParaTela("herois");
  document.querySelector("#abrir-ficha").click();
}));

// Fase 4.1: Em andamento mostra o que dá para continuar (em andamento e abandonadas); Histórico, o que foi concluído.
// O mesmo carrossel nas duas vistas, cada uma com a sua posição e o seu painel de detalhes.
var historicoCarrosselPos = null;
var aventurasSolo = { ativas: 0, concluidas: 0 };
// Em andamento e Histórico somam o que se joga sozinho e as mesas em grupo.
function contarAventuras() {
  const encerradas = mesasDaConta.filter((m) => m.estado === "encerrado").length;
  const ativas = aventurasSolo.ativas + mesasDaConta.length - encerradas;
  document.querySelector("#aventuras-andamento-conta").textContent = ativas || "";
  atualizarAventurasVazio(!ativas);
  document.querySelector("#historico-vazio").hidden = aventurasSolo.concluidas + encerradas > 0;
}
function renderizarAventuras(todas) {
  const ativas = todas.filter((saga) => (saga.objetivoStatus || "ativa") !== "concluida");
  const concluidas = todas.filter((saga) => saga.objetivoStatus === "concluida");
  aventurasSolo = { ativas: ativas.length, concluidas: concluidas.length };
  contarAventuras();
  // UX5-05 (E3): com 1 ou 2 aventuras, o espaço de baixo sugere a próxima (missão ou saga) em vez de ficar vazio.
  const mais = document.querySelector("#aventuras-mais");
  if (mais) mais.hidden = !(ativas.length > 0 && ativas.length <= 2 && (fichasAtuais || []).length);
  montarCarrosselAventuras(document.querySelector("#aventuras"), ativas, {
    rotulo: "Aventuras em andamento", detalheId: "aventura-detalhe",
    pos: () => aventuraCarrosselPos, guardar: (id) => { aventuraCarrosselPos = id; },
  });
  montarCarrosselAventuras(document.querySelector("#aventuras-historico"), concluidas, {
    rotulo: "Aventuras concluídas", detalheId: "historico-detalhe",
    pos: () => historicoCarrosselPos, guardar: (id) => { historicoCarrosselPos = id; },
  });
  atualizarPortas();
}

function montarCarrosselAventuras(lista, sagas, o) {
  if (!lista) return;
  if (!window.rpgCarrossel) {
    lista.replaceChildren(...sagas.map((saga) => cartaoAventura(saga, false)));
    return;
  }
  if (!sagas.length) {
    lista.replaceChildren();
    return;
  }
  const host = no("div", "aventura-carrossel");
  const detalhe = no("div", "aventura-detalhe saga-detalhe");
  detalhe.id = o.detalheId;
  detalhe.hidden = true;
  lista.replaceChildren(host, detalhe);
  let aberto = null;
  const itens = sagas.map((saga) => ({ saga, titulo: saga.titulo }));
  const mostrarDetalhe = (i) => {
    aberto = i;
    detalhe.hidden = i == null;
    lista.querySelectorAll(".carta-detalhes").forEach((b) => b.setAttribute("aria-expanded", "false"));
    if (i == null) { detalhe.replaceChildren(); return; }
    detalhe.replaceChildren(detalheAventura(itens[i].saga));
    const botao = itens[i].elemento.querySelector(".carta-detalhes");
    if (botao) botao.setAttribute("aria-expanded", "true");
  };
  itens.forEach((item, i) => {
    item.elemento = cartaCarrosselAventura(item.saga, () => {
      if (aberto === i) { mostrarDetalhe(null); return; }
      mostrarDetalhe(i);
      detalhe.scrollIntoView({ block: "start", behavior: "smooth" });
    }, o.detalheId);
  });
  const salvo = itens.findIndex((x) => x.saga.id === o.pos());
  rpgCarrossel.montar(host, {
    rotulo: o.rotulo,
    itens,
    inicio: salvo >= 0 ? salvo : 0,
    aoMudar: (i) => {
      o.guardar(itens[i].saga.id);
      if (aberto != null) mostrarDetalhe(i);
    },
  });
}

// Saga: campanha longa em atos, separada das missões. O servidor diz o que está liberado.
var sagasLista = []; // var: carregarSagas pode rodar antes desta linha
// Atos sempre em algarismos arábicos (D3): "Ato 1", como o resto dos números do jogo.
// Aba Saga: as sagas num carrossel (static/carrossel.js), da mais fraca para a mais forte. O cartão mostra
// capa, rank, nível, atos e o botão; "Detalhes" abre embaixo o que antes ficava no cartão (atos, mapa, vínculos).
var sagaCarrosselPos = {}; // herói -> id da saga no centro, para voltar à aba no mesmo cartão
async function carregarCampanhas() {
  const lista = document.querySelector("#saga-lista");
  if (!cidadePersonagemId) {
    lista.replaceChildren();
      return;
  }
  const heroi = cidadePersonagemId;
  const data = await api("/api/campanhas?personagemId=" + encodeURIComponent(heroi));
  if (heroi !== cidadePersonagemId) return; // trocou de herói no meio do caminho
  const ficha = (fichasAtuais || []).find((f) => f.id === heroi);
  const sagas = data.sagas || [];
  const semCapa = !(sagasDasCampanhas || []).length;
  sagasDasCampanhas = sagas;
  if (semCapa && sagas.length) renderizarAventuras((sagasLista || []).filter((s) => !s.vazia));
  if (!window.rpgCarrossel) {
    lista.replaceChildren(...sagas.map((saga) => cartaoSaga(saga, ficha)));
    return;
  }
  const itens = rpgCarrossel.ordenar(sagas.map((saga, ordem) => ({ saga, ordem, ...resumoSaga(saga) })));
  const salvo = itens.findIndex((x) => x.saga.id === sagaCarrosselPos[heroi]);
  const rankHeroi = ((ficha && ficha.ficha) || {}).guilda ? ficha.ficha.guilda.rank : null;
  const inicio = salvo >= 0 ? salvo : rpgCarrossel.indiceInicial(itens, rankHeroi);
  const host = no("div", "saga-carrossel");
  const detalhe = no("div", "saga-detalhe");
  detalhe.id = "saga-detalhe";
  detalhe.hidden = true;
  lista.replaceChildren(host, detalhe);
  let aberto = null; // índice da saga cujos detalhes estão abertos
  const mostrarDetalhe = (i) => {
    aberto = i;
    detalhe.hidden = i == null;
    lista.querySelectorAll(".carta-detalhes").forEach((b) => b.setAttribute("aria-expanded", "false"));
    if (i == null) { detalhe.replaceChildren(); return; }
    detalhe.replaceChildren(cartaoSaga(itens[i].saga, ficha, { semBanner: true }));
    const botao = itens[i].elemento.querySelector(".carta-detalhes");
    if (botao) botao.setAttribute("aria-expanded", "true");
  };
  itens.forEach((item, i) => {
    item.titulo = item.saga.titulo;
    item.elemento = cartaCarrosselSaga(item, () => {
      if (aberto === i) { mostrarDetalhe(null); return; }
      mostrarDetalhe(i);
      detalhe.scrollIntoView({ block: "start", behavior: "smooth" });
    });
  });
  rpgCarrossel.montar(host, {
    rotulo: "Sagas",
    itens,
    inicio,
    aoMudar: (i) => {
      sagaCarrosselPos[heroi] = itens[i].saga.id;
      if (aberto != null) mostrarDetalhe(i); // detalhes abertos acompanham o cartão do centro
    },
  });
  sagaCarrosselPos[heroi] = itens[inicio] ? itens[inicio].saga.id : null;
  // Fase 4.1: no computador as 16 sagas viravam 6 linhas de grade; agora uma linha e "Ver todas (16)".
  if (rpgCarrossel.umaLinha) rpgCarrossel.umaLinha(host);
  atualizarPortas();
  avisoDaProva(lista, itens.filter((x) => x.status === "bloqueada" && (x.faltam || []).includes(FALTA_PROVA)).length, ["saga", "sagas"],
    () => irAGuilda().catch((error) => say(error.message)));
}

// O que o cartão da saga mostra, tirado só do payload (o servidor decide atos, rank e liberação).
function resumoSaga(saga) {
  const atos = saga.atos || [];
  const feitos = atos.filter((a) => a.estado === "concluido").length;
  const andamento = atos.map((a) => ({ ato: a, aventura: aventuraDoAto(a) })).find((x) => x.aventura);
  const proximo = (andamento && andamento.ato) || atos.find((a) => a.estado === "disponivel") || null;
  let status = "disponivel";
  const travaProximo = !andamento && proximo && proximo.liberada === false; // o ato a jogar pede rank maior
  if (saga.liberada === false || travaProximo) status = "bloqueada";
  else if (andamento) status = "andamento";
  else if (atos.length && feitos === atos.length) status = "concluida";
  const primeiro = atos[0] || {};
  return {
    status,
    rank: saga.rank || primeiro.rank || null,
    rankMinimo: (travaProximo && proximo.rankMinimo) || saga.rankMinimo || primeiro.rankMinimo || null,
    faltam: travaProximo ? proximo.faltam : saga.faltam,
    nivel: (proximo || atos[atos.length - 1] || {}).nivelSugerido || null,
    feitos,
    totalAtos: atos.length,
    proximo,
    aventura: andamento ? andamento.aventura : null,
  };
}

// Aventura em andamento do herói escolhido num ato (a mesma regra da lista de atos).
function aventuraDoAto(ato) {
  if (!ato || !ato.roteiroId) return null;
  return (sagasLista || []).find((s) => s.roteiroId === ato.roteiroId && s.personagemId === cidadePersonagemId
    && (s.objetivoStatus || "ativa") !== "concluida" && !s.vazia) || null;
}

// Bloqueado pela Prova (D1): no lugar de Jogar, o caminho até a Prova. Outras travas (nível, rank) não
// têm um botão que resolva na hora; ficam só com "Detalhes".
const FALTA_PROVA = "fazer a Prova da Guilda";
function caminhoParaDestravar(faltam) {
  if (!(faltam || []).includes(FALTA_PROVA)) return null;
  return { texto: "Ir à Prova", aoClicar: () => irAGuilda().catch((error) => say(error.message)) };
}

// Um ato só se joga se a ordem dos atos (estado) E o rank da Guilda (liberada) deixam. O servidor é o
// juiz (recusa o resto); a tela nunca mostra Jogar ativo onde ele recusaria.
function atoJogavel(saga, ato) {
  return Boolean(ato && ato.estado === "disponivel" && ato.roteiroId && ato.liberada !== false
    && !(ato.numero === 1 && saga && saga.liberada === false));
}

// Caminho até a Guilda (D1): 1 toque a partir do lobby. Abre Herói → Missão no cartão da Prova (sem rank)
// ou no primeiro contrato liberado do rank do herói.
function missaoDaGuilda(lista) {
  const livres = (lista || []).filter((m) => m.liberada !== false);
  return livres.find((m) => m.sugerida)
    || livres.find((m) => m.contrato && resumoMissao(m).status === "disponivel")
    || livres.find((m) => m.contrato)
    || livres.find((m) => m.id === "prova-da-guilda")
    || null;
}
// "Ir à Prova" de fora do hub (cartão da Campanha): escolhe o herói daquele cartão e abre a Prova dele.
window.rpgIrAGuilda = async (heroiId) => {
  if (heroiId && heroiId !== cidadePersonagemId) selecionarPersonagem(heroiId);
  await irAGuilda();
};
async function irAGuilda() {
  if (!cidadePersonagemId) return;
  irParaAventuras("guilda");
  await carregarMissoes();
  const alvo = missaoDaGuilda(missoesCatalogo);
  if (alvo) missaoCarrosselPos[cidadePersonagemId] = alvo.id;
  // Recomeça o carrossel no cartão da Guilda (montar de novo centraliza o cartão inicial).
  const host = document.querySelector("#prep-catalogo");
  if (host) host.replaceChildren();
  renderizarCatalogoMissoes();
  const catalogo = document.querySelector("#prep-catalogo");
  if (catalogo && catalogo.scrollIntoView) catalogo.scrollIntoView({ block: "start" });
}

// Cartão grande do carrossel: static/carrossel.js (rpgCarrossel.carta), o mesmo para sagas, missões e campanhas.
function cartaCarrossel(o) {
  return rpgCarrossel.carta(o);
}

function cartaCarrosselSaga(item, abrirDetalhes) {
  const { saga, status, proximo, aventura } = item;
  let acao = null;
  if (status === "andamento" && aventura) {
    acao = { texto: "Continuar", aoClicar: () => abrirSaga(aventura.id, { retomando: true }).catch((error) => say(error.message)) };
  } else if (status === "disponivel" && proximo && proximo.roteiroId) {
    // "Jogar" só: a linha do cartão já diz qual ato é ("Próximo: Ato 1, ..."), e o botão cabe numa linha (D3).
    acao = { texto: "Jogar", aoClicar: () => jogarAto(proximo.roteiroId) };
  }
  return cartaCarrossel({
    titulo: saga.titulo,
    antes: saga.genero,
    banner: saga.banner,
    status,
    rank: item.rank,
    rankMinimo: item.rankMinimo,
    faltam: item.faltam,
    numeros: [
      item.nivel ? "Nível " + item.nivel : "",
      "Atos " + item.feitos + "/" + item.totalAtos,
    ],
    linha: status === "concluida" ? "Saga concluída." : (proximo ? "Próximo: Ato " + proximo.numero + ", " + proximo.titulo : ""),
    acao, // bloqueada: só o rank e "Detalhes"; o caminho até a Prova é o aviso único do topo (UX5-02)
    detalhes: abrirDetalhes,
    detalhesId: "saga-detalhe",
  });
}

// Nome do inimigo com artigo ("o Guardião"), como app/engine/combate_vivo.com_artigo.
function comArtigo(inimigo) {
  const nome = String((inimigo && inimigo.nome) || "inimigo").trim();
  const partes = nome.split(" ");
  if (partes.length > 1 && ["o", "a"].includes(partes[0].toLowerCase())) return partes[0].toLowerCase() + " " + partes.slice(1).join(" ");
  return (String((inimigo && inimigo.genero) || "").toLowerCase().startsWith("f") ? "a " : "o ") + nome;
}

function no(tag, classe, texto) {
  const el = document.createElement(tag);
  if (classe) el.className = classe;
  if (texto != null) el.textContent = texto;
  return el;
}

// Mapa da missão em tela cheia (bússola no celular, botão no painel do computador).
var mapaMissaoAtual = null;
// Aba Técnicas da missão: o deck com custo e efeito; "Usar" escreve a técnica no campo (static/tela-jogo.js, baixado
// só quando a partida abre). Mesma lista na campanha em grupo e no duelo.
let telaJogoModulo = null;
function desenharTecnicasDaMissao(mundo, ficha) {
  if (!ficha || !ficha.id) return;
  const inimigos = inimigosEmCombate(mundo || {});
  telaJogoModulo = telaJogoModulo || import("/static/tela-jogo.js?v=1");
  telaJogoModulo.then((m) => m.desenharTecnicas(document.querySelector("#painel-tecnicas"), {
    personagemId: ficha.id, partida: "saga:" + sagaId, pe: mundo && mundo.pe, alvo: inimigos.length ? comArtigo(inimigos[0]) : "",
    bloqueado: missaoEncerrada(mundo),
    escrever: (texto) => { const campo = document.querySelector("#texto"); campo.value = texto; fecharFolha(); campo.focus(); },
  })).catch((erro) => console.warn("As técnicas não abriram:", erro));
}

function abrirMapaMissao() {
  // Sem mapa nesta missão: o botão leva ao lugar reservado do mapa, no painel Missão (Fase 0).
  if (!mapaMissaoAtual || !window.rpgMapa) return abrirFolha("tab-missao");
  // Abre enquadrado (a carta inteira); o anel dourado mostra onde você está.
  rpgMapa.abrir({ dados: mapaMissaoAtual, onAcao: irParaNoMapa, reduzirMovimento: window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches });
}
document.querySelector("#missao-bussola").addEventListener("click", abrirMapaMissao);
document.querySelector("#jogo-abrir-mapa").addEventListener("click", abrirMapaMissao);
document.querySelector("#missao-mapa-tela").addEventListener("click", abrirMapaMissao);

// Mapa da missão: "Ir para cá" num ponto já visitado vira a ação "Volto para ..." (o motor troca a cena).
// "Seguir para cá" no próximo objetivo manda "Sigo para ..." pelo caminho normal: o narrador conta a
// chegada (lugar ainda não visitado fica com a narração, regra da Fase 0). Os dois são um toque só.
function irParaNoMapa(acao) {
  if (!acao || !["irPara", "seguir"].includes(acao.tipo) || !acao.texto) return;
  fecharFolha();
  if (window.rpgMapa) rpgMapa.fechar();
  envioDeAcao.enviar({ texto: acao.texto });
}

// Jogar (ou continuar) um ato pelo roteiro: a mesma regra da lista de atos.
function jogarAto(roteiroId) {
  const emAndamento = (sagasLista || []).find((s) => s.roteiroId === roteiroId && s.personagemId === cidadePersonagemId
    && (s.objetivoStatus || "ativa") !== "concluida" && !s.vazia);
  const acao = emAndamento ? abrirSaga(emAndamento.id, { retomando: true }) : criarMissao(cidadePersonagemId, roteiroId);
  acao.catch((error) => say(error.message));
}

function cartaoSaga(saga, ficha, opcoes = {}) {
  const card = no("article", "saga-cartao");
  // semBanner: os detalhes embaixo do carrossel (a capa já está no cartão).
  if (window.rpgHistorias && saga.banner && !opcoes.semBanner) {
    // Banner da saga: clicar expande para os atos (ato fechado fica sob a névoa).
    card.append(rpgHistorias.cartao({
      titulo: saga.titulo,
      subtitulo: saga.genero,
      banner: saga.banner,
      detalhes: [saga.premissa],
      atos: saga.atos.map((ato) => ({
        rotulo: "Ato " + ato.numero,
        titulo: ato.titulo,
        estado: ato.estado,
        resumo: ["disponivel", "concluido"].includes(ato.estado) ? ato.resumo : "",
        banner: ato.banner,
        botao: atoJogavel(saga, ato) ? { texto: "Jogar o ato", aoClicar: () => jogarAto(ato.roteiroId), gastaTurno: true } : null,
      })),
    }));
  } else {
    card.append(no("p", "saga-genero", saga.genero));
    card.append(no("h3", "saga-titulo", saga.titulo));
    card.append(no("p", "saga-premissa", saga.premissa));
  }
  // Banner compacto: a arte preenche a faixa baixa (corta em vez de encolher).
  card.querySelectorAll(".banner-svg").forEach((arte) => arte.setAttribute("preserveAspectRatio", "xMidYMid slice"));
  if (ficha) card.append(no("p", "muted", "Jogando com " + (ficha.rotulo || ficha.nome) + "."));
  // Progresso da campanha e a regra de liberação uma vez só (antes repetia em cada ato travado).
  const feitos = saga.atos.filter((a) => a.estado === "concluido").length;
  const progresso = no("div", "saga-progresso");
  const barra = no("span", "barra-vida saga-barra");
  barra.setAttribute("aria-hidden", "true");
  const cheio = no("span");
  cheio.style.width = Math.round((100 * feitos) / Math.max(1, saga.atos.length)) + "%";
  barra.append(cheio);
  progresso.append(no("span", "saga-progresso-texto", feitos + " de " + saga.atos.length + " atos concluídos"), barra);
  card.append(progresso);
  if (saga.atos.some((a) => a.estado === "travado")) card.append(no("p", "muted saga-regra", "Cada ato abre quando o anterior termina."));
  if (saga.mapa && window.rpgMapa) {
    // Celular: miniatura e "Abrir mapa" (tela cheia). Computador: o mapa interativo aqui, e tela cheia opcional.
    const celular = window.matchMedia && matchMedia("(max-width: 40rem)").matches;
    const reduzir = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    const alvo = no("div", "saga-mapa");
    alvo.id = "saga-mapa";
    card.append(alvo);
    rpgMapa.montar({ alvo, dados: saga.mapa, somenteLeitura: celular, reduzirMovimento: reduzir, onAcao: (acao) => jogarAto(acao.id) });
    const abrir = no("button", "botao-contorno mp-abrir", celular ? "Abrir mapa" : "Ver em tela cheia");
    abrir.type = "button";
    abrir.addEventListener("click", () => rpgMapa.abrir({
      dados: saga.mapa, reduzirMovimento: reduzir,
      onAcao: (acao) => { rpgMapa.fechar(); jogarAto(acao.id); },
    }));
    card.append(abrir);
  }
  // Objetivos da saga como checklist (UX-3): um ato por linha, sempre à vista, mesmo com o mapa.
  const atos = no("ol", "saga-atos saga-checklist");
  atos.setAttribute("aria-label", "Atos da saga");
  saga.atos.forEach((ato) => {
    const item = no("li", "saga-ato");
    item.dataset.estado = ato.estado;
    const cabeca = no("div", "saga-ato-cabeca");
    cabeca.append(no("span", "saga-ato-numero", "Ato " + ato.numero));
    cabeca.append(no("strong", "saga-ato-titulo", ato.titulo));
    // Disponível na ordem, mas travado pelo rank: "Bloqueado", como o cartão (nunca "Disponível" + trava).
    const travadoPeloRank = ato.estado === "disponivel" && !atoJogavel(saga, ato) && !aventuraDoAto(ato);
    if (travadoPeloRank) item.dataset.estado = "bloqueado";
    const selo = travadoPeloRank ? "Bloqueado"
      : ({ concluido: "Concluído", disponivel: "Disponível", travado: "Travado", em_breve: "Em breve" }[ato.estado] || ato.estado);
    cabeca.append(no("span", "saga-ato-selo", selo));
    item.append(cabeca);
    // Só o ato jogável mostra o resumo aberto; o concluído guarda num "Resumo"; travado e em breve, só o título.
    if (ato.estado === "disponivel") item.append(no("p", "saga-ato-resumo", ato.resumo));
    else if (ato.estado === "concluido" && ato.resumo) {
      const resumo = no("details", "saga-ato-detalhe");
      resumo.append(no("summary", null, "Resumo"), no("p", "saga-ato-resumo", ato.resumo));
      item.append(resumo);
    }
    if (travadoPeloRank) {
      const faltam = ato.faltam && ato.faltam.length ? ato.faltam : saga.faltam;
      item.append(no("p", "muted saga-ato-trava", "Falta: " + ((faltam || []).join(", ") || "subir de rank na Guilda") + "."));
      const destravar = caminhoParaDestravar(faltam);
      if (destravar) {
        const botao = no("button", "saga-jogar", destravar.texto);
        botao.type = "button";
        botao.dataset.desbloquear = "";
        botao.addEventListener("click", destravar.aoClicar);
        item.append(botao);
      }
    } else if (ato.estado === "disponivel" && ato.roteiroId) {
      const emAndamento = (sagasLista || []).find((s) => s.roteiroId === ato.roteiroId && s.personagemId === cidadePersonagemId
        && (s.objetivoStatus || "ativa") !== "concluida" && !s.vazia);
      const botao = no("button", "saga-jogar", emAndamento ? "Continuar o ato" : "Jogar o Ato " + ato.numero);
      botao.type = "button";
      // Fase 1d: acima do nível do herói, o aviso vem antes de entrar (o motor manda o texto em avisoNivel).
      if (ato.nivelSugerido) item.append(no("p", "muted", ato.avisoNivel || "Nível sugerido: " + ato.nivelSugerido));
      botao.addEventListener("click", () => {
        const acao = emAndamento ? abrirSaga(emAndamento.id, { retomando: true }) : criarMissao(cidadePersonagemId, ato.roteiroId);
        acao.catch((error) => say(error.message));
      });
      const mesa = no("button", "saga-jogar saga-mesa botao-contorno", "Abrir mesa");
      mesa.type = "button";
      mesa.addEventListener("click", () => abrirMesa(ato.roteiroId, saga.titulo + ", Ato " + ato.numero));
      item.append(botao, mesa);
    }
    atos.append(item);
  });
  // Antes do mapa: o que fazer agora aparece primeiro.
  (card.querySelector(".saga-regra") || progresso).after(atos);
  if ((saga.relacoes || []).length || (saga.reputacao || []).length) {
    const vinculos = no("div", "saga-vinculos");
    (saga.relacoes || []).forEach((r) => vinculos.append(no("p", "saga-vinculo", r.nome + " · " + r.relacao)));
    (saga.reputacao || []).forEach((r) => vinculos.append(no("p", "saga-vinculo saga-grupo", r.grupo + " · " + r.estado)));
    card.append(vinculos);
  }
  if (saga.revelacoes.length || saga.eventosGlobais.length) {
    const sabido = no("details", "saga-sabido");
    sabido.append(no("summary", null, "O que se sabe até agora (" + (saga.revelacoes.length + saga.eventosGlobais.length) + ")"));
    const ul = no("ul");
    saga.revelacoes.forEach((r) => ul.append(no("li", null, r)));
    saga.eventosGlobais.forEach((e) => ul.append(no("li", "saga-evento", e)));
    saga.decisoes.forEach((d) => ul.append(no("li", "saga-decisao", d)));
    sabido.append(ul);
    card.append(sabido);
  }
  return card;
}

async function criarMissao(personagemId, roteiroId, dificuldade) {
  const body = { personagemId: personagemId };
  if (roteiroId) body.roteiroId = roteiroId;
  if (dificuldade) body.dificuldade = dificuldade;
  const saga = await api("/api/sagas", {
    method: "POST",
    body: JSON.stringify(body),
  });
  await carregarSagas();
  await abrirSaga(saga.id);
  if (!saga.mensagens || saga.mensagens.length === 0) {
    await envioDeAcao.enviar({ abertura: true });
  }
}

// Catálogo de missões do herói escolhido: com ?personagemId= o servidor diz rank, liberada e o que falta.
var missoesHeroi = null;
var missoesEscolhaPeloJogador = false; // o jogador tocou em "Jogar": a escolha dele vale até trocar de herói
async function carregarMissoes() {
  const heroi = cidadePersonagemId || "";
  if (missoesCatalogo && missoesHeroi === heroi) return missoesCatalogo;
  const data = await api("/api/missoes" + (heroi ? "?personagemId=" + encodeURIComponent(heroi) : ""));
  if (heroi !== (cidadePersonagemId || "")) return missoesCatalogo; // trocou de herói no meio do caminho
  if (missoesHeroi !== heroi) missoesEscolhaPeloJogador = false;
  missoesHeroi = heroi;
  missoesCatalogo = data.missoes || [];
  const select = document.querySelector("#prep-missao");
  const antes = select.value;
  select.replaceChildren();
  missoesCatalogo.forEach((missao) => {
    const option = document.createElement("option");
    option.value = missao.id;
    option.textContent = missao.titulo + " · " + missao.lugar;
    select.append(option);
  });
  if (missoesCatalogo.some((m) => m.id === antes)) select.value = antes;
  renderizarPreparacao();
  renderizarCatalogoMissoes();
  return missoesCatalogo;
}

// Aventura do herói escolhido numa missão: a em andamento (para "Continuar") e se já concluiu alguma.
// Uma aventura que só tem a abertura ("vazia", sem turno do jogador) também está em andamento: a abertura já foi
// narrada (custou uma chamada à IA). Antes ela não contava, e "Preparar e iniciar" criava outra aventura da mesma
// missão a cada clique (reteste do ajuste de 10/12). Agora o mesmo botão vira "Continuar missão".
function aventurasDaMissao(roteiroId) {
  const minhas = (sagasLista || []).filter((s) => s.roteiroId === roteiroId && s.personagemId === cidadePersonagemId);
  const naoVazias = minhas.filter((s) => !s.vazia);
  return {
    andamento: naoVazias.find((s) => (s.objetivoStatus || "ativa") !== "concluida")
      || minhas.find((s) => s.vazia && (s.objetivoStatus || "ativa") === "ativa") || null,
    concluida: naoVazias.some((s) => s.objetivoStatus === "concluida"),
  };
}

function resumoMissao(m) {
  const { andamento, concluida } = aventurasDaMissao(m.id);
  const progresso = missoesProgresso[m.id];
  let status = "disponivel";
  if (m.liberada === false) status = "bloqueada";
  else if (andamento || progresso) status = "andamento";
  else if (concluida) status = "concluida";
  const etapas = (m.objetivos || []).length;
  // Concluída: todas as etapas feitas (o progresso só lista as aventuras em andamento; antes ficava "Etapas 0/4").
  const feitas = status === "concluida" ? etapas : (m.objetivos || []).filter((o) => etapaFeita(m.id, o.id)).length;
  return { status, rank: m.rank || null, rankMinimo: m.rankMinimo || null, nivel: m.nivelSugerido || null,
    etapas, feitas, sagaId: (andamento && andamento.id) || (progresso && progresso.sagaId) || null };
}

// Recompensa base do cartão (primeira vez, antes dos freios de nível e repetição). Concluída: só os itens,
// que são certos; o XP pago de verdade dependeu do herói.
function textoRecompensa(m, soItens) {
  const r = m.recompensa || {};
  const itens = (r.itens || []).filter(Boolean);
  const partes = soItens ? itens : [r.xp ? r.xp + " XP" : "", r.runas ? r.runas + " Runas" : "", ...itens].filter(Boolean);
  return partes.join(" + ");
}

// Missões num carrossel (static/carrossel.js), da mais fraca para a mais forte; abre no primeiro
// disponível do rank do herói (ou na Prova da Guilda, quando o servidor a sugere).
var missaoCarrosselPos = {};
function renderizarCatalogoMissoes() {
  const host = document.querySelector("#prep-catalogo");
  const select = document.querySelector("#prep-missao");
  if (!host || !missoesCatalogo) return;
  if (!window.rpgCarrossel) return;
  const heroi = cidadePersonagemId || "";
  // Fase 4.1: a porta ativa (Missões ou Guilda) filtra o catálogo; Tudo mostra todas.
  const daPorta = missoesCatalogo.filter((m) => !["missoes", "guilda"].includes(aventurasPorta) || portaDaMissao(m) === aventurasPorta);
  const itens = rpgCarrossel.ordenar(daPorta.map((m, ordem) => ({ m, ordem, ...resumoMissao(m) })));
  const ficha = (fichasAtuais || []).find((f) => f.id === heroi);
  const rankHeroi = ficha && ficha.ficha && ficha.ficha.guilda ? ficha.ficha.guilda.rank : null;
  const sugerida = itens.findIndex((x) => x.m.sugerida && x.status === "disponivel");
  const salvo = itens.findIndex((x) => x.m.id === missaoCarrosselPos[heroi]);
  const inicio = salvo >= 0 ? salvo : sugerida >= 0 ? sugerida : rpgCarrossel.indiceInicial(itens, rankHeroi);
  // A preparação embaixo segue sempre o cartão à vista (D1): objetivo, lugar e mapa são os dele.
  if (itens[inicio] && select.value !== itens[inicio].m.id) {
    select.value = itens[inicio].m.id;
    renderizarPreparacao();
  }
  let carrosselHost = host.querySelector(".missao-carrossel");
  let detalhe = host.querySelector("#missao-detalhe");
  if (!carrosselHost) {
    carrosselHost = no("div", "missao-carrossel");
    detalhe = no("div", "missao-detalhe");
    detalhe.id = "missao-detalhe";
    detalhe.hidden = true;
    host.replaceChildren(carrosselHost, detalhe);
  }
  let aberto = null;
  const mostrarDetalhe = (i) => {
    aberto = i;
    detalhe.hidden = i == null;
    host.querySelectorAll(".carta-detalhes").forEach((b) => b.setAttribute("aria-expanded", "false"));
    if (i == null) { detalhe.replaceChildren(); return; }
    detalhe.replaceChildren(detalheMissao(itens[i]));
    const botao = itens[i].elemento.querySelector(".carta-detalhes");
    if (botao) botao.setAttribute("aria-expanded", "true");
  };
  itens.forEach((item, i) => {
    item.titulo = item.m.titulo;
    item.elemento = cartaCarrosselMissao(item, select.value === item.m.id, () => {
      if (aberto === i) { mostrarDetalhe(null); return; }
      mostrarDetalhe(i);
      detalhe.scrollIntoView({ block: "start", behavior: "smooth" });
    });
  });
  rpgCarrossel.montar(carrosselHost, {
    rotulo: "Missões",
    itens,
    inicio,
    aoMudar: (i) => {
      missaoCarrosselPos[heroi] = itens[i].m.id;
      if (select.value !== itens[i].m.id) {
        select.value = itens[i].m.id;
        renderizarPreparacao();
      }
      if (aberto != null) mostrarDetalhe(i);
      aplicarFiltroMissoes(host);
    },
  });
  missaoCarrosselPos[heroi] = itens[inicio] ? itens[inicio].m.id : null;
  detalhe.hidden = true;
  detalhe.replaceChildren();
  filtroDasMissoes(host, carrosselHost, itens, heroi, rankHeroi);
  // Um aviso só por tela (reteste do ajuste de 10/12). Fase 4.1: em Aventuras não há a faixa da Guilda acima (ela fica
  // no herói), então o aviso das missões leva o próprio "Ir à Prova".
  avisoDaProva(host, itens.filter((x) => x.status === "bloqueada" && (x.m.faltam || []).includes(FALTA_PROVA)).length, ["missão", "missões"],
    () => irAGuilda().catch((error) => say(error.message)));
  atualizarPortas();
}

// Missão no computador (reteste de 10/12): a grade com 31 cartões virava um paredão de 7 telas. Na grade
// (a partir de 64rem), chips de rank (Todas, E, D, C, B, A, S) filtram os cartões, abrindo no rank do herói (E sem
// rank), mostram uma linha por vez ("Ver mais N"), e as bloqueadas ficam num grupo só, recolhido ("Ver N bloqueadas").
// O cartão escolhido nunca some. No
// celular é o carrossel de sempre, com todos os cartões (o CSS só esconde na grade).
var missaoFiltro = {};
function filtroDasMissoes(host, carrosselHost, itens, heroi, rankHeroi) {
  const RANKS = ["E", "D", "C", "B", "A", "S"];
  // Fase 2, item 12: rank normalizado ("rank d", "D") antes de comparar.
  itens.forEach((x) => { x.m.rank = String(x.m.rank || "E").toUpperCase().replace(/^RANK\s*/, "").trim() || "E"; });
  const estado = missaoFiltro[heroi] || (missaoFiltro[heroi] = { rank: RANKS.includes(rankHeroi) ? rankHeroi : "E", verBloqueadas: false, verTodas: false });
  const presentes = RANKS.filter((r) => itens.some((x) => (x.m.rank || "E") === r && x.status !== "bloqueada"));
  if (estado.rank && !presentes.includes(estado.rank)) estado.rank = presentes[0] || null;
  itens.forEach((x) => {
    const faixa = x.elemento.closest(".carrossel-item");
    if (!faixa) return;
    faixa.dataset.rank = x.m.rank || "E";
    if (x.status === "bloqueada") faixa.dataset.bloqueada = ""; else delete faixa.dataset.bloqueada;
  });
  let barra = host.querySelector(":scope > .missao-filtro");
  if (!barra) {
    barra = no("div", "missao-filtro segmentado");
    barra.setAttribute("role", "group");
    barra.setAttribute("aria-label", "Filtrar missões por rank");
    host.insertBefore(barra, carrosselHost);
  }
  barra.replaceChildren(...[null, ...presentes].map((r) => {
    const b = no("button", "segmentado-opcao", r ? "Rank " + r : "Todas");
    b.type = "button";
    b.dataset.rank = r || "";
    const n = itens.filter((x) => x.status !== "bloqueada" && (!r || (x.m.rank || "E") === r)).length;
    b.append(no("span", "segmentado-conta", String(n)));
    b.setAttribute("aria-pressed", String((estado.rank || "") === (r || "")));
    b.addEventListener("click", () => { estado.rank = r; estado.verTodas = false; filtroDasMissoes(host, carrosselHost, itens, heroi, rankHeroi); });
    return b;
  }));
  const bloqueadas = itens.filter((x) => x.status === "bloqueada").length;
  let grupo = host.querySelector(":scope > .missao-bloqueadas");
  if (!grupo) {
    grupo = no("div", "missao-bloqueadas");
    const mais = no("button", "missao-mais botao-contorno");
    const blq = no("button", "missao-ver-bloqueadas botao-contorno");
    mais.type = blq.type = "button";
    grupo.append(mais, blq);
    carrosselHost.after(grupo);
    const alternar = (chave) => () => {
      const e = missaoFiltro[host.dataset.heroiFiltro];
      if (!e) return;
      e[chave] = !e[chave];
      aplicarFiltroMissoes(host);
    };
    mais.addEventListener("click", alternar("verTodas"));
    blq.addEventListener("click", alternar("verBloqueadas"));
  }
  grupo.dataset.quantas = String(bloqueadas);
  host.dataset.heroiFiltro = heroi;
  // A largura muda (aba aberta, janela, lista de heróis ao lado): refaz a linha quando muda o número de colunas.
  if (!host.dataset.observado && window.ResizeObserver) {
    host.dataset.observado = "";
    new ResizeObserver(() => {
      const t = host.querySelector(".carrossel[data-grade] .carrossel-trilho");
      const c = t ? String(getComputedStyle(t).gridTemplateColumns.split(" ").filter(Boolean).length) : "";
      if (c !== host.dataset.colunas) { host.dataset.colunas = c; aplicarFiltroMissoes(host); }
    }).observe(host);
  }
  aplicarFiltroMissoes(host);
}
// Uma linha da grade por vez (o número de colunas vem da própria grade); "Ver mais N" abre o resto do filtro.
function aplicarFiltroMissoes(host) {
  const estado = missaoFiltro[host.dataset.heroiFiltro];
  if (!estado) return;
  const trilho = host.querySelector(".carrossel[data-grade] .carrossel-trilho");
  const colunas = trilho ? Math.max(1, getComputedStyle(trilho).gridTemplateColumns.split(" ").filter(Boolean).length) : Infinity;
  const faixas = [...host.querySelectorAll(".carrossel-item")];
  // Fase 2, item 12: o filtro de rank vale também para o cartão escolhido (antes ele furava o filtro de outro rank).
  const noFiltro = faixas.filter((f) => !(estado.rank && f.dataset.rank !== estado.rank)
    && (f.dataset.atual != null || !(f.dataset.bloqueada != null && !estado.verBloqueadas)));
  // O escolhido vem sempre na primeira linha.
  const atual = noFiltro.find((f) => f.dataset.atual != null);
  const ordem = atual ? [atual, ...noFiltro.filter((f) => f !== atual)] : noFiltro;
  const visiveis = new Set(estado.verTodas ? ordem : ordem.slice(0, colunas));
  faixas.forEach((f) => { if (visiveis.has(f)) delete f.dataset.filtrado; else f.dataset.filtrado = ""; });
  const grupo = host.querySelector(":scope > .missao-bloqueadas");
  if (grupo) {
    const n = Number(grupo.dataset.quantas || 0);
    const sobra = ordem.length - Math.min(ordem.length, colunas);
    const mais = grupo.querySelector(".missao-mais");
    mais.hidden = sobra <= 0;
    mais.textContent = estado.verTodas ? "Mostrar só uma linha" : "Ver mais " + sobra;
    mais.setAttribute("aria-expanded", String(!!estado.verTodas));
    const blq = grupo.querySelector(".missao-ver-bloqueadas");
    blq.hidden = !n;
    blq.textContent = estado.verBloqueadas ? "Esconder as bloqueadas" : "Ver " + n + " bloqueada" + (n === 1 ? "" : "s");
    blq.setAttribute("aria-expanded", String(!!estado.verBloqueadas));
    grupo.hidden = mais.hidden && blq.hidden;
  }
}

// Aviso único do bloqueio pela Prova (UX5-02, R3): uma linha no topo da lista em vez de um "Ir à Prova"
// em cada cartão bloqueado. Some quando nada espera pela Prova.
// Sem irAProva (aba Missão do herói): a tela já tem o botão da Prova na faixa da Guilda, então o aviso só remete a
// ele, sem botão (reteste do ajuste de 10/12: um aviso por tela).
function avisoDaProva(host, quantas, nome, irAProva) {
  let aviso = host.parentElement && host.parentElement.querySelector(":scope > .aviso-prova[data-de='" + host.id + "']");
  if (!quantas) { if (aviso) aviso.remove(); return; }
  if (!aviso) {
    aviso = no("div", "aviso-prova");
    aviso.dataset.de = host.id;
    aviso.append(no("p", "aviso-prova-texto"));
    host.before(aviso);
  }
  const plural = quantas === 1 ? nome[0] : nome[1];
  let botao = aviso.querySelector("button");
  aviso.dataset.semBotao = irAProva ? "" : "true";
  if (!irAProva) {
    if (botao) botao.remove();
    aviso.querySelector("p").textContent = quantas + " " + plural + " com cadeado " + (quantas === 1 ? "abre" : "abrem")
      + " com a Prova da Guilda (botão acima).";
    return;
  }
  if (!botao) {
    botao = no("button", "botao-contorno aviso-prova-ir", "Ir à Prova");
    botao.type = "button";
    aviso.append(botao);
  }
  aviso.querySelector("p").textContent = "Faça a Prova da Guilda para liberar " + quantas + " " + plural + ".";
  botao.onclick = irAProva;
}

window.rpgAvisoDaProva = avisoDaProva;

function cartaCarrosselMissao(item, escolhida, abrirDetalhes) {
  const { m, status } = item;
  const recompensa = textoRecompensa(m, status === "concluida");
  // UX5-02 (R3): o cartão só seleciona (fica no centro, com a borda dourada). A ação é uma só, o CTA fixo
  // embaixo ("Preparar e iniciar" ou "Continuar missão"), e o bloqueado diz o rank sem botão: o caminho
  // até a Prova fica num aviso único no topo da lista.
  const acao = null;
  let linha = recompensa ? "Recompensa: " + recompensa : "";
  if (status === "concluida" && recompensa) linha = "Você ganhou: " + recompensa;
  // Chance de achado épico (app/achado_epico.py), com o texto pronto do servidor.
  linha = [linha, (m.recompensa || {}).epicoTexto].filter(Boolean).join(" · ");
  const carta = cartaCarrossel({
    titulo: m.titulo,
    antes: [m.lugar, m.sugerida ? "sugerida pela Guilda" : "", m.contrato ? "contrato da Guilda" : "",
      m.rotina ? "rotina do dia (" + (m.rotinaRestantesHoje != null ? m.rotinaRestantesHoje : 0) + " de 3 ainda pagam hoje)" : ""]
      .filter(Boolean).join(" · "),
    banner: m.banner,
    status,
    rank: item.rank,
    rankMinimo: item.rankMinimo,
    faltam: m.faltam,
    numeros: [
      item.nivel ? "Nível " + item.nivel : "",
      item.etapas ? "Etapas " + item.feitas + "/" + item.etapas : "",
    ],
    linha,
    acao,
    detalhes: abrirDetalhes,
    detalhesId: "missao-detalhe",
  });
  // A preparação segue o cartão à vista: o selo de "escolhida" repetia isso (D1, regra 7).
  if (escolhida && status !== "bloqueada") carta.dataset.escolhida = "";
  return carta;
}

// Detalhes embaixo do carrossel: objetivo, duração e as etapas como checklist (a mesma lista de antes:
// etapa a cumprir com caixa vazia e o objetivo; cumprida com ✓, riscada e o marco no passado).
function detalheMissao(item) {
  const { m } = item;
  const card = no("article", "saga-cartao missao-detalhe-cartao");
  card.append(no("h3", "saga-titulo", m.titulo));
  if (m.objetivo) card.append(no("p", "saga-premissa", m.objetivo));
  if (m.duracao) card.append(no("p", "muted", "Duração: " + m.duracao + "."));
  const recompensa = textoRecompensa(m, false);
  if (recompensa) card.append(no("p", "muted", "Recompensa da primeira vez: " + recompensa + "."));
  const atos = (m.objetivos || []).map((o, i) => {
    const feito = etapaFeita(m.id, o.id);
    return { rotulo: "Etapa " + (i + 1), titulo: feito ? o.titulo : (o.objetivo || "A cumprir: " + o.titulo), caixa: feito ? "feita" : "vazia" };
  });
  const lista = no("ol", "hist-atos missao-etapas");
  lista.setAttribute("aria-label", "Etapas da missão");
  atos.forEach((a) => {
    const li = no("li", "hist-ato saga-ato");
    if (a.caixa === "feita") li.dataset.feito = "";
    const texto = no("div", "hist-ato-texto");
    const cabeca = no("p", "hist-ato-cabeca");
    const caixa = no("span", "hist-ato-caixa");
    caixa.dataset.caixa = a.caixa;
    caixa.setAttribute("role", "img");
    caixa.setAttribute("aria-label", a.caixa === "feita" ? "cumprida" : "a cumprir");
    cabeca.append(caixa, no("span", "hist-ato-rotulo", a.rotulo + " "), no("strong", null, a.titulo));
    texto.append(cabeca);
    li.append(texto);
    lista.append(li);
  });
  card.append(lista);
  return card;
}

// Progresso das missões com aventura em andamento do herói escolhido (etapas feitas e mapa com contador).
var missoesProgresso = {}; // var: o carrossel de missões pode pedir antes desta linha
function etapaFeita(roteiroId, marco) {
  const p = missoesProgresso[roteiroId];
  return Boolean(p && (p.feitos || []).includes(marco));
}
async function carregarProgressoMissoes() {
  const heroi = cidadePersonagemId;
  const data = heroi ? await api("/api/missoes/progresso?personagemId=" + encodeURIComponent(heroi)) : { missoes: {} };
  if (heroi !== cidadePersonagemId) return; // trocou de herói no meio do caminho
  missoesProgresso = data.missoes || {};
  renderizarPreparacao();
  if (missoesCatalogo && missoesHeroi !== (cidadePersonagemId || "")) carregarMissoes().catch(() => {});
  else renderizarCatalogoMissoes();
}

async function carregarCidade() {
  carregarProgressoMissoes().catch(() => {});
  if (!cidadePersonagemId) {
    cidadeData = null;
    renderizarCidade();
    renderizarTecnicas(null);
    return;
  }
  cidadeData = await api("/api/personagens/" + cidadePersonagemId + "/cidade");
  renderizarCidade();
  carregarTecnicas().catch(falhaTecnicas);
}

// ---------------------------------------------------------------- técnicas e deck (F3)
let tecnicasData = null;
const ESTADOS_TECNICA = { preparada: "Preparada no deck", aprendida: "Aprendida", descoberta: "Descoberta", bloqueada: "Trilha da Via" };

// A carga das técnicas falhou: o hub diz o motivo em português e oferece "Tentar de novo".
function falhaTecnicas(erro) {
  const host = document.querySelector("#tecnicas-hub");
  if (!host) return;
  if (!window.rpgTecnicas) { host.textContent = (erro && erro.message) || "Não deu para abrir as técnicas agora. Tente de novo."; return; }
  rpgTecnicas.renderizar(host, null, { erro, recarregar: () => carregarTecnicas().catch(falhaTecnicas) });
}

// O tecnicas.js só baixa quando o hub de técnicas abre (plano de 14/12, Fase B: a primeira tela não o usa).
let tecnicasJsCarregando = null;
function carregarTecnicasJs() {
  tecnicasJsCarregando = tecnicasJsCarregando || new Promise((pronto, falhou) => {
    const script = document.createElement("script");
    script.src = "/static/tecnicas.js?v=7";
    script.onload = pronto;
    script.onerror = () => { tecnicasJsCarregando = null; script.remove(); falhou(new Error("Não deu para abrir as técnicas agora. Tente de novo.")); };
    document.head.append(script);
  });
  return tecnicasJsCarregando;
}

async function carregarTecnicas() {
  if (!cidadePersonagemId) return;
  const [data] = await Promise.all([api("/api/personagens/" + cidadePersonagemId + "/tecnicas"), carregarTecnicasJs()]);
  tecnicasData = data;
  renderizarTecnicas(tecnicasData);
}

// Hub de Técnicas (static/tecnicas.js, docs/ux/hub-tecnicas.md): mão, trilha, cartas, detalhe e mestres.
// Fontes de Poder, Habilidades e a trilha do arquétipo moram na aba Mestres e na Trilha do hub.
function controleVoto(data, tecnica) {
  if (!data.votos || tecnica.estado !== "preparada") return null;
  const rotulo = document.createElement("label");
  rotulo.className = "tecnica-voto";
  rotulo.textContent = "Voto ";
  const escolha = document.createElement("select");
  const nenhum = document.createElement("option");
  nenhum.value = "";
  nenhum.textContent = "sem voto";
  escolha.append(nenhum);
  data.restricoesVoto.forEach((r) => {
    const opcao = document.createElement("option");
    opcao.value = r.id;
    opcao.textContent = r.nome;
    escolha.append(opcao);
  });
  escolha.value = data.votos[tecnica.id] || "";
  escolha.addEventListener("change", () => acaoTecnica("/tecnicas/voto", { tecnica: tecnica.id, restricao: escolha.value }));
  rotulo.append(escolha);
  return rotulo;
}

function renderizarTecnicas(data) {
  const host = document.querySelector("#tecnicas-hub");
  if (!host || !window.rpgTecnicas) return;
  const ficha = fichasAtuais.find((item) => item.id === cidadePersonagemId);
  const identidade = (ficha && ficha.detalhamento && ficha.detalhamento.identidade) || {};
  rpgTecnicas.renderizar(host, data, {
    runas: cidadeData && typeof cidadeData.runas === "number" ? cidadeData.runas : null,
    // Cabeçalho do celular: quem é o herói, o PE máximo e o caminho de volta.
    heroi: ficha ? {
      nome: ficha.rotulo || ficha.nome,
      classe: identidade.classe || ficha.arquetipo || "",
      peMax: ficha.peMax || 0,
      retrato: window.rpgRetrato ? (figura) => rpgRetrato.mostrar(figura, (ficha.ficha || {}).retrato || null, {
        nome: ficha.rotulo || ficha.nome, nivel: ficha.nivel || 1, racaId: ficha.racaId, racaNome: identidade.raca || "",
        corpo: ficha.corpo || "", classeId: ficha.classeId, classeNome: identidade.classe || ficha.arquetipo,
      }) : null,
    } : null,
    voltar: () => {
      ativarAba(abaAntesDasTecnicas);
      const hub = document.querySelector("#hub");
      if (hub && hub.scrollIntoView) hub.scrollIntoView({ block: "start" });
      const aba = document.getElementById(abaAntesDasTecnicas);
      if (aba) aba.focus({ preventScroll: true });
    },
    // Deck salva sozinho a cada toque. Erro sobe (o hub desfaz a troca e avisa).
    deck: async (ids) => {
      const resposta = await api("/api/personagens/" + cidadePersonagemId + "/deck", { method: "POST", body: JSON.stringify({ tecnicas: ids }) });
      tecnicasData = resposta.tecnicas;
      renderizarTecnicas(tecnicasData);
      return resposta;
    },
    aprender: (id) => acaoTecnica("/tecnicas/aprender", { tecnica: id }),
    kit: () => acaoTecnica("/kit-poderes", {}),
    treinar: async (instrutor, aula, nome) => {
      const ok = window.rpgConfirmar
        ? await rpgConfirmar({ titulo: "Treinar " + aula.nome + "?", texto: nome + " cobra " + aula.preco + " Runas pela aula.", confirmar: "Treinar · " + aula.preco, cancelar: "Agora não" })
        : true;
      if (!ok) return;
      await acaoTecnica("/instrutor", { instrutor, poder: aula.id, chave: "aula-" + instrutor + "-" + aula.id + "-" + Date.now() });
    },
    controleVoto: (tecnica) => controleVoto(data, tecnica),
    avisar: (texto, tipo) => avisarItem(texto, tipo),
  });
}

async function acaoTecnica(caminho, corpo) {
  if (!cidadePersonagemId) return;
  try {
    const data = await api("/api/personagens/" + cidadePersonagemId + caminho, { method: "POST", body: JSON.stringify(corpo) });
    tecnicasData = data.tecnicas;
    renderizarTecnicas(tecnicasData);
    if (caminho.endsWith("/estudar") || caminho.endsWith("/instrutor") || caminho.endsWith("/kit-poderes")) await carregarCidade();
    avisarItem((data.linhas || []).join(" "));
  } catch (error) {
    avisarItem(window.rpgTecnicas ? rpgTecnicas.mensagemErro(error) : error.message, "erro");
  }
}

// Selo de raridade: sempre com o nome escrito (a moldura só reforça, nunca é a única pista).
function seloRaridade(raridadeId, raridadeNome, categoriaNome) {
  // O mesmo selo do inventário (um desenho só).
  return rpgInventario.pecas.seloRaridade({ raridade: raridadeId, raridadeNome }, categoriaNome);
}

// Selo "Novo" da mochila. Quando a aba Mochila mostra um item novo, o servidor já o esquece (recarregar
// não traz o selo de volta), mas nesta visita ele continua na tela até a pessoa abrir o item ou sair
// da aba Mochila (outra aba do herói, outro herói ou outra tela).
const novosNaTela = { personagem: "", chaves: new Set() };
function marcarMochilaVista() {
  const aba = document.querySelector("#hub-tab-mochila");
  const novos = cidadeData ? (cidadeData.mochila || []).filter((linha) => linha.novo) : [];
  if (!novos.length || !cidadePersonagemId || !aba || aba.getAttribute("aria-selected") !== "true") return;
  if (novosNaTela.personagem !== cidadePersonagemId) {
    novosNaTela.personagem = cidadePersonagemId;
    novosNaTela.chaves.clear();
  }
  novos.forEach((linha) => novosNaTela.chaves.add(linha.chave));
  // Visto: a cópia local também esquece (voltar à aba depois não traz o selo de novo).
  [cidadeData.mochila, cidadeData.detalhamento && cidadeData.detalhamento.inventario && cidadeData.detalhamento.inventario.mochila]
    .forEach((lista) => (lista || []).forEach((linha) => { linha.novo = false; }));
  api("/api/personagens/" + cidadePersonagemId + "/mochila/vista", { method: "POST", body: "{}" }).catch(() => {});
}
function esquecerNovosDaTela() {
  novosNaTela.chaves.clear();
  document.querySelectorAll("#cidade-inventario .inv-novo").forEach((selo) => selo.remove());
}
function comSeloNovo(inventario) {
  const novo = (linha) => novosNaTela.personagem === cidadePersonagemId && novosNaTela.chaves.has(linha.chave);
  inventarioNaTela = Object.assign({}, inventario, {
    mochila: (inventario.mochila || []).map((linha) => Object.assign({}, linha, { novo: novo(linha) })),
  });
  return inventarioNaTela;
}
document.querySelector("#hub-tab-mochila").addEventListener("click", () => setTimeout(() => {
  if (cidadeData && (cidadeData.mochila || []).some((linha) => linha.novo)) renderizarCidade();
}));
["#hub-tab-tecnicas"].forEach((aba) => {
  document.querySelector(aba).addEventListener("click", esquecerNovosDaTela);
});
// Abrir o item tira o selo dele. Na captura, antes de o inventário redesenhar a grade com a seleção.
let inventarioNaTela = null;
document.querySelector("#cidade-inventario").addEventListener("click", (evento) => {
  const celula = evento.target.closest(".inv-celula[data-chave]");
  if (!celula) return;
  const nome = celula.dataset.chave.replace(/#\d+$/, "");
  ((inventarioNaTela && inventarioNaTela.mochila) || []).forEach((linha) => {
    if (linha.nome !== nome || !linha.novo) return;
    linha.novo = false;
    novosNaTela.chaves.delete(linha.chave);
  });
  const selo = celula.querySelector(".inv-novo");
  if (selo) selo.remove();
}, true);

function renderizarCidade() {
  const data = cidadeData;
  atualizarHudMoedas();
  if (lojaDialog.open) renderizarLojaRunas();
  // Inventário: o mesmo componente da missão, com as ações da cidade (rotas do motor).
  if (window.rpgInventario && data && data.detalhamento && data.detalhamento.inventario) {
    marcarMochilaVista();
    rpgInventario.renderizar(document.querySelector("#cidade-inventario"), {
      inventario: comSeloNovo(data.detalhamento.inventario),
      acoes: {
        equipar: (nome) => alterarEquipamentoCidade("equipar", { nome }),
        desequipar: (slot) => alterarEquipamentoCidade("desequipar", { slot }),
        estudar: (nome) => acaoTecnica("/tecnicas/estudar", { item: nome }),
        guardar: data.casa ? (nome) => acaoCidade("/bau", { acao: "guardar", item: nome }) : null,
        descartar: (nome) => acaoCidade("/descartar", { item: nome }),
        usar: (nome) => acaoCidade("/usar", { item: nome }),
        usarSoCura: true,
      },
    });
  } else {
    document.querySelector("#cidade-inventario").replaceChildren();
  }

  const bau = document.querySelector("#cidade-bau");
  bau.replaceChildren();
  ((data && data.bau) || []).forEach((linha) => {
    bau.append(linhaMochila(linha, [botaoMochila("Retirar", "", () => acaoCidade("/bau", { acao: "retirar", item: linha.nome }))]));
  });
  const temCasa = Boolean(data && data.casa);
  document.querySelector("#cidade-bau-vazio").hidden = !temCasa || bau.childElementCount > 0;
  document.querySelector("#cidade-sem-casa").hidden = temCasa || !data;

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
  desenharTrilhaXp(document.querySelector("#prep-xp"), detail ? progress : null);
  const techniques = ((poderes.tecnicas && poderes.tecnicas.itens) || []);
  document.querySelector("#prep-tecnicas").textContent = techniques.length
    ? "Técnicas: " + techniques.map((technique) => technique.nome).join(", ")
    : "";
  const missao = missoesCatalogo && missoesCatalogo.find(
    (item) => item.id === document.querySelector("#prep-missao").value
  );
  // Cada missão com o próprio objetivo (D1). Bloqueada: o motivo vem junto e "Preparar e iniciar" desliga.
  const bloqueada = Boolean(missao && missao.liberada === false);
  document.querySelector("#prep-objetivo").textContent = missao
    ? "Objetivo: " + missao.objetivo + " · " + missao.lugar
      + (missao.nivelSugerido ? " · nível sugerido " + missao.nivelSugerido : "")
      + (bloqueada ? ". Bloqueada: falta " + ((missao.faltam || []).join(", ") || "subir de rank na Guilda") + "." : "")
    : "";
  const iniciar = document.querySelector("#prep-iniciar");
  iniciar.disabled = !cidadePersonagemId || bloqueada;
  const mesa = document.querySelector("#prep-mesa");
  mesa.hidden = !missao || missao.lugares < 2; // a Prova da Guilda é de um herói só
  mesa.disabled = iniciar.disabled;
  mesa.onclick = () => abrirMesa(missao.id, missao.titulo);
  // CTA único (UX5-02, R3): com a missão em andamento, o mesmo botão continua a aventura.
  const emAndamento = missao && !bloqueada ? resumoMissao(missao) : null;
  if (iniciar.dataset.ocupado !== "true") {
    iniciar.dataset.sagaId = emAndamento && emAndamento.status === "andamento" && emAndamento.sagaId ? emAndamento.sagaId : "";
    iniciar.textContent = iniciar.dataset.sagaId ? "Continuar missão" : "Preparar e iniciar";
    travarSemTurnos(iniciar);
  }
  // Miniatura somente leitura: onde fica cada objetivo da missão escolhida.
  const prevMapa = document.querySelector("#prep-mapa");
  if (window.rpgMapa && prevMapa) {
    let abrirPrev = document.querySelector("#prep-mapa-tela");
    // Aventura em andamento: o mapa com os marcos já cumpridos (o contador sai de 0).
    const andamento = missao && missoesProgresso[missao.id];
    const mapa = (andamento && andamento.mapa) || (missao && missao.mapa);
    if (mapa) {
      rpgMapa.montar({ alvo: prevMapa, dados: mapa, somenteLeitura: true, reduzirMovimento: true });
      // Como na aba Saga: a prévia é pequena, a carta inteira abre em tela cheia.
      if (!abrirPrev) {
        abrirPrev = document.createElement("button");
        abrirPrev.type = "button";
        abrirPrev.id = "prep-mapa-tela";
        abrirPrev.className = "botao-contorno mp-abrir";
        prevMapa.after(abrirPrev);
      }
      const celular = window.matchMedia && matchMedia("(max-width: 40rem)").matches;
      abrirPrev.textContent = celular ? "Abrir mapa" : "Ver em tela cheia";
      abrirPrev.hidden = false;
      abrirPrev.onclick = () => rpgMapa.abrir({
        dados: mapa, reduzirMovimento: window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches,
      });
    } else {
      rpgMapa.destruir(prevMapa);
      if (abrirPrev) abrirPrev.hidden = true;
    }
  }
}

// Linha de item (cidade e missão): nome ×quantidade, selo de raridade e ações.
// Conjuntos: peças vestidas e quais bônus estão ativos (o motor recalcula a cada troca).
function linhaMochila(linha, acoes, notas) {
  const li = document.createElement("li");
  li.className = "linha-item";
  const nome = document.createElement("span");
  nome.className = "item-nome";
  nome.textContent = linha.nome + (linha.quantidade > 1 ? " ×" + linha.quantidade : "");
  const info = document.createElement("span");
  info.className = "item-info";
  info.append(seloRaridade(linha.raridade, linha.raridadeNome, linha.categoriaNome));
  const botoes = document.createElement("span");
  botoes.className = "item-acoes";
  acoes.forEach((botao) => botoes.append(botao));
  li.append(nome, info, botoes);
  (notas || []).forEach((nota) => {
    const p = document.createElement("span");
    p.className = "item-nota" + (nota.aviso ? " item-aviso" : "");
    p.textContent = nota.texto || nota;
    li.append(p);
  });
  return li;
}

function botaoMochila(rotulo, titulo, acao, tipo) {
  const botao = document.createElement("button");
  botao.type = "button";
  botao.className = tipo === "perigo" ? "link item-perigo" : "botao-secundario";
  botao.textContent = rotulo;
  if (titulo) botao.title = titulo;
  botao.addEventListener("click", acao);
  return botao;
}

async function acaoCidade(caminho, corpo) {
  if (!cidadePersonagemId) return;
  try {
    const chave = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
    const data = await api("/api/personagens/" + cidadePersonagemId + caminho, {
      method: "POST",
      body: JSON.stringify(Object.assign({ chave }, corpo)),
    });
    cidadeData = data.cidade;
    renderizarCidade();
    avisarItem((data.linhas || []).join(" "), data.ok === false ? "erro" : "ok");
  } catch (error) {
    // Em missão: a poção se usa lá; o aviso leva de volta para a aventura em andamento.
    const sagaId = error.data && error.data.codigo === "em_missao" && error.data.sagaId;
    avisarItem(error.message, "erro", sagaId
      ? { texto: "Voltar à missão", aoClicar: () => abrirSaga(sagaId).catch((e) => say(e.message)) }
      : undefined);
  }
}

async function pedirReavaliacao() {
  if (!cidadePersonagemId) return;
  const botao = document.querySelector("#hub-reavaliar");
  botao.disabled = true;
  try {
    const data = await api("/api/personagens/" + cidadePersonagemId + "/guilda/reavaliar", { method: "POST", body: "{}" });
    avisarItem((data.linhas || []).join(" "), data.mudou ? "ok" : "erro");
    await carregarCidade();
  } catch (erro) {
    avisarItem(erro.message, "erro");
  } finally {
    botao.disabled = false;
  }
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
  avisarItem((data.linhas || []).join(" "), data.ok === false ? "erro" : "ok");
  rpgCelebrar("Comprado", rpgInventario.pecas.rotulo(item.nome || ""), "compra");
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
    avisarItem((data.linhas || []).join(" "), data.ok === false ? "erro" : "ok");
  } catch (error) {
    avisarItem(error.message, "erro");
  }
}

document.querySelector("#prep-missao").addEventListener("change", renderizarPreparacao);
// " Restam 37 de 40 turnos com narrador hoje." / " Resta 1 de 10 turno hoje." Só com limite (o que acaba primeiro,
// static/cota.js); sem limite não mostra número. É só texto: quem decide se a missão começa é o servidor.
function restamTurnosHoje() {
  return window.rpgCota.textoConfirmacao(cotaTurnosHoje);
}

document.querySelector("#prep-iniciar").addEventListener("click", async (evento) => {
  // Um clique basta (Fase 0, item 14): o botão mostra que está preparando e não aceita um segundo clique.
  const botao = evento.currentTarget;
  if (botao.dataset.ocupado === "true") return;
  if (botao.dataset.sagaId) {
    abrirSaga(botao.dataset.sagaId, { retomando: true }).catch((error) => say(error.message));
    return;
  }
  const roteiroId = document.querySelector("#prep-missao").value;
  if (!(await conferirDeck(cidadePersonagemId))) return;
  // Reteste do staging e53992b (04, item 3): sem aventura desta missão, "Preparar e iniciar" sempre confirma antes de
  // narrar a abertura, que gasta 1 turno com IA. "Continuar missão" (acima) não pergunta.
  // Sem turnos restantes a abertura seria barrada pelo servidor: avisa em vez de deixar começar.
  if (window.rpgCota.esgotado(cotaTurnosHoje)) {
    await rpgConfirmar({ titulo: "Turnos de hoje acabaram", texto: window.rpgCota.textoEsgotado(cotaTurnosHoje),
      confirmar: "Entendi", soAviso: true });
    return;
  }
  const ok = await rpgConfirmar({
    titulo: "Começar agora?",
    texto: "Isso gasta 1 turno com IA: o mestre narra a abertura da missão." + restamTurnosHoje(),
    confirmar: "Começar a missão",
    cancelar: "Agora não",
  });
  if (!ok) return;
  const dificuldade = (document.querySelector("input[name=prep-dificuldade]:checked") || {}).value || "normal";
  const rotulo = botao.textContent;
  botao.dataset.ocupado = "true";
  botao.setAttribute("aria-busy", "true");
  botao.textContent = "Preparando a missão…";
  try {
    await criarMissao(cidadePersonagemId, roteiroId, dificuldade);
  } catch (error) {
    say(error.message);
  } finally {
    botao.dataset.ocupado = "false";
    botao.removeAttribute("aria-busy");
    botao.textContent = rotulo;
  }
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

document.querySelector("#abrir-ficha").addEventListener("click", async () => {
  if (!(await haVagaParaCriar())) return;
  prepararCatalogo().then(() => {
    referenciaFicha = null;
    document.querySelector("#ficha-referencia-query").value = "";
    document.querySelector("#ficha-referencia-resultados").replaceChildren();
    document.querySelector("#ficha-referencia-selecionada").hidden = true;
    retratoEscolha = null;
    kitTrocas = {};
    itemInicialEscolha = "";
    nomeGerado = "";
    document.querySelector("#nome-sugestao").hidden = true;
    atualizarRetratoCriacao();
    atualizarContadoresHistoria();
    renderizarArquetiposRapidos();
    renderizarClasseRapida();
    document.querySelector("#criacao-rapida-erro").hidden = true;
    document.querySelector("#resumo-detalhes").open = window.matchMedia("(min-width: 60rem)").matches;
    fichaDialog.showModal();
    irPara(1, false);
    // No celular, não abre o teclado sozinho por cima do cartão de herói.
    if (window.matchMedia("(min-width: 48rem)").matches) document.querySelector("#nome").focus();
  }).catch((error) => say(error.message));
});
document.querySelector("#fechar-ficha").addEventListener("click", () => fichaDialog.close());
document.querySelector("#fechar-ficha-topo").addEventListener("click", () => fichaDialog.close());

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
    corpo: (document.querySelector('#ficha-corpo input[name="corpo"]:checked') || {}).value || "masculino",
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
  const resumo = document.querySelector("#resumo-retrato");
  if (resumo) {
    if (retratoEscolha && retratoEscolha.arquivo) rpgRetrato.mostrar(resumo, { tipo: "upload", url: retratoPreviaUrl }, ctx);
    else rpgRetrato.mostrar(resumo, atual, ctx);
  }
}
document.querySelector("#raca").addEventListener("change", atualizarRetratoCriacao);
document.querySelector("#classe").addEventListener("change", atualizarRetratoCriacao);
["#raca", "#classe", "#origem-id"].forEach((id) => document.querySelector(id).addEventListener("change", atualizarArquetipoTraz));
// História e personalidade: contador "usados/limite" embaixo de cada campo com limite.
document.querySelectorAll("[data-conta-letras]").forEach((campo) => {
  const contador = document.createElement("small");
  contador.className = "conta-letras";
  contador.id = campo.id + "-conta";
  campo.setAttribute("aria-describedby", contador.id);
  campo.after(contador);
  const atualizar = () => { contador.textContent = campo.value.length + "/" + campo.maxLength + " caracteres"; };
  campo.addEventListener("input", atualizar);
  campo.form && campo.form.addEventListener("reset", () => setTimeout(atualizar));
  campo.contarLetras = atualizar;
  atualizar();
});
function atualizarContadoresHistoria() {
  document.querySelectorAll("[data-conta-letras]").forEach((campo) => campo.contarLetras && campo.contarLetras());
}

// O corpo escolhido decide se a gravura da raça serve ou se a carta usa o estudo neutro.
document.querySelectorAll('#ficha-corpo input[name="corpo"]').forEach((radio) => radio.addEventListener("change", atualizarRetratoCriacao));

async function enviarRetrato(personagemId, escolha) {
  if (escolha.arquivo) {
    if (escolha.arquivo.size > 2 * 1024 * 1024) throw new Error("Imagem grande demais (máximo 2 MB).");
    const response = await fetch("/api/personagens/" + personagemId + "/retrato", {
      method: "POST",
      headers: { "Content-Type": escolha.arquivo.type || "application/octet-stream" },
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
  // Enter num campo, ou "Continuar": avança. Cria a ficha a revisão ou, na etapa I, o "Criar herói"
  // do caminho rápido (nome, arquétipo e classe; o resto fica com os valores já escolhidos).
  const rapida = criacaoRapida;
  criacaoRapida = false;
  if (rapida) {
    if (!exigirIdentidade()) return;
  } else if (etapaAtual < TOTAL_ETAPAS) {
    avancar();
    return;
  }
  const button = document.querySelector(rapida ? "#criar-rapido" : "#confirmar-ficha");
  const erroRapido = document.querySelector("#criacao-rapida-erro");
  erroRapido.hidden = true;
  const problemas = problemasDaFicha();
  if (problemas.length || (!rapida && !revisaoOk)) {
    if (rapida) irPara(TOTAL_ETAPAS);
    else renderizarRevisao();
    return;
  }
  button.disabled = true;
  button.textContent = "Inscrevendo no registro…";
  try {
    const body = dadosPersonagem();
    const criado = await api("/api/personagens", {
      method: "POST",
      body: JSON.stringify(body),
    });
    if (retratoEscolha && retratoEscolha.arquivo) {
      await enviarRetrato(criado.id, retratoEscolha).catch((error) => say("Ficha criada, mas o retrato falhou: " + error.message));
    }
    fichaDialog.close();
    say(criado.nome + " entrou no registro de heróis.");
    // Aviso que fica à vista mesmo com a rolagem levando ao hub.
    if (criado.deckInicial) avisarItem("Montei seu deck inicial. Você pode trocar em Técnicas.", "ok");
    await carregarFichas();
    // Com o primeiro herói, carregarFichas() já o escolhe sozinho; aí selecionarPersonagem
    // não vê troca e a Mochila ficava vazia até recarregar. Carrega a cidade nesse caso.
    // D3: o mesmo vale para a Saga, as missões e a Campanha, que dependem do herói escolhido.
    if (criado.id && cidadePersonagemId === criado.id) {
      await carregarCidade().catch((error) => say(error.message));
      await carregarMissoes().catch(() => {});
      await carregarCampanhas().catch((error) => say(error.message));
      if (window.rpgGrupo) rpgGrupo.carregar().catch(() => {});
    } else if (criado.id) {
      selecionarPersonagem(criado.id);
    }
    mostrarHubNoCelular();
  } catch (error) {
    if (rapida) {
      erroRapido.textContent = error.message;
      erroRapido.hidden = false;
      erroRapido.scrollIntoView({ block: "center" });
    } else {
      renderizarPendencias([], error.message);
    }
  } finally {
    const rapido = document.querySelector("#criar-rapido");
    rapido.disabled = false;
    rapido.textContent = "Criar herói";
    atualizarBotaoConfirmar();
  }
});

// Caminho rápido: "Criar herói" na etapa I envia o mesmo formulário (o handler acima decide).
let criacaoRapida = false;
document.querySelector("#criar-rapido").addEventListener("click", () => {
  criacaoRapida = true;
  document.querySelector("#ficha").requestSubmit();
});

// =====================================================================
// Criação em etapas: Identidade → Origem → Vocação → Atributos → Revisão.
// Todas as etapas vivem no mesmo formulário: voltar nunca apaga nada.
// Os números da prévia e da revisão vêm do motor (/api/personagens/detalhamento).
// =====================================================================
const TOTAL_ETAPAS = 5;
const NOMES_ETAPA = ["Identidade", "Origem", "Vocação", "Atributos", "Revisão"];
let etapaAtual = 1;
const etapasVisitadas = new Set([1]);
let previaFicha = null;
let previaChave = "";
let previaSeq = 0;
let previaTimer = null;
let revisaoOk = false;

function sinal(valor) {
  const n = Number(valor) || 0;
  return n >= 0 ? "+" + n : String(n);
}

function textoSelecionado(id) {
  const select = document.getElementById(id);
  return select && !select.hidden && select.selectedOptions[0] ? select.selectedOptions[0].textContent : "";
}

function tracoAtual() {
  return catalogo ? catalogo.tracos.find((item) => item.id === document.querySelector("#traco").value) : null;
}

function tracoBloqueiaVia() {
  const traco = tracoAtual();
  return Boolean(traco && traco.efeito_motor && traco.efeito_motor.bloqueia_via);
}

async function obterPrevia() {
  const chave = JSON.stringify(dadosPersonagem());
  if (previaFicha && chave === previaChave) return previaFicha;
  const data = await api("/api/personagens/detalhamento", { method: "POST", body: chave });
  previaFicha = data;
  previaChave = chave;
  return data;
}

function problemasDaFicha() {
  const lista = [];
  if (!document.querySelector("#nome").value.trim()) {
    lista.push({ etapa: 1, texto: "Falta o nome do herói." });
  }
  if (!idadeValida()) {
    lista.push({ etapa: 1, texto: "Falta a idade do herói (de 1 a 999 anos)." });
  }
  const orcamento = catalogo ? catalogo.orcamentoAtributos : 0;
  const custo = custoCompra();
  if (!Number.isFinite(custo) || custo > orcamento) {
    lista.push({ etapa: 4, texto: "A compra de pontos passou do limite ou tem valor fora de 8 a 15." });
  }
  if (!bonusOrigemValido()) {
    lista.push({ etapa: 4, texto: "Distribua o bônus da origem: +2 e +1, ou +1 em três atributos que a origem permite." });
  }
  return lista;
}

function problemasDaEtapa(numero) {
  return problemasDaFicha().filter((item) => item.etapa === numero);
}

function atualizarProgresso() {
  document.querySelectorAll("[data-ir-etapa]").forEach((botao) => {
    const numero = Number(botao.dataset.irEtapa);
    if (numero === etapaAtual) botao.setAttribute("aria-current", "step");
    else botao.removeAttribute("aria-current");
    botao.dataset.estado = numero === etapaAtual ? "atual" : etapasVisitadas.has(numero) ? "feita" : "futura";
    const problema = numero !== etapaAtual && numero !== TOTAL_ETAPAS && etapasVisitadas.has(numero)
      && problemasDaEtapa(numero).length > 0;
    botao.dataset.problema = problema ? "true" : "false";
    const rotulo = "Etapa " + numero + " de " + TOTAL_ETAPAS + ": " + NOMES_ETAPA[numero - 1]
      + (numero === etapaAtual ? " (atual)" : "") + (problema ? ", precisa de atenção" : "");
    botao.setAttribute("aria-label", rotulo);
  });
}

function atualizarBotaoConfirmar() {
  const botao = document.querySelector("#confirmar-ficha");
  if (etapaAtual === TOTAL_ETAPAS) {
    botao.textContent = "Criar herói";
    botao.disabled = !revisaoOk || problemasDaFicha().length > 0;
  } else {
    // Na etapa I o principal é o "Criar herói" do caminho rápido; "Detalhar" segue pelas etapas.
    botao.textContent = etapaAtual === 1 ? "Detalhar" : "Continuar";
    botao.disabled = false;
  }
  botao.classList.toggle("botao-selo", etapaAtual !== 1);
  botao.classList.toggle("botao-secundario", etapaAtual === 1);
  document.querySelector("#criar-rapido").hidden = etapaAtual !== 1;
  document.querySelector("#etapa-voltar").hidden = etapaAtual === 1;
  fichaDialog.dataset.etapa = String(etapaAtual);
}

function irPara(numero, foco = true) {
  etapaAtual = Math.min(Math.max(1, numero), TOTAL_ETAPAS);
  etapasVisitadas.add(etapaAtual);
  document.querySelectorAll("#ficha .etapa").forEach((secao) => {
    secao.hidden = Number(secao.dataset.etapa) !== etapaAtual;
  });
  revisaoOk = false;
  atualizarProgresso();
  atualizarBotaoConfirmar();
  fichaDialog.scrollTop = 0;
  if (foco) {
    const titulo = document.getElementById("etapa-" + etapaAtual + "-titulo");
    if (titulo) titulo.focus({ preventScroll: true });
  }
  if (etapaAtual === 3 || etapaAtual === 4) renderizarPreviaEtapa();
  if (etapaAtual === 5) renderizarRevisao();
}

function idadeValida() {
  const valor = document.querySelector("#idade").value.trim();
  if (!/^\d{1,3}$/.test(valor)) return false;
  const idade = Number(valor);
  return idade >= 1 && idade <= 999;
}

function marcarCampoFaltando(campo, erro) {
  if (etapaAtual !== 1) irPara(1, false);
  erro.hidden = false;
  campo.setAttribute("aria-invalid", "true");
  erro.scrollIntoView({ block: "center" });
  campo.focus({ preventScroll: true });
  return false;
}

// Nome e idade são obrigatórios antes de criar, pelo caminho rápido ou pela revisão.
function exigirIdentidade() {
  const nome = document.querySelector("#nome");
  if (!nome.value.trim()) return marcarCampoFaltando(nome, document.querySelector("#nome-erro"));
  if (!idadeValida()) return marcarCampoFaltando(document.querySelector("#idade"), document.querySelector("#idade-erro"));
  return true;
}

function avancar() {
  if (etapaAtual === 1 && !exigirIdentidade()) return;
  if (etapaAtual === 4) {
    const problemas = problemasDaEtapa(4);
    if (problemas.length) {
      const aviso = document.querySelector("#atributos-aviso");
      aviso.textContent = problemas.map((item) => item.texto).join(" ");
      aviso.hidden = false;
      aviso.dataset.grave = "true";
      aviso.scrollIntoView({ block: "center" });
      return;
    }
  }
  irPara(etapaAtual + 1);
}

function agendarPrevia() {
  atualizarResumoVivo();
  atualizarProgresso();
  if (etapaAtual === TOTAL_ETAPAS) atualizarBotaoConfirmar();
  clearTimeout(previaTimer);
  previaTimer = setTimeout(() => {
    if (fichaDialog.open && (etapaAtual === 3 || etapaAtual === 4)) renderizarPreviaEtapa();
  }, 250);
}

async function renderizarPreviaEtapa() {
  const seq = ++previaSeq;
  let data = null;
  let erro = null;
  try {
    data = await obterPrevia();
  } catch (error) {
    erro = error;
  }
  if (seq !== previaSeq) return;
  if (etapaAtual === 3) renderizarHabilidades(data, erro);
  // Compra ainda aberta (o motor recusa a prévia): a tabela segue com os valores da tela.
  if (etapaAtual === 4) {
    if (erro && catalogo) renderizarResultadoLocal();
    else renderizarResultadoAtributos(data, erro);
  }
}

function linhaHabilidade(nome, descricao, nota) {
  const li = document.createElement("li");
  const titulo = document.createElement("strong");
  titulo.textContent = nome;
  li.append(titulo);
  if (descricao) {
    const texto = document.createElement("span");
    texto.textContent = descricao;
    li.append(texto);
  }
  if (nota) {
    const extra = document.createElement("small");
    extra.textContent = nota;
    li.append(extra);
  }
  return li;
}

function listaHabilidades(detalhamento) {
  const ul = document.createElement("ul");
  ul.className = "lista-habilidades";
  const poderes = (detalhamento && detalhamento.poderes) || {};
  ((poderes.habilidadesNivel1 || {}).itens || []).forEach((item) => {
    ul.append(linhaHabilidade(item.nome, item.descricao, item.pendente ? "Você escolhe isto durante a aventura." : ""));
  });
  const energia = poderes.energia || {};
  if (Number(energia.peMax) > 0) {
    ul.append(linhaHabilidade("Pontos de Energia: " + energia.peMax, energia.fonte ? "Fonte: " + energia.fonte + "." : "", ""));
  }
  return ul;
}

function renderizarHabilidades(data, erro) {
  const alvo = document.querySelector("#habilidades-iniciais");
  alvo.replaceChildren();
  if (erro || !data) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = erro ? erro.message : "Sem prévia disponível.";
    alvo.append(p);
    return;
  }
  const ul = listaHabilidades(data.detalhamento);
  if (!ul.childElementCount) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = "Esta combinação não tem habilidades de nível 1 registradas.";
    alvo.append(p);
    return;
  }
  const intro = document.createElement("p");
  intro.className = "muted";
  intro.textContent = "O que o herói já sabe fazer no nível 1, segundo o motor:";
  alvo.append(intro, ul);
}

// Etapa IV: o total e o modificador de cada atributo aparecem na própria linha (sem tabela
// repetindo os seis números); ao lado, PV, CA e iniciativa ao vivo.
function renderizarResultadoAtributos(data, erro) {
  const alvo = document.querySelector("#atributos-resultado");
  alvo.replaceChildren();
  if (erro || !data) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = erro ? erro.message : "Sem prévia disponível.";
    alvo.append(p);
    return;
  }
  const detalhamento = data.detalhamento;
  if (!data.local) ultimaPreviaAtributos = detalhamento;
  (detalhamento.atributos || []).forEach((attr) => {
    const saida = document.querySelector(`.atributo-total[data-total-for="${attr.id}"]`);
    if (!saida) return;
    const partes = [];
    if (attr.origem) partes.push(sinal(attr.origem) + " origem");
    if (attr.raca) partes.push(sinal(attr.raca) + " raça");
    if (attr.classe) partes.push(sinal(attr.classe) + " classe");
    if (attr.outros) partes.push(sinal(attr.outros) + " outros");
    saida.replaceChildren();
    const total = document.createElement("strong");
    total.textContent = String(attr.total);
    const mod = document.createElement("small");
    mod.textContent = sinal(attr.modificador);
    saida.append(total, mod);
    saida.title = partes.length ? "Base " + attr.base + ", " + partes.join(", ") : "Sem bônus";
    saida.setAttribute("aria-label", attr.nome + ": total " + attr.total + ", modificador " + sinal(attr.modificador)
      + (partes.length ? " (" + partes.join(", ") + ")" : ""));
  });
  const stats = detalhamento.estatisticas || [];
  const pegar = (id) => stats.find((item) => item.id === id);
  const grade = document.createElement("ul");
  grade.className = "resultado-combate";
  [["pv", "PV", (v) => String(v)], ["ca", "CA", (v) => String(v)], ["iniciativa", "Iniciativa", sinal]].forEach(([id, rotulo, fmt]) => {
    const item = pegar(id);
    if (!item) return;
    const li = document.createElement("li");
    const nome = document.createElement("span");
    nome.textContent = rotulo;
    const valor = document.createElement("strong");
    valor.textContent = fmt(item.valor);
    li.append(nome, valor);
    grade.append(li);
  });
  if (grade.children.length) alvo.append(grade);
  if (data.local && grade.children.length) {
    const nota = document.createElement("p");
    nota.className = "muted resultado-nota";
    nota.textContent = "Recalcula quando os pontos fecharem.";
    alvo.append(nota);
  }
  const classe = catalogo.classes.find((item) => item.id === document.querySelector("#classe").value);
  const via = catalogo.vias.find((item) => item.id === document.querySelector("#via").value);
  const dicas = [];
  if (classe) dicas.push("Salvaguardas de " + classe.nome + ": " + classe.salvaguardas.map(nomeAtributo).join(" e ") + ".");
  if (via && !tracoBloqueiaVia()) dicas.push("A Via " + via.nome + " usa " + nomeAtributo(via.atributo) + ".");
  if (dicas.length) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = dicas.join(" ");
    alvo.append(p);
  }
}

function blocoRevisao(titulo, etapa, conteudo) {
  const secao = document.createElement("section");
  secao.className = "revisao-bloco";
  const cabeca = document.createElement("header");
  const h = document.createElement("h4");
  h.textContent = titulo;
  cabeca.append(h);
  if (etapa) {
    const editar = document.createElement("button");
    editar.type = "button";
    editar.className = "link";
    editar.textContent = "Editar";
    editar.setAttribute("aria-label", "Editar " + titulo.toLowerCase());
    editar.addEventListener("click", () => irPara(etapa));
    cabeca.append(editar);
  }
  secao.append(cabeca);
  conteudo.forEach((item) => item && secao.append(item));
  return secao;
}

function renderizarPendencias(problemas, erroMotor) {
  const caixa = document.querySelector("#revisao-pendencias");
  caixa.replaceChildren();
  if (!problemas.length && !erroMotor) {
    caixa.hidden = true;
    return;
  }
  const titulo = document.createElement("p");
  titulo.className = "pendencias-titulo";
  titulo.textContent = "Antes de criar, resolva:";
  const ul = document.createElement("ul");
  problemas.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item.texto + " ";
    const corrigir = document.createElement("button");
    corrigir.type = "button";
    corrigir.className = "link";
    corrigir.textContent = "Corrigir em " + NOMES_ETAPA[item.etapa - 1];
    corrigir.addEventListener("click", () => irPara(item.etapa));
    li.append(corrigir);
    ul.append(li);
  });
  if (erroMotor) {
    const li = document.createElement("li");
    li.textContent = erroMotor;
    ul.append(li);
  }
  caixa.append(titulo, ul);
  caixa.hidden = false;
}

async function renderizarRevisao() {
  const alvo = document.querySelector("#revisao-ficha");
  const numeros = document.querySelector("#quero-revisao");
  revisaoOk = false;
  atualizarBotaoConfirmar();
  const problemas = problemasDaFicha();
  renderizarPendencias(problemas, "");
  const carregando = document.createElement("p");
  carregando.className = "muted";
  carregando.textContent = "Consultando o motor do jogo…";
  alvo.replaceChildren(carregando);
  numeros.hidden = true;
  const seq = ++previaSeq;
  let data;
  try {
    data = await obterPrevia();
  } catch (error) {
    if (seq !== previaSeq || etapaAtual !== TOTAL_ETAPAS) return;
    alvo.replaceChildren();
    renderizarPendencias(problemas, error.message);
    return;
  }
  if (seq !== previaSeq || etapaAtual !== TOTAL_ETAPAS) return;
  const d = data.detalhamento;
  const ident = d.identidade || {};

  const cabeca = document.createElement("div");
  cabeca.className = "revisao-identidade";
  const figura = document.createElement("figure");
  figura.className = "retrato";
  if (window.rpgRetrato) {
    const ctx = contextoRetratoCriacao();
    if (retratoEscolha && retratoEscolha.arquivo && retratoPreviaUrl) rpgRetrato.mostrar(figura, { tipo: "upload", url: retratoPreviaUrl }, ctx);
    else rpgRetrato.mostrar(figura, retratoEscolha && retratoEscolha.galeria ? { tipo: "galeria", id: retratoEscolha.galeria } : null, ctx);
  }
  const texto = document.createElement("div");
  const nome = document.createElement("p");
  nome.className = "revisao-nome";
  nome.textContent = ident.nome || document.querySelector("#nome").value.trim() || "Sem nome";
  if (idadeValida()) nome.textContent += ", " + Number(document.querySelector("#idade").value) + " anos";
  const variante = textoSelecionado("variante");
  // Três chips: classe, raça e origem (o resto está nos blocos abaixo, cada um com "Editar").
  const chips = document.createElement("ul");
  chips.className = "revisao-chips";
  [
    [ident.classe ? ident.classe + " · nível " + (ident.nivel || 1) : "", 3],
    [(ident.raca || "") + (variante && variante !== "—" ? " (" + variante + ")" : ""), 2],
    [ident.origem || "", 2],
  ].forEach(([rotulo, etapa]) => {
    if (!rotulo) return;
    const li = document.createElement("li");
    const botao = document.createElement("button");
    botao.type = "button";
    botao.textContent = rotulo;
    botao.setAttribute("aria-label", rotulo + ". Editar em " + NOMES_ETAPA[etapa - 1]);
    botao.addEventListener("click", () => irPara(etapa));
    li.append(botao);
    chips.append(li);
  });
  texto.append(nome, chips);
  const conceito = document.querySelector("#conceito").value.trim();
  if (conceito) {
    const frase = document.createElement("p");
    frase.className = "revisao-conceito";
    frase.textContent = "“" + conceito.replace(/^["“”']+|["“”']+$/g, "") + "”";
    texto.append(frase);
  }
  cabeca.append(figura, texto);

  const dl = (pares) => {
    const lista = document.createElement("dl");
    lista.className = "verbete verbete-curto";
    pares.filter(([, valor]) => valor).forEach(([termo, valor]) => {
      const dt = document.createElement("dt");
      dt.textContent = termo;
      const dd = document.createElement("dd");
      dd.textContent = valor;
      lista.append(dt, dd);
    });
    return lista;
  };
  const origem = catalogo.origens.find((item) => item.id === document.querySelector("#origem-id").value);
  const traco = tracoAtual();
  const blocoOrigem = blocoRevisao("Origem", 2, [dl([
    ["Raça", ident.raca + (variante && variante !== "—" ? " (" + variante + ")" : "")],
    ["Origem", (ident.origem || "") + (origem ? " · talento " + origem.talento : "")],
    ["Traço", traco ? traco.nome + ": " + traco.beneficio + " Custo: " + traco.custo : "Nenhum"],
  ])]);

  const blocoVocacao = blocoRevisao("Vocação", 3, [dl([
    ["Classe", ident.classe],
    ["Subclasse", ident.subclasse],
    ["Via", tracoBloqueiaVia() ? "Nenhuma (o traço " + (traco ? traco.nome : "") + " não usa Vias)" : ident.via],
  ]), listaHabilidades(d)]);

  const grade = document.createElement("ul");
  grade.className = "grade-atributos";
  (d.atributos || []).forEach((attr) => {
    const li = document.createElement("li");
    const rotulo = document.createElement("span");
    rotulo.textContent = attr.nome;
    const total = document.createElement("strong");
    total.textContent = String(attr.total);
    const mod = document.createElement("small");
    mod.textContent = "mod " + sinal(attr.modificador);
    li.append(rotulo, total, mod);
    grade.append(li);
  });
  const blocoAtributos = blocoRevisao("Atributos", 4, [grade]);

  const stats = d.estatisticas || [];
  const listaCombate = dl(stats.map((item) => [
    item.nome, item.id === "iniciativa" || item.id === "proficiencia" ? sinal(item.valor) : String(item.valor),
  ]));
  const blocoCombate = blocoRevisao("Em combate", 0, [listaCombate]);

  const kit = data.kitInicial || { equipados: [], mochila: [] };
  const pericias = (d.pericias || []).map((item) => item.nome).join(", ");
  const blocoKit = blocoRevisao("Kit e perícias", 0, [seletorArmaInicial(kit), dl([
    ["Empunhado", kit.equipados.join(", ") || "Nada: luta de mãos livres"],
    ["Na mochila", kit.mochila.join(", ")],
    ["Perícias", pericias || "Nenhuma perícia proficiente."],
  ])]);

  const poderes = data.poderesIniciais;
  // Cartão único: identidade e atributos primeiro; os blocos de detalhe vêm depois, cada um com "Editar".
  const blocos = [cabeca, blocoAtributos, blocoCombate, blocoOrigem, blocoVocacao, blocoKit];
  let kitComErro = false;
  if (poderes) {
    kitComErro = Boolean(poderes.erro);
    blocos.push(blocoRevisao("Seus poderes iniciais", 0, [
      dl([
        ...(poderes.arquetipoEscolhido ? [["Do arquétipo", poderes.arquetipo]] : []),
        ...(poderes.item ? [["Item", poderes.item]] : []),
        ["Ao subir de nível", poderes.trilha.map((p) => p.nome + " (nível " + p.nivel + ")").join(", ") || "—"],
      ]),
      seletoresDoKit(poderes),
    ]));
  }
  alvo.replaceChildren(...blocos);
  renderizarDetalhamento(d, numeros);
  numeros.open = false;
  document.querySelector("#quero-origem-build").textContent = sugestaoAtual && sugestaoAtual.build
    ? "Arquétipo sugerido: " + sugestaoAtual.build
    : "";
  numeros.hidden = false;
  // Peça do kit que o motor recusa (ex.: traço Nulo com técnica): o aviso fica no bloco e o Criar espera a troca.
  revisaoOk = !kitComErro;
  atualizarBotaoConfirmar();
}

// Criação livre (Fase 2): a arma inicial é sugestão da classe (ou do arquétipo); o jogador escolhe
// entre as opções da classe, todas equipáveis por ela. O motor confere ao criar.
function seletorArmaInicial(kit) {
  const opcoes = kit.opcoes || [];
  if (!opcoes.length) return null;
  const caixa = document.createElement("div");
  caixa.className = "kit-pecas arma-inicial";
  const label = document.createElement("label");
  label.htmlFor = "arma-inicial";
  label.textContent = "Arma inicial";
  const select = document.createElement("select");
  select.id = "arma-inicial";
  opcoes.forEach((op) => select.append(new Option(op.nome + (op.sugerida ? " (sugerida)" : ""), op.id)));
  select.value = kit.escolha || "";
  select.addEventListener("change", () => {
    itemInicialEscolha = select.value;
    renderizarRevisao();
  });
  caixa.append(label, select);
  const atual = opcoes.find((op) => op.id === select.value);
  if (atual && !atual.equipa) {
    const nota = document.createElement("small");
    nota.className = "kit-peca-regra";
    nota.textContent = "Vai para a mochila: o golpe principal da classe é a técnica.";
    caixa.append(nota);
  }
  if (kit.erro) {
    itemInicialEscolha = "";
    const aviso = document.createElement("p");
    aviso.className = "aviso-regra";
    aviso.setAttribute("role", "status");
    aviso.textContent = kit.erro + " Voltei à sugestão.";
    caixa.append(aviso);
  }
  return caixa;
}

// Criação livre: cada peça do kit (fonte, habilidade, técnica) vira um seletor na revisão. A sugestão
// do arquétipo vem marcada; trocar não recomeça nada, só pede uma nova prévia ao motor.
const PECAS_DO_KIT = [
  { peca: "fonte", rotulo: "Fonte de poder" },
  { peca: "habilidade", rotulo: "Habilidade" },
  { peca: "tecnica", rotulo: "Técnica" },
];

function seletoresDoKit(poderes) {
  const caixa = document.createElement("div");
  caixa.className = "kit-pecas";
  const opcoes = (catalogo && catalogo.opcoesKit) || {};
  const nulo = document.querySelector("#traco").value === "nulo";
  const atuais = poderes.pecas || {};
  PECAS_DO_KIT.forEach(({ peca, rotulo }) => {
    const id = "kit-" + peca;
    const label = document.createElement("label");
    label.htmlFor = id;
    label.textContent = rotulo;
    const select = document.createElement("select");
    select.id = id;
    select.dataset.peca = peca;
    if (peca === "tecnica") select.append(new Option(nulo ? "Nenhuma (o traço Nulo não usa técnicas)" : "Nenhuma", ""));
    (opcoes[peca] || []).forEach((item) => {
      const option = new Option(item.nome, item.id);
      option.title = item.regra || "";
      // Com o traço Nulo, o que depende de técnica ou de PE fica visível, mas não dá para escolher.
      if (nulo && (peca === "tecnica" || item.pedeTecnica)) option.disabled = true;
      select.append(option);
    });
    select.value = atuais[peca] || "";
    const regra = document.createElement("small");
    regra.className = "kit-peca-regra";
    const escolhida = (opcoes[peca] || []).find((item) => item.id === select.value);
    regra.textContent = escolhida ? escolhida.regra : "";
    select.addEventListener("change", () => {
      kitTrocas = Object.assign({}, kitTrocas, { [peca]: select.value });
      renderizarRevisao();
    });
    caixa.append(label, select, regra);
  });
  if (poderes.personalizado || Object.keys(kitTrocas).length) {
    const voltar = document.createElement("button");
    voltar.type = "button";
    voltar.className = "link";
    voltar.textContent = "Voltar à sugestão do arquétipo";
    voltar.addEventListener("click", () => {
      kitTrocas = {};
      renderizarRevisao();
    });
    caixa.append(voltar);
  }
  if (poderes.erro) {
    const aviso = document.createElement("p");
    aviso.className = "aviso-regra";
    aviso.setAttribute("role", "alert");
    aviso.textContent = poderes.erro;
    caixa.append(aviso);
  }
  return caixa;
}

function atualizarResumoVivo() {
  const nome = document.querySelector("#nome").value.trim();
  document.querySelector("#resumo-nome").textContent = nome || "Sem nome";
  const lista = document.querySelector("#resumo-escolhas");
  if (!lista || !catalogo) return;
  // No celular o resumo é uma barra: o nome e a classe cabem na própria linha fechada.
  const linha = document.querySelector("#resumo-linha");
  if (linha) linha.textContent = [nome, textoSelecionado("classe")].filter(Boolean).join(" · ");
  lista.replaceChildren();
  const variante = textoSelecionado("variante");
  const orcamento = catalogo.orcamentoAtributos;
  const custo = custoCompra();
  const pares = [
    ["Raça", textoSelecionado("raca") + (variante && variante !== "—" ? " (" + variante + ")" : ""), 2],
    ["Origem", textoSelecionado("origem-id"), 2],
    ["Traço", textoSelecionado("traco"), 2],
    ["Classe", textoSelecionado("classe"), 3],
    ["Subclasse", textoSelecionado("subclasse"), 3],
    ["Via", tracoBloqueiaVia() ? "Nenhuma (traço)" : textoSelecionado("via"), 3],
    ["Pontos", Number.isFinite(custo) ? String(orcamento - custo) + " restantes" : "inválido", 4],
  ];
  pares.forEach(([termo, valor, etapa]) => {
    const dt = document.createElement("dt");
    dt.textContent = termo;
    const dd = document.createElement("dd");
    const ir = document.createElement("button");
    ir.type = "button";
    ir.className = "link";
    ir.textContent = valor || "—";
    ir.setAttribute("aria-label", termo + ": " + (valor || "não escolhido") + ". Ir para " + NOMES_ETAPA[etapa - 1]);
    ir.addEventListener("click", () => irPara(etapa));
    dd.append(ir);
    lista.append(dt, dd);
  });
}

function atualizarAvisosRegras() {
  if (!catalogo) return;
  const traco = tracoAtual();
  const bloqueia = tracoBloqueiaVia();
  const avisoTraco = document.querySelector("#traco-aviso");
  avisoTraco.hidden = !bloqueia;
  avisoTraco.textContent = bloqueia ? "Este traço não usa Vias: qualquer Via escolhida na Vocação será ignorada." : "";
  const via = document.querySelector("#via").value;
  const avisoVia = document.querySelector("#via-aviso");
  avisoVia.hidden = !(bloqueia && via);
  avisoVia.textContent = bloqueia && via
    ? "O traço " + (traco ? traco.nome : "") + " não usa Vias. Esta Via não entra na ficha; troque o traço na Origem se quiser usá-la."
    : "";
}

document.querySelectorAll("[data-ir-etapa]").forEach((botao) => {
  botao.addEventListener("click", () => irPara(Number(botao.dataset.irEtapa)));
});
document.querySelector("#etapa-voltar").addEventListener("click", () => irPara(etapaAtual - 1));
document.querySelector("#nome").addEventListener("input", () => {
  document.querySelector("#nome-erro").hidden = true;
  document.querySelector("#nome").removeAttribute("aria-invalid");
});
document.querySelector("#idade").addEventListener("input", () => {
  document.querySelector("#idade-erro").hidden = true;
  document.querySelector("#idade").removeAttribute("aria-invalid");
  invalidarRevisao();
});
document.querySelector("#traco").addEventListener("change", atualizarAvisosRegras);
document.querySelector("#via").addEventListener("change", atualizarAvisosRegras);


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
  // Fase 2, item 5: herói nivelado, aviso explícito no topo do registro.
  document.querySelector("#treino-log").textContent = (data.avisoNivel ? "⚠ " + data.avisoNivel + "\n" : "") + (data.resultado || data.vencedor) + "\n" + (data.linhas || []).join("\n");
  say(data.vencedor === "jogador" ? "Vitória." : "Derrota.");
}

// Treino (UX-3): nível, dificuldade e oponente como chips de toque. O select continua no DOM
// (é dele que o treino lê o valor) e fica escondido; o rótulo dá nome ao grupo de chips.
function chipsDoSelect(select) {
  const grupo = document.createElement("div");
  grupo.className = "chips-escolha";
  grupo.setAttribute("role", "group");
  const rotulo = document.querySelector(`label[for="${select.id}"]`);
  if (rotulo) {
    rotulo.id = rotulo.id || select.id + "-rotulo";
    grupo.setAttribute("aria-labelledby", rotulo.id);
  }
  const marcar = () => grupo.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.valor === select.value ? "true" : "false"));
  [...select.options].forEach((opcao) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip-escolha";
    chip.dataset.valor = opcao.value;
    chip.textContent = opcao.dataset.curto || opcao.textContent;
    if (opcao.dataset.curto) chip.title = opcao.textContent;
    // Tinta (Aparência): amostra de cor clicável, com o nome ao lado (UX-4).
    if (select.classList.contains("select-amostras")) {
      chip.classList.add("amostra-cor");
      chip.dataset.tinta = opcao.value;
      const bolinha = document.createElement("span");
      bolinha.className = "amostra-bolinha";
      bolinha.setAttribute("aria-hidden", "true");
      chip.prepend(bolinha);
    }
    chip.addEventListener("click", () => {
      select.value = opcao.value;
      select.dispatchEvent(new Event("change", { bubbles: true }));
      marcar();
    });
    grupo.append(chip);
  });
  select.addEventListener("change", marcar);
  // Quem muda o select por fora (tema.js lê a tinta salva) também acende o chip certo.
  grupo.marcar = marcar;
  select.classList.add("visually-hidden");
  select.tabIndex = -1;
  select.setAttribute("aria-hidden", "true");
  select.after(grupo);
  marcar();
}
document.querySelectorAll("select.select-chips").forEach(chipsDoSelect);
// A Aparência abre empurrando a página para baixo, em vez de cobrir "Perfil" e "Sair" (UX-4).
document.querySelectorAll("details.aparencia").forEach((caixa) => {
  const painel = caixa.querySelector(".aparencia-painel");
  const medir = () => {
    document.body.style.setProperty("--aparencia-altura", caixa.open && painel ? painel.offsetHeight + "px" : "0px");
    caixa.querySelectorAll(".chips-escolha").forEach((g) => g.marcar && g.marcar());
  };
  caixa.addEventListener("toggle", medir);
  window.addEventListener("resize", () => { if (caixa.open) medir(); });
  // Trocar de aba (Visual, Dados e som, Voz) ou a voz mostrar um campo muda a altura do painel: a página acompanha.
  if (painel && window.ResizeObserver) new ResizeObserver(() => { if (caixa.open) medir(); }).observe(painel);
  else document.addEventListener("rpg:aparencia-aba", () => { if (caixa.open) medir(); });
});

document.querySelector("#guilda-ir").addEventListener("click", () => {
  irAGuilda().catch((error) => say(error.message));
});
document.querySelector("#hub-voltar").addEventListener("click", () => {
  abrirTelaHeroi(false);
  const card = document.querySelector("#personagens .card-personagem.selecionado");
  if (card) card.focus({ preventScroll: true });
});
document.querySelector("#hud-heroi").addEventListener("click", () => {
  irParaTela("herois");
  abrirTelaHeroi(true);
});
// Amigos online (UX5-05, E3): a coluna dos heróis no computador mostra quem está por aí para jogar junto.
async function carregarAmigosOnline() {
  const caixa = document.querySelector("#herois-amigos");
  if (!caixa || !window.rpgAmigos) return;
  let amigos = [];
  try { amigos = await rpgAmigos.paraConvite(); } catch { return; }
  const online = amigos.filter((a) => a.online).slice(0, 4);
  const lista = document.querySelector("#herois-amigos-lista");
  lista.replaceChildren(...online.map((a) => {
    const li = document.createElement("li");
    li.className = "herois-amigo";
    if (window.rpgRetrato && rpgRetrato.avatar) li.append(rpgRetrato.avatar(a.heroi || null, a.status));
    const nome = document.createElement("span");
    nome.className = "herois-amigo-nome";
    nome.textContent = a.usuario;
    const estado = document.createElement("small");
    estado.className = "muted";
    estado.textContent = a.statusRotulo || "";
    li.append(nome, estado);
    return li;
  }));
  document.querySelector("#herois-amigos-vazio").hidden = online.length > 0;
  caixa.hidden = false;
}
window.rpgCarregarAmigosOnline = carregarAmigosOnline;
document.querySelector("#herois-amigos-ir").addEventListener("click", () => irParaTela("amigos"));
document.querySelector("#hub-reavaliar").addEventListener("click", () => {
  pedirReavaliacao().catch(() => {});
});
document.querySelector("#treinar").addEventListener("click", () => {
  lutar("/api/professor").catch((error) => say(error.message));
});
document.querySelector("#arena").addEventListener("click", () => {
  lutar("/api/arena").catch((error) => say(error.message));
});

document.querySelector("#comprar").addEventListener("click", async () => {
  if (!sagaId) return;
  try {
    const chave = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
    const data = await api("/api/sagas/" + sagaId + "/loja", {
      method: "POST",
      body: JSON.stringify({ item: document.querySelector("#loja-item").value, chave }),
    });
    avisarItem((data.linhas || []).join(" "), data.ok === false ? "erro" : "ok");
    if (data.mundo) {
      document.querySelector("#mundo").textContent = resumoMundo(data.mundo);
      if (fichaAtual && data.detalhamentoFicha) fichaAtual.detalhamento = data.detalhamentoFicha;
      preencherPainel(data.mundo, resumoSagaAtual, fichaAtual);
    }
  } catch (error) {
    avisarItem(error.message, "erro");
  }
});

document.querySelector("#subir").addEventListener("click", async () => {
  if (!fichaAtual) return;
  try {
    fichaAtual = await api("/api/personagens/" + fichaAtual.id + "/subir", {
      method: "POST",
      body: JSON.stringify({ modo: "um", atributo: asiEl.value }),
    });
    say("Nível atualizado.");
    rpgCelebrar(fichaAtual.nivel ? "Nível " + fichaAtual.nivel : "Novo nível", (fichaAtual.rotulo || fichaAtual.nome || "Seu herói") + " subiu de nível", "nivel");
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

// O motor escreve as linhas mecânicas com emoji; na tela viram ornamentos tipográficos
// monocromáticos, que herdam a cor da tinta (nenhuma informação é removida).
const GLIFOS_GRAVURA = [
  ["⚔️", "⚔︎"], ["⚔", "⚔︎"], ["🛡️", "◈"], ["🛡", "◈"], ["🎲", "⚂"], ["✨", "◆"], ["💀", "☠︎"],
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

document.querySelector("#dicas-primeiro-turno-ok").addEventListener("click", () => {
  const caixa = document.querySelector("#dicas-primeiro-turno");
  caixa.hidden = true;
  document.querySelector("#texto").focus({ preventScroll: true });
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ dicasPrimeiroTurnoVistas: true }) }).catch(() => {});
});

// Tutorial da primeira missão (static/tutorial.js + app/tutorial.py): uma dica curta por vez, na hora
// em que o assunto acontece (dado e CD, PV, técnica, poção, contra a morte, sair). Não volta depois de vista.
let tutorialAtual = null;
let turnosNestaMissao = 0;
const CHAVE_DICAS_VISTAS = "rpg.dicasVistas";
// Dica dispensada não volta (Fase 0, item 11): junta as vistas do servidor com as deste aparelho.
function tutorialComVistasLocais(tutorial) {
  if (!tutorial || !window.rpgTutorial) return tutorial;
  let locais = [];
  try { locais = JSON.parse(localStorage.getItem(CHAVE_DICAS_VISTAS) || "[]"); } catch (_e) { locais = []; }
  return locais.reduce((t, id) => (t.vistas || []).includes(id) ? t : rpgTutorial.marcarVista(t, id), tutorial);
}
let dicaNaTela = "";
function atualizarTutorial(contexto = {}) {
  const caixa = document.querySelector("#tutorial-dica");
  // Uma caixa por vez: as dicas do primeiro turno vêm antes.
  const dica = window.rpgTutorial && document.querySelector("#dicas-primeiro-turno").hidden
    ? rpgTutorial.proximaDica(tutorialAtual, mundoAtual, { turnosFeitos: turnosNestaMissao, ...contexto })
    : null;
  dicaNaTela = dica ? dica.id : "";
  caixa.hidden = !dica;
  if (!dica) return;
  document.querySelector("#tutorial-dica-titulo").textContent = dica.titulo;
  document.querySelector("#tutorial-dica-texto").textContent = dica.texto;
}
document.querySelector("#tutorial-dica-ok").addEventListener("click", () => {
  const id = dicaNaTela;
  document.querySelector("#tutorial-dica").hidden = true;
  if (!id) return;
  tutorialAtual = rpgTutorial.marcarVista(tutorialAtual, id);
  // Também neste aparelho: se a página recarregar antes de o servidor gravar, a dica não volta.
  try {
    const locais = JSON.parse(localStorage.getItem(CHAVE_DICAS_VISTAS) || "[]");
    localStorage.setItem(CHAVE_DICAS_VISTAS, JSON.stringify([...new Set([...locais, id])]));
  } catch (_e) { /* sem armazenamento local: fica só a do servidor */ }
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ dicaVista: id }) }).catch(() => {});
});
document.querySelector("#tutorial-dica-pular").addEventListener("click", () => {
  document.querySelector("#tutorial-dica").hidden = true;
  document.querySelector("#dicas-primeiro-turno").hidden = true;
  tutorialAtual = rpgTutorial.pular(tutorialAtual);
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ dicasPuladas: true }) }).catch(() => {});
});

// Voltar a uma missão salva (fechou o jogo ou foi ao Início sem Abandonar): mostra o estado do herói e
// pergunta Continuar ou Abandonar. Esc ou fechar = Continuar (nada se perde). Abandonar ainda pede a
// confirmação de sempre: encerra sem recompensa e devolve a vida cheia na cidade.
function perguntarRetomar(retomar) {
  const dialogo = document.querySelector("#retomar-dialog");
  if (!retomar || !dialogo || typeof dialogo.showModal !== "function") return Promise.resolve("continuar");
  document.querySelector("#retomar-titulo").textContent = retomar.caido ? "Seu herói está caído" : "Missão salva";
  document.querySelector("#retomar-objetivo").textContent = retomar.objetivo ? "Objetivo: " + retomar.objetivo : "";
  const lista = document.querySelector("#retomar-estado");
  lista.replaceChildren(...(retomar.linhas || []).map((linha) => {
    const li = document.createElement("li");
    li.textContent = semEmoji(linha);
    return li;
  }));
  return new Promise((resolver) => {
    let escolha = "continuar";
    // Esc fecha como o "×": não abandona.
    dialogo.addEventListener("cancel", () => { escolha = "fechar"; }, { once: true });
    dialogo.querySelectorAll("[data-retomar]").forEach((botao) => {
      botao.onclick = () => { escolha = botao.dataset.retomar; dialogo.close(); };
    });
    dialogo.addEventListener("close", () => resolver(escolha), { once: true });
    dialogo.showModal();
    dialogo.querySelector('[data-retomar="continuar"]').focus();
  });
}

// "Missão salva" aparece uma vez por missão nesta aba do navegador: sair pelo Início e voltar não pergunta de novo.
function retomarJaPerguntado(id) {
  try { return sessionStorage.getItem("retomarVisto:" + id) === "1"; } catch (_e) { return false; }
}
function marcarRetomarPerguntado(id) {
  try { sessionStorage.setItem("retomarVisto:" + id, "1"); } catch (_e) { /* sem sessionStorage: pergunta de novo */ }
}

async function abrirSaga(id, opcoes = {}) {
  const saga = await api("/api/sagas/" + id);
  if (opcoes.retomando && saga.retomar && saga.retomar.turnos > 0 && !retomarJaPerguntado(saga.id)) {
    const escolha = await perguntarRetomar(saga.retomar);
    marcarRetomarPerguntado(saga.id);
    if (escolha === "fechar") {
      // "×": não abandona nem entra; fica (ou volta) no saguão.
      if (!jogoEl.hidden || lobbyEl.hidden) mostrarLobby();
      return;
    }
    if (escolha === "abandonar") {
      const anterior = sagaId;
      sagaId = saga.id;
      document.querySelector("#saga-titulo").textContent = saga.titulo || "";
      if (await abandonarMissao()) return;
      sagaId = anterior;  // desistiu de abandonar: segue para a mesa normalmente
    }
  }
  if (sagaId !== saga.id) Object.keys(hudAnterior).forEach((chave) => delete hudAnterior[chave]);
  sagaId = saga.id;
  localStorage.setItem("sagaId", saga.id);
  fichaAtual = (await api("/api/personagens")).find((item) => item.id === saga.personagemId) || null;
  if (fichaAtual && saga.detalhamentoFicha) fichaAtual.detalhamento = saga.detalhamentoFicha;
  authEl.hidden = true;
  lobbyEl.hidden = true;
  document.querySelector("#duelo").hidden = true;
  jogoEl.hidden = false;
  document.querySelector("#acao").prepend(document.querySelector("#voz-faixa")); // volta do duelo ou do grupo (bug 23)
  document.querySelector("#saga-titulo").textContent = saga.titulo + (saga.mundo && saga.mundo.dificuldade === "implacavel" ? " · Implacável" : "");
  mundoAtual = saga.mundo;
  renderizarHistorico(saga.mensagens);
  document.querySelector("#objetivo").textContent = textoObjetivo(saga);
  document.querySelector("#mundo").textContent = resumoMundo(saga.mundo);
  preencherPainel(saga.mundo, saga.resumo, fichaAtual);
  document.querySelector("#comecar").hidden = saga.mensagens.length > 0 || missaoEncerrada(saga.mundo);
  // Primeira missão da conta: três dicas curtas até o jogador tocar em "Entendi" (fica salvo no perfil).
  document.querySelector("#dicas-primeiro-turno").hidden = !saga.dicasPrimeiroTurno;
  // O campo volta com o rascunho desta missão. Sem rascunho, e com dados já rolados para a última ação
  // (o jogo fechou no meio), ela volta ao campo, pronta para enviar.
  envioDeAcao.restaurarRascunho(saga.retomar && saga.retomar.acaoPendente);
  fecharFolha();
  tutorialAtual = tutorialComVistasLocais(saga.tutorial || null);
  turnosNestaMissao = (saga.mensagens || []).filter((m) => (m.papel || m.role) === "player").length;
  atualizarTutorial();
  say("");
  // Ao voltar para a missão, a página abre no último lance (continuidade), não no começo.
  const ultimo = logEl.lastElementChild;
  logEl.scrollTop = ultimo ? Math.max(0, ultimo.offsetTop - logEl.offsetTop - 8) : 0;
  logEl.focus({ preventScroll: true });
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
  // Caído a 0 PV: o motor diz a próxima ação possível (teste contra a morte, levantar ou abandonar),
  // logo acima do campo de ação, com o atalho para abandonar a missão.
  const avisoCaido = document.querySelector("#aviso-caido");
  const textoCaido = !encerrada && mundo && mundo.avisoCaido ? String(mundo.avisoCaido) : "";
  avisoCaido.hidden = !textoCaido;
  avisoCaido.querySelector(".aviso-caido-texto").textContent = textoCaido;
  if (encerrada && !jogoEl.hidden) {
    say("Missão encerrada — volte à cidade para continuar.");
  }
}

// Diário: linha do tempo curta. Cada linha do resumo vira um passo de até ~140 caracteres (a primeira
// frase), sem repetir a narração do log palavra por palavra nem as pistas, que têm a seção própria.
// Fase 2, item 22: o Diário da Guilda (registrado pelo motor) mostra decisões e quem o herói já conhece.
function desenharDiarioDaGuilda(entradas) {
  const caixa = document.querySelector("#painel-guilda");
  const blocos = [["decisao", "Decisões"], ["npc", "Quem você conhece"]].flatMap(([tipo, titulo]) => {
    const itens = entradas.filter((e) => e.tipo === tipo);
    if (!itens.length) return [];
    const lista = document.createElement("ul");
    lista.append(...itens.map((e) => Object.assign(document.createElement("li"), { textContent: e.texto })));
    return [Object.assign(document.createElement("h3"), { textContent: titulo }), lista];
  });
  caixa.replaceChildren(...blocos);
  caixa.hidden = !blocos.length;
}

function linhasDoDiario(resumo, pistas) {
  const narrado = [...document.querySelectorAll("#log .narrador")].map((p) => p.textContent.replace(/\s+/g, " ").trim());
  const jaPistas = new Set((pistas || []).map((p) => String(p).trim()));
  const vistos = new Set();
  return String(resumo || "").split("\n").map((linha) => linha.replace(/^\s*-\s*/, "").replace(/\s+/g, " ").trim()).filter(Boolean)
    .map((linha) => {
      if (jaPistas.has(linha)) return "";
      let curta = linha;
      // Linha que repete a narração: fica só a primeira frase dela, como marco do que aconteceu.
      if (linha.length > 140 || narrado.some((texto) => texto.includes(linha))) {
        const frase = linha.match(/^.{20,140}?[.!?…](\s|$)/);
        curta = frase ? frase[0].trim() : linha.slice(0, 137).replace(/\s+\S*$/, "") + "…";
      }
      if (vistos.has(curta)) return "";
      vistos.add(curta);
      return curta;
    }).filter(Boolean);
}

// Folha de baixo (celular): Mapa, Mochila e Diário abrem o painel da missão por cima da narração.
// No computador o painel é a coluna ao lado e a folha não existe (a mesma marcação, outro CSS).
function abrirFolha(abaId, tela = jogoEl) {
  if (abaId) ativarAba(abaId);
  tela.dataset.folha = "aberta";
  tela.querySelector(".folha-fundo").hidden = false;
  const fechar = tela.querySelector(".coluna-painel .folha-fechar");
  if (fechar && fechar.offsetParent !== null) fechar.focus({ preventScroll: true });
}
function fecharFolha(tela = jogoEl) {
  if (!tela || tela.dataset.folha !== "aberta") return;
  delete tela.dataset.folha;
  tela.querySelector(".folha-fundo").hidden = true;
}
// A mesma folha na missão, na campanha em grupo e no duelo (static/tela-jogo.js monta as duas últimas).
document.addEventListener("click", (evento) => {
  const alvo = evento.target.closest(".tela-jogo [data-folha-aba], .tela-jogo [data-folha-fechar]");
  if (!alvo) return;
  const tela = alvo.closest(".tela-jogo");
  if (alvo.dataset.folhaAba) abrirFolha(alvo.dataset.folhaAba, tela);
  else fecharFolha(tela);
});
window.rpgFolhaJogo = { abrir: abrirFolha, fechar: fecharFolha };
window.rpgAtivarAba = ativarAba;
// Altura da barra de ação: o cartão de dicas flutua logo acima dela, sem empurrar o "Agir".
if (window.ResizeObserver) {
  new ResizeObserver(([entrada]) => {
    document.querySelector("#jogo .coluna-log").style.setProperty("--acao-altura", Math.round(entrada.target.offsetHeight) + "px");
  }).observe(document.querySelector("#acao"));
}
// Reteste 10/12 · 02: o campo de ação fica sempre inteiro na tela do celular. Quando a coluna da cena não cabe
// (combate, 2 linhas de sugestões, tela baixa), ela rola como um todo e a ação fica presa embaixo (ux.css); aqui
// a coluna vai até o fim, para a última narração ficar logo acima do campo. Com o teclado aberto, a aventura
// passa a ter a altura da parte visível da tela (--vv-altura) e só mostra a narração e a ação (data-teclado).
function colunaAteOFim() {
  const coluna = document.querySelector("#jogo .coluna-log");
  if (!coluna || !jogoEl || jogoEl.hidden) return;
  if (coluna.scrollHeight > coluna.clientHeight + 1) coluna.scrollTop = coluna.scrollHeight;
}
if (window.ResizeObserver) {
  const observar = new ResizeObserver(() => colunaAteOFim());
  ["#jogo .coluna-log", "#cena-combate", "#acao", "#log"].forEach((sel) => { const el = document.querySelector(sel); if (el) observar.observe(el); });
}
if (window.MutationObserver && document.querySelector("#log")) {
  new MutationObserver(() => colunaAteOFim()).observe(document.querySelector("#log"), { childList: true });
}
let alturaSemTeclado = window.innerHeight;
function acompanharTeclado() {
  const vv = window.visualViewport;
  const ativo = document.activeElement;
  const digitando = !!ativo && ativo.matches && ativo.matches("textarea, input:not([type=checkbox]):not([type=radio]):not([type=button]):not([type=submit])");
  const altura = vv ? vv.height : window.innerHeight;
  if (!digitando) alturaSemTeclado = Math.max(window.innerHeight, altura);
  const teclado = digitando && altura < alturaSemTeclado * 0.8;
  if (teclado) {
    document.documentElement.style.setProperty("--vv-altura", Math.round(altura) + "px");
    document.body.dataset.teclado = "";
  } else {
    document.documentElement.style.removeProperty("--vv-altura");
    delete document.body.dataset.teclado;
  }
  colunaAteOFim();
}
if (window.visualViewport) window.visualViewport.addEventListener("resize", acompanharTeclado);
window.addEventListener("resize", acompanharTeclado);
document.addEventListener("focusin", acompanharTeclado);
document.addEventListener("focusout", () => setTimeout(acompanharTeclado, 50));
document.addEventListener("keydown", (evento) => {
  // As três telas de jogo (missão, mesa em grupo, duelo) fecham o painel do herói com Esc.
  const telaAberta = document.querySelector('.tela-jogo[data-folha="aberta"]');
  if (evento.key === "Escape" && telaAberta && !document.querySelector("dialog[open]")) fecharFolha(telaAberta);
});

function preencherPainel(mundo, resumo, ficha) {
  mundoAtual = mundo;
  resumoSagaAtual = resumo || "";
  atualizarEstadoMissao(mundo);
  atualizarCena(mundo, resumo);
  atualizarFimMissao(mundo);
  const npcs = document.querySelector("#npcs");
  npcs.replaceChildren();
  (mundo.npcs || []).forEach((npc) => {
    if (!npc || !npc.nome) return;
    // Chip com a inicial (avatar), o nome e "Falar". A marca "presente" vem do motor (a mesma lista de
    // presentes que o narrador recebe): quem está fora de cena aparece apagado e sem "Falar".
    const item = document.createElement("li");
    item.className = "npc-chip";
    const fora = npc.presente === false;
    item.dataset.presente = fora ? "false" : "true";
    const avatar = document.createElement("span");
    avatar.className = "npc-avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.textContent = npc.nome.trim().charAt(0).toUpperCase();
    const nome = document.createElement("span");
    nome.className = "npc-nome";
    nome.textContent = npc.nome + (fora ? " (fora de cena)" : "");
    if (npc.notas) nome.title = npc.notas;
    item.append(avatar, nome);
    if (!fora) {
      const falar = document.createElement("button");
      falar.type = "button";
      falar.className = "npc-falar";
      falar.textContent = "Falar";
      falar.setAttribute("aria-label", "Falar com " + npc.nome);
      falar.addEventListener("click", () => {
        fecharFolha();
        const campo = document.querySelector("#texto");
        envioDeAcao.preencher("Falo com " + npc.nome + ": ");
        campo.focus();
        campo.setSelectionRange(campo.value.length, campo.value.length);
      });
      item.append(falar);
    }
    npcs.append(item);
  });
  if (!npcs.childElementCount) {
    const item = document.createElement("li");
    item.textContent = "Nenhum NPC conhecido.";
    npcs.append(item);
  }
  preencherVitais(mundo);
  // Inventário: desenha o estado oficial; equipar, usar e descartar passam pelas rotas do motor.
  const inventario = ficha && ficha.detalhamento && ficha.detalhamento.inventario;
  const caido = Boolean(mundo) && mundo.vida != null && !missaoEncerrada(mundo) && Number(mundo.vida) <= 0;
  if (window.rpgInventario && inventario) {
    rpgInventario.renderizar(document.querySelector("#inventario-missao"), {
      inventario,
      bloqueado: missaoEncerrada(mundo),
      // Caído a 0 PV (SRD 5.2): não bebe a poção sozinho; no lugar do "Usar", o motivo e o caminho.
      avisoUsar: caido ? "Você está caído e não consegue usar itens sozinho. Com 3 sucessos contra a morte fica estável e se levanta com 1 PV." : "",
      titulo: ficha.nome ? ficha.nome + (ficha.arquetipo ? " · " + ficha.arquetipo : "") : "",
      // Bug 16 (15/12): em combate, o detalhe do item diz por que não dá para trocar, em vez de esconder o botão.
      avisoTroca: inimigosEmCombate(mundo).length ? "Em combate, só Usar: trocar o equipamento fica para depois da luta, ou para a cidade." : "",
      // Preparar antes, usar durante (plano de 15/12): no combate, só consumíveis; trocar equipamento fica para depois.
      acoes: inimigosEmCombate(mundo).length ? { usar: caido ? null : (nome) => acaoMissao("/usar", { item: nome }) } : {
        equipar: (nome) => alterarEquipamento("equipar", { nome }),
        desequipar: (slot) => alterarEquipamento("desequipar", { slot }),
        usar: caido ? null : (nome) => acaoMissao("/usar", { item: nome }),
        descartar: (nome) => acaoMissao("/descartar", { item: nome }),
      },
    });
  }
  desenharTecnicasDaMissao(mundo, ficha);
  // Diário: "Pistas achadas" (as 3 últimas + "ver todas") e os objetivos da história (static/pontos.js).
  const pistas = document.querySelector("#painel-pistas");
  pistas.replaceChildren();
  const diarioPistas = rpgPontos.pistasDoDiario(mundo, pistasTodasAbertas);
  diarioPistas.visiveis.forEach((texto) => {
    const item = document.createElement("li");
    item.textContent = texto;
    pistas.append(item);
  });
  const verTodas = document.querySelector("#painel-pistas-todas");
  verTodas.hidden = !diarioPistas.escondidas && !pistasTodasAbertas;
  verTodas.textContent = pistasTodasAbertas ? "Ver só as últimas" : "Ver todas (" + diarioPistas.total + ")";
  document.querySelector("#painel-pistas-vazio").hidden = pistas.childElementCount > 0;
  const abertos = rpgPontos.emAberto(mundo);
  const abertosLista = document.querySelector("#painel-abertos");
  abertosLista.replaceChildren();
  abertos.itens.forEach((p) => {
    const item = document.createElement("li");
    item.dataset.estado = p.estado;
    const marca = document.createElement("span");
    marca.className = "ponto-marca";
    marca.setAttribute("aria-hidden", "true");
    marca.textContent = p.marca;
    item.append(marca, document.createTextNode(" " + p.texto));
    if (p.estado === "oculto") item.setAttribute("aria-label", p.texto + " (ainda não encontrado)");
    abertosLista.append(item);
  });
  document.querySelector("#painel-abertos-titulo").textContent = abertos.titulo;
  document.querySelector("#painel-abertos-titulo").hidden = !abertos.titulo;
  abertosLista.hidden = !abertos.itens.length;
  desenharDiarioDaGuilda(mundo.diarioGuilda || []);
  // A grande pergunta desta história (app/ganchos.py) e as perguntas que outras histórias deixaram.
  const pergunta = (mundo.gancho && mundo.gancho.pergunta) || "";
  document.querySelector("#painel-pergunta").textContent = pergunta;
  document.querySelector("#painel-pergunta").hidden = !pergunta;
  document.querySelector("#painel-pergunta-titulo").hidden = !pergunta;
  carregarPerguntasEmAberto(ficha || fichaAtual, missaoEncerrada(mundo));
  const diario = document.querySelector("#diario");
  diario.replaceChildren();
  linhasDoDiario(resumo, mundo.pistas || []).forEach((linha, indice) => {
    const item = document.createElement("li");
    item.dataset.passo = String(indice + 1);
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
// Antes de cumprir (missões antigas, sem o campo "objetivo" vindo do servidor).
const MARCOS_OBJETIVOS = {
  causaDescoberta: "Investigar o farol",
  guardiaoDerrotado: "Passar pelo Guardião",
  escolhaFinal: "Decidir o destino da caixa",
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
  const alvoMapa = document.querySelector("#missao-mapa");
  const bussola = document.querySelector("#missao-bussola");
  mapaMissaoAtual = mundo.mapa || null;
  if (mundo.mapa && window.rpgMapa) {
    // Bússola (celular): contador de objetivos; o mapa em tela cheia acompanha a missão.
    const objetivos = mundo.mapa.nos.filter((n) => n.tipo === "objetivo");
    const feitos = objetivos.filter((n) => n.estado === "concluido").length;
    bussola.querySelector(".mp-bussola-contador").textContent = feitos + "/" + objetivos.length;
    document.querySelectorAll("#jogo [data-contador-mapa]").forEach((el) => { el.textContent = feitos + "/" + objetivos.length; });
    bussola.setAttribute("aria-label", "Abrir o mapa da missão: " + feitos + " de " + objetivos.length + " objetivos");
    bussola.hidden = false;
    rpgMapa.atualizarTelaCheia(mundo.mapa);
    // Celular: miniatura só de leitura (não briga com a rolagem da página) e "Abrir mapa" em tela cheia.
    // Computador: o mapa interativo aqui, com os controles fora da arte, e "Ver em tela cheia".
    const celular = window.matchMedia && matchMedia("(max-width: 40rem)").matches;
    document.querySelector("#missao-mapa-tela").textContent = celular ? "Abrir mapa" : "Ver em tela cheia";
    const modo = celular ? "leitura" : "interativo";
    document.querySelector("#missao-mapa-tela").hidden = false;
    if (alvoMapa.dataset.reservado) { delete alvoMapa.dataset.reservado; delete alvoMapa.dataset.modo; alvoMapa.replaceChildren(); }
    if (alvoMapa.dataset.modo !== modo || !rpgMapa.atualizar(alvoMapa, mundo.mapa)) {
      rpgMapa.montar({ alvo: alvoMapa, dados: mundo.mapa, somenteLeitura: celular, onAcao: irParaNoMapa, reduzirMovimento: window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches });
      alvoMapa.dataset.modo = modo;
    }
    marcos.hidden = true;
    return;
  }
  if (window.rpgMapa) rpgMapa.destruir(alvoMapa);
  // O mapa não some: o espaço fica reservado e diz isso (decisão do Erick, plano de 15/12).
  if (!alvoMapa.dataset.reservado) {
    const titulo = document.createElement("p");
    titulo.className = "tj-mapa-titulo";
    titulo.textContent = "Mapa";
    const nota = document.createElement("p");
    nota.className = "muted";
    nota.textContent = "Esta missão ainda não tem mapa. O espaço fica reservado para ele.";
    alvoMapa.replaceChildren(titulo, nota);
    // Fase 2, item 12: sem mapa nesta peça, nada do mapa da peça anterior fica na tela (o "2/3" velho).
    document.querySelectorAll("#jogo [data-contador-mapa]").forEach((el) => { el.textContent = ""; });
    alvoMapa.dataset.reservado = "true";
    delete alvoMapa.dataset.modo;
  }
  document.querySelector("#missao-mapa-tela").hidden = true;
  bussola.hidden = true;
  marcos.hidden = false;
  const progresso = mundo.progressoConclusao || {};
  const legado = { causa_descoberta: "causaDescoberta", guardiao_derrotado: "guardiaoDerrotado", escolha_final: "escolhaFinal" };
  const lista = (mundo.marcosConclusao && mundo.marcosConclusao.length)
    ? mundo.marcosConclusao
    : (mundo.marcosConclusaoRequeridos || []).filter((marco) => legado[marco]).map((marco) => ({ id: legado[marco], rotulo: MARCOS_ROTULOS[legado[marco]] }));
  // Fase 2, item 3: os feitos na ordem do evento (marcosOrdem, gravada pelo motor); os que faltam, na do roteiro.
  const ordem = (mundo.marcosOrdem || []).map((m) => m.id);
  const posicao = (m) => (progresso[m.id] && ordem.includes(m.id)) ? ordem.indexOf(m.id) : (progresso[m.id] ? ordem.length : ordem.length + 1);
  lista.slice().sort((a, b) => posicao(a) - posicao(b)).forEach((marco) => {
    const chave = marco.id;
    const item = document.createElement("li");
    const feito = Boolean(progresso[chave]);
    const pulado = feito && typeof progresso[chave] === "string" && progresso[chave].indexOf("pulado") === 0;
    item.dataset.feito = feito ? "true" : "false";
    if (pulado) {
      item.dataset.pulado = "true";
      item.textContent = (marco.rotulo || MARCOS_ROTULOS[chave] || chave) + ": pulado";
      marcos.append(item);
      return;
    }
    // Cumprido: o resultado no passado (com a marca de feito). Antes: o objetivo, com a caixa vazia.
    const rotuloFeito = marco.rotulo || MARCOS_ROTULOS[chave] || chave;
    // Desfecho ou recusa do motor: "Falta: <rótulo> — <como>" (static/desfecho.js).
    const falta = !feito && window.rpgDesfecho ? rpgDesfecho.faltaDoMarco(mundo, marco) : "";
    item.textContent = feito
      ? rotuloFeito + (typeof progresso[chave] === "string" && progresso[chave] ? ": " + progresso[chave] : "")
      : (falta || marco.objetivo || MARCOS_OBJETIVOS[chave] || "A cumprir: " + rotuloFeito);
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

// Campo ainda vazio numa ficha nova: em vez de "não definido", diz como ele se preenche.
const DICAS_CAMPO_VAZIO = {
  "Objetivos pessoais": "o narrador anota os seus objetivos conforme você joga.",
  "Especializações": "aparecem aqui quando o herói se especializa, ao subir de nível.",
  "Traços de personalidade": "aparecem conforme você joga; o narrador anota o jeito do herói.",
  "Características comportamentais": "aparecem conforme você joga.",
  "Motivações": "o narrador anota conforme você joga.",
  "Passado": "o narrador anota conforme você joga.",
  "Procedência": "o narrador anota conforme você joga.",
};

function textoVazio(label, estado) {
  if (estado && estado !== "nao_definido") return label + ": " + rotuloEstado(estado) + ".";
  return label + ": " + (DICAS_CAMPO_VAZIO[label] || "ainda vazio; preenche-se durante a aventura.");
}

function textoCampo(field, label) {
  if (!field) return textoVazio(label);
  if (field.valor != null && field.valor !== "") {
    return label + ": " + field.valor + (field.estado && field.estado !== "nao_definido" ? " · " + rotuloEstado(field.estado) : "") + ".";
  }
  return textoVazio(label, field.estado);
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
      nivel: level,
      racaId: ficha.racaId,
      racaNome: identity.raca || "",
      corpo: ficha.corpo || "",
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
  // Corpo do boneco do inventário (só visual): troca na hora e redesenha a ficha.
  const corpoAtual = ficha.corpo || "masculino";
  document.querySelectorAll('#ficha-aventura-corpo input[name="corpo-aventura"]').forEach((radio) => {
    radio.checked = radio.value === corpoAtual;
    radio.onchange = () => {
      if (!radio.checked) return;
      api("/api/personagens/" + ficha.id + "/corpo", { method: "POST", body: JSON.stringify({ corpo: radio.value }) })
        .then((atualizada) => {
          fichaAtual = atualizada;
          preencherFichaAventura(atualizada, mundo);
          // Inventários já desenhados (missão e cidade) trocam de corpo sem esperar outro pedido.
          ["#inventario-missao", "#cidade-inventario"].forEach((seletor) => rpgInventario.trocarCorpo(document.querySelector(seletor), atualizada.corpo));
          say("Corpo do boneco atualizado.");
        })
        .catch((error) => say(error.message));
    };
  });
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
  desenharTrilhaXp(document.querySelector("#ficha-aventura-xp-trilha"), progress);

  const currentHp = mundo && mundo.vida != null ? mundo.vida : ficha.vida;
  const maxHp = mundo && mundo.vidaMax != null ? mundo.vidaMax : ficha.vidaMax;
  // A linha "PV 8/8" das Estatísticas já diz a vida atual (UX5-02, R12): sem "PV atuais" repetido.
  document.querySelector("#ficha-aventura-vida").hidden = true;
  const currentPe = mundo && mundo.pe != null ? mundo.pe : ficha.peMax;
  const maxPe = mundo && mundo.peMax != null ? mundo.peMax : detail.recursos && detail.recursos.peMax;
  const reserve = detail.recursos && detail.recursos.reserva;
  document.querySelector("#ficha-aventura-pe").textContent =
    "PE: " + (currentPe || 0) + "/" + (maxPe || 0) + (reserve ? " · reserva " + reserve : "");
  const characterSheet = ficha.ficha || {};
  const pending = Boolean(ficha.pendente);
  const valsAsi = {};
  for (const a of detail.atributos || []) if (a.id) valsAsi[a.id] = a.total;
  Object.assign(valsAsi, ficha.atributos);
  let primeiroLivreAsi = "";
  let okAsi = true;
  for (const opcao of asiEl.options) {
    const valor = Number(valsAsi[opcao.value]);
    if (valor !== valor) { okAsi = false; continue; }
    const nomeAsi = opcao.textContent.split(" (")[0];
    if (valor >= 20) {
      opcao.disabled = true;
      opcao.textContent = nomeAsi + " (máx. 20)";
    } else {
      opcao.disabled = false;
      opcao.textContent = nomeAsi + " (" + valor + ")";
      if (!primeiroLivreAsi) primeiroLivreAsi = opcao.value;
    }
  }
  const todosNoMaximoAsi = pending && okAsi && !primeiroLivreAsi;
  if (primeiroLivreAsi) asiEl.value = primeiroLivreAsi;
  const someAsi = !pending || todosNoMaximoAsi;
  document.querySelector("#subir").hidden = someAsi;
  asiEl.hidden = someAsi;
  asiEl.labels[0].hidden = someAsi;
  document.querySelector("#asi-maximo").hidden = !todosNoMaximoAsi;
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
  // Campo sem nada anotado não vira linha "não definido": some, e uma frase explica o porquê.
  const temValor = (campo) => Boolean(campo && ((campo.valor != null && campo.valor !== "")
    || (Array.isArray(campo.itens) && campo.itens.length)));
  const camposHistoria = [
    ["#ficha-aventura-passado", temValor(story.passado)],
    ["#ficha-aventura-procedencia", temValor(story.procedencia)],
    ["#ficha-aventura-motivacoes", temValor(story.motivacoes)],
    ["#ficha-aventura-historico", recordedHistory.length > 0],
  ];
  camposHistoria.forEach(([seletor, tem]) => { document.querySelector(seletor).hidden = !tem; });
  document.querySelector("#ficha-aventura-historia-vazia").hidden = camposHistoria.some(([, tem]) => tem);
  const currentObjective = story.objetivoAtual || {};
  document.querySelector("#ficha-aventura-objetivo").textContent = currentObjective.valor
    ? "Objetivo atual: " + currentObjective.valor + " · " + rotuloEstado(currentObjective.estado) + "."
    : textoLista(story.objetivos, "Objetivos pessoais");

  const energy = powers.energia || {};
  document.querySelector("#ficha-aventura-energia").textContent =
    energy.fonte
      ? "Energia: " + energy.fonte + " · " + (energy.peMax || 0) + " PE (" + (energy.reserva || "sem reserva") + ")"
      : Number(maxPe) > 0
        ? "Energia: " + maxPe + " PE" + (reserve ? " (reserva " + reserve + ")" : "") + ". Fontes de poder novas aparecem na aba Técnicas do herói."
        : "Energia: sem PE por enquanto. Fontes de poder aparecem na aba Técnicas do herói.";
  document.querySelector("#ficha-aventura-especializacao").textContent =
    textoLista(powers.especializacao, "Especializações");
  const abilities = (powers.habilidadesNivel1 && powers.habilidadesNivel1.itens || []).map((ability) => ({
    nome: ability.nome
      // A escolha ainda não existe no jogo (sem efeito no motor): não é um passo que falta (Fase 0, item 13).
      + (ability.pendente ? " · chega numa próxima atualização" : "")
      + (ability.descricao ? " — " + ability.descricao : ""),
  }));
  preencherLista("#ficha-aventura-habilidades", "#ficha-aventura-habilidades-vazio", abilities);
  const techniques = (powers.tecnicas && powers.tecnicas.itens || []).map((technique) => ({
    nome: (technique.nome || "Técnica") + (technique.disponivel ? " · disponível" : " · registrado; uso não validado pelo motor"),
  }));
  preencherLista("#ficha-aventura-tecnicas", "#ficha-aventura-tecnicas-vazio", techniques);
  // "Técnicas que você leva para a missão", com o custo igual ao da carta e ao que o motor cobra.
  const custos = {};
  ((tecnicasData && tecnicasData.tecnicas) || []).forEach((t) => { custos[t.nome] = t.custoPe; });
  const deck = (powers.deck && powers.deck.itens || []).map((entry) => {
    const nomeTec = typeof entry === "string" ? entry : entry.nome || "Técnica";
    const custo = custos[nomeTec];
    return { nome: nomeTec + (custo === undefined ? "" : custo ? " · " + custo + " PE" : " · grátis (truque)") };
  });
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

  const ordemIniciativa = textoOrdemIniciativa(mundo);
  const stats = (detail.estatisticas || []).map((stat) => {
    if (stat.id === "iniciativa" && ordemIniciativa) {
      // Em combate, a Iniciativa mostra a ordem rolada, não só a fórmula.
      return { ...stat, formula: stat.formula + " · Ordem agora: " + ordemIniciativa };
    }
    if (stat.id !== "pv") return stat;
    return { ...stat, valor: currentHp + "/" + maxHp };
  });
  renderizarDetalhamento({ ...detail, estatisticas: stats }, document.querySelector("#ficha-aventura"));

  const track = document.querySelector("#ficha-aventura-trilha");
  track.replaceChildren();
  // Só o nível atual e o próximo (UX-4): antes a trilha listava os 20, quase todos "bloqueado".
  const trilha = detail.trilhaNiveis || [];
  const atual = trilha.filter((entry) => entry.desbloqueado).reduce((maior, entry) => Math.max(maior, entry.nivel), trilha.length ? trilha[0].nivel : 1);
  trilha.filter((entry) => entry.nivel === atual || entry.nivel === atual + 1).forEach((entry) => {
    const item = document.createElement("li");
    item.dataset.unlocked = entry.desbloqueado ? "true" : "false";
    item.dataset.posicao = entry.nivel === atual ? "atual" : "proximo";
    item.textContent = (entry.nivel === atual ? "Agora · nível " : "Próximo · nível ") + entry.nivel;
    (entry.marcos || []).forEach((milestone) => {
      const description = document.createElement("small");
      description.textContent = milestone.nome + ": " + milestone.descricao
        + (milestone.pendente ? " — chega numa próxima atualização" : "");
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
        : String(entry)).join(", ") + (field.estado && field.estado !== "nao_definido" ? " · " + rotuloEstado(field.estado) : "") + ".";
  }
  return textoVazio(label, field && field.estado);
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

document.querySelector("#ficha-abrir-inventario").addEventListener("click", () => {
  // A ficha é um diálogo: fecha e leva o jogador à aba Inventário da mesa.
  const ficha = document.querySelector("#ficha-aventura");
  if (ficha.open) ficha.close();
  abrirFolha("tab-inventario");
  if (jogoEl.dataset.folha !== "aberta" || getComputedStyle(document.querySelector("#coluna-painel")).position !== "fixed") {
    const aba = document.querySelector("#tab-inventario");
    aba.focus();
    document.querySelector("#painel-inventario").scrollIntoView({ block: "start" });
  }
});

// Rumo grátis: o motor escreve uma dica no log (sem IA e sem gastar turno), 1 a cada 3 turnos.
async function pedirRumo() {
  if (!sagaId) return;
  try {
    const data = await api("/api/sagas/" + sagaId + "/rumo", { method: "POST", body: "{}" });
    const lance = novoLance();
    lance.append(paragrafo("rumo", data.texto));
    logEl.append(lance);
    lance.scrollIntoView({ block: "nearest" });
    preencherPainel(data.mundo, resumoSagaAtual, fichaAtual);
  } catch (error) {
    avisarItem(error.message, "erro");
  }
}

async function acaoMissao(caminho, corpo) {
  if (!sagaId) return;
  try {
    const chave = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
    const data = await api("/api/sagas/" + sagaId + caminho, {
      method: "POST",
      body: JSON.stringify(Object.assign({ chave }, corpo)),
    });
    if (fichaAtual && data.detalhamentoFicha) fichaAtual.detalhamento = data.detalhamentoFicha;
    preencherPainel(data.mundo, resumoSagaAtual, fichaAtual);
    avisarItem((data.linhas || []).join(" "), data.ok === false ? "erro" : "ok");
  } catch (error) {
    avisarItem(error.message, "erro");
  }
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
    avisarItem((data.linhas || []).join(" "), data.ok === false ? "erro" : "ok");
  } catch (error) {
    avisarItem(error.message, "erro");
  }
}

// A mesa em grupo (static/grupo.js) abre a mesma ficha da missão, com o mundo do seu herói na mesa.
window.rpgFichaAventura = (ficha, mundo) => {
  preencherFichaAventura(ficha, mundo);
  document.querySelector("#ficha-aventura").showModal();
};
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
  // Várias abas podem mostrar o mesmo painel (as quatro de Runas da Loja): o painel aparece se a
  // aba escolhida apontar para ele.
  const abas = [...lista.querySelectorAll("[role=tab]")];
  const alvo = escolhida ? escolhida.getAttribute("aria-controls") : "";
  abas.forEach((tab) => tab.setAttribute("aria-selected", tab.id === id ? "true" : "false"));
  abas.forEach((tab) => {
    const painel = document.getElementById(tab.getAttribute("aria-controls"));
    painel.hidden = painel.id !== alvo;
    if (painel.id === alvo) painel.setAttribute("aria-labelledby", id);
  });
}

document.querySelectorAll("[role=tab]").forEach((tab) => {
  tab.addEventListener("click", () => ativarAba(tab.id));
});

// Técnicas no celular é uma tela própria (sem a lista de heróis em cima): ao abrir, começa do topo,
// com a mão à vista. "Voltar" devolve à aba de onde veio.
let abaAntesDasTecnicas = "hub-tab-mochila";
document.querySelectorAll("#hub [role=tab]").forEach((tab) => {
  tab.addEventListener("click", () => {
    if (tab.id !== "hub-tab-tecnicas") { abaAntesDasTecnicas = tab.id; return; }
    if (window.matchMedia && window.matchMedia("(max-width: 40rem)").matches) {
      const painel = document.querySelector("#hub-painel-tecnicas");
      if (painel) painel.scrollIntoView({ block: "start" });
    }
  });
});

// Telas do lobby (Heróis, Saga, Aventuras, Duelos): uma visível por vez, como num jogo.
// Celular: na tela cheia de Técnicas, tocar de novo em "Heróis" na barra de baixo sai dela.
document.querySelector("#tela-tab-herois").addEventListener("click", () => {
  const tecnicas = document.querySelector("#hub-tab-tecnicas");
  if (!tecnicas || tecnicas.getAttribute("aria-selected") !== "true") return;
  if (!window.matchMedia || !window.matchMedia("(max-width: 40rem)").matches) return;
  const volta = document.querySelector("#tecnicas-hub .tec-voltar");
  if (volta) volta.click();
});

function irParaTela(nome) {
  const aba = document.getElementById("tela-tab-" + nome);
  if (!aba) return;
  ativarAba(aba.id);
  try { localStorage.setItem("lobbyTela", nome); } catch (erro) { /* sem armazenamento */ }
  const lobby = document.querySelector("#lobby");
  if (lobby.getBoundingClientRect().top < 0) lobby.scrollIntoView({ block: "start" });
}
window.irParaTela = irParaTela;
// Select de herói com uma opção só (UX-3): some, e no lugar fica a frase "Com <herói>".
// Com duas ou mais opções, volta ao normal. Vale para Duelos (amistoso e ranqueada) e Aventuras.
function selecaoUnica(select) {
  if (!select) return;
  const rotulo = select.id ? document.querySelector(`label[for="${select.id}"]`) : null;
  let frase = select.nextElementSibling && select.nextElementSibling.classList.contains("selecao-unica")
    ? select.nextElementSibling : null;
  const unica = select.options.length === 1;
  if (unica && !frase) {
    frase = document.createElement("p");
    frase.className = "selecao-unica";
    select.after(frase);
  }
  select.hidden = unica;
  if (rotulo) rotulo.hidden = unica;
  if (frase) {
    frase.hidden = !unica;
    frase.textContent = unica ? "Com " + select.options[0].textContent : "";
  }
}
window.rpgSelecaoUnica = selecaoUnica;
document.querySelectorAll("#lobby .lobby-abas [role=tab]").forEach((aba) => {
  aba.addEventListener("click", () => irParaTela(aba.dataset.tela));
});
try {
  // As abas Saga e Campanha moram em Aventuras: quem parou nelas volta para lá.
  const salva = (localStorage.getItem("lobbyTela") || "").replace(/^(saga|grupo)$/, "aventuras");
  if (salva && salva !== "herois" && document.getElementById("tela-tab-" + salva)) ativarAba("tela-tab-" + salva);
  if (salva === "aventuras") painelAventuras().catch(() => {});
} catch (erro) { /* sem armazenamento */ }
// Fase 1d: "Ficha" abre a ficha privada do herói (a mesma da missão); o perfil público fica no Rankings.
document.querySelector("#hub-perfil").addEventListener("click", () => {
  if (cidadePersonagemId) import("/static/grupo-ferramentas.js?v=6").then((m) => m.abrirFichaDe(cidadePersonagemId)).catch((e) => say(e.message));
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

// =====================================================================
// Aventura: cena, lances (jogada → resultado do motor → narração → consequências).
// Tudo vem do texto salvo e do estado do mundo; nada é inventado na tela.
// =====================================================================
// ⓘ (explicação da primeira vez) e ▲ (subida de nível) também são linhas do motor.
const GLIFO_MECANICA = /^\s*(?:⚔️|⚔︎|⚔|🛡️|🛡|◈|🎲|⚂|✨|◆|💀|☠︎|☠|🎯|◎|👁️|👁|◉|🔥|✷|💨|≋|⚡|↯|ⓘ|▲)/u;
const DESFECHOS_BONS = new Set(["acerto", "sucesso", "crítico", "sem testemunhas"]);
const DESFECHOS_RUINS = new Set(["errou", "erro", "falha", "visto", "duas falhas"]);

function ehLinhaMecanica(linha) {
  return GLIFO_MECANICA.test(linha);
}

// Aviso do motor de que um NPC não está na cena para ouvir. Vai no estilo de citação do log
// (o mesmo das falas), sem emoji; o prefixo 🗣️ de turnos antigos é retirado.
const FALA_SEM_ALCANCE = /^\s*(?:\u{1F5E3}\u{FE0F}?\s*)?(\S.* não está aqui para ouvir você.*)$/u;
function ehFalaDoMotor(linha) {
  return FALA_SEM_ALCANCE.test(linha);
}
function falaDoMotor(linha) {
  const p = document.createElement("p");
  p.className = "narrador fala";
  p.textContent = linha.match(FALA_SEM_ALCANCE)[1].trim();
  return p;
}

function linhaMecanica(linha, inverter = false) {
  const li = document.createElement("li");
  const texto = semEmoji(linha.trim());
  const glifo = texto.match(/^\S+/);
  const resto = glifo ? texto.slice(glifo[0].length).trim() : texto;
  // Linha que começa com o escudo é o inimigo agindo contra você: o "acerto" dele é ruim para você.
  const contraVoce = /^\s*(?:🛡|◈)/u.test(linha);
  const marca = document.createElement("span");
  marca.className = "glifo";
  marca.setAttribute("aria-hidden", "true");
  marca.textContent = glifo ? glifo[0] : "·";
  const corpo = document.createElement("span");
  corpo.className = "linha";
  const partes = resto.split(" — ");
  let efeito = "neutro";
  if (partes.length > 1) {
    const depois = partes.slice(1).join(" — ");
    const palavra = (depois.match(/^[^·(.,]+/) || [""])[0].trim();
    const chave = palavra.toLowerCase();
    if (DESFECHOS_BONS.has(chave)) efeito = contraVoce ? "ruim" : "bom";
    else if (DESFECHOS_RUINS.has(chave)) efeito = contraVoce ? "bom" : "ruim";
    corpo.append(partes[0] + " — ");
    const destaque = document.createElement("strong");
    destaque.className = "desfecho";
    destaque.textContent = palavra;
    corpo.append(destaque, depois.slice(palavra.length));
  } else {
    corpo.textContent = resto;
  }
  // No duelo, a jogada do oponente é escrita do ponto de vista dele: o "acerto" dele é ruim para você.
  if (inverter && efeito !== "neutro") efeito = efeito === "bom" ? "ruim" : "bom";
  li.dataset.efeito = efeito;
  if (contraVoce) li.dataset.lado = "inimigo";
  li.append(marca, corpo);
  return li;
}

function nomesParaRealce() {
  const nomes = new Set();
  const mundo = mundoAtual || {};
  (mundo.npcs || []).forEach((npc) => npc && npc.nome && nomes.add(npc.nome));
  (mundo.inimigos || []).forEach((inimigo) => inimigo && inimigo.nome && nomes.add(inimigo.nome));
  if (fichaAtual && fichaAtual.nome) nomes.add(fichaAtual.nome);
  const lugar = mundo.local || mundo.lugar;
  if (lugar) String(lugar).split(",").forEach((parte) => parte.trim() && nomes.add(parte.trim()));
  return [...nomes].filter((nome) => nome.length >= 3).sort((a, b) => b.length - a.length);
}

function escaparRegex(texto) {
  return texto.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

// Nomes de personagens e lugares ganham um realce discreto (versalete), sem HTML vindo do texto.
function textoComRealce(texto, nomes) {
  const frag = document.createDocumentFragment();
  if (!nomes.length) {
    frag.append(texto);
    return frag;
  }
  const padrao = new RegExp("(" + nomes.map(escaparRegex).join("|") + ")", "g");
  let ultimo = 0;
  texto.replace(padrao, (achado, _grupo, indice) => {
    if (indice > ultimo) frag.append(texto.slice(ultimo, indice));
    const span = document.createElement("span");
    span.className = "realce";
    span.textContent = achado;
    frag.append(span);
    ultimo = indice + achado.length;
    return achado;
  });
  if (ultimo < texto.length) frag.append(texto.slice(ultimo));
  return frag;
}

// Linha técnica de deslocamento ("Zona: perto → corpo."): o narrador já conta o movimento,
// e o painel mostra a zona atual. Não vai para o log do jogador.
const LINHA_ZONA = /^\s*Zona: (?:corpo|perto|longe) → (?:corpo|perto|longe)\b.*$/u;
// Linha do teste que a mesa de dados já mostrou no placar ("⚂ Percepção: 18 + 1 + 2 proficiência = 21 vs CD 15 — sucesso").
const LINHA_TESTE = /^\s*(?:🎲|⚂)\s[^:]+: \d[^=]* = -?\d+ vs CD \d+ — /u;
// Fase 0 (dado peça única): a linha do seu ataque ("⚔️ Ataque: 14 + 5 = 19 vs CA 15 — acerto · dano …",
// "⚔️ 2º ataque: …", "⚔️ Ataque: 20 natural — crítico …") também já está no cartão da mesa.
const LINHA_ATAQUE = /^\s*(?:⚔️|⚔︎|⚔)\s?[^:]+: (?:-?\d+ \+ -?\d+ = -?\d+ vs CA \d+|20 natural) — /u;
// opcoes.semLinhaDoTeste: quantas linhas da sua rolagem a mesa já mostrou (true vale 1). Saem do
// registro deste turno ao vivo, para o resultado aparecer uma vez só; no histórico recarregado elas voltam.
function linhasVisiveis(linhas, opcoes = {}) {
  let ocultar = opcoes.semLinhaDoTeste === true ? 1 : Number(opcoes.semLinhaDoTeste) || 0;
  return linhas.filter((linha) => {
    if (LINHA_ZONA.test(linha)) return false;
    if (ocultar > 0 && (LINHA_TESTE.test(linha) || LINHA_ATAQUE.test(linha))) {
      ocultar -= 1;
      return false;
    }
    return true;
  });
}

function renderizarNarracao(texto, opcoes = {}) {
  const frag = document.createDocumentFragment();
  const inverter = Boolean(opcoes.inverter);
  const linhas = linhasVisiveis(String(texto || "").split("\n"), opcoes);
  const mecanica = [];
  const falasMotor = [];
  let inicioProsa = 0;
  // As linhas do motor vêm primeiro; a narração começa depois delas.
  while (inicioProsa < linhas.length
    && (ehLinhaMecanica(linhas[inicioProsa]) || ehFalaDoMotor(linhas[inicioProsa]) || !linhas[inicioProsa].trim())) {
    const linha = linhas[inicioProsa];
    if (ehFalaDoMotor(linha)) falasMotor.push(linha);
    else if (linha.trim()) mecanica.push(linha);
    inicioProsa += 1;
  }
  // Cena → combate: uma linha curta antes da iniciativa, para a virada não ser brusca.
  if (mecanica.some((linha) => /^\s*(?:🎲|⚂)\s*Iniciativa/u.test(linha))) {
    const aviso = document.createElement("p");
    aviso.className = "combate-comeca";
    aviso.textContent = "Um combate começa!";
    frag.append(aviso);
  }
  if (mecanica.length) {
    const ul = document.createElement("ul");
    ul.className = "mecanica";
    ul.setAttribute("aria-label", "Resultado do motor");
    mecanica.forEach((linha) => ul.append(linhaMecanica(linha, inverter)));
    frag.append(ul);
  }
  if (falasMotor.length) {
    const div = document.createElement("div");
    div.className = "prosa";
    falasMotor.forEach((linha) => div.append(falaDoMotor(linha)));
    frag.append(div);
  }
  const prosa = linhas.slice(inicioProsa).join("\n").trim();
  if (prosa) {
    const nomes = opcoes.nomes || nomesParaRealce();
    const div = document.createElement("div");
    div.className = "prosa";
    prosa.split(/\n\s*\n/).forEach((bloco) => {
      const trecho = semEmoji(bloco.trim());
      if (!trecho) return;
      // Linhas mecânicas soltas no meio da narração também viram resultado do motor.
      if (trecho.split("\n").every(ehLinhaMecanica)) {
        const ul = document.createElement("ul");
        ul.className = "mecanica";
        trecho.split("\n").forEach((linha) => ul.append(linhaMecanica(linha, inverter)));
        div.append(ul);
        return;
      }
      const p = document.createElement("p");
      p.className = /^[—–"“«]/.test(trecho) ? "narrador fala" : "narrador";
      p.append(textoComRealce(trecho, nomes));
      div.append(p);
    });
    frag.append(div);
  }
  return frag;
}

function novoLance() {
  const lance = document.createElement("article");
  lance.className = "lance";
  return lance;
}

function paragrafoJogador(texto) {
  const p = document.createElement("p");
  p.className = "jogador";
  const rotulo = document.createElement("span");
  rotulo.className = "jogador-rotulo";
  rotulo.textContent = "Sua jogada";
  p.append(rotulo, document.createTextNode(semEmoji(texto)));
  return p;
}

function renderizarHistorico(mensagens) {
  logEl.replaceChildren();
  let lance = null;
  mensagens.forEach((mensagem) => {
    if (mensagem.papel === "player") {
      lance = novoLance();
      lance.append(paragrafoJogador(mensagem.texto));
      logEl.append(lance);
      return;
    }
    if (!lance || lance.querySelector(".prosa, .mecanica")) {
      lance = novoLance();
      logEl.append(lance);
    }
    lance.append(renderizarNarracao(mensagem.texto));
  });
}

// Consequências: compara o mundo antes e depois da jogada.
function consequenciasDoTurno(antes, depois) {
  const lista = [];
  if (!antes || !depois) return lista;
  const vidaAntes = Number(antes.vida);
  const vidaDepois = Number(depois.vida);
  if (Number.isFinite(vidaAntes) && Number.isFinite(vidaDepois) && vidaAntes !== vidaDepois) {
    lista.push({ efeito: vidaDepois > vidaAntes ? "bom" : "ruim", texto: "Vida " + vidaAntes + " → " + vidaDepois + "/" + (depois.vidaMax || "?") });
  }
  const peAntes = Number(antes.pe ?? antes.energia);
  const peDepois = Number(depois.pe ?? depois.energia);
  if (depois.peMax && Number.isFinite(peAntes) && Number.isFinite(peDepois) && peAntes !== peDepois) {
    lista.push({ efeito: "neutro", texto: "PE " + peAntes + " → " + peDepois + "/" + depois.peMax });
  }
  const pistasAntes = new Set(antes.pistas || []);
  (depois.pistas || []).filter((pista) => !pistasAntes.has(pista)).forEach((pista) => {
    lista.push({ efeito: "bom", texto: "Nova pista: " + pista });
  });
  const itensAntes = (antes.inventario || []).slice();
  (depois.inventario || []).forEach((item) => {
    const indice = itensAntes.indexOf(item);
    if (indice >= 0) itensAntes.splice(indice, 1);
    else lista.push({ efeito: "bom", texto: "Na mochila: " + item });
  });
  itensAntes.forEach((item) => lista.push({ efeito: "neutro", texto: "Saiu da mochila: " + item }));
  const condAntes = new Set(antes.condicoes || []);
  (depois.condicoes || []).filter((cond) => !condAntes.has(cond)).forEach((cond) => {
    lista.push({ efeito: cond === "escondido" ? "bom" : "ruim", texto: "Condição: " + nomeDaCondicao(cond) });
  });
  const progressoAntes = antes.progressoConclusao || {};
  const progressoDepois = depois.progressoConclusao || {};
  (depois.marcosConclusao || []).forEach((marco) => {
    if (progressoDepois[marco.id] && !progressoAntes[marco.id]) {
      lista.push({ efeito: "bom", texto: "Marco " + (/^(pul|cont)/.test(progressoDepois[marco.id]) ? "pulado: " : "cumprido: ") + (marco.rotulo || marco.id) });
    }
  });
  const inimigosAntes = new Map((antes.inimigos || []).map((inimigo) => [inimigo.id, inimigo]));
  (depois.inimigos || []).forEach((inimigo) => {
    const anterior = inimigosAntes.get(inimigo.id);
    if (!anterior) return;
    const caiu = (Number(inimigo.vida) <= 0 || inimigo.superado) && !(Number(anterior.vida) <= 0 || anterior.superado);
    if (caiu) lista.push({ efeito: "bom", texto: inimigo.nome + (inimigo.superado ? " foi superado." : " caiu.") });
    else if (Number(inimigo.vida) !== Number(anterior.vida)) {
      lista.push({
        efeito: Number(inimigo.vida) < Number(anterior.vida) ? "bom" : "ruim",
        texto: inimigo.nome + ": " + anterior.vida + " → " + inimigo.vida + "/" + inimigo.vidaMax + " PV",
      });
    }
  });
  if ((antes.objetivoStatus || "ativa") !== (depois.objetivoStatus || "ativa")) {
    lista.push({ efeito: depois.objetivoStatus === "concluida" ? "bom" : "neutro", texto: "Missão: " + rotuloStatusMissao(depois.objetivoStatus) });
  }
  return lista;
}

function rotuloStatusMissao(status) {
  return ({ ativa: "em andamento", concluida: "concluída", falhou: "falhou", abandonada: "abandonada", desviada: "desviada do roteiro" })[status] || status;
}

function blocoConsequencias(lista) {
  if (!lista.length) return null;
  const ul = document.createElement("ul");
  ul.className = "consequencias";
  ul.setAttribute("aria-label", "Consequências da jogada");
  lista.forEach((item) => {
    const li = document.createElement("li");
    li.dataset.efeito = item.efeito;
    if (/^Na mochila: /.test(item.texto)) li.dataset.tipo = "item";
    li.style.setProperty("--ordem", String(ul.childElementCount));
    li.textContent = item.texto;
    ul.append(li);
  });
  return ul;
}

function inimigosEmCombate(mundo) {
  return ((mundo && mundo.inimigos) || []).filter((inimigo) => {
    const vida = Number(inimigo.vida || 0);
    if (vida <= 0 || inimigo.superado) return false;
    const ferido = vida < Number(inimigo.vidaMax || vida);
    return inimigo.ativo !== false || ferido;
  });
}

function barraPequena(valor, maximo, rotulo) {
  const barra = document.createElement("span");
  barra.className = "barra-vida barra-pequena";
  barra.setAttribute("role", "meter");
  barra.setAttribute("aria-label", rotulo);
  barra.setAttribute("aria-valuemin", "0");
  barra.setAttribute("aria-valuemax", String(maximo));
  barra.setAttribute("aria-valuenow", String(valor));
  const cheio = document.createElement("span");
  cheio.style.width = Math.max(0, Math.min(100, (valor / Math.max(1, maximo)) * 100)) + "%";
  barra.append(cheio);
  return barra;
}

// Trilha de XP: barra do nível atual ao próximo, com os dois números nas pontas.
function desenharTrilhaXp(host, progresso) {
  if (!host) return;
  host.replaceChildren();
  const temProximo = progresso && progresso.xpProximoNivel != null;
  host.hidden = !temProximo;
  if (!temProximo) return;
  const xp = Number(progresso.xp || 0);
  const alvo = Math.max(1, Number(progresso.xpProximoNivel));
  const inicio = document.createElement("span");
  inicio.className = "xp-ponta";
  inicio.textContent = xp + " XP";
  const fim = document.createElement("span");
  fim.className = "xp-ponta";
  fim.textContent = "Nível " + (progresso.nivelSeguinte || "") + " · " + alvo;
  host.append(inicio, barraPequena(xp, alvo, "XP " + xp + " de " + alvo + " para o nível " + (progresso.nivelSeguinte || "")), fim);
}

function medidorHud(tipo, rotulo, valor, maximo, extra) {
  const caixa = document.createElement("div");
  caixa.className = "hud-medidor";
  caixa.dataset.tipo = tipo;
  const topo = document.createElement("p");
  topo.className = "hud-topo";
  const nome = document.createElement("span");
  nome.className = "hud-rotulo";
  nome.textContent = rotulo;
  const numero = document.createElement("span");
  numero.className = "hud-valor";
  numero.textContent = String(valor);
  const max = document.createElement("span");
  max.className = "hud-max";
  max.textContent = "/" + maximo + (extra ? " · " + extra : "");
  topo.append(nome, numero, max);
  // O número fica dentro da barra (gravura/ux.css); a barra ocupa a largura do bloco.
  caixa.append(barraPequena(valor, maximo, rotulo + " " + valor + " de " + maximo), topo);
  // Mudou desde o último turno: a barra pisca uma vez (subiu ou desceu), sem parágrafo explicando.
  const anterior = hudAnterior[tipo];
  if (anterior != null && anterior !== valor) {
    caixa.dataset.mudou = valor > anterior ? "sobe" : "desce";
    // A barra parte do valor anterior e desliza até o novo (UX-5: animação do HUD; o CSS faz a transição).
    const cheio = caixa.querySelector(".barra-pequena > span");
    const destino = cheio.style.width;
    cheio.style.width = Math.max(0, Math.min(100, (anterior / Math.max(1, maximo)) * 100)) + "%";
    requestAnimationFrame(() => requestAnimationFrame(() => { cheio.style.width = destino; }));
  }
  hudAnterior[tipo] = valor;
  return caixa;
}
const hudAnterior = {};

function etiquetaHud(tipo, texto) {
  const tag = document.createElement("span");
  tag.className = "hud-etiqueta";
  tag.dataset.tipo = tipo;
  tag.textContent = texto;
  return tag;
}

// Nome da condição para a tela. Usa rotuloCondicao quando o motor de condições existir
// (branch feat/motor-condicoes); sem ele, mostra o texto como veio.
function nomeCondicao(alvo, cond) {
  return typeof rotuloCondicao === "function" ? rotuloCondicao(alvo, cond) : cond;
}

// Estado do inimigo em palavra, para quem não lê a barra (e para leitor de tela).
function estadoDoInimigo(vida, maximo) {
  const fracao = vida / Math.max(1, maximo);
  if (vida <= 0) return { id: "caido", nome: "Caído" };
  if (fracao >= 1) return { id: "ileso", nome: "Ileso" };
  if (fracao > 0.5) return { id: "ferido", nome: "Ferido" };
  if (fracao > 0.25) return { id: "muito-ferido", nome: "Muito ferido" };
  return { id: "a-beira", nome: "À beira" };
}

function atualizarCena(mundo, resumo) {
  if (!mundo) return;
  const lugar = mundo.local || mundo.lugar || "";
  const extras = [mundo.quando && mundo.quando !== "depois" ? mundo.quando : "", mundo.procurado ? "procurado " + mundo.procurado + "★" : "", mundo.runas ? mundo.runas + " runas" : ""].filter(Boolean);
  document.querySelector("#cena-local").textContent = (lugar ? lugar : "Lugar desconhecido") + (extras.length ? " · " + extras.join(" · ") : "");
  const objetivo = document.querySelector("#cena-objetivo");
  const status = mundo.objetivoStatus && mundo.objetivoStatus !== "ativa" ? " (" + rotuloStatusMissao(mundo.objetivoStatus) + ")" : "";
  objetivo.textContent = mundo.objetivo ? "Objetivo" + status + ": " + mundo.objetivo : "";

  // HUD da missão: Vida, PE e XP como medidores com número grande, e as condições em selos.
  // Fica preso no alto da coluna ao rolar (gravura.css, "HUD da missão").
  const estado = document.querySelector("#cena-estado");
  estado.replaceChildren();
  // Missão encerrada (derrota, vitória, abandono): o herói sai com a vida cheia (servidor,
  // restaurar_vida). O cabeçalho mostra essa vida, não o PV do último golpe ("1/17 Ferido").
  const encerrada = missaoEncerrada(mundo);
  const vidaMax = Math.max(1, Number(mundo.vidaMax || 1));
  const vida = encerrada ? vidaMax : Number(mundo.vida || 0);
  const critico = !encerrada && vida <= Math.ceil(vidaMax / 4);
  estado.dataset.critico = critico ? "true" : "false";
  const extraVida = encerrada ? "vida cheia ao sair" : (mundo.vidaTemp ? "+" + mundo.vidaTemp + " temp." : "");
  const vidaHud = medidorHud("vida", "Vida", vida, vidaMax, extraVida);
  if (critico) vidaHud.append(etiquetaHud("ferido", "Ferido"));
  estado.append(vidaHud);
  if (mundo.peMax) {
    estado.append(medidorHud("pe", "PE", Number(mundo.pe ?? mundo.energia ?? 0), Number(mundo.peMax)));
  }
  const progresso = (fichaAtual && fichaAtual.detalhamento && fichaAtual.detalhamento.progresso) || null;
  if (progresso && progresso.xpProximoNivel != null) {
    estado.append(medidorHud("xp", "XP", Number(progresso.xp || 0), Number(progresso.xpProximoNivel),
      "até o nível " + (progresso.nivelSeguinte || ""))); // D3: "nível 2" sozinho parecia o nível atual
  }
  // Chamado do Poço: uma linha discreta (static/chamado.js); os objetivos ficam na aba Técnicas.
  const faixaChamado = window.rpgChamado ? rpgChamado.faixaHud(mundo) : "";
  if (faixaChamado && !encerrada) {
    const chamadoP = document.createElement("p");
    chamadoP.className = "hud-chamado";
    chamadoP.textContent = faixaChamado;
    estado.append(chamadoP);
  }
  if ((mundo.condicoes || []).length) {
    const condicoes = document.createElement("ul");
    condicoes.className = "hud-condicoes";
    condicoes.setAttribute("aria-label", "Condições");
    (mundo.condicoes || []).forEach((cond) => {
      const tag = document.createElement("li");
      tag.className = "cena-condicao";
      tag.textContent = nomeCondicao(mundo, cond);
      condicoes.append(tag);
    });
    estado.append(condicoes);
  }

  const combate = document.querySelector("#cena-combate");
  const inimigos = inimigosEmCombate(mundo);
  // Bestiário 2: ao começar um combate guarda o retrato das etapas; ao terminar, avisa o que entrou ou subiu.
  // Fase 2: o bestiario.js saiu da primeira tela; baixa quando um combate começa ou acaba.
  {
    const emCombate = inimigos.length > 0;
    if (emCombate && !combateEmCurso) {
      document.querySelector("#bestiario-novidade").hidden = true;
      carregarTardio(BESTIARIO_JS).then(() => rpgBestiario.verificarNovas(null)).catch(() => {});
    }
    if (!emCombate && combateEmCurso) {
      carregarTardio(BESTIARIO_JS).then(() => rpgBestiario.verificarNovas(document.querySelector("#bestiario-novidade"))).catch(() => {});
    }
    combateEmCurso = emCombate;
  }
  desenharCombate(combate, mundo, inimigos);

  const linhas = String(resumo || "").split("\n").map((linha) => linha.replace(/^\s*-\s*/, "").trim()).filter(Boolean);
  const ateAqui = document.querySelector("#ate-aqui");
  const lista = document.querySelector("#ate-aqui-lista");
  lista.replaceChildren();
  linhas.forEach((linha) => {
    const li = document.createElement("li");
    li.textContent = linha;
    lista.append(li);
  });
  ateAqui.hidden = !linhas.length;
  ateAqui.querySelector("summary").textContent = "Até aqui na missão (" + linhas.length + ")";
  atualizarAtalhos(mundo);
}

// Bloco de combate (inimigos com PV e CA, recursos do turno, sombras e iniciativa). A missão e a campanha em grupo
// usam o mesmo (padronização da tela de jogo, Fase 0).
// Bug 10 (15/12): o inimigo que caiu nesta ação (o motor o cita nas linhas do turno) fica à vista com 0 PV e a CA.
// Antes, o Guardião do farol (8 PV, esperando fora da luta) caía no primeiro golpe e a tela nunca mostrava a vida dele.
function caidosNestaAcao(mundo) {
  const linhas = (mundo && mundo.ultimaLinhas) || [];
  return ((mundo && mundo.inimigos) || []).filter((i) => i && i.nome && Number(i.vida || 0) <= 0
    && linhas.some((linha) => String(linha).includes(i.nome)));
}

function desenharCombate(combate, mundo, vivos = inimigosEmCombate(mundo), ordemDaRodada = null) {
  combate.replaceChildren();
  const inimigos = [...vivos, ...caidosNestaAcao(mundo).filter((i) => !vivos.includes(i))];
  combate.hidden = !inimigos.length;
  if (!inimigos.length) return;
  const titulo = document.createElement("p");
  titulo.className = "cena-combate-titulo";
  titulo.textContent = vivos.length ? "Em combate" : "Fim do combate";
  combate.append(titulo);
  const recursos = recursosDoTurno(mundo);
  if (recursos) combate.append(recursos);
  // Cartão por inimigo: nome, estado em palavra (não só a barra), vida, CA e condições.
  const lista = document.createElement("div");
  lista.className = "cena-inimigos";
  inimigos.forEach((inimigo) => {
    const vidaI = Number(inimigo.vida || 0);
    const maxI = Math.max(1, Number(inimigo.vidaMax || vidaI || 1));
    const cartao = document.createElement("article");
    cartao.className = "cena-inimigo";
    const estadoI = estadoDoInimigo(vidaI, maxI);
    cartao.dataset.estado = estadoI.id;
    const nome = document.createElement("h3");
    nome.className = "cena-inimigo-nome";
    nome.textContent = inimigo.nome;
    const selo = document.createElement("span");
    selo.className = "cena-inimigo-estado";
    selo.textContent = estadoI.nome;
    const numeros = document.createElement("p");
    numeros.className = "cena-inimigo-numeros";
    // Fase 2, item 14: quem ataca mais de uma vez por rodada diz isso no cartão ("2 ataques").
    numeros.textContent = vidaI + "/" + maxI + " PV" + (inimigo.ca != null ? " · CA " + inimigo.ca : "")
      + (Number(inimigo.ataques) > 1 ? " · " + inimigo.ataques + " ataques" : "");
    cartao.append(nome, selo, barraPequena(vidaI, maxI, "Vida de " + inimigo.nome), numeros);
    // O motor encerra a luta no golpe que zera o último inimigo; aqui só avisa que falta pouco.
    if (inimigos.length === 1 && vidaI > 0 && vidaI <= Math.max(2, Math.ceil(maxI * 0.1))) {
      const ultimo = document.createElement("p");
      ultimo.className = "cena-inimigo-ultimo";
      ultimo.textContent = "Último golpe";
      cartao.append(ultimo);
    }
    if ((inimigo.condicoes || []).length) {
      const conds = document.createElement("p");
      conds.className = "cena-inimigo-condicoes";
      conds.textContent = inimigo.condicoes.map((c) => nomeCondicao(inimigo, c)).join(" · ");
      cartao.append(conds);
    }
    lista.append(cartao);
  });
  combate.append(lista);
  // Pastor de Sombras: quem luta ao seu lado, numa linha só (static/sombras.js). O log já conta os golpes.
  const linhaSombras = window.rpgSombras ? rpgSombras.linhaSombras(mundo) : "";
  if (linhaSombras) {
    const sombrasP = document.createElement("p");
    sombrasP.className = "cena-sombras";
    sombrasP.textContent = linhaSombras;
    combate.append(sombrasP);
  }
  const ordem = ordemDaRodada || blocoIniciativa(mundo);
  if (ordem) combate.append(ordem);
}
window.rpgDesenharCombate = desenharCombate;

// Ordem de iniciativa rolada pelo motor no começo do combate: nome, valor e de quem é a vez.
function textoOrdemIniciativa(mundo) {
  const ini = mundo && mundo.iniciativa;
  if (!ini || !ini.ativa || !(ini.ordem || []).length) return "";
  return ini.ordem.map((item) => (item.heroi ? "Você" : item.nome) + " " + item.valor
    + (item.chave === ini.vez ? " (vez agora)" : "")).join(" → ");
}

function blocoIniciativa(mundo) {
  const ini = mundo && mundo.iniciativa;
  if (!ini || !ini.ativa || !(ini.ordem || []).length) return null;
  const bloco = document.createElement("section");
  bloco.className = "cena-iniciativa";
  bloco.setAttribute("aria-label", "Ordem de iniciativa");
  const titulo = document.createElement("p");
  titulo.className = "cena-iniciativa-titulo";
  titulo.textContent = "Iniciativa" + (ini.rodada ? " · rodada " + ini.rodada : "");
  const lista = document.createElement("ol");
  lista.className = "cena-iniciativa-ordem";
  ini.ordem.forEach((item) => {
    const li = document.createElement("li");
    li.dataset.heroi = item.heroi ? "true" : "false";
    const vez = item.chave === ini.vez;
    if (vez) li.setAttribute("aria-current", "step");
    const nome = document.createElement("span");
    nome.textContent = item.heroi ? "Você" : item.nome;
    const valor = document.createElement("strong");
    valor.textContent = String(item.valor);
    valor.title = "d20 " + item.d20 + " " + sinal(item.mod);
    li.append(nome, " ", valor);
    if (vez) {
      const selo = document.createElement("small");
      selo.textContent = item.heroi ? "sua vez" : "vez agora";
      li.append(" ", selo);
    }
    lista.append(li);
  });
  bloco.append(titulo, lista);
  return bloco;
}

// Fase 1: o que o herói gastou na última rodada (ação, ação bônus, reação), a concentração e a
// posição (cobertura, luz). Tudo vem do motor (npcs.mundo_publico); a tela só mostra.
function recursosDoTurno(mundo) {
  const turno = mundo.turno || null;
  const chips = [];
  if (turno) {
    ["acao", "bonus", "reacao"].forEach((id) => {
      const recurso = turno[id];
      if (!recurso) return;
      const nomeCurto = id === "acao" ? "Ação" : id === "bonus" ? "Bônus" : "Reação";
      const detalhe = recurso.usada ? "usada" + (recurso.em ? " em " + recurso.em : "") : "livre";
      chips.push({ classe: "turno-recurso", usada: recurso.usada, texto: nomeCurto + " " + (recurso.usada ? "✓" : "○"),
        titulo: recurso.nome + ": " + detalhe });
    });
  }
  if (mundo.concentracao && mundo.concentracao.nome) {
    chips.push({ classe: "turno-concentracao", texto: "🧠 " + mundo.concentracao.nome,
      titulo: "Concentração: dano pede salvaguarda de Vigor" });
  }
  const tatica = mundo.tatica || {};
  if (tatica.cobertura && tatica.cobertura.tipo) {
    chips.push({ classe: "turno-cobertura", texto: "🧱 " + tatica.cobertura.nome + " +" + tatica.cobertura.bonus,
      titulo: "Cobertura: soma na CA e nas salvaguardas de Agilidade" });
  }
  if (tatica.luz === "escuro") {
    chips.push({ classe: "turno-luz", texto: "🌑 Escuro", titulo: "No escuro, ataques à distância têm Desvantagem" });
  }
  if (tatica.terreno === "dificil") {
    chips.push({ classe: "turno-terreno", texto: "🪨 Terreno difícil", titulo: "Mudar de zona gasta a ação" });
  }
  if (!chips.length) return null;
  const lista = document.createElement("ul");
  lista.className = "turno-recursos";
  lista.setAttribute("aria-label", "Recursos do turno na última rodada");
  chips.forEach((chip) => {
    const item = document.createElement("li");
    item.className = "cena-condicao " + chip.classe;
    if (chip.usada !== undefined) item.dataset.usada = chip.usada ? "true" : "false";
    item.textContent = chip.texto;
    item.title = chip.titulo;
    item.setAttribute("aria-label", chip.titulo);
    lista.append(item);
  });
  return lista;
}

// Nomes das condições do motor (app/engine/condicoes.py); id desconhecido aparece como veio.
const NOMES_CONDICAO = {
  agarrado: "Agarrado", amedrontado: "Amedrontado", atordoado: "Atordoado", caido: "Caído", cego: "Cego",
  contido: "Contido", enfeiticado: "Enfeitiçado", envenenado: "Envenenado", exaustao: "Exaustão",
  inconsciente: "Inconsciente", incapacitado: "Incapacitado", invisivel: "Invisível", paralisado: "Paralisado",
  petrificado: "Petrificado", surdo: "Surdo", impedido: "Impedido", desorientado: "Desorientado",
  escondido: "Escondido", exausto: "Exausto", amaldicoado: "Amaldiçoado", molhado: "Molhado",
  provocado: "Provocado", sem_acao: "Sem ação", enfraquecido: "Enfraquecido", lento: "Lento",
  iluminado: "Iluminado", agourado: "Agourado", flutuando: "Flutuando", encolhido: "Encolhido",
  silenciado: "Silenciado",
  vagaroso: "Vagaroso",
  fascinado: "Fascinado",
};

function nomeDaCondicao(cond) {
  return NOMES_CONDICAO[cond] || cond;
}

function rotuloCondicao(alvo, cond) {
  const rodadas = Number(((alvo && alvo.condicaoRodadas) || {})[cond] || 0);
  return nomeDaCondicao(cond) + (rodadas ? " (" + rodadas + "r)" : "");
}

// Aviso fixo acima do campo no desfecho: "Falta uma decisão para encerrar a missão."
function atualizarAvisoDesfecho(mundo) {
  const aviso = document.querySelector("#aviso-desfecho");
  if (!aviso) return;
  const texto = window.rpgDesfecho && mundo && !missaoEncerrada(mundo) ? rpgDesfecho.aviso(mundo) : "";
  aviso.textContent = texto;
  aviso.hidden = !texto;
}

// Atalhos só preenchem o campo com ações que o motor já sabe resolver (ataque, técnica, furtividade).
function atualizarAtalhos(mundo) {
  const caixa = document.querySelector("#atalhos");
  const lista = caixa.querySelector(".atalhos-lista");
  lista.replaceChildren();
  if (!mundo || missaoEncerrada(mundo)) {
    caixa.hidden = true;
    atualizarAvisoDesfecho(mundo);
    return;
  }
  const inimigos = inimigosEmCombate(mundo);
  const equipados = (fichaAtual && fichaAtual.detalhamento && fichaAtual.detalhamento.equipamento && fichaAtual.detalhamento.equipamento.equipados) || [];
  const arma = equipados.find((item) => item.slot === "arma" || item.slot === "distancia");
  const identidade = (fichaAtual && fichaAtual.detalhamento && fichaAtual.detalhamento.identidade) || {};
  const via = identidade.via && identidade.via !== "Nenhuma" ? identidade.via : "";
  const nulo = String(identidade.traco || "") === "Nulo";
  const pe = Number(mundo.pe ?? mundo.energia ?? 0);
  const ideias = [];
  const desfecho = window.rpgDesfecho;
  atualizarAvisoDesfecho(mundo);
  if (!inimigos.length && desfecho && desfecho.ideias(mundo).length) {
    // Desfecho: só falta a decisão final. As saídas viram chips (um toque envia) e, depois de 3 turnos
    // sem decisão, aparece "Encerrar a missão agora" (com confirmação). O campo livre continua valendo.
    ideias.push(...desfecho.ideias(mundo));
    if (desfecho.podeEncerrar(mundo)) {
      ideias.push({ rotulo: "Encerrar a missão agora", nota: "sem gastar turno · sem XP extra", encerrar: true });
    }
  } else if (!inimigos.length && mundo.escolhaAberta && Array.isArray(mundo.escolhaAberta.opcoes)) {
    // Fase 2, item 17: a escolha consequente da missão vira chips; o campo livre continua valendo.
    mundo.escolhaAberta.opcoes.forEach((o) => ideias.push({ rotulo: o.rotulo, nota: "escolha · tem consequência", texto: o.texto }));
  } else if (inimigos.length && Array.isArray(mundo.opcoesCombate) && mundo.opcoesCombate.length) {
    // Combate: o servidor sugere 2 a 3 saídas (atacar, técnica ou poção, fugir ou negociar). Fugir e
    // negociar são testes de verdade, com CD; o jogador sempre pode escrever outra coisa.
    const NOTAS = { atacar: "rolagem de ataque", tecnica: "custa PE · rolagem", pocao: "abre o inventário",
      fugir: "teste com CD · a luta pode acabar", negociar: "teste com CD · o inimigo pode aceitar",
      cobertura: "sem gastar a ação · +CA", luz: "sem gastar a ação · mira melhor, mas expõe",
      esquivar: "+defesa" };
    mundo.opcoesCombate.forEach((opcao) => {
      const golpe = mundo.golpe && mundo.golpe.texto ? mundo.golpe.texto : (arma ? "com " + arma.nome : "com os punhos");
      const texto = opcao.id === "atacar" ? "Ataco " + comArtigo(inimigos[0]) + " " + golpe + "." : opcao.texto;
      const rotulo = opcao.id === "tecnica" && via ? "Técnica de " + via : opcao.rotulo;
      if (opcao.id === "tecnica" && nulo) return;
      ideias.push({ rotulo, nota: NOTAS[opcao.id] || "o motor decide se há teste", texto, abrirInventario: opcao.id === "pocao" });
    });
  } else if (inimigos.length) {
    const alvo = comArtigo(inimigos[0]);
    // O servidor diz com o que o herói ataca (arma equipada ou punhos); o texto segue isso.
    const golpe = mundo.golpe && mundo.golpe.texto ? mundo.golpe.texto : (arma ? "com " + arma.nome : "com os punhos");
    ideias.push({ rotulo: "Atacar " + alvo, nota: "rolagem de ataque", texto: "Ataco " + alvo + " " + golpe + "." });
    // Fase 1d: a Inspiração também vale no ataque (pedida junto, só é gasta se o d20 erraria).
    const insp = (fichaAtual && fichaAtual.detalhamento && fichaAtual.detalhamento.inspiracao) || null;
    if (insp && insp.disponivel) ideias.push({ rotulo: "Atacar com Inspiração", nota: "rerrola se errar", texto: "Ataco " + alvo + " " + golpe + " usando minha inspiração." });
    if (mundo.peMax && pe > 0 && !nulo) {
      ideias.push({
        rotulo: via ? "Técnica de " + via : "Usar técnica",
        nota: "custa PE · rolagem",
        texto: "Uso uma técnica" + (via ? " de " + via : "") + " contra " + alvo + ".",
      });
    }
    ideias.push({ rotulo: "Esconder-me", nota: "teste de Furtividade", texto: "Tento me esconder " + alvo.replace(/^o /, "do ").replace(/^a /, "da ") + "." });
  } else if (Array.isArray(mundo.opcoesRepeticao) && mundo.opcoesRepeticao.length) {
    const rumo = rpgPontos.ideiaRumo(mundo);
    if (rumo) ideias.push(rumo);
    // A mesma ação falhou de novo fora de combate: 2 a 3 caminhos concretos da cena, vindos do
    // servidor (quem está ali, o que há no lugar, a última pista). O campo continua livre.
    mundo.opcoesRepeticao.forEach((opcao) => {
      ideias.push({ rotulo: opcao.rotulo, nota: opcao.nota || "outro caminho", texto: opcao.texto });
    });
  } else {
    // Jogador parado: "Pedir um rumo" (grátis, sem IA e sem gastar turno; static/pontos.js).
    const rumo = rpgPontos.ideiaRumo(mundo);
    if (rumo) ideias.push(rumo);
    // Só quem está na cena agora (marca "presente", calculada pelo motor): ninguém ausente vira sugestão.
    const npc = (mundo.npcs || []).find((n) => n && n.nome && n.presente !== false);
    if (npc && npc.nome) ideias.push({ rotulo: "Falar com " + npc.nome, nota: "o motor decide se há teste", texto: "Falo com " + npc.nome + ": " });
    ideias.push({ rotulo: "Observar a cena", nota: "o motor decide se há teste", texto: "Observo o lugar com atenção, procurando o que pode me ajudar." });
    ideias.push({ rotulo: "Andar sem ser visto", nota: "teste de Furtividade", texto: "Avanço com cuidado, tentando não ser notado." });
  }
  // Cena de fuga (app/engine/fuga.py): esconder-se, passar e, na mesa, distrair a ameaça; o motor rola.
  if (!inimigos.length && mundo.fuga) ideias.unshift(...mundo.fuga.acoes);
  // Pastor de Sombras: "Chamar sombras" e "Erguer sombra" vão na frente (um toque envia; static/sombras.js).
  // "Erguer sombra" também aparece logo depois da luta, para guardar a sombra do último inimigo.
  if (window.rpgSombras) ideias.unshift(...rpgSombras.ideias(mundo));
  // Restauração do Poço carregada: em combate (ou ferido), um toque restaura PV e PE (static/chamado.js).
  const restaurar = window.rpgChamado ? rpgChamado.ideiaRestaurar(mundo) : null;
  if (restaurar) ideias.unshift(restaurar);
  // Fase 1 e Fase 2 (item 2): Inspiração Heroica guardada e um teste ou ataque que acabou de falhar: um toque rerrola o d20.
  const inspiracao = (fichaAtual && fichaAtual.detalhamento && fichaAtual.detalhamento.inspiracao) || null;
  const ultima = mundo.ultimaRolagem || {};
  if (inspiracao && inspiracao.disponivel && (ultima.tipo === "teste" || ultima.tipo === "ataque") && ultima.resultado === "falha" && !ultima.bonusAplicado && !ultima.repetida) {
    ideias.unshift({ rotulo: "Rerrolar com Inspiração", nota: "novo d20, vale mesmo se pior · gasta a Inspiração Heroica", texto: "Uso minha inspiração." });
  }
  ideias.forEach((ideia) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "atalho";
    const rotulo = document.createElement("span");
    rotulo.textContent = ideia.rotulo;
    const nota = document.createElement("small");
    nota.textContent = ideia.nota;
    nota.setAttribute("aria-hidden", "true");
    botao.setAttribute("aria-label", ideia.rotulo);
    botao.title = ideia.rotulo + " (" + ideia.nota + ")";
    botao.append(rotulo, nota);
    if (ideia.desfecho) botao.classList.add("atalho-desfecho");
    if (ideia.encerrar) botao.classList.add("atalho-encerrar");
    botao.addEventListener("click", async () => {
      if (ideia.abrirInventario) {
        abrirFolha("tab-inventario");
        return;
      }
      if (ideia.encerrar) {
        if (!(await rpgConfirmar(rpgDesfecho.CONFIRMAR))) return;
        envioDeAcao.enviar({ texto: rpgDesfecho.TEXTO_ENCERRAR, encerrar: true });
        return;
      }
      if (ideia.enviar) {
        envioDeAcao.enviar({ texto: ideia.texto });
        return;
      }
      if (ideia.rumo) {
        pedirRumo();
        return;
      }
      const campo = document.querySelector("#texto");
      campo.value = ideia.texto;
      envioDeAcao.preencher(campo.value);
      campo.focus();
      campo.setSelectionRange(campo.value.length, campo.value.length);
    });
    lista.append(botao);
  });
  const viagens = atualizarViagens(mundo, inimigos.length > 0);
  caixa.hidden = !ideias.length && !viagens;
  // UX5-05 (E7): a sugestão que sobra sozinha na última linha (total ímpar) ocupa a largura toda no celular.
  const todas = [...caixa.querySelectorAll(".atalho")];
  todas.forEach((b, i) => b.classList.toggle("atalho-sobra", todas.length % 2 === 1 && i === todas.length - 1));
}

// Chips de viagem, na mesma faixa das ideias: os pontos do mapa com "Ir para cá" (já visitados) e
// "Seguir para cá" (o próximo objetivo). Um toque viaja, como no card do mapa. Em combate, nenhum.
function atualizarViagens(mundo, emCombate) {
  const caixa = document.querySelector("#atalhos");
  let grupo = caixa.querySelector(".atalhos-viagens");
  if (!grupo) {
    grupo = document.createElement("div");
    grupo.className = "atalhos-viagens";
    grupo.setAttribute("role", "group");
    grupo.setAttribute("aria-label", "Viajar pelo mapa");
    caixa.append(grupo);
  }
  grupo.replaceChildren();
  // Navio em viagem: "Seguir viagem" passa um dia (só o motor faz o navio chegar). Sem o atalho, quem não
  // escrevia "seguimos viagem" ficava preso no mar (relato do Wendel no fruto que não apodrece).
  const navio = mundo && mundo.viagemNavio;
  if (!emCombate && navio && !navio.chegou) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "atalho atalho-viagem";
    botao.dataset.tipo = "navio";
    const rotulo = document.createElement("span");
    rotulo.textContent = `Seguir viagem (dia ${navio.dia} de ${navio.dias})`;
    botao.append(rotulo);
    botao.setAttribute("aria-label", `Seguir viagem até ${navio.destino}, dia ${navio.dia} de ${navio.dias}`);
    botao.addEventListener("click", () => envioDeAcao.enviar({ texto: navio.texto || "Seguimos viagem." }));
    grupo.append(botao);
  }
  const nos = (!emCombate && mundo && mundo.mapa && mundo.mapa.nos) || [];
  nos.filter((n) => n.acao && ["irPara", "seguir"].includes(n.acao.tipo)).forEach((n) => {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "atalho atalho-viagem";
    botao.dataset.tipo = n.acao.tipo;
    const rotulo = document.createElement("span");
    rotulo.textContent = (n.acao.tipo === "seguir" ? "Seguir: " : "Ir: ") + n.titulo;
    botao.append(rotulo);
    botao.setAttribute("aria-label", (n.acao.tipo === "seguir" ? "Seguir para " : "Ir para ") + n.titulo);
    botao.addEventListener("click", () => irParaNoMapa(n.acao));
    grupo.append(botao);
  });
  grupo.hidden = !grupo.childElementCount;
  return grupo.childElementCount;
}

const RECOMPENSA_JS = "/static/recompensa.js?v=3";

function atualizarFimMissao(mundo) {
  const fim = document.querySelector("#fim-missao");
  const encerrada = missaoEncerrada(mundo);
  fim.hidden = !encerrada;
  document.querySelector("#acao").hidden = encerrada;
  if (!encerrada) return;
  const status = String(mundo.objetivoStatus || "").toLowerCase();
  let texto = "Missão encerrada.";
  if (mundo.morto) texto = "Seu herói caiu. A crônica desta missão termina aqui.";
  else if (mundo.derrota) texto = "Derrota. A missão terminou sem que o objetivo fosse cumprido. Você pode recomeçá-la do início, com a vida cheia.";
  else if (status === "concluida") texto = "Missão concluída.";
  else if (status === "falhou") texto = "A missão falhou. Volte à cidade para preparar a próxima.";
  else if (status === "abandonada") texto = "Missão abandonada.";
  // O que a conclusão rendeu (XP, Runas, nível com o ganho de PV, Chamado do Poço), uma linha cada.
  const p = document.querySelector("#fim-missao-texto");
  p.textContent = texto;
  // Fase 2, Frente C: com a revelação (static/recompensa.js), as linhas de XP, Runas, Diamantes, itens, nível e eco
  // saem do texto e entram animadas no cartão; o resto (Chamado do Poço, rank) fica no texto.
  const revela = status === "concluida" && mundo.recompensa;
  const cobertas = /^(\+\d|▲|Achado|Na mochila|Porque você)/;
  if (status === "concluida") (mundo.ganhosDaConclusao || []).filter((l) => !revela || !cobertas.test(String(l))).forEach((l) => p.append(no("br"), semEmoji(l)));
  if (revela) {
    let host = fim.querySelector("#fim-recompensa");
    if (!host) {
      host = document.createElement("section");
      host.id = "fim-recompensa";
      host.className = "fim-recompensa";
      host.setAttribute("aria-live", "polite");
      p.after(host);
    }
    if (host.dataset.chave !== JSON.stringify(mundo.recompensa)) {
      host.dataset.chave = JSON.stringify(mundo.recompensa);
      delete host.dataset.revelado;
      carregarTardio(RECOMPENSA_JS).then(() => window.rpgRecompensa && rpgRecompensa.revelar(host, mundo.recompensa)).catch(() => {});
    }
  }
  // Fase 2, item 4: aviso dos Diamantes com a origem, uma vez por conclusão.
  const dg = mundo.diamantesGanhos;
  if (status === "concluida" && dg && dg.valor > 0 && fim.dataset.diamantes !== String(dg.saldo)) {
    fim.dataset.diamantes = String(dg.saldo);
    if (window.rpgCelebrar) rpgCelebrar("+" + dg.valor + " Diamantes", dg.origem, "compra");
  }
  // Derrota (inclusive por 3 falhas contra a morte), falha ou abandono: a mesma missão recomeça do
  // zero, numa aventura nova com a vida cheia. Herói morto (perfil brutal) não recomeça.
  document.querySelector("#fim-recomecar").hidden = Boolean(mundo.morto) || status === "concluida";
  fim.dataset.status = mundo.morto || mundo.derrota || status === "falhou" ? "ruim" : status === "concluida" ? "bom" : "neutro";
  mostrarGancho(status === "concluida" && !mundo.morto ? mundo.gancho : null);
}

const ORDEM_DOS_RANKS = ["E", "D", "C", "B", "A", "S"];
const NOME_DO_TIPO = { saga: "saga", campanha: "campanha em grupo", missao: "missão", contrato: "contrato" };

// Linha "Próximo: título · rank · tipo". Se o herói ainda não tem o rank, a linha diz quando abre.
function linhaDoProximo(host, proximo) {
  host.replaceChildren();
  if (!proximo) return;
  const titulo = document.createElement("strong");
  titulo.textContent = proximo.titulo;
  const rank = document.createElement("span");
  rank.className = "gancho-rank";
  rank.dataset.rank = proximo.rank || "";
  rank.textContent = "Rank " + (proximo.rank || "?");
  host.append("Próximo: ", titulo, " ", rank, " · " + (NOME_DO_TIPO[proximo.tipo] || proximo.tipo));
  const guilda = fichaAtual && fichaAtual.ficha ? fichaAtual.ficha.guilda : null;
  const atual = guilda && guilda.rank ? ORDEM_DOS_RANKS.indexOf(guilda.rank) : -1;
  const trancado = ORDEM_DOS_RANKS.indexOf(proximo.rank) > atual;
  host.dataset.trancado = String(trancado);
  if (trancado) host.append(" · abre no rank " + proximo.rank);
}

// Cartão "O que vem depois" no fim da missão: a frase do gancho e o próximo conteúdo.
function mostrarGancho(gancho) {
  const cartao = document.querySelector("#fim-gancho");
  const frase = gancho && gancho.frase ? gancho.frase : "";
  cartao.hidden = !frase;
  if (!frase) return;
  cartao.dataset.forma = gancho.forma || "";
  document.querySelector("#fim-gancho-frase").textContent = frase;
  linhaDoProximo(document.querySelector("#fim-gancho-proximo"), gancho.proximo);
}

// "Perguntas em aberto" no Diário: busca uma vez por herói, e de novo quando a missão termina.
let perguntasCarregadas = "";
async function carregarPerguntasEmAberto(ficha, encerrada) {
  if (!ficha || !ficha.id) return;
  const chave = ficha.id + ":" + (encerrada ? "fim" : "jogo");
  if (perguntasCarregadas === chave) return;
  perguntasCarregadas = chave;
  let perguntas = [];
  try {
    perguntas = (await api("/api/personagens/" + ficha.id + "/perguntas")).perguntas || [];
  } catch (error) {
    perguntasCarregadas = "";
    return;
  }
  const lista = document.querySelector("#painel-perguntas");
  lista.replaceChildren();
  perguntas.forEach((p) => {
    const item = document.createElement("li");
    const frase = document.createElement("p");
    frase.textContent = p.frase;
    const proximo = document.createElement("p");
    proximo.className = "fim-gancho-proximo";
    linhaDoProximo(proximo, p.proximo);
    item.append(frase, proximo);
    lista.append(item);
  });
  lista.hidden = !perguntas.length;
  document.querySelector("#painel-perguntas-titulo").hidden = !perguntas.length;
}

// Busca o mundo gravado e mostra a tela de fim (Derrota: Recomeçar / Voltar à cidade).
async function mostrarFimDoServidor() {
  if (!sagaId) return;
  try {
    const saga = await api("/api/sagas/" + sagaId);
    if (saga && saga.mundo) {
      mundoAtual = saga.mundo;
      preencherPainel(saga.mundo, saga.resumo, fichaAtual);
    }
  } catch (error) {
    console.warn("Não foi possível carregar o fim da missão:", error);
  }
}

document.querySelector("#fim-voltar").addEventListener("click", () => document.querySelector("#inicio").click());
document.querySelector("#fim-recomecar").addEventListener("click", async (evento) => {
  const botao = evento.currentTarget;
  if (!fichaAtual || !mundoAtual) return;
  botao.disabled = true;
  try {
    await criarMissao(fichaAtual.id, String(mundoAtual.roteiroId || ""), String(mundoAtual.dificuldade || "normal"));
  } catch (error) {
    say(error.message);
  } finally {
    botao.disabled = false;
  }
});

// Id do envio: reenviar a mesma frase depois de uma falha usa o mesmo id, e o servidor devolve o
// turno já gravado em vez de jogar outro (o dano nunca vale duas vezes). Depois do "done", id novo.
let envioSemConfirmacao = null;
function idDoEnvio(texto) {
  if (!envioSemConfirmacao || envioSemConfirmacao.texto !== texto || envioSemConfirmacao.saga !== sagaId) {
    const id = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2);
    envioSemConfirmacao = { texto, saga: sagaId, id };
  }
  return envioSemConfirmacao.id;
}

// Faz um turno e devolve { ok: true } quando o servidor confirmou ("done"), ou
// { ok: false, mensagem } em qualquer falha. Quem trava o botão e limpa o campo é o envioDeAcao.
async function enviarTurno(payload) {
  if (!sagaId) {
    say("Abra ou crie uma saga.");
    return { ok: false, mensagem: "Abra ou crie uma saga." };
  }
  if (payload.texto && !payload.abertura) payload = { ...payload, idTurno: idDoEnvio(payload.texto) };
  logEl.querySelectorAll(".erro-chat").forEach((node) => node.remove());
  logEl.querySelectorAll(".lance:empty").forEach((node) => node.remove());
  // Nova ação: a fala do turno anterior para na hora.
  voz("parar");
  const lance = novoLance();
  lance.dataset.estado = "pendente";
  let playerNode = null;
  if (payload.texto) {
    playerNode = paragrafoJogador(payload.texto);
    lance.append(playerNode);
  }
  // Indicador de espera: o servidor manda "pensando" (árbitro) e depois "escrevendo" (narrador).
  const atual = paragrafo("narrando", "O narrador está pensando");
  atual.setAttribute("role", "status");
  lance.append(atual);
  logEl.append(lance);
  atual.scrollIntoView({ block: "nearest" });
  const mundoAntes = mundoAtual ? JSON.parse(JSON.stringify(mundoAtual)) : null;
  say("O narrador está escrevendo…");
  try {
    const response = await api("/api/sagas/" + sagaId + "/turnos", {
      method: "POST",
      headers: { Accept: "text/event-stream" },
      // O servidor tem prazo próprio (20 s por chamada de IA + 1 nova tentativa); isto é só a rede caída.
      signal: AbortSignal.timeout(95000),
      body: JSON.stringify(payload),
    });
    const resultado = await lerEventos(response, atual, payload.texto, { lance, playerNode, mundoAntes });
    if (resultado.ok) envioSemConfirmacao = null;
    if (payload.abertura && !resultado.ok && (resultado.codigo === "ja_comecou" || resultado.emAndamento)) {
      // A abertura é gravada uma vez por cena: se outra aba, um refresh ou a reconexão já a pediu,
      // nada é regerado; o log mostra a abertura gravada (sem repetir) assim que ela existir.
      lance.remove();
      return await mostrarAberturaGravada();
    }
    return resultado;
  } catch (error) {
    const interrompido = error.name === "TimeoutError" || error.name === "AbortError";
    if (playerNode) playerNode.remove();
    const mensagem = interrompido ? "A narração demorou demais e foi interrompida. Sua jogada continua no campo: tente de novo." : error.message;
    const codigo = (error.data && error.data.codigo) || "";
    // A1: recusa pelo termo aparece uma vez, no aviso da ação (com o botão de aceite), não também no registro.
    if (codigo === "termo") {
      lance.remove();
      // Na mesa, o aviso da ação já traz o botão de aceite: o aviso fixo sairia por cima do campo.
      if (window.rpgTermo) window.rpgTermo.tirarAviso();
      say(mensagem);
    } else {
      mostrarErro(atual, mensagem);
    }
    return { ok: false, mensagem, codigo };
  } finally {
    delete lance.dataset.estado;
  }
}

// Recarrega o histórico da saga do servidor (fonte da verdade) em vez de acrescentar outra abertura.
async function mostrarAberturaGravada(tentativas = 8) {
  const id = sagaId;
  for (let i = 0; i < tentativas; i += 1) {
    const saga = await api("/api/sagas/" + id);
    if (sagaId !== id) return { ok: true };
    if (saga.mensagens && saga.mensagens.length) {
      mundoAtual = saga.mundo;
      renderizarHistorico(saga.mensagens);
      preencherPainel(saga.mundo, saga.resumo, fichaAtual);
      document.querySelector("#comecar").hidden = true;
      say("");
      return { ok: true };
    }
    say("A abertura da cena ainda está sendo escrita…");
    await new Promise((pronto) => setTimeout(pronto, 4000));
  }
  return { ok: false, mensagem: "A abertura ainda não ficou pronta. Recarregue a página em instantes." };
}

// Fase 2, item 20: crítico do herói com selo e som curtos; subida de nível no meio da missão com momento próprio.
// A tela de fim tem a revelação dela (atualizarFimMissao), então lá não repete.
function momentosDoTurno(antes, depois, nivelAntes) {
  const nova = (depois && depois.ultimaRolagem) || null;
  const velha = (antes && antes.ultimaRolagem) || null;
  const mudou = nova && JSON.stringify(nova) !== JSON.stringify(velha);
  const critico = mudou && (nova.critico === true || (nova.tipo === "teste" && Number(nova.usado) === 20 && nova.resultado !== "falha"));
  const subiu = fichaAtual && nivelAntes && Number(fichaAtual.nivel) > nivelAntes && !missaoEncerrada(depois);
  // Fase 2, item 28: golpe que acertou (sem crítico) tem um tom curto; o crítico e o nível têm o próprio.
  if (mudou && !critico && ["ataque", "tecnica"].includes(nova.tipo) && nova.resultado === "sucesso") window.rpgTom("acerto");
  if (!critico && !subiu) return;
  carregarTardio(RECOMPENSA_JS).then(() => {
    if (!window.rpgRecompensa) return;
    if (critico) rpgRecompensa.critico(nova.tipo === "ataque" ? "o golpe dobra os dados" : "20 natural");
    if (subiu) rpgRecompensa.nivel({ para: Number(fichaAtual.nivel), destravou: [] }, fichaAtual.nome);
  }).catch(() => {});
}

async function lerEventos(response, atual, acao, contexto = {}) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let playerNode = contexto.playerNode || null;
  let settled = false;
  let resultado = null;
  // Os eventos são tratados em fila: quando chega a mesa de dados, a prosa espera o lance
  // terminar, mas a leitura da rede continua (o prazo do fetch não depende do clique).
  let fila = Promise.resolve();
  const tratar = async (event, data) => {
      if (event === "dados") {
        // O placar da mesa já mostra a conta do teste: a linha igual no log sai (só neste turno ao vivo).
        const resumo = data.mesa && data.mesa.resumo;
        // Fase 0: vale para teste e ataque (uma linha por golpe no Ataque Extra); técnica fica como estava.
        contexto.placarDoTeste = resumo && (resumo.tipo === "teste" || resumo.tipo === "ataque") && (resumo.dados || []).length
          ? (Array.isArray(resumo.golpes) && resumo.golpes.length > 1 ? resumo.golpes.length : 1) : 0;
        await mostrarMesaDoTurno(data.mesa, atual, contexto);
      } else if (event === "pensando") {
        // Ainda sem texto: troca "pensando" por "escrevendo" (o "…" animado vem do CSS de .narrando).
        if (atual.className === "narrando") atual.textContent = String(data.texto || "O narrador está pensando").replace(/[.…]+$/, "");
      } else if (event === "token") {
        if (atual.className !== "narrador") {
          atual.className = "narrador";
          atual.textContent = "";
          // Rascunho: o servidor ainda valida a cena contra o motor e a memória; só "done" é definitivo.
          atual.dataset.provisorio = "true";
          atual.setAttribute("aria-busy", "true");
        }
        if (acao && !playerNode) {
          playerNode = paragrafoJogador(acao);
          atual.before(playerNode);
        }
        atual.textContent += data.texto || "";
        voz("rascunho", atual.textContent);
      } else if (event === "done") {
        let fichaRefreshError = "";
        const textoFinal = data.narrativa || atual.textContent;
        mundoAtual = data.mundo || mundoAtual;
        const renderizado = renderizarNarracao(textoFinal, { semLinhaDoTeste: contexto.placarDoTeste });
        voz("final", linhasVisiveis(String(textoFinal).split("\n"), { semLinhaDoTeste: contexto.placarDoTeste }).join("\n"));
        const consequencias = blocoConsequencias(consequenciasDoTurno(contexto.mundoAntes, data.mundo));
        atual.replaceWith(renderizado);
        if (consequencias && contexto.lance) contexto.lance.append(consequencias);
        // Inimigo final superado: o que o herói ganhou na hora (XP e um item na mochila).
        if (data.recompensa) {
          const premio = document.createElement("p");
          premio.className = "recompensa-linha";
          premio.textContent = data.recompensa;
          (contexto.lance || renderizado).after(premio);
        }
        document.querySelector("#objetivo").textContent = textoObjetivo(data);
        document.querySelector("#mundo").textContent = resumoMundo(data.mundo);
        document.querySelector("#saga-titulo").textContent = data.titulo || document.querySelector("#saga-titulo").textContent;
        preencherPainel(data.mundo, data.resumo, fichaAtual);
        const nivelAntes = fichaAtual && Number(fichaAtual.nivel);
        try {
          await atualizarFichaAventura();
        } catch (error) {
          fichaRefreshError = error.message;
        }
        momentosDoTurno(contexto.mundoAntes, data.mundo, nivelAntes);
        if (data.cota) mostrarCota(Object.assign({ diasDeTeste: cotaAtual && cotaAtual.diasDeTeste }, data.cota));
        if (String((data.mundo || {}).objetivoStatus || "").startsWith("conclu")) atualizarTopo();  // Fase 2, item 9
        document.querySelector("#comecar").hidden = true;
        // O campo não é limpo aqui: o envioDeAcao limpa só se ainda tiver o texto enviado.
        say(fichaRefreshError
          ? "A cena foi atualizada, mas não foi possível atualizar a ficha: " + fichaRefreshError
          : "");
        settled = true;
        resultado = { ok: true };
        if (acao) turnosNestaMissao += 1;
        atualizarTutorial({ teveDado: Boolean(contexto.placarDoTeste) });
        await carregarSagas();
        // Missão encerrada: Runas, Diamantes, rank, cadeados e etapas já mudaram no servidor. A cidade, o quadro de
        // missões e o HUD se atualizam agora, sem esperar o "Voltar à cidade" (playtest de 15/12).
        if (missaoEncerrada(mundoAtual)) {
          missoesHeroi = null; // o quadro (cadeados da Prova, concluídas) é pedido de novo
          carregarCidade().catch(() => {});
          carregarHudDiamantes();
        }
      } else if (event === "fechado") {
        // Os dados da ação anterior já tinham rolado: o servidor fechou aquele turno com o resultado
        // e só então segue com a ação nova. O turno fechado entra no log antes do atual.
        const anterior = novoLance();
        anterior.append(paragrafoJogador(data.acao || ""), renderizarNarracao(data.narrativa || ""));
        if (contexto.lance) contexto.lance.before(anterior);
        mundoAtual = data.mundo || mundoAtual;
        contexto.mundoAntes = data.mundo ? JSON.parse(JSON.stringify(data.mundo)) : contexto.mundoAntes;
      } else if (event === "troca" && data.rascunho) {
        // A tentativa que já escrevia falhou e o servidor tenta de novo: o rascunho some da tela.
        voz("parar");
        atual.className = "narrando";
        atual.textContent = "O narrador perdeu o fio e recomeça";
      } else if (event === "troca") {
        atual.textContent = semEmoji(data.texto || "");
      } else if (event === "erro" || event === "cota") {
        voz("parar");
        if (playerNode) playerNode.remove();
        if (data.codigo === "limite_ia" || data.codigo === "cota") cotaNarradorEsgotada(data.limite);
        mostrarErro(atual, data.mensagem || "Não foi possível narrar.");
        // Os dados já rolaram para outra frase: devolve a ação travada ao campo.
        if (data.codigo === "rolagem_pendente" && data.acao) document.querySelector("#texto").value = data.acao;
        // O servidor diz que a missão já acabou (Derrota, morte ou fim): mostra a tela de fim com
        // Recomeçar / Voltar à cidade em vez de deixar o jogador preso num erro.
        if (data.codigo === "derrotado" || data.codigo === "missao_encerrada") await mostrarFimDoServidor();
        settled = true;
        resultado = { ok: false, mensagem: data.mensagem || "Não foi possível narrar.", codigo: data.codigo || "", emAndamento: Boolean(data.emAndamento) };
      }
  };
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
      fila = fila.then(() => tratar(event, data));
    }
  }
  await fila;
  if (!settled) {
    mostrarErro(atual, "A narração parou antes de terminar. Tente de novo.");
    return { ok: false, mensagem: "A narração parou antes de terminar. Tente de novo." };
  }
  return resultado;
}

// Mesa de dados do turno: só aparece quando o motor rolou algo. O módulo 3D é baixado
// na primeira vez que alguém precisa dele; páginas sem rolagem não carregam nada.
let mesaJogoModulo = null;
// true enquanto o painel do d20 espera o clique em "Lançar o d20": nenhuma ação nova sai.
let mesaEsperandoLance = false;
async function mostrarMesaDoTurno(pedido, atual, contexto) {
  if (!pedido || !pedido.grupos || !pedido.grupos.length) return;
  const host = document.createElement("div");
  host.className = "mesa-turno";
  atual.before(host);
  const textoAntes = atual.textContent;
  // D3: enquanto a mesa rola (do "Lançar" ao fim da animação), a ação sai da frente e o dado fica à vista.
  const jogo = document.querySelector("#jogo");
  if (jogo && jogo.contains(host)) jogo.dataset.mesaRolando = "";
  try {
    mesaJogoModulo = mesaJogoModulo || await import("/static/mesa/mesa-jogo.js?v=21");
    await mesaJogoModulo.jogarPedido(host, pedido, {
      ...visualDaMesa(),
      aoEsperar: (esperando) => {
        mesaEsperandoLance = esperando;
        envioDeAcao.dadoPendente(esperando);
        if (atual.className === "narrador") return;
        atual.textContent = esperando ? "O narrador espera o seu lance." : textoAntes;
      },
    });
  } catch (error) {
    // Sem a mesa, o turno segue: os números do motor continuam nas linhas da narração.
    host.remove();
    console.warn("Mesa de dados não abriu:", error);
  } finally {
    if (jogo) delete jogo.dataset.mesaRolando;
  }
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

// "Agir" e Enter entram pela mesma função (envioDeAcao.enviarDoCampo, em static/acao.js).
const envioDeAcao = rpgCriarEnvioDeAcao({
  form: document.querySelector("#acao"),
  campo: document.querySelector("#texto"),
  botao: document.querySelector("#acao button[type=submit]"),
  aviso: document.querySelector("#acao-aviso"),
  avisoDado: document.querySelector("#acao-dado"),
  outros: [document.querySelector("#comecar")],
  enviarTurno,
  mesaPendente: () => mesaEsperandoLance,
  // Rascunho do campo por missão: sobrevive a sair pelo Início, voltar e recarregar a página.
  chaveRascunho: () => (sagaId ? "rascunhoAcao:" + sagaId : ""),
  armazenamento: localStorage,
});

document.querySelector("#comecar").addEventListener("click", () => {
  envioDeAcao.enviar({ abertura: true });
});

document.querySelector("#painel-pistas-todas").addEventListener("click", () => {
  pistasTodasAbertas = !pistasTodasAbertas;
  if (mundoAtual) preencherPainel(mundoAtual, resumoSagaAtual, fichaAtual);
});

document.querySelector("#aviso-caido-abandonar").addEventListener("click", () => {
  document.querySelector("#abandonar").click();
});

document.querySelector("#abandonar").addEventListener("click", () => {
  const menu = document.querySelector("#jogo .jogo-menu");
  if (menu) menu.open = false;
  abandonarMissao();
});

// Abandonar com confirmação. Devolve true se a missão foi abandonada.
async function abandonarMissao() {
  if (!sagaId) return false;
  const titulo = document.querySelector("#saga-titulo").textContent.trim();
  const ok = await rpgConfirmar({
    titulo: "Abandonar " + (titulo || "esta missão") + "?",
    texto: "A missão termina aqui, sem recompensa, e o progresso dela não volta. O herói volta à cidade com a vida cheia; a ficha, o nível e os itens continuam.",
    confirmar: "Abandonar missão",
    cancelar: "Continuar jogando",
  });
  if (!ok) return false;
  try {
    const data = await api("/api/sagas/" + sagaId + "/abandonar", { method: "POST", body: "{}" });
    sagaId = "";
    localStorage.removeItem("sagaId");
    say((data.linhas || []).join(" "));
    mostrarLobby();
    await carregarSagas();
    await carregarFichas();
    await carregarCidade().catch(() => {});
    return true;
  } catch (error) {
    say(error.message);
    return false;
  }
}

// Troca única do token antigo do localStorage pelo cookie HttpOnly: quem já estava logado continua logado.
async function migrarSessaoAntiga() {
  const antigo = localStorage.getItem("token");
  if (!antigo) return;
  const resposta = await fetch("/api/sessao/cookie", { method: "POST", headers: { Authorization: "Bearer " + antigo } });
  if (resposta.ok || resposta.status === 401) localStorage.removeItem("token");
  if (resposta.ok) localStorage.setItem("sessao", "1");
}

if (token) {
  migrarSessaoAntiga().catch(() => {}).then(() => abrirJogo()).catch(() => {
    token = "";
    localStorage.removeItem("sessao");
    say("Entre de novo.");
  });
}

// Altura do HUD preso no alto da missão (Vida/PE/XP): a mesa de dados usa como scroll-margin-top
// para não parar embaixo dele no celular (gravura.css, "Mesa de dados na missão").
(() => {
  const hud = document.querySelector("#cena-estado");
  const jogo = document.querySelector("#jogo");
  if (!hud || !jogo || !("ResizeObserver" in window)) return;
  new ResizeObserver(() => {
    jogo.style.setProperty("--hud-altura", hud.offsetHeight + "px");
  }).observe(hud);
})();

// Presença ("jogando agora" no painel ADM): um sinal leve a cada 30 s enquanto a aba está aberta e
// visível. Manda só a tela atual e, numa aventura, o id dela. Aba escondida ou fechada: não manda nada,
// e o servidor tira a conta de online em até 2 min.
(() => {
  const INTERVALO = 30000;
  let ultimoEnvio = 0;
  function telaAtual() {
    const visivel = (sel) => { const n = document.querySelector(sel); return n && !n.hidden; };
    if (document.querySelector("#loja-dialog[open]")) return { tela: "loja" };
    if (visivel("#duelo")) return { tela: "duelo" };
    if (visivel("#grupo-mesa")) return { tela: "grupo" };
    if (!jogoEl.hidden) return { tela: "aventura", sagaId: sagaId || "" };
    if (!lobbyEl.hidden) {
      const aba = document.querySelector("#lobby .lobby-abas [role=tab][aria-selected=true]");
      const nome = aba ? aba.dataset.tela : "herois";
      return { tela: nome === "herois" ? "cidade" : "lobby-" + nome };
    }
    return null;
  }
  function enviar() {
    if (!token || document.visibilityState !== "visible") return;
    const onde = telaAtual();
    if (!onde) return;
    ultimoEnvio = Date.now();
    fetch("/api/presenca", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(onde),
      keepalive: true,
    }).catch(() => {});
  }
  setInterval(enviar, INTERVALO);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && Date.now() - ultimoEnvio > 5000) enviar();
  });
  // Primeiro sinal logo depois de entrar (o lobby aparece) sem esperar 30 s.
  new MutationObserver(() => { if (!lobbyEl.hidden && Date.now() - ultimoEnvio > 5000) enviar(); })
    .observe(lobbyEl, { attributes: true, attributeFilter: ["hidden"] });
  enviar();
})();

// "créditos" (Técnicas) e qualquer link para #credito-srd abrem a dobra "Licença SRD" do rodapé (UX-4).
document.addEventListener("click", (event) => {
  const link = event.target.closest && event.target.closest('a[href="#credito-srd"]');
  const dobra = document.querySelector(".credito-srd-dobra");
  if (link && dobra) dobra.open = true;
});
