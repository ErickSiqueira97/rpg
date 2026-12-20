// Fase 4.1 (Unificação): o painel Aventuras, a parte que só baixa quando ele abre (a primeira tela é Heróis).
// - Para jogar tem três seções: Missões e contratos, Sagas e Campanhas em grupo. A contagem mora no título de cada uma.
// - Busca e filtro no topo da seção: a busca por nome leva o carrossel direto ao cartão; rank (e, nas missões, o
//   tipo) estreita o baralho. O baralho de cada seção vem de aventurasBaralho (app.js e campanhas(), aqui).
// - Um aviso só da Prova da Guilda, no topo, somando o que ela libera nas três seções.
// - "Jogando com <herói>": o catálogo e o progresso são do herói escolhido; trocar aqui é escolher na lista de Heróis.
// - As campanhas em grupo num carrossel como o das sagas, com o selo "Campanha". A lista e o que o rank abre vêm de
//   /api/aventuras; o andamento, das mesas da conta.
// - "Abrir mesa": o único caminho para chamar o grupo, de missão, contrato, ato de saga ou campanha.
// Usa o que o app.js deixa no escopo global: mesasDaConta, fichasAtuais, cidadePersonagemId, aventurasFiltro,
// aventurasBaralho, noFiltro, portaDaMissao, FALTA_PROVA, irAGuilda,
// selecionarPersonagem, selecaoUnica, api, say e rpgConfirmar.

