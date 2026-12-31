// Auditoria de UX (A11): "1 Runa", "2 Runas" (antes saía "1 Runas").
function rotuloRunas(n) {
  return n + (Number(n) === 1 ? " Runa" : " Runas");
}

const statusEl = document.querySelector("#status");
const authEl = document.querySelector("#auth");
const lobbyEl = document.querySelector("#lobby");
const jogoEl = document.querySelector("#jogo");
// Cartão 375: a tela da missão solo é o componente único (static/missao-tela.js), montado em #jogo quando a primeira
// missão abre (fora da primeira tela). O que se liga aos nós dela espera a montagem: aoMontarSolo(fn).
let logEl = null;
const ligacoesDoSolo = [];
function aoMontarSolo(fn) { ligacoesDoSolo.push(fn); }
const fichaDialog = document.querySelector("#ficha-dialog");
const asiEl = document.querySelector("#asi");
// Sessão em cookie HttpOnly: o navegador manda o cookie sozinho e o JS nunca vê o token. Aqui fica só a
// marca "há sessão" (localStorage "sessao"). O "token" antigo do localStorage é trocado pelo cookie uma vez.
let token = localStorage.getItem("sessao") || (localStorage.getItem("token") ? "1" : "");
let sagaId = "";
let fichaAtual = null;
// O diálogo da ficha (#ficha-aventura) também abre para o herói da mesa em grupo e do duelo
// (rpgFichaAventura), que não é o fichaAtual do fluxo solo: as ações do diálogo miram o herói
// EXIBIDO, guardado a cada preencherFichaAventura.
let fichaAventuraId = "";
let fichaAventuraMundo = null;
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
let missoesForaDoQuadro = []; // cartão 300: o que o herói jogou e saiu do quadro (a Prova feita)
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
  // As linhas do motor trazem emoji (📦, 🧪); o aviso mostra o texto sem eles (auditoria de UX, A04).
  const limpo = typeof semEmoji === "function" ? semEmoji(texto) : texto;
  if (window.rpgAviso) rpgAviso.mostrar(limpo, tipo, acao);
  else say(limpo);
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
    status.textContent = "Rascunho privado · o efeito ainda não vale nas regras";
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

