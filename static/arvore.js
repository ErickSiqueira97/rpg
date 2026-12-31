// Árvore de Habilidades (Lote A1, PR4): a teia. Uma superfície, dois modos (decisão do Erick, 20/12 19:10):
//   progredir — hub do herói, aba Técnicas: caminhos, Mestres, Aprender;
//   usar      — painel Técnicas da partida: tocar no nó aceso → Usar (custo de PE à vista); apagado = só leitura.
// O servidor é o juiz: estado, motivo e o que falta de cada nó vêm de GET /api/personagens/{id}/arvore
// (app/arvore_tela.py, as mesmas conferências de app/arvore.aprender_no). Aqui só se desenha e se pede.
// Baixado só quando a teia abre (fora da primeira tela); o CSS (static/arvore.css) vem junto, aqui.
// QA do Erick (22/12, docs/fases/fase-arvore-ajuste-qa.md): a teia é a tela inteira (sem filtros nem busca), o centro
// é a foto do herói, o selo de cada Via fica no começo do galho e a técnica abre num pergaminho que desenrola da lateral.
//   montar(host, { personagemId, modo, pe, alvo, escrever, bloqueado, voltar, avisar, aoMudar }) → Promise
//   desenharSelo(spec, raio) → <g> SVG do selo (a teia e a carta usam o mesmo desenho)
//   origemDoDom(dom) → "Dom de classe (corpo)", etc. (static/tela-jogo.js, na lista sem a flag, segue a mesma regra)
// Ícone pintado (docs/fases/fase-icones-tecnicas-arvore.md): o nó com `icone` (URL que o servidor só manda quando
// static/img/tecnicas/<id>.webp existe) mostra a pintura no lugar da gravura; moldura e anel de estado ficam. Sem
// `icone`, ou se a imagem falhar, o nó é o selo desenhado de sempre.

// Auditoria de UX (A11): "1 Runa", "2 Runas" (antes saía "1 Runas").
function rotuloRunas(n) {
  return n + (Number(n) === 1 ? " Runa" : " Runas");
}

const NS = "http://www.w3.org/2000/svg";
const TOQUE_MUNDO = 49; // raio de toque em unidades de mundo (44 px no ZOOM_TOQUE); abaixo da metade do espaço mínimo (108)
const ZOOM_ABERTURA = 0.85; // ≥ 0,45 deixa o toque com 44 px; 0,85 abre com o nome de cada nó legível
const ZOOM_ROTULOS = 0.8;
const ZOOM_NOMES_VIAS = 1.3;
const ZOOM_TOQUE = 0.45; // abaixo disto o toque de um nó cai sob 44 px: a vista inicial nunca abre mais longe
const FOLGA_BAIXO = 56; // nome (até 2 linhas, no tamanho da tela) abaixo do selo da Via, em unidades de mundo
const MARGEM_PX = 12; // respiro entre o primeiro anel (selos das Vias) e a borda do palco
const RAIO_SELO_VIA = 30; // selo de cada Via no começo do galho, perto do centro (unidades de mundo)
const TOQUE_SELO_VIA = 42; // o toque do emblema é maior que o desenho (≥ 44 px na vista inicial)
// Os selos saem do meio do setor e vão para um anel de passo igual: os setores estreitos (Engenho,
// Culinária, Energia) ficavam colados e o nome embaixo de um batia no selo do vizinho (QA de 23/12 17:35).
const ESPALHAR_SELOS = 1;
// O emblema ilustrado de cada Via (aprovados pelo Erick em 22/12; static/img/vias/, WebP 256). "Qualquer Via" não tem.
const EMBLEMAS = { fe: "fe", grimorio: "grimorio", rancor: "rancor", folego_interior: "folego_interior", aura: "aura", sangue: "sangue",
  transmutacao: "transmutacao", engenho: "engenho", culinaria: "culinaria", "": "energia" };
// A reserva desenhada do selo (se o emblema não carregar): a gravura da família que mais lembra a Via.
const GRAVURA_DA_VIA = { fe: "luz", grimorio: "arcano", rancor: "sombra", folego_interior: "vento", aura: "aura", sangue: "sangue",
  transmutacao: "alquimia", engenho: "engrenagem", culinaria: "caldeirao", "": "energia" };
const ZOOM_MAX = 2.4;
const GALHOS = [["ataque", "Golpe"], ["area", "Devastação"], ["condicao", "Domínio"], ["vigor", "Guarda"],
  ["cura", "Restauração"], ["utilidade", "Ofício"], ["reacao", "Reflexo"]];
const ROMANOS = ["I", "II", "III", "IV", "V", "VI"];
const MAESTRIA = ["", "I", "II", "III"]; // cartão 122: a maestria conta de 1 a 3 (ROMANOS acima é por camada, de 0)
// O que a maestria soma no total, na técnica dada (a mesma regra do motor: dano, ou cura; rodada na condição; PE na III).
function efeitoDaMaestria(n, nivel) {
  const partes = ["+" + nivel + (n.modo === "cura" ? " de cura" : " de dano")];
  if (nivel >= 2 && n.modo === "condicao") partes.push("a condição dura 1 rodada a mais");
  if (nivel >= 3 && n.custoPe > 1) partes.push("1 PE a menos");
  return partes.join(", ");
}
// ARV4: "IV — Assinatura" é rótulo de título; numa frase a camada vai como "IV (Assinatura)" (camada_na_frase do servidor).
const camadaNaFrase = (nome) => String(nome).replace(/ — (.+)/, " ($1)");
const JA_SUA = new Set(["aceso", "heranca", "concedida"]); // estados em que a técnica já é do herói
const ESTADOS = {
  aceso: "Aceso — é sua", heranca: "Herança — você já sabia", caminho: "Caminho de herança",
  suspenso: "Suspensa", concedida: "Concedida (kit ou recompensa)", disponivel: "Disponível — pronta para aprender", travado: "Bloqueada",
};
// Os dons do herói (item 9 do QA, 22/12): as habilidades sem PE ficam em volta da foto, só leitura.
const RAIO_DOM = 18; // selo de cada dom (unidades de mundo); o toque é maior (TOQUE_DOM)
const TOQUE_DOM = 26;
const ANEL_DOS_DONS = 100; // entre a foto (74) e os selos das Vias (a partir de ~169), longe dos nomes deles
const TIPOS_FALTA = { ponto: "Ponto", dip: "Outra Via", caminho: "Caminho", atributo: "Atributo", camada: "Camada", mestre: "Mestre", taxa: "Taxa" };

// ---------------------------------------------------------------- gravuras das famílias (24×24, traço)
function engrenagem() {
  const pts = [];
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    const r = i % 2 ? 7.2 : 9.6;
    pts.push((12 + r * Math.cos(a)).toFixed(2) + " " + (12 + r * Math.sin(a)).toFixed(2));
  }
  return "M" + pts.join("L") + "zM12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6z";
}
const GRAVURAS = {
  fogo: "M12 3c.8 2.8-1.8 4.2-1.8 6.6a1.8 1.8 0 0 0 3.6 0c0-.9-.4-1.6-.4-2.4 1.9 1.1 3.1 3 3.1 5.1a4.5 4.5 0 0 1-9 0C7.5 9.6 11 7 12 3z",
  gelo: "M12 3v18M4.2 7.5l15.6 9M19.8 7.5l-15.6 9M12 3l-2 2M12 3l2 2M12 21l-2-2M12 21l2-2",
  raio: "M13 2.5 5 13.5h6l-1 8 8-11h-6z",
  trovao: "M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4",
  luz: "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 2.5V5M12 19v2.5M2.5 12H5M19 12h2.5M5.2 5.2 7 7M17 17l1.8 1.8M18.8 5.2 17 7M7 17l-1.8 1.8",
  sombra: "M19.5 14.5A8 8 0 1 1 9.5 4.5a6.5 6.5 0 0 0 10 10z",
  mente: "M2.5 12S6 6 12 6s9.5 6 9.5 6-3.5 6-9.5 6S2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5z",
  acido: "M12 3c3 4.3 5.6 7.6 5.6 10.6a5.6 5.6 0 0 1-11.2 0C6.4 10.6 9 7.3 12 3zM9.5 13.5h.01M13 16h.01M14 12h.01",
  veneno: "M9.5 3h5M11 3v5L6.8 16a2.6 2.6 0 0 0 2.3 4h5.8a2.6 2.6 0 0 0 2.3-4L13 8V3M8.6 14.5h6.8",
  aura: "M12 3l2.2 5.6 5.8.4-4.5 3.7 1.5 5.8L12 15.3l-5 3.2 1.5-5.8L4 9l5.8-.4z",
  flecha: "M4 20 19 5M12 5h7v7M4 15v5h5",
  lamina: "M5.5 18.5 16.5 7.5M14.8 4.4l4.8 4.8-3.2.7-3.3-3.3zM6.8 13.2l4 4",
  impacto: "M12 8.8a3.2 3.2 0 1 0 0 6.4a3.2 3.2 0 1 0 0-6.4zM12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2",
  cura: "M12 20C6.8 16.4 3.6 13.3 3.6 9.8A4.4 4.4 0 0 1 12 7.3a4.4 4.4 0 0 1 8.4 2.5c0 3.5-3.2 6.6-8.4 10.2zM12 10.5v5M9.5 13h5",
  guarda: "M12 3l7 2.5v5.7c0 4.6-2.9 7.7-7 9.8-4.1-2.1-7-5.2-7-9.8V5.5z",
  reflexo: "M20 12a8 8 0 1 1-2.4-5.7M20.5 3v4h-4",
  sangue: "M12 3c3 4.3 5.8 7.6 5.8 10.8a5.8 5.8 0 0 1-11.6 0C6.2 10.6 9 7.3 12 3zM9.3 14.2a2.8 2.8 0 0 0 2.7 2.6",
  vento: "M3 9h11a3 3 0 1 0-3-3M3 15h15a3 3 0 1 1-3 3M3 12h8",
  terra: "M2.5 19.5 9 8l4 6 2.5-3.5 6 9zM7.5 10.6 9 12.5",
  tempo: "M7 3h10M7 21h10M8 3c0 5 8 5 8 9s-8 4-8 9M16 3c0 5-8 5-8 9s8 4 8 9",
  arcano: "M12 3 20 9l-3 10H7L4 9zM12 3v7M4 9l8 1 8-1M7 19l5-9 5 9",
  alquimia: "M12 3.5 21 19.5H3zM12 10.5a3 3 0 1 0 0 6a3 3 0 1 0 0-6z",
  engrenagem: engrenagem(),
  caldeirao: "M4 10h16M5.5 10l1.2 8.2A2 2 0 0 0 8.7 20h6.6a2 2 0 0 0 2-1.8L18.5 10M9 6.5c0-1 1-1.5 1-2.5M13 6.5c0-1 1-1.5 1-2.5",
  energia: "M12 7a5 5 0 1 0 0 10a5 5 0 1 0 0-10zM12 2.5a9.5 9.5 0 0 1 9.5 9.5M12 21.5A9.5 9.5 0 0 1 2.5 12",
  estrela: "M12 2.5 14 10l7.5 2-7.5 2-2 7.5-2-7.5L2.5 12 10 10z",
};

function s(tag, attrs, filhos) {
  const n = document.createElementNS(NS, tag);
  for (const k in attrs || {}) if (attrs[k] !== undefined && attrs[k] !== null) n.setAttribute(k, attrs[k]);
  (filhos || []).forEach((f) => f && n.append(f));
  return n;
}
function h(tag, props, filhos) {
  const n = document.createElement(tag);
  Object.assign(n, props || {});
  (filhos || []).forEach((f) => f && n.append(typeof f === "string" ? document.createTextNode(f) : f));
  return n;
}