// O estilo que só serve com o painel aberto: busca e filtro, o bloco da missão, os detalhes e as mesas em grupo.
const ESTILO = `
#lobby .secao-conta { font: 600 var(--fs-md)/1 var(--texto); color: var(--tinta-suave); font-variant-numeric: lining-nums; letter-spacing: 0; }
#lobby .achar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin: 0 0 0.75rem; }
#lobby .achar > * { margin: 0; min-height: var(--toque, 2.75rem); }
#lobby .achar > input { flex: 1 1 9rem; min-width: 0; }
#lobby .achar > input:has(~ select ~ select) { flex-basis: 100%; }
#lobby .achar > input + select:nth-last-child(2) { flex: 0 0 auto; }
#lobby .achar > select { flex: 1 1 0; width: auto; min-width: 0; text-overflow: ellipsis; }
#lobby .achar > p { flex: 1 1 100%; display: flex; flex-wrap: wrap; align-items: center; gap: 0 0.75rem; color: var(--tinta-suave); }
#lobby .achar > p:empty { display: none; }
#lobby .achar > p > button { margin: 0; min-height: var(--toque, 2.75rem); }
#lobby .carrossel-bloco { grid-column: 1 / -1; min-width: 0; }
#lobby #prep-bloco { display: grid; column-gap: 1.5rem; margin: 0; }
#lobby #prep-bloco[hidden] { display: none; }
#lobby #prep-bloco > * { margin: 0 0 0.75rem; min-width: 0; max-width: none; }
#lobby #prep-objetivo { font: italic var(--fs-lg)/1.45 var(--titulo-italico); }
#lobby #missao-detalhe > p { margin: 0 0 0.4rem; }
#lobby #missao-detalhe > ol { margin: 0; }
#lobby #prep-bloco .mp-quadro { box-shadow: none; }
#lobby #prep-bloco :is(.mp-contador-g, .mp-rotulo, .mp-plaqueta) { display: none; }
#lobby #aventuras-aviso-prova[hidden] { display: none; }
#lobby #prep-mapa-tela { justify-self: start; }
#lobby #prep-mapa-tela[hidden], #lobby #prep-mapa:empty { display: none; }
#lobby #prep-bloco .prep-dificuldade { padding: 0; border: 0; }
#lobby #prep-bloco .prep-dificuldade legend { padding: 0 0 0.4rem; }
#lobby #prep-bloco .prep-dif-regra { margin-top: 0.5rem; }
#lobby #prep-bloco[data-estado]:not([data-estado=""]) .prep-dificuldade, #lobby #prep-bloco[data-estado="bloqueada"] .prep-acao { display: none; }
#lobby .prep-acao { display: flex; gap: 0.6rem; }
#lobby .prep-acao > button { flex: 1 1 auto; margin: 0; min-height: var(--toque, 2.75rem); padding-inline: 0.5rem; }
#lobby #aventuras-painel-jogar :is(.saga-detalhe, .grupo-detalhe) > .saga-cartao { margin: 0 0 var(--espaco); padding: 0; border: 0; background: none; box-shadow: none; }
/* Na grade do computador, a ponta dourada diz de qual cartão da linha é o bloco. */
#lobby .carrossel-trilho > .carrossel-bloco:not([hidden]) { position: relative; border-top: 2px solid var(--ouro); padding-top: 1.1rem; }
#lobby .carrossel-trilho > .carrossel-bloco::before { content: ""; position: absolute; top: -0.5rem; left: calc(var(--coluna, 0) * 100%); width: 0.85rem; height: 0.85rem; background: var(--ouro); transform: translateX(-50%) rotate(45deg); }
@media (max-width: 47.99rem) { #lobby #aventuras-aviso-prova { flex-wrap: nowrap; } #lobby #aventuras-aviso-prova > p { flex: 1 1 0; } }
@media (min-width: 48rem) {
  #lobby .achar > input, #lobby .achar > input:has(~ select ~ select) { flex: 0 1 22rem; }
  #lobby .achar > select { flex: 0 0 auto; }
  #lobby .achar > p { flex: 1 1 auto; }
  #lobby #prep-bloco { grid-template-columns: minmax(0, 36rem) minmax(0, 24rem); grid-auto-rows: max-content; align-items: start; }
  #lobby #prep-bloco > * { grid-column: 1; }
  #lobby #prep-bloco > #prep-mapa { grid-column: 2; grid-row: 1 / span 5; }
  #lobby #prep-bloco > #prep-mapa-tela { grid-column: 2; grid-row: 6; }
  #lobby .prep-acao > button { flex: 0 0 auto; padding-inline: 1.4rem; }
}
#lobby .mesas-lista { display: grid; margin: 0; padding: 0; list-style: none; }
#lobby .mesa-linha { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1rem; margin: 0; padding: 0.75rem 0; border-bottom: 1px solid var(--filete); }
#lobby .mesa-linha-info { flex: 1 1 14rem; min-width: 0; }
#lobby .mesa-linha-info > * { margin: 0; overflow-wrap: anywhere; }
#lobby .mesa-linha-info h4 { font: 400 var(--fs-xl)/1.2 var(--titulo); text-transform: none; letter-spacing: 0; }
#lobby .mesa-linha-acoes { display: flex; flex-wrap: wrap; gap: 0.5rem; }
#lobby .mesa-linha-acoes > * { flex: 1 1 auto; margin: 0; min-height: 2.75rem; }
#lobby .mesa-codigo { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0.4rem 0.5rem; margin: 1rem 0 0; padding: 0; border: 0; background: none; box-shadow: none; }
#lobby .mesa-codigo label { grid-column: 1 / -1; margin: 0; }
#lobby .mesa-codigo :is(input, button) { margin: 0; min-height: 2.75rem; width: 100%; }
@media (max-width: 40rem) { #lobby .mesa-linha-acoes { flex: 1 1 100%; } }
@media (min-width: 48rem) { #lobby .mesa-codigo { max-width: 30rem; margin-inline: auto; } }
#lobby .mesa-erro { margin: 0 0 0.75rem; color: var(--carmim-texto, var(--carmim)); text-align: center; }
#lobby .mesa-erro[hidden] { display: none; }
#lobby .mesa-erro p { margin: 0 0 0.5rem; }
`;
if (!document.querySelector("#aventuras-estilo")) {
  const tag = document.createElement("style");
  tag.id = "aventuras-estilo";
  tag.textContent = ESTILO;
  document.head.append(tag);
}

const $ = (sel) => document.querySelector(sel);
let posicaoCampanha = null; // id da campanha no centro do carrossel, para voltar ao mesmo cartão
let desenhadas = ""; // o que o último desenho mostrava: o carrossel só monta de novo quando muda
let campanhasDoGrupo = []; // /api/aventuras, com o que o rank do herói escolhido abre
let chaveDaCarga = null; // herói e rank da última carga

