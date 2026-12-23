// Pergaminho de uso único (22/12/2026), jogado de verdade no celular (390×844): comprar na Loja, abrir a missão com um
// inimigo, tocar em "Ler" na mochila, enviar e conferir: a técnica que o herói não conhece resolve, o item some, os PE
// e a Árvore não mudam, e a segunda leitura é recusada. Servidor local em modo falso, banco temporário:
//   DATABASE_PATH=/tmp/perg.sqlite RPG_LLM_FAKE=1 RPG_DEBUG=1 PORT=8766 CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=/tmp/perg.sqlite BASE=http://127.0.0.1:8766 node scripts/ux/checar-pergaminho.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8766";
const out = process.argv[2] || "/tmp/telas-pergaminho";
const NOME = "Relâmpago Acorrentado";
const ITEM = "Pergaminho: " + NOME;
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK    " : "FALHA ") + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", accept: "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}
// O que a tela não dá a um herói novo (Runas e um inimigo em campo) entra direto no banco temporário.
const PY = `
import json, os, sqlite3, sys, time
sys.path[:0] = [".", "tests"]
from app.db import Store
from conftest import em_combate
alvo, tipo = sys.argv[2], sys.argv[1]
if tipo == "runas":
    s = Store(os.environ["DATABASE_PATH"])
    s.wallet_apply("personagem", alvo, "runas", 600, reason="teste", source_type="teste", key="prova-" + alvo, now=int(time.time()))
    s.close()
else:
    db = sqlite3.connect(os.environ["DATABASE_PATH"], timeout=20)
    w = json.loads(db.execute("SELECT world_json FROM sagas WHERE id = ?", (alvo,)).fetchone()[0])
    w["inimigos"] = [{"id": "lobo", "nome": "Lobo", "vida": 60, "vidaMax": 60, "ca": 5, "ativo": True, "zona": "perto"}]
    db.execute("UPDATE sagas SET world_json = ? WHERE id = ?", (json.dumps(em_combate(w)), alvo))
    db.commit()
`;
const semear = (tipo, id) => execFileSync("python", ["-c", PY, tipo, id], { stdio: "inherit" });

const { token } = await api("/api/cadastro", { usuario: "perg" + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
semear("runas", ficha.id);
const arvoreAntes = await api(`/api/personagens/${ficha.id}/arvore`, null, token);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, reducedMotion: "reduce" });
await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
const p = await ctx.newPage(); p.setDefaultTimeout(8000);
const erros = []; p.on("pageerror", (e) => erros.push(e.message));
const foto = (n) => p.screenshot({ path: `${out}/${n}.png` });
const tocar = (sel, texto) => p.evaluate(([s, t]) => {
  const alvo = [...document.querySelectorAll(s)].find((e) => e.checkVisibility() && (!t || e.textContent.includes(t) || (e.getAttribute("aria-label") || "").includes(t)));
  if (alvo) alvo.click();
  return Boolean(alvo);
}, [sel, texto || ""]);

const abrirMochila = async () => {
  await tocar("button", "Entendi");
  await p.evaluate(() => window.rpgFolhaJogo.abrir("tab-inventario")); await p.waitForTimeout(500);
};

await p.goto(BASE + "/"); await p.waitForTimeout(1500);
await p.evaluate(() => document.querySelector("#abrir-loja")?.click()); await p.waitForTimeout(900);
await tocar("#loja-tab-pergaminhos"); await p.waitForTimeout(500);
await p.fill("#loja-dialog input[type=search]", "Relâmpago"); await p.waitForTimeout(500);
ok(await tocar("#loja-dialog button, #loja-dialog [role=button]", NOME), "Loja: o pergaminho está na vitrine"); await p.waitForTimeout(500);
const loja = await p.evaluate(() => document.querySelector("#loja-dialog").innerText);
ok(/uso único em missão/i.test(loja) && !/estudar revela|aprende a t/i.test(loja), "Loja: diz uso único em missão e não promete ensinar");
await foto("1-loja");
ok(await tocar("#loja-dialog button", "Comprar"), "Loja: botão Comprar"); await p.waitForTimeout(500);
await p.evaluate(() => { const c = [...document.querySelectorAll("dialog[open]:not(#loja-dialog) button")].find((e) => e.textContent.includes("Comprar")); if (c) c.click(); }); await p.waitForTimeout(900);
const cidade = await api(`/api/personagens/${ficha.id}/cidade`, null, token);
ok(JSON.stringify(cidade.detalhamento?.inventario?.mochila || "").includes(ITEM), "Compra: o pergaminho está na mochila");

