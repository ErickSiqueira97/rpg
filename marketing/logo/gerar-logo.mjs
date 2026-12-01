// Logo do RPG Multiverso, gerado por código.
// Emblema: d20 de pedra rúnica com a fenda dourada (a Cicatriz do Multiverso) dentro de um anel de bússola.
// Nome: IM Fell English SC e EB Garamond Itálico (OFL), convertidos em contornos — o SVG não depende de fonte instalada.
// Uso: node gerar-logo.mjs  →  saida/*.svg e saida/png/*.png
import fs from "node:fs";
import path from "node:path";
import opentype from "opentype.js";
import puppeteer from "puppeteer-core";

const FELL = opentype.loadSync("fontes/IMFellEnglishSC-Regular.ttf");
const GARAMOND = opentype.loadSync("fontes/EBGaramond-Italic.ttf");
const SAIDA = path.resolve("saida");
fs.mkdirSync(path.join(SAIDA, "png"), { recursive: true });

// Cores do jogo (static/gravura.css): tema escuro e tema claro (pergaminho).
const TEMAS = {
  escuro: { tinta: "#ecdfc4", ouro: "#cfa94a", ouroClaro: "#ffd98a", sepia: "#ccae88", disco: "#1b140d", aro: "#cfa94a" },
  claro: { tinta: "#2b1d12", ouro: "#9a7424", ouroClaro: "#c99a3a", sepia: "#5a3f27", disco: "#efe3c7", aro: "#8a6c4c" },
};

const f = (n) => +n.toFixed(2);

// ------------------------------------------------------------------ texto → contornos
function medir(fonte, texto, tamanho, espaco = 0) {
  let x = 0;
  const glifos = fonte.stringToGlyphs(texto);
  glifos.forEach((g, i) => {
    x += (g.advanceWidth / fonte.unitsPerEm) * tamanho;
    if (i < glifos.length - 1) {
      x += (fonte.getKerningValue(g, glifos[i + 1]) / fonte.unitsPerEm) * tamanho + espaco * tamanho;
    }
  });
  return x;
}

function textoPath(fonte, texto, tamanho, cx, baseline, espaco = 0) {
  const largura = medir(fonte, texto, tamanho, espaco);
  let x = cx - largura / 2;
  const glifos = fonte.stringToGlyphs(texto);
  let d = "";
  glifos.forEach((g, i) => {
    d += g.getPath(x, baseline, tamanho).toPathData(2);
    x += (g.advanceWidth / fonte.unitsPerEm) * tamanho;
    if (i < glifos.length - 1) x += (fonte.getKerningValue(g, glifos[i + 1]) / fonte.unitsPerEm) * tamanho + espaco * tamanho;
  });
  return { d, largura };
}

// Tamanho de fonte que faz o texto caber numa largura.
const caber = (fonte, texto, tamanhoMax, largura, espaco = 0) => Math.min(tamanhoMax, tamanhoMax * largura / medir(fonte, texto, tamanhoMax, espaco));

