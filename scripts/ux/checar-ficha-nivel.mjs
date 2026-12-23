// Diálogo da ficha (#ficha-aventura): "Subir de nível" e as ações irmãs (frente irmã do rito, #376).
// Confere, como jogador, que TODA ação do diálogo mira o herói EXIBIDO e confirma DENTRO da ficha
// (o #status da página fica atrás do <dialog> modal):
//   - solo: herói com melhoria pendente abre a ficha na missão, o botão aparece, o clique sobe o
//     atributo DELE (+2), desarma o pendente, o aviso aparece dentro da ficha e o botão some;
//   - mesa (positivo): o diálogo exibe o herói B do MESMO dono (rpgFichaAventura, como a mesa em
//     grupo abre a ficha) enquanto o fichaAtual do fluxo solo é o herói A — quem sobe é B; A intacto;
//   - corpo e retrato na mesa: agem no exibido (B) e NÃO trocam o fichaAtual (continua A);
//   - mesa (negativo): ficha de OUTRA conta exibida — o clique recebe o 404 dentro da ficha e
//     ninguém muda (antes da correção, o clique subia o herói do fichaAtual em silêncio).
// Servidor local, modo falso e banco temporário (a semente ajusta a ficha direto no banco):
//   DATABASE_PATH=/tmp/rpg-ficha-nivel.sqlite RPG_LLM_FAKE=1 PORT=8771 python -m app.main
//   NIVEL_DB=/tmp/rpg-ficha-nivel.sqlite BASE=http://127.0.0.1:8771 node scripts/ux/checar-ficha-nivel.mjs [pasta]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8771";
const DB = process.env.NIVEL_DB || "/tmp/rpg-ficha-nivel.sqlite";
const out = process.argv[2] || "/tmp/telas-ci/ficha-nivel";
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
// O plano de teste só permite 1 herói ativo por conta: o segundo herói do mesmo dono (o
// "exibido" da mesa) entra como cópia da linha do primeiro, direto no banco, e a conta vira
// Pro (`pro_ate` no futuro — vaga extra só vale com assinatura ativa, app/plans.py). É o
// estado que uma conta com 2+ heróis ativos tem. Sem isso, o segundo herói nasce
// "adormecido" e o servidor recusa as escritas dele (403 personagem_adormecido).
function liberarSegundaVaga(heroiId) {
  execFileSync("python3", ["-c", `
import sqlite3, sys, time
db = sqlite3.connect(sys.argv[1])
uid = db.execute("SELECT user_id FROM characters WHERE id=?", (sys.argv[2],)).fetchone()[0]
db.execute("UPDATE users SET pro_ate=? WHERE id=?", (int(time.time()) + 365 * 86400, uid)); db.commit()
`, DB, heroiId]);
}
function inserirSegundoHeroi(modeloId, nome) {
  const saida = execFileSync("python3", ["-c", `
import sqlite3, sys, uuid
db = sqlite3.connect(sys.argv[1])
cols = [r[1] for r in db.execute("PRAGMA table_info(characters)") if r[1] != "id"]
row = db.execute("SELECT " + ",".join(cols) + " FROM characters WHERE id=?", (sys.argv[2],)).fetchone()
novo = str(uuid.uuid4())
valores = dict(zip(cols, row)); valores["name"] = sys.argv[3]
db.execute("INSERT INTO characters (id," + ",".join(cols) + ") VALUES (?," + ",".join("?" * len(cols)) + ")",
           [novo] + [valores[c] for c in cols])
db.commit(); print(novo)
`, DB, modeloId, nome]);
  return saida.toString().trim();
}
async function lerHeroi(token, id) {
  const lista = await api("/api/personagens", null, token);
  const f = (lista || []).find((x) => x.id === id) || {};
  return { forca: (f.atributos || {}).forca, pendente: Boolean(f.pendente), corpo: f.corpo || "",
    nome: f.nome || "", retratoTipo: ((f.ficha || {}).retrato || {}).tipo || "",
    retratoId: ((f.ficha || {}).retrato || {}).id || "" };
}
const CORPO = { origem: "Órfão de Guerra", origemId: "orfao_de_guerra", arquetipo: "Espadachim", classe: "espadachim",
  raca: "humano", atributos: { forca: 15, agilidade: 14, vigor: 13, percepcao: 12, intelecto: 10, essencia: 8 },
  bonusOrigem: { agilidade: 2, vigor: 1 } };
