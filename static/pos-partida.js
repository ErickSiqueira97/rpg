// Pós-partida da Liga Ranqueada (Painel de Rankings, Fase 2): o cartão que aparece depois de uma partida
// ranqueada (duelo ou noite de campanha em grupo) com o +1/−1 Fragmento, a subida ou a queda, o escudo e o Trono.
// Carregado sob demanda por rankings-entrada.js (rpgRankings.posPartida()), só quando o servidor diz que há
// partida não vista. O servidor é o juiz: aqui só se desenha o que /api/rankings/pos-partida devolveu.
// O cartão nasce no estado final; só a vitória anima, por cima (Anime.js Onda 1, item 2b). Com movimento reduzido, nada anima.

const ORIGEM = { duelo: "Duelo ranqueado", mesa: "Campanha ranqueada", decaimento: "Lendas Vivas" };
const LIGAS = ["recruta", "andarilho", "guardiao", "veterano", "mestre", "lendas", "trono"];
const SVG = "http://www.w3.org/2000/svg";

function el(tag, props, filhos) {
  const n = document.createElement(tag);
  Object.entries(props || {}).forEach(([k, v]) => {
    if (v == null) return;
    if (k === "dataset") Object.assign(n.dataset, v);
    else if (k.startsWith("aria") || k === "role") n.setAttribute(k.replace(/^aria([A-Z])/, (_, l) => "aria-" + l.toLowerCase()), v);
    else n[k] = v;
  });
  (filhos || []).forEach((f) => f != null && f !== false && n.append(f));
  return n;
}

function carregarCss() {
  if (document.querySelector("link[data-pos-partida]")) return Promise.resolve();
  return new Promise((pronto) => {
    const link = el("link", { rel: "stylesheet", href: "/static/pos-partida.css?v=5" });
    link.dataset.posPartida = "";
    link.onload = link.onerror = () => pronto();
    document.head.append(link);
  });
}

const reduzido = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function emblema(liga) {
  const id = LIGAS.includes(liga) ? liga : "recruta";
  const img = el("img", { className: "pp-emblema", alt: "", decoding: "async", draggable: false,
    src: "/static/emblemas/" + id + "-256.webp", srcset: "/static/emblemas/" + id + "-256.webp 1x, /static/emblemas/" + id + "-512.webp 2x" });
  img.width = img.height = 256;
  return img;
}

function escudoSvg(cheio) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 20 20");
  svg.setAttribute("class", "pp-escudo" + (cheio ? " pp-escudo-cheio" : ""));
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS(SVG, "path");
  p.setAttribute("d", "M10 1.5 17 4v5.2c0 4.3-3 7.6-7 9.3-4-1.7-7-5-7-9.3V4z");
  svg.append(p);
  return svg;
}

// Barra de pips de uma divisão: n segmentos, os "cheios" acesos. Nas Lendas Vivas não há barra: só o número.
function pips(degrau) {
  const caixa = el("div", { className: "pp-pips", ariaHidden: "true" });
  const total = degrau.fragmentosPorDivisao;
  if (!total) {
    caixa.classList.add("pp-pips-lenda");
    caixa.append(el("span", { className: "pp-lenda-num", textContent: String(degrau.fragmentos) }), el("span", { textContent: " Fragmentos de Lenda" }));
    return caixa;
  }
  for (let i = 0; i < total; i++) caixa.append(el("span", { className: "pp-pip" + (i < degrau.fragmentos ? " pp-pip-cheio" : "") }));
  caixa.append(el("span", { className: "pp-conta", textContent: degrau.fragmentos + "/" + total }));
  return caixa;
}

function titulo(p) {
  if (p.origem === "decaimento") return "7 dias sem ranqueada";
  return p.resultado === "vitoria" ? "Vitória!" : p.resultado === "abandono" ? "Abandono" : "Derrota";
}

