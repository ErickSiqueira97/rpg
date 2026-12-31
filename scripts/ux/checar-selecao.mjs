// Cartão 208. Rodar na raiz com node scripts/ux/checar-selecao.mjs.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright");
const navegador = await chromium.launch({ executablePath: process.env.CHROME });
try {
  const pagina = await navegador.newPage({ isMobile: true, hasTouch: true });
  await pagina.setContent(`<p>História</p><input value="Nome"><textarea>Chat</textarea>
    <div contenteditable>Nota</div><span contenteditable="false">Legenda</span>`);
  await pagina.addStyleTag({ path: "static/styles.css" });
  for (const [alvo, esperado] of [["p", "none"], ["span", "none"], ["input", "text"], ["textarea", "text"], ["div", "text"]]) {
    assert.equal(await pagina.locator(alvo).evaluate(el => getComputedStyle(el).userSelect), esperado, alvo);
  }
  for (const alvo of ["input", "textarea"]) {
    assert.equal(await pagina.locator(alvo).evaluate(el => {
      el.select();
      return el.selectionEnd - el.selectionStart;
    }), 4, alvo);
  }
} finally {
  await navegador.close();
}
