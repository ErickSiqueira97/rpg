// Painel do d20 no jogo: foco, teclado (Enter lança, Esc não cancela), destaque do botão
// enquanto o teste espera e "Pular animação" salvo como preferência.
import { test } from "node:test";
import assert from "node:assert/strict";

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

const { jogarPedido } = await import("../../static/mesa/mesa-jogo.js");

const pedido = {
  grupos: [{ rotulo: "Atletismo", quem: "jogador", dados: [{ tipo: "d20", valor: 14 }] }],
  resumo: null,
};
function mesaFalsa() {
  const registro = { pulou: 0 };
  const abrirMesa = async () => ({
    modo: "falsa",
    lancar: async () => {},
    pular: () => { registro.pulou += 1; },
    fechar: () => {},
  });
  return { registro, abrirMesa };
}
const tick = () => new Promise((r) => setImmediate(r));

test("teste pendente: o botão ganha destaque e foco, e Enter no painel lança", async () => {
  const host = new No("div");
  const { abrirMesa } = mesaFalsa();
  const esperas = [];
  const fim = jogarPedido(host, pedido, { abrirMesa, aoEsperar: (e) => esperas.push(e) });
  await tick();
  const caixa = host.achar("mesa-jogo");
  const lancar = host.achar("mesa-jogo-lancar");
  assert.equal(caixa.tabIndex, -1, "o painel pode receber foco");
  assert.equal(lancar.hidden, false);
  assert.equal(lancar.dataset.pendente, "true", "pulso dourado enquanto espera");
  assert.equal(document.activeElement, lancar, "o foco vai para o Lançar o d20");
  assert.equal(host.achar("mesa-jogo-dica").hidden, false);
  assert.ok(lancar.getAttribute("aria-describedby"));
  assert.deepEqual(esperas, [true]);

  // Esc não cancela: o lance continua esperando.
  const esc = lancar.dispatch("keydown", { key: "Escape" });
  assert.equal(esc.defaultPrevented, true);
  assert.equal(esc.propagationStopped, true);
  await tick();
  assert.equal(lancar.hidden, false);
  assert.equal(lancar.dataset.pendente, "true");

  // Enter com o foco no painel lança o d20.
  caixa.dispatch("keydown", { key: "Enter" });
  await fim;
  assert.equal(lancar.dataset.pendente, undefined);
  assert.deepEqual(esperas, [true, false, false]);
});

test("Pular animação liga e desliga e avisa para salvar no perfil", async () => {
  const host = new No("div");
  const { abrirMesa, registro } = mesaFalsa();
  const salvos = [];
  const fim = jogarPedido(host, pedido, { abrirMesa, aoMudarPular: (v) => salvos.push(v) });
  await tick();
  const pular = host.achar("mesa-jogo-pular");
  assert.equal(pular.getAttribute("aria-pressed"), "false");
  pular.click();
  assert.equal(pular.getAttribute("aria-pressed"), "true");
  assert.equal(registro.pulou, 1);
  pular.click();
  assert.equal(pular.getAttribute("aria-pressed"), "false");
  assert.deepEqual(salvos, [true, false]);
  host.achar("mesa-jogo-lancar").click();
  await fim;
});

test("com a preferência salva, a mesa já começa pulando a animação", async () => {
  const host = new No("div");
  const { abrirMesa, registro } = mesaFalsa();
  await jogarPedido(host, pedido, { abrirMesa, pularAnimacao: true });
  assert.ok(registro.pulou >= 1);
  assert.equal(host.achar("mesa-jogo-pular"), null, "controles saem quando a mesa termina");
});

