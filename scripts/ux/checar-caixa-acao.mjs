// Caixa de ação travada no tamanho padrão (pedido do Erick, 22/12): o jogador arrastava ou enchia o campo e ele engolia a
// tela, escondendo a história. Abre a missão solo ("O que você faz?"), a mesa em grupo e o duelo ("Sua jogada") de verdade
// em 360×640, 412×892 e 1366×768 e confere, com o campo vazio, curto, com 12 linhas e no limite de 1500 letras:
//   - a altura do campo é sempre a mesma e a caixa de ação não avança sobre a história;
//   - não há alça de redimensionar, e arrastar o canto do campo não muda nada;
//   - o texto comprido rola por dentro (nada se perde) e a altura padrão mostra ao menos uma linha inteira.
//   DATABASE_PATH=/tmp/rpg-caixa.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-caixa-acao.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/caixa-acao";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text(); // os turnos respondem em fluxo (SSE): aí só importa o status.
  if (!r.ok) { console.log(`FALHA semente: ${caminho} respondeu ${r.status} ${texto.slice(0, 200)}`); process.exit(1); }
  try { return JSON.parse(texto); } catch { return {}; }
}
async function conta(prefixo, nome) {
  const usuario = prefixo + Date.now().toString(36).slice(-5);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const f = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
  return { usuario, token, ficha: f.id };
}

const A = await conta("cxaA", "Taro");
const B = await conta("cxaB", "Lina");
const saga = await api("/api/sagas", { personagemId: A.ficha }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: A.ficha, convidados: [B.usuario] }, A.token);
const sala = (await api("/api/grupos", null, A.token)).mesas[0];
// Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: A.ficha }, A.token);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: B.ficha }, B.token);
await api(`/api/grupos/${sala.id}/iniciar`, {}, A.token);
const duelo = await api("/api/duelos", { adversario: A.usuario, personagemId: B.ficha }, B.token);
await api(`/api/duelos/${duelo.id}/aceitar`, { personagemId: A.ficha }, A.token);
// No duelo o campo só aparece para quem está na vez: abre com a conta certa.
const naVez = (await api(`/api/duelos/${duelo.id}`, null, A.token)).suaVez ? A : B;

const TELAS = [
  { id: "solo", campo: "#texto", historia: "#log", abrir: (id) => { abrirSaga(id); }, alvo: saga.id },
  { id: "grupo", campo: "#grupo-texto", historia: "#grupo-log", abrir: (id) => { window.rpgGrupo.abrir(id); }, alvo: sala.id },
  { id: "duelo", campo: "#duelo-texto", historia: "#duelo-log", abrir: (id) => { window.rpgDuelos.abrir(id); }, alvo: duelo.id, conta: naVez },
];
const TEXTOS = { curto: "Olho em volta.", linhas: Array.from({ length: 12 }, (_, i) => `Linha ${i + 1}: sigo pelo cais.`).join("\n"),
  limite: "Caminho devagar pelo cais e escuto o mar. ".repeat(40).slice(0, 1500) };
const VISTAS = [[360, 640], [412, 892], [1366, 768]];

// "form" é a caixa de ação inteira: no celular ela fica fixa por cima da página, então crescer também cobre a história.
function medir([campo, historia]) {
  const c = document.querySelector(campo), h = document.querySelector(historia), e = getComputedStyle(c);
  const r = c.getBoundingClientRect(), form = c.closest("form").getBoundingClientRect(), hr = h.getBoundingClientRect();
  return { altura: r.height, largura: r.width, direita: r.right, base: r.bottom, resize: e.resize, rola: c.scrollHeight > c.clientHeight + 1 && e.overflowY !== "hidden",
    util: c.clientHeight - parseFloat(e.paddingTop) - parseFloat(e.paddingBottom), linha: parseFloat(e.lineHeight), form: form.height, historia: hr.height };
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
await Promise.all(VISTAS.map(async ([w, h]) => {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768, deviceScaleFactor: 2 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A.token);
  const erros = [];
  for (const t of TELAS) {
    const tag = `${w}×${h} ${t.id}:`;
    const p = await ctx.newPage(); p.setDefaultTimeout(15000);
    if (t.conta) await p.addInitScript((k) => localStorage.setItem("token", k), t.conta.token);
    p.on("pageerror", (e) => erros.push(e.message));
    await p.goto(BASE + "/");
    await p.waitForFunction(() => window.rpgDuelos && window.rpgGrupo && !document.querySelector("#lobby").hidden);
    await p.waitForTimeout(800);
    await p.evaluate(t.abrir, t.alvo);
    await p.locator(t.campo).waitFor();
    await p.waitForTimeout(1200);
    await p.evaluate(() => { document.querySelectorAll("dialog[open]").forEach((d) => d.close()); return document.fonts.ready; });
    const campo = p.locator(t.campo), alvo = [t.campo, t.historia];
    await campo.fill("");
    await campo.scrollIntoViewIfNeeded();
    const vazio = await p.evaluate(medir, alvo);
    await p.screenshot({ path: `${out}/${w}x${h}-${t.id}-vazio.png` });
    ok(vazio.util >= vazio.linha - 1, `${tag} a altura padrão (${Math.round(vazio.altura)} px) mostra ao menos uma linha inteira`);
    ok(vazio.resize === "none", `${tag} sem alça de redimensionar (resize: ${vazio.resize})`);
    for (const [nome, texto] of Object.entries(TEXTOS)) {
      await campo.fill(texto);
      const m = await p.evaluate(medir, alvo);
      ok(m.altura === vazio.altura && m.largura === vazio.largura, `${tag} texto ${nome}: o campo fica igual (${Math.round(vazio.altura)} → ${Math.round(m.altura)} px)`);
      ok(m.form === vazio.form && m.historia === vazio.historia, `${tag} texto ${nome}: a caixa não avança sobre a história (caixa ${Math.round(vazio.form)} → ${Math.round(m.form)} px, história ${Math.round(vazio.historia)} → ${Math.round(m.historia)} px)`);
      if (nome !== "curto") ok(m.rola, `${tag} texto ${nome}: o resto rola por dentro`);
    }
    await p.screenshot({ path: `${out}/${w}x${h}-${t.id}-cheio.png` });
    // Arrasta o canto de baixo, à direita, para os dois lados: onde o navegador põe a alça.
    for (const dy of [-150, 150]) {
      const a = await p.evaluate(medir, alvo);
      await p.mouse.move(a.direita - 4, a.base - 4); await p.mouse.down();
      await p.mouse.move(a.direita - 4, a.base - 4 + dy, { steps: 5 }); await p.mouse.up();
      const d = await p.evaluate(medir, alvo);
      ok(d.altura === vazio.altura, `${tag} arrastar o canto ${dy < 0 ? "para cima" : "para baixo"} não muda o campo (${Math.round(vazio.altura)} → ${Math.round(d.altura)} px)`);
    }
    await campo.fill("");
    await p.close();
  }
  ok(!erros.length, `${w}×${h}: sem erro de JavaScript ${erros.slice(0, 2).join(" | ")}`);
  await ctx.close();
}));
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
