// Sistema de eventos (docs/fases/fase-sistema-eventos.md): a faixa do evento sazonal no saguão, em 360×640, 412×892 e
// 1366×768. Confere:
//   - sem o campo "evento" no /api/topo e no /api/aventuras (o caso de hoje, fora do ar), a faixa não aparece;
//   - com o campo (simulado aqui: quem decide "no ar" é o servidor, coberto em tests/test_eventos.py), a faixa aparece no
//     topo do saguão, com título, chamada e "até dd/mm", inteira na primeira tela, sem rolagem lateral;
//   - simetria: a faixa tem a mesma largura e as mesmas margens do conteúdo do saguão logo abaixo dela;
//   - regra 10: a faixa não tem borda nos quatro lados (só o filete à esquerda) e nenhum ancestral dela tem; o botão é a folha;
//   - o botão "Entrar no portal" tem alvo de toque ≥ 44px e leva à tela de Aventuras;
//   - nenhum erro de JavaScript. Guarda as capturas na pasta pedida.
// Servidor local, modo falso:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-evento.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/evento";
fs.mkdirSync(out, { recursive: true });
const TAMANHOS = [[360, 640], [412, 892], [1366, 768]];

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}

const { token } = await api("/api/cadastro", { usuario: "evento" + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Neve", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "segue o frio",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
ok(Boolean(token && ficha.id), "semente: conta e herói");
const indice = (await api("/api/aventuras", null, token)).itens || [];
const missao = (indice.find((x) => x.id === "farol-de-vespera") || indice[0] || {}).id || "farol-de-vespera";
const EVENTO = { id: "grimdale-natal", titulo: "Grimdale", chamada: "Participe do evento de Natal", missaoId: missao,
  fim: "2027-01-06", ate: "até 06/01" };

const b = await chromium.launch({ args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  for (const noAr of [false, true]) {
    const tam = `${w}x${h}` + (noAr ? " no ar" : " fora do ar");
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    if (noAr) {
      // Só acrescenta o campo que o servidor manda com o evento no ar; o resto da resposta é a real.
      await ctx.route(/\/api\/(topo|aventuras)(\?|$)/, async (rota) => {
        const resp = await rota.fetch();
        const corpo = await resp.json();
        corpo.evento = rota.request().url().includes("/api/aventuras") ? { ...EVENTO, portal: { tipo: "portal" } } : EVENTO;
        await rota.fulfill({ response: resp, json: corpo });
      });
    }
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(2500);
    const medida = await p.evaluate(() => {
      const f = document.querySelector("#evento-chamada");
      const vis = !!f && !f.hidden && f.getBoundingClientRect().height > 0;
      if (!vis) return { vis, sw: document.documentElement.scrollWidth };
      const r = f.getBoundingClientRect();
      // O vizinho de baixo: a primeira tela do saguão à mostra (mesma coluna de conteúdo).
      const tela = [...document.querySelectorAll("#lobby > .lobby-tela")].find((t) => !t.hidden && t.getBoundingClientRect().height > 0);
      const v = tela ? tela.getBoundingClientRect() : null;
      const quatro = (el) => { const s = getComputedStyle(el);
        return ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(s["border" + l + "Width"]) > 0 && s["border" + l + "Style"] !== "none"); };
      let caixaAcima = false;
      for (let a = f.parentElement; a && a !== document.body; a = a.parentElement) if (quatro(a)) caixaAcima = true;
      const bt = document.querySelector("#evento-chamada-ir").getBoundingClientRect();
      return { vis, sw: document.documentElement.scrollWidth, top: r.top, bottom: r.bottom, left: r.left, right: r.right,
        vLeft: v && v.left, vRight: v && v.right, quatro: quatro(f), caixaAcima, btH: bt.height, btW: bt.width,
        btDentro: bt.left >= r.left - 0.5 && bt.right <= r.right + 0.5,
        texto: f.textContent.replace(/\s+/g, " ").trim(), vw: innerWidth, vh: innerHeight };
    });
    ok(medida.sw <= w, `${tam} sem rolagem horizontal (${medida.sw} ≤ ${w})`);
    if (!noAr) {
      ok(!medida.vis, `${tam} sem o campo "evento", nenhuma faixa`);
    } else {
      ok(medida.vis, `${tam} faixa do evento visível`);
      if (medida.vis) {
        ok(medida.texto.includes("Grimdale") && medida.texto.includes("Participe do evento de Natal") && medida.texto.includes("até 06/01"),
          `${tam} título, chamada e prazo ("${medida.texto}")`);
        ok(medida.top >= 0 && medida.bottom <= medida.vh, `${tam} inteira na primeira tela (${Math.round(medida.top)}–${Math.round(medida.bottom)} de ${medida.vh})`);
        ok(medida.vLeft !== null && Math.abs(medida.left - medida.vLeft) <= 1 && Math.abs(medida.right - medida.vRight) <= 1,
          `${tam} simétrica com o saguão (faixa ${Math.round(medida.left)}–${Math.round(medida.right)}, conteúdo ${Math.round(medida.vLeft)}–${Math.round(medida.vRight)})`);
        ok(Math.abs(medida.left - (medida.vw - medida.right)) <= 1 + (w >= 768 ? 20 : 0),
          `${tam} margens laterais iguais (${Math.round(medida.left)} | ${Math.round(medida.vw - medida.right)})`);
        ok(!medida.quatro && !medida.caixaAcima, `${tam} regra 10: sem caixa (faixa ${medida.quatro ? "com" : "sem"} borda nos 4 lados; ancestral em caixa: ${medida.caixaAcima})`);
        ok(medida.btH >= 44 && medida.btDentro, `${tam} botão com alvo ≥ 44px (${Math.round(medida.btH)}px) dentro da faixa`);
        await p.screenshot({ path: path.join(out, `evento-${w}x${h}.png`) });
        await p.click("#evento-chamada-ir"); await p.waitForTimeout(1500);
        const naGuilda = await p.evaluate(() => !document.querySelector("#tela-aventuras").hidden);
        ok(naGuilda, `${tam} "Entrar no portal" leva à tela de Aventuras`);
        await p.screenshot({ path: path.join(out, `evento-${w}x${h}-portal.png`) });
      }
    }
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