// ------------------------------------------------------------------ seções: contagem, busca e filtro
const SECOES = {
  missoes: { caixa: "#aventuras-preparar", nome: ["missão", "missões"], no: "Missões e contratos" },
  sagas: { caixa: "#aventuras-sagas", nome: ["saga", "sagas"], no: "Sagas" },
  campanhas: { caixa: "#aventuras-grupo", nome: ["campanha", "campanhas"], no: "Campanhas em grupo" },
};
const semAcento = (texto) => String(texto || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

// Leva à seção ("guilda" é o mesmo baralho das missões; o cartão da Prova quem escolhe é o irAGuilda).
export function mostrarSecao(secao) {
  const alvo = $((SECOES[secao] || SECOES.missoes).caixa);
  if (alvo.scrollIntoView) alvo.scrollIntoView({ block: "start" });
}

function montarBusca(chave) {
  const s = SECOES[chave];
  const titulo = $(s.caixa + " > h3");
  s.conta = no("small", "secao-conta");
  titulo.append(" ", s.conta);
  s.campo = no("input");
  s.campo.type = "search";
  s.campo.placeholder = "Buscar pelo nome";
  s.campo.setAttribute("aria-label", "Buscar " + s.nome[0] + " pelo nome");
  s.campo.autocomplete = "off";
  s.campo.enterKeyHint = "search";
  s.aviso = no("p");
  s.aviso.setAttribute("role", "status");
  s.filtros = (chave === "missoes" ? ["rank", "tipo"] : ["rank"]).map((qual) => {
    const select = no("select");
    select.dataset.filtro = qual;
    select.setAttribute("aria-label", (qual === "rank" ? "Filtrar por rank: " : "Filtrar por tipo: ") + s.no);
    select.addEventListener("change", () => {
      aventurasFiltro[chave][qual] = select.value;
      s.campo.value = "";
      s.aviso.replaceChildren();
      aventurasBaralho[chave].desenhar();
    });
    return select;
  });
  let espera = null;
  s.campo.addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(() => buscar(chave, 0), 200); });
  s.campo.addEventListener("keydown", (evento) => {
    if (evento.key !== "Enter") return;
    evento.preventDefault();
    clearTimeout(espera);
    buscar(chave, 0);
    s.campo.blur(); // fecha o teclado do celular, que cobria o cartão
    s.campo.scrollIntoView({ block: "start" });
  });
  const barra = no("div", "achar");
  barra.setAttribute("role", "search");
  barra.setAttribute("aria-label", s.no);
  barra.append(s.campo, ...s.filtros, s.aviso);
  titulo.after(barra);
}

function achados(itens, texto) {
  const palavras = semAcento(texto).split(/\s+/).filter(Boolean);
  return palavras.length ? itens.filter((x) => palavras.every((p) => semAcento(x.titulo).includes(p))) : [];
}

// Leva ao cartão. Fora do baralho filtrado, o filtro sai da frente: achar vale mais que filtrar.
function irAoCartao(chave, id) {
  const b = aventurasBaralho[chave];
  const i = b.visiveis.findIndex((x) => x.id === id);
  if (i >= 0) { b.ir(i, true); return; }
  aventurasFiltro[chave] = {};
  b.guardar(id);
  b.desenhar();
}

// O cartão n da busca; com mais de um, "Próxima" passa ao seguinte. Sem nenhum aqui, aponta a seção que tem.
function buscar(chave, n) {
  const s = SECOES[chave];
  const b = aventurasBaralho[chave];
  const texto = s.campo.value.trim();
  s.aviso.replaceChildren();
  if (!texto || !b) return;
  const lista = achados(b.visiveis, texto).length ? achados(b.visiveis, texto) : achados(b.todos, texto);
  if (lista.length) {
    irAoCartao(chave, lista[n].id);
    if (lista.length > 1) s.aviso.append(no("span", "", (n + 1) + " de " + lista.length + " com esse nome"), botaoDaBusca("Próxima", () => buscar(chave, (n + 1) % lista.length)));
    return;
  }
  s.aviso.append(no("span", "", "Nenhuma " + s.nome[0] + " com esse nome."));
  const outra = Object.keys(SECOES).find((k) => k !== chave && aventurasBaralho[k] && achados(aventurasBaralho[k].todos, texto).length);
  if (outra) {
    s.aviso.append(botaoDaBusca("Ver em " + SECOES[outra].no, () => {
      SECOES[outra].campo.value = texto;
      s.campo.value = "";
      s.aviso.replaceChildren();
      mostrarSecao(outra);
      buscar(outra, 0);
    }));
  }
}

function botaoDaBusca(texto, aoClicar) {
  const b = no("button", "link", texto);
  b.type = "button";
  b.addEventListener("click", aoClicar);
  return b;
}

function opcoes(select, valor, lista) {
  const chave = JSON.stringify(lista);
  if (select.dataset.opcoes !== chave) {
    select.dataset.opcoes = chave;
    select.replaceChildren(...lista.map(([v, texto]) => { const o = no("option", "", texto); o.value = v; return o; }));
  }
  select.value = valor || "";
}