// ------------------------------------------------------------------ emblema (caixa 512×512, centro 256,256)
function emblema(t, { disco = true } = {}) {
  const C = 256, R = 150;
  const P = (x, y) => [C + x, C + y];
  const H = Array.from({ length: 6 }, (_, k) => P(R * Math.sin((k * Math.PI) / 3), -R * Math.cos((k * Math.PI) / 3)));
  const cy = 0.08 * R, r = 0.6 * R;
  const T = [P(0, cy - r), P(r * Math.cos(Math.PI / 6), cy + r / 2), P(-r * Math.cos(Math.PI / 6), cy + r / 2)]; // topo, dir., esq.
  const tri = (a, b, c) => `M${f(a[0])} ${f(a[1])}L${f(b[0])} ${f(b[1])}L${f(c[0])} ${f(c[1])}Z`;
  // Faces com luz vinda de cima/esquerda (pedra rúnica do jogo: roxo-escuro).
  const faces = [
    [tri(H[5], H[0], T[0]), "#4a3d5e"],
    [tri(H[0], H[1], T[0]), "#3f3352"],
    [tri(H[1], T[1], T[0]), "#30263f"],
    [tri(H[1], H[2], T[1]), "#251d31"],
    [tri(H[2], H[3], T[1]), "#1c1626"],
    [tri(H[3], T[2], T[1]), "#211a2c"],
    [tri(H[3], H[4], T[2]), "#2a2136"],
    [tri(H[4], H[5], T[2]), "#3a2f4b"],
    [tri(H[5], T[0], T[2]), "#433755"],
    [tri(T[0], T[1], T[2]), "#3b3050"],
  ];
  const hex = H.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join("") + "Z";
  const vinte = textoPath(FELL, "20", 78, C, C + cy + 26);
  // Números pequenos nas faces laterais (como num dado de verdade).
  const nums = [["8", -84, -44, -0], ["2", 0, 104, 0]].map(([n, x, y]) => textoPath(FELL, n, 30, C + x, C + y + 10).d).join("");

  // Anel de bússola com marcas a cada 5° e quatro pontas.
  let marcas = "";
  for (let a = 0; a < 360; a += 5) {
    const rad = (a * Math.PI) / 180, maior = a % 45 === 0;
    const r1 = 202, r2 = maior ? 216 : 210;
    marcas += `M${f(C + r1 * Math.sin(rad))} ${f(C - r1 * Math.cos(rad))}L${f(C + r2 * Math.sin(rad))} ${f(C - r2 * Math.cos(rad))}`;
  }
  const ponta = (a, comp) => {
    const rad = (a * Math.PI) / 180, s = Math.sin(rad), c = -Math.cos(rad), px = -c, py = s;
    const base = 222, topo = base + comp, larg = comp * 0.32;
    return `M${f(C + base * s + larg * px)} ${f(C + base * c + larg * py)}L${f(C + topo * s)} ${f(C + topo * c)}L${f(C + base * s - larg * px)} ${f(C + base * c - larg * py)}L${f(C + (base - 8) * s)} ${f(C + (base - 8) * c)}Z`;
  };
  const pontas = [0, 90, 180, 270].map((a) => ponta(a, a === 0 ? 30 : 22)).join("") + [45, 135, 225, 315].map((a) => ponta(a, 12)).join("");

  // A fenda: rachadura dourada que atravessa o lado direito do dado e escapa do anel.
  // Linha central irregular (passos de tamanhos diferentes) e largura que afina nas pontas.
  const eixo = [[322, 58], [328, 96], [319, 124], [334, 151], [326, 196], [343, 226], [331, 262], [339, 300],
    [325, 333], [338, 369], [329, 410], [336, 452]];
  const largura = (k) => 1.2 + 12 * Math.pow(Math.sin((Math.PI * k) / (eixo.length - 1)), 0.9);
  const lado = (sinal) => eixo.map(([x, y], k) => {
    const [ax, ay] = eixo[Math.max(0, k - 1)], [bx, by] = eixo[Math.min(eixo.length - 1, k + 1)];
    const dx = bx - ax, dy = by - ay, n = Math.hypot(dx, dy) || 1;
    const w = largura(k) * (k % 2 ? 0.75 : 1); // bordas desencontradas: parece rasgo, não fita
    return [x + (sinal * w * -dy) / n, y + (sinal * w * dx) / n];
  });
  const esq = lado(1), dir = lado(-1).reverse();
  const fendaLarga = [...esq, ...dir].map(([x, y], i) => `${i ? "L" : "M"}${f(x)} ${f(y)}`).join("") + "Z";
  const fenda = eixo.map(([x, y], i) => `${i ? "L" : "M"}${x} ${y}`).join("");
  // Lascas: pequenas rachaduras saindo do rasgo.
  const lascas = "M334 151L352 140M326 196L306 188M343 226L362 236M325 333L304 342M338 369L356 376";
  const faiscas = [[358, 118, 4.5], [362, 312, 3.5], [306, 428, 2.5]]
    .map(([x, y, r]) => `<path d="M${x} ${y - r * 2.2}L${x + r * 0.55} ${y - r * 0.55}L${x + r * 2.2} ${y}L${x + r * 0.55} ${y + r * 0.55}L${x} ${y + r * 2.2}L${x - r * 0.55} ${y + r * 0.55}L${x - r * 2.2} ${y}L${x - r * 0.55} ${y - r * 0.55}Z" fill="${t.ouroClaro}"/>`).join("");

  return `
  <defs>
    <radialGradient id="disco-${t.disco.slice(1)}" cx="50%" cy="45%" r="55%">
      <stop offset="0" stop-color="${t.disco === "#1b140d" ? "#2c2216" : "#f7eedb"}"/>
      <stop offset="1" stop-color="${t.disco}"/>
    </radialGradient>
    <filter id="brilho" x="-50%" y="-20%" width="200%" height="140%"><feGaussianBlur stdDeviation="7"/></filter>
    <filter id="sombra" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#000" flood-opacity=".45"/></filter>
    <clipPath id="dentro-do-dado"><path d="${hex}"/></clipPath>
  </defs>
  ${disco ? `<circle cx="${C}" cy="${C}" r="226" fill="url(#disco-${t.disco.slice(1)})"/>` : ""}
  <circle cx="${C}" cy="${C}" r="226" fill="none" stroke="${t.aro}" stroke-width="5"/>
  <circle cx="${C}" cy="${C}" r="198" fill="none" stroke="${t.aro}" stroke-width="2" opacity=".7"/>
  <path d="${marcas}" stroke="${t.aro}" stroke-width="2.2" stroke-linecap="round" opacity=".85"/>
  <path d="${pontas}" fill="${t.ouro}"/>
  <g filter="url(#sombra)">
    ${faces.map(([d, cor]) => `<path d="${d}" fill="${cor}"/>`).join("")}
    <path d="${faces.map(([d]) => d).join("")}" fill="none" stroke="${t.ouro}" stroke-width="3" stroke-linejoin="round" opacity=".9"/>
    <path d="${hex}" fill="none" stroke="${t.ouro}" stroke-width="6" stroke-linejoin="round"/>
    <path d="${nums}" fill="${t.ouro}" opacity=".55"/>
    <path d="${vinte.d}" fill="${t.ouroClaro}"/>
  </g>
  <g>
    <path d="${fendaLarga}" fill="${t.ouroClaro}" filter="url(#brilho)" opacity=".85"/>
    <path d="${fendaLarga}" fill="#fff4d2"/>
    <path d="${fenda}" fill="none" stroke="#fffaf0" stroke-width="1.2" stroke-linejoin="round" opacity=".9"/>
    <path d="${lascas}" stroke="${t.ouroClaro}" stroke-width="2" stroke-linecap="round" opacity=".9"/>
    ${faiscas}
  </g>`;
}

