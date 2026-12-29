// Link "Licença SRD": existe em todas as telas (menos na missão e em Aventuras, onde some de propósito) e nunca
// cobre nem é coberto por nada. Relato do testador (22/12): cobria o cartão de criar conta e o "Pausar" da mesa.
// Em cada tela × 3 tamanhos mede o link contra TODO elemento visível da página, no topo e no fim da rolagem:
//   - no topo: nada do fluxo da página cruza o link (as barras fixas passam sobre o conteúdo ao rolar, é normal);
//   - no fim: nada, nem barra fixa, cruza o link, e o toque no meio dele chega nele.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/medir-licenca.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/licenca";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const sufixo = Date.now().toString(36).slice(-6);
async function conta(prefixo, nome) {
  const usuario = prefixo + sufixo;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: ficha.id };
}
const A = await conta("licA", "Taro"), B = await conta("licB", "Rin"), C = await conta("licC", "Kael");
const saga = await api("/api/sagas", { personagemId: A.ficha }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
// Duas mesas da mesma missão (aberta a herói novo): uma começada, que é onde mora o "Pausar", e outra na sala de espera.
// O jogo deixa uma mesa ativa por jogador: a sala de espera é da terceira conta.
async function mesa(X) {
  const m = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: X.ficha, convidados: [B.usuario] }, X.token);
  if (!m.id) console.log("  mesa recusada: " + JSON.stringify(m));
  else await api(`/api/grupos/${m.id}/aceitar`, { personagemId: X.ficha }, X.token);  // cartão 147: entra pelo próprio convite
  return m.id;
}
const rodando = await mesa(A);
await api(`/api/grupos/${rodando}/aceitar`, { personagemId: B.ficha }, B.token);
await api(`/api/grupos/${rodando}/iniciar`, {}, A.token);
const sala = await mesa(C);
await api("/api/duelos", { adversario: B.usuario, personagemId: A.ficha }, A.token);
const lista = await api("/api/duelos", null, B.token);
const duelo = (lista.duelos || lista).find?.((d) => d.estado === "convite")?.id;
await api(`/api/duelos/${duelo}/aceitar`, { personagemId: B.ficha }, B.token);
ok(A.token && saga.id && sala && rodando && duelo, "semente: contas, missão solo, sala de espera, mesa em grupo e duelo");

const medir = (p, fim) => p.evaluate((fim) => {
  window.scrollTo({ top: fim ? document.documentElement.scrollHeight : 0, behavior: "instant" });
  const link = document.querySelector("body > footer .credito-srd-dobra > summary");
  if (!link || !link.checkVisibility({ visibilityProperty: true })) return { existe: false, cruza: [] };
  // A área medida é a de toque (44 px), não só as letras.
  const r = link.getBoundingClientRect();
  const fixo = (e) => { for (; e && e !== document.body; e = e.parentElement) if (/fixed|sticky/.test(getComputedStyle(e).position)) return true; return false; };
  const linkFixo = getComputedStyle(document.querySelector("body > footer")).position === "fixed";
  const cruza = [];
  for (const e of document.querySelectorAll("body *")) {
    if (e.contains(link) || link.contains(e) || !e.checkVisibility({ visibilityProperty: true, opacityProperty: true })) continue;
    const c = e.getBoundingClientRect();
    if (!c.width || !c.height || c.left >= r.right - 1 || c.right <= r.left + 1 || c.top >= r.bottom - 1 || c.bottom <= r.top + 1) continue;
    if (!fim && !linkFixo && fixo(e)) continue;
    cruza.push(e.tagName.toLowerCase() + (e.id ? "#" + e.id : e.classList[0] ? "." + e.classList[0] : ""));
  }
  const alvo = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
  return { existe: true, cruza, toca: Boolean(alvo && link.contains(alvo)), naTela: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight,
    folga: Math.round(innerHeight - r.bottom), vaza: document.documentElement.scrollWidth > innerWidth + 1, texto: link.textContent.trim() };
}, fim);

