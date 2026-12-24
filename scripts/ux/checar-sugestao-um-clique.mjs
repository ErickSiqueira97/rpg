// Sugestão de ação com um clique: tocar numa sugestão envia a ação na hora, sem passar pela caixa
// "O que você faz?", tanto na missão solo (#atalhos) quanto na mesa em grupo (#grupo-atalhos).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   node scripts/ux/checar-sugestao-um-clique.mjs
// Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import { execFileSync } from "node:child_process";
import path from "node:path";

const repo = process.env.REPO || path.resolve(path.dirname(new URL(import.meta.url).pathname), "..", "..");
const semear = (nome) => JSON.parse(execFileSync("python3", [path.join(repo, "scripts/ux/semear.py"), "http://127.0.0.1:8765", nome],
  { env: { ...process.env, DATABASE_PATH: process.env.DATABASE_PATH || "/tmp/rpg-ux/rpg.sqlite" } }).toString());

const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

try {
  const seed = semear("ux1c" + String(Date.now()).slice(-7));
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage();
  p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  const pedidosTurno = [];
  p.on("request", (req) => {
    if (req.method() === "POST" && /\/api\/sagas\/[^/]+\/turnos$/.test(req.url())) {
      try { pedidosTurno.push(JSON.parse(req.postData() || "{}")); } catch { pedidosTurno.push({}); }
    }
  });

  await p.goto("http://127.0.0.1:8765/");
  await p.waitForTimeout(1200);
  const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]");
  if (d) { await d.click(); await p.waitForTimeout(800); }
  if (await p.$("#jogo[hidden]")) { await p.evaluate((id) => abrirSaga(id), seed.saga); await p.waitForTimeout(1500); }
  const dica = await p.$("#dicas-primeiro-turno-ok");
  if (dica && await dica.isVisible()) await dica.click();

  // Rascunho digitado na caixa não deve ser sobrescrito nem apagado pela sugestão.
  await p.fill("#texto", "Rascunho livre");
  // Auditoria de UX (A13): a ideia genérica "Observar a cena" saiu; no farol semeado a escolha consequente já está
  // aberta, e o chip dela ("Socorrer o guarda") é uma sugestão de um toque como as outras.
  ok(await p.locator("#atalhos .atalho", { hasText: "Observar a cena" }).count() === 0, "sem a ideia genérica 'Observar a cena'");
  const chip = p.locator("#atalhos .atalho", { hasText: "Socorrer o guarda" });
  ok(await chip.count() === 1 && await chip.isVisible(), "sugestão 'Socorrer o guarda' visível");

  // Clique duplo rápido: só um turno sai.
  await chip.evaluate((el) => { el.click(); el.click(); });
  await p.waitForFunction(() => document.querySelector("#log").textContent.includes("socorro o guarda"), { timeout: 10000 });
  ok(pedidosTurno.length === 1, `um clique enviou exatamente 1 turno (recebido: ${pedidosTurno.length})`);
  ok(pedidosTurno[0] && /socorro o guarda preso/.test(String(pedidosTurno[0].texto || "")), "payload enviado é o texto da sugestão");
  ok((await p.inputValue("#texto")) === "Rascunho livre", "caixa 'O que você faz?' não foi alterada pela sugestão");
  ok(!erros.length, `sem erro de página ${erros.join(" | ")}`);
  await ctx.close();
} finally {
  await b.close();
}
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