// ------------------------------------------------------------------ composições
function divisor(cx, y, largura, cor) {
  const m = largura / 2;
  return `<path d="M${cx - m} ${y}L${cx - 26} ${y}M${cx + 26} ${y}L${cx + m} ${y}" stroke="${cor}" stroke-width="3" stroke-linecap="round"/>
  <path d="M${cx} ${y - 14}L${cx + 14} ${y}L${cx} ${y + 14}L${cx - 14} ${y}Z" fill="${cor}"/>
  <circle cx="${cx - m}" cy="${y}" r="5" fill="${cor}"/><circle cx="${cx + m}" cy="${y}" r="5" fill="${cor}"/>`;
}

function svg(largura, altura, corpo, fundo) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${largura} ${altura}" width="${largura}" height="${altura}">
  <title>RPG Multiverso</title>
  ${fundo ? `<rect width="100%" height="100%" fill="${fundo}"/>` : ""}
${corpo}
</svg>
`;
}

function vertical(t) {
  const L = 1200;
  const rpg = textoPath(FELL, "RPG", 150, L / 2, 870, 0.14);
  const tMult = caber(FELL, "MULTIVERSO", 200, 1080, 0.04);
  const mult = textoPath(FELL, "MULTIVERSO", tMult, L / 2, 870 + tMult * 0.95, 0.04);
  const yDiv = 870 + tMult * 0.95 + 70;
  const lema = textoPath(GARAMOND, "Crônicas de muitos mundos", 66, L / 2, yDiv + 100);
  return svg(L, Math.round(yDiv + 150), `
  <g transform="translate(${(L - 620) / 2} 40) scale(${620 / 512})">${emblema(t)}</g>
  <path d="${rpg.d}" fill="${t.tinta}"/>
  <path d="${mult.d}" fill="${t.ouro}"/>
  ${divisor(L / 2, yDiv, 560, t.ouro)}
  <path d="${lema.d}" fill="${t.sepia}"/>`);
}

function horizontal(t) {
  const A = 640, xTexto = 700, larguraTexto = 1560;
  const cx = xTexto + larguraTexto / 2;
  const rpg = textoPath(FELL, "RPG", 128, cx, 230, 0.16);
  const tMult = caber(FELL, "MULTIVERSO", 230, larguraTexto, 0.04);
  const mult = textoPath(FELL, "MULTIVERSO", tMult, cx, 230 + tMult * 0.92, 0.04);
  const yDiv = 230 + tMult * 0.92 + 58;
  const lema = textoPath(GARAMOND, "Crônicas de muitos mundos", 60, cx, yDiv + 86);
  return svg(xTexto + larguraTexto + 40, A, `
  <g transform="translate(20 20) scale(${(A - 40) / 512})">${emblema(t)}</g>
  <path d="${rpg.d}" fill="${t.tinta}"/>
  <path d="${mult.d}" fill="${t.ouro}"/>
  ${divisor(cx, yDiv, 640, t.ouro)}
  <path d="${lema.d}" fill="${t.sepia}"/>`);
}

function icone(t) {
  // Ícone de app: quadrado arredondado em papel escuro com o emblema.
  return svg(512, 512, `
  <defs><radialGradient id="fundo-icone" cx="50%" cy="42%" r="70%"><stop offset="0" stop-color="#3a2c1b"/><stop offset="1" stop-color="#120c07"/></radialGradient></defs>
  <rect width="512" height="512" rx="112" fill="url(#fundo-icone)"/>
  <g transform="translate(26 26) scale(${460 / 512})">${emblema(t, { disco: false })}</g>`);
}

function iconePequeno(t) {
  const C = 256, R = 196;
  const P = (x, y) => [C + x, C + y + 6];
  const H = Array.from({ length: 6 }, (_, k) => P(R * Math.sin((k * Math.PI) / 3), -R * Math.cos((k * Math.PI) / 3)));
  const r = 0.62 * R, cy = 0.08 * R;
  const T = [P(0, cy - r), P(r * Math.cos(Math.PI / 6), cy + r / 2), P(-r * Math.cos(Math.PI / 6), cy + r / 2)];
  const caminho = (pts) => pts.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join("") + "Z";
  const vinte = textoPath(FELL, "20", 120, C, C + 6 + cy + 40);
  return svg(512, 512, `
  <rect width="512" height="512" rx="104" fill="#1b140d"/>
  <path d="${caminho(H)}" fill="#3b3050"/>
  <path d="${caminho([H[5], H[0], H[1], T[0]])}" fill="#4a3d5e"/>
  <path d="${caminho([H[1], H[2], H[3], T[1]])}" fill="#251d31"/>
  <path d="${caminho(T)}" fill="none" stroke="${t.ouro}" stroke-width="12" stroke-linejoin="round"/>
  <path d="${caminho(H)}" fill="none" stroke="${t.ouro}" stroke-width="20" stroke-linejoin="round"/>
  <path d="${vinte.d}" fill="${t.ouroClaro}"/>
  <path d="M360 40L344 140L376 230L348 330L372 472L392 330L368 230L398 140Z" fill="#fff4d2"/>`);
}

const arquivos = {
  "emblema-escuro.svg": svg(512, 512, emblema(TEMAS.escuro)),
  "emblema-claro.svg": svg(512, 512, emblema(TEMAS.claro)),
  "logo-vertical-escuro.svg": vertical(TEMAS.escuro),
  "logo-vertical-claro.svg": vertical(TEMAS.claro),
  "logo-horizontal-escuro.svg": horizontal(TEMAS.escuro),
  "logo-horizontal-claro.svg": horizontal(TEMAS.claro),
  "icone-app.svg": icone(TEMAS.escuro),
  "icone-pequeno.svg": iconePequeno(TEMAS.escuro),
};
for (const [nome, conteudo] of Object.entries(arquivos)) fs.writeFileSync(path.join(SAIDA, nome), conteudo);
console.log("svg:", Object.keys(arquivos).join(", "));

// ------------------------------------------------------------------ PNGs (fundo transparente)
function chrome() {
  const raiz = path.resolve("../video/node_modules/.remotion/chrome-headless-shell");
  const achar = (dir) => {
    for (const nome of fs.readdirSync(dir)) {
      const p = path.join(dir, nome);
      if (fs.statSync(p).isDirectory()) { const r = achar(p); if (r) return r; } else if (nome === "chrome-headless-shell.exe") return p;
    }
    return null;
  };
  return achar(raiz);
}

const PNGS = [
  ["logo-vertical-escuro.svg", "logo-vertical-escuro-1600.png", 1600],
  ["logo-vertical-claro.svg", "logo-vertical-claro-1600.png", 1600],
  ["logo-horizontal-escuro.svg", "logo-horizontal-escuro-2400.png", 2400],
  ["logo-horizontal-claro.svg", "logo-horizontal-claro-2400.png", 2400],
  ["emblema-escuro.svg", "emblema-escuro-1024.png", 1024],
  ["emblema-claro.svg", "emblema-claro-1024.png", 1024],
  ["icone-app.svg", "icone-512.png", 512],
  ["icone-app.svg", "icone-192.png", 192],
  ["icone-app.svg", "apple-touch-icon-180.png", 180],
  ["icone-pequeno.svg", "favicon-48.png", 48],
  ["icone-pequeno.svg", "favicon-32.png", 32],
  ["icone-pequeno.svg", "favicon-16.png", 16],
];

const nav = await puppeteer.launch({ executablePath: chrome(), headless: true });
const pg = await nav.newPage();
for (const [origem, destino, largura] of PNGS) {
  const conteudo = fs.readFileSync(path.join(SAIDA, origem), "utf8");
  const [, w, h] = conteudo.match(/viewBox="0 0 (\d+) (\d+)"/).map(Number);
  const altura = Math.round((largura * h) / w);
  await pg.setViewport({ width: largura, height: altura, deviceScaleFactor: 1 });
  await pg.setContent(`<html><body style="margin:0;background:transparent">${conteudo.replace(/width="\d+" height="\d+"/, `width="${largura}" height="${altura}"`)}</body></html>`);
  await pg.screenshot({ path: path.join(SAIDA, "png", destino), omitBackground: true, clip: { x: 0, y: 0, width: largura, height: altura } });
}
// Prévia para revisão: as versões sobre os dois fundos do jogo.
await pg.setViewport({ width: 1600, height: 1250, deviceScaleFactor: 1 });
const img = (n) => `data:image/svg+xml;base64,${Buffer.from(fs.readFileSync(path.join(SAIDA, n))).toString("base64")}`;
await pg.setContent(`<html><body style="margin:0;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:auto auto;font:0/0 a">
  <div style="background:#241b12;padding:30px;display:grid;place-items:center"><img src="${img("logo-vertical-escuro.svg")}" style="width:560px"></div>
  <div style="background:#eee2c6;padding:30px;display:grid;place-items:center"><img src="${img("logo-vertical-claro.svg")}" style="width:560px"></div>
  <div style="background:#241b12;padding:20px;display:grid;place-items:center"><img src="${img("logo-horizontal-escuro.svg")}" style="width:720px"></div>
  <div style="background:#eee2c6;padding:20px;display:flex;gap:24px;align-items:center;justify-content:center"><img src="${img("icone-app.svg")}" style="width:160px"><img src="${img("icone-pequeno.svg")}" style="width:48px"><img src="${img("icone-pequeno.svg")}" style="width:32px"><img src="${img("icone-pequeno.svg")}" style="width:16px"><img src="${img("emblema-claro.svg")}" style="width:180px"></div>
</body></html>`);
await pg.screenshot({ path: path.join(SAIDA, "previa.png") });
await nav.close();
console.log("png:", PNGS.length, "+ previa.png");
