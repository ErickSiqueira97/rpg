// A história do herói em partes, na ficha (item 19 do Samuel; docs/fases/fase-lore-em-partes.md).
// Cria os heróis pela API, abre a ficha e mede em 360×640, 412×892 e 1366×768: partes com subtítulo, corpo
// de 17,6 px com entrelinha 1,65, contraste, respiro, sem estouro lateral e sem palavra perdida.
// Servidor local, modo falso e banco temporário:
//   DATABASE_PATH=/tmp/rpg-lore.sqlite RPG_LLM_FAKE=1 PORT=8772 CADASTRO_MAX_POR_IP=100 python -m app.main
//   BASE=http://127.0.0.1:8772 node scripts/ux/checar-lore.mjs [pasta das capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8772";
const out = process.argv[2] || "/tmp/telas-ci/lore";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  if (!r.ok) throw new Error(caminho + " " + r.status + " " + await r.text());
  return r.json();
}
const HEROI = { origem: "Órfão de Guerra", origemId: "orfao_de_guerra", arquetipo: "Espadachim", classe: "espadachim",
  raca: "humano", atributos: { forca: 15, agilidade: 14, vigor: 13, percepcao: 12, intelecto: 10, essencia: 8 },
  bonusOrigem: { agilidade: 2, vigor: 1 } };
const CORRIDO = "Mara nasceu numa casa de barqueiros, no lado frio do rio. Aos nove anos viu a cheia levar a rua inteira e aprendeu a contar "
  + "os vizinhos pelo som das vozes. Foi criada pelo velho Sr. Aldo, que consertava redes e nunca falava da guerra. Quando ele sumiu, "
  + "deixou só uma espada curta embrulhada em pano de vela. Ela passou dois invernos procurando o dono do brasão gravado no punho. "
  + "Achou três nomes, duas mentiras e uma cova vazia.";
const HISTORIAS = {
  marcada: { procedencia: "Cais de Baixo, no lado frio do rio",
    passado: "Infância:\nMara nasceu numa casa de barqueiros.\nAos nove anos viu a cheia levar a rua inteira.\n\nA busca:\nPassou dois invernos atrás do dono do brasão gravado na espada.",
    motivacoes: "Achar quem gravou o brasão\nReerguer a rua que a cheia levou", objetivosPersonagem: "Voltar ao Cais de Baixo com a verdade" },
  corrida: { passado: CORRIDO },
  vazia: {},
};
async function semear(nome, historia) {
  const usuario = "lore" + Date.now().toString(36) + Math.floor(Math.random() * 1e5);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  await api("/api/personagens", { nome, ...HEROI, ...historia }, token);
  return { token, ficha: (await api("/api/personagens", null, token))[0] };
}

