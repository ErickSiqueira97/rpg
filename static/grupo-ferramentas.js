// Campanha em grupo no padrão da missão (pedido da Sasa, 13/12): a sua ficha, a mochila, o mapa da noite e a
// faixa de ideias, como na tela da missão. Baixado só quando a mesa em grupo abre (static/grupo.js).
// Usa o que o app.js deixa no escopo global: api(), say(), inimigosEmCombate(), comArtigo(), rpgFichaAventura,
// rpgInventario, rpgMapa e rpgDesfecho.

const $ = (sel) => document.querySelector(sel);
let mesa = () => null;
let acao = (fn) => fn();

function el(tag, props, filhos) {
  const n = document.createElement(tag);
  Object.assign(n, props || {});
  (filhos || []).forEach((f) => f && n.append(f));
  return n;
}

function meuHeroi(d) {
  const eu = ((d && d.jogadores) || []).find((j) => j.voce);
  return eu && eu.personagemId ? eu.personagemId : "";
}

async function minhaFicha(id = meuHeroi(mesa())) {
  if (!id) throw new Error("Seu herói ainda não está na mesa.");
  const lista = await window.api("/api/personagens");
  const ficha = lista.find((f) => f.id === id);
  if (!ficha) throw new Error("Não achei a ficha do seu herói.");
  return ficha;
}

// Um toque preenche o campo da ação; ela só vale quando você marca pronto (o ritmo da mesa em grupo).
function escreverAcao(texto) {
  const atual = mesa();
  if (atual && atual.minhaAcao && atual.minhaAcao.pronto) {
    window.say("Você já marcou pronto. Desmarque para mudar a ação.");
    return;
  }
  const campo = $("#grupo-texto");
  campo.value = texto;
  campo.dataset.sujo = "1";
  campo.focus();
  campo.setSelectionRange(campo.value.length, campo.value.length);
}

// As mesmas ideias da missão (static/app.js, atualizarAtalhos): combate, decisão final, quem está na cena.
export function ideiasDaCena(mundo) {
  const inimigos = typeof window.inimigosEmCombate === "function" ? window.inimigosEmCombate(mundo) : [];
  const artigo = (i) => (typeof window.comArtigo === "function" ? window.comArtigo(i) : (i && i.nome) || "o inimigo");
  const golpe = mundo.golpe && mundo.golpe.texto ? mundo.golpe.texto : "com a minha arma";
  const ideias = [];
  const desfecho = window.rpgDesfecho;
  if (!inimigos.length && desfecho && desfecho.ideias(mundo).length) {
    desfecho.ideias(mundo).forEach((i) => ideias.push({ rotulo: i.rotulo, nota: i.nota || "decisão final", texto: i.texto }));
  } else if (inimigos.length && Array.isArray(mundo.opcoesCombate) && mundo.opcoesCombate.length) {
    const NOTAS = { atacar: "rolagem de ataque", tecnica: "custa PE · rolagem", pocao: "abre a mochila",
      fugir: "teste com CD · a luta pode acabar", negociar: "teste com CD · o inimigo pode aceitar",
      cobertura: "sem gastar a ação · +CA", luz: "sem gastar a ação · mira melhor, mas expõe" };
    mundo.opcoesCombate.forEach((o) => ideias.push({ rotulo: o.rotulo, nota: NOTAS[o.id] || "o motor decide se há teste",
      texto: o.id === "atacar" ? "Ataco " + artigo(inimigos[0]) + " " + golpe + "." : o.texto, mochila: o.id === "pocao" }));
  } else if (inimigos.length) {
    ideias.push({ rotulo: "Atacar " + artigo(inimigos[0]), nota: "rolagem de ataque", texto: "Ataco " + artigo(inimigos[0]) + " " + golpe + "." });
    ideias.push({ rotulo: "Esconder-me", nota: "teste de Furtividade", texto: "Tento me esconder de " + artigo(inimigos[0]) + "." });
  } else {
    const npc = (mundo.npcs || []).find((n) => n && n.nome && n.presente !== false);
    if (npc) ideias.push({ rotulo: "Falar com " + npc.nome, nota: "o motor decide se há teste", texto: "Falo com " + npc.nome + ": " });
    ideias.push({ rotulo: "Observar a cena", nota: "o motor decide se há teste", texto: "Observo o lugar com atenção, procurando o que pode me ajudar." });
    ideias.push({ rotulo: "Andar sem ser visto", nota: "teste de Furtividade", texto: "Avanço com cuidado, tentando não ser notado." });
  }
  return ideias;
}