// Tela de carregamento do jogo (static/carregando.js): só aparece se a espera passar de 300 ms e some sozinha no teto.
// Sem o módulo (falhou ao baixar), a promessa segue igual, sem tela.
function carregando(promessa, opcoes) {
  return window.rpgCarregando ? window.rpgCarregando.durante(promessa, opcoes) : promessa;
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
      aviso.textContent = (restantes === 1 ? "Ainda resta 1 ponto." : "Ainda restam " + restantes + " pontos.") + " Você pode criar assim, mas pontos não gastos não ficam guardados.";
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
      ["Resistências", (item.salvaguardas || []).map(nomeAtributo).join(" e ")],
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
  atualizarDicaVia(sugestaoAtual);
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

// Reserva curta (decisão do Erick, 23/12/2026): Espadachim e Furioso (reserva "nenhuma") só têm PE com Via,
// e é um PE curto, de técnicas do 1º círculo. A dica diz isso com e sem Via; sem Via, a classe luta pela Ficha.
const DICA_RESERVA_CURTA_SEM_VIA = "Com uma Via, esta classe ganha uma reserva curta de PE: só técnicas do 1º círculo. Sem Via, ela luta com as habilidades da classe, na Ficha.";
const DICA_RESERVA_CURTA_COM_VIA = "Reserva curta: esta classe ganha pouco PE pela Via, só para técnicas do 1º círculo.";

function atualizarDicaVia(data) {
  const dica = document.querySelector("#via-dica");
  if (!dica) return;
  const vazia = !document.querySelector("#via").value;
  const classe = catalogo.classes.find((item) => item.id === document.querySelector("#classe").value);
  const curta = Boolean(classe && classe.reserva === "nenhuma");
  dica.hidden = !vazia && !curta;
  if (curta && !vazia) {
    dica.textContent = DICA_RESERVA_CURTA_COM_VIA;
    return;
  }
  if (!vazia) return;
  let texto = curta ? DICA_RESERVA_CURTA_SEM_VIA : "Classes marciais podem escolher uma Via para ganhar Pontos de Energia.";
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
// Cartão 205: campo obrigatório vazio não abre o balão do navegador (vem na língua dele, "Please fill out
// this field."). O aviso sai em português, no lugar de aviso do formulário (#auth-erro) ou na linha de status.
document.addEventListener("invalid", (event) => {
  event.preventDefault();
  const campo = event.target;
  if (campo.form && campo.form.querySelector(":is(input,select,textarea):invalid") !== campo) return; // um aviso por envio: o 1º campo (fieldset também casa com :invalid)
  const nome = campo.labels && campo.labels[0] ? "o campo “" + campo.labels[0].textContent.trim() + "”" : "este campo";
  const v = campo.validity;
  const texto = v.customError ? campo.validationMessage
    : v.valueMissing ? "Preencha " + nome + "."
    : v.tooShort ? "Use pelo menos " + campo.minLength + " caracteres n" + nome + "." // "no campo …" / "neste campo"
    : "Confira " + nome + ".";
  campo.setAttribute("aria-invalid", "true");
  campo.focus();
  let aviso = campo.form && campo.form.querySelector('[role="alert"]');
  if (!aviso && campo.closest("dialog")) { // dentro de diálogo a linha de status fica atrás do véu: aviso logo abaixo do campo
    aviso = campo.nextElementSibling && campo.nextElementSibling.dataset.validacao !== undefined ? campo.nextElementSibling : document.createElement("p");
    aviso.className = "campo-erro"; aviso.dataset.validacao = ""; aviso.setAttribute("role", "alert"); campo.after(aviso);
  }
  if (aviso) aviso.textContent = texto; else say(texto);
}, true);
document.addEventListener("input", (event) => {
  const campo = event.target;
  if (campo.getAttribute("aria-invalid") !== "true") return;
  campo.removeAttribute("aria-invalid");
  if (campo.nextElementSibling && campo.nextElementSibling.dataset.validacao !== undefined) campo.nextElementSibling.remove();
}, true);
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
  carregando(entrar(criar ? "/api/cadastro" : "/api/entrar"))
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
let inicialDaConta = "?"; // fallback do círculo do topo quando não há herói ativo (ver atualizarAvatarTopo)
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
  // O HUD de quem entrou (moedas, avatar e sino) aparece antes de tudo: as preferências abaixo (cota, tinta, som, voz)
  // mexem em módulos à parte, e uma falha em qualquer uma delas deixava as moedas escondidas (relato do Erick, 21/12).
  document.querySelector("#abrir-loja").hidden = false;
  document.querySelector("#menu-conta").hidden = false;
  document.querySelector("#avisos").hidden = false;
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
  ritmoEscolhido = Boolean(jogador.preferencias && jogador.preferencias.ritmoMesaEscolhido);
  const prefsSom = jogador.preferencias || {};
  somMesa = { volume: Number.isInteger(prefsSom.volumeMesa) ? prefsSom.volumeMesa : 35, mudo: prefsSom.somMudo === true };
  mostrarBotaoSom();
  mostrarVolumeMesa();
  import("/static/mesa/som.js").then((m) => m.configurarSom(somMesa)).catch(() => {});
  aplicarPrefsVoz(prefsSom.voz);
  window.rpgMolduraEmUso = visualMesa.moldura || "padrao";
  const nomeConta = String(jogador.usuario || "");
  inicialDaConta = (nomeConta.charAt(0) || "?").toUpperCase();
  atualizarAvatarTopo();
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
var ritmoEscolhido = false; // a pessoa já escolheu o ritmo alguma vez (servidor: ritmoMesaEscolhido)
var rolouNaSessao = false;
var somMesa; // preferência do perfil: { volume 0-100, mudo }
// Cartão 105 (decisão do Erick, 23/12): quem nunca escolheu vê a Longa na 1ª rolagem da sessão e a Rápida nas outras.
function ritmoDaRolagem() {
  return ritmoEscolhido ? ritmoMesa || "normal" : rolouNaSessao ? "rapido" : "normal";
}
// paraRolar: a chamada é de uma rolagem de verdade (conta como a 1ª da sessão); o mapa só lê o marcador.
function visualDaMesa(paraRolar) {
  const ritmo = ritmoDaRolagem();
  if (paraRolar) rolouNaSessao = true;
  return { ...visualMesa, ritmo, aoMudarRitmo: salvarRitmoMesa, som: somMesa || { volume: 35, mudo: false }, aoMudarSom: salvarSomMesa };
}
// ⋯ → Rolagem (missão e mesa): só as duas opções, guardadas no perfil.
function rolagemDoMenu() {
  return { nome: () => (ritmoDaRolagem() === "rapido" ? "Rápida" : "Longa"), alternar: () => salvarRitmoMesa(ritmoDaRolagem() === "rapido" ? "normal" : "rapido") };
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
// O mesmo botão no ⋯ da missão e no ⋯ da mesa em grupo (mesa espelho, 22/12).
function mostrarBotaoSom() {
  const mudo = Boolean(somMesa && somMesa.mudo);
  document.querySelectorAll("#som-alternar, #grupo-som-alternar").forEach((b) => {
    b.setAttribute("aria-pressed", String(mudo));
    b.textContent = mudo ? "Ligar os sons" : "Silenciar os sons";
  });
}
document.querySelectorAll("#som-alternar, #grupo-som-alternar").forEach((b) =>
  b.addEventListener("click", () => salvarSomMesa({ mudo: !(somMesa && somMesa.mudo) })));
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
// O corpo do herói ativo manda no gênero da voz do narrador (voz.js): herói feminino, voz
// feminina; masculino, voz masculina. Sem corpo gravado, "" e o módulo usa o automático antigo.
const corpoDoHeroiAtual = () => (fichaAtual && fichaAtual.corpo) || "";
function atualizarGeneroDaVoz() {
  if (vozModulo) vozModulo.then((m) => m.generoDoHeroi(corpoDoHeroiAtual())).catch(() => {});
}
function carregarVoz() {
  vozModulo = vozModulo || import("/static/voz.js?v=2").then(async (m) => {
    await m.iniciar({
      prefs: vozPrefs,
      genero: corpoDoHeroiAtual(),
      ehMecanica: (linha) => ehLinhaMecanica(linha) || LINHA_ZONA.test(linha),
      salvar: salvarPrefsVoz,
      aviso: say,
    });
    m.generoDoHeroi(corpoDoHeroiAtual());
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
      m.generoDoHeroi(corpoDoHeroiAtual());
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
  ritmoEscolhido = true;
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
        texto: "Custa " + rotuloRunas(oferta.preco) + ". Você fica com " + (cidadeData.runas - oferta.preco) + ".",
        confirmar: "Comprar por " + rotuloRunas(oferta.preco),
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

// Anime.js PR 1 (cartão 135): o ajudante das animações (static/animar.js) e o Anime.js baixam só quando Aventuras
// ou a missão abrem; a primeira tela (Heróis) não paga por eles. Falhou a carga: nada se anima, a tela é a mesma.
const ANIMAR_JS = "/static/animar.js?v=4";
function prepararAnimacao() {
  return carregarTardio(ANIMAR_JS).then(() => window.rpgAnimar.preparar()).catch(() => null);
}
window.rpgPrepararAnimacao = prepararAnimacao; // a ranqueada (duelo-tela.js, rankings-entrada.js, pos-partida.js) pede por aqui

// Pedido do Erick (23/12): nível novo com o PV pendente abre o momento de rolar o dado de vida (static/vida-nivel.js,
// baixado só quando há pendência; a rolagem é a mesa de dados do jogo, baixada só no toque em rolar). Não trava o
// turno: o servidor já resolveu o turno; a rolagem é um pedido à parte.
const VIDA_NIVEL_JS = "/static/vida-nivel.js?v=3";
function temVidaPendente(ficha) {
  const p = ficha && ficha.ficha && ficha.ficha.vidaPendente;
  return Array.isArray(p) && p.length > 0;
}
function momentoDaVida(ficha, forcar = false) {
  if (!temVidaPendente(ficha)) return Promise.resolve({ rolou: false });
  const naMissao = !jogoEl.hidden && sagaId;
  return carregarTardio(VIDA_NIVEL_JS)
    // visual: o da mesa do perfil (ritmo Normal/Rápido, tabuleiro, dados, som), lido na hora do toque em rolar.
    .then(() => window.rpgVidaNivel.abrir(ficha, { api, forcar, sagaId: naMissao ? sagaId : "", aoRolar: aplicarVidaRolada, visual: visualDaMesa }))
    .catch(() => ({ rolou: false }));
}
// Mesa em grupo (static/grupo.js): o topo da mesa avisa a pendência; a ficha vem daqui. Uma busca por vez, e
// nenhuma enquanto o momento está aberto ou o jogador o fechou nesta visita.
let vidaDaMesaBuscando = false;
window.rpgMomentoDaVida = (personagemId) => {
  if (vidaDaMesaBuscando || !personagemId) return;
  if (window.rpgVidaNivel && window.rpgVidaNivel.ocupado(personagemId)) return;
  vidaDaMesaBuscando = true;
  api("/api/personagens")
    .then((fichas) => momentoDaVida(fichas.find((f) => f.id === personagemId)))
    .catch(() => {})
    .finally(() => { vidaDaMesaBuscando = false; });
};
function aplicarVidaRolada(resposta) {
  const nova = resposta && resposta.personagem;
  if (nova && fichaAtual && fichaAtual.id === nova.id) fichaAtual = Object.assign({}, nova, { detalhamento: fichaAtual.detalhamento || nova.detalhamento });
  if (nova && Array.isArray(fichasAtuais)) fichasAtuais = fichasAtuais.map((f) => (f.id === nova.id ? nova : f));
  const daqui = ((resposta && resposta.missoes) || []).find((m) => m.sagaId && m.sagaId === sagaId);
  if (daqui && mundoAtual && !jogoEl.hidden) {
    // O PV da missão sobe na hora: o HUD mostra o "+N PV" junto da barra e o painel relê a ficha.
    mundoAtual.vida = daqui.vida;
    mundoAtual.vidaMax = daqui.vidaMax;
    hudSolo(mundoAtual);
    atualizarFichaAventura().catch(() => {});
  }
}
const BESTIARIO_JS = "/static/bestiario.js?v=2";

// HUD enxuto da missão (Missão 13 do Astra; docs/fases/fase-hud-missao.md): CSS e JS à parte, fora da primeira tela.
// O módulo só monta a faixa depois do CSS chegar, e as regras que escondem o topo antigo dependem da faixa montada:
// nunca fica a tela sem topo nenhum.
const HUD_MISSAO_CSS = "/static/hud-missao.css?v=8";
const HUD_MISSAO_JS = "/static/hud-missao.js?v=2";
let hudMissaoCarregando = null;
function carregarHudMissao() {
  hudMissaoCarregando = hudMissaoCarregando || new Promise((pronto, falhou) => {
    const css = Object.assign(document.createElement("link"), { rel: "stylesheet", href: HUD_MISSAO_CSS });
    css.onload = () => carregarTardio(HUD_MISSAO_JS).then(() => { ligarHudSolo(); pronto(window.rpgHudMissao); }, falhou);
    css.onerror = () => { css.remove(); falhou(new Error("Não deu para carregar o HUD agora.")); };
    document.head.append(css);
  }).catch((erro) => { hudMissaoCarregando = null; throw erro; });
  return hudMissaoCarregando;
}
window.rpgCarregarHudMissao = carregarHudMissao;

// O loja.js só baixa quando a Loja abre (plano de 15/12, item 9: a primeira tela não o usa). Sem ele, a janela abre
// e as abas de Runas mostram o aviso de erro; a aba Visuais (colecao.js) não depende dele.
let lojaJsCarregando = null;
function carregarLojaJs() {
  if (!document.querySelector("link[data-loja]")) {
    const css = document.createElement("link");
    css.dataset.loja = "";
    css.rel = "stylesheet";
    css.href = "/static/loja-visuais.css?v=1";
    css.onerror = () => css.remove();
    document.head.append(css);
  }
  lojaJsCarregando = lojaJsCarregando || new Promise((pronto, falhou) => {
    const script = document.createElement("script");
    script.src = "/static/loja.js?v=14";
    script.onload = pronto;
    script.onerror = () => { lojaJsCarregando = null; script.remove(); falhou(new Error("Não deu para abrir a Loja agora. Tente de novo.")); };
    document.head.append(script);
  });
  return lojaJsCarregando;
}

// Regra do Erick (23/12): na cidade a Loja é uma tela do lobby e o menu de navegação continua à vista
// e tocável (no celular, a barra de baixo). O diálogo entra no #lobby, depois das telas irmãs, e abre
// sem modal (show), em fluxo; a aba Loja fica selecionada como qualquer irmã. Fora da cidade (missão,
// duelo) ele volta ao lugar de origem e abre modal, como sempre: ali a barra não existe e o HUD manda.
const lojaLugarOriginal = document.createComment("lugar da Loja fora da cidade");
lojaDialog.before(lojaLugarOriginal);
let abaAntesDaLoja = null;
function lojaEmTela() { return lojaDialog.open && lojaDialog.dataset.modo === "tela"; }
function abrirJanelaLoja() {
  const naCidade = !lobbyEl.hidden;
  if (lojaDialog.open && (lojaDialog.dataset.modo === "tela") === naCidade) return;
  if (lojaDialog.open) { abaAntesDaLoja = null; lojaDialog.close(); }
  if (naCidade) {
    const abaLoja = document.querySelector("#tela-tab-loja");
    const ativa = [...abaLoja.closest("[role=tablist]").querySelectorAll("[role=tab]")]
      .find((tab) => tab !== abaLoja && tab.getAttribute("aria-selected") === "true");
    abaAntesDaLoja = ativa ? ativa.id : (abaAntesDaLoja || "tela-tab-herois");
    const telas = lobbyEl.querySelectorAll(":scope > .lobby-tela");
    telas[telas.length - 1].after(lojaDialog);
    lojaDialog.dataset.modo = "tela";
    ativarAba("tela-tab-loja");
    lojaDialog.show();
    const lobby = document.querySelector("#lobby");
    if (lobby.getBoundingClientRect().top < 0) lobby.scrollIntoView({ block: "start" });
  } else {
    lojaLugarOriginal.after(lojaDialog);
    delete lojaDialog.dataset.modo;
    lojaDialog.showModal();
  }
}

// Verdadeiro do pedido de abrir até a janela abrir (o loja.js pode estar baixando): o ouvinte de `close` da aba Loja
// usa isto para ignorar o `close` atrasado de um fechamento anterior.
// Cartão 303: a prévia da Moldura na Loja leva o herói ativo (foto ou gravura da raça), o mesmo do avatar do topo.
function heroiDaPrevia() {
  const f = (fichasAtuais || []).find((x) => x.id === cidadePersonagemId);
  return f ? { nome: f.rotulo || f.nome || "", nivel: f.nivel || 1, retrato: (f.ficha || {}).retrato || null, racaId: f.racaId || "", corpo: f.corpo || "" } : null;
}
let lojaAbrindo = false;
async function abrirLoja(aba) {
  lojaAbrindo = true;
  try {
    ativarAba(aba || "loja-tab-mesa");
    await carregando(carregarLojaJs()).catch((error) => say(error.message));
    renderizarLojaRunas();
    abrirJanelaLoja();
  } finally {
    lojaAbrindo = false;
  }
  // A aba escolhida aparece inteira no trilho (no celular, "Diamantes" fica fora da tela).
  const escolhida = lojaDialog.querySelector('.loja-abas [role=tab][aria-selected="true"]');
  if (escolhida) escolhida.scrollIntoView({ block: "nearest", inline: "nearest" });
  atualizarSombrasAbasLoja();
  try {
    colecaoModulo = colecaoModulo || await import("/static/mesa/colecao.js?v=19");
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
      heroi: heroiDaPrevia,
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
// Qualquer aba: a escolhida entra na vista.
lojaDialog.querySelectorAll(".loja-abas [role=tab]").forEach((aba) => aba.addEventListener("click", () => {
  aba.scrollIntoView({ block: "nearest", inline: "nearest" });
}));
// Esc com um detalhe aberto fecha só o detalhe; com nada aberto, fecha a Loja.
lojaDialog.addEventListener("cancel", (event) => {
  if (!document.querySelector("#loja-painel-runas").hidden && window.rpgLoja && rpgLoja.fecharDetalhe(document.querySelector("#loja-runas"))) event.preventDefault();
});
// Na tela da cidade (sem modal) o navegador não manda o Esc ao diálogo: aqui ele fecha só o detalhe
// aberto. A Loja em si não fecha no Esc — sai-se dela pela barra de navegação, como das irmãs.
// Ouve no documento: abrir o detalhe redesenha a grade e o foco sai da Loja. Com uma janela modal
// por cima (confirmar compra), o Esc é dela.
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || !lojaEmTela() || document.querySelector("dialog:modal")) return;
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
      }, avisar: say, ritmo: () => ritmoMesa || "normal", som: () => somMesa || { volume: 35, mudo: false }, aoMudarSom: salvarSomMesa, heroi: heroiDaPrevia });
  } catch (error) {
    say(error.message);
  }
}
// O diamantes.js só baixa quando a aba Diamantes abre (a primeira tela não carrega a compra).
let diamantesCarregando = null;
function carregarDiamantes() {
  diamantesCarregando = diamantesCarregando || new Promise((pronto, falhou) => {
    const script = document.createElement("script");
    script.src = "/static/diamantes.js?v=10";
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

// Créditos: a tela vive em static/creditos.js, também carregada só no primeiro toque.
document.querySelector("#abrir-creditos").addEventListener("click", () => import("/static/creditos.js?v=1").then((m) => m.abrir({ api })).catch((error) => say(error.message)));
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
  // Clique no fundo fecha a janela (missão, duelo); na tela da cidade não há fundo: o clique é na própria tela.
  if (event.target === lojaDialog && !lojaEmTela()) lojaDialog.close();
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
  document.querySelector("#torre").hidden = true;
  lobbyEl.hidden = false;
  atualizarTopo();
}

// Fase 2, item 9: o topo do lobby e o da mesa vêm da mesma fonte (/api/topo; a mesa em grupo manda o mesmo pedaço
// a cada rodada): Runas, Diamantes, nível, XP e turnos frescos, sem recarregar a página.
async function atualizarTopo() {
  if (!jogadorId) return;
  try {
    const topo = await api("/api/topo" + (cidadePersonagemId ? "?personagemId=" + encodeURIComponent(cidadePersonagemId) : ""));
    aplicarTopo(topo);
    // Só o /api/topo do lobby traz o evento: o topo da mesa (rpgTopoDaMesa) não mexe no sininho.
    if (topo) mostrarEvento(topo.eventos || []);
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
// Evento sazonal no ar (app/eventos.py): nada de faixa na tela (desenho do Erick, 21/12) — quem avisa é o sininho
// do topo, que pulsa e entra na conta do selo; a lista de eventos mora no painel dele, desenhada pelo
// renderizarSino (duelos.js), e o "Entrar no portal" de cada item abre a missão do evento. Quem decide se está
// no ar é o servidor: sem os campos "evento"/"eventos" nas respostas, o sino fica quieto.
let eventosNoAr = [];
function mostrarEvento(entrada) {
  // O /api/topo manda a lista inteira ("eventos"): ela é a foto do momento e substitui a anterior.
  // O /api/aventuras manda o evento em destaque ("evento", um só, o mesmo do portal da Guilda): ele entra
  // na lista sem apagar os demais que o topo já mostrou.
  if (Array.isArray(entrada)) {
    eventosNoAr = entrada.filter((e) => e && e.missaoId);
  } else if (entrada && entrada.missaoId) {
    eventosNoAr = [...eventosNoAr.filter((e) => e.id !== entrada.id), entrada];
  }
  window.rpgEventosNoAr = eventosNoAr;
  const sino = document.querySelector("#avisos");
  if (sino) sino.classList.toggle("com-evento", eventosNoAr.length > 0);
  if (window.rpgRenderizarSino) window.rpgRenderizarSino();
}
window.rpgMostrarEvento = mostrarEvento;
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
document.querySelector("#ver-termo").addEventListener("click", async () => {
  await carregarTardio(TERMO_JS);
  window.rpgTermo.mostrar(await api("/api/termo"));
});

async function abrirJogo(jogador) {
  authEl.hidden = true;
  if (!jogador) jogador = await api("/api/eu");
  if (jogador.termo && jogador.termo.pendente) {
    if (window.rpgCarregando) window.rpgCarregando.esconder(); // o modal do termo precisa da tela
    jogador = await pedirTermo(jogador.termo);
  }
  mostrarJogador(jogador);
  await carregarFichas();
  await carregarMissoes().catch(() => {});
  await carregarCidade().catch((error) => say(error.message));
  const features = await api("/api/saude");
  ligarArvore(Boolean(features.arvore));
  const oficinaEnabled = Boolean(features.oficina);
  document.querySelector("#estudio").hidden = !oficinaEnabled;
  if (oficinaEnabled) await carregarBiblioteca();
  if (window.rpgDuelos) await rpgDuelos.carregar().catch((error) => say(error.message));
  if (window.rpgGrupo) rpgGrupo.carregar().catch(() => {});
  await carregarSagas();
  // A entrada sempre pousa no saguão: a missão salva espera em "Em andamento" e só reabre por toque.
  mostrarLobby();
}


// Fase 2, item 25: sem herói, um toque num herói pronto leva direto à primeira cena (static/jogar-agora.js).
function mostrarJogarAgora() {
  carregarTardio("/static/jogar-agora.js?v=2").then(() => window.rpgJogarAgora.montar(document.querySelector("#jogar-agora"), {
    api,
    aoComecar: async (fichaId, missao) => {
      await carregarFichas();
      await criarMissao(fichaId, missao);
    },
  })).catch(() => {});
}

// Fase 2, item 27: recompensa diária e convite de amigo (static/retorno.js), no lobby de quem já tem herói.
function mostrarRetorno() {
  carregarTardio("/static/jogar-agora.js?v=2")
    .then(() => carregarTardio("/static/retorno.js?v=1"))
    .then(() => window.rpgRetorno.montar(document.querySelector("#retorno-diario"), {
      api, personagemId: () => cidadePersonagemId, aoGanhar: () => carregarCidade().catch(() => {}),
    })).catch(() => {});
}

async function carregarFichas() {
  const fichas = await api("/api/personagens");
  fichasAtuais = fichas;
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
        personagemId: ficha.id,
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
    // Limpeza do herói (21/12): apagar mora no cartão, numa lixeira por herói (saiu o ⋯ do painel). O fluxo é o
    // mesmo de antes, apagarPersonagem, que pede confirmação: nunca apaga num toque só.
    const lixeira = document.createElement("button");
    lixeira.type = "button";
    lixeira.className = "ficha-apagar";
    lixeira.setAttribute("aria-label", "Apagar " + (ficha.rotulo || ficha.nome));
    lixeira.title = "Apagar " + (ficha.rotulo || ficha.nome);
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    ["M4.5 7h15", "M9.5 7V4.5h5V7", "M6.5 7l1 13h9l1-13", "M10.5 11v5.5M13.5 11v5.5"].forEach((d) => {
      const traco = document.createElementNS("http://www.w3.org/2000/svg", "path");
      traco.setAttribute("d", d);
      svg.append(traco);
    });
    lixeira.append(svg);
    lixeira.addEventListener("click", (event) => {
      event.stopPropagation();
      apagarPersonagem(ficha).catch((error) => say(error.message));
    });
    card.append(lixeira);
    if (acoes.childElementCount) card.append(acoes);
    grade.append(card);
  });
  destacarSelecionado();
  renderizarHub();
  // Boas-vindas só para quem ainda não tem herói (UX5-02, R6): com herói, o card de retomada guia.
  if (fichas.length) document.querySelector("#boas-vindas").hidden = true;
  if (fichas.length) carregarAmigosOnline().catch(() => {});
  // Subiu de nível e não rolou a vida (fechou a tela, subiu na mesa): o momento volta no saguão. Na entrada do jogo o
  // saguão ainda está escondido (abrirJogo o mostra no fim): vale "fora da missão, do duelo e da mesa".
  if (jogoEl.hidden && document.querySelector("#duelo").hidden && document.querySelector("#grupo-mesa").hidden) {
    const escolhida = ativas.find((ficha) => ficha.id === cidadePersonagemId) || ativas.find(temVidaPendente);
    momentoDaVida(temVidaPendente(escolhida) ? escolhida : ativas.find(temVidaPendente))
      .then((r) => { if (r && r.rolou) carregarFichas().catch(() => {}); });
  }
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
function irParaPreparacao() {
  irParaAventuras();
  document.querySelector("#aventuras-ranks button").focus({ preventScroll: true });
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
  atualizarPainel();
}

// HUD (UX5-05): herói ativo, nível e XP numa linha; o toque abre a tela do Herói.
function atualizarHudHeroi() {
  const botao = document.querySelector("#hud-heroi");
  if (!botao) return;
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  botao.hidden = !ficha;
  atualizarAvatarTopo(ficha);
  if (!ficha) return;
  const progresso = (ficha.detalhamento && ficha.detalhamento.progresso) || {};
  document.querySelector("#hud-heroi-nome").textContent = ficha.nome;
  document.querySelector("#hud-heroi-nivel").textContent = "nv " + (ficha.nivel || 1);
  const pct = progresso.xpProximoNivel == null ? 100 : Math.max(0, Math.min(100, Math.round(100 * (progresso.xp || 0) / Math.max(1, progresso.xpProximoNivel))));
  document.querySelector("#hud-xp-cheio").style.width = pct + "%";
  botao.setAttribute("aria-label", ficha.nome + ", nível " + (ficha.nivel || 1)
    + (progresso.xpProximoNivel == null ? ", nível máximo" : ", XP " + (progresso.xp || 0) + " de " + progresso.xpProximoNivel) + ": abrir o herói");
}

// O círculo do topo é o HERÓI ATIVO (ordem do Erick, 21/12: "ele vai se orientar conforme a foto de perfil;
// se ele tem vários personagens, ele muda conforme"): a foto que o jogador subiu, a gravura da raça dele ou,
// em último caso, a inicial DO HERÓI — nunca a inicial da conta. O clique segue abrindo o menu da conta.
// Sem herói ativo (conta nova), o círculo volta à inicial da conta: não há herói para mostrar.
// Mesa espelho (22/12): com a mesa em grupo aberta, o círculo mostra o herói que o jogador LEVOU para a mesa
// (o mesmo da Vida/PE/XP do topo dela), não o herói ativo do lobby; ao sair, volta ao ativo.
let heroiDoTopo = null;
window.rpgHeroiDoTopo = (id) => {
  if ((id || null) === heroiDoTopo) return;
  heroiDoTopo = id || null;
  atualizarAvatarTopo();
};
function atualizarAvatarTopo(ficha) {
  const caixa = document.querySelector("#avatar-conta");
  if (!caixa) return;
  const mesaAberta = !(document.querySelector("#grupo-mesa") || { hidden: true }).hidden;
  const daMesa = heroiDoTopo && mesaAberta && (fichasAtuais || []).find((f) => f.id === heroiDoTopo);
  const ativo = daMesa || ficha || (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  if (!ativo || !window.rpgRetrato) {
    caixa.classList.remove("com-retrato");
    caixa.textContent = inicialDaConta;
    return;
  }
  const retrato = (ativo.ficha || {}).retrato || null;
  const ctx = { nome: ativo.rotulo || ativo.nome || "", racaId: ativo.racaId || "", corpo: ativo.corpo || "" };
  if (!rpgRetrato.temImagem(retrato, ctx)) {
    caixa.classList.remove("com-retrato");
    caixa.textContent = (ctx.nome.charAt(0) || "?").toUpperCase();
    return;
  }
  caixa.replaceChildren(rpgRetrato.avatar({ retrato, nome: ctx.nome, racaId: ctx.racaId, corpo: ctx.corpo }));
  caixa.classList.add("com-retrato");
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
  // Na missão, o contador saiu do topo: só o aviso discreto, uma vez, ao chegar no último turno do dia.
  if (window.rpgHudMissao && !jogoEl.hidden) window.rpgHudMissao.turnos(window.rpgCota.visivel(cota));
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
  const chip = el.closest(".moeda-saldo, .hud-chip");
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

function atualizarHudMoedas() {
  const runas = cidadeData && typeof cidadeData.runas === "number" ? cidadeData.runas : null;
  const chipRunas = document.querySelector("#hud-runas-chip");
  if (chipRunas) {
    chipRunas.hidden = runas == null;
    if (runas != null) contarNumero(document.querySelector("#hud-runas"), runas);
  }
  const elDiamantes = document.querySelector("#hud-diamantes");
  const diamantes = elDiamantes.dataset.valor != null ? elDiamantes.dataset.valor : elDiamantes.textContent;
  document.querySelector("#abrir-loja").setAttribute("aria-label", "Loja: " + diamantes + " Diamantes" + (runas != null ? ", " + rotuloRunas(runas) : ""));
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
  // Limpeza do herói (21/12): o painel não repete o nome e a classe em destaque (o cartão escolhido e a barra de cima
  // já nomeiam o herói). O nome fica só no rótulo da seção, para o leitor de tela saber de quem é o painel.
  hub.setAttribute("aria-label", ficha.rotulo || ficha.nome);
  document.querySelector("#treinar").disabled = !cidadePersonagemId;
  document.querySelector("#arena").disabled = !cidadePersonagemId;
  // Treino contra bot (UX5-02): mora em Duelos, com o herói escolhido em Heróis.
  // A linha não anuncia o herói (o topo já diz quem joga — a mesma redundância da linha "Jogando com" de
  // Aventuras, ordem do Erick de 21/12): ela só aparece sem herói ativo, com o aviso de escolher um.
  const heroiTreino = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  const treinoHeroi = document.querySelector("#treino-heroi");
  treinoHeroi.hidden = Boolean(heroiTreino);
  treinoHeroi.textContent = heroiTreino ? "" : "Escolha um herói em Heróis para treinar.";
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

async function carregarSagas() {
  const sagas = await api("/api/sagas").catch((erro) => {
    aventurasCargas.campanhas = cidadePersonagemId || ""; // elas só são pedidas depois desta
    chegou("sagas", true);
    throw erro;
  });
  sagasLista = sagas;
  aventurasCargas.sagas = true;
  if (window.rpgDuelos) rpgDuelos.aventuras(sagas);
  atualizarPainel();
  esconderBoasVindasSeJogou(sagas);
  carregarCampanhas().catch((error) => say(error.message));
  return sagas;
}

// =====================================================================
// Aventuras por rank (20/12): quatro visões (Para jogar, Em andamento, Histórico, Todas), os ranks E a S e, no rank
// tocado, uma lista só com todo o conteúdo dele. Aqui ficam só as cargas; a lista, o detalhe e "Iniciar" moram em
// static/aventuras.js, que só baixa quando Aventuras abre (a primeira tela é Heróis).
// =====================================================================
var mesasDaConta = []; // as mesas em grupo da conta (static/grupo.js, evento "rpg:mesas")
var modAventuras = null;
// O que já chegou do servidor, e para qual herói: Aventuras só desenha com tudo em mãos (static/aventuras.js, pronto()). Carga
// que falhou também conta: o erro aparece no aviso e a tela não fica presa esperando.
var aventurasCargas = {};
function chegou(nome, valor) {
  aventurasCargas[nome] = valor;
  atualizarPainel();
}
// Quem volta de uma partida espera os dados novos: a lista de antes não aparece para trocar na frente do jogador.
function aventurasDeNovo(...nomes) {
  nomes.forEach((nome) => chegou(nome, null));
}
async function cargaDoHeroi(nome, buscar) {
  const heroi = cidadePersonagemId || "";
  const vale = () => heroi === (cidadePersonagemId || ""); // não: trocou de herói no meio do caminho
  try {
    const data = await buscar(heroi);
    if (!vale()) return null;
    aventurasCargas[nome] = heroi;
    return data;
  } catch (erro) {
    if (vale()) chegou(nome, heroi);
    throw erro;
  }
}

function painelAventuras() {
  prepararAnimacao(); // em paralelo com o módulo: a cascata das cartas já encontra o Anime.js na primeira abertura
  return import("/static/aventuras.js?v=7").then((m) => { modAventuras = m; m.atualizar(); return m; });
}

// vista: jogar, andamento, historico ou todas. alvo (opcional): o conteúdo que abre, já no rank dele.
function irParaAventuras(alvo, vista) {
  // A vista certa é desenhada antes de a tela aparecer: nada da vista anterior fica à mostra nem por um quadro.
  ativarAba("aventuras-vista-" + (vista || "jogar"));
  atualizarPainel();
  irParaTela("aventuras");
  painelAventuras().then((m) => { if (alvo) m.abrirConteudo(alvo); }).catch((e) => say(e.message));
}

// Só redesenha com o painel já baixado.
function atualizarPainel() {
  if (modAventuras) modAventuras.atualizar();
}
document.addEventListener("rpg:mesas", (evento) => {
  mesasDaConta = evento.detail.mesas;
  chegou("mesas", true);
});
document.querySelector("#tela-tab-aventuras").addEventListener("click", () => painelAventuras().catch((e) => say(e.message)));

document.querySelectorAll("[data-vazio-acao]").forEach((botao) => botao.addEventListener("click", () => {
  if (botao.dataset.vazioAcao === "aventuras" && cidadePersonagemId) {
    irParaPreparacao();
    return;
  }
  irParaTela("herois");
  document.querySelector("#abrir-ficha").click();
}));

var sagasLista = []; // as aventuras da conta. var: carregarSagas pode rodar antes desta linha
var sagasDasCampanhas = []; // as sagas com os atos do herói escolhido; o servidor diz o que está liberado
async function carregarCampanhas() {
  const data = await cargaDoHeroi("campanhas", (heroi) => (heroi ? api("/api/campanhas?personagemId=" + encodeURIComponent(heroi)) : {}));
  if (!data) return;
  sagasDasCampanhas = data.sagas || [];
  atualizarPainel();
}

// "Ir à Prova" de fora do hub (cartão da Campanha): escolhe o herói daquele cartão e abre a Prova dele.
window.rpgIrAGuilda = async (heroiId) => {
  if (heroiId && heroiId !== cidadePersonagemId) selecionarPersonagem(heroiId);
  await irAGuilda();
};
// Caminho até a Guilda (D1), a 1 toque do lobby: abre Aventuras no rank e no detalhe da Prova (sem rank) ou do
// primeiro contrato liberado.
async function irAGuilda() {
  if (!cidadePersonagemId) return;
  irParaAventuras();
  await carregarMissoes();
  (await painelAventuras()).abrirGuilda();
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
  const anterior = document.querySelector("#tecnicas-cena");
  const barra = anterior.cloneNode(false);
  anterior.replaceWith(barra);
  telaJogoModulo = telaJogoModulo || import("/static/tela-jogo.js?v=6");
  telaJogoModulo.then((m) => m.desenharTecnicas(document.querySelector("#painel-tecnicas"), {
    barra, campo: document.querySelector("#texto"), envio: envioDeAcao,
    personagemId: ficha.id, partida: "saga:" + sagaId, pe: mundo?.pe ?? mundo?.energia, alvo: inimigos.length ? comArtigo(inimigos[0]) : "",
    bloqueado: missaoEncerrada(mundo),
    escrever: (texto) => { const campo = document.querySelector("#texto"); envioDeAcao.preencher(texto); desmarcarTecnica(); fecharFolha(); campo.focus(); },
  })).catch((erro) => console.warn("As técnicas não abriram:", erro));
}

function abrirMapaMissao() {
  // Sem mapa nesta missão: o botão leva ao lugar reservado do mapa, no painel Missão (Fase 0).
  if (!mapaMissaoAtual || !window.rpgMapa) return abrirFolha("tab-missao");
  // Abre enquadrado (a carta inteira); o anel dourado mostra onde você está.
  rpgMapa.abrir({ dados: mapaMissaoAtual, onAcao: irParaNoMapa, reduzirMovimento: window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches });
}
aoMontarSolo(() => { document.querySelector("#missao-bussola").addEventListener("click", abrirMapaMissao); });
aoMontarSolo(() => { document.querySelector("#missao-mapa-tela").addEventListener("click", abrirMapaMissao); });

// Mapa da missão: "Ir para cá" num ponto já visitado vira a ação "Volto para ..." (o motor troca a cena).
// "Seguir para cá" no próximo objetivo manda "Sigo para ..." pelo caminho normal: o narrador conta a
// chegada (lugar ainda não visitado fica com a narração, regra da Fase 0). Os dois são um toque só.
function irParaNoMapa(acao) {
  if (!acao || !["irPara", "seguir"].includes(acao.tipo) || !acao.texto) return;
  fecharFolha();
  if (window.rpgMapa) rpgMapa.fechar();
  envioDeAcao.enviar({ texto: acao.texto });
}

async function criarMissao(personagemId, roteiroId) {
  const body = { personagemId: personagemId };
  if (roteiroId) body.roteiroId = roteiroId;
  // Criar a missão e montar a mesa é uma espera só: a tela de carregamento cobre as duas (sem piscar entre elas).
  const saga = await carregando((async () => {
    const criada = await api("/api/sagas", { method: "POST", body: JSON.stringify(body) });
    await carregarSagas();
    await abrirSaga(criada.id);
    return criada;
  })());
  if (!saga.mensagens || saga.mensagens.length === 0) {
    await envioDeAcao.enviar({ abertura: true });
  }
}

// Catálogo de missões do herói escolhido: com ?personagemId= o servidor diz rank, liberada e o que falta.
var missoesHeroi = null;
async function carregarMissoes() {
  if (missoesCatalogo && missoesHeroi === (cidadePersonagemId || "")) return missoesCatalogo;
  const data = await cargaDoHeroi("missoes", (heroi) => api("/api/missoes" + (heroi ? "?personagemId=" + encodeURIComponent(heroi) : "")));
  if (!data) return missoesCatalogo;
  missoesHeroi = cidadePersonagemId || "";
  missoesCatalogo = data.missoes || [];
  missoesForaDoQuadro = data.foraDoQuadro || [];
  atualizarPainel();
  return missoesCatalogo;
}

// Progresso das missões com aventura em andamento do herói escolhido (etapas feitas e mapa com contador).
var missoesProgresso = {}; // var: o painel pode pedir antes desta linha
async function carregarProgressoMissoes() {
  const data = await cargaDoHeroi("progresso", (heroi) => (heroi ? api("/api/missoes/progresso?personagemId=" + encodeURIComponent(heroi)) : { missoes: {} }));
  if (!data) return;
  missoesProgresso = data.missoes || {};
  if (missoesCatalogo && missoesHeroi !== (cidadePersonagemId || "")) carregarMissoes().catch(() => {});
  else atualizarPainel();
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

// A carga das técnicas falhou: o hub diz o motivo em português e oferece "Tentar de novo".
function falhaTecnicas(erro) {
  const host = document.querySelector("#tecnicas-hub");
  if (!host) return;
  if (!window.rpgTecnicas) { host.textContent = (erro && erro.message) || "Não deu para abrir a Árvore agora. Tente de novo."; return; }
  rpgTecnicas.renderizar(host, null, { erro, recarregar: () => carregarTecnicas().catch(falhaTecnicas) });
}

// O tecnicas.js só baixa quando o hub de técnicas abre (plano de 14/12, Fase B: a primeira tela não o usa).
// O CSS do hub (static/tecnicas.css) baixa junto e o hub só monta com os dois (docs/fases/fase-folga-primeira-tela.md).
let tecnicasJsCarregando = null;
let tecnicasCssCarregando = null;
function carregarTecnicasJs() {
  const falha = () => new Error("Não deu para abrir a Árvore agora. Tente de novo.");
  tecnicasJsCarregando = tecnicasJsCarregando || new Promise((pronto, falhou) => {
    const script = document.createElement("script");
    script.src = "/static/tecnicas.js?v=7";
    script.onload = pronto;
    script.onerror = () => { tecnicasJsCarregando = null; script.remove(); falhou(falha()); };
    document.head.append(script);
  });
  tecnicasCssCarregando = tecnicasCssCarregando || new Promise((pronto, falhou) => {
    const css = Object.assign(document.createElement("link"), { rel: "stylesheet", href: "/static/tecnicas.css?v=1" });
    css.onload = pronto;
    css.onerror = () => { tecnicasCssCarregando = null; css.remove(); falhou(falha()); };
    document.head.append(css);
  });
  return Promise.all([tecnicasJsCarregando, tecnicasCssCarregando]);
}

async function carregarTecnicas() {
  if (window.rpgArvoreLigada) return montarArvoreHub(false);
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

// Árvore de Habilidades (Lote A1, PR4; docs/fases/fase-arvore-a1-pr4.md): com a flag ligada (/api/saude diz
// "arvore": true), a aba Técnicas do herói vira a teia (static/arvore.js, baixado só quando a aba abre) e a lista,
// o deck e a trilha não aparecem. Flag desligada: nada disto roda e o hub é o de sempre.
let arvoreModulo = null;
let arvoreDoHeroi = "";
function carregarArvoreJs() {
  arvoreModulo = arvoreModulo || import("/static/arvore.js?v=12").catch((erro) => { arvoreModulo = null; throw erro; });
  return arvoreModulo;
}
function ligarArvore(ligada) {
  if (!ligada) return;
  window.rpgArvoreLigada = true;
  const ajuda = document.querySelector("#hub-painel-tecnicas .tecnicas-ajuda");
  if (ajuda) ajuda.textContent = "Cada nível e cada rank dão um ponto de Árvore. Acenda o caminho da sua Via: na missão, vale tudo o que está aceso, e o PE é o freio.";
  const aba = document.querySelector("#hub-tab-tecnicas");
  if (aba) new MutationObserver(() => montarArvoreHub(false)).observe(aba, { attributes: true, attributeFilter: ["aria-selected"] });
  montarArvoreHub(true);
  // A flag chegou com Técnicas já escolhida (toque antes do /api/saude responder): a Árvore cobre a tela do mesmo
  // jeito (sem gesto, sem a tela cheia do navegador: o CSS cobre a janela), nunca embutida na página.
  document.querySelectorAll('[role=tab][aria-selected="true"]').forEach((escolhida) => {
    const painel = painelDaArvore(escolhida);
    if (painel && painel.checkVisibility && painel.checkVisibility()) abrirArvoreCheia(escolhida, painel, null);
  });
}
async function montarArvoreHub(forcar) {
  const host = document.querySelector("#tecnicas-hub");
  const aba = document.querySelector("#hub-tab-tecnicas");
  if (!window.rpgArvoreLigada || !host) return;
  if (!cidadePersonagemId) { host.replaceChildren(); arvoreDoHeroi = ""; return; }
  if (!aba || aba.getAttribute("aria-selected") !== "true") { if (arvoreDoHeroi !== cidadePersonagemId) host.replaceChildren(); return; }
  if (!forcar && arvoreDoHeroi === cidadePersonagemId && host.querySelector(".arvore")) return;
  const heroi = cidadePersonagemId;
  arvoreDoHeroi = heroi;
  try {
    const m = await carregarArvoreJs();
    if (heroi !== cidadePersonagemId) return;
    await m.montar(host, {
      personagemId: heroi, modo: "progredir", avisar: (texto, tipo) => avisarItem(texto, tipo),
      voltar: () => {
        ativarAba(abaAntesDasTecnicas);
        const volta = document.getElementById(abaAntesDasTecnicas);
        if (volta) volta.focus({ preventScroll: true });
      },
      // Aprender com Mestre gasta Runas: a moeda do topo acompanha, sem redesenhar a teia.
      aoMudar: () => api("/api/personagens/" + heroi + "/cidade").then((d) => { if (heroi === cidadePersonagemId) { cidadeData = d; renderizarCidade(); } }).catch(() => {}),
    });
  } catch (erro) {
    arvoreDoHeroi = "";
    host.replaceChildren(no("p", "muted", (erro && erro.message) || "A Árvore não abriu agora. Tente de novo."));
  }
}

function renderizarTecnicas(data) {
  if (window.rpgArvoreLigada) { montarArvoreHub(true); return; }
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
        personagemId: ficha.id, nome: ficha.rotulo || ficha.nome, nivel: ficha.nivel || 1, racaId: ficha.racaId, racaNome: identidade.raca || "",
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
        ? await rpgConfirmar({ titulo: "Treinar " + aula.nome + "?", texto: nome + " cobra " + rotuloRunas(aula.preco) + " pela aula.", confirmar: "Treinar · " + aula.preco, cancelar: "Agora não" })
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

  atualizarPainel();
  renderizarHub();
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

// Pedir reavaliação mora na aba Rankings (decisão do Erick, 21/12 22:04: os botões saíram do topo de
// Aventuras; o Recruta e a reavaliação vivem onde a liga e o rank se veem). O painel de Rankings é preguiçoso
// e chama por estas pontes: a situação da Guilda do herói escolhido e o pedido de sempre (o mesmo POST, o
// mesmo recarregar da cidade). O botão que chamou se desabilita durante o pedido.
async function pedirReavaliacao(botao) {
  if (!cidadePersonagemId) return;
  if (botao) botao.disabled = true;
  try {
    const data = await api("/api/personagens/" + cidadePersonagemId + "/guilda/reavaliar", { method: "POST", body: "{}" });
    avisarItem((data.linhas || []).join(" "), data.mudou ? "ok" : "erro");
    await carregarCidade();
  } catch (erro) {
    avisarItem(erro.message, "erro");
  } finally {
    if (botao) botao.disabled = false;
  }
}
window.rpgGuildaDoHeroi = () => (cidadePersonagemId && cidadeData ? cidadeData.guilda || null : null);
window.rpgPedirReavaliacao = (botao) => pedirReavaliacao(botao);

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

// " Restam 57 de 60 turnos com narrador hoje." / " Resta 1 de 10 turno hoje." Só com limite (o que acaba primeiro,
// static/cota.js); sem limite não mostra número. É só texto: quem decide se a missão começa é o servidor.
function restamTurnosHoje() {
  return window.rpgCota.textoConfirmacao(cotaTurnosHoje);
}

// Abandonar pela lista de Aventuras: descarta aquela corrida, sem custo nem punição (app/rotas_sagas.py, abandonar_da_lista).
async function descartarSaga(id) {
  await api("/api/sagas/" + id + "/abandonar-da-lista", { method: "POST", body: "{}" });
  if (sagaId === id) {
    sagaId = "";
    localStorage.removeItem("sagaId");
  }
  await carregarProgressoMissoes().catch(() => {});
  await carregarSagas();
  carregarFichas().then(carregarCidade).catch(() => {});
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

// A imagem do herói é uma só (bug de 21/12/2026): trocada na Ficha, a lista de heróis, o cabeçalho das Técnicas
// e qualquer outra figura montada a partir da mesma ficha mostram a nova na hora, sem recarregar a página.
function propagarRetrato(atualizada) {
  if (!atualizada || !atualizada.id) return;
  const retrato = (atualizada.ficha || {}).retrato || null;
  fichasAtuais = fichasAtuais.map((item) => (item.id === atualizada.id ? { ...item, ficha: { ...(item.ficha || {}), retrato } } : item));
  if (window.rpgRetrato && rpgRetrato.atualizar) rpgRetrato.atualizar(atualizada.id, retrato);
}

async function enviarRetrato(personagemId, escolha) {
  if (escolha.arquivo) {
    // Foto da câmera (vários MB) é reduzida no aparelho antes de ir (bug de 20/12/2026).
    const corpo = await rpgRetrato.prepararEnvio(escolha.arquivo);
    const response = await fetch("/api/personagens/" + personagemId + "/retrato", {
      method: "POST",
      headers: { "Content-Type": corpo.type || "application/octet-stream" },
      body: corpo,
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
    if (criado.deckInicial) avisarItem("Montei seu deck inicial. Você pode trocar na Árvore.", "ok");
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
  intro.textContent = "O que o herói já sabe fazer no nível 1, pelas regras da Guilda:";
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
  [["pv", "PV", (v) => String(v)], ["ca", "Defesa", (v) => String(v)], ["iniciativa", "Iniciativa", sinal]].forEach(([id, rotulo, fmt]) => {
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
  if (classe) dicas.push("Resistências de " + classe.nome + ": " + classe.salvaguardas.map(nomeAtributo).join(" e ") + ".");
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
  carregando.textContent = "Conferindo as regras da Guilda…";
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
    mod.textContent = "bônus " + sinal(attr.modificador);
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
  const data = await api(path, {
    method: "POST",
    body: JSON.stringify({
      personagemId: personagem,
      nivel: Number(document.querySelector("#treino-nivel").value),
      dificuldade: document.querySelector("#treino-dif").value,
      oponente: document.querySelector("#treino-tipo").value,
    }),
  });
  // Fase 2, item 5: herói nivelado, aviso explícito no topo do registro.
  document.querySelector("#treino-log").textContent = (data.avisoNivel ? "Aviso: " + data.avisoNivel + "\n" : "") + (data.resultado || data.vencedor) + "\n" + (data.linhas || []).join("\n");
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
// A Aparência é uma camada sobre a página: abre sem empurrar nada (o fundo travado e a rolagem
// interna são regras do ux.css). Abrir ou trocar de aba só reacende os chips certos de cada select.
document.querySelectorAll("details.aparencia").forEach((caixa) => {
  const marcarChips = () => caixa.querySelectorAll(".chips-escolha").forEach((g) => g.marcar && g.marcar());
  caixa.addEventListener("toggle", marcarChips);
  document.addEventListener("rpg:aparencia-aba", () => { if (caixa.open) marcarChips(); });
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
// Pátio de Treinamento (Treino jogável, P0): abre a luta turno a turno contra o instrutor (static/duelos.js).
document.querySelector("#treinar").addEventListener("click", () => {
  if (!cidadePersonagemId) return say("Selecione um personagem no hub antes de treinar.");
  window.rpgDuelos.abrirTreino(cidadePersonagemId).catch((error) => say(error.message));
});
document.querySelector("#arena").addEventListener("click", () => {
  lutar("/api/arena").catch((error) => say(error.message));
});

aoMontarSolo(() => { document.querySelector("#comprar").addEventListener("click", async () => {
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
}); });

document.querySelector("#subir").addEventListener("click", async () => {
  // A melhoria é do herói EXIBIDO no diálogo (na mesa em grupo e no duelo, não é o fichaAtual solo).
  const alvoId = fichaAventuraId || (fichaAtual && fichaAtual.id);
  if (!alvoId) return;
  const avisoSubir = document.querySelector("#ficha-aventura-subir-aviso");
  try {
    const atualizada = await api("/api/personagens/" + alvoId + "/subir", {
      method: "POST",
      body: JSON.stringify({ modo: "um", atributo: asiEl.value }),
    });
    if (fichaAtual && fichaAtual.id === alvoId) fichaAtual = atualizada;
    // O diálogo redesenha com a ficha nova (o botão some: a melhoria foi usada) em qualquer contexto.
    preencherFichaAventura(atualizada, fichaAventuraMundo);
    rpgCelebrar(atualizada.nivel ? "Nível " + atualizada.nivel : "Novo nível", (atualizada.rotulo || atualizada.nome || "Seu herói") + " subiu de nível", "nivel");
    if (sagaId && fichaAtual && fichaAtual.id === alvoId) {
      const saga = await api("/api/sagas/" + sagaId);
      if (saga.detalhamentoFicha) fichaAtual.detalhamento = saga.detalhamentoFicha;
      preencherPainel(saga.mundo, saga.resumo, fichaAtual);
    }
    // O aviso vai por último (o refresh do painel repinta a ficha) e dentro dela:
    // o #status da página fica atrás do diálogo modal.
    if (avisoSubir) avisoSubir.textContent = "Nível atualizado.";
    say("Nível atualizado.");
  } catch (error) {
    if (avisoSubir) avisoSubir.textContent = error.message;
    say(error.message);
  }
});

document.querySelector("#rito").addEventListener("click", async () => {
  // O rito é do herói EXIBIDO no diálogo (na mesa em grupo e no duelo, não é o fichaAtual solo).
  const alvoId = fichaAventuraId || (fichaAtual && fichaAtual.id);
  if (!alvoId) return;
  const avisoRito = document.querySelector("#ficha-aventura-rito-aviso");
  try {
    const atualizada = await api("/api/personagens/" + alvoId + "/rito", { method: "POST", body: "{}" });
    if (fichaAtual && fichaAtual.id === alvoId) fichaAtual = atualizada;
    // O diálogo redesenha com a ficha nova (o botão some: o rito foi cumprido) em qualquer contexto.
    preencherFichaAventura(atualizada, fichaAventuraMundo);
    const estagio = atualizada.estagio || (atualizada.ficha && atualizada.ficha.estagio);
    if (sagaId && fichaAtual && fichaAtual.id === alvoId) {
      const saga = await api("/api/sagas/" + sagaId);
      if (saga.detalhamentoFicha) fichaAtual.detalhamento = saga.detalhamentoFicha;
      preencherPainel(saga.mundo, saga.resumo, fichaAtual);
    }
    // O aviso vai por último (o refresh do painel repinta a ficha) e dentro dela:
    // o #status da página fica atrás do diálogo modal.
    if (avisoRito) avisoRito.textContent = "Rito cumprido: estágio " + estagio + ".";
    say("Estágio " + estagio);
  } catch (error) {
    if (avisoRito) avisoRito.textContent = error.message;
    say(error.message);
  }
});

document.querySelector("#inicio").addEventListener("click", async () => {
  aventurasDeNovo("sagas", "campanhas");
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
  // Auditoria de UX (A04): a balança da escolha consequente era o emoji ⚖️ azul e virava a capitular da cena.
  ["⚖️", "⚖︎"], ["⚖", "⚖︎"],
];
// Qualquer outro emoji (o narrador às vezes enfeita a prosa) sai: o jogo não usa emoji como arte. Os glifos
// acima ficam, porque levam o seletor de texto (U+FE0E) e são tipografia monocromática, não emoji.
// (Os dados ⚀–⚅ entram na conta como pictograma, mas são tipografia: o ⚂ das rolagens fica.)
const EMOJI_SOLTO = /(?:(?![\u2680-\u2685])\p{Extended_Pictographic}(?!\uFE0E)|[\u{1F3FB}-\u{1F3FF}\uFE0F\u200D\u20E3])/gu;
// Linha do motor que abre com um emoji sem glifo próprio (📦, 🤝, ⛓, 🔔…): o emoji vira o losango da gravura.
const EMOJI_NO_INICIO = /^\s*(?:(?![\u2680-\u2685])\p{Extended_Pictographic}(?!\uFE0E))[\p{Extended_Pictographic}\uFE0F\u200D\u{1F3FB}-\u{1F3FF}]*/u;
function trocarGlifos(texto) {
  let saida = String(texto == null ? "" : texto);
  GLIFOS_GRAVURA.forEach(([de, para]) => { saida = saida.split(de).join(para); });
  return saida.split("︎︎").join("︎");
}
function semEmoji(texto) {
  const saida = trocarGlifos(texto);
  const limpo = saida.replace(EMOJI_SOLTO, "");
  return limpo === saida ? saida : limpo.replace(/[ \t]{2,}/g, " ").replace(/[ \t]+([.,;:!?…])/g, "$1").trim();
}

function paragrafo(className, text) {
  const el = document.createElement("p");
  el.className = className;
  el.textContent = semEmoji(text);
  return el;
}

aoMontarSolo(() => { document.querySelector("#dicas-primeiro-turno-ok").addEventListener("click", () => {
  const caixa = document.querySelector("#dicas-primeiro-turno");
  caixa.hidden = true;
  document.querySelector("#texto").focus({ preventScroll: true });
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ dicasPrimeiroTurnoVistas: true }) }).catch(() => {});
}); });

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
aoMontarSolo(() => { document.querySelector("#tutorial-dica-ok").addEventListener("click", () => {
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
}); });
aoMontarSolo(() => { document.querySelector("#tutorial-dica-pular").addEventListener("click", () => {
  document.querySelector("#tutorial-dica").hidden = true;
  document.querySelector("#dicas-primeiro-turno").hidden = true;
  tutorialAtual = rpgTutorial.pular(tutorialAtual);
  api("/api/eu/preferencias", { method: "POST", body: JSON.stringify({ dicasPuladas: true }) }).catch(() => {});
}); });

// Voltar a uma missão salva (fechou o jogo ou foi ao Início sem Abandonar): mostra o estado do herói e
// pergunta Continuar ou Abandonar. Esc, fechar ou diálogo indisponível = fica no saguão (nada se perde).
// Abandonar ainda pede a confirmação de sempre: encerra sem recompensa e devolve a vida cheia na cidade.
function perguntarRetomar(retomar) {
  const dialogo = document.querySelector("#retomar-dialog");
  if (!retomar || !dialogo || typeof dialogo.showModal !== "function") return Promise.resolve("fechar");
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

// Cartão 375: monta (uma vez) o componente único da tela de missão em #jogo, com os ids do solo (prefixo ""), e liga
// o que esperava por ele (aoMontarSolo).
let telaSoloModulo = null;
async function garantirTelaSolo() {
  telaSoloModulo = telaSoloModulo || import("/static/missao-tela.js?v=1");
  const mt = await telaSoloModulo;
  if (jogoEl.querySelector(".mesa")) return mt;
  mt.montarTelaMissao(jogoEl, { prefixo: "" });
  logEl = document.querySelector("#log");
  ligarAbas(jogoEl.querySelector(".mesa"));
  ligarTeclasDasAbas(jogoEl.querySelector(".mesa"));
  ligacoesDoSolo.splice(0).forEach((fn) => fn());
  return mt;
}

async function abrirSaga(id, opcoes = {}) {
  carregarHudMissao().catch(() => {});  // o HUD da missão baixa junto com a saga (fora da primeira tela)
  const tela = garantirTelaSolo();
  const saga = await carregando(api("/api/sagas/" + id));
  await tela;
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
  fichaAtual = (await carregando(api("/api/personagens"))).find((item) => item.id === saga.personagemId) || null;
  atualizarGeneroDaVoz(); // a voz do narrador segue o herói que entrou na missão
  if (fichaAtual && saga.detalhamentoFicha) fichaAtual.detalhamento = saga.detalhamentoFicha;
  authEl.hidden = true;
  lobbyEl.hidden = true;
  document.querySelector("#duelo").hidden = true;
  jogoEl.hidden = false;
  document.querySelector("#acao").prepend(document.querySelector("#voz-faixa")); // volta do duelo ou do grupo (bug 23)
  document.querySelector("#saga-titulo").textContent = saga.titulo;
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
  const ultimaDoJogador = [...(saga.mensagens || [])].reverse().find((m) => (m.papel || m.role) === "player");
  ultimaAcaoSolo = ultimaDoJogador ? String(ultimaDoJogador.texto || ultimaDoJogador.content || "") : "";
  hudSolo();
  atualizarTutorial();
  say("");
  // Ao voltar para a missão, a página abre no último lance (continuidade), não no começo.
  const ultimo = logEl.lastElementChild;
  logEl.scrollTop = ultimo ? Math.max(0, ultimo.offsetTop - logEl.offsetTop - 8) : 0;
  logEl.focus({ preventScroll: true });
  momentoDaVida(fichaAtual);  // voltou à missão com a vida do nível ainda por rolar
}

function textoObjetivo(data) {
  if (!data || !data.objetivo) return "";
  let line = rotuloObjetivo(data.objetivoStatus) + ": " + data.objetivo;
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
  atualizarGeneroDaVoz();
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

// Diário: a linha do tempo vem do motor (static/pontos.js::linhaDoTempo). Isto aqui só vale para save sem Diário da
// Guilda. Linha do tempo curta: cada linha do resumo vira um passo de até ~140 caracteres (a primeira
// frase), sem repetir a narração do log palavra por palavra nem as pistas, que têm a seção própria.
// Fase 2, item 22: o Diário da Guilda (registrado pelo motor) mostra decisões e quem o herói já conhece.
// Cartão 141: o Diário é uma folha de livro, não uma lista. Cada entrada vira um parágrafo da página.
function paragrafoDoDiario(texto) {
  return Object.assign(document.createElement("p"), { textContent: rpgPontos.frase(texto) });
}

function desenharDiarioDaGuilda(entradas) {
  const caixa = document.querySelector("#painel-guilda");
  const blocos = [["decisao", "Decisões"], ["npc", "Quem você conhece"]].flatMap(([tipo, titulo]) => {
    const itens = entradas.filter((e) => e.tipo === tipo);
    if (!itens.length) return [];
    const trecho = Object.assign(document.createElement("div"), { className: "diario-folha" });
    trecho.append(...itens.map((e) => paragrafoDoDiario(e.texto)));
    return [Object.assign(document.createElement("h3"), { textContent: titulo }), trecho];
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
  if (arvoreCheia && tela && tela.contains(arvoreCheia.painel)) fecharArvoreCheia(true);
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
aoMontarSolo(() => {
  if (!window.ResizeObserver) return;
  new ResizeObserver(([entrada]) => {
    document.querySelector("#jogo .coluna-log").style.setProperty("--acao-altura", Math.round(entrada.target.offsetHeight) + "px");
  }).observe(document.querySelector("#acao"));
});
// Reteste 10/12 · 02: o campo de ação fica sempre inteiro na tela do celular. Quando a coluna da cena não cabe
// (combate, 2 linhas de sugestões, tela baixa), ela rola como um todo e a ação fica presa embaixo (ux.css); aqui
// a coluna vai até o fim, para a última narração ficar logo acima do campo. Com o teclado aberto, a aventura
// passa a ter a altura da parte visível da tela (--vv-altura) e só mostra a narração e a ação (data-teclado).
function colunaAteOFim() {
  const coluna = document.querySelector("#jogo .coluna-log");
  // Cartão 212: tocar numa caixinha do turno (foco) abre a dica; a coluna não pula para o fim debaixo do dedo.
  if (!coluna || !jogoEl || jogoEl.hidden || document.activeElement.dataset.dica) return;
  // Cartão 106: a cerimônia da Prova fica do começo (recompensa.js), não rola até o fim.
  if (coluna.querySelector("[data-cerimonia=prova]")) return;
  if (coluna.scrollHeight > coluna.clientHeight + 1) coluna.scrollTop = coluna.scrollHeight;
}
aoMontarSolo(() => {
  if (window.ResizeObserver) {
    const observar = new ResizeObserver(() => colunaAteOFim());
    ["#jogo .coluna-log", "#cena-combate", "#acao", "#log"].forEach((sel) => { const el = document.querySelector(sel); if (el) observar.observe(el); });
  }
  if (window.MutationObserver) new MutationObserver(() => colunaAteOFim()).observe(logEl, { childList: true });
});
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
    const abriu = !("teclado" in document.body.dataset);
    document.body.dataset.teclado = "";
    // Cartão 318: com a narração inteira à vista (sem rolar), o #log encolhe ao abrir o teclado e ficava no começo;
    // quem vai digitar vê o último lance.
    if (abriu && logEl && logEl.scrollHeight > logEl.clientHeight + 1) logEl.scrollTop = logEl.scrollHeight;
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
  // As três telas de jogo (missão, mesa em grupo, duelo) fecham o painel do herói com Esc. O Esc que alguém já usou
  // (o pergaminho da Árvore recolhendo, static/arvore.js) não fecha a folha junto.
  const telaAberta = document.querySelector('.tela-jogo[data-folha="aberta"]');
  if (evento.key === "Escape" && !evento.defaultPrevented && telaAberta && !document.querySelector("dialog[open]")) fecharFolha(telaAberta);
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
    // Quem a narração ainda não apresentou não aparece aqui; o recorrente (de outro ato) aparece, sem "Falar".
    if (npc.apresentado === false && !npc.recorrente) return;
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
    if (!fora && npc.apresentado !== false) {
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
    item.className = "muted";
    item.textContent = "Nenhum NPC conhecido ainda. Quem você encontrar na história aparece aqui: explore e converse com quem estiver na cena.";
    npcs.append(item);
  }
  preencherVitais(mundo);
  // Inventário: desenha o estado oficial; equipar, usar e descartar passam pelas rotas do motor.
  const inventario = ficha && ficha.detalhamento && ficha.detalhamento.inventario;
  const caido = Boolean(mundo) && mundo.vida != null && !missaoEncerrada(mundo) && Number(mundo.vida) <= 0;
  // Pergaminho de uso único: "Ler" escreve a ação no campo (como o "Usar" das técnicas) e o motor resolve no envio.
  const lerPergaminho = caido ? null : (linha) => {
    const alvos = inimigosEmCombate(mundo);
    fecharFolha();
    envioDeAcao.preencher(rpgInventario.textoDeLeitura(linha, alvos.length ? comArtigo(alvos[0]) : ""));
    document.querySelector("#texto").focus();
  };
  if (window.rpgInventario && inventario) {
    rpgInventario.renderizar(document.querySelector("#inventario-missao"), {
      inventario,
      bloqueado: missaoEncerrada(mundo),
      // Caído a 0 PV (SRD 5.2): não bebe a poção sozinho; no lugar do "Usar", o motivo e o caminho.
      avisoUsar: caido ? "Você está caído e não consegue usar itens sozinho. Com 3 sucessos contra a morte fica estável e, sem luta, se levanta com 1 PV." : "",
      titulo: ficha.nome ? ficha.nome + (ficha.arquetipo ? " · " + ficha.arquetipo : "") : "",
      // Bug 16 (15/12): em combate, o detalhe do item diz por que não dá para trocar, em vez de esconder o botão.
      avisoTroca: inimigosEmCombate(mundo).length ? "Em combate, só Usar e Ler: trocar o equipamento fica para depois da luta, ou para a cidade." : "",
      // Preparar antes, usar durante (plano de 15/12): no combate, só consumíveis; trocar equipamento fica para depois.
      acoes: inimigosEmCombate(mundo).length ? { ler: lerPergaminho, usar: caido ? null : (nome) => acaoMissao("/usar", { item: nome }) } : {
        equipar: (nome) => alterarEquipamento("equipar", { nome }),
        desequipar: (slot) => alterarEquipamento("desequipar", { slot }),
        usar: caido ? null : (nome) => acaoMissao("/usar", { item: nome }),
        ler: lerPergaminho,
        descartar: (nome) => acaoMissao("/descartar", { item: nome }),
      },
    });
  }
  desenharTecnicasDaMissao(mundo, ficha);
  // Diário: "Pistas achadas" (as 3 últimas + "ver todas") e os objetivos da história (static/pontos.js).
  const pistas = document.querySelector("#painel-pistas");
  pistas.replaceChildren();
  const diarioPistas = rpgPontos.pistasDoDiario(mundo, pistasTodasAbertas);
  diarioPistas.visiveis.forEach((texto) => pistas.append(paragrafoDoDiario(texto)));
  const verTodas = document.querySelector("#painel-pistas-todas");
  verTodas.hidden = !diarioPistas.escondidas && !pistasTodasAbertas;
  verTodas.textContent = pistasTodasAbertas ? "Ver só as últimas" : "Ver todas (" + diarioPistas.total + ")";
  document.querySelector("#painel-pistas-vazio").hidden = pistas.childElementCount > 0;
  const abertos = rpgPontos.emAberto(mundo);
  const abertosLista = document.querySelector("#painel-abertos");
  abertosLista.replaceChildren();
  // Objetivo cumprido: o ✓ entra no começo da frase, como registro no livro (sem coluna de marcador).
  abertos.itens.forEach((p) => {
    const paragrafo = document.createElement("p");
    paragrafo.dataset.estado = p.estado;
    if (p.estado === "feito") {
      const marca = Object.assign(document.createElement("span"), { className: "diario-feito", textContent: "✓ " });
      marca.setAttribute("aria-hidden", "true");
      paragrafo.append(marca, Object.assign(document.createElement("span"), { className: "visually-hidden", textContent: "Cumprido: " }));
    }
    paragrafo.append(p.texto);
    abertosLista.append(paragrafo);
  });
  const tituloAbertos = document.querySelector("#painel-abertos-titulo");
  tituloAbertos.textContent = abertos.titulo;
  // O espaço vai no texto (cartão 293): só a margem deixava "Objetivos da história3 feitos" para quem lê o texto.
  if (abertos.contagem) tituloAbertos.append(" ", Object.assign(document.createElement("span"), { className: "diario-feitos", textContent: abertos.contagem }));
  tituloAbertos.hidden = !abertos.titulo;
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
  (rpgPontos.linhaDoTempo(mundo) || linhasDoDiario(resumo, mundo.pistas || [])).forEach((linha, indice) => {
    const paragrafo = paragrafoDoDiario(linha);
    paragrafo.dataset.passo = String(indice + 1);
    diario.append(paragrafo);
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
    // Bússola (celular): os objetivos feitos, sem o total (Missão 31, D1: o tamanho do arco é segredo).
    const feitos = mundo.mapa.nos.filter((n) => n.tipo === "objetivo" && n.estado === "concluido").length;
    bussola.querySelector(".mp-bussola-contador").textContent = feitos + "✓";
    document.querySelectorAll("#jogo [data-contador-mapa]").forEach((el) => { el.textContent = feitos + "✓"; });
    bussola.setAttribute("aria-label", "Abrir o mapa da missão: " + feitos + (feitos === 1 ? " objetivo feito" : " objetivos feitos"));
    bussola.hidden = false;
    rpgMapa.atualizarTelaCheia(mundo.mapa);
    // Celular: miniatura só de leitura (não briga com a rolagem da página) e "Abrir mapa" em tela cheia.
    // Computador: o mapa interativo aqui; quem abre a tela cheia é o botão de expandir dos controles do
    // próprio mapa (onTelaCheia) — um caminho só, sem o botão solto embaixo repetindo a mesma coisa.
    const celular = window.matchMedia && matchMedia("(max-width: 40rem)").matches;
    document.querySelector("#missao-mapa-tela").textContent = "Abrir mapa";
    const modo = celular ? "leitura" : "interativo";
    document.querySelector("#missao-mapa-tela").hidden = !celular;
    if (alvoMapa.dataset.reservado) { delete alvoMapa.dataset.reservado; delete alvoMapa.dataset.modo; alvoMapa.replaceChildren(); }
    if (alvoMapa.dataset.modo !== modo || !rpgMapa.atualizar(alvoMapa, mundo.mapa)) {
      rpgMapa.montar({ alvo: alvoMapa, dados: mundo.mapa, somenteLeitura: celular, onAcao: irParaNoMapa, onTelaCheia: abrirMapaMissao, reduzirMovimento: window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches });
      alvoMapa.dataset.modo = modo;
    }
    // Sob o mapa, só o que falta no objetivo pendente (app/desfecho.py, expor_dica).
    if (mundo.dicaPendente) marcos.append(itemDaDica(mundo.dicaPendente));
    marcos.hidden = !mundo.dicaPendente;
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
    if (!falta && mundo.dicaPendente && mundo.dicaPendente.marco === chave) item.textContent += ". " + mundo.dicaPendente.texto;
  });
}

function itemDaDica(dica) {
  const item = document.createElement("li");
  item.dataset.feito = "false";
  item.textContent = dica.texto;
  return item;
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
  fichaAventuraId = ficha.id || "";
  fichaAventuraMundo = mundo || null;
  const avisoRito = document.querySelector("#ficha-aventura-rito-aviso");
  if (avisoRito) avisoRito.textContent = "";
  const avisoSubir = document.querySelector("#ficha-aventura-subir-aviso");
  if (avisoSubir) avisoSubir.textContent = "";
  const avisoCorpo = document.querySelector("#ficha-aventura-corpo-aviso");
  if (avisoCorpo) avisoCorpo.textContent = "";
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
      personagemId: ficha.id,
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
    // O aviso fica dentro da ficha: o #status da página fica atrás do <dialog> modal (bug de 20/12/2026).
    const avisoRetrato = document.querySelector("#ficha-aventura-retrato-aviso");
    avisoRetrato.textContent = "";
    // Na Ficha, só "Editar foto" (e a volta à gravura): a imagem atual já é a carta do cabeçalho.
    rpgRetrato.montarEditarFoto(document.querySelector("#ficha-aventura-retrato-seletor"), ctxRetrato, retratoAtual, (escolha) => {
      avisoRetrato.textContent = escolha.arquivo ? "Enviando a imagem…" : "Trocando o retrato…";
      enviarRetrato(ficha.id, escolha)
        .then((atualizada) => {
          // Só vira o fichaAtual se já era ele: exibir a ficha de outro herói não troca o do fluxo solo.
          if (fichaAtual && fichaAtual.id === atualizada.id) fichaAtual = atualizada;
          atualizarGeneroDaVoz(); // trocou o corpo, a voz do narrador acompanha
          preencherFichaAventura(atualizada, mundo);
          propagarRetrato(atualizada);
          // A foto nova vale também no topo, sem reload: o HUD redesenha a partir das fichas já propagadas.
          atualizarHudHeroi();
          avisoRetrato.textContent = "Retrato atualizado.";
        })
        .catch((error) => { avisoRetrato.textContent = error.message; });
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
          // Só vira o fichaAtual se já era ele: exibir a ficha de outro herói não troca o do fluxo solo.
          if (fichaAtual && fichaAtual.id === atualizada.id) fichaAtual = atualizada;
          atualizarGeneroDaVoz(); // trocou o corpo, a voz do narrador acompanha
          preencherFichaAventura(atualizada, mundo);
          // Inventários já desenhados (missão e cidade) trocam de corpo sem esperar outro pedido.
          ["#inventario-missao", "#cidade-inventario"].forEach((seletor) => rpgInventario.trocarCorpo(document.querySelector(seletor), atualizada.corpo));
          // A confirmação vai dentro da ficha: o #status da página fica atrás do diálogo modal.
          const avisoCorpo = document.querySelector("#ficha-aventura-corpo-aviso");
          if (avisoCorpo) avisoCorpo.textContent = "Corpo do boneco atualizado.";
          say("Corpo do boneco atualizado.");
        })
        .catch((error) => {
          const avisoCorpo = document.querySelector("#ficha-aventura-corpo-aviso");
          if (avisoCorpo) avisoCorpo.textContent = error.message;
          say(error.message);
        });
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

  // A história em partes, com subtítulo próprio (static/lore.js). Parte sem nada anotado não aparece.
  const itensDe = (campo) => (campo && Array.isArray(campo.itens) ? campo.itens : []);
  const partesHistoria = rpgLore.desenhar(document.querySelector("#ficha-aventura-lore"), [
    { titulo: "Procedência", texto: (story.procedencia || {}).valor },
    { titulo: "Passado", texto: (story.passado || {}).valor },
    { titulo: "Motivações", itens: itensDe(story.motivacoes) },
    { titulo: "Acontecimentos", itens: itensDe(story.acontecimentos) },
  ]);
  document.querySelector("#ficha-aventura-historia-vazia").hidden = partesHistoria > 0;
  const currentObjective = story.objetivoAtual || {};
  const temObjetivo = rpgLore.desenhar(document.querySelector("#ficha-aventura-objetivo-parte"), currentObjective.valor
    ? [{ titulo: "Objetivo atual · " + rotuloEstado(currentObjective.estado), texto: currentObjective.valor }]
    : [{ titulo: "Objetivos pessoais", itens: itensDe(story.objetivos) }]);
  const semObjetivo = document.querySelector("#ficha-aventura-objetivo");
  semObjetivo.hidden = temObjetivo > 0;
  semObjetivo.textContent = textoVazio("Objetivos pessoais", (story.objetivos || {}).estado);

  const energy = powers.energia || {};
  document.querySelector("#ficha-aventura-energia").textContent =
    energy.fonte
      ? "Energia: " + energy.fonte + " · " + (energy.peMax || 0) + " PE (" + (energy.reserva || "sem reserva") + ")"
      : Number(maxPe) > 0
        ? "Energia: " + maxPe + " PE" + (reserve ? " (reserva " + reserve + ")" : "") + ". Fontes de poder novas aparecem na aba Árvore do herói."
        : "Energia: sem PE por enquanto. Fontes de poder aparecem na aba Árvore do herói.";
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
    nome: (technique.nome || "Técnica") + (technique.disponivel ? " · disponível" : " · registrado; ainda sem efeito nas regras"),
  }));
  preencherLista("#ficha-aventura-tecnicas", "#ficha-aventura-tecnicas-vazio", techniques);
  // "Técnicas que você leva para a missão", com o custo igual ao da carta e ao que o motor cobra.
  const custos = {};
  ((tecnicasData && tecnicasData.tecnicas) || []).forEach((t) => { custos[t.nome] = t.custoPe; });
  const deck = (powers.deck && powers.deck.itens || []).map((entry) => {
    const nomeTec = typeof entry === "string" ? entry : entry.nome || "Técnica";
    const custo = custos[nomeTec];
    return { nome: nomeTec + (custo === undefined ? "" : custo ? " · " + custo + " PE" : " · não gasta PE") };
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
  document.querySelector("#ficha-aventura").close();
  // A mesma ficha abre em Heróis, na missão solo, na mesa e no duelo.
  const tela = [...document.querySelectorAll(".tela-jogo")].find((t) => t.getClientRects().length);
  if (!tela) {
    const mochila = document.querySelector("#hub-tab-mochila");
    mochila.click();
    mochila.focus();
    return;
  }
  const aba = tela.querySelector("#tab-inventario, #grupo-tab-mochila, #duelo-tab-mochila");
  abrirFolha(aba.id, tela);
  if (getComputedStyle(tela.querySelector(".coluna-painel")).position !== "fixed") {
    aba.focus();
    document.getElementById(aba.getAttribute("aria-controls")).scrollIntoView({ block: "start" });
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
// Cartão 285: a Ficha saiu do ⋯ e mora na aba Missão (no celular, a folha fecha e a ficha abre por cima da cena).
aoMontarSolo(() => { document.querySelector("#missao-ficha").addEventListener("click", () => {
  if (!fichaAtual) return;
  fecharFolha();
  document.querySelector("#ficha-aventura").showModal();
}); });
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
  const anterior = abas.find((tab) => tab.getAttribute("aria-selected") === "true") || null;
  const alvo = escolhida ? escolhida.getAttribute("aria-controls") : "";
  abas.forEach((tab) => tab.setAttribute("aria-selected", tab.id === id ? "true" : "false"));
  abas.forEach((tab) => {
    const painel = document.getElementById(tab.getAttribute("aria-controls"));
    // Um <dialog> (a Loja, controlada pela aba Loja do lobby) aparece e some por showModal/close;
    // pôr `hidden` nele deixaria a Loja aberta invisível na próxima vez (modal sem nada à vista).
    if (painel.tagName === "DIALOG") return;
    painel.hidden = painel.id !== alvo;
    if (painel.id === alvo) painel.setAttribute("aria-labelledby", id);
  });
  arvoreDepoisDaAba(escolhida, anterior);
}

// Árvore em tela cheia (QA do Erick, 22/12; docs/fases/fase-arvore-responsiva.md). Abrir Técnicas — no herói, na
// missão, na mesa em grupo e no duelo, todas passam por aqui — põe a aba da teia por cima de tudo: tela cheia do
// navegador (requestFullscreen, no toque do jogador) e, no celular, a tela travada em paisagem
// (screen.orientation.lock, que o Chromium só aceita já em tela cheia). Fechar (o × da Árvore, o ESC, o voltar
// do Android ou trocar de aba) destrava, sai só da tela cheia que a Árvore pediu e devolve a aba, a folha e a
// rolagem de antes. Onde o navegador recusa (iPhone, rotação travada, sem a API), a mesma vista cobre a janela
// pelo CSS ([data-arvore-cheia], static/arvore.css) na orientação que houver, sem aviso nenhum.
let arvoreCheia = null;
function painelDaArvore(aba) {
  if (!window.rpgArvoreLigada || !aba || !/(^|-)tab-tecnicas$/.test(aba.id)) return null;
  return document.getElementById(aba.getAttribute("aria-controls"));
}
function celularDeToque() {
  return Boolean(window.matchMedia && matchMedia("(pointer: coarse)").matches && window.screen && Math.min(screen.width, screen.height) < 768);
}
function arvoreDepoisDaAba(escolhida, anterior) {
  const e = arvoreCheia;
  if (e && e.aba !== escolhida && escolhida && escolhida.closest("[role=tablist]") === e.aba.closest("[role=tablist]")) fecharArvoreCheia(false);
  const painel = painelDaArvore(escolhida);
  if (painel) abrirArvoreCheia(escolhida, painel, anterior !== escolhida ? anterior : null);
}
function abrirArvoreCheia(aba, painel, anterior) {
  if (arvoreCheia && arvoreCheia.painel === painel) return;
  if (arvoreCheia) fecharArvoreCheia("aba");
  const tela = painel.closest(".tela-jogo");
  const e = { aba, painel, anterior, tela, folhaAberta: Boolean(tela && tela.dataset.folha === "aberta"),
    rolagem: [window.scrollX, window.scrollY], pediu: false, dentro: false, travou: false };
  arvoreCheia = e;
  // Outra tela tomou o lugar por código (a missão abriu, o lobby voltou): a Árvore fecha junto, sem prender a
  // rolagem da página nem a tela cheia num painel escondido — e a aba de antes volta, em silêncio. QA do Erick
  // (22/12, print 2): sem isso, Técnicas ficava escolhida por baixo e, ao voltar à tela, a Árvore aparecia
  // embutida na página do computador, fora da tela cheia.
  e.vigia = new MutationObserver(() => {
    if (arvoreCheia === e && (!painel.isConnected || (painel.checkVisibility && !painel.checkVisibility()))) fecharArvoreCheia("aba");
  });
  e.vigia.observe(document.body, { subtree: true, attributes: true, attributeFilter: ["hidden"] });
  painel.dataset.arvoreCheia = "";
  document.documentElement.dataset.arvoreAberta = "";
  const travar = () => {
    if (!celularDeToque() || !screen.orientation || typeof screen.orientation.lock !== "function") return;
    screen.orientation.lock("landscape").then(() => {
      if (arvoreCheia === e) e.travou = true; else screen.orientation.unlock();
    }).catch(() => { /* recusou (iPhone, rotação travada): a teia segue na orientação que houver */ });
  };
  // Já em tela cheia por outro motivo: não toma a tela cheia de ninguém, só gira (o CSS cobre a janela).
  if (document.fullscreenElement) { travar(); return; }
  if (!document.fullscreenEnabled || typeof painel.requestFullscreen !== "function") return;
  e.pediu = true;
  painel.requestFullscreen({ navigationUI: "hide" }).then(() => {
    if (arvoreCheia !== e) { if (document.fullscreenElement === painel) document.exitFullscreen().catch(() => {}); return; }
    travar();
  }).catch(() => { e.pediu = false; });
}
// voltar: true = fechar pelo jogador (a aba de antes, a folha, o foco); "aba" = só devolve a aba de antes, sem foco
// nem folha (a Árvore saiu de cena por código); false = nada (outra aba da mesma fileira já foi escolhida).
function fecharArvoreCheia(voltar = true) {
  const e = arvoreCheia;
  if (!e) return;
  arvoreCheia = null;
  e.vigia.disconnect();
  delete e.painel.dataset.arvoreCheia;
  delete document.documentElement.dataset.arvoreAberta;
  if (e.travou && screen.orientation && typeof screen.orientation.unlock === "function") {
    try { screen.orientation.unlock(); } catch (_) { /* nada travado */ }
  }
  if (e.pediu && document.fullscreenElement === e.painel) document.exitFullscreen().catch(() => {});
  if (voltar) {
    const volta = e.anterior || (e.aba.id === "hub-tab-tecnicas" ? document.getElementById(abaAntesDasTecnicas) : e.aba.closest("[role=tablist]").querySelector("[role=tab]"));
    if (volta && volta !== e.aba && e.aba.getAttribute("aria-selected") === "true") ativarAba(volta.id);
    if (voltar === "aba") return;
    if (e.tela && !e.folhaAberta) fecharFolha(e.tela);
    if (volta && volta.checkVisibility && volta.checkVisibility()) volta.focus({ preventScroll: true });
  }
  // A página volta para onde estava (sair da tela cheia e desvirar mexem no tamanho da janela).
  const rolar = () => window.scrollTo(e.rolagem[0], e.rolagem[1]);
  rolar();
  requestAnimationFrame(rolar);
  setTimeout(rolar, 350);
}
document.addEventListener("fullscreenchange", () => {
  const e = arvoreCheia;
  if (!e || !e.pediu) return;
  if (document.fullscreenElement === e.painel) { e.dentro = true; return; }
  // Saiu da tela cheia pelo navegador (ESC, voltar do Android): a Árvore fecha junto.
  if (e.dentro) fecharArvoreCheia(true);
});
document.addEventListener("keydown", (evento) => {
  // Sem a tela cheia do navegador (recusada, ou o ESC chegou à página), o ESC fecha a Árvore do mesmo jeito; o ESC
  // dos diálogos e da busca com texto (que limpa a busca) é deles.
  if (evento.key !== "Escape" || !arvoreCheia || evento.defaultPrevented) return;
  if (document.querySelector("dialog[open]") || (evento.target.matches && evento.target.matches("input, textarea, select") && evento.target.value)) return;
  fecharArvoreCheia(true);
});
document.addEventListener("arvore-fechar", () => fecharArvoreCheia(true));
window.rpgArvoreCheia = { fechar: () => fecharArvoreCheia(true), aberta: () => Boolean(arvoreCheia) };

function ligarAbas(raiz) {
  raiz.querySelectorAll("[role=tab]").forEach((tab) => tab.addEventListener("click", () => ativarAba(tab.id)));
}
ligarAbas(document);

// Técnicas no celular é uma tela própria (sem a lista de heróis em cima): ao abrir, começa do topo,
// com a mão à vista. "Voltar" devolve à aba de onde veio.
let abaAntesDasTecnicas = "hub-tab-mochila";
document.querySelectorAll("#hub [role=tab]").forEach((tab) => {
  tab.addEventListener("click", () => {
    if (tab.id !== "hub-tab-tecnicas") { abaAntesDasTecnicas = tab.id; return; }
    if (arvoreCheia) return; // a Árvore abre por cima de tudo: a página atrás não rola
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
// Aba Loja (pedido do Erick, 22/12; regra de 23/12): mora na barra do lobby e, na cidade, a Loja é
// uma tela como as irmãs, com a barra à vista (abrirJanelaLoja). A aba não tem data-tela (não entra
// no lobbyTela salvo), então o clique é capturado aqui e não segue para o ouvinte geral das abas.
// Tocar noutra aba com a Loja aberta fecha a Loja e vai direto para a tela tocada; se a Loja fechar
// por outro caminho (comprar e ir à missão, por exemplo), a aba de origem volta a ficar ativa.
document.querySelector("#lobby .lobby-abas").addEventListener("click", (event) => {
  const aba = event.target.closest && event.target.closest("[role=tab]");
  if (!aba) return;
  if (aba.id === "tela-tab-loja") {
    event.stopPropagation();
    if (!lojaEmTela()) abrirLoja();
    return;
  }
  if (lojaEmTela()) { abaAntesDaLoja = null; lojaDialog.close(); }
}, true);
// O `close` do <dialog> chega numa tarefa à parte: fechar a Loja e tocar logo na aba Loja faz este `close` atrasado
// cair com a Loja já reaberta (ou abrindo). Ele não é desta abertura; devolver a aba agora desmarcaria a Loja aberta.
lojaDialog.addEventListener("close", () => {
  if (!abaAntesDaLoja || lojaDialog.open || lojaAbrindo) return;
  const voltar = abaAntesDaLoja;
  abaAntesDaLoja = null;
  ativarAba(voltar);
});
// Fase 1d: "Ficha" abre a ficha privada do herói (a mesma da missão); o perfil público fica no Rankings.
document.querySelector("#hub-perfil").addEventListener("click", () => {
  if (cidadePersonagemId) import("/static/grupo-ferramentas.js?v=8").then((m) => m.abrirFichaDe(cidadePersonagemId)).catch((e) => say(e.message));
});
function ligarTeclasDasAbas(raiz) { raiz.querySelectorAll("[role=tablist]").forEach((list) => {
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
}); }
ligarTeclasDasAbas(document);

// =====================================================================
// Aventura: cena, lances (jogada → resultado do motor → narração → consequências).
// Tudo vem do texto salvo e do estado do mundo; nada é inventado na tela.
// =====================================================================
// ⓘ (explicação da primeira vez) e ▲ (subida de nível) também são linhas do motor.
// Auditoria de UX (A04): toda linha que abre com emoji é linha do motor (📦, 🤝, ⛓…), nunca prosa; antes ela caía
// na narração e o emoji virava a letra capitular da cena.
const GLIFO_MECANICA = /^\s*(?:⚖️|⚖︎|⚖|⚔️|⚔︎|⚔|🛡️|🛡|◈|🎲|⚂|✨|◆|💀|☠︎|☠|🎯|◎|👁️|👁|◉|🔥|✷|💨|≋|⚡|↯|ⓘ|▲|\p{Extended_Pictographic})/u;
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
  const texto = semEmoji(trocarGlifos(linha.trim()).replace(EMOJI_NO_INICIO, "◆"));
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
// Fase 0 (dado peça única): a linha do seu ataque ("⚔️ Ataque: 14 + 5 = 19 vs defesa 15 — acerto · dano …",
// "⚔️ 2º ataque: …", "⚔️ Ataque: 20 natural — crítico …") também já está no cartão da mesa.
const LINHA_ATAQUE = /^\s*(?:⚔️|⚔︎|⚔)\s?[^:]+: (?:-?\d+ \+ -?\d+ = -?\d+ vs (?:defesa|CA) \d+|20 natural) — /u;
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
    ul.setAttribute("aria-label", "Resultado da jogada");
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
// Cartão 318 (Erick, 29/12): o que outra parte da tela já mostra não se repete aqui. A Vida está no HUD (com o "−N PV"),
// o PE em combate na linha do PE, o PV do inimigo na faixa do alvo e o que falta na linha de direção da cena.
function consequenciasDoTurno(antes, depois) {
  const lista = [];
  if (!antes || !depois) return lista;
  const lutando = (depois.inimigos || []).some((i) => Number(i.vida || 0) > 0 && !i.superado && !i.recuou);
  const peAntes = Number(antes.pe ?? antes.energia);
  const peDepois = Number(depois.pe ?? depois.energia);
  if (!lutando && depois.peMax && Number.isFinite(peAntes) && Number.isFinite(peDepois) && peAntes !== peDepois) {
    lista.push({ efeito: "neutro", texto: "PE " + peAntes + " → " + peDepois + "/" + depois.peMax });
  }
  // Pista é informação: só é sucesso se um marco foi cumprido no turno.
  const progressoAntes = antes.progressoConclusao || {};
  const progressoDepois = depois.progressoConclusao || {};
  const pulado = (id) => /^(pul|cont)/.test(progressoDepois[id]);
  const cumpriu = Object.keys(progressoDepois).some((id) => progressoDepois[id] && !progressoAntes[id] && !pulado(id));
  const pistasAntes = new Set(antes.pistas || []);
  const pistasNovas = (depois.pistas || []).filter((pista) => !pistasAntes.has(pista));
  pistasNovas.forEach((pista) => lista.push({ efeito: cumpriu ? "bom" : "neutro", texto: "Nova pista: " + pista }));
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
  (depois.marcosConclusao || []).forEach((marco) => {
    if (progressoDepois[marco.id] && !progressoAntes[marco.id]) {
      lista.push({ efeito: "bom", texto: "Marco " + (pulado(marco.id) ? "pulado: " : "cumprido: ") + (marco.rotulo || marco.id) });
    }
  });
  const inimigosAntes = new Map((antes.inimigos || []).map((inimigo) => [inimigo.id, inimigo]));
  (depois.inimigos || []).forEach((inimigo) => {
    const anterior = inimigosAntes.get(inimigo.id);
    if (!anterior) return;
    const caiu = (Number(inimigo.vida) <= 0 || inimigo.superado) && !(Number(anterior.vida) <= 0 || anterior.superado);
    if (caiu) lista.push({ efeito: "bom", texto: inimigo.nome + (inimigo.superado ? " foi superado." : " caiu.") });
  });
  if ((antes.objetivoStatus || "ativa") !== (depois.objetivoStatus || "ativa")) {
    lista.push({ efeito: depois.objetivoStatus === "concluida" ? "bom" : "neutro", texto: "Missão: " + rotuloStatusMissao(depois.objetivoStatus) });
  }
  return lista;
}

// Auditoria de UX (A11): "Objetivo cumprido: …" em vez de "Objetivo (concluída): …" ou "concluida — …".
function rotuloObjetivo(status) {
  return ({ concluida: "Objetivo cumprido", falhou: "Objetivo não cumprido", abandonada: "Objetivo deixado para trás",
    desviada: "Novo objetivo" })[status] || "Objetivo";
}

// Cartão 318: a cena tem UMA linha de direção. Com um passo pendente, ela diz o que falta (a decisão final ou a dica do
// marco, que mora inteira no painel Missão; aqui só a primeira frase); sem ele, o objetivo. O toque abre a aba Missão.
function linhaDeDirecao(mundo, encerrada) {
  if (!mundo) return "";
  const objetivo = mundo.objetivo ? rotuloObjetivo(mundo.objetivoStatus) + ": " + mundo.objetivo : "";
  if (encerrada) return objetivo;
  const desfecho = typeof window !== "undefined" && window.rpgDesfecho ? window.rpgDesfecho.aviso(mundo) : "";
  const falta = String(desfecho || (mundo.dicaPendente && mundo.dicaPendente.texto) || "").trim();
  if (!falta) return objetivo;
  const frase = falta.match(/^.+?[.!?](?=\s|$)/);
  return frase ? frase[0] : falta;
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
    // O mesmo critério do servidor (app/engine/acao_comum._active_enemy): quem recuou saiu da luta, mesmo ferido.
    // Ex.: o Boneco da Prova que trava depois das rodadas não volta como "Alvo" (print do Erick, 27/12).
    if (vida <= 0 || inimigo.superado || inimigo.recuou) return false;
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

// memoria: o último valor de cada medidor (a barra pisca quando muda); a mesa em grupo usa a dela.
function medidorHud(tipo, rotulo, valor, maximo, extra, memoria = hudAnterior) {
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
  const anterior = memoria[tipo];
  if (anterior != null && anterior !== valor) {
    caixa.dataset.mudou = valor > anterior ? "sobe" : "desce";
    // A barra parte do valor anterior e desliza até o novo (UX-5: animação do HUD; o CSS faz a transição).
    const cheio = caixa.querySelector(".barra-pequena > span");
    const destino = cheio.style.width;
    cheio.style.width = Math.max(0, Math.min(100, (anterior / Math.max(1, maximo)) * 100)) + "%";
    requestAnimationFrame(() => requestAnimationFrame(() => { cheio.style.width = destino; }));
  }
  memoria[tipo] = valor;
  return caixa;
}
const hudAnterior = {};
// Mesa espelho (22/12): a mesa em grupo desenha Vida/PE/XP com o mesmo medidor da missão (static/grupo.js).
window.rpgMedidorHud = medidorHud;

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
  const extras = [mundo.quando && mundo.quando !== "depois" ? mundo.quando : "", mundo.procurado ? "procurado " + mundo.procurado + "★" : "", mundo.runas ? rotuloRunas(mundo.runas) : ""].filter(Boolean);
  document.querySelector("#cena-local").textContent = (lugar ? lugar : "Lugar desconhecido") + (extras.length ? " · " + extras.join(" · ") : "");
  document.querySelector("#cena-objetivo").textContent = linhaDeDirecao(mundo, missaoEncerrada(mundo));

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
  // Chamado do Poço: o botão "Poço" da fileira (static/hud-missao.js, hudSolo).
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
  hudSolo(mundo);
}

// ---------------------------------------------------------------- HUD enxuto da missão (static/hud-missao.js)
// O topo da missão mostra só PV e XP; voltar e ⋯ disparam os mesmos botões de antes (Início não abandona; Abandonar
// pede confirmação). A faixa contextual e o PE junto da ação também saem daqui. A mesa em grupo usa o mesmo módulo
// (static/grupo.js) e a mesma faixa contextual (window.rpgContextoDaCena).
let ultimaAcaoSolo = "";
function contextoDaCena(mundo, acao, ordemDaMesa) {
  const hud = window.rpgHudMissao;
  if (!hud || !mundo || missaoEncerrada(mundo)) return null;
  const inimigos = inimigosEmCombate(mundo);
  if (inimigos.length) {
    const alvo = inimigos[0];
    const ini = mundo.iniciativa && mundo.iniciativa.ativa && (mundo.iniciativa.ordem || []).length ? mundo.iniciativa : null;
    // Cartão 212: a faixa é o bloco ÚNICO do alvo (nome, barra, PV e a mesma defesa que o cartão mostrava); o cartão
    // dele sai da caixa "Em combate" (hud-missao.css). Ataques extras e condições vêm junto para nada se perder.
    const info = { tipo: "combate", alvo: { nome: alvo.nome, vida: alvo.vida, vidaMax: alvo.vidaMax, ca: alvo.ca,
      ataques: alvo.ataques, condicoes: (alvo.condicoes || []).map((c) => nomeCondicao(alvo, c)) }, ordem: [], atual: 0, rodada: null };
    if (ordemDaMesa) Object.assign(info, ordemDaMesa);
    else if (ini) {
      info.ordem = ini.ordem.map((item) => ({ nome: item.nome, voce: Boolean(item.heroi), valor: item.valor }));
      info.atual = Math.max(0, ini.ordem.findIndex((item) => item.chave === ini.vez));
      info.rodada = ini.rodada || null;
    }
    return info;
  }
  const npc = hud.npcEmConversa(mundo.npcs, acao);
  return npc ? { tipo: "dialogo", npc: { nome: npc.nome, ocupacao: npc.papel || npc.ocupacao || "" } } : null;
}
window.rpgContextoDaCena = contextoDaCena;

function hudSolo(mundo = mundoAtual) {
  const hud = window.rpgHudMissao;
  if (!hud || !mundo || jogoEl.hidden) return;
  const encerrada = missaoEncerrada(mundo);
  const vidaMax = Math.max(1, Number(mundo.vidaMax || 1));
  const progresso = (fichaAtual && fichaAtual.detalhamento && fichaAtual.detalhamento.progresso) || {};
  hud.atualizar({ chave: "solo:" + sagaId, vida: encerrada ? vidaMax : Number(mundo.vida || 0), vidaMax, vidaTemp: mundo.vidaTemp, encerrada,
    xp: progresso.xp, xpProximoNivel: progresso.xpProximoNivel, nivelSeguinte: progresso.nivelSeguinte });
  const acao = document.querySelector("#acao");
  hud.pe(acao, Number(mundo.pe ?? mundo.energia ?? 0), encerrada ? 0 : Number(mundo.peMax || 0));
  hud.turno(acao, document.querySelector("#cena-combate"));
  hud.poco(!encerrada && mundo.chamado, fichaAtual && fichaAtual.id);
  hud.contexto(contextoDaCena(mundo, ultimaAcaoSolo));
}

// Preferências: o painel Aparência de sempre (tema, tinta, dados, voz). Abre no próximo quadro, depois do clique que
// fechou o menu (o ouvinte de "toque fora" do app.js fecharia o painel no mesmo clique).
function abrirPreferencias() {
  setTimeout(() => {
    const aparencia = document.querySelector(".aparencia");
    if (aparencia) aparencia.open = true;
  }, 0);
}
window.rpgAbrirPreferencias = abrirPreferencias;

// "Ver opções de turnos": volta à Guilda pelo Início (a missão NÃO é abandonada; "Continuar missão" a retoma) e abre a
// Loja na aba Diamantes, onde mora o plano com mais turnos.
function verOpcoesDeTurnos(voltar) {
  voltar();
  abrirLoja("loja-tab-diamantes").catch(() => {});
}
window.rpgVerOpcoesDeTurnos = verOpcoesDeTurnos;

function ligarHudSolo() {
  const hud = window.rpgHudMissao;
  if (!hud) return;
  const clicar = (sel) => () => { const b = document.querySelector(sel); if (b) b.click(); };
  // Cartão 285 (Erick, 26/12): o ⋯ da missão não repete a faixa Missão · Mochila · Árvore · Diário. Sem ficha,
  // mochila, árvore, diário e histórico aqui, a seção "Aventura" do menu não aparece. A Ficha mora na aba Missão
  // (#missao-ficha); o "Até aqui" é a Linha do tempo do Diário.
  hud.ligar("solo", {
    titulo: () => document.querySelector("#saga-titulo").textContent.trim(),
    voltar: clicar("#inicio"),
    guilda: clicar("#inicio"),
    preferencias: abrirPreferencias,
    voz: { ligado: () => document.querySelector("#voz-alternar").getAttribute("aria-pressed") === "true", alternar: clicar("#voz-alternar") },
    sons: { ligado: () => !(somMesa && somMesa.mudo), alternar: clicar("#som-alternar") },
    rolagem: rolagemDoMenu(),
    abandonar: { rotulo: "Abandonar missão", fn: () => abandonarMissao(), visivel: () => !document.querySelector("#abandonar").hidden },
  });
  hudSolo();
}

function semTurnosSolo() {
  carregarHudMissao().then((hud) => hud.semTurnos({ verOpcoes: () => verOpcoesDeTurnos(clicarInicio) })).catch(() => {});
}
function clicarInicio() { document.querySelector("#inicio").click(); }

// Bloco de combate (inimigos com PV e CA, recursos do turno, sombras e iniciativa). A missão e a campanha em grupo
// usam o mesmo (padronização da tela de jogo, Fase 0).
// Bug 10 (15/12): o inimigo que caiu nesta ação (o motor o cita nas linhas do turno) fica à vista com 0 PV e a CA.
// Antes, o Guardião do farol (8 PV, esperando fora da luta) caía no primeiro golpe e a tela nunca mostrava a vida dele.
function caidosNestaAcao(mundo) {
  const linhas = (mundo && mundo.ultimaLinhas) || [];
  return ((mundo && mundo.inimigos) || []).filter((i) => i && i.nome && Number(i.vida || 0) <= 0
    && linhas.some((linha) => String(linha).includes(i.nome)));
}

// Anime.js PR 1 (cartão 135): o PV que cada cartão mostrava no último desenho deste bloco. A queda vista ao vivo vira o
// dano flutuante (static/animar.js) com o número do servidor: o mesmo "x/y PV" do cartão, antes e depois. O primeiro
// desenho de um combate (recarga, volta à missão) não tem "antes" e não gera número.
const pvDoDesenho = new WeakMap();
const chaveDoInimigo = (i) => [i.id || "", i.nome, i.vidaMax].join("|");
function danosDoDesenho(combate, inimigos) {
  const antes = pvDoDesenho.get(combate) || new Map();
  const agora = new Map(inimigos.map((i) => [chaveDoInimigo(i), Number(i.vida || 0)]));
  pvDoDesenho.set(combate, agora);
  const danos = new Map();
  agora.forEach((vida, chave) => { if (antes.get(chave) > vida) danos.set(chave, antes.get(chave) - vida); });
  if (inimigos.length) prepararAnimacao();
  return danos;
}

function desenharCombate(combate, mundo, vivos = inimigosEmCombate(mundo), ordemDaRodada = null) {
  // Cartão 271: carimbo no chip gasto agora (static/animar.js). Antes de limpar: sem lembrança, valem os chips à vista.
  if (window.rpgAnimar) rpgAnimar.gasto(combate, mundo);
  combate.replaceChildren();
  const inimigos = [...vivos, ...caidosNestaAcao(mundo).filter((i) => !vivos.includes(i))];
  const danos = danosDoDesenho(combate, inimigos);
  combate.hidden = !inimigos.length;
  if (!inimigos.length) return;
  const titulo = document.createElement("p");
  titulo.className = "cena-combate-titulo";
  titulo.textContent = vivos.length ? "Em combate" : "Fim do combate";
  combate.append(titulo);
  const recursos = recursosDoTurno(mundo);
  if (recursos) combate.append(recursos);
  // Cartão por inimigo: nome, barra, vida, CA e condições. Cartão 212: sem o estado em palavra ("Muito ferido"), que a
  // barra e o número já dizem; o cartão do alvo (o 1º vivo, o mesmo da faixa "Alvo") leva data-alvo e some da caixa
  // enquanto a faixa está à vista (hud-missao.css). Sem a faixa (fim do combate, HUD fora), ele continua aqui.
  const lista = document.createElement("div");
  lista.className = "cena-inimigos";
  inimigos.forEach((inimigo) => {
    const vidaI = Number(inimigo.vida || 0);
    const maxI = Math.max(1, Number(inimigo.vidaMax || vidaI || 1));
    const cartao = document.createElement("article");
    cartao.className = "cena-inimigo";
    cartao.dataset.estado = estadoDoInimigo(vidaI, maxI).id;
    if (inimigo === vivos[0]) cartao.dataset.alvo = "";
    const nome = document.createElement("h3");
    nome.className = "cena-inimigo-nome";
    nome.textContent = inimigo.nome;
    const numeros = document.createElement("p");
    numeros.className = "cena-inimigo-numeros";
    // Fase 2, item 14: quem ataca mais de uma vez por rodada diz isso no cartão ("2 ataques").
    numeros.textContent = vidaI + "/" + maxI + " PV" + (inimigo.ca != null ? " · defesa " + inimigo.ca : "")
      + (Number(inimigo.ataques) > 1 ? " · " + inimigo.ataques + " ataques" : "");
    cartao.append(nome, barraPequena(vidaI, maxI, "Vida de " + inimigo.nome), numeros);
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
  if (danos.size && window.rpgAnimar) {
    // Cartão 212: o cartão do alvo fica escondido com a faixa à vista; aí o número sobe da faixa "Alvo". Espera o
    // quadro seguinte: a faixa é redesenhada depois deste bloco (hudSolo, hudMesa).
    const cartoes = [...lista.children];
    const animarDanos = () => inimigos.forEach((inimigo, n) => {
      const dano = danos.get(chaveDoInimigo(inimigo));
      const cartao = cartoes[n];
      if (!dano || !cartao) return;
      const faixa = cartao.dataset.alvo != null && !cartao.getClientRects().length
        ? document.querySelector("#hud-contexto:not([hidden]) .hud-alvo") : null;
      window.rpgAnimar.danoFlutuante(faixa || cartao, dano);
    });
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(animarDanos);
    else animarDanos();
  }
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
// Cartão 212: estado em palavra e dica no toque/hover (regras de app/engine/turno.py).
const DICAS_DO_TURNO = {
  acao: { nome: "Ação", dica: "Sua ação principal da rodada: atacar, técnica, teste ou fugir." },
  bonus: { nome: "Bônus", dica: "Sua ação bônus da rodada, além da principal (ex.: Fúria, Retomar Fôlego)." },
  reacao: { nome: "Reação", dica: "Dispara sozinha no turno do inimigo, uma por rodada." },
};
function recursosDoTurno(mundo) {
  const turno = mundo.turno || null;
  const chips = [];
  if (turno) {
    ["acao", "bonus", "reacao"].forEach((id) => {
      const recurso = turno[id];
      if (!recurso) return;
      const { nome, dica } = DICAS_DO_TURNO[id];
      const estado = recurso.usada ? "usada" : "livre";
      const d = dica + (recurso.usada ? " Usada" + (recurso.em ? " em " + recurso.em : "") + "; volta na próxima rodada." : " Livre nesta rodada.");
      chips.push({ classe: "turno-recurso", usada: recurso.usada, texto: nome + " · " + estado, dica: d, titulo: recurso.nome + ": " + estado + ". " + d });
    });
  }
  if (mundo.concentracao && mundo.concentracao.nome) {
    chips.push({ classe: "turno-concentracao", texto: "Concentração: " + mundo.concentracao.nome,
      titulo: "Concentração: dano pede resistência de Vigor" });
  }
  const tatica = mundo.tatica || {};
  if (tatica.cobertura && tatica.cobertura.tipo) {
    chips.push({ classe: "turno-cobertura", texto: String(tatica.cobertura.nome).charAt(0).toUpperCase() + String(tatica.cobertura.nome).slice(1) + " +" + tatica.cobertura.bonus,
      titulo: "Cobertura: soma na defesa e nas resistências de Agilidade" });
  }
  if (tatica.luz === "escuro") {
    chips.push({ classe: "turno-luz", texto: "Escuro", titulo: "No escuro, ataques à distância têm Desvantagem" });
  }
  if (tatica.terreno === "dificil") {
    chips.push({ classe: "turno-terreno", texto: "Terreno difícil", titulo: "Mudar de zona gasta a ação" });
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
    if (chip.dica) { // balão da casa (o da mochila), sem somar altura
      item.dataset.dica = chip.dica;
      item.tabIndex = 0;
    } else {
      item.title = chip.titulo;
    }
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

// Atalhos enviam a ação na hora (um toque), pelo mesmo caminho do botão "Agir", com ações que o motor já sabe resolver.
function atualizarAtalhos(mundo) {
  const caixa = document.querySelector("#atalhos");
  const lista = caixa.querySelector(".atalhos-lista");
  const caixaGolpes = document.querySelector("#golpes");
  const listaGolpes = caixaGolpes.querySelector(".golpes-lista");
  lista.replaceChildren();
  listaGolpes.replaceChildren();
  if (!mundo || missaoEncerrada(mundo)) {
    caixa.hidden = true;
    caixaGolpes.hidden = true;
    atualizarAvisoDesfecho(mundo);
    return;
  }
  const inimigos = inimigosEmCombate(mundo);
  // Cartão 318, decisão do Erick (30/12): em combate, as ações de combate moram na Cena (atacar volta a ser
  // um toque, no espaço que a divisão pelo tempo liberou); fora de combate, as escolhas seguem no painel
  // Missão. Na Cena, no máximo 4 à vista e o resto rola, sem ocupar a narração.
  const emCombate = inimigos.length > 0;
  const listaAtiva = emCombate ? listaGolpes : lista;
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
    // Desfecho: só falta a decisão final. As saídas viram chips (um toque preenche o campo) e, depois de 3 turnos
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
    const NOTAS = { atacar: "rolagem de ataque", tecnica: "custa PE · rolagem", pocao: "abre a Mochila",
      fugir: "teste com CD · a luta pode acabar", negociar: "teste com CD · o inimigo pode aceitar",
      cobertura: "sem gastar a ação · +defesa", luz: "sem gastar a ação · mira melhor, mas expõe",
      esquivar: "+defesa" };
    mundo.opcoesCombate.forEach((opcao) => {
      const golpe = mundo.golpe && mundo.golpe.texto ? mundo.golpe.texto : (arma ? "com " + arma.nome : "com os punhos");
      const texto = opcao.id === "atacar" ? "Ataco " + comArtigo(inimigos[0]) + " " + golpe + "." : opcao.texto;
      const rotulo = opcao.id === "tecnica" && via ? "Técnica de " + via : opcao.rotulo;
      if (opcao.id === "tecnica" && nulo) return;
      ideias.push({ generica: opcao.id === "tecnica", rotulo, nota: opcao.nota || NOTAS[opcao.id] || "o Mestre decide se há teste", texto, abrirInventario: opcao.id === "pocao" });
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
        generica: true, rotulo: via ? "Técnica de " + via : "Usar técnica",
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
    // Auditoria de UX (A13): as ideias vêm da cena (servidor, app/engine/acao_fontes.ideias_da_cena): quem está ali e
    // a narração já apresentou, o objeto no lugar, a última pista. Sem contexto, nenhuma ideia genérica: fica o "Seguir:".
    // Mundo sem o campo (save antigo): só quem está na cena e a narração já apresentou vira "Falar com".
    const daCena = Array.isArray(mundo.ideiasDaCena) ? mundo.ideiasDaCena
      : (mundo.npcs || []).filter((n) => n && n.nome && n.presente !== false && n.apresentado !== false).slice(0, 1)
        .map((n) => ({ rotulo: "Falar com " + n.nome, nota: "conversa · o Mestre decide se há teste", texto: "Falo com " + n.nome + "." }));
    daCena.forEach((i) => ideias.push({ rotulo: i.rotulo, nota: i.nota, texto: i.texto }));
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
  // Fase 2, Prompt 1: a oferta do motor ("Usar Inspiração?") traz os dois botões, rerrolar e manter o resultado.
  const oferta = mundo.ofertaInspiracao;
  if (oferta && oferta.botoes) ideias.unshift(...oferta.botoes);
  else if (inspiracao && inspiracao.disponivel && (ultima.tipo === "teste" || ultima.tipo === "ataque") && ultima.resultado === "falha" && !ultima.bonusAplicado && !ultima.repetida && !ultima.inspiracaoRecusada) {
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
    if (ideia.generica) botao.dataset.generica = "1";
    if (/\bPE\b/.test(ideia.nota || "")) botao.dataset.custaPe = "1"; // cartão 105: o PE só aparece com custo
    if (ideia.desfecho) botao.classList.add("atalho-desfecho");
    if (ideia.encerrar) botao.classList.add("atalho-encerrar");
    if (ideia.abrirInventario) botao.dataset.abreMochila = "1";
    botao.disabled = envioDeAcao.ocupado();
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
      if (ideia.rumo) {
        pedirRumo();
        return;
      }
      // Cartão 327 (D11): ideia é rascunho, não ordem. Preenche o campo para o jogador ler, editar e enviar com "Agir".
      const texto = String(ideia.texto || "").replace(/[ \t]{2,}/g, " ").trimStart();
      if (!texto.trim()) return;
      const campo = document.querySelector("#texto");
      envioDeAcao.preencher(texto);
      if (emCombate) desmarcarTecnica();
      campo.focus();
      campo.setSelectionRange(campo.value.length, campo.value.length);
    });
    listaAtiva.append(botao);
  });
  const viagens = atualizarViagens(mundo, emCombate);
  // Cartão 198: cena sem sugestão diz de onde elas vêm, em vez de a faixa sumir.
  if (!emCombate && !ideias.length && !viagens) lista.append(Object.assign(document.createElement("p"), { className: "muted atalhos-vazio", textContent: "Sem ideias prontas nesta cena. Escreva o que você faz; elas surgem quando aparece alguém para conversar, um caminho ou um inimigo." }));
  caixa.hidden = emCombate;
  caixaGolpes.hidden = !emCombate || !ideias.length;
  // UX5-05 (E7): a sugestão que sobra sozinha na última linha (total ímpar) ocupa a largura toda no celular.
  const caixaAtiva = emCombate ? caixaGolpes : caixa;
  const todas = [...caixaAtiva.querySelectorAll(".atalho")];
  todas.forEach((b, i) => b.classList.toggle("atalho-sobra", todas.length % 2 === 1 && i === todas.length - 1));
  caixa.classList.toggle("atalhos-duas", !emCombate && todas.length > 2); // cartão 105: 2 colunas no computador com 3 ou mais
}

// Cartão 318: as escolhas moram no painel Missão; no celular ele é a folha de baixo. Escolher fecha a folha para a cena
// (a narração do que acontece) voltar à vista. A poção abre a Mochila no lugar e não fecha.
// Na captura: o clique da escolha desabilita as outras (envio em curso) antes de chegar aqui pela bolha.
aoMontarSolo(() => { document.querySelector("#atalhos").addEventListener("click", (evento) => {
  const botao = evento.target.closest(".atalho");
  if (botao && !botao.dataset.abreMochila) fecharFolha();
}, true); });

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
    botao.disabled = envioDeAcao.ocupado();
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
    // Cartão 105: "Seguir" é escolha (o passo da cena, com a seta), não rótulo.
    rotulo.textContent = (n.acao.tipo === "seguir" ? "" : "Ir: ") + n.titulo;
    botao.append(rotulo);
    botao.setAttribute("aria-label", (n.acao.tipo === "seguir" ? "Seguir para " : "Ir para ") + n.titulo);
    botao.disabled = envioDeAcao.ocupado();
    botao.addEventListener("click", () => irParaNoMapa(n.acao));
    grupo.append(botao);
  });
  grupo.hidden = !grupo.childElementCount;
  return grupo.childElementCount;
}

const RECOMPENSA_JS = "/static/recompensa.js?v=6";

function atualizarFimMissao(mundo) {
  const fim = document.querySelector("#fim-missao");
  const encerrada = missaoEncerrada(mundo);
  fim.hidden = !encerrada;
  document.querySelector("#acao").hidden = encerrada;
  if (!encerrada) return;
  const status = String(mundo.objetivoStatus || "").toLowerCase();
  // Cartão 106: a Prova concluída vira a cerimônia do rank (recompensa.js e recompensa.css), sem "Missão concluída.".
  const prova = status === "concluida" && mundo.conviteGuilda;
  fim.dataset.cerimonia = prova ? "prova" : "";
  let texto = "Missão encerrada.";
  if (mundo.morto) texto = "Seu herói caiu. A crônica desta missão termina aqui.";
  else if (mundo.derrota) texto = "Derrota. A missão terminou sem que o objetivo fosse cumprido. Você pode recomeçá-la do início, com a vida cheia.";
  else if (status === "concluida") texto = prova ? "" : "Missão concluída.";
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
      // Anime.js Onda 1: a missão marca a primeira revelação (só ela anima); o ajudante baixa em paralelo e o painel
      // não espera por ele (chegou tarde, a tela fica no estado final).
      host.dataset.missao = sagaId;
      prepararAnimacao();
      carregarTardio(RECOMPENSA_JS).then(() => window.rpgRecompensa && rpgRecompensa.revelar(host, mundo.recompensa, prova && { rank: prova.rank, nome: fichaAtual && fichaAtual.nome })).catch(() => {});
    }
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
  // Cada pergunta é um parágrafo da folha, seguido da linha do que vem depois (sem separador de lista).
  perguntas.forEach((p) => {
    const frase = document.createElement("p");
    frase.textContent = p.frase;
    const proximo = document.createElement("p");
    proximo.className = "fim-gancho-proximo";
    linhaDoProximo(proximo, p.proximo);
    lista.append(frase, proximo);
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

aoMontarSolo(() => { document.querySelector("#fim-voltar").addEventListener("click", () => document.querySelector("#inicio").click()); });
aoMontarSolo(() => { document.querySelector("#fim-recomecar").addEventListener("click", async (evento) => {
  const botao = evento.currentTarget;
  if (!fichaAtual || !mundoAtual) return;
  botao.disabled = true;
  try {
    await criarMissao(fichaAtual.id, String(mundoAtual.roteiroId || ""));
  } catch (error) {
    say(error.message);
  } finally {
    botao.disabled = false;
  }
}); });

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
  if (payload.texto) ultimaAcaoSolo = payload.texto;
  logEl.querySelectorAll(".erro-chat").forEach((node) => node.remove());
  logEl.querySelectorAll(".lance:empty").forEach((node) => node.remove());
  // Nova ação: a fala do turno anterior para na hora. O ajudante da narração (Onda 3) baixa em paralelo, uma vez.
  voz("parar");
  prepararAnimacao();
  const lance = novoLance();
  lance.dataset.estado = "pendente";
  let playerNode = null;
  if (payload.texto) {
    playerNode = paragrafoJogador(payload.texto);
    lance.append(playerNode);
  }
  // Indicador de espera: o servidor manda "pensando" (árbitro) e depois "escrevendo" (narrador). É o ÚNICO status do
  // narrador na tela: nem a linha do topo (#status) nem o aviso acima do campo repetem o estado (QA de 22/12).
  const atual = paragrafo("narrando", "O narrador está pensando");
  atual.setAttribute("role", "status");
  lance.append(atual);
  logEl.append(lance);
  atual.scrollIntoView({ block: "nearest" });
  const mundoAntes = mundoAtual ? JSON.parse(JSON.stringify(mundoAtual)) : null;
  say("");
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
    // Com a vida por rolar, quem anuncia o nível é o momento do dado (momentoDaVida), não o selo.
    if (subiu && !temVidaPendente(fichaAtual)) rpgRecompensa.nivel({ para: Number(fichaAtual.nivel), destravou: [] }, fichaAtual.nome);
  }).catch(() => {});
}

// Cartão 290, parte 2 (absorve o 158): a tentativa que escrevia caiu e o servidor tenta de novo. O rascunho sai e
// entra um estado próprio — pulso discreto e "O narrador está pensando…" — que não é prosa (.narrador) nem a espera
// comum (.narrando, com o "…" animado): diretiva do Erick, "tentar distinguir isso". O 1º token da nova tentativa
// troca a linha pela cena nova, limpa. O aviso antigo, escrito como narração, saiu: o reset fica no log do servidor.
// Animação: o pulso é o único loop (só opacity/transform, CSS); movimento reduzido o desliga; um toque o para.
const TEXTO_RECUPERACAO = "O narrador está pensando…";
function mostrarRecuperacao(atual) {
  atual.className = "narrador-pensando";
  delete atual.dataset.provisorio;
  atual.removeAttribute("aria-busy");
  const pulso = document.createElement("i");
  pulso.className = "pulso-narrador";
  pulso.setAttribute("aria-hidden", "true");
  atual.replaceChildren(pulso, TEXTO_RECUPERACAO);
  document.addEventListener("pointerdown", () => { atual.dataset.parado = ""; }, { once: true, capture: true });
}

// Cartão 322: uma revelação por lance (static/animar.js). Prosa que entrou sem o ajudante (ainda baixando) ficou
// inteira à vista, então o resto do lance também fica: o final não a esconde para trazê-la de volta em bloco.
function revelarLance(no, contexto) {
  if (!window.rpgAnimar) contexto.parada = true;
  else if (!contexto.parada) rpgAnimar.revelar(no);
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
        // A mesa mostrou o dado; a voz anuncia o resultado (o gancho entra antes da prosa do turno).
        if (contexto.placarDoTeste) voz("dado", resumo);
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
        revelarLance(atual, contexto); // cartão 322: a revelação começa na 1ª prosa e o done a continua
      } else if (event === "done") {
        let fichaRefreshError = "";
        // Sem token nenhum, o parágrafo ainda é um status ("pensando"): o texto dele nunca vira prosa.
        const textoFinal = data.narrativa || (atual.className === "narrador" ? atual.textContent : "");
        mundoAtual = data.mundo || mundoAtual;
        const renderizado = renderizarNarracao(textoFinal, { semLinhaDoTeste: contexto.placarDoTeste });
        voz("final", linhasVisiveis(String(textoFinal).split("\n"), { semLinhaDoTeste: contexto.placarDoTeste }).join("\n"));
        const consequencias = blocoConsequencias(consequenciasDoTurno(contexto.mundoAntes, data.mundo));
        atual.replaceWith(renderizado);
        revelarLance(contexto.lance, contexto);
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
        hudSolo(mundoAtual);  // PV e XP confirmados pelo servidor: o HUD mostra "−17 PV" / "+40 XP" junto da barra
        // Subiu de nível neste turno (ou ficou devendo a rolagem): o momento do dado de vida, sem esperar por ele.
        momentoDaVida(fichaAtual, true);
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
        // A tentativa que já escrevia falhou e o servidor tenta de novo: o rascunho some e entra o estado de
        // recuperação (cartão 290, parte 2), nunca um aviso escrito como narração.
        voz("parar");
        if (window.rpgAnimar) rpgAnimar.recomecar(atual); // a cena nova se revela do começo
        contexto.parada = false;
        mostrarRecuperacao(atual);
      } else if (event === "troca") {
        // O texto que fica (a cena revisada) é prosa, mesmo chegando sem token depois da recuperação; segue o relógio.
        atual.className = "narrador";
        atual.textContent = semEmoji(data.texto || "");
        revelarLance(atual, contexto);
      } else if (event === "erro" || event === "cota") {
        voz("parar");
        if (playerNode) playerNode.remove();
        if (data.codigo === "limite_ia" || data.codigo === "cota") { cotaNarradorEsgotada(data.limite); semTurnosSolo(); }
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
    mesaJogoModulo = mesaJogoModulo || await import("/static/mesa/mesa-jogo.js?v=23");
    await mesaJogoModulo.jogarPedido(host, pedido, {
      ...visualDaMesa(true),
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
  let line = rotuloObjetivo(data.objetivoStatus) + ": " + data.objetivo;
  if (data.objetivoOriginal && data.objetivoOriginal !== data.objetivo) {
    line += " (fim do roteiro: " + data.objetivoOriginal + ")";
  }
  return line;
}

// "Agir" e Enter entram pela mesma função (envioDeAcao.enviarDoCampo, em static/acao.js).
function desmarcarTecnica() {
  document.querySelector('#tecnicas-cena [aria-pressed="true"]')?.setAttribute("aria-pressed", "false");
}
aoMontarSolo(() => { document.querySelector("#texto").addEventListener("input", desmarcarTecnica); });
let envioDeAcao = null;
aoMontarSolo(() => { envioDeAcao = rpgCriarEnvioDeAcao({
  form: document.querySelector("#acao"),
  campo: document.querySelector("#texto"),
  botao: document.querySelector("#acao button[type=submit]"),
  aviso: document.querySelector("#acao-aviso"),
  avisoDado: document.querySelector("#acao-dado"),
  outros: [document.querySelector("#comecar")],
  aoTravar: (sim) => {
    if (sim) desmarcarTecnica();
    document.querySelectorAll("#atalhos .atalho, #golpes .atalho").forEach((b) => { b.disabled = sim; });
  },
  enviarTurno,
  mesaPendente: () => mesaEsperandoLance,
  // Rascunho do campo por missão: sobrevive a sair pelo Início, voltar e recarregar a página.
  chaveRascunho: () => (sagaId ? "rascunhoAcao:" + sagaId : ""),
  armazenamento: localStorage,
}); });

aoMontarSolo(() => { document.querySelector("#comecar").addEventListener("click", () => {
  envioDeAcao.enviar({ abertura: true });
}); });
// Microfone no campo (cartão 211): o ditado.js só baixa se o navegador sabe ouvir; sem a API, o botão nem existe.
aoMontarSolo(() => { if (window.SpeechRecognition || window.webkitSpeechRecognition) import("/static/ditado.js?v=1").then((m) => m.montar(envioDeAcao.mostrar)).catch(() => {}); });

aoMontarSolo(() => { document.querySelector("#painel-pistas-todas").addEventListener("click", () => {
  pistasTodasAbertas = !pistasTodasAbertas;
  if (mundoAtual) preencherPainel(mundoAtual, resumoSagaAtual, fichaAtual);
}); });

aoMontarSolo(() => { document.querySelector("#aviso-caido-abandonar").addEventListener("click", () => {
  document.querySelector("#abandonar").click();
}); });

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
    aventurasDeNovo("sagas", "campanhas");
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

// Abertura com sessão salva: a tela de carregamento (ligada pelo tema.js na primeira pintura) fica até o saguão estar
// pronto. Passou do teto, ela sai e o jogo mostra o que houver: o saguão, se o jogador já chegou, senão o login, com
// um aviso na barra de status. Falhou (sessão vencida, rede caída), volta ao login: nunca fica tudo escondido.
function abrirComCarregamento() {
  const abrindo = migrarSessaoAntiga().catch(() => {}).then(() => abrirJogo());
  let aviso = "";
  const estourou = () => {
    if (!lobbyEl.hidden || !jogoEl.hidden) return;
    if (jogadorId) {
      mostrarLobby();
      aviso = "A Guilda está demorando a responder. O que já chegou está na tela; o resto aparece quando a conexão voltar.";
    } else {
      authEl.hidden = false;
      aviso = "A Guilda está demorando a responder. O jogo abre sozinho quando a conexão voltar; se não abrir, entre de novo.";
    }
    say(aviso);
  };
  if (window.rpgCarregando) window.rpgCarregando.abertura(abrindo, { aoEstourar: estourou });
  abrindo.then(() => { if (aviso && statusEl.textContent === aviso) say(""); }, () => {});
  abrindo.catch(() => {
    token = "";
    localStorage.removeItem("sessao");
    if (lobbyEl.hidden && jogoEl.hidden) authEl.hidden = false;
    say("Entre de novo.");
  });
}
if (token) abrirComCarregamento();
else if (window.rpgCarregando) window.rpgCarregando.esconder();

// Altura do HUD preso no alto da missão (Vida/PE/XP): a mesa de dados usa como scroll-margin-top
// para não parar embaixo dele no celular (gravura.css, "Mesa de dados na missão").
aoMontarSolo(() => {
  const hud = document.querySelector("#cena-estado");
  const jogo = document.querySelector("#jogo");
  if (!hud || !jogo || !("ResizeObserver" in window)) return;
  new ResizeObserver(() => {
    jogo.style.setProperty("--hud-altura", hud.offsetHeight + "px");
  }).observe(hud);
});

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