function defs() {
  return s("defs", {}, [...Object.entries(GRAVURAS).map(([nome, d]) => s("symbol", { id: "arv-g-" + nome, viewBox: "0 0 24 24" }, [
    s("path", { d, fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round" }),
  ]))]);
}

// Cartão 268 (Erick, 26/12: "o círculo em si da imagem já seria a borda"): a pintura já é um medalhão, então ela é o
// nó inteiro, no tamanho da moldura (raio r+4,5), sem anel do nó por cima. O anel só aparece na seleção e no foco, por
// fora da arte. Se o arquivo falhar, a pintura sai e o selo desenhado de sempre entra no lugar.
// Cartão 288 (Erick, 26/12 ~16:24: "a borda de pedra É a borda da imagem"): o recorte é a borda de fora da pedra da
// própria arte, mais as pontas das 4 gemas dos pontos cardeais, sem o anel do fundo escuro da pintura entre a pedra e
// o quadrado (o "círculo preto" em volta). A pedra varia de arte para arte (0,35 a 0,42 da largura): o servidor manda
// a medida de cada uma (`iconeBorda`, scripts/arte/medir_borda_icones.py). A pedra fica no raio r+4,5 de sempre.
const RAIO_ICONE = (r) => r + 4.5;
const BORDA_INSCRITA = { pedra: 0.5, gemas: 0.5 }; // sem medida: o círculo inscrito da arte, como no cartão 268
const GEMA_MEIA_BASE = 0.05;  // meia largura da gema onde ela nasce, em fração da largura da arte
const GEMA_RECUO = 0.03;      // a base do triângulo da gema fica um pouco para dentro da pedra
const LADOS_CIRCULO = 120;

function bordaDoIcone(n) {
  const b = n && n.iconeBorda;
  return b && b.pedra > 0 && b.gemas >= b.pedra ? b : BORDA_INSCRITA;
}

// O contorno do medalhão em fração da largura da arte, com o centro em (0, 0): o círculo da pedra e, se as gemas
// passam dela, a ponta de cada uma (um triângulo que nasce dentro da pedra). Pontos em sentido horário.
function contornoMedalhao(borda) {
  const { pedra, gemas } = borda;
  const pontos = [];
  if (gemas - pedra < 0.004) {
    for (let i = 0; i < LADOS_CIRCULO; i++) {
      const a = (i / LADOS_CIRCULO) * Math.PI * 2;
      pontos.push([pedra * Math.cos(a), pedra * Math.sin(a)]);
    }
    return pontos;
  }
  // Onde o lado da gema (da base, recuada e com meia largura, até a ponta) cruza o círculo da pedra.
  const bx = pedra - GEMA_RECUO;
  const by = GEMA_MEIA_BASE;
  const dx = gemas - bx;
  const dy = -by;
  const qa = dx * dx + dy * dy;
  const qb = 2 * (bx * dx + by * dy);
  const qc = bx * bx + by * by - pedra * pedra;
  const t = (-qb + Math.sqrt(Math.max(0, qb * qb - 4 * qa * qc))) / (2 * qa);
  const meio = Math.atan2(by + t * dy, bx + t * dx); // meio ângulo que a gema ocupa na pedra
  const passos = Math.ceil(LADOS_CIRCULO / 4);
  for (let k = 0; k < 4; k++) {
    const base = (k * Math.PI) / 2;
    pontos.push([gemas * Math.cos(base), gemas * Math.sin(base)]);
    const de = base + meio;
    const ate = base + Math.PI / 2 - meio;
    for (let i = 0; i <= passos; i++) {
      const a = de + ((ate - de) * i) / passos;
      pontos.push([pedra * Math.cos(a), pedra * Math.sin(a)]);
    }
  }
  return pontos;
}

// O raio de fora do medalhão (as pontas das gemas) quando a pedra fica no raio do nó.
const raioDasGemas = (n, r) => (RAIO_ICONE(r) * bordaDoIcone(n).gemas) / bordaDoIcone(n).pedra;

function iconeNoNo(n, r, idRecorte) {
  const borda = bordaDoIcone(n);
  const lado = RAIO_ICONE(r) / borda.pedra; // a arte inteira, na escala em que a pedra cai no raio do nó
  const d = "M" + contornoMedalhao(borda).map(([x, y]) => (x * lado).toFixed(2) + " " + (y * lado).toFixed(2)).join("L") + "z";
  // O recorte mora no próprio nó, em coordenadas dele (centro em 0,0): cada arte tem a sua pedra.
  const recorte = s("clipPath", { id: idRecorte, clipPathUnits: "userSpaceOnUse" }, [s("path", { d })]);
  const img = s("image", { class: "arv-icone", href: n.icone, x: (-lado / 2).toFixed(2), y: (-lado / 2).toFixed(2),
    width: lado.toFixed(2), height: lado.toFixed(2), "clip-path": `url(#${idRecorte})`, preserveAspectRatio: "xMidYMid meet" });
  img.addEventListener("error", () => {
    const g = img.parentNode;
    if (!g) return;
    const anel = g.querySelector(".arv-miolo");
    if (n.selo) {
      const selo = desenharSelo(n.selo, r);
      [...selo.childNodes].forEach((filho) => g.insertBefore(filho, img));
    }
    img.remove();
    recorte.remove();
    if (anel) anel.remove();
    delete g.dataset.icone;
  }, { once: true });
  return [recorte, img];
}

// A mesma forma na carta, como clip-path da <img> (em % da própria imagem) e a escala em que a pedra e as gemas
// enchem a caixa.
function recorteCss(borda) {
  return "polygon(" + contornoMedalhao(borda).map(([x, y]) => `${(50 + x * 100).toFixed(2)}% ${(50 + y * 100).toFixed(2)}%`).join(", ") + ")";
}

function gravura(familia, lado, x, y, extra) {
  return s("use", { href: "#arv-g-" + (GRAVURAS[familia] ? familia : "estrela"), x: (x - lado / 2).toFixed(1), y: (y - lado / 2).toFixed(1),
    width: lado.toFixed(1), height: lado.toFixed(1), ...(extra || {}) });
}

// O miolo (forma × detalhe) diferencia a técnica; a moldura diferencia a camada. Coordenadas locais (centro em 0,0).
function miolo(spec, r) {
  const lado = r * 1.25;
  const f = spec.familia;
  const partes = {
    unica: () => [gravura(f, lado, 0, 0)],
    dupla: () => [gravura(f, lado * 0.62, -lado * 0.27, 0), gravura(f, lado * 0.62, lado * 0.27, 0)],
    orbe: () => [s("circle", { r: (lado * 0.5).toFixed(1), fill: "none", stroke: "currentColor", "stroke-width": 1.4 }), gravura(f, lado * 0.62, 0, 0)],
    espelho: () => [gravura(f, lado, 0, 0), gravura(f, lado, 0, 0, { transform: "scale(-1 1)", opacity: 0.45 })],
    inclinada: () => [gravura(f, lado * 0.9, 0, 0, { transform: "rotate(-32)" }),
      s("path", { d: `M${(-lado * 0.45).toFixed(1)} ${(lado * 0.5).toFixed(1)}h${(lado * 0.9).toFixed(1)}`, stroke: "currentColor", "stroke-width": 1.5, "stroke-linecap": "round" })],
    tripla: () => [gravura(f, lado * 0.5, 0, -lado * 0.27), gravura(f, lado * 0.5, -lado * 0.28, lado * 0.2), gravura(f, lado * 0.5, lado * 0.28, lado * 0.2)],
  };
  const rd = r * 0.8;
  const ponto = (a, raio) => s("circle", { cx: (rd * Math.cos(a)).toFixed(1), cy: (rd * Math.sin(a)).toFixed(1), r: raio || 1.8, fill: "currentColor" });
  const grau = Math.PI / 180;
  const detalhes = {
    nenhum: () => [],
    ponto: () => [ponto(-90 * grau)],
    par: () => [ponto(180 * grau), ponto(0)],
    trio: () => [ponto(-90 * grau), ponto(30 * grau), ponto(150 * grau)],
    barra: () => [s("path", { d: `M${(-r * 0.35).toFixed(1)} ${rd.toFixed(1)}h${(r * 0.7).toFixed(1)}`, stroke: "currentColor", "stroke-width": 1.8, "stroke-linecap": "round" })],
    losango: () => [s("path", { d: `M0 ${(-rd - 2.6).toFixed(1)}l2.6 2.6-2.6 2.6-2.6-2.6z`, fill: "currentColor" })],
    crescente: () => [s("path", { d: `M${(rd * 0.55).toFixed(1)} ${(rd * 0.35).toFixed(1)}a3.4 3.4 0 1 0 1.6 4.6a2.6 2.6 0 0 1-1.6-4.6z`, fill: "currentColor" })],
    raios: () => [45, 135, 225, 315].map((g) => {
      const a = g * grau;
      return s("path", { d: `M${((rd - 2) * Math.cos(a)).toFixed(1)} ${((rd - 2) * Math.sin(a)).toFixed(1)}L${((rd + 2) * Math.cos(a)).toFixed(1)} ${((rd + 2) * Math.sin(a)).toFixed(1)}`,
        stroke: "currentColor", "stroke-width": 1.6, "stroke-linecap": "round" });
    }),
  };
  return [...(partes[spec.forma] || partes.unica)(), ...(detalhes[spec.detalhe] || detalhes.nenhum)()];
}

function poligono(n, raio, rotacao) {
  const pts = [];
  for (let i = 0; i < n; i++) {
    const a = rotacao + (i / n) * Math.PI * 2;
    pts.push((raio * Math.cos(a)).toFixed(1) + " " + (raio * Math.sin(a)).toFixed(1));
  }
  return "M" + pts.join("L") + "z";
}
function circulo(raio) {
  return `M${raio.toFixed(1)} 0a${raio.toFixed(1)} ${raio.toFixed(1)} 0 1 0 ${(-2 * raio).toFixed(1)} 0a${raio.toFixed(1)} ${raio.toFixed(1)} 0 1 0 ${(2 * raio).toFixed(1)} 0z`;
}
function moldura(nome, r) {
  const m = r + 4.5;
  const pontas = (n, comp, de, ate) => {
    let d = "";
    for (let i = 0; i < n; i++) {
      const a = de + (n === 1 ? 0 : (i / (n - 1)) * (ate - de));
      const b = 0.16;
      d += `M${(m * Math.cos(a - b)).toFixed(1)} ${(m * Math.sin(a - b)).toFixed(1)}L${((m + comp) * Math.cos(a)).toFixed(1)} ${((m + comp) * Math.sin(a)).toFixed(1)}L${(m * Math.cos(a + b)).toFixed(1)} ${(m * Math.sin(a + b)).toFixed(1)}`;
    }
    return d;
  };
  const caminhos = {
    anel: () => circulo(m),
    anel_duplo: () => circulo(m - 1.2) + circulo(m + 2.6),
    entalhe: () => circulo(m) + [0, 90, 180, 270].map((g) => {
      const a = (g * Math.PI) / 180;
      return `M${((m - 3) * Math.cos(a)).toFixed(1)} ${((m - 3) * Math.sin(a)).toFixed(1)}L${((m + 3.5) * Math.cos(a)).toFixed(1)} ${((m + 3.5) * Math.sin(a)).toFixed(1)}`;
    }).join(""),
    estrela: () => circulo(m) + pontas(6, 6, -Math.PI / 2, -Math.PI / 2 + (5 / 6) * Math.PI * 2),
    octogono: () => poligono(8, m + 2.5, Math.PI / 8) + circulo(m - 1.5),
    coroa: () => circulo(m) + circulo(m + 3.2) + pontas(5, 8, -Math.PI / 2 - 0.9, -Math.PI / 2 + 0.9),
  };
  return (caminhos[nome] || caminhos.anel)();
}

// O selo inteiro (moldura + miolo) num <g>. A teia e a carta chamam esta mesma função: fonte única.
export function desenharSelo(spec, r) {
  const g = s("g", { class: "arv-selo-inteiro", "data-selo": [spec.familia, spec.forma, spec.detalhe, spec.moldura].join("·") });
  g.append(s("path", { class: "arv-moldura", d: moldura(spec.moldura, r) }), s("circle", { class: "arv-miolo", r: r.toFixed(1) }),
    s("g", { class: "arv-selo" }, miolo(spec, r)));
  return g;
}

// A origem do dom em palavras do jogador: "neutro" é dom de classe; o resto é o lugar ou o caminho de onde veio.
export function origemDoDom(dom) {
  const o = String((dom && dom.origem) || "").trim();
  if (!o || o === "neutro") return "Dom de classe";
  if (o.startsWith("neutro:")) return "Dom de classe (" + o.slice(7).trim() + ")";
  return "Dom de " + o;
}
function gravuraDoDom(dom) {
  const regra = String(dom.regra || "");
  if (/^Reação/.test(regra)) return "reflexo";
  if (/PV/.test(regra) && /Recupera|fica com 1 PV/.test(regra)) return "cura";
  if (/^Na campanha/.test(regra)) return "guarda";
  if (/corpo|arma/.test(String(dom.origem || ""))) return "impacto";
  return "estrela";
}

// ---------------------------------------------------------------- carga
let cssPronto = null;
function carregarCss() {
  if (document.querySelector('link[data-arvore-css]')) return Promise.resolve();
  cssPronto = cssPronto || new Promise((pronto) => {
    const link = h("link", { rel: "stylesheet", href: "/static/arvore.css?v=9" });
    link.dataset.arvoreCss = "";
    link.onload = pronto;
    link.onerror = pronto;
    document.head.append(link);
  });
  return cssPronto;
}
function pedir(caminho, corpo) {
  return window.api(caminho, corpo ? { method: "POST", body: JSON.stringify(corpo) } : undefined);
}
function linhasDoRotulo(nome, largura = 13) {
  const palavras = String(nome).split(" ");
  const linhas = [""];
  palavras.forEach((p) => {
    const atual = linhas[linhas.length - 1];
    if (atual && (atual + " " + p).length > largura && linhas.length < 2) linhas.push(p);
    else linhas[linhas.length - 1] = atual ? atual + " " + p : p;
  });
  return linhas;
}
export function textoDeUso(no, alvo) {
  const semAlvo = ["cura", "vigor", "utilidade"].includes(no.modo) || !alvo;
  return "Uso " + no.nome + (semAlvo ? "." : " contra " + alvo + ".");
}

// ---------------------------------------------------------------- a teia
export async function montar(host, opcoes) {
  if (!host) return null;
  const o = Object.assign({ modo: "progredir" }, opcoes || {});
  // Cartão 165: enquanto a teia não chega, o painel diz que está abrindo (o mesmo aviso discreto do "Abrindo os
  // rankings…"), em vez de uma tela vazia. Uma teia já desenhada fica à vista até a nova substituí-la.
  if (!host.querySelector(".arvore")) host.replaceChildren(h("p", { className: "muted abrindo arv-abrindo", textContent: "Abrindo as técnicas…" }));
  if (window.rpgPrepararAnimacao) window.rpgPrepararAnimacao(); // o Anime.js chega antes do primeiro Aprender (Onda 4)
  const [dados] = await Promise.all([pedir("/api/personagens/" + o.personagemId + "/arvore"), carregarCss()]);
  const teia = new Teia(host, o, dados);
  teia.desenhar();
  // Cartão 198: a teia do herói montou com a tela dele fechada (Técnicas escolhida por código, vista "lista" no celular).
  // Sem isto a lista some (a aba Técnicas a esconde) e a teia fica num painel escondido: a aba Heróis em branco.
  if (host.id === "tecnicas-hub" && !host.checkVisibility() && window.rpgAbrirTelaHeroi) window.rpgAbrirTelaHeroi(true);
  return teia;
}

let serie = 0; // ids de <clipPath> únicos: a teia do herói e a da missão podem estar no mesmo documento
const menosMovimento = () => Boolean(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);

class Teia {
  constructor(host, o, dados) {
    this.host = host;
    this.o = o;
    this.dados = dados;
    this.cam = null;
    this.selecionado = null;
    this.caminho = null;
    this.uid = "arv" + ++serie;
  }

  get porId() {
    if (this._porIdDe !== this.dados) {
      this._porId = Object.fromEntries(this.dados.nos.map((n) => [n.id, n]));
      this._porIdDe = this.dados;
    }
    return this._porId;
  }

  troncoDoHeroi() {
    const proprios = this.dados.troncosProprios || [];
    return proprios.includes(this.dados.viaId) ? this.dados.viaId : (proprios.find((t) => t !== "*") ?? proprios[0] ?? null);
  }

  // A teia é a tela (QA do Erick, 22/12): uma faixa fina de controles em cima e a teia com todo o resto. Sem filtros
  // nem busca — o jogador navega arrastando e aproximando. O pergaminho da técnica só existe quando ele toca num nó:
  // desenrola da lateral por cima da teia e recolhe ao fechar, sem encolher a teia.
  desenhar() {
    const d = this.dados;
    const raiz = h("section", { className: "arvore" });
    raiz.dataset.modo = this.o.modo;
    raiz.setAttribute("aria-label", "Árvore de Habilidades");
    this.raiz = raiz;
    const corpo = h("div", { className: "arv-corpo" });
    this.corpo = corpo;
    this.palco = h("div", { className: "arv-palco" });
    this.svg = s("svg", { role: "group", "aria-label": "Teia da Árvore: arraste para mover, pinça ou roda para aproximar" });
    this.mundo = s("g", { class: "arv-mundo" });
    this.svg.append(defs(), this.mundo);
    const menos = h("button", { type: "button", className: "arv-zoom", textContent: "−" });
    menos.setAttribute("aria-label", "Afastar");
    menos.addEventListener("click", () => this.zoomNoCentro(0.8));
    const mais = h("button", { type: "button", className: "arv-zoom", textContent: "+" });
    mais.setAttribute("aria-label", "Aproximar");
    mais.addEventListener("click", () => this.zoomNoCentro(1.25));
    this.palco.append(this.svg, h("p", { className: "arv-legenda", textContent: "Arraste para mover · pinça para aproximar" }),
      h("div", { className: "arv-zooms" }, [mais, menos]));
    // Os dons do herói em lista (item 9 do QA): na missão é onde eles são usados; aqui também, para achar todos de uma vez.
    if ((d.dons || []).length) {
      const dons = h("button", { type: "button", className: "arv-dons-botao" }, [h("span", { textContent: "Dons do herói" }), h("b", { textContent: String(d.dons.length) })]);
      dons.setAttribute("aria-label", "Dons do herói: " + d.dons.length);
      dons.addEventListener("click", () => this.selecionar("dons"));
      this.palco.append(dons);
    }
    // O pergaminho: um objeto do mundo (papel escuro entre dois rolos), não uma caixa branca. O papel rola por dentro.
    this.carta = h("aside", { className: "arv-carta" });
    this.carta.dataset.vazia = "";
    this.carta.setAttribute("aria-label", "Pergaminho da técnica");
    this.carta.inert = true;
    this.papel = h("div", { className: "arv-papel" });
    this.papel.setAttribute("aria-live", "polite");
    this.carta.append(this.papel);
    corpo.append(this.palco, this.carta);
    raiz.append(this.cabeca(), corpo);
    this.host.replaceChildren(raiz);
    this.desenharMundo();
    this.ligarCamera();
    this.ligarTeclas();
    this.ouvirRetrato();
    this.enquadrar();
    this.observarTamanho();
    if (!d.usaTecnicas) this.aviso(this.semTecnicas() + " Os golpes e as habilidades dele estão na Ficha.");
    else if (!d.temArvore) this.aviso("Sua Árvore abre quando a ficha migrar: por enquanto, a teia é só para ler.");
  }

  // Por que o herói não usa técnicas (Espadachim ou Furioso sem Via, traço Nulo). É trava por desenho: a tela explica.
  semTecnicas() {
    if (this.dados.nulo) return "O traço Nulo impede este herói de usar técnicas: a Árvore é só para ler.";
    return "Este herói foi criado sem Via, por isso não usa técnicas: a Árvore é só para ler. A Via se escolhe ao criar o herói.";
  }

  // No palco, não no cabeçalho: o cabeçalho é refeito a cada turno e a cada nó aprendido (e, na faixa fina, não cabe).
  aviso(texto) {
    const antigo = this.palco.querySelector(".arv-aviso");
    if (antigo) antigo.remove();
    this.palco.append(h("p", { className: "arv-aviso", textContent: texto }));
  }

  // A faixa fina: título enxuto, os números (pontos, círculo, PE, Runas), Refazer e o × da tela cheia.
  cabeca() {
    const d = this.dados;
    const cab = h("header", { className: "arv-cabeca" });
    if (this.o.voltar) {
      const volta = h("button", { type: "button", className: "tec-voltar", textContent: "‹ Heróis" });
      volta.setAttribute("aria-label", "Voltar para o herói");
      volta.addEventListener("click", () => this.o.voltar());
      cab.append(volta);
    }
    cab.append(h("h2", { className: "arv-titulo", textContent: this.o.modo === "usar" ? "Suas técnicas" : "Árvore" }));
    const pe = this.o.modo === "usar" && this.o.pe != null ? Number(this.o.pe) : d.pe.atual;
    const numeros = h("dl", { className: "arv-numeros" });
    const par = (rotulo, valor, chave, dica) => {
      const div = h("div", {}, [h("dd", {}, [h("b", { textContent: valor })]), h("dt", {}, [h("span", { textContent: rotulo })])]);
      div.dataset.numero = chave;
      if (dica) div.title = dica;
      return div;
    };
    if (this.o.modo === "progredir") numeros.append(par("Pontos", d.saldo + "/" + d.pontosTotais, "saldo", d.saldo + " de " + d.pontosTotais + " pontos livres"));
    if (d.tier && d.usaTecnicas) {
      numeros.append(par("Círculo", ROMANOS[d.tier.circulo], "tier", d.tier.proximoNivel ? "Próximo círculo no nível " + d.tier.proximoNivel : "Círculo máximo"));
    }
    numeros.append(par("PE", pe + "/" + d.pe.max, "pe"));
    if (this.o.modo === "progredir") numeros.append(par("Runas", String(d.runas), "runas"));
    cab.append(numeros);
    if (this.o.modo === "progredir" && d.temArvore) {
      // PR4b: respec mínimo. A prévia diz o que volta e o que apaga antes de qualquer mudança.
      const refazer = h("button", { type: "button", className: "arv-refazer", textContent: "Refazer" });
      refazer.setAttribute("aria-label", "Refazer a Árvore");
      refazer.addEventListener("click", () => this.refazer(refazer));
      cab.append(refazer);
    }
    // Fechar a tela cheia (static/app.js ouve o evento): só aparece com a Árvore por cima de tudo.
    const fechar = h("button", { type: "button", className: "arv-fechar", textContent: "×" });
    fechar.setAttribute("aria-label", "Fechar a Árvore");
    fechar.addEventListener("click", () => this.raiz.dispatchEvent(new CustomEvent("arvore-fechar", { bubbles: true })));
    cab.append(fechar);
    return cab;
  }

  // -------------------------------------------------------------- mundo
  desenharMundo() {
    const d = this.dados;
    const m = d.mundo;
    const mundo = this.mundo;
    mundo.replaceChildren();
    const fundo = s("g", { class: "arv-fundo" });
    m.camadas.forEach((c) => {
      const meio = (c.de + c.ate) / 2;
      fundo.append(s("circle", { class: "arv-anel", r: meio.toFixed(1) }));
    });
    Object.values(m.portoes).forEach((r) => fundo.append(s("circle", { class: "arv-anel-portao", r: Number(r).toFixed(1) })));
    const meu = this.troncoDoHeroi();
    const angRotulo = meu !== null && d.centros[meu] !== undefined ? d.centros[meu] - d.larguras[meu] / 2 : -Math.PI / 2;
    m.camadas.forEach((c) => {
      const t = s("text", { class: "arv-camada-rotulo", x: (c.de * Math.cos(angRotulo)).toFixed(1), y: (c.de * Math.sin(angRotulo)).toFixed(1) });
      t.textContent = ROMANOS[c.camada];
      fundo.append(t);
    });
    // "Qualquer Via" não tem emblema: segue com o nome na ponta do setor, como antes.
    const qualquer = d.progresso.find((x) => x.tronco === "*");
    if (qualquer && d.centros["*"] !== undefined) {
      const r = m.raio - 50;
      const a = d.centros["*"];
      const t = s("text", { class: "arv-via-rotulo", x: (r * Math.cos(a)).toFixed(1), y: (r * Math.sin(a)).toFixed(1), "data-via": "*" });
      t.textContent = qualquer.nome.replace(" (sem Via)", "").toUpperCase();
      fundo.append(t);
    }
    this.selosDasVias = this.posicoesDosSelos();
    // O ramo da Via do herói se desenha aceso e os outros ficam apagados ao fundo (QA de 23/12 17:35). Sem Via, nada
    // apaga: a teia inteira é só leitura e nenhum ramo é "o dele".
    if (meu !== null) this.raiz.dataset.ramo = meu; else delete this.raiz.dataset.ramo;
    // Na missão (modo usar, varredura visual, cartão 202): nó de outro ramo que o herói não acendeu é ruído — não dá
    // para aprender no meio da partida e, apagado a 0,28 sem rótulo no zoom de abertura, lia como nó-fantasma
    // flutuando (e os da ponta cortavam na borda do palco). Ele sai da teia da missão (o CSS esconde [data-fora]);
    // no hub (progredir) a teia continua inteira. O que ele já tem de qualquer ramo (aceso, herança, concedida,
    // suspenso, caminho) fica: é técnica dele, usável ou a caminho.
    const dele = (n) => ["aceso", "heranca", "concedida", "suspenso", "caminho"].includes(n.estado);
    this.foraNaMissao = (n) => this.o.modo === "usar" && meu !== null && n.tronco !== meu && !dele(n);
    const fios = s("g", { class: "arv-fios" });
    const nos = s("g", { class: "arv-nos" });
    this.elNos = {};
    this.elFios = {};
    d.nos.forEach((n) => {
      const pai = n.preRequisito && this.porId[n.preRequisito];
      if (pai || n.camada === 0) {
        // A raiz de cada galho nasce do selo da Via (perto do herói, no centro); a de "Qualquer Via", do miolo.
        const selo = this.selosDasVias[n.tronco];
        const de = pai || (selo ? { x: selo.x, y: selo.y } : { x: n.x * 0.32, y: n.y * 0.32 });
        const mx = (de.x + n.x) / 2;
        const my = (de.y + n.y) / 2;
        const caminho = s("path", { class: "arv-fio", d: `M${de.x} ${de.y}Q${(mx * 1.05).toFixed(1)} ${(my * 1.05).toFixed(1)} ${n.x} ${n.y}`, "data-via": n.tronco });
        const aceso = (x) => x && ["aceso", "heranca", "concedida", "suspenso"].includes(x.estado);
        if (n.estado === "caminho" || (pai && pai.estado === "caminho" && (aceso(n) || n.estado === "caminho"))) caminho.dataset.estado = "caminho";
        else if (aceso(n) && (!pai || aceso(pai))) caminho.dataset.estado = "aceso";
        if (!pai) caminho.dataset.raiz = "";
        if (n.tronco === meu) caminho.dataset.ramo = "";
        if (this.foraNaMissao(n)) caminho.dataset.fora = "";
        fios.append(caminho);
        this.elFios[n.id] = caminho;
      }
      const g = this.no(n);
      if (this.foraNaMissao(n)) g.dataset.fora = "";
      nos.append(g);
      this.elNos[n.id] = g;
    });
    const clip = s("clipPath", { id: this.uid + "-roda", clipPathUnits: "objectBoundingBox" }, [s("circle", { cx: 0.5, cy: 0.5, r: 0.5 })]);
    mundo.append(s("defs", {}, [clip]), fundo, fios, this.medalhao(), this.dons(), this.selos(), this.portoes(), nos);
    this.efeitos = s("g", { class: "arv-efeitos" });
    mundo.append(this.efeitos);
    this.marcarCaminho();
    this.marcarTrilha();
  }

  no(n) {
    const g = s("g", { class: "arv-no", transform: `translate(${n.x} ${n.y})`, "data-no": n.id, "data-via": n.tronco, "data-estado": n.estado,
      role: "button", tabindex: "0", "aria-label": `${n.nome}, ${n.troncoNome}, ${n.galhoNome}, camada ${ROMANOS[n.camada]}: ${ESTADOS[n.estado] || n.estado}` });
    if (n.apice) g.dataset.apice = "";
    if (n.tronco === this.troncoDoHeroi()) g.dataset.ramo = "";
    const r = n.r;
    g.append(s("circle", { class: "arv-toque", r: TOQUE_MUNDO }), s("circle", { class: "arv-brilho", r: r + 11 }), s("circle", { class: "arv-pulso", r }),
      s("circle", { class: "arv-aura", r: r + 7 }));
    if (n.apice) g.append(s("circle", { class: "arv-apice", r: r + 15 }));
    if (n.estado === "caminho") {
      // A14: sem a gravura da técnica; só a marca do caminho.
      g.append(s("path", { class: "arv-moldura", d: moldura(n.selo ? n.selo.moldura : "anel", r) }), s("circle", { class: "arv-miolo", r }),
        s("path", { class: "arv-marca-caminho", d: "M0 -4l4 4-4 4-4-4z" }));
    } else if (n.icone) {
      // O anel (classe arv-miolo, para a seleção e o foco) fica por fora da arte e só se acende nesses dois casos.
      g.append(s("circle", { class: "arv-miolo", r: (raioDasGemas(n, r) + 2).toFixed(2) }), ...iconeNoNo(n, r, `${this.uid}-pedra-${n.id}`));
      g.dataset.icone = "";
    } else if (n.selo) {
      g.append(...desenharSelo(n.selo, r).childNodes);
    }
    const insignia = { heranca: "H", concedida: "K", suspenso: "…" }[n.estado];
    if (insignia) {
      const ix = r * 0.78;
      const iy = -r * 0.78;
      const t = s("text", { class: "arv-insignia-texto", x: ix.toFixed(1), y: (iy + 3.2).toFixed(1) });
      t.textContent = insignia;
      g.append(s("circle", { class: "arv-insignia", cx: ix.toFixed(1), cy: iy.toFixed(1), r: 6.5 }), t);
    }
    if (n.maestria) {
      // Cartão 122: as estrelas da maestria (I a III) acima do nó; sem maestria, o nó de sempre.
      const estrelas = s("text", { class: "arv-maestria", y: (-r - 6).toFixed(1), "font-size": 9 }); // unidade de mundo
      estrelas.textContent = "★".repeat(n.maestria);
      g.append(estrelas);
      g.setAttribute("aria-label", g.getAttribute("aria-label") + ", maestria " + MAESTRIA[n.maestria]);
    }
    const rotulo = s("text", { class: "arv-rotulo", y: (r + 20).toFixed(1) });
    linhasDoRotulo(n.nome).forEach((linha, i) => {
      const t = s("tspan", { x: 0, dy: i ? "1.1em" : 0 });
      t.textContent = linha;
      rotulo.append(t);
    });
    g.append(rotulo);
    g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.selecionar(n.id); } });
    return g;
  }

  // O centro da teia é o herói (QA do Erick, 22/12): a foto do topo da ficha num círculo emoldurado de ouro, no
  // tamanho do medalhão. Sem foto nem gravura da raça, a inicial do herói no mesmo círculo.
  medalhao() {
    const r = this.dados.mundo.medalhao;
    const g = s("g", { class: "arv-medalhao" });
    g.setAttribute("role", "img");
    this.elMedalhao = g;
    this.pintarMedalhao();
    g.dataset.raio = String(r);
    return g;
  }

  pintarMedalhao() {
    const g = this.elMedalhao;
    if (!g) return;
    const r = this.dados.mundo.medalhao;
    const heroi = this.dados.heroi || {};
    const nome = String(heroi.nome || "");
    const rf = r - 14; // raio da foto: dentro do aro de ouro
    const url = window.rpgRetrato && window.rpgRetrato.rosto ? window.rpgRetrato.rosto(heroi.retrato || null, { racaId: heroi.racaId, corpo: heroi.corpo }) : "";
    g.setAttribute("aria-label", nome ? "Você: " + nome : "Você");
    const inicial = () => {
      const t = s("text", { class: "arv-medalhao-inicial", y: (rf * 0.36).toFixed(1) });
      t.textContent = (nome.trim().charAt(0) || "?").toUpperCase();
      return t;
    };
    g.replaceChildren(s("circle", { class: "arv-medalhao-giro", r: r - 2 }), s("circle", { class: "arv-medalhao-fundo", r: rf }));
    if (url) {
      // A foto 3:4 corta pelo alto (o rosto fica em cima), como no topo e na carta do retrato.
      const img = s("image", { href: url, x: -rf, y: -rf, width: 2 * rf, height: 2 * rf, preserveAspectRatio: "xMidYMin slice",
        "clip-path": `url(#${this.uid}-roda)`, class: "arv-medalhao-foto" });
      img.addEventListener("error", () => { img.replaceWith(inicial()); g.dataset.foto = "inicial"; }, { once: true });
      img.addEventListener("load", () => { g.dataset.foto = "imagem"; }, { once: true });
      g.dataset.foto = "carregando";
      g.append(img);
    } else {
      g.dataset.foto = "inicial";
      g.append(inicial());
    }
    g.append(s("circle", { class: "arv-medalhao-aro", r: rf + 1.5 }));
  }

  // A troca de foto na Ficha chega aqui sem recarregar (static/retrato.js avisa), e o centro acompanha.
  ouvirRetrato() {
    const ouvir = (e) => {
      if (!this.raiz.isConnected) { document.removeEventListener("rpg-retrato", ouvir); return; }
      if (!e.detail || e.detail.personagemId !== String(this.o.personagemId)) return;
      this.dados.heroi = Object.assign({}, this.dados.heroi, { retrato: e.detail.retrato });
      this.pintarMedalhao();
    };
    document.addEventListener("rpg-retrato", ouvir);
  }

  // Os dons do herói (item 9 do QA): selos fixos num anel em volta da foto, só leitura. Até 5, num arco por cima da
  // foto; mais que isso, a volta inteira. Tocar abre o mesmo pergaminho das técnicas, sem Aprender nem custo.
  posicoesDosDons() {
    const dons = this.dados.dons || [];
    const n = dons.length;
    const passo = n > 5 ? (2 * Math.PI) / n : 0.62;
    const inicio = -Math.PI / 2 - (passo * (n - 1)) / 2;
    return dons.map((dom, i) => ({ dom, x: ANEL_DOS_DONS * Math.cos(inicio + i * passo), y: ANEL_DOS_DONS * Math.sin(inicio + i * passo) }));
  }

  dons() {
    const g = s("g", { class: "arv-dons" });
    this.elDons = {};
    this.posDons = {};
    const posicoes = this.posicoesDosDons();
    // Até 2 Dons, o lado de fora de cada selo está livre: os nomes aparecem de perto. Com 3 ou mais, o vizinho ocupa
    // esse lado e o nome só aparece no Dom tocado (arvore.css, .arv-dom-nome).
    if (posicoes.length <= 2) g.dataset.nomesDeLado = "";
    posicoes.forEach(({ dom, x, y }) => {
      const dg = s("g", { class: "arv-dom", transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})`, "data-dom": dom.id, role: "button", tabindex: "0",
        "aria-label": `Dom do herói: ${dom.nome}` });
      // O nome ao LADO do selo, para fora, em até duas linhas (cartão 167): embaixo, os nomes de dois Dons vizinhos se
      // sobrepunham e caíam em cima do aro da foto; numa linha só, o nome comprido alcançava o da Via vizinha. Do lado
      // esquerdo do herói, alinhado à direita; do direito (ou no meio), à esquerda.
      const esquerda = x < -1;
      const lado = ((esquerda ? -1 : 1) * (RAIO_DOM + 6)).toFixed(1);
      const t = s("text", { class: "arv-dom-nome", "text-anchor": esquerda ? "end" : "start" });
      const linhas = linhasDoRotulo(dom.nome, 9);
      linhas.forEach((linha, i) => {
        const l = s("tspan", { x: lado, y: 0, dy: `${(0.35 + (i - (linhas.length - 1) / 2) * 1.1).toFixed(2)}em` });
        l.textContent = linha;
        t.append(l);
      });
      dg.append(s("circle", { class: "arv-toque", r: TOQUE_DOM }), s("circle", { class: "arv-dom-aura", r: RAIO_DOM + 5 }),
        s("circle", { class: "arv-dom-fundo", r: RAIO_DOM }), gravura(gravuraDoDom(dom), RAIO_DOM * 1.1, 0, 0, { class: "arv-dom-gravura" }), t);
      dg.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.selecionar("dom:" + dom.id); } });
      g.append(dg);
      this.elDons[dom.id] = dg;
      this.posDons[dom.id] = { x, y };
    });
    return g;
  }

  // Onde fica o selo de cada Via: no começo do galho, encostado no centro (entre o medalhão e o primeiro anel).
  // Todas as Vias, Energia e Qualquer Via (11 selos), na ordem do círculo; cada um perto do meio do seu setor.
  posicoesDosSelos() {
    const d = this.dados;
    const m = d.mundo;
    const raio = (m.medalhao + m.camadas[0].de) / 2 + 12;
    const troncos = Object.keys(d.centros);
    const centros = troncos.map((t) => d.centros[t]);
    const passo = (2 * Math.PI) / troncos.length;
    const desvio = (a, b) => ((a - b + 3 * Math.PI) % (2 * Math.PI)) - Math.PI;
    // O anel de passo igual girado para ficar o mais perto possível dos meios dos setores (mínimos quadrados).
    let giro = 0;
    let melhor = Infinity;
    for (let i = -300; i <= 300; i++) {
      const g = centros[0] + (i / 300) * passo;
      const erro = centros.reduce((soma, c, k) => soma + desvio(g + k * passo, c) ** 2, 0);
      if (erro < melhor) { melhor = erro; giro = g; }
    }
    const pos = {};
    troncos.forEach((tronco, k) => {
      const a = centros[k] + ESPALHAR_SELOS * desvio(giro + k * passo, centros[k]);
      const largura = d.larguras[tronco] || 0.4;
      pos[tronco] = { x: raio * Math.cos(a), y: raio * Math.sin(a), r: Math.max(20, Math.min(RAIO_SELO_VIA, raio * largura * 0.44)) };
    });
    return pos;
  }

  // Os selos das Vias (item 3 e 8 do QA): o emblema ilustrado aprovado pelo Erick por cima do selo desenhado em
  // código. Se a imagem não vier, o desenhado fica — o marcador da Via nunca some.
  selos() {
    const g = s("g", { class: "arv-vias" });
    this.elSelos = {};
    Object.entries(this.selosDasVias).forEach(([tronco, p]) => {
      const prog = this.dados.progresso.find((x) => x.tronco === tronco);
      if (!prog) return;
      const nome = prog.nome.replace(" (sem Via)", "");
      // O emblema é um botão (Erick, 23/12 17:44): tocar explica a Via no mesmo pergaminho escuro das técnicas.
      const sg = s("g", { class: "arv-via-selo", transform: `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})`, "data-via": tronco, role: "button",
        tabindex: "0", "aria-label": `${nome}: ${prog.acesos} de ${prog.total} acesos. Tocar explica a Via` });
      if (tronco === this.troncoDoHeroi()) sg.dataset.minha = "";
      sg.append(s("circle", { class: "arv-toque", r: TOQUE_SELO_VIA }), s("circle", { class: "arv-via-fundo", r: p.r }),
        gravura(GRAVURA_DA_VIA[tronco] || "estrela", p.r * 1.1, 0, 0, { class: "arv-via-gravura" }));
      const arquivo = EMBLEMAS[tronco];
      if (arquivo) {
        const img = s("image", { href: "/static/img/vias/" + arquivo + "-256.webp", x: -p.r, y: -p.r, width: 2 * p.r, height: 2 * p.r,
          "clip-path": `url(#${this.uid}-roda)`, class: "arv-via-emblema" });
        sg.dataset.emblema = "carregando";
        img.addEventListener("load", () => { sg.dataset.emblema = "imagem"; }, { once: true });
        img.addEventListener("error", () => { img.remove(); sg.dataset.emblema = "reserva"; }, { once: true });
        sg.append(img);
      } else sg.dataset.emblema = "reserva";
      sg.append(s("circle", { class: "arv-via-aro", r: p.r }));
      // O nome embaixo de TODOS os emblemas (QA de 23/12 17:35), no tamanho da tela (o CSS divide pelo zoom).
      const t = s("text", { class: "arv-via-nome", y: (p.r + 4).toFixed(1) });
      // Bem nos lados do anel (até ~22° da horizontal) os vizinhos estão em cima e embaixo: o nome vai numa linha. No
      // resto, há vizinho ao lado ou na diagonal: nome longo quebra em duas.
      const deLado = Math.abs(p.x) > Math.abs(p.y) * 2.5;
      linhasDoRotulo(nome, deLado ? 99 : 9).forEach((linha, i) => {
        const l = s("tspan", { x: 0, dy: i ? "1.05em" : "0.9em" });
        l.textContent = linha;
        t.append(l);
      });
      sg.append(t);
      sg.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.selecionar("via:" + tronco); } });
      g.append(sg);
      this.elSelos[tronco] = sg;
    });
    return g;
  }

  portoes() {
    const g = s("g", { class: "arv-portoes" });
    this.elPortoes = {};
    const meu = this.troncoDoHeroi();
    if (meu === null || this.dados.centros[meu] === undefined) return g;
    const a = this.dados.centros[meu];
    this.dados.mestres.forEach((mestre) => {
      const r = Number(this.dados.mundo.portoes[mestre.camada]);
      const x = r * Math.cos(a);
      const y = r * Math.sin(a);
      const p = s("g", { class: "arv-portao", transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})`, "data-mestre": mestre.id, "data-estado": mestre.estado,
        role: "button", tabindex: "0", "aria-label": `${mestre.nome}: portão da camada ${ROMANOS[mestre.camada]}` });
      const t = s("text", { y: 48 });
      t.textContent = mestre.nome;
      p.append(s("circle", { class: "arv-toque", r: TOQUE_MUNDO, fill: "transparent" }), s("circle", { class: "arv-portao-aro", r: 30 }),
        s("path", { class: "arv-portao-coroa", d: "M-15 9h30M-14 9-16 -7l8 6 8-12 8 12 8-6-2 16" }), t);
      p.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.selecionar("mestre:" + mestre.id); } });
      g.append(p);
      this.elPortoes[mestre.id] = p;
    });
    return g;
  }

  marcarCaminho() {
    Object.values(this.elNos || {}).forEach((el) => { delete el.dataset.alvo; delete el.dataset.falta; });
    Object.values(this.elFios || {}).forEach((el) => delete el.dataset.alvo);
    if (!this.caminho) return;
    this.caminho.ids.forEach((id) => {
      if (this.elNos[id]) this.elNos[id].dataset.alvo = "";
      if (this.elFios[id] && this.porId[id].preRequisito) this.elFios[id].dataset.alvo = "";
    });
    this.caminho.faltam.forEach((id) => { if (this.elNos[id]) this.elNos[id].dataset.falta = ""; });
  }

  // Tocar num nó ilumina o caminho até ele: o próprio nó, os pré-requisitos em cadeia e os fios até o selo da Via.
  marcarTrilha() {
    Object.values(this.elNos || {}).forEach((el) => delete el.dataset.trilha);
    Object.values(this.elFios || {}).forEach((el) => delete el.dataset.trilha);
    Object.values(this.elSelos || {}).forEach((el) => delete el.dataset.trilha);
    const id = this.selecionado;
    if (!id || !this.porId[id]) return;
    const vistos = new Set();
    for (let n = this.porId[id]; n && !vistos.has(n.id); n = n.preRequisito && this.porId[n.preRequisito]) {
      vistos.add(n.id);
      if (this.elNos[n.id]) this.elNos[n.id].dataset.trilha = "";
      if (this.elFios[n.id]) this.elFios[n.id].dataset.trilha = "";
      if (!n.preRequisito && this.elSelos[n.tronco]) this.elSelos[n.tronco].dataset.trilha = "";
    }
  }

  // -------------------------------------------------------------- câmera: arrastar, pinça, roda
  medida() {
    const r = this.svg.getBoundingClientRect();
    return { w: r.width, h: r.height };
  }
  tamanho() {
    // Palco ainda oculto (painel da missão fechado, aba escondida): um tamanho de reserva; o observarTamanho
    // refaz a vista quando o palco ganha tamanho de verdade.
    const { w, h: alt } = this.medida();
    return { w: w || 360, h: alt || 400 };
  }
  aplicarCamera() {
    const c = this.cam;
    this.mundo.setAttribute("transform", `translate(${c.x.toFixed(1)} ${c.y.toFixed(1)}) scale(${c.k.toFixed(4)})`);
    this.raiz.style.setProperty("--arv-k", c.k.toFixed(4)); // CSSOM (a CSP barra só o atributo style)
    // O zoom de abertura deste palco: a partir dele, o nome das Vias cresce com o "+" (arvore.css, .arv-via-nome).
    this.raiz.style.setProperty("--arv-k0", (this.kAbertura || c.k).toFixed(4));
    this.raiz.dataset.rotulos = c.k >= ZOOM_ROTULOS ? "todos" : "poucos";
    // Os nomes das Vias junto dos selos são apertados no centro: aparecem de perto (o da Via do herói, sempre).
    if (c.k >= ZOOM_NOMES_VIAS) this.raiz.dataset.perto = ""; else delete this.raiz.dataset.perto;
  }
  zoomMin() {
    const { w, h: alt } = this.tamanho();
    return Math.min(w, alt) / (2 * this.dados.mundo.raio);
  }
  zoomEm(fator, cx, cy) {
    this.pararDeslize();
    const c = this.cam;
    const k = Math.min(ZOOM_MAX, Math.max(this.zoomMin(), c.k * fator));
    const f = k / c.k;
    c.x = cx - (cx - c.x) * f;
    c.y = cy - (cy - c.y) * f;
    c.k = k;
    this.mexeu = true;
    this.aplicarCamera();
  }
  zoomNoCentro(fator) {
    const { w, h: alt } = this.tamanho();
    this.zoomEm(fator, w / 2, alt / 2);
  }
  centrarEm(x, y, k) {
    this.pararDeslize();
    const { w, h: alt } = this.tamanho();
    this.cam = { k, x: w / 2 - x * k, y: alt / 2 - y * k };
    this.aplicarCamera();
  }
  zoomQueCabe(caixa) {
    const { w, h: alt } = this.tamanho();
    return Math.min(ZOOM_ABERTURA, (w - 2 * MARGEM_PX) / caixa.w, (alt - 2 * MARGEM_PX) / caixa.h);
  }
  // A vista inicial (QA do Erick, 23/12 17:29): o HERÓI no meio do palco — a foto do centro (0, 0) no centro da tela,
  // em pé e deitado. Até aqui a vista mirava o meio das raízes da Via do herói (ajuste de 22/12), que ficam num lado
  // só do primeiro anel: a câmera ia até lá e a foto caía fora do meio (no terço esquerdo, em paisagem). O zoom mostra
  // o centro e o primeiro anel em volta dele — os selos das Vias, com o nome embaixo: o de abertura (nome legível) ou o
  // que faz esse anel caber inteiro, nunca mais longe que o do toque de 44 px.
  enquadrar(tudo) {
    this.vistaTudo = Boolean(tudo);
    this.mexeu = false;
    if (tudo) {
      this.centrarEm(0, 0, this.zoomMin());
      return;
    }
    // Na missão em retrato (varredura visual, cartão 202): centrar o anel dos selos deixava a roda com a largura da
    // tela mas só ~metade da altura — o terço inferior do palco ficava vazio e o caminho aceso do herói saía pelo
    // topo. A abertura da missão enquadra o ramo dele (o centro, o selo da Via e os nós das duas primeiras camadas,
    // mais tudo que ele já acendeu em qualquer camada): o caminho preenche o palco de alto a baixo. Em paisagem e no
    // hub vale o enquadramento do centro, como sempre.
    if (this.o.modo === "usar") {
      const { w, h: alt } = this.tamanho();
      const caixa = alt > w ? this.caixaDoRamoNaMissao() : null;
      if (caixa) {
        // A doca dos dons mora no rodapé do palco: a altura útil do enquadramento desconta a faixa dela E o pedaço
        // do anel de selos que fica abaixo do herói (a âncora, embaixo) — sem isso, no 360×640 a doca cobria os
        // selos de baixo do anel (provado na prova visual desta frente: Transmutação atrás da doca).
        const altUtil = alt - ((this.dados.dons || []).length ? 128 : 0);
        const cabe = Math.min((w - 2 * MARGEM_PX) / caixa.w, (altUtil - 2 * MARGEM_PX) / caixa.h);
        const k = Math.min(ZOOM_ABERTURA, Math.max(this.zoomMin(), ZOOM_TOQUE, cabe));
        // Com o zoom do toque (44 px) o ramo fundo não cabe inteiro: a âncora é o herói — o centro da caixa desliza
        // só até o medalhão continuar inteiro na altura útil; corta a ponta do ramo, nunca o começo.
        const hw = w / (2 * k);
        const hh = altUtil / (2 * k);
        const folgaCentro = this.dados.mundo.medalhao + MARGEM_PX;
        const cx = hw > folgaCentro ? Math.max(-(hw - folgaCentro), Math.min(hw - folgaCentro, caixa.cx)) : 0;
        const cy = hh > folgaCentro ? Math.max(-(hh - folgaCentro), Math.min(hh - folgaCentro, caixa.cy)) : 0;
        this.kAbertura = k;
        this.pararDeslize();
        this.cam = { k, x: w / 2 - cx * k, y: altUtil / 2 - cy * k };
        this.aplicarCamera();
        return;
      }
    }
    // Cartão 343 (Erick, 30/12): no desktop também. O #716 abria o palco largo com a teia inteira (zoomMin, ~0,15 na
    // teia de raio ~1965): os 11 selos das Vias caíam num anel de ~30 px e os nomes ficavam um em cima do outro. Agora o
    // computador abre como o celular, no herói com o primeiro anel legível; o "−" e a roda chegam à teia inteira.
    const k = Math.max(this.zoomMin(), ZOOM_TOQUE, this.zoomQueCabe(this.caixaDoPrimeiroAnel()));
    this.kAbertura = k;
    this.centrarEm(0, 0, k);
  }
  // A caixa do ramo do herói na abertura da missão: o centro (com o medalhão), o selo da Via dele, os nós dele das
  // camadas 0–2 e qualquer nó já dele (aceso, herança ou concedida) em camada mais funda.
  caixaDoRamoNaMissao() {
    const meu = this.troncoDoHeroi();
    if (meu === null) return null;
    const pts = [{ x: 0, y: 0 }];
    const selo = this.selosDasVias && this.selosDasVias[meu];
    if (selo) pts.push(selo);
    (this.dados.nos || []).forEach((n) => {
      if (n.tronco === meu ? n.camada <= 2 : ["aceso", "heranca", "concedida"].includes(n.estado)) pts.push(n);
    });
    if (pts.length < 3) return null;
    const FOLGA = 90;
    const xs = pts.map((p) => p.x);
    const ys = pts.map((p) => p.y);
    return { cx: (Math.min(...xs) + Math.max(...xs)) / 2, cy: (Math.min(...ys) + Math.max(...ys)) / 2,
      w: Math.max(...xs) - Math.min(...xs) + 2 * FOLGA, h: Math.max(...ys) - Math.min(...ys) + 2 * FOLGA };
  }
  // O centro e o anel dos selos das Vias (unidades de mundo): uma caixa centrada no herói que leva cada selo inteiro e
  // o nome da Via embaixo dele.
  caixaDoPrimeiroAnel() {
    const selos = Object.values(this.selosDasVias || {});
    const raio = selos.length ? Math.max(...selos.map((p) => Math.hypot(p.x, p.y) + p.r)) + FOLGA_BAIXO : this.dados.mundo.medalhao;
    return { cx: 0, cy: 0, w: 2 * raio, h: 2 * raio };
  }
  // O palco muda de tamanho (painel que abre, aba que aparece, celular que gira): sem o jogador ter mexido, a vista
  // inicial é refeita no tamanho novo; depois que ele mexeu, o ponto do centro fica no centro.
  observarTamanho() {
    if (!window.ResizeObserver) return;
    this.ultimaMedida = this.medida();
    new ResizeObserver(() => {
      const antes = this.ultimaMedida;
      const agora = this.medida();
      this.ultimaMedida = agora;
      if (!agora.w || !agora.h || (agora.w === antes.w && agora.h === antes.h)) return;
      if (!this.mexeu || !antes.w || !antes.h) { this.enquadrar(this.vistaTudo); return; }
      this.pararDeslize();
      this.cam.x += (agora.w - antes.w) / 2;
      this.cam.y += (agora.h - antes.h) / 2;
      this.aplicarCamera();
      if (this.selecionado && this.porId[this.selecionado]) this.desviarDoPergaminho(this.porId[this.selecionado]);
    }).observe(this.palco);
  }
  // A câmera desliza (curta, ~0,3 s) até um alvo; sem animação para quem pediu menos movimento.
  deslizarPara(x, y, k) {
    this.pararDeslize();
    const de = Object.assign({}, this.cam);
    const para = { x, y, k: k ?? de.k };
    if (menosMovimento() || !window.requestAnimationFrame) { this.cam = para; this.aplicarCamera(); return; }
    const t0 = performance.now();
    const passo = (agora) => {
      const t = Math.min(1, (agora - t0) / 300);
      const e = 1 - Math.pow(1 - t, 3);
      this.cam = { x: de.x + (para.x - de.x) * e, y: de.y + (para.y - de.y) * e, k: de.k + (para.k - de.k) * e };
      this.aplicarCamera();
      this.deslize = t < 1 ? requestAnimationFrame(passo) : 0;
    };
    this.deslize = requestAnimationFrame(passo);
  }
  pararDeslize() {
    if (this.deslize) cancelAnimationFrame(this.deslize);
    this.deslize = 0;
  }
  // A parte do palco que o pergaminho não cobre (onde ele está ao fim da animação: offset*, sem o transform).
  areaLivre() {
    const { w, h: alt } = this.tamanho();
    const c = this.carta;
    if (c.dataset.vazia !== undefined || !c.offsetWidth) return { x0: 0, y0: 0, x1: w, y1: alt };
    const deLado = c.offsetWidth < w * 0.75; // cartão 187: a carta de lado tem a altura do conteúdo; a de baixo, a largura toda
    return deLado ? { x0: 0, y0: 0, x1: Math.max(w * 0.3, c.offsetLeft), y1: alt } : { x0: 0, y0: 0, x1: w, y1: Math.max(alt * 0.3, c.offsetTop) };
  }
  // Com o pergaminho aberto, a vista desliza o bastante para o nó escolhido não ficar atrás dele.
  desviarDoPergaminho(n) {
    if (!n || !this.cam) return;
    const a = this.areaLivre();
    const folga = Math.min(70, (a.x1 - a.x0) / 4, (a.y1 - a.y0) / 4);
    const sx = this.cam.x + n.x * this.cam.k;
    const sy = this.cam.y + n.y * this.cam.k;
    if (sx >= a.x0 + folga && sx <= a.x1 - folga && sy >= a.y0 + folga && sy <= a.y1 - folga) return;
    this.mexeu = true;
    this.deslizarPara((a.x0 + a.x1) / 2 - n.x * this.cam.k, (a.y0 + a.y1) / 2 - n.y * this.cam.k);
  }
  ligarCamera() {
    const svg = this.svg;
    const ponteiros = new Map();
    let arrasto = 0;
    let pinca = 0;
    let alvoDoToque = null;
    svg.addEventListener("pointerdown", (e) => {
      ponteiros.set(e.pointerId, { x: e.clientX, y: e.clientY });
      arrasto = 0;
      alvoDoToque = e.target.closest("[data-no], [data-mestre], [data-dom], .arv-via-selo");
      try { svg.setPointerCapture(e.pointerId); } catch (_) { /* sem captura: segue sem ela */ }
    });
    svg.addEventListener("pointermove", (e) => {
      const antes = ponteiros.get(e.pointerId);
      if (!antes) return;
      const agora = { x: e.clientX, y: e.clientY };
      ponteiros.set(e.pointerId, agora);
      if (ponteiros.size === 1) {
        arrasto += Math.abs(agora.x - antes.x) + Math.abs(agora.y - antes.y);
        if (arrasto < 6) return;
        this.pararDeslize();
        this.cam.x += agora.x - antes.x;
        this.cam.y += agora.y - antes.y;
        this.mexeu = true;
        this.aplicarCamera();
      } else if (ponteiros.size === 2) {
        const [a, b] = [...ponteiros.values()];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        const caixa = svg.getBoundingClientRect();
        if (pinca) this.zoomEm(dist / pinca, (a.x + b.x) / 2 - caixa.left, (a.y + b.y) / 2 - caixa.top);
        pinca = dist;
        arrasto = 99;
      }
    });
    const fim = (e) => {
      const toque = ponteiros.size === 1 && arrasto < 6;
      const tocou = toque && alvoDoToque;
      ponteiros.delete(e.pointerId);
      if (ponteiros.size < 2) pinca = 0;
      if (e.type !== "pointerup" || !toque) return;
      const alvo = alvoDoToque;
      alvoDoToque = null;
      if (tocou) this.selecionar(alvo.dataset.no || (alvo.dataset.dom ? "dom:" + alvo.dataset.dom : alvo.dataset.mestre ? "mestre:" + alvo.dataset.mestre : "via:" + alvo.dataset.via));
      else if (this.selecionado) this.fechar(); // tocar fora de um nó recolhe o pergaminho
    };
    svg.addEventListener("pointerup", fim);
    svg.addEventListener("pointercancel", fim);
    svg.addEventListener("wheel", (e) => {
      e.preventDefault();
      const caixa = svg.getBoundingClientRect();
      this.zoomEm(e.deltaY < 0 ? 1.12 : 0.89, e.clientX - caixa.left, e.clientY - caixa.top);
    }, { passive: false });
  }
  // ESC com o pergaminho aberto só recolhe o pergaminho; o ESC seguinte fecha a tela cheia (static/app.js). Na
  // captura, antes do ouvinte da página, que respeita o defaultPrevented.
  ligarTeclas() {
    const tecla = (e) => {
      if (!this.raiz.isConnected) { document.removeEventListener("keydown", tecla, true); return; }
      if (e.key !== "Escape" || e.defaultPrevented || !this.selecionado || !this.raiz.checkVisibility || !this.raiz.checkVisibility()) return;
      if (document.querySelector("dialog[open]")) return;
      e.preventDefault();
      this.fechar();
    };
    document.addEventListener("keydown", tecla, true);
  }

  // -------------------------------------------------------------- seleção e pergaminho
  selecionar(id) {
    const trocou = this.selecionado && this.selecionado !== id;
    this.selecionado = id;
    Object.values(this.elNos).forEach((el) => delete el.dataset.selecionado);
    Object.values(this.elPortoes || {}).forEach((el) => delete el.dataset.selecionado);
    Object.values(this.elDons || {}).forEach((el) => delete el.dataset.selecionado);
    Object.values(this.elSelos || {}).forEach((el) => delete el.dataset.selecionado);
    if (this.elNos[id]) this.elNos[id].dataset.selecionado = "";
    if (id.startsWith("via:") && this.elSelos[id.slice(4)]) this.elSelos[id.slice(4)].dataset.selecionado = "";
    if (id.startsWith("mestre:") && this.elPortoes[id.slice(7)]) this.elPortoes[id.slice(7)].dataset.selecionado = "";
    if (id.startsWith("dom:") && this.elDons[id.slice(4)]) this.elDons[id.slice(4)].dataset.selecionado = "";
    if (this.caminho && this.caminho.alvo !== id) { this.caminho = null; this.marcarCaminho(); }
    this.marcarTrilha();
    this.mostrarCarta(trocou);
    const n = this.porId[id] || (id.startsWith("mestre:") ? this.pontoDoPortao(id.slice(7)) : null) || (id.startsWith("dom:") ? this.posDons[id.slice(4)] : null) ||
      (id.startsWith("via:") ? this.selosDasVias[id.slice(4)] : null);
    if (n) this.desviarDoPergaminho(n);
  }

  pontoDoPortao(mestreId) {
    const el = this.elPortoes && this.elPortoes[mestreId];
    const m = el && /translate\(([-\d.]+) ([-\d.]+)\)/.exec(el.getAttribute("transform"));
    return m ? { x: Number(m[1]), y: Number(m[2]) } : null;
  }

  // Abre (desenrola), troca (animação curta) ou recolhe o pergaminho. O conteúdo fica durante o recolher.
  mostrarCarta(trocou) {
    const carta = this.carta;
    const id = this.selecionado;
    const n = id && !id.startsWith("mestre:") ? this.porId[id] : null;
    const via = id && id.startsWith("via:") && this.selosDasVias[id.slice(4)] ? id.slice(4) : null;
    const mestre = id && id.startsWith("mestre:") ? this.dados.mestres.find((m) => m.id === id.slice(7)) : null;
    const dom = id && id.startsWith("dom:") ? (this.dados.dons || []).find((x) => x.id === id.slice(4)) : null;
    const lista = id === "dons" && (this.dados.dons || []).length;
    if (!n && !mestre && !dom && !lista && via === null) {
      carta.dataset.vazia = "";
      carta.inert = true;
      return;
    }
    const conteudo = n ? this.conteudoDaCarta(n) : mestre ? this.conteudoDoMestre(mestre) : dom ? this.conteudoDoDom(dom)
      : via !== null ? this.conteudoDaVia(via) : this.conteudoDosDons();
    carta.dataset.via = n ? n.tronco : via !== null ? via : (this.troncoDoHeroi() ?? "");
    carta.setAttribute("aria-label", via !== null ? "Pergaminho da Via" : "Pergaminho da técnica");
    if (dom || lista) carta.dataset.dom = ""; else delete carta.dataset.dom;
    this.papel.replaceChildren(...conteudo);
    this.papel.scrollTop = 0;
    if (trocou && carta.dataset.vazia === undefined) {
      delete carta.dataset.troca;
      void carta.offsetWidth; // reinicia a animação curta de troca
      carta.dataset.troca = "";
    }
    delete carta.dataset.vazia;
    carta.inert = false;
  }

  fechar() {
    this.selecionado = null;
    Object.values(this.elNos).forEach((el) => delete el.dataset.selecionado);
    Object.values(this.elPortoes || {}).forEach((el) => delete el.dataset.selecionado);
    Object.values(this.elDons || {}).forEach((el) => delete el.dataset.selecionado);
    Object.values(this.elSelos || {}).forEach((el) => delete el.dataset.selecionado);
    this.marcarTrilha();
    this.mostrarCarta();
  }

  topoDaCarta(arte, titulo, meta) {
    const fechar = h("button", { type: "button", className: "arv-carta-fechar", textContent: "×" });
    fechar.setAttribute("aria-label", "Fechar o pergaminho");
    fechar.addEventListener("click", () => this.fechar());
    return h("div", { className: "arv-carta-topo" }, [arte, h("div", {}, [h("h3", { textContent: titulo }), h("p", { className: "arv-carta-meta", textContent: meta })]), fechar]);
  }

  arteDaCarta(n) {
    const caixa = h("div", { className: "arv-carta-arte" });
    caixa.dataset.via = n.tronco;
    if (n.icone && n.estado !== "caminho") {
      // A pintura grande na carta; se falhar, a carta volta ao selo desenhado (nunca imagem quebrada).
      const img = h("img", { src: n.icone, alt: "", decoding: "async", width: 256, height: 256 });
      // Cartão 288: recortada na pedra e nas gemas da própria arte; a escala põe as pontas das gemas na borda da caixa.
      const borda = bordaDoIcone(n);
      img.style.setProperty("clip-path", recorteCss(borda)); // CSSOM (a CSP barra só o atributo style)
      img.style.setProperty("transform", `scale(${(0.5 / borda.gemas).toFixed(4)})`);
      img.addEventListener("error", () => { delete caixa.dataset.icone; caixa.replaceChildren(this.seloDaCarta(n)); }, { once: true });
      caixa.dataset.icone = "";
      caixa.append(img);
      return caixa;
    }
    caixa.append(this.seloDaCarta(n));
    return caixa;
  }

  seloDaCarta(n) {
    const svg = s("svg", { viewBox: "-40 -40 80 80", "aria-hidden": "true" });
    const g = s("g", { class: "arv-no", "data-via": n.tronco, "data-estado": n.estado === "travado" ? "disponivel" : n.estado });
    if (n.estado === "caminho") {
      g.append(s("path", { class: "arv-moldura", d: moldura(n.selo ? n.selo.moldura : "anel", 26) }), s("circle", { class: "arv-miolo", r: 26 }),
        s("path", { class: "arv-marca-caminho", d: "M0 -6l6 6-6 6-6-6z" }));
    } else if (n.selo) {
      g.append(...desenharSelo(n.selo, 26).childNodes);
    }
    svg.append(g); // as gravuras vêm do <defs> da teia (mesmo documento): ids únicos
    return svg;
  }

  conteudoDaCarta(n) {
    const partes = [this.topoDaCarta(this.arteDaCarta(n), n.nome, `${n.troncoNome} · ${n.galhoNome} · camada ${camadaNaFrase(n.camadaNome)}`)];
    const estado = h("p", { className: "arv-carta-estado", textContent: ESTADOS[n.estado] || n.estado });
    estado.dataset.estado = n.estado;
    partes.push(estado);
    if (n.estado === "caminho") {
      partes.push(h("p", { className: "arv-carta-nota", textContent: "Caminho de herança: aceso de graça para ligar a sua herança. Abre o pré-requisito, mas não é técnica utilizável — você não a usa na missão." }));
    } else {
      partes.push(h("p", { className: "arv-carta-efeito", textContent: n.efeito }));
    }
    const numeros = h("dl", { className: "arv-carta-numeros" });
    const par = (dt, dd) => numeros.append(h("div", {}, [h("dt", { textContent: dt }), h("dd", { textContent: dd })]));
    par("Custo", n.custoPe ? n.custoPe + " PE" : "não gasta PE");
    par("Círculo", ROMANOS[n.circulo] + " de VI");
    // Achado jogando em 30/12: a técnica que já é sua ainda dizia "Aprender · 1 ponto", como se faltasse aprender.
    // Já sua (acesa, herança ou concedida), a linha diz isso; o custo em pontos só aparece para o que falta aprender.
    if (JA_SUA.has(n.estado)) par("Aprender", "já aprendida");
    else par("Aprender", n.custo + " ponto");
    if (n.portao) par("Portão", (n.portao.atributoNome || "atributo") + " " + n.portao.minimo + "+");
    const maestrias = this.dados.maestrias;
    if (maestrias && n.maestriaAceita && (n.maestria || n.utilizavel)) {
      par("Maestria", n.maestria ? "★".repeat(n.maestria) + "☆".repeat(maestrias.max - n.maestria) + " · " + MAESTRIA[n.maestria] + " de III" : "nenhuma ainda");
    }
    partes.push(numeros);
    if (maestrias && n.maestria) partes.push(h("p", { className: "arv-carta-nota", textContent: "Maestria " + MAESTRIA[n.maestria] + ": " + efeitoDaMaestria(n, n.maestria) + " no total." }));
    if (n.estado === "heranca") partes.push(h("p", { className: "arv-carta-nota", textContent: "Herança: você já sabia esta técnica; ela acendeu sem custo." }));
    if (n.estado === "suspenso" || n.estado === "concedida") partes.push(h("p", { className: "arv-carta-nota", textContent: n.motivo }));
    if (n.faltas && n.faltas.length && n.estado !== "suspenso") {
      partes.push(h("p", { className: "arv-carta-meta", textContent: "O que falta:" }));
      partes.push(h("ul", { className: "arv-faltas" }, n.faltas.map((f) => h("li", {}, [h("b", { textContent: TIPOS_FALTA[f.tipo] || f.tipo }), h("span", { textContent: f.texto })]))));
    }
    if (!this.dados.usaTecnicas) partes.push(h("p", { className: "arv-carta-nota", textContent: this.semTecnicas() }));
    else partes.push(this.acoesDaCarta(n));
    return partes;
  }

  mestrePendente(n) {
    return (this.dados.mestres || []).filter((m) => m.camada <= n.camada && m.estado !== "concluido").pop() || null;
  }

  acoesDaCarta(n) {
    const acoes = h("div", { className: "arv-carta-acoes" });
    if (this.o.modo === "usar") {
      if (!n.utilizavel) {
        acoes.append(h("p", { className: "arv-carta-nota", textContent: "Apagada: só leitura na missão. Aprende-se fora dela, na tela do herói." }));
      } else if (n.modo === "reacao") {
        acoes.append(h("p", { className: "arv-carta-nota", textContent: "Reação: dispara sozinha quando o momento chega." }));
      } else {
        const pe = Number(this.o.pe || 0);
        const usar = h("button", { type: "button", className: "botao-selo", textContent: "Usar · " + (n.custoPe ? n.custoPe + " PE" : "grátis") });
        usar.disabled = Boolean(this.o.bloqueado) || n.custoPe > pe;
        usar.addEventListener("click", () => this.o.escrever && this.o.escrever(textoDeUso(n, this.o.alvo)));
        acoes.append(usar);
        if (n.custoPe > pe) acoes.append(h("p", { className: "arv-carta-nota", textContent: "Faltam PE: custa " + n.custoPe + ", você tem " + pe + "." }));
      }
      return acoes;
    }
    if (n.preRequisito && !n.utilizavel) {
      const acender = h("button", { type: "button", className: "arv-acender", textContent: "Acender o caminho" });
      acender.addEventListener("click", () => this.acenderCaminho(n.id));
      acoes.append(acender);
    }
    const maestrias = this.dados.maestrias;
    if (maestrias && n.maestriaAceita && n.utilizavel && (n.maestria || 0) < maestrias.max) {
      const proxima = (n.maestria || 0) + 1;
      const aprimorar = h("button", { type: "button", className: n.podeAprender ? "botao-secundario arv-aprimorar" : "botao-selo arv-aprimorar",
        textContent: "Aprimorar · Maestria " + MAESTRIA[proxima] + " · " + rotuloRunas(maestrias.custos[String(proxima)]) });
      aprimorar.addEventListener("click", () => this.aprimorar(n, proxima, aprimorar));
      acoes.append(aprimorar);
    }
    if (n.podeAprender) {
      const mestre = this.mestrePendente(n);
      const rotulo = (n.estado === "caminho" ? "Aprender (vira técnica sua) · " : "Aprender · ") + n.custo + " ponto" + (mestre ? " + " + rotuloRunas(mestre.runas) : "");
      const aprender = h("button", { type: "button", className: "botao-selo arv-aprender", textContent: rotulo });
      aprender.addEventListener("click", () => this.aprender(n, mestre, aprender));
      acoes.append(aprender);
    }
    return acoes;
  }

  conteudoDoMestre(m) {
    const arte = h("div", { className: "arv-carta-arte" });
    arte.append(s("svg", { viewBox: "-40 -40 80 80", "aria-hidden": "true" }, [s("g", { class: "arv-portao", "data-estado": m.estado }, [
      s("circle", { class: "arv-portao-aro", r: 30 }), s("path", { class: "arv-portao-coroa", d: "M-15 9h30M-14 9-16 -7l8 6 8-12 8 12 8-6-2 16" })])]));
    const estados = { concluido: "Concluído", pronto: "Pronto para concluir", falta_taxa: "Falta a taxa", falta_investimento: "Falta investimento", falta_anterior: "Falta o Mestre anterior" };
    const partes = [this.topoDaCarta(arte, m.nome, "Portão da camada " + camadaNaFrase(m.camadaNome)), h("p", { className: "arv-carta-estado", textContent: estados[m.estado] || m.estado })];
    const numeros = h("dl", { className: "arv-carta-numeros" });
    numeros.append(h("div", {}, [h("dt", { textContent: "Investimento" }), h("dd", { textContent: m.temProprios + "/" + m.nosProprios + " técnicas da sua Via" })]),
      h("div", {}, [h("dt", { textContent: "Taxa" }), h("dd", { textContent: rotuloRunas(m.runas) })]));
    partes.push(numeros);
    if (m.motivo) partes.push(h("p", { className: "arv-carta-nota", textContent: m.motivo }));
    partes.push(h("p", { className: "arv-carta-nota", textContent: "Da camada " + ROMANOS[m.camada] + " em diante, todo nó passa por este Mestre. Aprender o primeiro nó da camada conclui o Mestre na mesma hora, se o investimento e as Runas estiverem prontos." }));
    if (this.o.modo === "progredir" && m.estado === "pronto") {
      const b = h("button", { type: "button", className: "botao-selo", textContent: "Concluir o " + m.nome + " · " + rotuloRunas(m.runas) });
      b.addEventListener("click", () => this.concluirMestre(m, b));
      partes.push(h("div", { className: "arv-carta-acoes" }, [b]));
    }
    return partes;
  }

  // O pergaminho de um dom: o mesmo papel das técnicas, só leitura — nome, origem, o que faz e como usar.
  // O que a Via é e faz (Erick, 23/12 17:44). O texto vem do servidor (app/arvore_tela.py::SOBRE_AS_VIAS, a tabela do
  // catálogo palavra por palavra); a Via sem descrição oficial mostra só o que o jogo já diz dela (regra e progresso).
  conteudoDaVia(tronco) {
    const d = this.dados;
    const prog = d.progresso.find((x) => x.tronco === tronco) || { nome: tronco, acesos: 0, total: 0 };
    const sobre = (d.vias || {})[tronco] || {};
    const nome = prog.nome.replace(" (sem Via)", "");
    const minha = tronco === this.troncoDoHeroi();
    const arte = h("div", { className: "arv-carta-arte arv-carta-arte-via" });
    arte.dataset.via = tronco;
    const svg = s("svg", { viewBox: "-40 -40 80 80", "aria-hidden": "true" });
    svg.append(s("circle", { class: "arv-via-fundo", r: 40 }), gravura(GRAVURA_DA_VIA[tronco] || "estrela", 44, 0, 0, { class: "arv-via-gravura" }));
    if (EMBLEMAS[tronco]) {
      const img = s("image", { href: "/static/img/vias/" + EMBLEMAS[tronco] + "-256.webp", x: -40, y: -40, width: 80, height: 80 });
      img.addEventListener("error", () => img.remove(), { once: true });
      svg.append(img);
    }
    arte.append(svg);
    const meta = tronco === "*" ? "Técnicas de todas as Vias" : tronco === "" ? "Energia sem Via" : "Via de Energia";
    const partes = [this.topoDaCarta(arte, nome, meta)];
    const proprios = d.troncosProprios || [];
    const estado = minha ? "A sua Via" : proprios.includes(tronco) || tronco === "*" ? "Aberta para você" : "Outra Via";
    const linhaEstado = h("p", { className: "arv-carta-estado", textContent: estado + " · " + prog.acesos + " de " + prog.total + " acesas" });
    linhaEstado.dataset.estado = minha ? "aceso" : "via";
    partes.push(linhaEstado);
    if (sobre.sabor) partes.push(h("p", { className: "arv-carta-efeito arv-via-sabor", textContent: sobre.sabor + "." }));
    const numeros = h("dl", { className: "arv-carta-numeros arv-via-sobre" });
    const par = (rotulo, valor) => { if (valor) numeros.append(h("div", {}, [h("dt", { textContent: rotulo }), h("dd", { textContent: valor })])); };
    par("O que faz", sobre.regra);
    par("Custo", sobre.custo);
    par("Atributo", sobre.atributo);
    if (minha && d.reserva) par("Sua reserva", d.reserva.nome + " — " + this.circulosDaReserva(d.reserva.niveis));
    if (numeros.childNodes.length) partes.push(numeros);
    if (!sobre.sabor && !sobre.regra) partes.push(h("p", { className: "arv-carta-nota", textContent: "Esta Via ainda não tem descrição no jogo." }));
    const voltar = h("button", { type: "button", className: "arv-via-voltar", textContent: "Voltar à teia" });
    voltar.addEventListener("click", () => this.fechar());
    partes.push(h("div", { className: "arv-carta-acoes" }, [voltar]));
    return partes;
  }

  // "Círculos I e II no nível 1, III no 3, …" (a tabela de tiers do motor, a mesma do Círculo no topo).
  circulosDaReserva(niveis) {
    const porNivel = new Map();
    Object.entries(niveis || {}).sort((a, b) => Number(a[0]) - Number(b[0])).forEach(([c, nivel]) => {
      if (!porNivel.has(nivel)) porNivel.set(nivel, []);
      porNivel.get(nivel).push(ROMANOS[Number(c)]);
    });
    const trechos = [...porNivel.entries()].map(([nivel, cs], i) => {
      const quais = cs.length > 1 ? cs.slice(0, -1).join(", ") + " e " + cs[cs.length - 1] : cs[0];
      return (i ? quais : "círculo" + (cs.length > 1 ? "s " : " ") + quais) + (i ? " no " : " no nível ") + nivel;
    });
    return trechos.join(", ") + ".";
  }

  arteDoDom(dom) {
    const caixa = h("div", { className: "arv-carta-arte arv-carta-arte-dom" });
    caixa.append(s("svg", { viewBox: "-40 -40 80 80", "aria-hidden": "true" }, [s("g", { class: "arv-dom" }, [
      s("circle", { class: "arv-dom-fundo", r: 30 }), gravura(gravuraDoDom(dom), 34, 0, 0, { class: "arv-dom-gravura" })])]));
    return caixa;
  }

  detalheDoDom(dom) {
    return [
      h("p", { className: "arv-carta-efeito", textContent: dom.regra || "" }),
      h("p", { className: "arv-carta-uso" }, [h("b", { textContent: "Como usar: " }), dom.comoUsar || ""]),
    ];
  }

  conteudoDoDom(dom) {
    const estado = h("p", { className: "arv-carta-estado", textContent: "Dom do herói — sempre seu, sem custo de PE" });
    estado.dataset.estado = "dom";
    return [this.topoDaCarta(this.arteDoDom(dom), dom.nome, origemDoDom(dom)), estado, ...this.detalheDoDom(dom),
      h("p", { className: "arv-carta-nota", textContent: "Vem da classe, da subclasse, do nível ou do kit: não se aprende na Árvore e não gasta pontos." })];
  }

  conteudoDosDons() {
    const dons = this.dados.dons || [];
    const arte = h("div", { className: "arv-carta-arte arv-carta-arte-dom" });
    arte.append(s("svg", { viewBox: "-40 -40 80 80", "aria-hidden": "true" }, [s("g", { class: "arv-dom" }, [
      s("circle", { class: "arv-dom-fundo", r: 30 }), gravura("estrela", 34, 0, 0, { class: "arv-dom-gravura" })])]));
    const lista = h("ul", { className: "arv-dons-lista" }, dons.map((dom) => h("li", { className: "arv-dom-item" }, [
      h("h4", {}, [dom.nome, h("small", { textContent: " · " + origemDoDom(dom) })]), ...this.detalheDoDom(dom)])));
    return [this.topoDaCarta(arte, "Dons do herói", dons.length + (dons.length === 1 ? " dom" : " dons") + " · sem custo de PE"), lista];
  }

  // -------------------------------------------------------------- ações
  async acenderCaminho(id) {
    try {
      const dados = await pedir("/api/personagens/" + this.o.personagemId + "/arvore?alvo=" + encodeURIComponent(id));
      this.caminho = dados.caminho;
      this.marcarCaminho();
      const ids = (this.caminho && this.caminho.ids) || [];
      if (ids.length) {
        // O caminho inteiro na parte da teia que o pergaminho não cobre.
        const a = this.areaLivre();
        const xs = ids.map((i) => this.porId[i].x);
        const ys = ids.map((i) => this.porId[i].y);
        const larg = Math.max(...xs) - Math.min(...xs) + 220;
        const altura = Math.max(...ys) - Math.min(...ys) + 220;
        const k = Math.max(this.zoomMin(), Math.min(1, (a.x1 - a.x0) / larg, (a.y1 - a.y0) / altura));
        const cx = (Math.max(...xs) + Math.min(...xs)) / 2;
        const cy = (Math.max(...ys) + Math.min(...ys)) / 2;
        this.mexeu = true;
        this.deslizarPara((a.x0 + a.x1) / 2 - cx * k, (a.y0 + a.y1) / 2 - cy * k, k);
      }
      if (this.o.avisar && this.caminho) {
        const faltam = this.caminho.faltam.length;
        this.o.avisar(faltam ? "Caminho aceso: " + (faltam === 1 ? "falta 1 nó, pulsando" : "faltam " + faltam + " nós, pulsando") + " na teia." : "Esse caminho já está todo aceso.");
      }
    } catch (erro) {
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  async confirmar(titulo, texto, botao) {
    if (!window.rpgConfirmar) return true;
    return window.rpgConfirmar({ titulo, texto, confirmar: botao, cancelar: "Agora não" });
  }

  async aprender(n, mestre, botao) {
    if (mestre && !(await this.confirmar("Aprender " + n.nome + "?", "Este nó cruza o portão do " + mestre.nome + ": a taxa de " + rotuloRunas(mestre.runas) + " sai junto com o ponto.", "Aprender · " + rotuloRunas(mestre.runas)))) return;
    botao.disabled = true;
    try {
      const r = await pedir("/api/personagens/" + this.o.personagemId + "/arvore/aprender", { no: n.id, chave: "aprender-" + n.id + "-" + Date.now() });
      this.atualizar(r.arvore);
      this.estouro(n.id);
      this.acenderRamo(n.id);
      if (this.o.avisar) this.o.avisar((r.linhas || []).join(" "));
      if (this.o.aoMudar) this.o.aoMudar(r);
    } catch (erro) {
      botao.disabled = false;
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  // Cartão 122: a maestria da técnica acesa. O servidor confere a técnica, o Mestre (III de círculo 5) e as Runas.
  async aprimorar(n, proxima, botao) {
    const m = this.dados.maestrias;
    const custo = rotuloRunas(m.custos[String(proxima)]);
    if (!(await this.confirmar("Aprimorar " + n.nome + "?", "Maestria " + MAESTRIA[proxima] + ": " + efeitoDaMaestria(n, proxima) + " no total. Custa " + custo + "; se você refizer a Árvore e apagar esta técnica, as Runas voltam inteiras.", "Aprimorar · " + custo))) return;
    botao.disabled = true;
    try {
      const r = await pedir("/api/personagens/" + this.o.personagemId + "/arvore/maestria", { tecnica: n.id, chave: "maestria-" + n.id + "-" + proxima });
      this.atualizar(r.arvore);
      if (this.o.avisar) this.o.avisar((r.linhas || []).join(" "));
      if (this.o.aoMudar) this.o.aoMudar(r);
    } catch (erro) {
      botao.disabled = false;
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  async concluirMestre(m, botao) {
    if (!(await this.confirmar("Concluir o " + m.nome + "?", "O " + m.nome + " cobra " + rotuloRunas(m.runas) + ".", "Concluir · " + rotuloRunas(m.runas)))) return;
    botao.disabled = true;
    try {
      const r = await pedir("/api/personagens/" + this.o.personagemId + "/arvore/mestre", { mestre: m.id, chave: "mestre-" + m.id + "-" + Date.now() });
      this.atualizar(r.arvore);
      if (this.o.avisar) this.o.avisar((r.linhas || []).join(" "));
      if (this.o.aoMudar) this.o.aoMudar(r);
    } catch (erro) {
      botao.disabled = false;
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  async refazer(botao) {
    const base = "/api/personagens/" + this.o.personagemId + "/arvore/respec";
    try {
      const previa = await pedir(base + "/previa", {});
      if (!previa.podeFazer) { if (this.o.avisar) this.o.avisar(previa.motivo, "erro"); return; }
      const nomes = (lista) => lista.map((x) => x.nome).join(", ");
      const partes = [previa.pontosDevolvidos === 1 ? "Volta 1 ponto." : "Voltam " + previa.pontosDevolvidos + " pontos."];
      if (previa.apagam.length) partes.push("Apagam: " + nomes(previa.apagam) + ".");
      if (previa.voltamACaminho.length) partes.push("Voltam a ser caminho de herança: " + nomes(previa.voltamACaminho) + ".");
      if (previa.mestresPerdidos.length) partes.push("Deixam de valer: " + nomes(previa.mestresPerdidos) + ".");
      partes.push("Herança, caminho de herança e técnicas do kit ficam.");
      const preco = previa.custo ? rotuloRunas(previa.custo) : "grátis (o primeiro)";
      if (!(await this.confirmar("Refazer a Árvore?", partes.join(" ") + " Custo: " + preco + ".", "Refazer · " + preco))) return;
      botao.disabled = true;
      const r = await pedir(base, { chave: "respec-" + Date.now() });
      this.atualizar(r.arvore);
      if (this.o.avisar) this.o.avisar((r.linhas || []).join(" "));
      if (this.o.aoMudar) this.o.aoMudar(r);
    } catch (erro) {
      botao.disabled = false;
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  // A teia redesenha sem recarregar a página e sem perder a câmera nem o pergaminho aberto.
  atualizar(dados) {
    if (!dados) return;
    // O estado que volta das ações (aprender, Mestre, refazer) não repete o herói: o centro fica com o que tinha.
    if (!dados.heroi && this.dados.heroi) dados.heroi = this.dados.heroi;
    if (!dados.dons && this.dados.dons) dados.dons = this.dados.dons;
    this.dados = dados;
    const cam = this.cam;
    const sel = this.selecionado;
    this.raiz.querySelector(".arv-cabeca").replaceWith(this.cabeca());
    this.caminho = null;
    this.desenharMundo();
    this.pararDeslize();
    this.cam = cam;
    this.mexeu = true; // a câmera do jogador fica, mesmo que o palco mude de tamanho depois
    this.aplicarCamera();
    this.selecionado = sel;
    if (sel && (this.porId[sel] || sel.startsWith("mestre:") || sel.startsWith("dom:") || sel === "dons")) {
      if (this.elNos[sel]) this.elNos[sel].dataset.selecionado = "";
      if (sel.startsWith("dom:") && this.elDons[sel.slice(4)]) this.elDons[sel.slice(4)].dataset.selecionado = "";
      this.marcarTrilha();
      this.mostrarCarta();
    } else this.fechar();
  }

  // Modo uso: a cada turno a partida manda PE, alvo e bloqueio novos; a teia fica (câmera e pergaminho abertos).
  atualizarUso({ pe, alvo, bloqueado }) {
    Object.assign(this.o, { pe, alvo, bloqueado });
    this.raiz.querySelector(".arv-cabeca").replaceWith(this.cabeca());
    if (this.selecionado) this.mostrarCarta();
  }

  // Onda 4 (item 6): a luz percorre só o ramo do nó aprendido, do selo da Via até ele (static/animar.js, acenderRamo).
  acenderRamo(id) {
    const ramo = [];
    for (let n = this.porId[id]; n && !ramo.includes(n); n = n.preRequisito && this.porId[n.preRequisito]) ramo.unshift(n);
    if (window.rpgAnimar) window.rpgAnimar.acenderRamo(ramo.map((n) => this.elFios[n.id]), this.elNos[id]);
  }

  estouro(id) {
    const n = this.porId[id];
    if (!n || !this.efeitos) return;
    const anel = s("circle", { class: "arv-estouro", cx: n.x, cy: n.y, r: n.r + 6 });
    this.efeitos.append(anel);
    setTimeout(() => anel.remove(), 800);
  }
}