// Roda na página: mede a seção "Origem e história" já aberta.
function medir() {
  const dlg = document.querySelector("#ficha-aventura");
  const secao = document.querySelector("#ficha-aventura-lore").closest("section");
  // O navegador devolve a cor pronta (rgb, color-mix, oklch...) pintada num pixel.
  const tela = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgb = (cor) => { tela.fillStyle = cor; tela.fillRect(0, 0, 1, 1); return [...tela.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const luz = (c) => c.map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const fundo = luz(rgb(getComputedStyle(dlg).backgroundColor));
  const contraste = (el) => { const l = luz(rgb(getComputedStyle(el).color)); return (Math.max(l, fundo) + 0.05) / (Math.min(l, fundo) + 0.05); };
  const visiveis = [...secao.querySelectorAll(".lore :is(h4, h5, p, li)")].filter((e) => e.checkVisibility());
  const partes = [...secao.querySelectorAll(".lore-parte")].filter((e) => e.checkVisibility());
  const caixa = secao.getBoundingClientRect();
  return {
    titulos: partes.map((e) => e.querySelector("h4").textContent),
    subtitulos: [...secao.querySelectorAll("h5")].map((e) => e.textContent),
    passado: partes.filter((e) => e.querySelector("h4").textContent === "Passado").flatMap((e) => [...e.querySelectorAll("p")].map((p) => p.textContent)),
    itens: secao.querySelectorAll(".lore li").length,
    corpos: visiveis.filter((e) => /^(P|LI)$/.test(e.tagName)).map((e) => { const s = getComputedStyle(e); return [parseFloat(s.fontSize), parseFloat(s.lineHeight) / parseFloat(s.fontSize)]; }),
    titulosPx: visiveis.filter((e) => e.tagName === "H4").map((e) => parseFloat(getComputedStyle(e).fontSize)),
    contraste: Math.min(...visiveis.map(contraste), 21),
    vaos: partes.slice(1).map((e, i) => e.getBoundingClientRect().top - partes[i].getBoundingClientRect().bottom),
    estouro: visiveis.filter((e) => { const r = e.getBoundingClientRect(); return r.right > caixa.right + 0.5 || r.left < caixa.left - 0.5; }).length,
    rola: dlg.scrollWidth > dlg.clientWidth || document.documentElement.scrollWidth > innerWidth,
    vazia: document.querySelector("#ficha-aventura-historia-vazia").checkVisibility(),
  };
}

const herois = Object.fromEntries(await Promise.all(Object.entries(HISTORIAS).map(async ([k, h]) => [k, await semear("Mara " + k, h)])));
// A mesma ficha como o servidor a devolve no meio da missão: acontecimentos registrados e objetivo atual.
const emMissao = structuredClone(herois.corrida);
Object.assign(emMissao.ficha.detalhamento.historia, {
  acontecimentos: { estado: "registrado", itens: [
    { titulo: "Sinal de uma criatura", descricao: "Pegadas fundas na lama, viradas para o rio.", local: "Cais de Baixo", estado: "registrado" },
    { descricao: "Poupou o barqueiro.", estado: "registrado" }] },
  objetivoAtual: { estado: "em_andamento", valor: "Descobrir por que o farol se apagou." } });
herois.missao = emMissao;
const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined });
await Promise.all([[360, 640], [412, 892], [1366, 768]].map(async ([width, height]) => {
  for (const [caso, { token, ficha }] of Object.entries(herois)) {
    const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 2, reducedMotion: "reduce",
      colorScheme: caso === "corrida" ? "dark" : "light" });
    await ctx.addInitScript((t) => localStorage.setItem("token", t), token);
    const p = await ctx.newPage();
    const erros = [];
    p.on("pageerror", (e) => erros.push(String(e)));
    await p.goto(BASE + "/");
    await p.waitForFunction(() => window.rpgFichaAventura && window.rpgLore && document.querySelector("#lobby").checkVisibility());
    await p.evaluate((f) => window.rpgFichaAventura(f, null), ficha);
    await p.waitForFunction(() => document.querySelector("#ficha-aventura").open);
    await p.evaluate(async () => { await document.fonts.ready; document.querySelector("#ficha-aventura-lore").closest("section").scrollIntoView({ block: "start" }); });
    await p.waitForTimeout(300);
    const m = await p.evaluate(medir);
    const onde = `${width}×${height} ${caso}: `;
    if (caso === "marcada") {
      ok(m.titulos.join("|") === "Procedência|Passado|Motivações|Objetivos pessoais", onde + "partes na ordem (" + m.titulos.join(", ") + ")");
      ok(m.subtitulos.join("|") === "Infância|A busca", onde + "as marcas do jogador viram subtítulos");
      ok(m.passado.length === 3 && m.itens === 3, onde + "cada parágrafo e cada motivação no seu lugar");
      ok(m.vaos.every((v) => v >= 16), onde + "respiro entre as partes (" + m.vaos.map(Math.round).join(", ") + " px)");
    } else if (caso === "corrida") {
      ok(m.passado.length >= 2 && m.passado.join(" ") === CORRIDO, onde + `texto corrido em ${m.passado.length} blocos, sem perder palavra`);
      ok(m.titulos.join("|") === "Passado" && !m.subtitulos.length, onde + "sem subtítulo inventado e sem parte vazia");
    } else if (caso === "missao") {
      ok(m.titulos.join("|") === "Passado|Acontecimentos|Objetivo atual · em andamento" && m.itens === 2,
        onde + "acontecimentos em lista e objetivo atual em parte própria");
      ok(m.vaos.every((v) => v >= 16), onde + "respiro entre as partes (" + m.vaos.map(Math.round).join(", ") + " px)");
    } else {
      ok(m.vazia && !m.titulos.length, onde + "herói sem história mostra só a frase que explica");
    }
    if (caso !== "vazia") {
      ok(!m.vazia, onde + "a frase de história vazia não aparece");
      ok(m.corpos.every(([px, l]) => Math.abs(px - 17.6) < 0.1 && Math.abs(l - 1.65) < 0.02), onde + "corpo de 17,6 px com entrelinha 1,65");
      ok(m.titulosPx.every((px) => px >= 20), onde + "título de parte com 20 px");
      ok(m.contraste >= 4.5, onde + "contraste " + m.contraste.toFixed(1));
    }
    ok(!m.estouro && !m.rola, onde + "nada estoura nem rola para o lado");
    ok(!erros.length, onde + "sem erro de JavaScript" + (erros.length ? ": " + erros.join(" ;; ") : ""));
    await p.screenshot({ path: path.join(out, `lore-${caso}-${width}.png`) });
    await ctx.close();
  }
}));
await browser.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo");
process.exit(falhas ? 1 : 0);
