// Teste de layout sem conta. Usa as abas e os diálogos reais e uma amostra do filtro da Loja.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright");
const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined });
try {
  const p = await browser.newPage({ reducedMotion: "reduce" });
  await p.goto(process.env.BASE || "http://127.0.0.1:8765");
  await p.evaluate(async () => {
    document.querySelector("#auth").hidden = true;
    document.querySelector("#lobby").hidden = false;
    const filtro = document.createElement("div");
    filtro.className = "loja-runas";
    filtro.innerHTML = '<label class="loja-minha-classe"><input type="checkbox"> Só o que minha classe usa</label>';
    document.querySelector("#lobby").prepend(filtro);
    await document.fonts.ready;
  });
  for (const width of [320, 360, 412, 641, 768, 1024, 1366]) {
    await p.setViewportSize({ width, height: 780 });
    await p.keyboard.press("Tab");
    const erros = await p.evaluate(() => {
      const problemas = [];
      const rotulos = [...document.querySelectorAll(".lobby-aba-rotulo")];
      if (rotulos.length !== 7) problemas.push("faltam abas");
      let fim = 0;
      for (const el of rotulos) {
        const r = el.getBoundingClientRect();
        if (r.width < 2 || el.scrollWidth > el.clientWidth + 1 || r.left < fim - 0.5 || r.right > innerWidth + 1) problemas.push([el.textContent,r.left,r.right,r.top,fim,el.scrollWidth,el.clientWidth]);
        fim = r.right;
      }
      const filtro = document.querySelector(".loja-minha-classe");
      filtro.querySelector("input").focus();
      if (filtro.offsetHeight < 44 || getComputedStyle(filtro).outlineStyle === "none") problemas.push("filtro");
      for (const id of ["retomar-dialog", "feedback-dialog", "jogar-aviso-deck"]) {
        const d = document.getElementById(id);
        d.showModal();
        const fechar = d.querySelector(".fechar-x");
        fechar.focus();
        const r = fechar.getBoundingClientRect();
        const texto = document.createRange();
        texto.selectNodeContents(d.querySelector("h2"));
        if (r.width < 44 || r.height < 44 || getComputedStyle(fechar).outlineStyle === "none" ||
            [...texto.getClientRects()].some(t => t.right > r.left && t.top < r.bottom && t.bottom > r.top)) problemas.push(id);
        d.close();
      }
      return problemas;
    });
    console.log(width, erros);
    assert.deepEqual(erros, []);
  }
} finally { await browser.close(); }
