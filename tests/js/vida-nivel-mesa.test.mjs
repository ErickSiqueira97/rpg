// QA do Erick (23/12 16:05) sobre o #470: o "Rolar o dN" da subida de nível só girava o ícone SVG e sorteava números
// no cliente. Agora a rolagem é a MESA DE DADOS do jogo (static/mesa/mesa-jogo.js, abrirLanceAvulso, em cima da mesma
// abrirMesa da missão), com o ritmo do perfil, e a mesa encena a face que o servidor mandou.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { criarDocumento, Elemento } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const raiz = new URL("../../static/", import.meta.url);
const ler = (nome) => readFileSync(new URL(nome, raiz), "utf-8");

globalThis.document = criarDocumento();
Elemento.prototype.scrollIntoView ??= function () {};
const { abrirLanceAvulso } = await import("../../static/mesa/mesa-jogo.js");

// Mesa falsa no lugar de abrirMesa: registra o que pediram e deixa o teste decidir quando o dado assenta.
function mesaFalsa() {
  const vista = { opcoes: null, lances: [], pulos: 0, fechada: false, assentar: null };
  const abrirMesa = async (area, opcoes) => {
    vista.area = area;
    vista.opcoes = opcoes;
    return {
      modo: "3d",
      lancar: (pedidos) => { vista.lances.push(pedidos); return new Promise((r) => { vista.assentar = r; }); },
      pular: () => { vista.pulos += 1; if (vista.assentar) vista.assentar(); },
      fechar: () => { vista.fechada = true; },
    };
  };
  return { vista, abrirMesa };
}

test("abrirLanceAvulso: a mesma mesa, com o ritmo e o visual do perfil, encena o valor recebido", async () => {
  const { vista, abrirMesa } = mesaFalsa();
  const area = document.createElement("div");
  const lance = await abrirLanceAvulso(area, { abrirMesa, ritmo: "rapido", tabuleiro: "taverna", aparencia: "obsidiana" });
  assert.equal(lance.modo, "3d");
  assert.equal(vista.area, area);
  assert.equal(vista.opcoes.ritmo, "rapido");
  assert.equal(vista.opcoes.tabuleiro, "taverna");
  assert.equal(vista.opcoes.aparencia, "obsidiana");
  const lancou = lance.lancar("d8", "6");
  assert.deepEqual(vista.lances, [[{ tipo: "d8", valor: 6 }]]); // o número do servidor, sem sorteio
  vista.assentar();
  await lancou;
  lance.fechar();
  assert.ok(vista.fechada);
  // Ritmo desconhecido vira Normal, como na cena do turno.
  const outra = mesaFalsa();
  await abrirLanceAvulso(area, { abrirMesa: outra.abrirMesa, ritmo: "turbo" });
  assert.equal(outra.vista.opcoes.ritmo, "normal");
});

test("abrirLanceAvulso: Pular assenta o dado na hora", async () => {
  const { vista, abrirMesa } = mesaFalsa();
  const lance = await abrirLanceAvulso(document.createElement("div"), { abrirMesa });
  const lancou = lance.lancar("d12", 9);
  lance.pular();
  await lancou;
  assert.equal(vista.pulos, 1);
});

// ------------------------------------------------------------------ o momento da vida (static/vida-nivel.js)

function carregarMomento() {
  const doc = criarDocumento();
  doc.head = new Elemento(doc, "head");
  doc.querySelector = (sel) => doc.head.querySelector(sel) || doc.body.querySelector(sel);
  globalThis.document = doc;
  globalThis.window = { document: doc };
  Elemento.prototype.showModal = function () { this.open = true; };
  // O momento usa botao.onclick (propriedade): o DOM mínimo só conhece addEventListener.
  Elemento.prototype.click = function () { if (this.disabled) return; this.dispatch("click"); if (this.onclick) this.onclick({ type: "click", target: this }); };
  Elemento.prototype.close = function () { if (!this.open) return; this.open = false; this.dispatch("close"); };
  const arquivo = require.resolve("../../static/vida-nivel.js");
  delete require.cache[arquivo];
  require(arquivo);
  return { doc, vida: globalThis.window.rpgVidaNivel };
}

