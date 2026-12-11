// Item 6 dos ajustes gerais: o que as Etapas 2 a 4 da mesa (PR #19 e #20) prometeram e ainda não
// tinha teste. A lista completa, com o que já era coberto, está em docs/historico/RELATORIO-AJUSTES.md.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, statSync } from "node:fs";

// DOM mínimo para jogarPedido (a mesa 3D é trocada por uma falsa via opcoes.abrirMesa).
class No {
  constructor(tag) {
    this.tagName = tag;
    this.children = [];
    this.parent = null;
    this.ouvintes = {};
    this.dataset = {};
    this.atributos = {};
    this.hidden = false;
    this.disabled = false;
    this.textContent = "";
    this.className = "";
    this.id = "";
    this.classList = { add: (c) => { this.className += " " + c; } };
  }
  addEventListener(tipo, fn, opcoes) { (this.ouvintes[tipo] ||= []).push({ fn, once: opcoes && opcoes.once }); }
  dispatch(tipo, extra = {}) {
    const evento = {
      type: tipo, target: this, defaultPrevented: false, propagationStopped: false,
      preventDefault() { this.defaultPrevented = true; }, stopPropagation() { this.propagationStopped = true; }, ...extra,
    };
    let alvo = this;
    while (alvo && !evento.propagationStopped) {
      const lista = alvo.ouvintes[tipo] || [];
      alvo.ouvintes[tipo] = lista.filter((o) => !o.once);
      lista.forEach((o) => o.fn(evento));
      alvo = alvo.parent;
    }
    return evento;
  }
  click() { if (!this.disabled) this.dispatch("click"); }
  append(...nos) { nos.forEach((n) => { n.parent = this; this.children.push(n); }); }
  replaceChildren(...nos) { this.children = []; this.append(...nos); }
  setAttribute(n, v) { this.atributos[n] = String(v); }
  getAttribute(n) { return this.atributos[n]; }
  remove() { if (this.parent) this.parent.children = this.parent.children.filter((c) => c !== this); }
  focus() { globalThis.document.activeElement = this; }
  scrollIntoView() {}
  achar(classe) {
    for (const c of this.children) {
      if (c.className.split(" ").includes(classe)) return c;
      const dentro = c.achar(classe);
      if (dentro) return dentro;
    }
    return null;
  }
}
globalThis.document = { createElement: (tag) => new No(tag), activeElement: null };


const { jogarPedido, PAUSA_DO_IMPACTO, VIBRACAO_CRITICO, RITMOS } = await import("../../static/mesa/mesa-jogo.js");
const { NIVEIS, COR_FALHA, ZOOM_DESKTOP } = await import("../../static/mesa/render3d.js");
const { APARENCIAS } = await import("../../static/mesa/temas.js");
const { PESO_EXTRA_KB } = await import("../../static/mesa/colecao.js");

const ler = (p) => readFileSync(new URL("../../" + p, import.meta.url), "utf-8");

test("qualidade Leve é o caminho do aparelho fraco: pixel 1, sem antialias, low-power, sem sombra nem reflexo", () => {
  const b = NIVEIS.baixa;
  assert.equal(b.pixel, 1);
  assert.equal(b.antialias, false);
  assert.equal(b.sombra, 0);
  assert.equal(b.reflexo, false);
  assert.equal(b.estudio, false);
  assert.equal(b.vidro, false);
  assert.equal(b.faiscas, 0);
  assert.match(ler("static/mesa/render3d.js"), /powerPreference: baixa \? "low-power"/);
});

test("qualidade Média (celular): estúdio gerado, 20 faíscas, sombra leve 512, pixel até 1,5 e cristal sem transmissão", () => {
  const m = NIVEIS.media;
  assert.ok(m.pixel <= 1.5 && m.pixel > NIVEIS.baixa.pixel);
  assert.equal(m.faiscas, 20);
  assert.equal(m.sombra, 512);
  assert.equal(m.sombraSuave, false);
  assert.equal(m.reflexo, true);
  assert.equal(m.estudio, false); // o JPG de estúdio só na alta
  assert.equal(m.vidro, false);
  assert.ok(NIVEIS.alta.estudio && NIVEIS.alta.vidro && NIVEIS.alta.faiscas > m.faiscas);
});