async function novaConta(nome) {
  const usuario = nome + Date.now().toString(36) + Math.floor(Math.random() * 1e4);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  return token;
}
async function novoHeroi(token, nome) {
  return api("/api/personagens", { nome, ...CORPO }, token);
}

// ---------------------------------------------------------- semente
const tokenA = await novaConta("DonoA");
const heroiA = await novoHeroi(tokenA, "Solo Atual");
liberarSegundaVaga(heroiA.id);
const idB = inserirSegundoHeroi(heroiA.id, "Exibido Mesa");
const heroiB = { id: idB };
const tokenC = await novaConta("DonoC");
const heroiC = await novoHeroi(tokenC, "De Outra Conta");
const listaA = await api("/api/personagens", null, tokenA);
ok(Boolean(tokenA && heroiA.id && heroiB.id && tokenC && heroiC.id
  && (listaA || []).some((f) => f.id === heroiB.id)),
  "semente: conta A com dois heróis (A e B) e conta C com o herói C");
const saga = await api("/api/sagas", { personagemId: heroiA.id }, tokenA);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, tokenA);
ok(Boolean(saga.id), "semente: aventura do herói A começada");
mexerFicha(heroiA.id, { pendente: true });
mexerFicha(heroiB.id, { pendente: true });
mexerFicha(heroiC.id, { pendente: true });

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
async function novaPagina(token, viewport) {
  const ctx = await browser.newContext({ viewport });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  await p.goto(BASE + "/");
  await p.waitForTimeout(2000);
  return { ctx, p, erros };
}
const fichaAtualId = (p) => p.evaluate(() => { try { return fichaAtual && fichaAtual.id; } catch { return "indisponivel"; } });
const avisoDe = (p, sel) => p.evaluate((s) => (document.querySelector(s) || { textContent: "" }).textContent, sel);

