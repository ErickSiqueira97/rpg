// Fase 4.1 (Unificação): o painel Aventuras, a parte que só baixa quando ele abre (a primeira tela é Heróis).
// - Portas-filtro de Para jogar: Missões, Guilda e Sagas, com a contagem e o selo "Em andamento"; tocar na porta
//   aberta (ou no "Tudo ×") volta para tudo. O filtro do catálogo de missões em si fica no app.js (aventurasPorta).
// - "Jogando com <herói>": o catálogo e o progresso são do herói escolhido; trocar aqui é escolher na lista de Heróis.
// - As campanhas em grupo dentro da porta Sagas, num carrossel como o das sagas, com o selo "Campanha". Os dados e o
//   status vêm da aba Campanha (static/grupo.js, evento "rpg:campanhas"); abrir leva à mesa de lá, que continua sendo
//   a mesa até a 4.2.
// Usa o que o app.js deixa no escopo global: missoesCatalogo, sagasDasCampanhas, campanhasDoGrupo, fichasAtuais,
// cidadePersonagemId, aventurasPorta, portaDaMissao, resumoMissao, resumoSaga, renderizarCatalogoMissoes,
// selecionarPersonagem, selecaoUnica e irParaTela.

// O estilo que só serve com o painel aberto (filtro, campanhas e a prévia de uma linha no computador).
const ESTILO = `
#lobby .aventuras-filtro { display: flex; align-items: center; gap: 0.5rem; margin: 0 0 0.75rem; }
#lobby .aventuras-filtro[hidden] { display: none; }
#lobby .aventuras-filtro .chip-filtro { margin: 0; min-height: var(--toque-fino, 2.25rem); padding: 0 0.7rem; border: 1px solid var(--filete);
  border-radius: 999px; background: transparent; color: var(--tinta); }
#lobby #aventuras-sagas > .aventuras-campanhas-titulo { margin: var(--espaco) 0 0.5rem; font: 400 var(--fs-xl)/1.2 var(--titulo); text-transform: none; letter-spacing: 0; }
#lobby .aventuras-campanhas-titulo[hidden], #lobby .aventuras-campanhas[hidden] { display: none; }
#lobby .aventuras-ver-todas { display: none; margin: 0.6rem 0 0; }
@media (min-width: 64rem) {
  #lobby #aventuras-painel-jogar[data-porta="tudo"] #aventuras-sagas .carrossel[data-grade] .carrossel-item:nth-child(n+4) { display: none; }
  #lobby #aventuras-painel-jogar[data-porta="tudo"] #aventuras-sagas .aventuras-ver-todas { display: block; }
  #lobby #aventuras-painel-jogar[data-porta="tudo"] #aventuras-sagas #aventuras-campanhas[hidden] + .aventuras-ver-todas { display: none; }
}
`;
if (!document.querySelector("#aventuras-estilo")) {
  const tag = document.createElement("style");
  tag.id = "aventuras-estilo";
  tag.textContent = ESTILO;
  document.head.append(tag);
}

const NOME_DA_PORTA = { missoes: "Missões", guilda: "Guilda", sagas: "Sagas" };
const $ = (sel) => document.querySelector(sel);
let posicaoCampanha = null; // id da campanha no centro do carrossel, para voltar ao mesmo cartão
let desenhadas = null; // a lista do último desenho: o carrossel só monta de novo quando ela muda

export function escolherPorta(porta) {
  const nova = NOME_DA_PORTA[porta] ? porta : "tudo";
  const mudou = nova !== aventurasPorta;
  aventurasPorta = nova;
  $("#aventuras-painel-jogar").dataset.porta = nova;
  document.querySelectorAll("#aventuras-portas .aventura-porta").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.porta === nova)));
  $("#aventuras-filtro").hidden = nova === "tudo";
  $("#aventuras-filtro-nome").textContent = NOME_DA_PORTA[nova] || "";
  $("#prep-titulo").textContent = nova === "guilda" ? "Contratos da Guilda" : nova === "missoes" ? "Missões" : "Missões e contratos";
  if (mudou) {
    // O carrossel monta de novo com os cartões da porta (montar centraliza o cartão inicial).
    const host = $("#prep-catalogo");
    if (host) host.replaceChildren();
    renderizarCatalogoMissoes();
  }
}

function rolarAte(sel) {
  const alvo = $(sel);
  if (alvo && alvo.scrollIntoView) alvo.scrollIntoView({ block: "start", behavior: "smooth" });
}

document.querySelectorAll("#aventuras-portas .aventura-porta").forEach((botao) => botao.addEventListener("click", () => {
  escolherPorta(botao.getAttribute("aria-pressed") === "true" ? "tudo" : botao.dataset.porta);
  if (aventurasPorta !== "tudo") rolarAte(botao.dataset.porta === "sagas" ? "#aventuras-sagas" : "#aventuras-preparar");
}));
$("#aventuras-filtro-limpar").addEventListener("click", () => escolherPorta("tudo"));
document.querySelectorAll("[data-porta-ir]").forEach((botao) => botao.addEventListener("click", () => {
  escolherPorta(botao.dataset.portaIr);
  rolarAte("#aventuras-portas");
}));
$("#aventuras-heroi-select").addEventListener("change", (evento) => selecionarPersonagem(evento.target.value));