test("RoomEnvironment vendorizado é o da r170 e importa o núcleo 0.170 por caminho relativo", () => {
  const addon = ler("static/vendor/three-r170-addons/RoomEnvironment.js");
  assert.match(addon, /r170/);
  assert.match(addon, /from '\.\.\/three-0\.170\.0\.module\.min\.js'/);
  assert.ok(!/HDRLoader|RGBELoader|WebGPU/.test(ler("static/mesa/render3d.js")), "sem loader de HDR nem WebGPU");
});

test("Obsidiana continua escura e brilhante na Leve: reflexo mínimo em canvas, rugosidade 0,12", () => {
  const ob = APARENCIAS.obsidiana || Object.values(APARENCIAS).find((a) => a.brilhoSemAmbiente);
  assert.ok(ob && ob.brilhoSemAmbiente, "a obsidiana pede o reflexo mínimo");
  assert.equal(ob.brilhoSemAmbiente.rugosidade, 0.12);
  assert.match(ler("static/mesa/render3d.js"), /!this\.nivel\.reflexo && ap\.brilhoSemAmbiente/);
});

test("falha crítica é sóbria: vermelho-escuro, pausa menor que a do crítico e sem vibrar", async () => {
  assert.equal(COR_FALHA, "#7a1c1c");
  assert.ok(PAUSA_DO_IMPACTO.falha < PAUSA_DO_IMPACTO.critico);
  assert.deepEqual(VIBRACAO_CRITICO, [40, 30, 80]);
  const vibrou = [];
  Object.defineProperty(globalThis, "navigator", { value: { vibrate: (p) => vibrou.push(p) }, configurable: true });
  for (const natural of [20, 1, 14]) {
    vibrou.length = 0;
    const abrirMesa = async () => ({ modo: "falsa", lancar: async () => {}, pular: () => {}, fechar: () => {} });
    const p = {
      grupos: [{ rotulo: "Ataque", quem: "jogador", dados: [{ tipo: "d20", valor: natural }] }],
      resumo: { natural, dados: [natural], total: natural + 3, cd: 13, alvo: "CA", resultado: natural >= 10 ? "sucesso" : "falha", critico: natural === 20 },
    };
    await jogarPedido(new No("div"), p, { abrirMesa, semClique: true, ritmo: "rapido", pausas: { passo: 0, veredito: 0, destaque: 0 } });
    assert.deepEqual(vibrou, natural === 20 ? [VIBRACAO_CRITICO] : [], `natural ${natural}`);
  }
});

test("crítico só no d20 do jogador: o 20 do inimigo não vira momento de tela", async () => {
  let momento = "nada";
  const abrirMesa = async () => ({ modo: "falsa", lancar: async (_d, o) => { if (o && o.momento) momento = o.momento; }, pular: () => {}, fechar: () => {} });
  const p = {
    grupos: [{ rotulo: "Ataque de Goblin", quem: "inimigo", dados: [{ tipo: "d20", valor: 20 }] }],
    resumo: null,
  };
  await jogarPedido(new No("div"), p, { abrirMesa, semClique: true, pausas: { passo: 0, veredito: 0, destaque: 0 } });
  assert.equal(momento, "nada");
});

test("Rápido corta as pausas do Normal (nenhum número muda)", () => {
  for (const k of ["passo", "veredito", "destaque"]) assert.ok(RITMOS.rapido[k] < RITMOS.normal[k], k);
});

test("Taverna é feltro verde com tecido (15 KB) e o Convés é madeira clara, diferente da Taverna", () => {
  const css = ler("static/mesa/mesa.css");
  const regra = (id) => css.slice(css.indexOf(`[data-textura][data-tabuleiro="${id}"]`)).split("}")[0];
  assert.match(regra("taverna"), /tecido-512\.jpg/);
  assert.match(regra("taverna"), /#4a7d43|#30582b/);
  assert.match(regra("conves"), /madeira-512\.jpg/);
  assert.ok(!/madeira/.test(regra("taverna")));
  assert.equal(PESO_EXTRA_KB.tabuleiro.taverna, Math.round(statSync(new URL("../../static/mesa/recursos/texturas/tecido-512.jpg", import.meta.url)).size / 1024));
});

test("desktop: dados maiores sem afastar a câmera mais que 1,15×", () => {
  assert.ok(ZOOM_DESKTOP > 1 && ZOOM_DESKTOP <= 1.15);
});
