// Pós-partida da Liga Ranqueada (Painel de Rankings, Fase 2): o cartão que aparece depois de uma partida
// ranqueada (duelo ou noite de campanha em grupo) com o +1/−1 Fragmento, a subida ou a queda, o escudo e o Trono.
// Carregado sob demanda por rankings-entrada.js (rpgRankings.posPartida()), só quando o servidor diz que há
// partida não vista. O servidor é o juiz: aqui só se desenha o que /api/rankings/pos-partida devolveu.
// Com movimento reduzido, o cartão já abre no estado final, sem animação.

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
    const link = el("link", { rel: "stylesheet", href: "/static/pos-partida.css?v=3" });
    link.dataset.posPartida = "";
    link.onload = link.onerror = () => pronto();
    document.head.append(link);
  });
}

const reduzido = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const esperar = (ms) => new Promise((r) => setTimeout(r, reduzido() ? 0 : ms));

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
  if (p.fragmentos > 0) return "+1 Fragmento";
  if (p.fragmentos < 0) return "−1 Fragmento";
  return "Nenhum Fragmento mudou.";
}

function selo(p) {
  if (p.subiu === "liga") return { classe: "pp-selo-liga", texto: "Nova liga: " + p.depois.ligaNome + "!" };
  if (p.subiu === "divisao") return { classe: "pp-selo-sobe", texto: "Subiu para " + p.depois.posicaoNome + "!" };
  if (p.caiu === "liga") return { classe: "pp-selo-cai", texto: "Caiu para " + p.depois.ligaNome + "." };
  if (p.caiu === "divisao") return { classe: "pp-selo-cai", texto: "Desceu para " + p.depois.posicaoNome + "." };
  return null;
}

// Barra de Fragmentos do cartão (Fase 1d, "barra 0/2"): sem troca de divisão, o cartão já nasce com o saldo
// creditado (p.depois) e a animação só acende ou racha o Fragmento da partida. Antes desenhava o "antes" e trocava
// no fim da animação; quem tocava em Continuar cedo (ou com animação reduzida) ficava vendo 0/2.
export function barraInicial(p) {
  const mudou = Boolean(p.subiu || p.caiu || p.antes.posicaoNome !== p.depois.posicaoNome);
  const degrau = mudou ? p.antes : p.depois;
  let destaque = null;
  if (!mudou && p.depois.fragmentosPorDivisao) {
    if (p.fragmentos > 0 && p.depois.fragmentos > 0) destaque = { indice: p.depois.fragmentos - 1, efeito: "acende" };
    else if (p.fragmentos < 0 && p.depois.fragmentos < p.depois.fragmentosPorDivisao) destaque = { indice: p.depois.fragmentos, efeito: "racha" };
  }
  return { mudou, degrau, destaque };
}

// Um cartão por partida. Devolve uma promessa que resolve quando a pessoa toca em Continuar (ou fecha).
function cartao(dialogo, p, liga, i, total) {
  const corpo = dialogo.querySelector(".pp-corpo");
  corpo.replaceChildren();
  const ganhou = p.fragmentos > 0;
  const perdeu = p.fragmentos < 0;
  corpo.dataset.resultado = p.resultado;

  const topo = el("p", { className: "pp-origem", textContent: (ORIGEM[p.origem] || "Partida ranqueada") + (total > 1 ? " · " + (i + 1) + " de " + total : "") });
  const h = el("h2", { className: "pp-titulo", id: "pp-titulo", textContent: titulo(p) });
  const palco = el("div", { className: "pp-palco" });
  const marca = emblema(p.antes.liga);
  const nome = el("p", { className: "pp-posicao", textContent: p.antes.posicaoNome });  // muda no fim, se subir ou cair
  const inicio = barraInicial(p);
  let barra = pips(inicio.degrau);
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
  const ultimo = i === total - 1;
  const seguir = el("button", { type: "button", className: "pp-botao pp-seguir", textContent: ultimo ? "Continuar" : "Próxima" });
  const painel = el("button", { type: "button", className: "pp-botao pp-painel", textContent: "Ver o painel" });
  const botoes = el("div", { className: "pp-botoes" }, [seguir, ultimo ? painel : null]);
  // Leitor de tela: o resultado inteiro de uma vez, sem esperar a animação.
  const leitor = el("p", { className: "visually-hidden", role: "status",
    textContent: titulo(p) + ". " + frase(p) + (ss ? " " + ss.texto : "") + " Agora: " + p.depois.posicaoNome + "." });
  corpo.append(...[topo, h, palco, delta, seloEl, extras, botoes, leitor].filter(Boolean));
  if (seloEl) seloEl.hidden = true;
  extras.hidden = true;
  delta.classList.add("pp-escondido");

  const animar = async () => {
    await esperar(350);
    delta.classList.remove("pp-escondido");
    delta.classList.add("pp-entra");
    await esperar(450);
    const pipsEl = barra.querySelectorAll(".pp-pip");
    if (inicio.destaque && pipsEl[inicio.destaque.indice]) {
      const alvo = pipsEl[inicio.destaque.indice];
      if (inicio.destaque.efeito === "acende") alvo.classList.add("pp-pip-acende");
      else {
        alvo.classList.add("pp-pip-cheio", "pp-pip-racha");
        await esperar(550);
        alvo.classList.remove("pp-pip-cheio");
      }
      await esperar(650);
    } else if (!p.antes.fragmentosPorDivisao && p.fragmentos) {
      barra.classList.add(ganhou ? "pp-lenda-sobe" : "pp-lenda-cai");
      await esperar(300);
    }
    if (inicio.mudou) {
      palco.classList.add(p.subiu ? "pp-subindo" : "pp-caindo");
      await esperar(500);
      marca.replaceWith(emblema(p.depois.liga));
      nome.textContent = p.depois.posicaoNome;
      const nova = pips(p.depois);
      barra.replaceWith(nova);
      barra = nova;
      palco.classList.remove("pp-subindo", "pp-caindo");
      palco.classList.add(p.subiu ? "pp-subiu" : "pp-caiu");
    }
    if (seloEl) seloEl.hidden = false;
    extras.hidden = !extras.childElementCount;
  };

  return new Promise((resolve) => {
    let pronto = false;
    const fim = (painelAberto) => {
      if (pronto) return;
      pronto = true;
      resolve(painelAberto);
    };
    seguir.addEventListener("click", () => fim(false));
    painel.addEventListener("click", () => fim(true));
    dialogo.addEventListener("cancel", (ev) => { ev.preventDefault(); fim(false); }, { once: true });
    seguir.focus({ preventScroll: true });
    animar();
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