function frase(p) {
  if (p.origem === "decaimento") return "As Lendas Vivas cobram presença: −1 Fragmento de Lenda.";
  if (p.escudo === "usou" || p.escudo === "usou_e_ganhou") return "Seu escudo se partiu no lugar do Fragmento.";
  if (p.protecao === "recruta") return "No Recruta da Guilda a derrota não tira Fragmento.";
  if (p.protecao === "chegada") return "Chegada protegida: nas 3 primeiras partidas da liga você não cai.";
  if (p.fragmentos > 0) return fraseGanho(p.fragmentos, p.fragmentos);
  if (p.fragmentos < 0) return "−1 Fragmento";
  return "Nenhum Fragmento mudou.";
}
const fraseGanho = (n, total) => "+" + n + (total > 1 ? " Fragmentos" : " Fragmento");

function selo(p) {
  if (p.subiu === "liga") return { classe: "pp-selo-liga", texto: "Nova liga: " + p.depois.ligaNome + "!" };
  if (p.subiu === "divisao") return { classe: "pp-selo-sobe", texto: "Subiu para " + p.depois.posicaoNome + "!" };
  if (p.caiu === "liga") return { classe: "pp-selo-cai", texto: "Caiu para " + p.depois.ligaNome + "." };
  if (p.caiu === "divisao") return { classe: "pp-selo-cai", texto: "Desceu para " + p.depois.posicaoNome + "." };
  return null;
}

const vitoria = (p) => p.origem !== "decaimento" && p.resultado === "vitoria" && p.fragmentos > 0;

// Barra de Fragmentos do cartão (Fase 1d, "barra 0/2"; Anime.js Onda 1, item 2b): o cartão nasce sempre com o saldo
// do servidor (p.depois), também na troca de divisão. Na vitória sem troca, o segmento que ela trouxe é o que acende.
export function barraInicial(p) {
  const mudou = Boolean(p.subiu || p.caiu || p.antes.posicaoNome !== p.depois.posicaoNome);
  let destaque = null;
  if (p.fragmentos > 0 && !mudou && p.depois.fragmentosPorDivisao && p.depois.fragmentos > 0) destaque = { indice: p.depois.fragmentos - 1, efeito: "acende" };
  return { mudou, degrau: p.depois, destaque };
}

// O que conta na vitória (Lei 5: os dois extremos vêm do servidor). O saldo da barra conta de antes até depois só se
// a divisão é a mesma e a diferença fecha com o delta do servidor; senão (troca de divisão, partida antiga sem o antes
// gravado), o saldo fica parado no final e conta o "+N" da frase, de 0 (nada ganho) até o delta.
export function contagem(p) {
  const mesma = !p.subiu && !p.caiu && p.antes.liga === p.depois.liga && p.antes.posicaoNome === p.depois.posicaoNome;
  if (mesma && p.depois.fragmentos - p.antes.fragmentos === p.fragmentos) return { alvo: "saldo", de: p.antes.fragmentos, ate: p.depois.fragmentos };
  return { alvo: "delta", de: 0, ate: p.fragmentos };
}