const FICHA = { id: "h1", ficha: { dado: 10, vidaPendente: [2] } };
const RESPOSTA = {
  rolagem: { nivel: 2, dado: 10, face: 7, vigor: 2, robustez: 0, ganho: 9, vidaMaxAntes: 12, vidaMax: 21, restantes: [] },
  personagem: { id: "h1", ficha: { dado: 10 } },
  missoes: [],
};
const esperarMicro = () => new Promise((r) => setTimeout(r, 0));

test("vida-nivel: imagem do dado → rolar → a mesa encena a face do servidor → o número assenta", async () => {
  const { doc, vida } = carregarMomento();
  const { vista, abrirMesa } = mesaFalsa();
  const pedidos = [];
  const api = async (url, init) => { pedidos.push([url, init.method]); return RESPOSTA; };
  const carregarMesa = async () => ({ abrirLanceAvulso: (area, visual) => abrirLanceAvulso(area, { ...visual, abrirMesa }) });
  const fim = vida.abrir(FICHA, { api, carregarMesa, visual: () => ({ ritmo: "rapido", tabuleiro: "conves" }) });
  const dialogo = doc.body.querySelector("dialog.vida-nivel");
  const palco = dialogo.querySelector(".vida-nivel-palco");
  const botao = dialogo.querySelector(".vida-nivel-rolar");
  // Antes de rolar: a imagem do dado e nada de mesa.
  assert.equal(palco.dataset.estado, "parado");
  assert.equal(dialogo.querySelector(".vida-dado-valor").textContent, "d10");
  assert.equal(botao.textContent, "Rolar o d10");
  assert.equal(dialogo.querySelector(".vida-nivel-mesa"), null);

  botao.click();
  await esperarMicro();
  assert.deepEqual(pedidos, [["/api/personagens/h1/vida-nivel", "POST"]]);
  // Rolando: a mesa do jogo no palco, com o ritmo do perfil, encenando o 7 que o servidor mandou.
  assert.equal(palco.dataset.estado, "mesa");
  assert.ok(palco.querySelector(".mesa-dados"), "a mesa entra no palco");
  assert.equal(vista.opcoes.ritmo, "rapido");
  assert.equal(vista.opcoes.tabuleiro, "conves");
  assert.deepEqual(vista.lances, [[{ tipo: "d10", valor: 7 }]]);
  assert.equal(dialogo.querySelector(".vida-nivel-conta").textContent, "", "o número só aparece quando o dado assenta");
  assert.equal(botao.textContent, "Pular");
  assert.equal(botao.disabled, false, "nunca trava: dá para pular");

  vista.assentar();
  await esperarMicro();
  await esperarMicro();
  assert.equal(palco.dataset.estado, "assentou");
  assert.equal(dialogo.querySelector(".vida-nivel-face").textContent, "7");
  assert.match(dialogo.querySelector(".vida-nivel-conta").textContent, /^Tirou 7 no d10 · Vigor \+2 = \+9 PV$/);
  assert.equal(dialogo.querySelector(".vida-nivel-pv").textContent, "PV máximo 12 → 21");
  assert.ok(palco.querySelector(".mesa-dados"), "o dado fica parado na mesa");
  assert.equal(botao.textContent, "Continuar");

  botao.click();
  assert.deepEqual(await fim, { rolou: true });
  assert.ok(vista.fechada, "fechar o momento libera a mesa (GPU)");
  assert.equal(palco.querySelector(".mesa-dados"), null);
});

test("vida-nivel: o Pular do momento assenta o dado da mesa", async () => {
  const { doc, vida } = carregarMomento();
  const { vista, abrirMesa } = mesaFalsa();
  const carregarMesa = async () => ({ abrirLanceAvulso: (area, visual) => abrirLanceAvulso(area, { ...visual, abrirMesa }) });
  vida.abrir(FICHA, { api: async () => RESPOSTA, carregarMesa });
  const botao = doc.body.querySelector(".vida-nivel-rolar");
  botao.click();
  await esperarMicro();
  botao.click(); // Pular
  await esperarMicro();
  await esperarMicro();
  assert.equal(vista.pulos >= 1, true);
  assert.equal(doc.body.querySelector(".vida-nivel-palco").dataset.estado, "assentou");
});

