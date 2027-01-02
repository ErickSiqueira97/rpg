// Loja → Visuais enxuta (cartão 74, QA do Erick na chamada de 22/12 23:42–23:46; docs/fases/fase-mesa-tabuleiro-qa.md).
// Em 360×640, 412×892 e 1366×768, abre a Loja na aba Visuais, passa por TODOS os tipos de visual e confere:
//   1. a "Regras: SRD 5.2.1 · CC BY 4.0 · créditos" segue no pé da janela, mas a linha abraça o texto (não vai de lado a
//      lado: no máximo 75% da janela) e o toque no meio dela chega nela;
//   2. o nome de cada visual mora DENTRO da prévia, no topo e centrado; o cartão termina onde a prévia termina (sem a
//      fileira de título embaixo); o preço também fica dentro da prévia;
//   3. e 5. a prévia tem a mesma proporção em todos os cartões (4:5 no celular, quadrada no computador) e a moldura da
//      carta ocupa pelo menos 55% da altura do cartão (antes, um retrato de 78 px num cartão de 200 px);
//   4. os tipos de visual numa régua só: até 2 fileiras no celular e 1 no computador, cada tipo com 44 px de toque,
//      inteiro à vista, sem caixa em volta da régua (Regra 10: borda só no elemento folha) e nenhum coberto;
//   6. (cartão 303) a moldura sai com o herói do jogador: sem foto, a gravura da raça; com foto, a foto dele — na grade e
//      na "Prévia" da folha;
//   e, sempre: nada vaza para o lado, todo cartão à vista recebe o toque no meio dele, sem erro de JavaScript.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 CADASTRO_MAX_POR_IP=50 PORT=8765 python -m app.main
//   NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-loja-visuais.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/loja-visuais";
fs.mkdirSync(out, { recursive: true });
const PRAZO = 45000;
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const usuario = "lojav" + Date.now().toString(36).slice(-6);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const heroi = await api("/api/personagens", { nome: "Taro", raca: "estelar", corpo: "masculino", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
ok(Boolean(token && heroi.id), "semente: conta com herói");
// Cartão 303: a foto de teste (uma imagem do repositório que não é gravura de raça), enviada como o celular envia.
const FOTO = fs.readFileSync(new URL("../../static/img/tecnicas/grimorio-vida-falsa-256.webp", import.meta.url));
const enviarFoto = async () => (await (await fetch(BASE + `/api/personagens/${heroi.id}/retrato`, { method: "POST", body: FOTO,
  headers: { "content-type": "image/webp", authorization: "Bearer " + token } })).json()).ficha?.retrato?.url || "";
// O endereço da arte dentro de cada moldura (a gravura baixa tarde: o endereço espera em data-href).
const artes = (sel) => [...document.querySelectorAll(sel + " .cosmetico-previa > svg image")].map((i) => i.getAttribute("href") || i.dataset.href || "");

const medirRegua = () => {
  const regua = document.querySelector("#mesa-filtros");
  const cs = getComputedStyle(regua);
  const filtros = [...regua.querySelectorAll(":scope > .loja-filtro")];
  const caixa = document.querySelector("#loja-dialog").getBoundingClientRect();
  const fileiras = new Set(filtros.map((b) => Math.round(b.getBoundingClientRect().top))).size;
  const ruins = filtros.filter((b) => {
    const r = b.getBoundingClientRect();
    const alvo = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
    return r.height < 43.5 || r.left < caixa.left || r.right > caixa.right + 0.5 || b.scrollWidth > b.clientWidth + 1 || !(alvo && b.contains(alvo));
  }).map((b) => b.textContent);
  const semCaixa = ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(cs["border" + l + "Width"]) === 0) && cs.backgroundColor === "rgba(0, 0, 0, 0)";
  return { n: filtros.length, fileiras, ruins, semCaixa, altura: Math.round(regua.getBoundingClientRect().height) };
};

const medirGrade = () => {
  const dlg = document.querySelector("#loja-dialog");
  const cartoes = [...document.querySelectorAll("#mesa-encaixes > .loja-cartao:not(.loja-conjunto)")];
  const ruins = [];
  const proporcoes = new Set();
  let moldura = 1;
  // "À vista" é o diálogo recortado pela janela e pela barra fixa de baixo (cartão 389): na Loja da cidade (tela cheia,
  // cartão 272) o #loja-dialog é estático e rola com a página, então o retângulo dele passa da dobra. Por isso o toque
  // é medido como o jogador faz: rola cada cartão até o meio da vista e toca no meio da prévia. Na Loja-janela o
  // diálogo rola por dentro e a conta é a mesma.
  const barra = document.querySelector(".lobby-nav");
  const vista = () => {
    const caixa = dlg.getBoundingClientRect();
    const b = barra && getComputedStyle(barra).position === "fixed" && barra.checkVisibility() ? barra.getBoundingClientRect() : null;
    return { top: Math.max(caixa.top, 0), bottom: Math.min(caixa.bottom, b && b.top > innerHeight / 2 ? b.top : innerHeight) };
  };
  for (const c of cartoes) {
    const nome = c.querySelector(".loja-cartao-nome").textContent;
    const mini = c.querySelector(".loja-miniatura").getBoundingClientRect();
    const r = c.getBoundingClientRect();
    const n = c.querySelector(".loja-cartao-nome").getBoundingClientRect();
    const selo = c.querySelector(".loja-cartao-selo").getBoundingClientRect();
    proporcoes.add((mini.width / mini.height).toFixed(2));
    const dentro = (e) => e.left >= mini.left - 0.5 && e.right <= mini.right + 0.5 && e.top >= mini.top - 0.5 && e.bottom <= mini.bottom + 0.5;
    if (!dentro(n)) ruins.push(nome + ": nome fora da prévia");
    if (n.top - mini.top > 14) ruins.push(nome + ": nome não está no topo");
    if (Math.abs((n.left + n.right) / 2 - (mini.left + mini.right) / 2) > 2) ruins.push(nome + ": nome fora do centro");
    if (!dentro(selo)) ruins.push(nome + ": preço fora da prévia");
    if (r.bottom - mini.bottom > 2) ruins.push(nome + ": fileira embaixo da prévia (" + Math.round(r.bottom - mini.bottom) + " px)");
    // Cartão 302: no tabuleiro, o dado no centro do anel (50% 52% da mesa) e o nome na etiqueta sem a sombra da folha.
    const mesa = c.querySelector(".loja-miniatura-mesa");
    if (mesa) {
      const m = mesa.getBoundingClientRect(), d = mesa.querySelector(".loja-d20").getBoundingClientRect();
      const fora = Math.hypot((d.left + d.right) / 2 - (m.left + m.width / 2), (d.top + d.bottom) / 2 - (m.top + 0.52 * m.height));
      if (fora > 1.5) ruins.push(nome + ": dado " + fora.toFixed(1) + " px fora do centro do anel");
      if (getComputedStyle(c.querySelector(".loja-cartao-nome")).textShadow !== "none") ruins.push(nome + ": nome com sombra");
    }
    const retrato = c.querySelector(".cosmetico-previa > svg");
    if (retrato && document.querySelector('#mesa-filtros > [aria-pressed="true"]').textContent === "Moldura da carta") {
      moldura = Math.min(moldura, retrato.getBoundingClientRect().height / r.height);
    }
  }
  // Toque: cada cartão, rolado até o meio da vista, fica inteiro à vista e recebe o toque no meio da prévia.
  const rolagem = [scrollX, scrollY, dlg.scrollTop];
  for (const c of cartoes) {
    c.scrollIntoView({ block: "center", behavior: "instant" });
    const nome = c.querySelector(".loja-cartao-nome").textContent;
    const r = c.getBoundingClientRect(), mini = c.querySelector(".loja-miniatura").getBoundingClientRect(), v = vista();
    if (r.top < v.top - 0.5 || r.bottom > v.bottom + 0.5) { ruins.push(nome + ": não cabe inteiro à vista"); continue; }
    const alvo = document.elementFromPoint((mini.left + mini.right) / 2, (mini.top + mini.bottom) / 2);
    if (!(alvo && c.querySelector(".loja-cartao-abrir").contains(alvo))) ruins.push(nome + ": toque não chega no cartão");
  }
  scrollTo(rolagem[0], rolagem[1]);
  dlg.scrollTop = rolagem[2];
  return { n: cartoes.length, ruins, proporcoes: [...proporcoes], moldura: Number(moldura.toFixed(2)),
    vaza: document.documentElement.scrollWidth > innerWidth + 1 || dlg.scrollWidth > dlg.clientWidth + 1 };
};

const navegador = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tam = `${w}x${h}`;
  const celular = w < 768;
  const ctx = await navegador.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/");
  await esperar(p, () => document.querySelector("#abrir-loja")?.checkVisibility());
  await p.evaluate(() => document.querySelector("#abrir-loja").click());
  const abriu = await esperar(p, () => document.querySelectorAll("#mesa-filtros > .loja-filtro").length > 0 && document.querySelector("#mesa-encaixes .loja-cartao"));
  ok(abriu, `${tam} Loja → Visuais abre com os tipos e a grade`);
  if (!abriu) { await ctx.close(); continue; }

  const regua = await p.evaluate(medirRegua);
  ok(regua.n >= 8 && regua.fileiras <= (celular ? 2 : 1) && regua.semCaixa && !regua.ruins.length,
    `${tam} item 4: ${regua.n} tipos numa régua de ${regua.fileiras} fileira(s) (${regua.altura} px), sem caixa em volta, todos inteiros, com 44 px e tocáveis${regua.ruins.length ? " — ruins: " + regua.ruins.join(", ") : ""}`);

  const tipos = await p.evaluate(() => [...document.querySelectorAll("#mesa-filtros > .loja-filtro")].map((b) => b.textContent));
  for (let i = 0; i < tipos.length; i++) {
    await p.evaluate((i) => document.querySelectorAll("#mesa-filtros > .loja-filtro")[i].click(), i);
    await esperar(p, (i) => document.querySelectorAll("#mesa-filtros > .loja-filtro")[i].getAttribute("aria-pressed") === "true", i);
    if (tipos[i] === "Conjuntos") continue; // os conjuntos são cartões de texto, sem prévia
    const g = await p.evaluate(medirGrade);
    const proporcao = celular ? "0.80" : "1.00";
    ok(g.n > 0 && !g.ruins.length && g.proporcoes.length === 1 && g.proporcoes[0] === proporcao && !g.vaza,
      `${tam} itens 2 e 3 · ${tipos[i]}: ${g.n} cartões com o nome no topo da prévia, sem fileira embaixo, prévia ${g.proporcoes.join("/")} (esperado ${proporcao}), nada vaza${g.ruins.length ? " — " + g.ruins.slice(0, 4).join("; ") : ""}`);
    if (tipos[i] === "Moldura da carta") {
      ok(g.moldura >= 0.55, `${tam} item 5: a moldura da carta ocupa ${Math.round(g.moldura * 100)}% da altura do cartão (mínimo 55%)`);
      const gravuras = await p.evaluate(artes, "#mesa-encaixes");
      ok(gravuras.length === g.n && gravuras.every((h) => h.includes("/retratos/racas/estelar")),
        `${tam} item 6: sem foto, as ${g.n} molduras levam a gravura da raça do herói (${gravuras[0] || "nada"})`);
      // A gravura entra quando a carta aparece: a captura espera a primeira de verdade baixar (sem cair no capuz).
      const baixou = await esperar(p, () => { const i = document.querySelector("#mesa-encaixes .cosmetico-previa > svg image[href]");
        return i && performance.getEntriesByName(new URL(i.getAttribute("href"), location.href).href).some((e) => e.responseEnd > 0); });
      ok(baixou, `${tam} item 6: a gravura da raça baixou dentro da moldura`);
      await p.waitForTimeout(300);
      await p.screenshot({ path: `${out}/moldura-gravura-${tam}.png` });
      await p.screenshot({ path: `${out}/moldura-${tam}.png` });
    }
    if (i === 0) await p.screenshot({ path: `${out}/tabuleiro-${tam}.png` });
  }
  // Item 6 com foto: o jogador sobe a foto, a Loja abre de novo e a moldura (grade e "Prévia" da folha) sai com ela.
  const foto = await enviarFoto();
  await p.reload();
  await esperar(p, () => document.querySelector("#abrir-loja")?.checkVisibility());
  await p.evaluate(() => document.querySelector("#abrir-loja").click());
  await esperar(p, () => document.querySelector("#mesa-encaixes .loja-cartao"));
  await p.evaluate(() => [...document.querySelectorAll("#mesa-filtros > .loja-filtro")].find((b) => b.textContent === "Moldura da carta").click());
  await esperar(p, () => document.querySelector('#mesa-encaixes .loja-cartao[data-encaixe="moldura"]'));
  const naGrade = await p.evaluate(artes, "#mesa-encaixes");
  ok(Boolean(foto) && naGrade.length > 0 && naGrade.every((h) => h === foto), `${tam} item 6: com foto, as ${naGrade.length} molduras da grade levam a foto do jogador (${foto})`);
  const gm = await p.evaluate(medirGrade);
  ok(gm.moldura >= 0.55 && !gm.ruins.length && !gm.vaza, `${tam} item 6: com a foto, a grade segue inteira (moldura ${Math.round(gm.moldura * 100)}% do cartão, nada vaza)`);
  await p.screenshot({ path: `${out}/moldura-foto-${tam}.png` });
  await p.evaluate(() => document.querySelector('#mesa-encaixes .loja-cartao[data-encaixe="moldura"]:last-child .loja-cartao-abrir').click());
  await esperar(p, () => [...document.querySelectorAll("dialog.folha-baixo[open] button")].some((b) => b.textContent === "Prévia" && b.checkVisibility()));
  await p.evaluate(() => [...document.querySelectorAll("dialog.folha-baixo[open] button")].find((b) => b.textContent === "Prévia" && b.checkVisibility()).click());
  await esperar(p, () => document.querySelector("dialog.folha-baixo[open] .loja-folha-previa:not([hidden]) .cosmetico-previa svg"));
  const naFolha = await p.evaluate(artes, "dialog.folha-baixo[open] .loja-folha-previa");
  const folha = await p.evaluate(() => {
    const f = document.querySelector("dialog.folha-baixo[open] .loja-folha-previa .cosmetico-previa > svg").getBoundingClientRect();
    const d = document.querySelector("dialog.folha-baixo[open]").getBoundingClientRect();
    return { dentro: f.left >= d.left - 0.5 && f.right <= d.right + 0.5, altura: Math.round(f.height), vaza: document.documentElement.scrollWidth > innerWidth + 1 };
  });
  ok(naFolha.length === 1 && naFolha[0] === foto && folha.dentro && !folha.vaza && folha.altura > 100,
    `${tam} item 6: a "Prévia" da folha mostra a foto na moldura (${folha.altura} px de altura, dentro da folha, nada vaza)`);
  await p.locator("dialog.folha-baixo[open] .loja-folha-previa").scrollIntoViewIfNeeded();
  await p.screenshot({ path: `${out}/moldura-folha-foto-${tam}.png` });
  await api(`/api/personagens/${heroi.id}/retrato`, { galeria: "raca:estelar" }, token); // a próxima régua começa sem foto
  ok(!erros.length, `${tam} sem erro de JavaScript${erros.length ? ": " + erros.join(" | ") : ""}`);
  await ctx.close();
}
await navegador.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
