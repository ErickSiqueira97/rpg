// Fim de missão sem palavra mágica: conferência num Chrome de verdade em 360×740, 390×844 e 1440×900.
// Com a missão do Sal no desfecho (só falta a decisão, 3 turnos sem decidir): aviso fixo acima do campo,
// chips das saídas, "Encerrar a missão agora" com confirmação, "Agir" à vista e sem rolagem horizontal.
// No fim (desktop), confirma o encerramento e confere que a missão fechou. Não roda no pytest.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite python scripts/ux/semear_desfecho.py http://127.0.0.1:8765 > /tmp/ux-desfecho.json
//   node scripts/ux/checar-desfecho.mjs /tmp/ux-desfecho.json [pasta-de-capturas]
// Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import fs from "node:fs";
const seed = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const out = process.argv[3] || "/tmp/ux-capturas"; fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const telas = [["360x740", 360, 740], ["390x844", 390, 844], ["desktop", 1440, 900]];
for (const [nome, width, height] of telas) {
  const ctx = await b.newContext({ viewport: { width, height } });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(6000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto("http://127.0.0.1:8765/"); await p.waitForTimeout(1200);
  const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]"); if (d) { await d.click(); await p.waitForTimeout(800); }
  if (await p.$("#jogo[hidden]")) { await p.evaluate((id) => abrirSaga(id), seed.saga); await p.waitForTimeout(1500); }
  const info = await p.evaluate(() => {
    const vis = (el) => { if (!el || el.hidden) return null; const r = el.getBoundingClientRect(); return r.width && r.height ? r : null; };
    const aviso = document.querySelector("#aviso-desfecho");
    const campo = document.querySelector("#texto");
    const agir = document.querySelector("#acao button[type=submit]");
    const chips = [...document.querySelectorAll("#atalhos .atalho-desfecho")].filter((c) => vis(c));
    const encerrar = document.querySelector("#atalhos .atalho-encerrar");
    const ra = vis(aviso), rc = vis(campo), rg = vis(agir);
    return {
      aviso: ra ? aviso.textContent : "", avisoAcima: Boolean(ra && rc && ra.bottom <= rc.top + 1),
      chips: chips.map((c) => c.textContent), chipsDentro: chips.every((c) => { const r = c.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; }),
      chipAltura: Math.min(...chips.map((c) => c.getBoundingClientRect().height)),
      encerrar: Boolean(vis(encerrar)), agirVisivel: Boolean(rg && rg.bottom <= innerHeight && rg.top >= 0),
      overflow: document.documentElement.scrollWidth > innerWidth + 1,
    };
  });
  ok(info.aviso.startsWith("Falta uma decisão para encerrar a missão."), `${nome}: aviso fixo ("${info.aviso}")`);
  ok(info.avisoAcima, `${nome}: aviso acima do campo`);
  ok(info.chips.length === 4, `${nome}: 4 saídas como chips (${info.chips.length})`);
  ok(info.chipsDentro && info.chipAltura >= 44, `${nome}: chips dentro da tela e com 44 px de toque (${info.chipAltura})`);
  ok(info.encerrar, `${nome}: botão "Encerrar a missão agora" no 3º turno`);
  ok(info.agirVisivel, `${nome}: "Agir" à vista sem rolar`);
  ok(!info.overflow, `${nome}: sem rolagem horizontal`);
  await p.screenshot({ path: `${out}/desfecho-${nome}.png` });
  // Confirmação: "Continuar jogando" não fecha nada.
  await p.click("#atalhos .atalho-encerrar");
  await p.waitForSelector("dialog.confirmar[open]");
  ok(await p.textContent("#confirmar-titulo") === "Encerrar a missão agora?", `${nome}: confirmação abre`);
  await p.screenshot({ path: `${out}/desfecho-confirmar-${nome}.png` });
  if (nome !== "desktop") {
    await p.click('dialog.confirmar [data-resposta="nao"]'); await p.waitForTimeout(300);
    ok(!(await p.$("dialog.confirmar[open]")) && Boolean(await p.$("#atalhos .atalho-encerrar")), `${nome}: "Continuar jogando" não encerra`);
  } else {
    await p.click('dialog.confirmar [data-resposta="sim"]'); await p.waitForTimeout(2500);
    const fim = await p.evaluate(() => ({
      status: (window.mundoAtual || {}).objetivoStatus || (typeof mundoAtual !== "undefined" ? mundoAtual.objetivoStatus : ""),
      aviso: !document.querySelector("#aviso-desfecho").hidden,
      texto: document.querySelector("#log") ? document.querySelector("#log").textContent : document.body.textContent,
    }));
    ok(fim.status === "concluida", `${nome}: missão concluída depois de confirmar (${fim.status})`);
    ok(!fim.aviso, `${nome}: o aviso some com a missão fechada`);
    ok(fim.texto.includes("a história deste contrato termina aqui"), `${nome}: narração do encerramento no log`);
    await p.screenshot({ path: `${out}/desfecho-encerrada-${nome}.png` });
    for (const w of [360, 412]) {
      await p.setViewportSize({ width: w, height: w === 360 ? 640 : 892 });
      await p.locator("#fim-voltar").scrollIntoViewIfNeeded();
      const dados = await p.evaluate(() => {
        const valores = [...document.querySelectorAll("#fim-recompensa .rec-valor")];
        const voltar = document.querySelector("#fim-voltar");
        return { colunas: valores.map((e) => Math.round(e.getBoundingClientRect().right)),
          largura: voltar.offsetWidth / document.querySelector("#fim-missao").clientWidth,
          dicas: document.querySelector("#dicas-primeiro-turno").checkVisibility() };
      });
      ok(dados.colunas.length >= 2 && new Set(dados.colunas).size === 1, w + ": valores alinhados");
      ok(!dados.dicas && dados.largura > 0.85, w + ": volta à cidade livre e larga " + dados.largura);
      await p.evaluate(() => abrirMapaMissao());
      const quadro = p.locator(".mp-tela-cheia[open] .mp-quadro");
      await quadro.waitFor();
      await p.waitForTimeout(450);
      const mapa = await quadro.boundingBox();
      const dialogo = await p.locator(".mp-tela-cheia[open]").boundingBox();
      ok(Math.abs(mapa.height / mapa.width - 0.7) < 0.02 && dialogo.height < mapa.height + 240,
        w + ": mapa do Sal em quadro sem faixas vazias " + JSON.stringify([mapa, dialogo]));
      await p.keyboard.press("Escape");
    }
  }
  ok(!erros.length, `${nome}: sem erro de página ${erros.join(" | ")}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