// Desenha um cartão já no estado final do servidor: posição, barra, frase, selo, extras e botões de uma vez.
export function desenhar(corpo, p, liga, i, total) {
  corpo.replaceChildren();
  const ganhou = p.fragmentos > 0;
  const perdeu = p.fragmentos < 0;
  corpo.dataset.resultado = p.resultado;

  const topo = el("p", { className: "pp-origem", textContent: (ORIGEM[p.origem] || "Partida ranqueada") + (total > 1 ? " · " + (i + 1) + " de " + total : "") });
  const h = el("h2", { className: "pp-titulo", id: "pp-titulo", textContent: titulo(p) });
  const palco = el("div", { className: "pp-palco" });
  const marca = emblema(p.depois.liga);
  const nome = el("p", { className: "pp-posicao", textContent: p.depois.posicaoNome });
  const inicio = barraInicial(p);
  const barra = pips(inicio.degrau);
  const delta = el("p", { className: "pp-delta" + (ganhou ? " pp-delta-ganho" : perdeu ? " pp-delta-perda" : ""), textContent: frase(p) });
  palco.append(marca, nome, barra);
  const extras = el("div", { className: "pp-extras" });
  const ss = selo(p);
  const seloEl = ss ? el("p", { className: "pp-selo " + ss.classe, textContent: ss.texto }) : null;
  if (p.escudo === "ganhou" || p.escudo === "usou_e_ganhou") {
    extras.append(el("p", { className: "pp-ganhou-escudo" }, [escudoSvg(true), el("span", { textContent: "Ganhou um escudo: 3 partidas seguidas até o fim." })]));
  }
  if (liga && liga.trono) extras.append(el("p", { className: "pp-trono", textContent: "Você está sentado no Trono Vazio." }));
  if (liga && liga.faltam != null && !ss) {
    extras.append(el("p", { className: "pp-faltam", textContent: (liga.faltam === 1 ? "Falta 1 Fragmento" : "Faltam " + liga.faltam + " Fragmentos") + " para " + liga.proximaPosicao + "." }));
  }
  extras.hidden = !extras.childElementCount;
  const ultimo = i === total - 1;
  const seguir = el("button", { type: "button", className: "pp-botao pp-seguir", textContent: ultimo ? "Continuar" : "Próxima" });
  const painel = el("button", { type: "button", className: "pp-botao pp-painel", textContent: "Ver o painel" });
  const botoes = el("div", { className: "pp-botoes" }, [seguir, ultimo ? painel : null]);
  // Leitor de tela: o resultado inteiro de uma vez.
  const leitor = el("p", { className: "visually-hidden", role: "status",
    textContent: titulo(p) + ". " + frase(p) + (ss ? " " + ss.texto : "") + " Agora: " + p.depois.posicaoNome + "." });
  corpo.append(...[topo, h, palco, delta, seloEl, extras, botoes, leitor].filter(Boolean));
  return { marca, nome, barra, delta, selo: seloEl, extras, seguir, painel, destaque: inicio.destaque };
}

// Vitória na ranqueada (Anime.js Onda 1, item 2b), por cima do estado final e pelo ajudante (static/animar.js): uma
// linha do tempo só, interrompível de uma vez pelo toque. Nada some para depois aparecer: a frase "+N" e a posição já
// estão legíveis no primeiro quadro (a opacidade parte de 0,35) e só sobem até o lugar. Sem troca de divisão, a posição
// sobe na escada (o segmento novo acende e o saldo conta); na promoção, a linha da posição nova sobe e vem a cerimônia do
// item 2: (a) o selo, (b) a barra da divisão nova se abre (scaleX), (c) os segmentos acendem um a um. Derrota, abandono
// e decaimento não animam. Sem o ajudante ou com movimento reduzido, nada roda. Devolve true se animou.
const INICIO = 120; // junto da entrada do diálogo (pp-abre, 260 ms)
export function animarVitoria(nos, p) {
  const A = window.rpgAnimar;
  if (!A || reduzido() || !vitoria(p)) return false;
  const segs = [...nos.barra.querySelectorAll(".pp-pip")];
  const lenda = nos.barra.querySelector(".pp-lenda-num");
  const frase0 = { alvos: [nos.delta], params: { opacity: { from: 0.35 }, translateY: { from: 12 }, duration: 320, ease: "out(3)" }, em: INICIO };
  let passos;
  let teto;
  let quando;
  if (p.subiu) {
    const t = INICIO + 300;
    const pontos = segs.length ? segs : [lenda].filter(Boolean);
    passos = [frase0,
      { alvos: [nos.marca, nos.nome], params: { opacity: { from: 0.35 }, translateY: { from: 24 }, duration: 520, ease: "out(3)" }, em: INICIO },
      { alvos: nos.selo ? [nos.selo] : [], params: { opacity: { from: 0, duration: 240, ease: "out(2)" }, scale: { from: 0.9, duration: 420, ease: "outBack(1.6)" } }, em: t },
      { alvos: [nos.barra], params: { scaleX: { from: 0.2 }, duration: 600, ease: "out(3)" }, em: t + 380 },
      { alvos: pontos, params: { opacity: { from: 0.15 }, translateX: { from: -6 }, duration: 260, ease: "out(2)", delay: (_el, k) => k * 140 }, em: t + 1000 }];
    teto = t + 1000 + Math.max(0, pontos.length - 1) * 140 + 260;
    quando = { duracao: 320, atraso: INICIO };
  } else {
    const alvo = nos.destaque ? segs[nos.destaque.indice] : lenda;
    const passo = { alvos: alvo ? [alvo] : [], params: { opacity: { from: 0.15 }, scale: { from: 1.35 }, duration: 520, ease: "out(3)" }, em: INICIO + 300 };
    passos = [frase0, passo];
    teto = passo.em + 520;
    quando = { duracao: 520, atraso: passo.em };
  }
  const animou = A.sequencia(passos, teto);
  const c = contagem(p);
  const escrever = c.alvo === "saldo"
    ? (v) => { if (lenda) lenda.textContent = String(v); else nos.barra.querySelector(".pp-conta").textContent = v + "/" + p.depois.fragmentosPorDivisao; }
    : (v) => { nos.delta.textContent = fraseGanho(v, p.fragmentos); };
  if (c.alvo === "delta") quando = { duracao: 320, atraso: INICIO };
  A.contar(c.de, c.ate, escrever, quando);
  return Boolean(animou);
}

