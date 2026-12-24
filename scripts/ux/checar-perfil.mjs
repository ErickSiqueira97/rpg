// Tela de Perfil (item 12 do Samuel): o perfil da conta (menu), o perfil público, a Minha vitrine e o perfil do herói em
// 360×640, 412×892 e 1366×768, claro e escuro. Falha se:
//   - alguma cor calculada (fundo, texto, borda, sombra, traço) cair no roxo/violeta;
//   - a folha do perfil não estiver na paleta oficial (fundo #241B12/#1B140D, texto #ECDFC4/#D4BB98, borda #7D6247);
//   - o avatar encostar no nome, nos títulos ou no herói, ou o nome sair cortado, coberto ou fora da tela;
//   - rolando a folha, o avatar passar por cima do nome preso no topo;
//   - algo vazar para o lado.
// Os emblemas das ligas são imagens próprias (docs/rankings.md) e não entram na conta das cores.
// Servidor local, modo falso, banco temporário e a liga ligada (igual ao checar-rankings.mjs):
//   DATABASE_PATH=/tmp/rpg-perfil.sqlite RPG_LLM_FAKE=1 PORT=8765 RPG_LIGA_INICIO=2026-12-01 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-perfil.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-perfil";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  if (!r.ok) throw new Error(caminho + " " + r.status + " " + (await r.text()).slice(0, 200));
  return r.json().catch(() => ({}));
}
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
const sufixo = Date.now().toString(36).slice(-5);
// Nome no tamanho máximo do cadastro (24) e herói de nome comprido: o pior caso para o cabeçalho.
const EU = ("samuel_o_testador_do_rpg").slice(0, 19) + sufixo;
const OUTRO = ("wendelwwwwwwwwwwwwwwwwww").slice(0, 19) + sufixo;
const conta = async (usuario, heroi) => {
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  await api("/api/personagens", { nome: heroi, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "anda", atributos: ATRIBUTOS }, token);
  return token;
};
const meu = await conta(EU, "Bartolomeu das Sete Marés");
await conta(OUTRO, "Wilhelmina do Porto de Véspera");

function medir(seletor) {
  const d = document.querySelector(seletor);
  // Roxo/violeta: matiz de 245 a 325 com saturação que se perceba (cinza e marrom não entram).
  const roxo = (r, g, b) => {
    const M = Math.max(r, g, b), m = Math.min(r, g, b), c = M - m;
    if (c < 14 || c / M < 0.12) return false;
    let h = M === r ? ((g - b) / c) % 6 : M === g ? (b - r) / c + 2 : (r - g) / c + 4;
    h = (h * 60 + 360) % 360;
    return h >= 245 && h <= 325;
  };
  const roxas = new Set();
  const tela = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const cores = (txt) => String(txt).match(/(?:rgba?|color|oklab|oklch|lab|lch)\([^()]*\)/g) || [];
  const nome = (e) => e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + "." + (e.getAttribute("class") || "").split(" ").join(".");
  const olhar = (e, pseudo) => {
    const s = getComputedStyle(e, pseudo);
    if (pseudo && (s.content === "none" || s.content === "normal")) return;
    const lista = ["color", "backgroundColor", "backgroundImage", "boxShadow", "outlineColor", "borderTopColor", "borderRightColor", "borderBottomColor", "borderLeftColor"];
    if (e instanceof SVGElement) lista.push("fill", "stroke");
    lista.forEach((prop) => {
      if (/^border/.test(prop) && parseFloat(s[prop.replace("Color", "Width")]) === 0) return;
      if (prop === "outlineColor" && s.outlineStyle === "none") return;
      cores(s[prop]).forEach((c) => {
        tela.clearRect(0, 0, 1, 1); tela.fillStyle = "#000"; tela.fillStyle = c; tela.fillRect(0, 0, 1, 1);
        const [r, g, b, a] = tela.getImageData(0, 0, 1, 1).data;
        if (a > 12 && roxo(r, g, b)) roxas.add(nome(e) + (pseudo || "") + " " + prop + " " + c);
      });
    });
  };
  [d, ...d.querySelectorAll("*")].forEach((e) => { if (e.checkVisibility()) { olhar(e); olhar(e, "::before"); olhar(e, "::after"); } });
  const s = getComputedStyle(d);
  // O avatar contra cada linha do cabeçalho: caixa do texto (Range), com a moldura do avatar (sombra de 5 px).
  const av = d.querySelector(".rk-perfil-topo .rk-avatar, .perfil-cabecalho > figure");
  const a = av && av.checkVisibility() ? av.getBoundingClientRect() : null;
  const aro = av && av.classList.contains("rk-avatar") ? 5 : 0;
  const linhas = [...d.querySelectorAll(".folha-baixo-topo h2, .folha-baixo-sub, .rk-perfil-nome p, .perfil-cabecalho h2, .perfil-cabecalho p")]
    .filter((e) => e.checkVisibility() && e.textContent.trim());
  const cobertas = [], cortadas = [];
  linhas.forEach((e) => {
    const r = document.createRange(); r.selectNodeContents(e);
    [...r.getClientRects()].filter((c) => c.width > 1).forEach((c) => {
      if (a && c.left < a.right + aro && c.right > a.left - aro && c.top < a.bottom + aro && c.bottom > a.top - aro) cobertas.push(nome(e));
      // Quem está de fato por cima, em cinco pontos da linha.
      [0.02, 0.25, 0.5, 0.75, 0.98].forEach((f) => {
        const y = c.top + c.height / 2;
        if (y < 0 || y > innerHeight) return;
        const t = document.elementFromPoint(c.left + c.width * f, y);
        if (t && t !== e && !e.contains(t) && !t.contains(e)) cobertas.push(nome(e) + " sob " + nome(t));
      });
      if (c.left < 0 || c.right > innerWidth + 1) cortadas.push(nome(e));
    });
    if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== "visible") cortadas.push(nome(e));
  });
  return { roxas: [...roxas], avatar: Boolean(a), linhas: linhas.length, cobertas: [...new Set(cobertas)], cortadas: [...new Set(cortadas)],
    vaza: d.scrollWidth > d.clientWidth + 1, fundo: s.backgroundColor + " " + s.backgroundImage, texto: s.color,
    filete: s.getPropertyValue("--filete").trim().toLowerCase(), suave: s.getPropertyValue("--tinta-suave").trim().toLowerCase(), ouro: s.getPropertyValue("--ouro").trim().toLowerCase() };
}

