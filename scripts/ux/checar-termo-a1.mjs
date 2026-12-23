// Fase 0 (Plano Master, 19/12) — hotfix A1, de ponta a ponta no navegador.
// Playtest de 19/12: depois do deploy do #287 (versão nova do termo), quem estava com o jogo aberto via
// "Aceite o termo de conduta para jogar." em 3 lugares, sem botão; só recarregar revelava o modal.
// Aqui: uma conta sem o aceite entra na mesa com a sessão "velha" (o /api/eu ainda diz que está tudo
// aceito, como na aba aberta antes do deploy), age, vê o modal na hora, adia, acha o botão de aceite no
// aviso, aceita e a MESMA ação segue — sem recarregar a página.
// Uso: NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-termo-a1.mjs /tmp/telas-ci/termo
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/termo";
fs.mkdirSync(out, { recursive: true });

// Espera pela condição, não pelo relógio (fase checadores-espera): prazo generoso que só pesa quando algo está errado;
// estourado, o roteiro segue e a asserção de sempre decide.
const PRAZO = 45000;
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
const montado = () => document.querySelector("#lobby")?.hidden === false;

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return { status: r.status, ...JSON.parse(texto) }; } catch { return { status: r.status }; }
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  // Conta sem o aceite (como a conta antiga depois da versão nova do termo), com herói e missão.
  const { token } = await api("/api/cadastro", { usuario: "a1" + w + Date.now().toString(36), senha: "senha-de-teste-123" });
  const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
  const recusa = await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
  ok(recusa.status === 403 && recusa.codigo === "termo", `${tag} servidor: sem o aceite, o turno é recusado com o código "termo"`);

  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  // Com a missão salva no aparelho, a entrada pousa no saguão; a missão é aberta logo depois, de forma explícita.
  await ctx.addInitScript(([t, s]) => { localStorage.setItem("token", t); localStorage.setItem("sagaId", s); localStorage.setItem("mesaQualidade", "2d"); }, [token, saga.id]);
  // A aba aberta antes do deploy: o jogo acha que o termo já foi aceito (nada de modal no login).
  await ctx.route("**/api/eu", async (rota) => {
    if (rota.request().method() !== "GET") return rota.continue();
    const resposta = await rota.fetch();
    const corpo = await resposta.json();
    if (corpo.termo) corpo.termo.pendente = false;
    await rota.fulfill({ response: resposta, json: corpo });
  });
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  let recarregou = 0;
  // Sem esperar o "load" (todas as artes); pronto é o jogo montado (o lobby à mostra).
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: PRAZO }); await esperar(p, montado);
  p.on("framenavigated", (f) => { if (f === p.mainFrame()) recarregou++; });
  ok(!(await p.locator("dialog.termo[open]").count()), `${tag} entrada: sessão "velha" não vê o modal no login`);
  const pousou = await p.locator("#lobby").waitFor({ timeout: PRAZO }).then(() => true, () => false);
  ok(pousou && await p.locator("#jogo").isHidden(), `${tag} entrada: com missão salva, pousa no saguão`);
  await p.evaluate((id) => abrirSaga(id), saga.id);
  await esperar(p, () => document.querySelector("#jogo")?.checkVisibility()
    && Boolean(document.querySelector("#comecar:not([hidden])") || document.querySelector("#acao button[type=submit]")));
  await p.waitForTimeout(800);  // a mesa assenta (dicas do primeiro turno) antes do clique, como antes
  await p.evaluate(() => document.querySelector("#dicas-primeiro-turno-ok")?.click());

  // 1) Primeira ação: o modal aparece na hora, sem recarregar.
  await p.evaluate(() => (document.querySelector("#comecar:not([hidden])") || document.querySelector("#acao button[type=submit]")).click());
  const apareceu = await p.locator("dialog.termo[open]").waitFor({ timeout: PRAZO }).then(() => true, () => false);
  ok(apareceu, `${tag} 1ª ação: o modal do termo abre na hora`);
  await p.screenshot({ path: `${out}/modal-${tag}.png` });

  // 2) "Agora não": o aviso de bloqueio tem o botão que abre o termo (nenhum beco sem saída).
  await p.locator("dialog.termo[open] button", { hasText: "Agora não" }).click();
  await p.waitForTimeout(400);
  const botoes = await p.evaluate(() => [...document.querySelectorAll("button")]
    .filter((e) => e.checkVisibility() && /Ler e aceitar o termo/.test(e.textContent)).map((e) => e.closest("[id]")?.id || e.className));
  ok(botoes.length === 1 && botoes[0] === "acao-aviso", `${tag} aviso de bloqueio da ação com o botão "Ler e aceitar o termo" (${botoes.join(", ")})`);
  const textoSemBotao = await p.evaluate(() => [...document.querySelectorAll("#jogo *")].filter((e) => e.checkVisibility()
    && e.children.length === 0 && /Aceite o termo de conduta/.test(e.textContent)).length);
  ok(textoSemBotao <= 1, `${tag} o aviso aparece uma vez na mesa (${textoSemBotao})`);
  await p.screenshot({ path: `${out}/aviso-${tag}.png` });

  // 3) O botão do aviso abre o termo; aceitar destrava a mesma ação.
  await p.locator("#acao-aviso button.acao-tentar").click();
  await p.locator("dialog.termo[open]").waitFor({ timeout: PRAZO });
  await p.locator("dialog.termo[open] button", { hasText: "Li e aceito" }).click();
  const narrou = await p.waitForFunction(() => document.querySelector("#log .prosa, #log .narrador"), null, { timeout: PRAZO }).then(() => true, () => false);
  ok(narrou, `${tag} depois do aceite, a ação segue e o narrador responde`);
  ok(!(await p.locator("#termo-aviso").count()), `${tag} o aviso fixo sai depois do aceite`);
  const eu = await api("/api/eu", null, token);
  ok(eu.termo && eu.termo.pendente === false, `${tag} o aceite ficou gravado no servidor`);
  ok(recarregou === 0, `${tag} nada disso recarregou a página`);
  ok(!erros.length, `${tag} sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await p.screenshot({ path: `${out}/jogando-${tag}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
