// Painel do d20 no jogo: foco, teclado (Enter lança, Esc não cancela), destaque do botão
// enquanto o teste espera, ritmo Normal/Rápido salvo como preferência e "Pular" da rolagem.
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

test("Ritmo Normal/Rápido troca no painel e avisa para salvar no perfil", async () => {
  const host = new No("div");
  const { abrirMesa } = mesaFalsa();
  const salvos = [];
  const fim = jogarPedido(host, pedido, { abrirMesa, aoMudarRitmo: (v) => salvos.push(v) });
  await tick();
  const [normal, rapido] = host.achar("mesa-jogo-ritmo").children.filter((c) => c.dataset.ritmo);
  assert.equal(normal.getAttribute("aria-pressed"), "true");
  assert.equal(rapido.getAttribute("aria-pressed"), "false");
  rapido.click();
  assert.equal(rapido.getAttribute("aria-pressed"), "true");
  assert.equal(normal.getAttribute("aria-pressed"), "false");
  normal.click();
  normal.click(); // o mesmo ritmo de novo não salva outra vez
  assert.deepEqual(salvos, ["rapido", "normal"]);
  host.achar("mesa-jogo-lancar").click();
  await fim;
});

test("Pular está sempre à vista, lança o d20 pendente e encerra a animação desta rolagem", async () => {
  const host = new No("div");
  const { abrirMesa, registro } = mesaFalsa();
  const salvos = [];
  const fim = jogarPedido(host, pedido, { abrirMesa, aoMudarRitmo: (v) => salvos.push(v) });
  await tick();
  const pular = host.achar("mesa-jogo-pular");
  assert.equal(pular.hidden, false);
  assert.equal(pular.textContent, "Pular");
  pular.click();
  await fim;
  assert.ok(registro.pulou >= 1);
  assert.deepEqual(salvos, [], "Pular não muda a preferência do perfil");
});

test("no ritmo Rápido o d20 rola sozinho; a opção antiga pularAnimacao vale como Rápido", async () => {
  for (const opcoes of [{ ritmo: "rapido" }, { pularAnimacao: true }]) {
    const host = new No("div");
    const { abrirMesa } = mesaFalsa();
    await jogarPedido(host, pedido, { abrirMesa, ...opcoes, pausas: { passo: 0, veredito: 0, destaque: 0 } });
    assert.equal(host.achar("mesa-jogo-pular"), null, "controles saem quando a mesa termina");
    assert.equal(host.achar("mesa-jogo").dataset.ritmo, "rapido");
  }
});

