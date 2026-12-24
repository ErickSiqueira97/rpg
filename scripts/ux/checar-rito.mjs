// Botão "Cumprir rito de estágio" na ficha da aventura (verificação do Erick, 21/12). Confere, como jogador:
//   - solo: herói no limiar (nível 17, estágio 2, rito pronto) abre a ficha na missão, o botão aparece,
//     o clique cumpre (aviso DENTRO da ficha, pois o #status fica atrás do diálogo), o botão some e
//     a ficha gravada sobe para o estágio 3 sem o pronto; reabrir a ficha não traz o botão de volta;
//   - mesa em grupo/duelo: o mesmo diálogo abre para OUTRO herói (rpgFichaAventura) — o clique tem que
//     mirar o herói EXIBIDO, nunca o fichaAtual do fluxo solo. Com a ficha de outra conta exibida, o
//     clique não toca o herói do fichaAtual, o diálogo continua na mesma ficha e o motivo aparece
//     dentro da ficha. (Antes da correção, o clique cumpria o rito do fichaAtual e trocava a ficha.)
//   - nenhum erro de JavaScript.
// Servidor local, modo falso e banco temporário (a semente ajusta a ficha direto no banco, como o jogo grava):
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   RITO_DB=/tmp/rpg-ci.sqlite node scripts/ux/checar-rito.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const DB = process.env.RITO_DB || "/tmp/rpg-ci.sqlite";
const out = process.argv[2] || "/tmp/telas-ci/rito";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
function mexerFicha(heroiId, campos) {
  execFileSync("python3", ["-c", `
import json, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
row = db.execute("SELECT sheet_json FROM characters WHERE id=?", (sys.argv[2],)).fetchone()
sheet = json.loads(row[0]); sheet.update(json.loads(sys.argv[3]))
db.execute("UPDATE characters SET sheet_json=? WHERE id=?", (json.dumps(sheet), sys.argv[2])); db.commit()
`, DB, heroiId, JSON.stringify(campos)]);
}
function lerFicha(heroiId) {
  const saida = execFileSync("python3", ["-c", `
import json, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
row = db.execute("SELECT sheet_json FROM characters WHERE id=?", (sys.argv[2],)).fetchone()
s = json.loads(row[0]); print(json.dumps({k: s.get(k) for k in ("nivel", "estagio", "ritoPronto")}))
`, DB, heroiId]);
  return JSON.parse(saida.toString());
}
const CORPO = { origem: "Órfão de Guerra", origemId: "orfao_de_guerra", arquetipo: "Espadachim", classe: "espadachim",
  raca: "humano", atributos: { forca: 15, agilidade: 14, vigor: 13, percepcao: 12, intelecto: 10, essencia: 8 },
  bonusOrigem: { agilidade: 2, vigor: 1 } };
async function contaComHeroi(nome) {
  const usuario = nome + Date.now().toString(36) + Math.floor(Math.random() * 1e4);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const ficha = await api("/api/personagens", { nome, ...CORPO }, token);
  return { token, ficha };
}

const a = await contaComHeroi("Limiar");
const saga = await api("/api/sagas", { personagemId: a.ficha.id }, a.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, a.token);
const b = await contaComHeroi("Exibido");
ok(Boolean(a.token && a.ficha.id && saga.id && b.ficha.id), "semente: duas contas, heróis e uma aventura começada");
const LIMIAR = { nivel: 17, xp: 230000, estagio: 2, ritoPronto: true };
mexerFicha(a.ficha.id, LIMIAR);
mexerFicha(b.ficha.id, LIMIAR);
const fichaB = (await api("/api/personagens", null, b.token)).find((f) => f.id === b.ficha.id);
ok(fichaB && fichaB.ficha.ritoPronto === true, "semente: a ficha de B está no limiar, com o rito pronto");

const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function entrarNaMissao(p) {
  await p.evaluate(() => { document.querySelector("#tela-tab-aventuras").click(); document.querySelector("#aventuras-vista-andamento").click(); });
  await p.waitForTimeout(1500);
  await p.evaluate(() => { const el = document.querySelector("#aventuras-lista .carta-acao"); el.scrollIntoView(); el.click(); });
  await p.waitForTimeout(1200);
  await p.evaluate(() => {
    const dlg = document.querySelector("dialog[open]");
    [...dlg.querySelectorAll("button")].find((x) => /continuar/i.test(x.textContent)).click();
  });
  await p.waitForTimeout(3000);
  return p.evaluate(() => document.querySelector("#jogo").checkVisibility());
}