// ---------------------------------------------------------------- solo
{
  const { ctx, p, erros } = await novaPagina(tokenA, { width: 412, height: 892 });
  ok(await entrarNaMissao(p), "solo: entrou na missão em andamento");
  const antes = await lerHeroi(tokenA, heroiA.id);
  await p.evaluate(() => document.querySelector("#abrir-ficha-aventura").click());
  await p.waitForTimeout(1500);
  const aberta = await p.evaluate(() => ({ aberto: document.querySelector("#ficha-aventura").open,
    subirVisivel: document.querySelector("#subir").checkVisibility() }));
  ok(aberta.aberto && aberta.subirVisivel, "solo: a ficha abre com o botão de subir visível (melhoria pendente)");
  await p.screenshot({ path: path.join(out, "nivel-solo-antes.png") });
  await p.evaluate(() => document.querySelector("#subir").click());
  await p.waitForTimeout(2000);
  const aviso = await avisoDe(p, "#ficha-aventura-subir-aviso");
  ok(/nível atualizado/i.test(aviso), `solo: o aviso dentro da ficha confirma ("${aviso}")`);
  const depois = await lerHeroi(tokenA, heroiA.id);
  ok(depois.forca === Math.min(20, (antes.forca || 0) + 2) && depois.pendente === false,
    `solo: o atributo do herói subiu +2 (${antes.forca} → ${depois.forca}) e o pendente desarmou`);
  ok(await p.evaluate(() => document.querySelector("#subir").hidden), "solo: depois do clique o botão some (ficha redesenhada)");
  await p.screenshot({ path: path.join(out, "nivel-solo-depois.png") });
  ok(erros.length === 0, "solo: nenhum erro de JavaScript" + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

// --------------------------------------- mesa: a ficha exibida manda (positivo, mesmo dono)
{
  mexerFicha(heroiA.id, { pendente: true }); // A pronto de novo: é ele que o clique NÃO pode tocar.
  const { ctx, p, erros } = await novaPagina(tokenA, { width: 360, height: 640 });
  ok(await entrarNaMissao(p), "mesa: entrou na missão solo antes (o fichaAtual vira o herói A)");
  await p.evaluate(() => document.querySelector("#inicio").click());
  await p.waitForTimeout(2000);
  const aAntes = await lerHeroi(tokenA, heroiA.id);
  const bAntes = await lerHeroi(tokenA, heroiB.id);
  ok((await fichaAtualId(p)) === heroiA.id, "mesa: o fichaAtual do fluxo solo é o herói A");
  const fichaB = (await api("/api/personagens", null, tokenA)).find((f) => f.id === heroiB.id);
  await p.evaluate((fb) => window.rpgFichaAventura(fb, null), fichaB);
  await p.waitForTimeout(1200);
  const aberta = await p.evaluate(() => ({ titulo: document.querySelector("#ficha-aventura-titulo").textContent,
    subirVisivel: document.querySelector("#subir").checkVisibility() }));
  ok(aberta.titulo === "Exibido Mesa" && aberta.subirVisivel, "mesa: o diálogo exibe a ficha de B, com o botão de subir");
  await p.screenshot({ path: path.join(out, "nivel-mesa-antes.png") });
  await p.evaluate(() => document.querySelector("#subir").click());
  await p.waitForTimeout(2000);
  const aviso = await avisoDe(p, "#ficha-aventura-subir-aviso");
  ok(aviso.length > 0, `mesa: a confirmação aparece dentro da ficha ("${aviso}")`);
  const bDepois = await lerHeroi(tokenA, heroiB.id);
  const aDepois = await lerHeroi(tokenA, heroiA.id);
  ok(bDepois.forca === Math.min(20, (bAntes.forca || 0) + 2) && bDepois.pendente === false,
    `mesa: quem subiu foi o EXIBIDO (B: ${bAntes.forca} → ${bDepois.forca}, pendente desarmado)`);
  ok(aDepois.forca === aAntes.forca && aDepois.pendente === true,
    "mesa: o herói do fichaAtual (A) ficou intacto");
  ok(await p.evaluate(() => document.querySelector("#ficha-aventura-titulo").textContent) === "Exibido Mesa",
    "mesa: depois do clique o diálogo continua na ficha de B");

  // ---- corpo na mesa: age no exibido e não troca o fichaAtual
  await p.evaluate(() => { document.querySelector('#ficha-aventura-corpo input[value="feminino"]').click(); });
  await p.waitForTimeout(1500);
  const bCorpo = await lerHeroi(tokenA, heroiB.id);
  ok(bCorpo.corpo === "feminino", "corpo: o corpo do EXIBIDO (B) mudou para feminino");
  const avisoCorpo = await avisoDe(p, "#ficha-aventura-corpo-aviso");
  ok(/corpo do boneco atualizado/i.test(avisoCorpo), `corpo: a confirmação aparece dentro da ficha ("${avisoCorpo}")`);
  ok((await fichaAtualId(p)) === heroiA.id, "corpo: o fichaAtual continua sendo o herói A (não trocou em silêncio)");

  // ---- retrato na mesa: idem. Na Ficha da main (#369) o controle é "✎ Editar foto" (envio de arquivo)
  // e, com a foto do jogador em uso, "Usar a gravura da raça" — que manda o id com sufixo de corpo
  // (raca:<raca>-feminino quando a arte só existe no outro corpo), o caso que o is_gallery_id aceita.
  await p.setInputFiles("#ficha-aventura-retrato-seletor input[type=file]", path.resolve("static/art/banners/avesso-da-costura-1-768.webp"));
  await p.waitForTimeout(2500);
  const avisoRetrato = await avisoDe(p, "#ficha-aventura-retrato-aviso");
  ok(/retrato atualizado/i.test(avisoRetrato), `retrato: a confirmação aparece dentro da ficha ("${avisoRetrato}")`);
  ok((await lerHeroi(tokenA, heroiB.id)).retratoTipo === "upload", "retrato: a foto foi para o EXIBIDO (B)");
  ok((await fichaAtualId(p)) === heroiA.id, "retrato: o fichaAtual continua sendo o herói A (não trocou em silêncio)");
  const idVolta = await p.evaluate(() => {
    const b = document.querySelector("#ficha-aventura-retrato-seletor .retrato-voltar");
    if (!b) return null;
    b.click();
    return b.dataset.galeria;
  });
  ok(idVolta !== null, `retrato: com a foto em uso, a ficha oferece voltar à gravura (${idVolta})`);
  await p.waitForTimeout(2000);
  const avisoVolta = await avisoDe(p, "#ficha-aventura-retrato-aviso");
  const bVolta = await lerHeroi(tokenA, heroiB.id);
  ok(/retrato atualizado/i.test(avisoVolta) && bVolta.retratoTipo === "galeria" && bVolta.retratoId === idVolta,
    `retrato: a volta à gravura é aceita pelo servidor ("${avisoVolta}", ${bVolta.retratoTipo} ${bVolta.retratoId})`);
  ok((await fichaAtualId(p)) === heroiA.id, "retrato: depois da volta, o fichaAtual continua sendo o herói A");
  await p.screenshot({ path: path.join(out, "nivel-mesa-depois.png") });
  ok(erros.length === 0, "mesa: nenhum erro de JavaScript" + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

// --------------------------------------- mesa: ficha de outra conta (negativo)
{
  const { ctx, p, erros } = await novaPagina(tokenA, { width: 1366, height: 768 });
  ok(await entrarNaMissao(p), "negativo: entrou na missão solo antes (o fichaAtual vira o herói A)");
  await p.evaluate(() => document.querySelector("#inicio").click());
  await p.waitForTimeout(2000);
  const aAntes = await lerHeroi(tokenA, heroiA.id);
  const cAntes = await lerHeroi(tokenC, heroiC.id);
  const fichaC = (await api("/api/personagens", null, tokenC)).find((f) => f.id === heroiC.id);
  await p.evaluate((fc) => window.rpgFichaAventura(fc, null), fichaC);
  await p.waitForTimeout(1200);
  ok(await p.evaluate(() => document.querySelector("#subir").checkVisibility()),
    "negativo: o diálogo exibe a ficha de C, com o botão de subir");
  await p.evaluate(() => document.querySelector("#subir").click());
  await p.waitForTimeout(2000);
  const aviso = await avisoDe(p, "#ficha-aventura-subir-aviso");
  ok(/não encontrada/i.test(aviso), `negativo: o motivo (404 do dono) aparece dentro da ficha ("${aviso}")`);
  const aDepois = await lerHeroi(tokenA, heroiA.id);
  const cDepois = await lerHeroi(tokenC, heroiC.id);
  ok(aDepois.forca === aAntes.forca && aDepois.pendente === aAntes.pendente,
    "negativo: o herói do fichaAtual (A) ficou intacto");
  ok(cDepois.forca === cAntes.forca && cDepois.pendente === true,
    "negativo: a ficha exibida (C, de outra conta) ficou intacta");
  await p.screenshot({ path: path.join(out, "nivel-negativo-depois.png") });
  ok(erros.length === 0, "negativo: nenhum erro de JavaScript" + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

await browser.close();
console.log(falhas === 0 ? "TUDO OK" : `${falhas} FALHA(S)`);
process.exit(falhas === 0 ? 0 : 1);
