// F4a residual (auditoria anti-"cara de IA", 23/12): o título da tela (h1), quando está à vista, é o maior texto dela.
// Empate vale; o h1 nunca fica abaixo. Casos do levantamento do Duet, medidos aqui em 360×640, 412×892 e 1366×768:
//   - #duelo: o h1 do confronto ficava abaixo do placar (PV e "VS", 1,45rem) em 360. É o único com h1 à vista.
//   - #lobby (abas Duelos/Ranqueada e Aventuras): o topo do lobby é `visually-hidden` em todos os tamanhos, então
//     não há h1 à vista para a divisão da ranqueada ou o selo de rank passarem. Confere que segue escondido; se um
//     dia aparecer, a régua passa a valer e o checador mede.
//   - #jogo: o HUD da missão chega junto com a missão e esconde o topo antigo com o h1 (hud-missao.css). Confere
//     que o topo some e mede com o número dos dados no cartão (mesmas classes de `placarNo` em
//     static/mesa/mesa-jogo.js; rolar um dado de verdade com o narrador falso não é determinístico) e com a Ficha
//     aberta: sem h1 à vista, não há o que comparar; com h1 à vista, a régua vale.
//   DATABASE_PATH=/tmp/rpg-hierarquia.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-hierarquia-titulos.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/hierarquia-titulos";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return { status: r.status, ...JSON.parse(texto) }; } catch { return { status: r.status }; }
}
const semente = (c, m) => { ok(c, "semente: " + m); if (!c) { console.log(`${falhas} falha(s)`); process.exit(1); } };
async function conta(prefixo, heroi) {
  const usuario = prefixo + Date.now().toString(36).slice(-5) + Math.floor(Math.random() * 1e3);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const f = await api("/api/personagens", { nome: heroi, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
  return { usuario, token, ficha: f.id };
}

const A = await conta("hieA", "Kong");
const B = await conta("hieB", "Fausto");
semente(Boolean(A.ficha && B.ficha), "duas contas com herói");
const saga = await api("/api/sagas", { personagemId: A.ficha }, A.token);
semente(saga.status === 200, "missão aberta");
semente((await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token)).status === 200, "abertura narrada");
const duelo = await api("/api/duelos", { adversario: A.usuario, personagemId: B.ficha }, B.token);
await api(`/api/duelos/${duelo.id}/aceitar`, { personagemId: A.ficha }, A.token);
semente(Boolean(duelo.id), "duelo aceito");

// O h1 da tela e os maiores textos visíveis dela e dos diálogos abertos. "Visível" é o que o olho vê: fora de svg,
// fora de `.visually-hidden` (o recorte de 1 px engana o checkVisibility) e com caixa de verdade.
function medir(sel) {
  const raiz = document.querySelector(sel);
  const tam = (e) => parseFloat(getComputedStyle(e).fontSize);
  const visivel = (e) => { const r = e.getBoundingClientRect();
    return e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && !e.closest(".visually-hidden") && r.width > 2 && r.height > 2; };
  const proprio = (e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
  const nome = (e) => e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + (typeof e.className === "string" && e.className.trim() ? "." + e.className.trim().split(/\s+/).join(".") : "");
  const h1 = raiz.querySelector("h1");
  const camadas = [raiz, ...document.querySelectorAll("dialog[open]")];
  const textos = camadas.flatMap((c) => [...c.querySelectorAll("*")])
    .filter((e) => proprio(e) && visivel(e) && !e.closest("svg, h1"))
    .map((e) => ({ el: nome(e), px: tam(e), texto: e.textContent.trim().slice(0, 24) }))
    .sort((a, b) => b.px - a.px);
  return { h1: { px: tam(h1), visivel: visivel(h1), escondido: Boolean(h1.closest(".visually-hidden")), texto: h1.textContent.trim().slice(0, 30) },
    maior: textos[0], textos };
}
const px = (v) => v.toFixed(1).replace(".", ",") + " px";
// A régua: com h1 à vista, nenhum texto da tela passa dele.
function regra(m, tag, alvo) {
  const achado = alvo && m.textos.find((t) => t.el.includes(alvo));
  const nota = achado ? ` (${alvo} ${px(achado.px)})` : "";
  if (!m.h1.visivel) { console.log(`---   ${tag}: sem h1 à vista, a régua não se aplica (h1 ${px(m.h1.px)}, maior texto ${px(m.maior.px)})${nota}`); return; }
  ok(m.h1.px + 0.05 >= m.maior.px, `${tag}: o h1 é o maior texto — h1 ${px(m.h1.px)}, maior outro ${px(m.maior.px)} (${m.maior.el} "${m.maior.texto}")${nota}`);
}

// Cartão da mesa como `placarNo` monta: número, soma, contra e selo.
function cartaoDosDados() {
  const lista = document.createElement("ol");
  lista.className = "mesa-jogo-placar";
  lista.dataset.prova = "f4a";
  lista.innerHTML = '<li class="mesa-jogo-placar-item" data-quem="jogador"><span class="mesa-placar-quem">Percepção</span>'
    + '<p class="mesa-jogo-resumo" data-resultado="sucesso"><span class="mesa-placar"><span class="mesa-placar-numero">17</span>'
    + '<span class="mesa-placar-soma">+ 2 = 19</span><span class="mesa-placar-contra">contra 15</span>'
    + '<span class="mesa-placar-selo" data-tom="sucesso">Sucesso</span></span><span class="mesa-placar-conta">d20 17 + Percepção 2</span></p></li>';
  document.querySelector("#jogo #cena").after(lista);
  lista.scrollIntoView({ block: "center" });
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const celular = w < 768;
  const tam = `${w}×${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular, reducedMotion: "reduce" });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(15000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/");
  await p.waitForFunction(() => window.rpgDuelos && !document.querySelector("#lobby").hidden);
  await p.evaluate(() => document.fonts.ready);

  // Duelo: o h1 do confronto contra o placar (PV e "VS"). Aqui o h1 está à vista em todo tamanho.
  await p.evaluate((id) => window.rpgDuelos.abrir(id), duelo.id);
  await p.waitForFunction(() => !document.querySelector("#duelo").hidden && document.querySelector("#duelo .placar-pv strong"));
  await p.evaluate(() => scrollTo(0, 0));
  const md = await p.evaluate(medir, "#duelo");
  ok(md.h1.visivel, `${tam} duelo: o h1 "${md.h1.texto}" está à vista`);
  regra(md, `${tam} duelo`, "placar");
  await p.screenshot({ path: `${out}/${w}x${h}-duelo.png` });
  await p.click("#duelo-voltar");
  await p.waitForFunction(() => !document.querySelector("#lobby").hidden);

  // Lobby, aba Duelos > Ranqueada: a divisão (ou "Liga ainda não começou") contra o h1 do lobby.
  // No computador a navegação do lobby muda de lugar; o clique pelo DOM é o mesmo nos dois.
  await p.evaluate(() => { document.querySelector("#tela-tab-duelos").click(); document.querySelector("#duelos-modo-ranqueada").click(); });
  await p.waitForFunction(() => document.querySelector("#lobby .ranq-divisao")?.checkVisibility());
  await p.evaluate(() => document.querySelector("#lobby .ranq-divisao").scrollIntoView({ block: "center" }));
  const ml = await p.evaluate(medir, "#lobby");
  ok(ml.h1.escondido && !ml.h1.visivel, `${tam} lobby: o h1 "${ml.h1.texto}" é só do leitor de tela (topo visually-hidden)`);
  regra(ml, `${tam} lobby/ranqueada`, "ranq-divisao");
  await p.screenshot({ path: `${out}/${w}x${h}-lobby-ranqueada.png` });

  // Missão: o HUD chega com ela e esconde o topo antigo (com o h1).
  await p.evaluate((id) => abrirSaga(id), saga.id);
  await p.waitForFunction(() => !document.querySelector("#jogo").hidden && document.querySelector("#hud-missao")?.checkVisibility());
  await p.waitForFunction(() => !document.querySelector("#jogo > .topo").checkVisibility());
  ok(true, `${tam} missão: o HUD montou e o topo antigo (com o h1) saiu da tela`);
  await p.evaluate(cartaoDosDados);
  regra(await p.evaluate(medir, "#jogo"), `${tam} missão com o cartão dos dados`, "mesa-placar-numero");
  await p.screenshot({ path: `${out}/${w}x${h}-jogo-dados.png` });
  await p.evaluate(() => { document.querySelector("[data-prova='f4a']").remove(); scrollTo(0, 0); });
  // Com o HUD, o botão Ficha do topo antigo fica fora da tela; o clique dele é o mesmo que o HUD dispara.
  await p.evaluate(() => document.querySelector("#abrir-ficha-aventura").click());
  await p.waitForFunction(() => document.querySelector("#ficha-aventura")?.open);
  await p.waitForTimeout(400);
  regra(await p.evaluate(medir, "#jogo"), `${tam} missão com a Ficha aberta`, "h2");
  await p.screenshot({ path: `${out}/${w}x${h}-jogo-ficha.png` });

  ok(!erros.length, `${tam}: sem erro de JavaScript ${erros.slice(0, 2).join(" | ")}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