// Tudo o que depende dos dados (catálogo, sagas, campanhas, herói): o app.js chama a cada carga.
export function atualizar() {
  heroi();
  portas();
  campanhas();
  escolherPorta(aventurasPorta);
}

// Contagem e selo "Em andamento" de cada porta, tirados do mesmo catálogo que a vitrine mostra.
function portas() {
  const missoes = missoesCatalogo || [];
  const sagas = sagasDasCampanhas || [];
  const daPorta = (porta) => missoes.filter((m) => portaDaMissao(m) === porta);
  const andamento = (lista) => lista.some((m) => resumoMissao(m).status === "andamento");
  const plural = (n, um, varios) => n + " " + (n === 1 ? um : varios);
  const textos = {
    missoes: plural(daPorta("missoes").length, "missão", "missões"),
    guilda: plural(daPorta("guilda").length, "contrato", "contratos"),
    sagas: [plural(sagas.length, "saga", "sagas"),
      campanhasDoGrupo.length ? plural(campanhasDoGrupo.length, "campanha", "campanhas") : ""].filter(Boolean).join(" · "),
  };
  const ativos = {
    missoes: andamento(daPorta("missoes")),
    guilda: andamento(daPorta("guilda")),
    sagas: sagas.some((x) => resumoSaga(x).status === "andamento") || campanhasDoGrupo.some((c) => c.status === "andamento"),
  };
  Object.keys(textos).forEach((porta) => {
    $('[data-conta="' + porta + '"]').textContent = textos[porta];
    $('[data-selo="' + porta + '"]').hidden = !ativos[porta];
  });
}

// "Jogando com <herói>" (com um herói só, vira só a frase). Sem herói, Para jogar mostra só o convite para criar um.
function heroi() {
  const select = $("#aventuras-heroi-select");
  const ativas = (fichasAtuais || []).filter((f) => !f.adormecido);
  const tem = Boolean(ativas.length && cidadePersonagemId);
  $("#aventuras-painel-jogar").toggleAttribute("data-sem-heroi", !tem);
  $("#jogar-vazio").hidden = tem;
  $("#aventuras-heroi").hidden = !ativas.length;
  select.replaceChildren(...ativas.map((f) => {
    const o = document.createElement("option");
    o.value = f.id;
    o.textContent = (f.rotulo || f.nome) + " · nível " + (f.nivel || 1);
    return o;
  }));
  if (cidadePersonagemId) select.value = cidadePersonagemId;
  selecaoUnica(select);
  const frase = select.nextElementSibling;
  if (frase && frase.classList.contains("selecao-unica") && select.options.length === 1) frase.textContent = "Jogando com " + select.options[0].textContent;
}

// Campanhas em grupo: um carrossel (21 campanhas em lista viravam uma página de 8.000 px no celular).
function campanhas() {
  const host = $("#aventuras-campanhas");
  const lista = campanhasDoGrupo || [];
  host.hidden = $("#aventuras-campanhas-titulo").hidden = !lista.length;
  if (!lista.length || !window.rpgCarrossel) { host.replaceChildren(); return; }
  if (lista === desenhadas && host.childElementCount) return;
  desenhadas = lista;
  const abrir = (c) => () => {
    irParaTela("grupo");
    if (window.rpgGrupo && rpgGrupo.focar) rpgGrupo.focar(c.id);
  };
  const itens = rpgCarrossel.ordenar(lista.map((c, ordem) => ({ c, ordem, status: c.status || "disponivel",
    rank: c.rank || null, rankMinimo: c.rankMinimo || null, nivel: c.nivel || null, faltam: c.faltam || [] })));
  itens.forEach((item) => {
    const c = item.c;
    item.titulo = c.titulo;
    item.elemento = rpgCarrossel.carta({
      titulo: c.titulo,
      antes: "Campanha · " + (c.lugar || ""),
      banner: c.banner,
      status: item.status,
      rank: item.rank,
      rankMinimo: item.rankMinimo,
      faltam: item.faltam,
      numeros: [c.atos > 1 ? c.atos + " noites" : "1 noite", c.jogadores ? c.jogadores.min + " a " + c.jogadores.max + " jogadores" : ""],
      acao: item.status === "bloqueada" ? null
        : { texto: item.status === "andamento" ? "Entrar na mesa" : "Abrir sala", aoClicar: abrir(c) },
    });
    item.elemento.classList.add("carta-campanha");
  });
  const caixa = document.createElement("div");
  caixa.className = "campanha-carrossel";
  host.replaceChildren(caixa);
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  const rankHeroi = ficha && ficha.ficha && ficha.ficha.guilda ? ficha.ficha.guilda.rank : null;
  const salvo = itens.findIndex((x) => x.c.id === posicaoCampanha);
  rpgCarrossel.montar(caixa, {
    rotulo: "Campanhas em grupo",
    itens,
    inicio: salvo >= 0 ? salvo : rpgCarrossel.indiceInicial(itens, rankHeroi),
    aoMudar: (i) => { posicaoCampanha = itens[i].c.id; },
  });
}
