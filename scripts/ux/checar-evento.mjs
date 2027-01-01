// Sistema de eventos (docs/fases/fase-eventos-sininho.md): a entrada do evento pelo SININHO do topo, em 360×640,
// 412×892 e 1366×768. Confere:
//   - fora do ar (sem os campos "evento"/"eventos" nas respostas, o caso de hoje), nenhuma faixa de evento em
//     tela nenhuma, o sino sem a classe do pulso, sem selo e com a seção de eventos do painel escondida;
//   - no ar (simulado aqui: quem decide "no ar" é o servidor, coberto em tests/test_eventos.py), o sino pulsa
//     (classe com-evento) e o evento não cria pendência; o toque no sino abre o painel com a listinha de eventos
//     (nome, chamada e "até dd/mm") e o botão "Entrar no portal" com alvo ≥ 44px, que leva à tela de Aventuras
//     e fecha o painel; sem rolagem lateral; nenhum erro de JavaScript.
// Servidor local, modo falso:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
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

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  for (const noAr of [false, true]) {
    const tam = `${w}x${h}` + (noAr ? " no ar" : " fora do ar");
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    if (noAr) {
      // Só acrescenta os campos que o servidor manda com o evento no ar; o resto da resposta é a real.
      await ctx.route(/\/api\/(topo|aventuras)(\?|$)/, async (rota) => {
        const resp = await rota.fetch();
        const corpo = await resp.json();
        if (rota.request().url().includes("/api/aventuras")) {
          corpo.evento = { ...EVENTO, portal: { tipo: "portal" } };
        } else {
          corpo.evento = EVENTO;
          corpo.eventos = [EVENTO];
        }
        await rota.fulfill({ response: resp, json: corpo });
      });
    }
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(2500);
    const sino = () => p.evaluate(() => {
      const sinoEl = document.querySelector("#avisos");
      const selo = document.querySelector("#avisos-contador");
      const secao = document.querySelector("#avisos-eventos");
      return { faixa: Boolean(document.querySelector("#evento-chamada")),
        pulsa: Boolean(sinoEl && sinoEl.classList.contains("com-evento")),
        sinoVisivel: Boolean(sinoEl && !sinoEl.hidden),
        seloVisivel: Boolean(selo && !selo.hidden), selo: selo ? selo.textContent.trim() : "",
        secaoEscondida: !secao || secao.hidden,
        sw: document.documentElement.scrollWidth };
    });
    const antes = await sino();
    ok(antes.sw <= w, `${tam} sem rolagem horizontal (${antes.sw} ≤ ${w})`);
    ok(!antes.faixa, `${tam} nenhuma faixa de evento na tela`);
    if (!noAr) {
      ok(antes.sinoVisivel && !antes.pulsa, `${tam} sino quieto, sem pulso`);
      ok(!antes.seloVisivel, `${tam} sem selo no sino`);
      ok(antes.secaoEscondida, `${tam} seção de eventos do painel escondida`);
    } else {
      ok(antes.pulsa, `${tam} sino pulsando com evento no ar`);
      ok(!antes.seloVisivel, `${tam} evento sem pendência no sino`);
      await p.click("#avisos-sino"); await p.waitForTimeout(600);
      const aberto = await p.evaluate(() => {
        const secao = document.querySelector("#avisos-eventos");
        const item = document.querySelector("#avisos-eventos-lista .pendencia");
        const bt = item ? item.querySelector("button") : null;
        const r = bt ? bt.getBoundingClientRect() : null;
        return { painelAberto: document.querySelector("#avisos").open,
          secaoVisivel: Boolean(secao && !secao.hidden),
          texto: secao ? secao.textContent.replace(/\s+/g, " ").trim() : "",
          btH: r ? r.height : 0, btRotulo: bt ? bt.textContent.trim() : "" };
      });
      ok(aberto.painelAberto && aberto.secaoVisivel, `${tam} toque no sino abre o painel com a lista de eventos`);
      ok(aberto.texto.includes("Grimdale") && aberto.texto.includes("Participe do evento de Natal") && aberto.texto.includes("até 06/01"),
        `${tam} nome, chamada e prazo na lista ("${aberto.texto}")`);
      ok(aberto.btRotulo === "Entrar no portal" && aberto.btH >= 44, `${tam} botão "Entrar no portal" com alvo ≥ 44px (${Math.round(aberto.btH)}px)`);
      await p.screenshot({ path: path.join(out, `evento-${w}x${h}.png`) });
      await p.click("#avisos-eventos-lista .pendencia button"); await p.waitForTimeout(1500);
      const depois = await p.evaluate(() => ({ aventuras: !document.querySelector("#tela-aventuras").hidden,
        painelAberto: document.querySelector("#avisos").open }));
      ok(depois.aventuras && !depois.painelAberto, `${tam} "Entrar no portal" leva a Aventuras e fecha o painel`);
      await p.screenshot({ path: path.join(out, `evento-${w}x${h}-portal.png`) });
    }
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
