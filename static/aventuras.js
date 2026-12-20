// Fase 4.1 (Unificação): o painel Aventuras, a parte que só baixa quando ele abre (a primeira tela é Heróis).
// - Portas-filtro de Para jogar: Missões, Guilda e Sagas, com a contagem e o selo "Em andamento"; tocar na porta
//   aberta (ou no "Tudo ×") volta para tudo. O filtro do catálogo de missões em si fica no app.js (aventurasPorta).
// - "Jogando com <herói>": o catálogo e o progresso são do herói escolhido; trocar aqui é escolher na lista de Heróis.
// - As campanhas em grupo dentro da porta Sagas, num carrossel como o das sagas, com o selo "Campanha" (Fase
//   4.2+4.4: a aba Campanha saiu). A lista e o que o rank abre vêm de /api/aventuras; o andamento, das mesas da conta.
// - "Abrir mesa": o único caminho para chamar o grupo, de missão, contrato, ato de saga ou campanha.
// Usa o que o app.js deixa no escopo global: missoesCatalogo, sagasDasCampanhas, mesasDaConta, fichasAtuais,
// cidadePersonagemId, aventurasPorta, portaDaMissao, resumoMissao, resumoSaga, renderizarCatalogoMissoes,
// selecionarPersonagem, selecaoUnica, api, say e rpgConfirmar.

// O estilo que só serve com o painel aberto: o filtro, as campanhas e as mesas em grupo.
const ESTILO = `
#lobby .aventuras-filtro { display: flex; align-items: center; gap: 0.5rem; margin: 0 0 0.75rem; }
#lobby .aventuras-filtro[hidden] { display: none; }
#lobby .aventuras-filtro .chip-filtro { margin: 0; min-height: var(--toque-fino, 2.25rem); padding: 0 0.7rem; border: 1px solid var(--filete);
  border-radius: 999px; background: transparent; color: var(--tinta); }
#lobby #aventuras-sagas > .aventuras-campanhas-titulo { margin: var(--espaco) 0 0.5rem; font: 400 var(--fs-xl)/1.2 var(--titulo); text-transform: none; letter-spacing: 0; }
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
#lobby .aventuras-campanhas-titulo[hidden], #lobby .aventuras-campanhas[hidden] { display: none; }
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
let desenhadas = ""; // o que o último desenho mostrava: o carrossel só monta de novo quando muda
let campanhasDoGrupo = []; // /api/aventuras, com o que o rank do herói escolhido abre
let chaveDaCarga = null; // herói e rank da última carga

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
$("#aventuras-heroi-select").addEventListener("change", (evento) => selecionarPersonagem(evento.target.value));

// Tudo o que depende dos dados (catálogo, sagas, campanhas, herói): o app.js chama a cada carga.
export function atualizar() {
  heroi();
  portas();
  campanhas();
  escolherPorta(aventurasPorta);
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
    portas();
    campanhas();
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
    sagas: sagas.some((x) => resumoSaga(x).status === "andamento") || campanhasDoGrupo.some((c) => statusDaCampanha(c) === "andamento"),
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

// Detalhes embaixo do carrossel: objetivo, duração, recompensa e as noites.
function detalheDaCampanha(c) {
  const card = no("article", "saga-cartao grupo-detalhe-cartao");
  card.append(no("h3", "saga-titulo", c.titulo));
  if (c.objetivo) card.append(no("p", "saga-premissa", c.objetivo));
  if (c.duracao) card.append(no("p", "muted", "Duração: " + c.duracao + "."));
  const recompensa = textoRecompensa(c.recompensa, false);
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
  host.hidden = $("#aventuras-campanhas-titulo").hidden = !lista.length;
  if (!lista.length || !window.rpgCarrossel) { host.replaceChildren(); desenhadas = ""; return; }
  const itens = rpgCarrossel.ordenar(lista.map((c, ordem) => ({ c, ordem, mesa: mesaAberta(c.id), status: statusDaCampanha(c),
    rank: c.rank || null, rankMinimo: c.rankMinimo || null, nivel: c.nivel || null, faltam: c.faltam || [] })));
  const chave = JSON.stringify(itens.map((x) => [x.c.id, x.status, x.faltam, x.mesa && [x.mesa.id, x.mesa.estado]]));
  if (chave === desenhadas && host.childElementCount) return;
  desenhadas = chave;
  const caixa = no("div", "campanha-carrossel");
  const detalhe = no("div", "grupo-detalhe");
  detalhe.id = "campanha-detalhe";
  detalhe.hidden = true;
  let aberto = null;
  const mostrarDetalhe = (i) => {
    aberto = i;
    detalhe.hidden = i == null;
    detalhe.replaceChildren(...(i == null ? [] : [detalheDaCampanha(itens[i].c)]));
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
    item.titulo = c.titulo;
    item.elemento = rpgCarrossel.carta({
      titulo: c.titulo,
      antes: "Campanha · " + (c.lugar || ""),
      banner: c.banner,
      status: item.status,
      rank: item.rank,
      rankMinimo: item.rankMinimo,
      faltam: item.faltam,
      desbloquear: null, // o caminho até a Prova fica num aviso único no topo
      numeros: [c.nivel ? "Nível " + c.nivel : "", c.atos > 1 ? c.atos + " noites" : "1 noite",
        c.jogadores ? c.jogadores.min + " a " + c.jogadores.max + " jogadores" : ""],
      linhas: [c.chefe ? "Chefe final: " + c.chefe : "",
        recompensa ? (item.status === "concluida" ? "Você ganhou: " : "Recompensa: ") + recompensa : ""],
      acao,
      detalhes: () => {
        if (aberto === i) { mostrarDetalhe(null); return; }
        mostrarDetalhe(i);
        detalhe.scrollIntoView({ block: "start", behavior: "smooth" });
      },
      detalhesId: "campanha-detalhe",
    });
    item.elemento.classList.add("carta-campanha");
  });
  host.replaceChildren(caixa, detalhe);
  const ficha = (fichasAtuais || []).find((f) => f.id === cidadePersonagemId);
  const guilda = ficha ? ficha.guilda || (ficha.ficha && ficha.ficha.guilda) || null : null;
  const salvo = itens.findIndex((x) => x.c.id === posicaoCampanha);
  rpgCarrossel.montar(caixa, {
    rotulo: "Campanhas em grupo",
    itens,
    inicio: salvo >= 0 ? salvo : rpgCarrossel.indiceInicial(itens, guilda ? guilda.rank : null),
    aoMudar: (i) => {
      posicaoCampanha = itens[i].c.id;
      if (aberto != null) mostrarDetalhe(i);
    },
  });
  // Aviso único (como na Missão): "Faça a Prova da Guilda para liberar N campanhas" + "Ir à Prova".
  if (window.rpgAvisoDaProva) {
    rpgAvisoDaProva(host, itens.filter((x) => x.status === "bloqueada" && x.faltam.includes("fazer a Prova da Guilda")).length,
      ["campanha", "campanhas"], () => (window.rpgIrAGuilda ? rpgIrAGuilda(cidadePersonagemId) : Promise.resolve()).catch((erro) => say(erro.message)));
  }
  // No computador a grade mostra uma linha e "Ver todas (21)".
  if (rpgCarrossel.umaLinha) rpgCarrossel.umaLinha(caixa);
}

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