function desenharIdeias(d) {
  const caixa = $("#grupo-atalhos");
  const lista = caixa.querySelector(".atalhos-lista");
  const mundo = d.meuMundo;
  lista.replaceChildren();
  if (d.estado !== "ativo" || !mundo || (d.minhaAcao && d.minhaAcao.pronto) || Number(mundo.vida) <= 0) {
    caixa.hidden = true;
    return;
  }
  const ideias = ideiasDaCena(mundo);
  ideias.forEach((ideia) => {
    const b = el("button", { type: "button", className: "atalho", title: ideia.rotulo + " (" + ideia.nota + ")" });
    b.setAttribute("aria-label", ideia.rotulo);
    const nota = el("small", { textContent: ideia.nota });
    nota.setAttribute("aria-hidden", "true");
    b.append(el("span", { textContent: ideia.rotulo }), nota);
    b.addEventListener("click", () => (ideia.mochila ? abrirMochila() : escreverAcao(ideia.texto)));
    lista.append(b);
  });
  caixa.hidden = !ideias.length;
}

function dialogoMochila() {
  let dialogo = $("#grupo-mochila");
  if (dialogo) return dialogo;
  dialogo = el("dialog", { id: "grupo-mochila", className: "sheet-drawer gravura" });
  dialogo.setAttribute("aria-labelledby", "grupo-mochila-titulo");
  const fechar = el("button", { type: "button", className: "fechar-x", textContent: "×" });
  fechar.setAttribute("aria-label", "Fechar mochila");
  fechar.addEventListener("click", () => dialogo.close());
  dialogo.append(
    el("header", { className: "sheet-drawer-header" }, [
      el("div", {}, [el("h2", { id: "grupo-mochila-titulo", textContent: "Mochila" }),
        el("p", { className: "muted", textContent: "Usar um item escreve a ação no campo; ela vale quando você marca pronto." })]),
      fechar,
    ]),
    el("div", { id: "grupo-mochila-corpo", style: "padding: 0 1rem 1rem" }),
  );
  document.body.append(dialogo);
  return dialogo;
}

function abrirMochila() {
  return acao(() => abrirMochilaDe(meuHeroi(mesa()), escreverAcao));
}

// Também no duelo (static/duelos.js): a mesma mochila; usar um item escreve a ação no campo da vez.
export async function abrirMochilaDe(personagemId, escrever) {
  {
    const ficha = await minhaFicha(personagemId);
    const inventario = ficha.detalhamento && ficha.detalhamento.inventario;
    if (!window.rpgInventario || !inventario) throw new Error("A mochila não abriu. Tente de novo.");
    const dialogo = dialogoMochila();
    const corpo = $("#grupo-mochila-corpo");
    corpo.replaceChildren();
    window.rpgInventario.renderizar(corpo, {
      inventario,
      titulo: ficha.nome || "",
      // Na mesa em grupo, usar um item é a sua ação da rodada: o texto vai para o campo (vale no pronto).
      acoes: { usar: (nome) => { dialogo.close(); escrever("Uso " + nome + "."); } },
    });
    dialogo.showModal();
  }
}

// A mesma ficha da missão, para qualquer herói seu (mesa em grupo e duelo).
export async function abrirFichaDe(personagemId, mundo) {
  const ficha = await minhaFicha(personagemId);
  if (!window.rpgFichaAventura) throw new Error("A ficha não abriu. Tente de novo.");
  window.rpgFichaAventura(ficha, mundo || null);
}

function abrirFicha() {
  return acao(() => abrirFichaDe(meuHeroi(mesa()), mesa() && mesa().meuMundo));
}