// Contagem no título ("8 de 43" com filtro) e as opções de cada filtro, com quantas há em cada uma.
function secoes() {
  Object.keys(SECOES).forEach((chave) => {
    const s = SECOES[chave];
    const b = aventurasBaralho[chave];
    if (!b) return;
    const f = aventurasFiltro[chave];
    s.conta.textContent = b.visiveis.length === b.todos.length ? b.todos.length : b.visiveis.length + " de " + b.todos.length;
    const doTipo = f.tipo ? b.todos.filter((x) => portaDaMissao(x.m) === f.tipo) : b.todos;
    opcoes(s.filtros[0], f.rank, [["", "Todos os ranks"], ...rpgCarrossel.RANKS
      .map((r) => [r, doTipo.filter((x) => (x.rank || "E") === r).length]).filter(([r, n]) => n || r === f.rank).map(([r, n]) => [r, "Rank " + r + " (" + n + ")"])]);
    if (s.filtros[1]) {
      const do_ = (tipo) => b.todos.filter((x) => portaDaMissao(x.m) === tipo).length;
      opcoes(s.filtros[1], f.tipo, [["", "Todos os tipos"], ["missoes", "Missões (" + do_("missoes") + ")"], ["guilda", "Contratos (" + do_("guilda") + ")"]]);
    }
  });
}

// Aviso único do bloqueio pela Prova (UX5-02, R3): uma linha no topo em vez de uma por seção. Some quando nada
// espera por ela.
function avisoDaProva() {
  const partes = Object.keys(SECOES).map((chave) => {
    const n = ((aventurasBaralho[chave] || {}).todos || [])
      .filter((x) => x.status === "bloqueada" && (x.faltam || (x.m || {}).faltam || []).includes(FALTA_PROVA)).length;
    return n ? n + " " + SECOES[chave].nome[n === 1 ? 0 : 1] : "";
  }).filter(Boolean);
  let aviso = $("#aventuras-aviso-prova");
  if (!aviso) {
    aviso = no("div", "aviso-prova");
    aviso.id = "aventuras-aviso-prova";
    const ir = no("button", "botao-contorno aviso-prova-ir", "Ir à Prova");
    ir.type = "button";
    ir.addEventListener("click", () => irAGuilda().catch((erro) => say(erro.message)));
    aviso.append(no("p", "aviso-prova-texto"), ir);
    $("#aventuras-preparar").before(aviso);
  }
  aviso.hidden = !partes.length;
  aviso.firstChild.textContent = "Faça a Prova da Guilda para liberar " + partes.join(", ").replace(/, ([^,]*)$/, " e $1") + ".";
}

$("#aventuras-heroi-select").addEventListener("change", (evento) => selecionarPersonagem(evento.target.value));

// Tudo o que depende dos dados (catálogo, sagas, campanhas, herói): o app.js chama a cada carga.
export function atualizar() {
  heroi();
  campanhas();
  secoes();
  avisoDaProva();
  carregarCampanhasDoGrupo();
}

// Troca de herói ou de rank (a Prova, por exemplo) pede a lista de novo; o resto das cargas reaproveita.
function carregarCampanhasDoGrupo() {
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  const guilda = ficha ? ficha.guilda || (ficha.ficha && ficha.ficha.guilda) || null : null;
  const chave = JSON.stringify([ficha ? ficha.id : "", guilda]);
  if (chave === chaveDaCarga) return;
  chaveDaCarga = chave;
  api("/api/aventuras" + (ficha ? "?personagemId=" + encodeURIComponent(ficha.id) : "")).then((d) => {
    if (chave !== chaveDaCarga) return; // trocou de herói enquanto a resposta viajava
    campanhasDoGrupo = d.campanhas || [];
    campanhas();
    secoes();
    avisoDaProva();
  }).catch((erro) => {
    if (chave === chaveDaCarga) chaveDaCarga = null; // a próxima atualização tenta de novo
    say(erro.message);
  });
}

// A mesa aberta (sala de espera ou em jogo) desta conta para um roteiro, se houver.
function mesaAberta(id) {
  return (mesasDaConta || []).find((m) => m.historiaId === id && m.meuEstado === "aceito" && (m.estado === "lobby" || m.estado === "ativo")) || null;
}

