// Retrato enviado pelo jogador (bug de 20/12/2026): a foto da câmera passava de 2 MB, era recusada no
// aparelho e o aviso ficava atrás da ficha modal. Agora o aparelho reduz a foto antes de enviar, o seletor
// mostra a imagem do jogador em uso e a foto fica ancorada no topo do arco, sem distorcer.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const MB = 1024 * 1024;

function retrato() {
  const { window, document } = montarTela(require, ["../../static/arte.js", "../../static/retrato.js"]);
  return { R: window.rpgRetrato, document };
}

test("foto pequena em PNG/JPG/WEBP vai como está; grande ou fora do formato é reduzida", () => {
  const { R } = retrato();
  assert.equal(R.precisaReduzir({ type: "image/jpeg", size: 300 * 1024 }), false);
  assert.equal(R.precisaReduzir({ type: "image/png", size: 2 * MB }), false);
  assert.equal(R.precisaReduzir({ type: "image/webp", size: 10 }), false);
  assert.equal(R.precisaReduzir({ type: "image/jpeg", size: 2 * MB + 1 }), true); // câmera do celular
  assert.equal(R.precisaReduzir({ type: "image/heic", size: 900 * 1024 }), true);
  assert.equal(R.precisaReduzir({ type: "", size: 10 }), true);
});

test("a redução mantém a proporção e nunca aumenta a imagem", () => {
  const { R } = retrato();
  assert.deepEqual(R.medidaReduzida(3024, 4032, 1280), { largura: 960, altura: 1280 });
  assert.deepEqual(R.medidaReduzida(4032, 3024, 1280), { largura: 1280, altura: 960 });
  assert.deepEqual(R.medidaReduzida(600, 800, 1280), { largura: 600, altura: 800 });
});

test("arquivo pequeno no formato certo não passa pelo canvas", async () => {
  const { R } = retrato();
  const arquivo = { type: "image/png", size: 1000 };
  assert.equal(await R.prepararEnvio(arquivo), arquivo);
});

const CTX = { nome: "Lia", racaId: "", corpo: "" };
const nomes = (alvo) => alvo.querySelectorAll(".retrato-opcao-nome").map((n) => n.textContent);
const pressionados = (alvo) => alvo.querySelectorAll(".retrato-opcao").map((b) => b.getAttribute("aria-pressed"));

test("sem imagem do jogador, o seletor tem só o padrão marcado e o convite de envio", () => {
  const { R, document } = retrato();
  const alvo = document.createElement("div");
  R.montarSeletor(alvo, CTX, null, () => {});
  assert.deepEqual(nomes(alvo), ["Estudo (padrão)"]);
  assert.deepEqual(pressionados(alvo), ["true"]);
  assert.match(alvo.textContent, /Enviar a imagem do seu herói/);
});

test("com a imagem do jogador salva, o seletor mostra 'Sua imagem (em uso)' marcada", () => {
  const { R, document } = retrato();
  const alvo = document.createElement("div");
  R.montarSeletor(alvo, CTX, { tipo: "upload", url: "/api/retratos/abc.jpg" }, () => {});
  assert.deepEqual(nomes(alvo), ["Estudo (padrão)", "Sua imagem (em uso)"]);
  assert.deepEqual(pressionados(alvo), ["false", "true"]);
  assert.match(alvo.textContent, /Trocar a imagem do seu herói/);
  const img = alvo.querySelectorAll("image").find((i) => i.getAttribute("href") === "/api/retratos/abc.jpg");
  assert.ok(img, "a miniatura usa a imagem salva");
});

test("a foto do jogador preenche o arco sem distorcer e ancorada no topo, como a gravura", () => {
  const { R, document } = retrato();
  const alvo = document.createElement("figure");
  R.mostrar(alvo, { tipo: "upload", url: "/api/retratos/abc.jpg" }, CTX);
  const img = alvo.querySelectorAll("image").find((i) => i.getAttribute("href") === "/api/retratos/abc.jpg");
  assert.ok(img);
  assert.equal(img.getAttribute("preserveAspectRatio"), "xMidYMin slice");
  assert.deepEqual(["x", "y", "width", "height"].map((a) => Number(img.getAttribute(a))), [30, 60, 240, 340]);
});