test("faixa do passo: rótulo, conta e valor final; inimigo com o mesmo placar; cartão em ordem", async () => {
  const host = new No("div");
  const faixas = [];
  const destaques = [];
  const abrirMesa = async (area) => ({
    modo: "falsa",
    lancar: async () => {
      const f = host.achar("mesa-faixa");
      const linhas = f.children.filter((c) => c.className === "mesa-faixa-linha").map((c) => c.textContent);
      faixas.push([f.achar("mesa-faixa-passo").textContent, f.achar("mesa-faixa-rotulo").textContent, linhas[0]]);
    },
    pular: () => {},
    limpar: () => {},
    fechar: () => {},
  });
  const espiar = setInterval(() => {
    const d = host.achar("mesa-destaque");
    if (d && !destaques.includes(d)) destaques.push(d);
  }, 1);
  const combate = {
    grupos: [
      { rotulo: "Sua iniciativa", quem: "iniciativa", lado: "jogador", acao: "a0", dados: [{ tipo: "d20", valor: 15 }], iniciativaConta: { mod: 3, total: 18, atributo: "Agilidade" } },
      { rotulo: "Iniciativa de Goblin", quem: "iniciativa", lado: "inimigo", acao: "a1", dados: [{ tipo: "d20", valor: 9 }], iniciativaConta: { mod: 0, total: 9 } },
      { rotulo: "Seu ataque", quem: "jogador", lado: "jogador", acao: "a2", dados: [{ tipo: "d20", valor: 14 }] },
      { rotulo: "Seu dano", quem: "jogador", acao: "a2", dados: [{ tipo: "d8", valor: 6 }] },
      { rotulo: "Ataque de Goblin", quem: "inimigo", lado: "inimigo", acao: "a3", dados: [{ tipo: "d20", valor: 9 }], ataque: { usado: 9, mod: 3, total: 12, ca: 14, resultado: "erro" } },
      { rotulo: "Ataque de Lobo", quem: "inimigo", lado: "inimigo", acao: "a4", dados: [{ tipo: "d20", valor: 20 }], ataque: { usado: 20, mod: 2, total: 22, ca: 14, resultado: "critico" } },
      { rotulo: "Dano de Lobo", quem: "inimigo", lado: "inimigo", acao: "a4", dados: [{ tipo: "d6", valor: 3 }, { tipo: "d6", valor: 2 }], danoConta: { mod: 2, bruto: 7, final: 7 }, pv: { antes: 14, depois: 7 } },
    ],
    iniciativa: { veredito: "Você começa.", explicacao: "" },
    resumo: {
      tipo: "ataque", dados: [14], modo: "normal", natural: 14, total: 19, cd: 15, alvo: "CA", resultado: "sucesso", critico: false, dano: 9,
      modificadores: [{ rotulo: "Força", valor: 3 }, { rotulo: "Proficiência", valor: 2 }],
    },
  };
  await jogarPedido(host, combate, { abrirMesa, ritmo: "rapido", pausas: { passo: 5, veredito: 0, destaque: 5 } });
  clearInterval(espiar);
  assert.deepEqual(faixas, [
    ["Passo 1 de 7", "Sua iniciativa", "d20 + 3 (Agilidade)"],
    ["Passo 2 de 7", "Iniciativa de Goblin", "d20 + 0"],
    ["Passo 4 de 7", "Seu ataque", "d20 + 5 contra a defesa 15"],
    ["Passo 5 de 7", "Seu dano", "1d8"],
    ["Passo 6 de 7", "Ataque de Goblin", "d20 + 3"],
    ["Passo 7 de 7", "Ataque de Lobo", "d20 + 2"],
  ]);
  // Destaque central também nos ataques do inimigo, com o selo do crítico marcado como dele.
  const lobo = destaques.find((d) => d.dataset.lado === "inimigo" && d.dataset.tom === "critico");
  assert.ok(lobo, "crítico do inimigo tem destaque próprio");
  // Fase 0 (dado peça única): o número grande é a face do dado (20), o total fica na soma ao lado.
  assert.deepEqual(lobo.children.map((c) => c.textContent), ["20", "20 + 2 = 22", "contra a defesa 14", "Crítico", "7 de dano · PV 14 → 7"]);
  // Cartão final em ordem: iniciativa, quem começa, o seu ataque (placar), seu dano, Goblin, Lobo.
  const itens = host.achar("mesa-jogo-lista").children;
  assert.deepEqual(itens.map((c) => c.dataset.quem || c.className), [
    "iniciativa", "iniciativa", "mesa-jogo-veredito", "jogador", "jogador", "inimigo", "inimigo",
  ]);
  assert.equal(itens[0].textContent, "Sua iniciativa: 15 + 3 = 18");
  // Playtest 15/12: a iniciativa do inimigo mostra o modificador, mesmo quando é 0.
  assert.equal(itens[1].textContent, "Iniciativa de Goblin: 9 + 0 = 9");
  assert.equal(itens[3].achar("mesa-placar-soma").textContent, "14 + 5 = 19");
  assert.equal(itens[5].achar("mesa-placar-selo").textContent, "Erro");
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
  const fim = jogarPedido(host, combate, { abrirMesa, ritmo: "rapido", pausas: { passo: 0, veredito: 0, destaque: 0 } });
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
  const fim = jogarPedido(host, combate, { abrirMesa, armazem, pausas: { passo: 0, veredito: 0, destaque: 0 } });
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

test("20 natural: a mesa recebe o momento crítico e o destaque ganha o título CRÍTICO!", async () => {
  const { momentoDoResumo, TEXTO_DO_MOMENTO } = await import("../../static/mesa/mesa-jogo.js");
  assert.equal(momentoDoResumo({ natural: 20 }), "critico");
  assert.equal(momentoDoResumo({ natural: 1 }), "falha");
  assert.equal(momentoDoResumo({ natural: 12, critico: true }), "critico");
  assert.equal(momentoDoResumo({ natural: 12 }), null);
  assert.equal(momentoDoResumo(null), null);
  for (const [natural, momento] of [[20, "critico"], [1, "falha"]]) {
    const host = new No("div");
    const pedidos = [];
    // A área da mesa sai do cartão no fim: guardamos a referência para conferir o destaque.
    let area = null;
    const abrirMesa = async (a) => {
      area = a;
      return { modo: "falsa", lancar: async (_dados, opcoes) => { pedidos.push(opcoes); }, pular: () => {}, fechar: () => {} };
    };
    const p = {
      grupos: [{ rotulo: "Ataque", quem: "jogador", dados: [{ tipo: "d20", valor: natural }] }],
      resumo: { natural, dados: [natural], total: natural + 3, cd: 13, alvo: "CA", resultado: natural === 20 ? "sucesso" : "falha", critico: natural === 20 },
    };
    await jogarPedido(host, p, { abrirMesa, semClique: true, pausas: { passo: 0, veredito: 0, destaque: 0 } });
    assert.equal(pedidos[0].momento, momento);
    assert.equal(area.achar("mesa-destaque").dataset.momento, momento);
    if (momento === "critico") {
      assert.equal(area.achar("mesa-destaque-momento").textContent, TEXTO_DO_MOMENTO.critico);
    } else {
      // Falha crítica: sóbria, sem título; o selo diz FALHA CRÍTICA no lugar do "Erro".
      assert.ok(!area.achar("mesa-destaque-momento"));
      assert.equal(area.achar("mesa-destaque-selo").textContent, TEXTO_DO_MOMENTO.falha);
    }
    assert.equal(area.dataset.momento, momento);
  }
});

test("Pular: o crítico ainda mostra o título, mas sem tremor nem pausa no impacto", async () => {
  const host = new No("div");
  const ctrl = new AbortController();
  ctrl.abort();
  let area = null;
  const abrirMesa = async (a) => { area = a; return { modo: "falsa", lancar: async () => {}, pular: () => {}, fechar: () => {} }; };
  const p = {
    grupos: [{ rotulo: "Ataque", quem: "jogador", dados: [{ tipo: "d20", valor: 20 }] }],
    resumo: { natural: 20, dados: [20], total: 23, cd: 13, alvo: "CA", resultado: "sucesso", critico: true },
  };
  const t0 = Date.now();
  await jogarPedido(host, p, { abrirMesa, sinal: ctrl.signal });
  assert.ok(Date.now() - t0 < 200);
  assert.equal(area.dataset.momento, undefined);
  assert.equal(area.achar("mesa-destaque").dataset.momento, "critico");
});