function conferir(tag, m) {
  ok(m.roxas.length === 0, `${tag}: nada de roxo` + (m.roxas.length ? ` (${m.roxas.length}: ${m.roxas.slice(0, 4).join("; ")})` : ""));
  ok(m.avatar && m.linhas > 0 && m.cobertas.length === 0, `${tag}: avatar fora do nome (${m.linhas} linhas)` + (m.cobertas.length ? " " + m.cobertas.join("; ") : ""));
  ok(m.cortadas.length === 0 && !m.vaza, `${tag}: nome inteiro e nada vaza` + (m.cortadas.length ? " " + m.cortadas.join("; ") : ""));
}
function paleta(tag, m) {
  ok(/rgb\(36, 27, 18\)/.test(m.fundo) && /rgb\(27, 20, 13\)/.test(m.fundo) && m.texto === "rgb(236, 223, 196)"
    && m.filete === "#7d6247" && m.suave === "#d4bb98" && m.ouro === "#cfa94a", `${tag}: paleta oficial (${m.texto} sobre ${m.fundo.slice(0, 90)})`);
}

const LIGAS = ["recruta", "andarilho", "guardiao", "veterano", "mestre", "lendas", "trono"];
const BANNERS = ["lasca", "trono", "arremate", "mundo_aquarela", "mundo_metronomo", "mundo_cinzario", "mundo_avesso", "mundo_rasgo"];
const MOLDURAS = ["simples", "ouro", "lenda", "carmim", "fenda", "mesa"];
const COMBINACOES = BANNERS.map((x, i) => [LIGAS[i % LIGAS.length], x, MOLDURAS[i % MOLDURAS.length]]);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function vista(w, h, tema, estilo = "liga") {
  const tag = `${w}x${h}-${tema}` + (estilo === "liga" ? "" : "-" + estilo);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript(([t, e]) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("rpg-paleta-rankings", e); }, [meu, estilo]);
  const p = await ctx.newPage(); p.setDefaultTimeout(15000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/");
  await p.waitForFunction(() => window.rpgRankings && window.rpgFolha && !document.querySelector("#menu-conta").hidden);
  const olhar = async (qual, seletor, oficial) => {
    await p.waitForSelector(seletor); await p.waitForTimeout(350);
    await p.evaluate((sel) => { document.querySelector(sel).scrollTop = 0; }, seletor);
    const m = await p.evaluate(medir, seletor);
    conferir(`${tag} ${qual}`, m);
    if (oficial && estilo === "liga") paleta(`${tag} ${qual}`, m);
    await p.screenshot({ path: `${out}/${qual}-${tag}.png` });
    // Toda liga, banner e moldura (contas novas só têm os básicos): troca na tela e mede as cores de novo.
    const tons = new Set();
    for (const [liga, banner, moldura] of COMBINACOES) {
      if (!oficial) break;
      await p.evaluate(([sel, l, bn, ml]) => {
        const d = document.querySelector(sel);
        d.querySelectorAll(".rk-perfil-topo .rk-avatar, .rk-foto-atual").forEach((e) => { e.dataset.liga = l; });
        // Só o avatar do cabeçalho recebe a moldura escolhida (os outros são sempre "simples").
        d.querySelector(".rk-perfil-topo .rk-avatar").dataset.moldura = ml;
        d.querySelectorAll(".rk-banner").forEach((e) => { e.dataset.banner = bn; });
      }, [seletor, liga, banner, moldura]);
      (await p.evaluate(medir, seletor)).roxas.forEach((r) => tons.add(`${liga}/${banner}/${moldura}: ${r}`));
    }
    if (oficial) ok(tons.size === 0, `${tag} ${qual}: nada de roxo em ${COMBINACOES.length} combinações de liga, banner e moldura` + (tons.size ? " " + [...tons].slice(0, 4).join("; ") : ""));
    // O cabeçalho da folha é preso no topo: rolando, nada do cartão (o avatar) pode passar por cima do nome.
    if (!oficial) return;
    const r = await p.evaluate((sel) => {
      const d = document.querySelector(sel), h = d.querySelector(".folha-baixo-topo h2"), sobre = new Set();
      let pior = 0;
      for (let y = 0; y <= Math.min(260, d.scrollHeight - d.clientHeight); y += 6) {
        d.scrollTop = y;
        const alcance = document.createRange(); alcance.selectNodeContents(h);
        [...alcance.getClientRects()].forEach((c) => { for (let i = 0; i <= 12; i++) for (const v of [0.2, 0.5, 0.8]) {
          const t = document.elementFromPoint(c.left + 1 + (c.width - 2) * i / 12, c.top + c.height * v);
          if (t && t !== h && !t.contains(h)) { sobre.add(t.closest(".rk-avatar") ? "avatar" : t.className.baseVal ?? t.className); pior = pior || y; }
        } });
      }
      const rolou = d.scrollTop > 0;
      if (pior) d.scrollTop = pior + 24;
      return { rolou, sobre: [...sobre] };
    }, seletor);
    ok(r.rolou && r.sobre.length === 0, `${tag} ${qual}: rolando, o nome preso no topo segue descoberto` + (r.sobre.length ? " (por cima: " + r.sobre.join(", ") + ")" : ""));
    await p.screenshot({ path: `${out}/${qual}-rolado-${tag}.png` });
  };
  const fechar = () => p.evaluate(() => document.querySelectorAll("dialog[open]").forEach((d) => d.close()));
  await p.evaluate(() => document.querySelector("#abrir-perfil").click());
  await olhar("conta", "#perfil-dialog[open]");
  await p.evaluate(() => document.querySelector("#perfil-personagens button").click());
  await olhar("heroi", "#personagem-perfil-dialog[open]");
  await fechar();
  await p.evaluate((u) => window.rpgRankings.abrirPerfil(u), OUTRO);
  await olhar("publico", "dialog.rk-perfil[open]", true);
  await fechar();
  await p.evaluate(() => window.rpgRankings.abrirVitrine());
  await olhar("vitrine", "dialog.rk-vitrine[open]", true);
  ok(erros.length === 0, `${tag}: sem erro de página` + (erros.length ? " " + erros.join("; ") : ""));
  await ctx.close();
}
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) await Promise.all(["light", "dark"].map((tema) => vista(w, h, tema)));
// Estilo dos Rankings = Clássico: segue o pergaminho do tema, também sem roxo e com o nome descoberto.
await Promise.all(["light", "dark"].map((tema) => vista(360, 640, tema, "classica")));
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo");
process.exit(falhas ? 1 : 0);
