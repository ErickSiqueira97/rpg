// Captura as telas reais do jogo (servidor LOCAL com a demonstração semeada) em alta resolução.
// Uso: node capturar-telas.mjs http://127.0.0.1:8010
// Saída: public/telas/*.png (1200 px de largura, celular com densidade 3×).

import fs from "node:fs";
import path from "node:path";
import puppeteer from "puppeteer-core";

const BASE = process.argv[2] || "http://127.0.0.1:8010";
// Opcional: só algumas telas (ex.: node capturar-telas.mjs URL duelo,saga). Sem lista, captura todas.
const SO = (process.argv[3] || "").split(",").filter(Boolean);
const quer = (nome) => !SO.length || SO.includes(nome);
const DEMO = JSON.parse(fs.readFileSync(new URL("./demo.json", import.meta.url), "utf8"));
const SAIDA = path.resolve("public/telas");
fs.mkdirSync(SAIDA, { recursive: true });

function chrome() {
  const raiz = path.resolve("node_modules/.remotion/chrome-headless-shell");
  const achar = (dir) => {
    for (const nome of fs.readdirSync(dir)) {
      const p = path.join(dir, nome);
      if (fs.statSync(p).isDirectory()) {
        const r = achar(p);
        if (r) return r;
      } else if (nome === "chrome-headless-shell.exe") return p;
    }
    return null;
  };
  return achar(raiz);
}

const espera = (ms) => new Promise((r) => setTimeout(r, ms));

const navegador = await puppeteer.launch({
  executablePath: chrome(),
  headless: true,
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
});
const pagina = await navegador.newPage();
await pagina.setViewport({ width: 400, height: 866, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
await pagina.emulateMediaFeatures([{ name: "prefers-color-scheme", value: "dark" }]);

async function entrar(usuario) {
  await pagina.goto(BASE + "/", { waitUntil: "networkidle0" });
  await pagina.evaluate(async (u, s) => {
    const r = await fetch("/api/entrar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usuario: u, senha: s }) });
    const t = (await r.json()).token;
    localStorage.clear();
    localStorage.setItem("token", t);
  }, usuario, DEMO.senha);
  await pagina.reload({ waitUntil: "networkidle0" });
  await espera(1200);
}

async function clicarTexto(texto, escopo = "body") {
  const ok = await pagina.evaluate((t, e) => {
    const alvo = [...document.querySelectorAll(`${e} button, ${e} a`)].find(
      (b) => b.offsetParent && b.textContent.trim().replace(/\s+/g, " ").startsWith(t),
    );
    if (alvo) alvo.click();
    return !!alvo;
  }, texto, escopo);
  if (!ok) throw new Error("não achei o botão: " + texto);
  await espera(1200);
}

// Esconde a barra de aviso de licença no rodapé e o cabeçalho repetido, para o quadro ficar limpo.
async function limpar() {
  await pagina.evaluate(() => {
    document.querySelectorAll("body > footer").forEach((f) => (f.style.display = "none"));
    // Sem contorno de foco nas fotos.
    if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur();
  });
}

async function fotoDoElemento(nome, seletor, { padding = 0 } = {}) {
  await limpar();
  const el = await pagina.$(seletor);
  if (!el) throw new Error("sem elemento " + seletor);
  await el.scrollIntoView();
  await espera(400);
  const caixa = await el.boundingBox();
  await pagina.screenshot({
    path: path.join(SAIDA, nome + ".png"),
    clip: { x: caixa.x - padding, y: caixa.y - padding, width: caixa.width + padding * 2, height: caixa.height + padding * 2 },
    captureBeyondViewport: true,
  });
  console.log("ok", nome);
}

async function fotoDaTela(nome) {
  await limpar();
  await pagina.screenshot({ path: path.join(SAIDA, nome + ".png") });
  console.log("ok", nome);
}

if (SO.length === 0) {
// ------------------------------------------------------------------ Kael
await entrar("kael");
await pagina.evaluate(() => window.scrollTo(0, 0));
await fotoDaTela("lobby");

await clicarTexto("Saga");
await fotoDoElemento("saga", "#saga-campanha");
await clicarTexto("Abrir mapa");
await espera(1500);
await fotoDaTela("saga-mapa");
await entrar("kael");

await clicarTexto("Duelos");
await fotoDoElemento("ranqueada", "#ranqueada");

await clicarTexto("Campanha");
await clicarTexto("Sua ação", "#grupo");
await espera(800);
await fotoDoElemento("grupo-mesa", "#grupo-mesa");

// História: continuar a aventura e fotografar a cena com a rolagem.
await entrar("kael");
await clicarTexto("Continuar");
await espera(1500);
await pagina.evaluate(() => {
  const log = document.querySelector("#log");
  if (log) log.scrollTop = 0;
  window.scrollTo(0, 0);
});
await fotoDoElemento("historia", "#jogo");

// Um turno de verdade: a mesa aparece, o jogador clica, o dado rola, o resumo aparece.
await pagina.evaluate(() => {
  document.querySelector("#texto").value = "Empurro a porta do farol e subo a escada em espiral.";
  document.querySelector("#acao").requestSubmit();
});
await pagina.waitForSelector(".mesa-jogo .mesa-jogo-lancar:not([hidden])", { timeout: 30000 });
await espera(1200);
await fotoDoElemento("mesa-espera", ".mesa-jogo", { padding: 12 });
await pagina.click(".mesa-jogo .mesa-jogo-lancar");
await espera(650);
await fotoDoElemento("mesa-rolando", ".mesa-jogo", { padding: 12 });
await pagina.waitForSelector(".mesa-jogo.mesa-jogo-fim", { timeout: 30000 });
await espera(900);
await fotoDoElemento("mesa-resultado", ".mesa-jogo", { padding: 12 });

}

// Duelo ranqueado aberto.
await entrar("kael");
await clicarTexto("Duelos");
await clicarTexto("Jogar", "#duelos");
await espera(1500);
// Ao abrir, a rolagem do oponente rola sozinha: espera terminar e o resumo aparecer.
await pagina.waitForSelector("#duelo .mesa-jogo.mesa-jogo-fim", { timeout: 40000 }).catch(() => {});
await espera(1500);
await fotoDoElemento("duelo", "#duelo");

await navegador.close();
console.log("telas em", SAIDA);
