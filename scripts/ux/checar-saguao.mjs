// UX-3: conferência do saguão e do hub num Chrome de verdade, em 1920×1000, 768×1024, 412×892 e 360×640.
// Prova o que o pytest não alcança: nenhuma das 10 telas rola de lado, o "Continuar" grande está à vista,
// o select de personagem some em Duelos e Campanha com um herói só, cada aventura tem um botão só,
// a mochila pequena não mostra filtros, os chips trocam o valor dos selects e "Apagar" fica no menu ⋯.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-saguao.mjs
// Cria uma conta nova com um herói e uma missão aberta. Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
const BASE = "http://127.0.0.1:8765";
const TAMANHOS = [[1920, 1000], [768, 1024], [412, 892], [360, 640]];
const TELAS = ["herois", "saga", "aventuras", "duelos", "grupo", "amigos"];
const ABAS = ["mochila", "tecnicas", "missao", "treino"];
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text(); // os turnos respondem em fluxo (SSE): aí só importa ter terminado.
  try { return JSON.parse(texto); } catch { return {}; }
}
const { token } = await api("/api/cadastro", { usuario: "saguao" + Date.now().toString(36), senha: "senha-de-teste-123" });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);

const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(6000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/"); await p.waitForTimeout(2000);
  const visivel = (sel) => p.evaluate((s) => { const el = document.querySelector(s); if (!el) return false;
    const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && el.checkVisibility({ visibilityProperty: true }); }, sel); // fechado, o <details> esconde o conteúdo por content-visibility

  for (const tela of TELAS) {
    await p.evaluate((t) => document.querySelector("#tela-tab-" + t).click(), tela); await p.waitForTimeout(700);
    const sw = await p.evaluate(() => document.documentElement.scrollWidth);
    ok(sw <= w, `${tam} ${tela} sem rolagem horizontal (${sw} ≤ ${w})`);
  }

  // Home: uma linha de boas-vindas. Redesenho de Heróis (19/12): sem o "Continuar" que abria a missão direto.
  await p.evaluate(() => document.querySelector("#tela-tab-herois").click()); await p.waitForTimeout(500);
  const home = await p.evaluate(() => {
    const c = document.querySelector(".pendencia-continuar");
    const bv = document.querySelector("#boas-vindas");
    return { continuar: !!c && c.getBoundingClientRect().height > 0, titulo: c ? c.querySelector(".continuar-titulo").textContent : "",
      botao: c ? c.querySelector("button").textContent.trim() : "", boasVindas: bv && !bv.hidden ? Math.round(bv.getBoundingClientRect().height) : 0 };
  });
  ok(!home.continuar, `${tam} Heróis sem o "Continuar" que abria a missão direto (fica em Aventuras › Em andamento)`);
  ok(home.boasVindas > 0 && home.boasVindas <= (w >= 768 ? 70 : 110), `${tam} boas-vindas compacta (${home.boasVindas}px)`);

  // Duelos e Campanha com um herói só: sem select, uma frase "Com Taro".
  for (const [tela, sel] of [["duelos", "#desafio-personagem"], ["grupo", "#grupo-personagem"]]) {
    await p.evaluate((t) => document.querySelector("#tela-tab-" + t).click(), tela); await p.waitForTimeout(700);
    const r = await p.evaluate((s) => { const el = document.querySelector(s); const f = el.nextElementSibling;
      return { escondido: el.hidden && el.getBoundingClientRect().height === 0,
        frase: f && f.classList.contains("selecao-unica") && !f.hidden ? f.textContent : "" }; }, sel);
    ok(r.escondido && /^Com Taro/.test(r.frase), `${tam} ${tela}: select de personagem ausente com 1 herói ("${r.frase}")`);
  }

  // Aventuras: um botão por cartão e o "Continuar" do topo não se repete.
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click()); await p.waitForTimeout(700);
  const av = await p.evaluate(() => [...document.querySelectorAll("#aventuras .cartao-aventura")].map((c) => {
    const bs = c.querySelectorAll("button"); const st = bs[0] && getComputedStyle(bs[0]);
    return { n: bs.length, texto: bs[0] ? bs[0].textContent : "", contraste: st ? st.color !== st.backgroundColor : false };
  }));
  ok(av.length >= 1 && av.every((a) => a.n === 1 && a.contraste), `${tam} Aventuras: ${av.length} cartão(ões), um botão legível cada (${av.map((a) => a.texto)})`);
  ok(!(await visivel(".pendencia-continuar")), `${tam} Aventuras sem o "Continuar" repetido`);

  // Hub: XP no cartão (desktop), "Apagar" escondido no menu ⋯.
  await p.evaluate(() => document.querySelector("#tela-tab-herois").click()); await p.waitForTimeout(500);
  ok(!(await visivel("#hub-apagar")), `${tam} "Apagar personagem" fora da vista até abrir o menu ⋯`);
  await p.evaluate(() => document.querySelector(".hub-menu > summary").click()); await p.waitForTimeout(200);
  ok(await visivel("#hub-apagar"), `${tam} menu ⋯ mostra "Apagar personagem"`);
  await p.evaluate(() => { document.querySelector(".hub-menu").open = false; });

  for (const aba of ABAS) {
    await p.evaluate((t) => document.querySelector("#hub-tab-" + t).click(), aba); await p.waitForTimeout(700);
    const sw = await p.evaluate(() => document.documentElement.scrollWidth);
    ok(sw <= w, `${tam} hub ${aba} sem rolagem horizontal (${sw} ≤ ${w})`);
    if (aba === "mochila") ok(!(await visivel("#hub-painel-mochila .inv-filtros, #hub-painel-mochila .inv-busca")), `${tam} mochila pequena sem busca nem filtros`);
    if (aba === "missao") {
      const m = await p.evaluate(() => {
        const regras = [...document.querySelectorAll(".prep-dif-regra")].filter((r) => r.getBoundingClientRect().height > 0).length;
        const imp = document.querySelector('#prep-dificuldade input[value="implacavel"]');
        imp.closest("label").click();
        const depois = [...document.querySelectorAll(".prep-dif-regra")].filter((r) => r.getBoundingClientRect().height > 0).map((r) => r.dataset.dif);
        const volta = document.querySelector('#prep-dificuldade input[value="normal"]'); volta.closest("label").click();
        return { regras, depois, alvo: Math.round(imp.closest("label").getBoundingClientRect().height) };
      });
      ok(m.regras === 1 && m.depois.join() === "implacavel" && m.alvo >= 44, `${tam} missão: dificuldade em chips, uma regra por vez (alvo ${m.alvo}px)`);
    }
    if (aba === "treino") {
      const t = await p.evaluate(() => {
        const sel = document.querySelector("#treino-dif"); const chips = sel.parentElement.querySelectorAll(".chip-escolha");
        const alvo = [...chips].find((c) => c.dataset.valor !== sel.value); alvo.click();
        const bt = getComputedStyle(document.querySelector("#treinar"));
        return { n: chips.length, mudou: sel.value === alvo.dataset.valor, pressed: alvo.getAttribute("aria-pressed"), legivel: bt.color !== bt.backgroundColor };
      });
      ok(t.n >= 2 && t.mudou && t.pressed === "true", `${tam} treino: chips trocam o select (${t.n} chips)`);
      ok(t.legivel, `${tam} treino: "Treinar" legível`);
    }
  }
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