// Um cartão por partida. Devolve uma promessa que resolve quando a pessoa toca em Continuar (ou fecha).
function cartao(dialogo, p, liga, i, total) {
  const nos = desenhar(dialogo.querySelector(".pp-corpo"), p, liga, i, total);
  return new Promise((resolve) => {
    let pronto = false;
    const fim = (painelAberto) => {
      if (pronto) return;
      pronto = true;
      if (window.rpgAnimar) window.rpgAnimar.encerrarTodas();
      resolve(painelAberto);
    };
    nos.seguir.addEventListener("click", () => fim(false));
    nos.painel.addEventListener("click", () => fim(true));
    dialogo.addEventListener("cancel", (ev) => { ev.preventDefault(); fim(false); }, { once: true });
    nos.seguir.focus({ preventScroll: true });
    animarVitoria(nos, p);
  });
}

let aberto = false;
// Fase 1d: cada partida aparece uma vez só nesta aba, mesmo que uma leitura feita antes do "visto" chegar ao
// servidor ainda a traga (o fim do duelo pede o pós-partida a cada atualização da tela).
const jaMostradas = new Set();

// Mostra as partidas não vistas, uma por cartão, e marca como vistas assim que o primeiro cartão aparece
// (para não abrir de novo noutra tela ou noutro aparelho).
export async function mostrar(dados) {
  const partidas = ((dados && dados.partidas) || []).filter((p) => !jaMostradas.has(p.id));
  if (!partidas.length || aberto) return;
  aberto = true;
  partidas.forEach((p) => jaMostradas.add(p.id));
  try {
    // Anime.js Onda 1 (2b): o ajudante baixa em paralelo com o CSS, sem esperar; chegou tarde, o cartão fica parado.
    if (!reduzido() && typeof window.rpgPrepararAnimacao === "function") window.rpgPrepararAnimacao();
    await carregarCss();
    const dialogo = el("dialog", { className: "pp", ariaLabelledby: "pp-titulo" }, [el("div", { className: "pp-corpo" })]);
    if (reduzido()) dialogo.classList.add("pp-sem-movimento");
    document.body.append(dialogo);
    if (typeof dialogo.showModal === "function") dialogo.showModal();
    else dialogo.setAttribute("open", "");
    window.api("/api/rankings/pos-partida/visto", { method: "POST", body: JSON.stringify({ ids: partidas.map((p) => p.id) }) }).catch(() => {});
    let abrirPainel = false;
    for (let i = 0; i < partidas.length; i++) {
      const ultimo = i === partidas.length - 1;
      abrirPainel = await cartao(dialogo, partidas[i], ultimo ? dados.liga : null, i, partidas.length);
      if (abrirPainel) break;
    }
    if (typeof dialogo.close === "function") dialogo.close();
    dialogo.remove();
    if (abrirPainel && typeof window.irParaTela === "function") window.irParaTela("rankings");
  } finally {
    aberto = false;
  }
}
