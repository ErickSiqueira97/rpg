// Microfone no campo de ação (cartão 211): abre a missão solo de verdade em 360×640, 412×892 e 1366×768 e confere, com um
// DUBLÊ da Web Speech API (o reconhecimento real não roda aqui: permissão do sistema e captação só o aparelho confirma):
//   - com a API: o microfone fica entre o campo e o "Agir", alinhado com ele, alvo de toque ≥ 44 px;
//   - tocar mostra "ouvindo" (aria-pressed e o texto de espera no campo); a fala cai no campo e NADA é enviado;
//   - com texto no campo, o ditado acrescenta no fim; tocar de novo para;
//   - microfone negado: aviso curto acima do campo, e o campo segue aceitando digitação;
//   - sem a API: nenhum botão e o ditado.js nem é baixado; a dica (#acao-dica) segue para o leitor de tela.
//   DATABASE_PATH=/tmp/rpg-microfone.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-microfone.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/microfone";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  if (!r.ok) { console.log(`FALHA semente: ${caminho} respondeu ${r.status} ${texto.slice(0, 200)}`); process.exit(1); }
  try { return JSON.parse(texto); } catch { return {}; }
}
const usuario = "micA" + Date.now().toString(36).slice(-5);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);

// Dublê: start() fica "ouvindo" até o teste mandar falar (__falar) e encerrar (__encerrar), como o Chrome faz com
// interimResults. Modo "negado": o navegador recusa o microfone logo depois do start().
function duble(modo) {
  if (modo === "sem-api") { delete window.SpeechRecognition; delete window.webkitSpeechRecognition; return; }
  class Dublê {
    start() {
      window.__rec = this;
      if (modo === "negado") setTimeout(() => { this.onerror && this.onerror({ error: "not-allowed" }); this.onend && this.onend(); }, 50);
    }
    stop() { this.onend && this.onend(); }
    abort() { this.onend && this.onend(); }
  }
  window.SpeechRecognition = Dublê;
  window.webkitSpeechRecognition = Dublê;
  window.__falar = (t) => window.__rec.onresult && window.__rec.onresult({ results: [[{ transcript: t }]] });
  window.__encerrar = () => window.__rec.stop();
}