// ---------------------------------------------------------------- solo
{
  const ctx = await browser.newContext({ viewport: { width: 412, height: 892 } });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, a.token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  await p.goto(BASE + "/");
  await p.waitForTimeout(2000);
  ok(await entrarNaMissao(p), "solo: entrou na missão em andamento");
  await p.evaluate(() => document.querySelector("#abrir-ficha-aventura").click());
  await p.waitForTimeout(1500);
  const antes = await p.evaluate(() => ({ aberto: document.querySelector("#ficha-aventura").open,
    ritoVisivel: document.querySelector("#rito").checkVisibility() }));
  ok(antes.aberto && antes.ritoVisivel, "solo: a ficha abre com o botão do rito visível no limiar");
  await p.screenshot({ path: path.join(out, "rito-solo-antes.png") });
  await p.evaluate(() => document.querySelector("#rito").click());
  await p.waitForTimeout(2000);
  const depois = await p.evaluate(() => ({ ritoVisivel: document.querySelector("#rito").checkVisibility(),
    aviso: (document.querySelector("#ficha-aventura-rito-aviso") || { textContent: "" }).textContent }));
  ok(!depois.ritoVisivel, "solo: depois do clique o botão some");
  ok(/estágio 3/.test(depois.aviso), `solo: o aviso dentro da ficha confirma o estágio ("${depois.aviso}")`);
  const gravada = lerFicha(a.ficha.id);
  ok(gravada.estagio === 3 && gravada.ritoPronto === false, "solo: a ficha gravada subiu para o estágio 3, sem o pronto");
  await p.screenshot({ path: path.join(out, "rito-solo-depois.png") });
  await p.evaluate(() => document.querySelector("#fechar-ficha-aventura").click());
  await p.waitForTimeout(400);
  await p.evaluate(() => document.querySelector("#abrir-ficha-aventura").click());
  await p.waitForTimeout(1200);
  ok(await p.evaluate(() => document.querySelector("#rito").hidden), "solo: reabrir a ficha não traz o botão de volta");
  ok(erros.length === 0, "solo: nenhum erro de JavaScript" + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

// ------------------------------------------------- mesa em grupo / duelo: a ficha exibida manda
{
  mexerFicha(a.ficha.id, LIMIAR); // A pronto de novo: é o fichaAtual que o clique NÃO pode tocar.
  const ctx = await browser.newContext({ viewport: { width: 360, height: 640 } });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, a.token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  await p.goto(BASE + "/");
  await p.waitForTimeout(2000);
  ok(await entrarNaMissao(p), "mesa: entrou na missão solo antes (o fichaAtual vira o herói A)");
  await p.evaluate(() => document.querySelector("#inicio").click());
  await p.waitForTimeout(2000);
  await p.evaluate((fb) => window.rpgFichaAventura(fb, null), fichaB);
  await p.waitForTimeout(1200);
  const antes = await p.evaluate(() => ({ titulo: document.querySelector("#ficha-aventura-titulo").textContent,
    ritoVisivel: document.querySelector("#rito").checkVisibility() }));
  ok(antes.titulo === "Exibido" && antes.ritoVisivel, "mesa: o diálogo exibe a ficha de B, com o botão do rito");
  await p.evaluate(() => document.querySelector("#rito").click());
  await p.waitForTimeout(2000);
  const depois = await p.evaluate(() => ({ titulo: document.querySelector("#ficha-aventura-titulo").textContent,
    aviso: (document.querySelector("#ficha-aventura-rito-aviso") || { textContent: "" }).textContent }));
  ok(depois.titulo === "Exibido", `mesa: depois do clique o diálogo continua na ficha de B ("${depois.titulo}")`);
  ok(depois.aviso.length > 0, `mesa: o motivo aparece dentro da ficha ("${depois.aviso}")`);
  const fa = lerFicha(a.ficha.id);
  const fb = lerFicha(b.ficha.id);
  ok(fa.estagio === 2 && fa.ritoPronto === true, "mesa: o herói do fichaAtual (A) ficou intacto");
  ok(fb.estagio === 2 && fb.ritoPronto === true, "mesa: a ficha exibida (B, de outra conta) ficou intacta");
  await p.screenshot({ path: path.join(out, "rito-mesa-depois.png") });
  ok(erros.length === 0, "mesa: nenhum erro de JavaScript" + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

await browser.close();
console.log(falhas === 0 ? "TUDO OK" : `${falhas} FALHA(S)`);
process.exit(falhas === 0 ? 0 : 1);