function statusDaCampanha(c) {
  if (mesaAberta(c.id)) return "andamento";
  if (c.liberada === false) return "bloqueada";
  return (mesasDaConta || []).some((m) => m.historiaId === c.id && m.estado === "encerrado" && m.resultado === "vitoria") ? "concluida" : "disponivel";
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

function no(tag, classe, texto) {
  const n = document.createElement(tag);
  if (classe) n.className = classe;
  if (texto != null) n.textContent = texto;
  return n;
}

function textoRecompensa(r, soItens) {
  const itens = ((r || {}).itens || []).filter(Boolean);
  return (soItens ? itens : [r && r.xp ? r.xp + " XP" : "", r && r.runas ? r.runas + " Runas" : "", ...itens]).filter(Boolean).join(" + ");
}

// Detalhes embaixo do cartão, só o que ele não diz: objetivo, duração e as noites (a recompensa, se já concluída, quando o
// cartão mostra só o que foi ganho).
function detalheDaCampanha({ c, status }) {
  const card = no("article", "saga-cartao grupo-detalhe-cartao");
  if (c.objetivo) card.append(no("p", "saga-premissa", c.objetivo));
  if (c.duracao) card.append(no("p", "muted", "Duração: " + c.duracao + "."));
  const recompensa = status === "concluida" && textoRecompensa(c.recompensa, false);
  if (recompensa) card.append(no("p", "muted", "Recompensa da primeira vez (somando as noites): " + recompensa + "."));
  if (c.recompensa && c.recompensa.epicoTexto) card.append(no("p", "muted", c.recompensa.epicoTexto));
  const noites = no("ol", "saga-atos saga-checklist");
  noites.setAttribute("aria-label", "Noites da campanha");
  (c.listaAtos || []).forEach((a, i) => {
    const li = no("li", "saga-ato");
    li.dataset.estado = "disponivel";
    const cabeca = no("div", "saga-ato-cabeca");
    cabeca.append(no("span", "saga-ato-numero", "Noite " + (i + 1)), no("strong", "saga-ato-titulo", a.titulo));
    li.append(cabeca);
    if (a.resumo) li.append(no("p", "saga-ato-resumo", a.resumo));
    noites.append(li);
  });
  card.append(noites);
  return card;
}

// Campanhas em grupo: um carrossel (21 campanhas em lista viravam uma página de 8.000 px no celular).
function campanhas() {
  const host = $("#aventuras-campanhas");
  const lista = campanhasDoGrupo;
  $("#aventuras-grupo").hidden = !lista.length;
  if (!lista.length || !window.rpgCarrossel) { host.replaceChildren(); desenhadas = ""; return; }
  const todos = rpgCarrossel.ordenar(lista.map((c, ordem) => ({ id: c.id, titulo: c.titulo, c, ordem, mesa: mesaAberta(c.id), status: statusDaCampanha(c),
    rank: c.rank || null, rankMinimo: c.rankMinimo || null, nivel: c.nivel || null, faltam: c.faltam || [] })));
  const itens = noFiltro("campanhas", todos);
  const chave = JSON.stringify(itens.map((x) => [x.c.id, x.status, x.faltam, x.mesa && [x.mesa.id, x.mesa.estado]]));
  if (chave === desenhadas && host.childElementCount) return;
  desenhadas = chave;
  const caixa = no("div", "campanha-carrossel");
  const detalhe = no("div", "grupo-detalhe carrossel-bloco");
  detalhe.id = "campanha-detalhe";
  detalhe.hidden = true;
  let aberto = null;
  const mostrarDetalhe = (i) => {
    aberto = i;
    detalhe.hidden = i == null;
    detalhe.replaceChildren(...(i == null ? [] : [detalheDaCampanha(itens[i])]));
    itens.forEach((x, k) => {
      const b = x.elemento.querySelector(".carta-detalhes");
      if (b) b.setAttribute("aria-expanded", String(k === i));
    });
  };
  itens.forEach((item, i) => {
    const c = item.c;
    const recompensa = textoRecompensa(c.recompensa, item.status === "concluida");
    let acao = null;
    if (item.mesa) acao = { texto: item.mesa.estado === "ativo" ? "Entrar na mesa" : "Ir para a sala", aoClicar: () => irAMesa(item.mesa.id) };
    else if (item.status !== "bloqueada") acao = { texto: item.status === "concluida" ? "Jogar de novo" : "Abrir mesa", aoClicar: () => abrirMesa(c.id, c.titulo) };
    item.elemento = rpgCarrossel.carta({
      titulo: c.titulo,
      antes: "Campanha · " + (c.lugar || ""),
      banner: c.banner,
      status: item.status,
      rank: item.rank,
      rankMinimo: item.rankMinimo,
      faltam: item.faltam,
      desbloquear: null, // o caminho até a Prova fica num aviso único no topo da tela
      numeros: [c.nivel ? "Nível " + c.nivel : "", c.atos > 1 ? c.atos + " noites" : "1 noite",
        c.jogadores ? c.jogadores.min + " a " + c.jogadores.max + " jogadores" : ""],
      linhas: [c.chefe ? "Chefe final: " + c.chefe : "",
        recompensa ? (item.status === "concluida" ? "Você ganhou: " : "Recompensa: ") + recompensa : ""],
      acao,
      detalhes: () => {
        if (aberto === i) { mostrarDetalhe(null); return; }
        mostrarDetalhe(i);
        detalhe.scrollIntoView({ block: "nearest", behavior: "smooth" });
      },
      detalhesId: "campanha-detalhe",
    });
    item.elemento.classList.add("carta-campanha");
  });
  host.replaceChildren(caixa, detalhe);
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  const guilda = ficha ? ficha.guilda || (ficha.ficha && ficha.ficha.guilda) || null : null;
  const salvo = itens.findIndex((x) => x.c.id === posicaoCampanha);
  const carrossel = rpgCarrossel.montar(caixa, {
    rotulo: "Campanhas em grupo",
    itens,
    inicio: salvo >= 0 ? salvo : rpgCarrossel.indiceInicial(itens, guilda ? guilda.rank : null),
    aoMudar: (i) => {
      posicaoCampanha = itens[i].c.id;
      if (aberto != null) mostrarDetalhe(i);
      acomodar();
    },
  });
  // No computador a grade mostra uma linha e "Ver todas (21)".
  const acomodar = rpgCarrossel.umaLinha(caixa, { bloco: detalhe });
  aventurasBaralho.campanhas = { todos, visiveis: itens, ir: carrossel.ir, guardar: (id) => { posicaoCampanha = id; },
    desenhar: () => { desenhadas = ""; campanhas(); secoes(); } };
}

Object.keys(SECOES).forEach(montarBusca);

// ------------------------------------------------------------------ abrir mesa
function irAMesa(id) {
  return rpgGrupo.abrir(id).catch((erro) => say(erro.message));
}

// O erro aparece na página, no meio da tela: a linha de status do topo fica fora da vista de quem rolou.
function erroDaMesa(texto, atalho) {
  const caixa = $("#mesa-erro");
  caixa.replaceChildren(no("p", "", texto));
  if (atalho) {
    const b = no("button", "botao-contorno", atalho.texto);
    b.type = "button";
    b.addEventListener("click", atalho.aoClicar);
    caixa.append(b);
  }
  caixa.hidden = !texto;
  if (!texto) return;
  say(texto);
  caixa.scrollIntoView({ block: "center" });
}

// Missão, contrato, ato de saga ou campanha: abre a sala de espera; o convite é feito lá dentro (amigos ou código).
export async function abrirMesa(id, titulo) {
  erroDaMesa("");
  const aberta = mesaAberta(id);
  if (aberta) { await irAMesa(aberta.id); return; }
  if (!cidadePersonagemId) { erroDaMesa("Crie ou acorde um herói na aba Heróis para abrir uma mesa."); return; }
  const ok = await rpgConfirmar({
    titulo: "Abrir esta mesa?",
    texto: "“" + titulo + "”. Na sala você chama amigos com 1 clique ou manda um código. Sala sem ninguém por 30 minutos fecha sozinha.",
    confirmar: "Abrir a mesa",
    cancelar: "Voltar",
  });
  if (!ok) return;
  try {
    const d = await api("/api/grupos", { method: "POST", body: JSON.stringify({ historiaId: id, personagemId: cidadePersonagemId, convidados: [] }) });
    await rpgGrupo.abrir(d.id);
    say("Sala aberta. Chame o grupo.");
  } catch (erro) {
    let atalho = null;
    if (erro.data && erro.data.codigo === "mesas_abertas") {
      // Uma mesa ativa por vez: em vez de travar, leva para a mesa atual (a sala dele, em jogo ou pausada).
      await rpgGrupo.carregar().catch(() => {});
      const minha = mesasDaConta.find((m) => m.estado !== "encerrado" && m.meuEstado === "aceito");
      if (minha) atalho = { texto: minha.estado === "lobby" && minha.anfitriao ? "Ir para minha sala aberta" : "Ir para a mesa atual", aoClicar: () => irAMesa(minha.id) };
    }
    erroDaMesa(erro.message || "Não deu para abrir a mesa. Tente de novo.", atalho);
  }
}