function abrirMapa() {
  const atual = mesa();
  const mundo = atual && atual.meuMundo;
  if (!mundo || !mundo.mapa || !window.rpgMapa) return;
  window.rpgMapa.abrir({
    dados: mundo.mapa,
    reduzirMovimento: window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches,
    // "Seguir para cá" e "Volto para ...": viram a sua ação da rodada, como na missão.
    onAcao: (a) => { if (a && a.texto) { window.rpgMapa.fechar(); escreverAcao(a.texto); } },
  });
}

// Diário, como o da missão: quem você conhece (e quem está na cena agora) e as pistas achadas pela mesa.
function abrirDiario() {
  const atual = mesa();
  const mundo = (atual && atual.meuMundo) || {};
  let dialogo = $("#grupo-diario");
  if (!dialogo) {
    dialogo = el("dialog", { id: "grupo-diario", className: "sheet-drawer gravura" });
    dialogo.setAttribute("aria-labelledby", "grupo-diario-titulo");
    const fechar = el("button", { type: "button", className: "fechar-x", textContent: "×" });
    fechar.setAttribute("aria-label", "Fechar diário");
    fechar.addEventListener("click", () => dialogo.close());
    dialogo.append(el("header", { className: "sheet-drawer-header" }, [el("h2", { id: "grupo-diario-titulo", textContent: "Diário" }), fechar]),
      el("div", { id: "grupo-diario-corpo", style: "padding: 0 1rem 1rem" }));
    document.body.append(dialogo);
  }
  const npcs = (mundo.npcs || []).filter((n) => n && n.nome);
  const pistas = window.rpgPontos ? window.rpgPontos.pistasDoDiario(mundo, true).visiveis : (mundo.pistas || []).map(String);
  const lista = (itens, vazio) => (itens.length ? el("ul", {}, itens.map((t) => el("li", { textContent: t }))) : el("p", { className: "muted", textContent: vazio }));
  $("#grupo-diario-corpo").replaceChildren(
    el("h3", { className: "inv-bloco-titulo", textContent: "Pessoas" }),
    lista(npcs.map((n) => n.nome + (n.papel ? " · " + n.papel : "") + (n.presente === false ? "" : " · na cena")), "Ninguém conhecido ainda."),
    el("h3", { className: "inv-bloco-titulo", textContent: "Pistas achadas" }),
    lista(pistas, "Nenhuma pista ainda. Observar, perguntar e investigar revelam pistas."),
  );
  dialogo.showModal();
}

let ligado = false;
export function ligar(opcoes) {
  mesa = opcoes.mesa;
  acao = opcoes.acao;
  if (ligado) return;
  ligado = true;
  // Ficha, Mochila, Mapa e Diário, nessa ordem no HTML (sem ids, para a primeira tela não engordar).
  const caixa = $("#grupo-ferramentas");
  caixa.addEventListener("click", (evento) => {
    const botao = evento.target.closest("button");
    const abrir = [abrirFicha, abrirMochila, abrirMapa, abrirDiario][[...caixa.children].indexOf(botao)];
    if (abrir) abrir();
  });
}

export function atualizar(d) {
  const emJogo = d.estado === "ativo" || d.estado === "encerrado";
  $("#grupo-ferramentas").hidden = !emJogo || !meuHeroi(d);
  $("#grupo-abrir-mapa").hidden = !(d.meuMundo && d.meuMundo.mapa && window.rpgMapa);
  desenharIdeias(d);
}

// Duelo (static/duelos.js): Ficha e Mochila do seu herói. Usar um item escreve a ação no campo da vez.
export async function cliqueNoDuelo(evento, duelo) {
  const botao = evento.target.closest("button");
  const eu = ((duelo && duelo.lutadores) || []).find((f) => f.voce);
  if (!botao || !eu || !eu.personagemId) return;
  if (!botao.previousElementSibling) {  // o primeiro botão é a Ficha, o segundo a Mochila
    await abrirFichaDe(eu.personagemId, { vida: eu.vida, vidaMax: eu.vidaMax, pe: eu.pe, peMax: eu.peMax });
  } else {
    await abrirMochilaDe(eu.personagemId, (texto) => {
      const campo = $("#duelo-texto");
      campo.value = texto;
      campo.focus();
    });
  }
}