const VISTAS = [[360, 640], [412, 892], [1366, 768]];
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of VISTAS) {
  for (const modo of ["sem-api", "com-api", "negado"]) {
    const tag = `${w}×${h} ${modo}:`;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768, deviceScaleFactor: 2 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    await ctx.addInitScript(duble, modo);
    const p = await ctx.newPage(); p.setDefaultTimeout(20000);
    const erros = [], turnos = [], ditados = [];
    p.on("pageerror", (e) => erros.push(e.message));
    p.on("request", (r) => {
      if (r.method() === "POST" && /\/turnos/.test(r.url())) turnos.push(r.url());
      if (/ditado\.js/.test(r.url())) ditados.push(r.url());
    });
    await p.goto(BASE + "/");
    await p.waitForFunction(() => window.rpgDuelos && !document.querySelector("#lobby").hidden);
    await p.evaluate((id) => abrirSaga(id), saga.id);
    await p.locator("#texto").waitFor();
    await p.waitForTimeout(1500);
    await p.evaluate(() => { document.querySelectorAll("dialog[open]").forEach((d) => d.close()); return document.fonts.ready; });
    await p.locator("#texto").scrollIntoViewIfNeeded();
    const dica = await p.evaluate(() => {
      const d = document.querySelector("#acao-dica"), r = d.getBoundingClientRect();
      return { existe: Boolean(d), liga: document.querySelector("#texto").getAttribute("aria-describedby") === d.id,
        so_leitor: r.width <= 1 && r.height <= 1, texto: d.textContent.includes("Escreva como numa conversa"), ajuda: Boolean(document.querySelector(".acao-ajuda")) };
    });
    ok(dica.existe && dica.liga && dica.texto, `${tag} a dica segue ligada ao campo (aria-describedby="acao-dica")`);
    ok(dica.so_leitor && !dica.ajuda, `${tag} a dica é só do leitor de tela e o "?" saiu`);

    if (modo === "sem-api") {
      await p.screenshot({ path: `${out}/${w}x${h}-0-sem-api.png` });
      ok(await p.locator(".acao-ditar").count() === 0, `${tag} sem a API, nenhum botão de microfone`);
      ok(ditados.length === 0, `${tag} sem a API, o ditado.js nem é baixado`);
    } else {
      const mic = p.locator(".acao-ditar");
      await mic.waitFor();
      const g = await p.evaluate(() => {
        const m = document.querySelector(".acao-ditar"), t = document.querySelector("#texto"), a = document.querySelector("#acao button[type=submit]");
        const [rm, rt, ra] = [m, t, a].map((e) => e.getBoundingClientRect());
        return { ordem: rt.right <= rm.left + 0.5 && rm.right <= ra.left + 0.5, mesmoPai: m.parentElement === a.parentElement && m.nextElementSibling === a,
          alvo: Math.min(rm.width, rm.height), centro: Math.abs((rm.top + rm.bottom) / 2 - (ra.top + ra.bottom) / 2), nome: m.getAttribute("aria-label") };
      });
      ok(g.ordem && g.mesmoPai, `${tag} o microfone fica entre o campo e o "Agir"`);
      ok(g.alvo >= 44, `${tag} alvo de toque de ${Math.round(g.alvo)} px (≥ 44)`);
      ok(g.centro <= 1, `${tag} alinhado ao "Agir" (desvio do centro ${g.centro.toFixed(1)} px)`);
      ok(g.nome === "Ditar a ação", `${tag} nome acessível "${g.nome}"`);
      await p.screenshot({ path: `${out}/${w}x${h}-1-microfone.png` });
      await mic.click();
      if (modo === "negado") {
        await p.locator("#acao-aviso:not([hidden])").waitFor();
        const aviso = (await p.locator("#acao-aviso").textContent()).trim();
        ok(/microfone/i.test(aviso) && aviso.length <= 90, `${tag} aviso curto: "${aviso}"`);
        ok(await mic.getAttribute("aria-pressed") === "false", `${tag} o botão volta ao normal`);
        await p.locator("#texto").fill("Abro a porta devagar.");
        ok(await p.locator("#texto").inputValue() === "Abro a porta devagar.", `${tag} o campo segue aceitando digitação`);
        await p.screenshot({ path: `${out}/${w}x${h}-5-negado.png` });
      } else {
        ok(await mic.getAttribute("aria-pressed") === "true", `${tag} tocar liga o "ouvindo" (aria-pressed)`);
        const espera = await p.locator("#texto").getAttribute("placeholder");
        ok(espera.startsWith("Pode falar"), `${tag} o campo diz que está ouvindo: "${espera}"`);
        const cor = await mic.evaluate((m) => getComputedStyle(m).boxShadow);
        ok(cor && cor !== "none", `${tag} ouvindo tem filete (${cor})`);
        await p.screenshot({ path: `${out}/${w}x${h}-2-ouvindo.png` });
        await p.evaluate(() => window.__falar("pergunto à Maíra sobre a caixa"));
        await p.screenshot({ path: `${out}/${w}x${h}-3-ouvindo-com-texto.png` });
        await p.evaluate(() => window.__encerrar());
        ok(await p.locator("#texto").inputValue() === "Pergunto à Maíra sobre a caixa", `${tag} a fala cai no campo`);
        ok(await mic.getAttribute("aria-pressed") === "false", `${tag} o fim da fala desliga o "ouvindo"`);
        await p.screenshot({ path: `${out}/${w}x${h}-4-texto-no-campo.png` });
        await p.locator("#texto").fill("Saco a espada");
        await mic.click();
        await p.evaluate(() => window.__falar("e avanço devagar"));
        await mic.click();
        ok(await p.locator("#texto").inputValue() === "Saco a espada e avanço devagar", `${tag} com texto no campo, acrescenta no fim`);
        ok(await mic.getAttribute("aria-pressed") === "false", `${tag} tocar de novo para`);
        await p.waitForTimeout(500);
        ok(turnos.length === 0, `${tag} nada foi enviado sem o "Agir" (${turnos.length} turno(s))`);
        await p.locator("#acao button[type=submit]").click();
        await p.waitForTimeout(800);
        ok(turnos.length === 1, `${tag} o "Agir" continua sendo o envio`);
      }
    }
    ok(!erros.length, `${tag} sem erro de JavaScript ${erros.slice(0, 2).join(" | ")}`);
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
