// Ajuste 3: mudo e volume 0 do perfil silenciam a mesa, no jogo e na prévia da loja.
import { test } from "node:test";
import assert from "node:assert/strict";

let tocados = 0;
class ContextoFalso {
  constructor() { this.state = "running"; this.destination = {}; }
  createGain() { return { gain: { value: 1 }, connect() {} }; }
  decodeAudioData(_dados, ok) { ok({ duracao: 0.5 }); }
  createBufferSource() { return { connect() {}, start() { tocados += 1; } }; }
  resume() {}
}
globalThis.window = { AudioContext: ContextoFalso };
globalThis.fetch = async () => ({ ok: true, arrayBuffer: async () => new ArrayBuffer(8) });

const som = await import("../../static/mesa/som.js");
const espera = () => new Promise((r) => setTimeout(r, 10));

test("liberado: mudo e volume 0 não tocam nada; ligado toca", async () => {
  som.configurarSom({ volume: 60, mudo: false });
  som.liberarSom();
  await espera(); // sons baixados e decodificados
  som.configurarSom({ mudo: true });
  assert.equal(som.tocar("critico"), false);
  som.configurarSom({ mudo: false, volume: 0 });
  assert.equal(som.tocar("critico"), false);
  assert.equal(tocados, 0);
  som.configurarSom({ volume: 60 });
  assert.equal(som.tocar("critico"), true);
  assert.equal(tocados, 1);
});

// DOM mínimo para o botão de som de jogarPedido.
class No {
  constructor(tag) { Object.assign(this, { tagName: tag, children: [], parent: null, ouvintes: {}, dataset: {}, atributos: {}, hidden: false, textContent: "", className: "" }); this.classList = { add: (c) => { this.className += " " + c; } }; }
  addEventListener(t, fn) { (this.ouvintes[t] ||= []).push(fn); }
  removeEventListener() {}
  click() { (this.ouvintes.click || []).forEach((fn) => fn({ target: this })); }
  append(...n) { n.forEach((x) => { x.parent = this; this.children.push(x); }); }
  replaceChildren(...n) { this.children = []; this.append(...n); }
  setAttribute(n, v) { this.atributos[n] = String(v); }
  getAttribute(n) { return this.atributos[n]; }
  remove() {}
  focus() {}
  scrollIntoView() {}
  achar(c) { for (const x of this.children) { if (x.className.split(" ").includes(c)) return x; const d = x.achar(c); if (d) return d; } return null; }
}
globalThis.document = { createElement: (t) => new No(t), addEventListener() {}, removeEventListener() {} };

test("volume 0 no perfil: o botão mostra 🔇; tocar nele liga (volume 60) e salva no perfil", async () => {
  const { jogarPedido } = await import("../../static/mesa/mesa-jogo.js");
  const salvos = [];
  let botao = null;
  const abrirMesa = async (area) => {
    botao = area.parent.achar("mesa-jogo-som");
    return { modo: "falsa", lancar: async () => {}, pular() {}, fechar() {} };
  };
  const pedido = { grupos: [{ rotulo: "Atletismo", quem: "jogador", dados: [{ tipo: "d20", valor: 9 }] }], resumo: null };
  await jogarPedido(new No("div"), pedido, {
    abrirMesa, semClique: true, pausas: { passo: 0, veredito: 0, destaque: 0 },
    som: { volume: 0, mudo: false }, aoMudarSom: (m) => salvos.push(m),
  });
  assert.equal(botao.textContent, "🔇");
  botao.click();
  assert.deepEqual(salvos.at(-1), { mudo: false, volume: 60 });
  assert.equal(botao.textContent, "🔊");
  botao.click();
  assert.deepEqual(salvos.at(-1), { mudo: true });
  assert.equal(botao.textContent, "🔇");
  assert.equal(som.somAtual().mudo, true);
});