const saga = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "farol-de-vespera" }, token);
const url = `/api/sagas/${saga.id}/turnos`;
const abertura = await api(url, { abertura: true }, token);
semear("lobo", saga.id);
const pe = abertura.mundo.pe;
await p.goto(BASE + "/"); await p.waitForTimeout(1200);
await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click()); await p.waitForTimeout(600);
await p.evaluate(() => document.querySelector("#aventuras-vista-andamento").click()); await p.waitForTimeout(900);
await tocar("#aventuras-painel button", "Continuar"); await p.waitForTimeout(700);
await p.evaluate(() => document.querySelector("#retomar-dialog[open] [data-retomar=continuar]")?.click()); await p.waitForTimeout(1500);
await abrirMochila();
ok(await tocar("#inventario-missao .inv-celula", NOME), "Missão: o pergaminho aparece na mochila"); await p.waitForTimeout(500);
await foto("2-mochila-ler");
ok(await tocar("#inventario-missao button", "Ler Pergaminho"), "Missão: o botão Ler aparece"); await p.waitForTimeout(500);
const texto = await p.evaluate(() => document.querySelector("#texto").value);
ok(texto === `Leio o ${ITEM} contra o Lobo.`, `Missão: Ler escreve a ação ("${texto}")`);
await foto("3-acao-escrita");
await p.evaluate(() => document.querySelector("#texto").form.requestSubmit()); await p.waitForTimeout(2500);
await foto("4a-dado");
for (let i = 0; i < 12 && !(await p.evaluate((n) => document.body.innerText.includes(n + " lido"), NOME)); i++) { await tocar("button", "Pular"); await p.waitForTimeout(1000); }
await p.waitForTimeout(1500);
await foto("4-resultado");
const tela = await p.evaluate(() => document.body.innerText);
ok(tela.includes(`${NOME} lido`), "Turno: a narração avisa que o pergaminho foi lido e sumiu");
const depois = (await api(`/api/sagas/${saga.id}`, null, token)).mundo || {};
const lobo = (depois.inimigos || [])[0] || {};
ok(!(depois.inventario || []).includes(ITEM), "Turno: o pergaminho saiu da mochila");
ok(depois.pe === pe, `Turno: PE igual (${pe} → ${depois.pe})`);
console.log(`      Lobo: ${lobo.vida}/${lobo.vidaMax} PV`);
await abrirMochila();
ok(!(await p.evaluate((n) => document.querySelector("#inventario-missao").innerText.includes(n), NOME)), "Tela: a mochila não mostra mais o pergaminho");
await foto("5-mochila-sem-o-item");
const outra = JSON.stringify(await api(url, { texto: `Leio o ${ITEM} contra o Lobo.` }, token));
ok(outra.includes("não está na sua mochila"), "Segunda leitura: recusada");
const arvoreDepois = await api(`/api/personagens/${ficha.id}/arvore`, null, token);
ok(JSON.stringify({ ...arvoreAntes, runas: 0 }) === JSON.stringify({ ...arvoreDepois, runas: 0 }), `Árvore igual; Runas ${arvoreAntes.runas} → ${arvoreDepois.runas}`);
ok(!erros.length, "Sem erro de JavaScript" + (erros.length ? ": " + erros.join(" | ") : ""));
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
