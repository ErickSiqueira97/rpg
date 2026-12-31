// Cartão 132. A posição depende da temporada, por isso montamos o cartão do líder com dados fixos.
import { createRequire } from "node:module";
import assert from "node:assert/strict";
const { chromium } = createRequire(import.meta.url)("playwright");
const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined });
try {
  const p = await browser.newPage();
  await p.goto(process.env.BASE || "http://127.0.0.1:8765");
  await p.addStyleTag({ url: "/static/rankings.css" });
  await p.evaluate(async () => {
    const { minhaPosicao } = await import("/static/rankings.js");
    const lobby = document.querySelector("#lobby");
    lobby.hidden = false;
    lobby.replaceChildren(minhaPosicao({
      liga: { liga: "recruta", posicaoNome: "Recruta III", escudos: 3, maxEscudos: 3, totalTemporada: 123 },
      posicoes: { liga: { posicao: 1 } },
    }));
  });
  for (const width of [320, 360, 412, 768, 1366]) {
    await p.setViewportSize({ width, height: 800 });
    const cabe = await p.locator(".rk-duelo-topo").evaluate((faixa) => {
      const limite = faixa.closest(".rk-minha").getBoundingClientRect();
      const r = faixa.getBoundingClientRect();
      return r.width > 0 && r.left >= limite.left - 1 && r.right <= limite.right + 1 &&
        faixa.scrollWidth <= faixa.clientWidth + 1;
    });
    assert.ok(cabe, "Faixa do líder fora da posição em " + width);
    console.log("OK", width);
  }
} finally { await browser.close(); }