test("vida-nivel: sem a mesa (módulo não baixou), o número do servidor aparece direto", async () => {
  const { doc, vida } = carregarMomento();
  vida.abrir(FICHA, { api: async () => RESPOSTA, carregarMesa: async () => { throw new Error("rede"); } });
  const console0 = console.warn;
  console.warn = () => {};
  try {
    doc.body.querySelector(".vida-nivel-rolar").click();
    await esperarMicro();
    await esperarMicro();
  } finally {
    console.warn = console0;
  }
  const palco = doc.body.querySelector(".vida-nivel-palco");
  assert.equal(palco.dataset.estado, "caiu");
  assert.equal(palco.querySelector(".mesa-dados"), null);
  assert.equal(doc.body.querySelector(".vida-dado-valor").textContent, "7");
  assert.match(doc.body.querySelector(".vida-nivel-conta").textContent, /^Tirou 7 no d10/);
});

test("uma animação de dado só: o momento usa a mesa do jogo, não sorteia e não pesa a primeira tela", () => {
  const js = ler("vida-nivel.js");
  assert.ok(!/Math\.random/.test(js), "o cliente não sorteia número nenhum");
  assert.ok(!/@keyframes vida-dado-rolar/.test(ler("vida-nivel.css")), "o giro do ícone saiu");
  // A mesma URL do módulo que a missão, a mesa em grupo e o duelo importam (um módulo só no navegador).
  assert.ok(js.includes('"/static/mesa/mesa-jogo.js?v=23"') && js.includes("abrirLanceAvulso"));
  for (const nome of ["app.js", "grupo.js", "duelo-tela.js"]) assert.ok(ler(nome).includes("/static/mesa/mesa-jogo.js?v=23"), nome);
  // A mesa entra por import() tardio no módulo de vida, também tardio; o app.js não a importa no começo.
  assert.ok(!/^import /m.test(ler("app.js")));
  assert.ok(!ler("index.html").includes("vida-nivel"), "o módulo de vida não está na primeira tela");
  // O ritmo do perfil chega ao momento (solo e mesa em grupo passam pelo mesmo momentoDaVida).
  assert.ok(ler("app.js").includes("aoRolar: aplicarVidaRolada, visual: visualDaMesa"));
});

// Nota 91 (cartão 362): o modal dizia "PV agora 10 → 18" com a barra do herói em 13 → 21. A missão encerrada vem do
// servidor de cheio a cheio (a barra dela mostra a vida cheia) e não conta como missão em andamento.
async function rolarCom(missoes, sagaId) {
  const { doc, vida } = carregarMomento();
  const resposta = { ...RESPOSTA, rolagem: { ...RESPOSTA.rolagem, ganho: 8, vidaMaxAntes: 13, vidaMax: 21 }, missoes };
  vida.abrir(FICHA, { api: async () => resposta, sagaId, carregarMesa: async () => { throw new Error("sem mesa"); } });
  const console0 = console.warn;
  console.warn = () => {};
  try {
    doc.body.querySelector(".vida-nivel-rolar").click();
    await esperarMicro();
    await esperarMicro();
  } finally {
    console.warn = console0;
  }
  return doc.body.querySelector(".vida-nivel-pv").textContent;
}

test("vida-nivel (Nota 91): o PV agora é o número da barra, também na missão que acabou de encerrar", async () => {
  const encerrada = { sagaId: "s1", vidaAntes: 13, vida: 21, vidaMax: 21, encerrada: true };
  assert.equal(await rolarCom([encerrada], "s1"), "PV máximo 13 → 21 · PV agora 13 → 21");
  // Fora da missão: só missões encerradas mudaram, então nada de "missões em andamento".
  assert.equal(await rolarCom([encerrada], ""), "PV máximo 13 → 21");
  const andamento = { sagaId: "s2", vidaAntes: 5, vida: 13, vidaMax: 21 };
  assert.equal(await rolarCom([encerrada, andamento], ""),
    "PV máximo 13 → 21 · O PV atual das suas missões em andamento subiu junto.");
  assert.equal(await rolarCom([andamento], "s2"), "PV máximo 13 → 21 · PV agora 5 → 13");
});
