// Servidor local com banco temporário, RPG_DEBUG=1 e RPG_LLM_FAKE=1. Cria uma conta sem seleção salva.
import { createRequire } from "node:module";
import assert from "node:assert/strict";
const { chromium } = createRequire(import.meta.url)("playwright");
const base = process.env.BASE || "http://127.0.0.1:8765";
const navegador = await chromium.launch({ executablePath: process.env.CHROME || undefined });
try {
  const p = await navegador.newPage({ viewport: { width: 360, height: 740 }, reducedMotion: "reduce" });
  p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  const { token } = await (await p.request.post(base + "/api/cadastro", {
    data: { usuario: "qa" + Date.now(), senha: "senha-de-teste-123", termo: true },
  })).json();
  assert.ok(token);
  const ficha = await (await p.request.post(base + "/api/personagens", {
    headers: { authorization: "Bearer " + token },
    data: { nome: "Neve", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "anda",
      atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) },
  })).json();
  assert.ok(ficha.id);
  await p.addInitScript((t) => {
    localStorage.setItem("token", t);
    localStorage.setItem("lobbyTela", "herois");
  }, token);
  await p.goto(base);
  await p.waitForSelector("#lista-casa");
  await p.evaluate(() => document.fonts.ready);
  for (const width of [320, 360, 375, 412, 640, 768, 1366]) {
    await p.setViewportSize({ width, height: 740 });
    const caixas = await p.evaluate(() => [...document.querySelectorAll(".lobby-abas .lobby-aba-rotulo")].map((el) => {
      const r = el.getBoundingClientRect();
      return { inicio: r.left, fim: r.right, altura: r.height, cortado: el.scrollWidth > el.clientWidth + 1 };
    }));
    assert.equal(caixas.length, 7);
    caixas.forEach((r, i) => {
      assert.ok(!r.cortado && r.altura > 1 && r.inicio >= 0 && r.fim <= width, JSON.stringify(r));
      if (i) assert.ok(r.inicio - caixas[i - 1].fim >= 2, JSON.stringify(caixas));
    });
    console.log("402 OK", width);
  }
  await p.setViewportSize({ width: 360, height: 740 });
  await p.click("#lista-casa");
  await p.waitForSelector("#casa-dialog[open]");
  assert.match(await p.textContent("#casa-dialog"), /Neve/);
  await p.keyboard.press("Escape");
  console.log("426 OK");
  await p.click("#tela-tab-duelos");
  await p.click("#duelo-modo-treino");
  await p.click('#treino-tipo + .chips-escolha [data-valor="tanque"]');
  for (const nivel of [5, 11, 17]) {
    await p.click('#treino-nivel + .chips-escolha [data-valor="' + nivel + '"]');
    assert.equal(await p.textContent("#treino-log"), "");
    const resposta = p.waitForResponse((r) => r.url().endsWith("/api/arena"));
    await p.click("#arena");
    assert.equal((await (await resposta).json()).nivelOponente, nivel);
    await p.waitForFunction((n) => document.querySelector("#treino-log").textContent.startsWith("Tanque · nível " + n + "\n"), nivel);
    console.log("416 OK", nivel);
  }
  // Entregar uma leitura de saldo antiga por último, como numa rede móvel.
  const saldos = await p.evaluate(async () => {
    const original = api;
    const fila = [];
    const id = cidadePersonagemId;
    const dados = cidadeData;
    try {
      api = (url, ...args) => url.endsWith("/cidade") || url.startsWith("/api/topo") || url === "/api/mesa/cosmeticos"
        ? new Promise((resolver) => fila.push(resolver)) : original(url, ...args);
      const antiga = buscarCidade(id);
      const nova = buscarCidade(id);
      fila[1]({ ...dados, runas: 51 });
      await nova;
      fila[0]({ ...dados, runas: 10 });
      await antiga;
      const aposLeitura = cidadeData.runas;
      const topo = atualizarTopo();
      aplicarMudancaCidade(id, { ...dados, runas: 37 });
      fila[2]({ personagemId: id, runas: 51 });
      await topo;
      const moedas = carregarHudDiamantes();
      window.rpgHudDiamantes(11);
      fila[3]({ diamantes: 4 });
      await moedas;
      const outraFicha = aplicarMudancaCidade("outro-heroi", { runas: 0 });
      return [aposLeitura, cidadeData.runas, document.querySelector("#hud-diamantes").dataset.valor, outraFicha];
    } finally {
      api = original;
    }
  });
  assert.deepEqual(saldos, [51, 37, "11", false]);
  console.log("427 OK");
  assert.deepEqual(erros, []);
} finally {
  await navegador.close();
}
