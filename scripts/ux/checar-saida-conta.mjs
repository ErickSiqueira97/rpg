// Cartão 151. Rodar contra um servidor local de teste com BASE e CHROME.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";

const baseURL = process.env.BASE || "http://127.0.0.1:8765";
const browser = await chromium.launch({ executablePath: process.env.CHROME });
try {
  const conta = { usuario: "quati" + Date.now(), senha: "teste-local-151", termo: true };
  for (const [width, height] of [[740, 360], [360, 640], [412, 892]]) {
    const p = await browser.newPage({ baseURL, viewport: { width, height }, isMobile: true, hasTouch: true });
    const res = await p.request.post(width === 740 ? "/api/cadastro" : "/api/entrar", { data: conta });
    assert.ok(res.ok());
    await p.addInitScript(() => localStorage.setItem("sessao", "1"));
    await p.goto("/");
    await p.tap("#menu-conta > summary");
    await p.waitForSelector("#sair");
    const sair = await p.locator("#sair").boundingBox();
    assert.ok(sair.y >= 0 && sair.y + sair.height <= height, "Sair fora da tela em " + width);
    const fim = p.waitForResponse(r => r.url().endsWith("/api/sair"));
    await p.tap("#sair");
    assert.ok((await fim).ok());
    await p.waitForSelector("#auth-form");
    assert.equal((await p.request.get("/api/eu")).status(), 401);
    await p.close();
  }
} finally {
  await browser.close();
}