const navegador = await chromium.launch({ executablePath: process.env.CHROME || undefined });
await Promise.all([[360, 640], [412, 892], [1366, 768]].map(async ([w, h]) => {
  const tam = `${w}x${h}`;
  async function abrir(token) {
    const ctx = await navegador.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    if (token) await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(15000);
    p.on("pageerror", (e) => ok(false, `${tam} pageerror ${e.message}`));
    return p;
  }
  async function conferir(p, tela, seletor) {
    await p.waitForSelector(seletor, { state: "visible" }).catch(() => ok(false, `${tam} ${tela}: a tela não abriu (${seletor})`));
    await p.waitForTimeout(900);
    const topo = await medir(p, false);
    await p.waitForTimeout(100);
    await p.screenshot({ path: `${out}/${tela}-${tam}-topo.png` });
    const fim = await medir(p, true);
    await p.waitForTimeout(100);
    await p.screenshot({ path: `${out}/${tela}-${tam}-fim.png` });
    ok(fim.existe && fim.texto === "Licença SRD", `${tam} ${tela}: o link existe`);
    const lista = [...new Set([...topo.cruza, ...fim.cruza])];
    ok(!lista.length, `${tam} ${tela}: nada cruza o link${lista.length ? " — " + lista.slice(0, 8).join(", ") : ""}`);
    ok(fim.naTela && fim.toca && !fim.vaza, `${tam} ${tela}: no fim da página o link está à vista e tocável (${fim.folga}px até a borda)`);
  }
  const some = async (p, tela, seletor) => {
    await p.waitForSelector(seletor, { state: "visible" });
    await p.waitForTimeout(600);
    ok(!(await p.evaluate(() => document.querySelector("body > footer").checkVisibility())), `${tam} ${tela}: o link some`);
    await p.screenshot({ path: `${out}/${tela}-${tam}.png` });
  };
  const clicar = (p, seletor) => p.evaluate((s) => document.querySelector(s).click(), seletor);

  const fora = await abrir(null);
  await fora.goto(BASE + "/");
  await conferir(fora, "login", "#auth-form");
  await clicar(fora, "#auth-tab-criar");
  await conferir(fora, "criar-conta", "#auth-form");
  await fora.goto(BASE + "/static/changelog.html");
  await conferir(fora, "novidades", ".changelog-corpo");

  const p = await abrir(A.token);
  await p.goto(BASE + "/");
  await conferir(p, "inicio", "#lobby");
  // Aberta, a cartela cabe na tela e leva ao mesmo destino.
  await clicar(p, "body > footer summary");
  await p.waitForTimeout(200);
  const aberta = await p.evaluate(() => { const t = document.querySelector("#credito-srd"), r = t.getBoundingClientRect();
    const alvo = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { ok: t.checkVisibility() && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight && t.contains(alvo), href: t.querySelector("a").href }; });
  ok(aberta.ok && aberta.href.includes("dndbeyond.com/srd"), `${tam} inicio: aberta, a licença cabe na tela, por cima do conteúdo`);
  await p.screenshot({ path: `${out}/licenca-aberta-${tam}.png` });
  await clicar(p, "body > footer summary");
  for (const [aba, seletor] of [["duelos", "#duelos"], ["amigos", "#amigos"], ["rankings", "#tela-rankings"]]) {
    await clicar(p, `#tela-tab-${aba}`);
    await conferir(p, aba, seletor);
  }
  await clicar(p, "#tela-tab-aventuras");
  await some(p, "aventuras", "#tela-aventuras");
  // Ficha do herói (Mochila) e Árvore (aba Técnicas).
  await clicar(p, "#tela-tab-herois");
  await p.waitForTimeout(500);
  await p.evaluate(() => rpgAbrirTelaHeroi(true));
  await clicar(p, "#hub-tab-mochila");
  await conferir(p, "ficha-do-heroi", "#hub");
  // Loja e Árvore em tela cheia cobrem a página inteira: o link de fora não pode aparecer por cima delas.
  const coberto = async (tela, seletor) => {
    await p.waitForSelector(seletor, { state: "visible" });
    await p.waitForTimeout(900);
    const r = await p.evaluate((s) => { const l = document.querySelector("body > footer summary").getBoundingClientRect(), t = document.querySelector(s);
      const alvo = document.elementFromPoint((l.left + l.right) / 2, (l.top + l.bottom) / 2);
      return { porCima: Boolean(alvo && alvo.closest("body > footer")), interno: Boolean(t.querySelector(".credito-srd-local")) }; }, seletor);
    ok(!r.porCima, `${tam} ${tela}: o link do rodapé não aparece por cima`);
    await p.screenshot({ path: `${out}/${tela}-${tam}.png` });
    return r;
  };
  await clicar(p, "#tela-tab-loja");
  ok((await coberto("loja", "#loja-dialog")).interno, `${tam} loja: tem o próprio crédito do SRD`);
  await p.evaluate(() => document.querySelector("#loja-dialog").close());
  await clicar(p, "#hub-tab-tecnicas");
  await p.waitForTimeout(1200);
  const cheia = await p.evaluate(() => Boolean(window.rpgArvoreCheia && rpgArvoreCheia.aberta()));
  if (cheia) {
    await coberto("arvore", "[data-arvore-cheia]");
    await p.evaluate(() => rpgArvoreCheia.fechar());
  } else await conferir(p, "arvore", "#hub-painel-tecnicas");

  const espera = await abrir(C.token);
  await espera.goto(BASE + "/");
  await espera.waitForSelector("#lobby", { state: "visible" });
  await espera.evaluate((id) => rpgGrupo.abrir(id), sala);
  await conferir(espera, "mesa-sala-de-espera", "#grupo-preparo");
  await p.evaluate((id) => rpgGrupo.abrir(id), rodando);
  await conferir(p, "mesa-em-grupo", "#grupo-pausar");
  await p.evaluate(() => { document.querySelector("#grupo-mesa").hidden = true; });
  await p.evaluate((id) => rpgDuelos.abrir(id), duelo);
  await conferir(p, "duelo", "#duelo-placar");
  await p.evaluate(() => { document.querySelector("#duelo").hidden = true; });
  await p.evaluate((id) => abrirSaga(id), saga.id);
  await some(p, "missao-solo", "#jogo");
}));
await navegador.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