test("o cartão do ataque do jogador termina com 'Seu ataque', não com o ataque do inimigo que veio depois", async () => {
  const host = new No("div");
  const { abrirMesa } = mesaFalsa();
  const combate = {
    grupos: [
      { rotulo: "Seu ataque", quem: "jogador", dados: [{ tipo: "d20", valor: 15 }] },
      { rotulo: "Seu dano", quem: "jogador", dados: [{ tipo: "d8", valor: 5 }] },
      { rotulo: "Ataque de Bandido", quem: "inimigo", dados: [{ tipo: "d20", valor: 9 }] },
      { rotulo: "Dano de Bandido", quem: "inimigo", dados: [{ tipo: "d6", valor: 1 }], conta: "D6 1 + modificador 2 = 3 contundente" },
    ],
    resumo: null,
  };
  const fim = jogarPedido(host, combate, { abrirMesa, pularAnimacao: true });
  await fim;
  const caixa = host.achar("mesa-jogo");
  assert.equal(host.achar("mesa-jogo-titulo").textContent, "Seu ataque");
  const itens = host.achar("mesa-jogo-lista").children.map((c) => c.textContent);
  assert.ok(itens.includes("Dano de Bandido: D6 1 + modificador 2 = 3 contundente"));
  assert.ok(caixa);
});

test("iniciativa: cada lado rola sozinho, o veredito aparece e a mesa limpa antes do d20 do ataque", async () => {
  const host = new No("div");
  const passos = [];
  const abrirMesa = async () => ({
    modo: "falsa",
    lancar: async (pedidos) => { passos.push(["lancar", pedidos.map((p) => `${p.tipo}:${p.valor}:${p.lado}`)]); },
    limpar: () => passos.push(["limpar"]),
    pular: () => {},
    fechar: () => {},
  });
  const memoria = new Map();
  const armazem = { getItem: (k) => memoria.get(k) ?? null, setItem: (k, v) => memoria.set(k, v) };
  const combate = {
    grupos: [
      { rotulo: "Sua iniciativa", quem: "iniciativa", lado: "jogador", dados: [{ tipo: "d20", valor: 16 }] },
      { rotulo: "Iniciativa de Guardião", quem: "iniciativa", lado: "inimigo", dados: [{ tipo: "d20", valor: 17 }] },
      { rotulo: "Seu ataque", quem: "jogador", lado: "jogador", dados: [{ tipo: "d20", valor: 12 }] },
    ],
    resumo: null,
    iniciativa: { veredito: "Empate em 17 com Guardião: no empate, você começa.", explicacao: "Iniciativa decide quem age primeiro.", abriu: false },
  };
  const fim = jogarPedido(host, combate, { abrirMesa, armazem, pausaVeredito: 0 });
  for (let i = 0; i < 10 && !passos.some((p) => p[0] === "limpar"); i += 1) await new Promise((r) => setTimeout(r, 5));
  // Os dois dados da iniciativa rolaram separados, cada um com a sua cor, e a mesa limpou.
  assert.deepEqual(passos, [
    ["lancar", ["d20:16:jogador"]],
    ["lancar", ["d20:17:inimigo"]],
    ["limpar"],
  ]);
  assert.equal(host.achar("mesa-jogo-veredito").textContent, "Empate em 17 com Guardião: no empate, você começa.");
  assert.equal(host.achar("mesa-jogo-explica").textContent, "Iniciativa decide quem age primeiro.");
  // Só então pede o d20 do ataque.
  assert.equal(host.achar("mesa-jogo-lancar").hidden, false);
  host.achar("mesa-jogo-lancar").click();
  await fim;
  assert.deepEqual(passos.at(-1), ["lancar", ["d20:12:jogador"]]);
  assert.equal(memoria.get("rpg.iniciativaExplicada"), "1");
});

test("a explicação da iniciativa some depois das primeiras lutas", async () => {
  const { deveExplicarIniciativa, LUTAS_COM_EXPLICACAO } = await import("../../static/mesa/mesa-jogo.js");
  const memoria = new Map([["rpg.iniciativaExplicada", String(LUTAS_COM_EXPLICACAO)]]);
  assert.equal(deveExplicarIniciativa({ getItem: (k) => memoria.get(k) ?? null }), false);
  assert.equal(deveExplicarIniciativa({ getItem: () => null }), true);
});
