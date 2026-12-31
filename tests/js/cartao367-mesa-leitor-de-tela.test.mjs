// Cartão 367 (Nota 91, frente Telas: dado 3D, rolagem e acessibilidade). Para quem joga com leitor de tela ou pelo
// teclado: o resultado de cada dado chega por uma região viva que nasce vazia com a cena (antes cada item nascia já com
// role=status e texto, e região viva que entra pronta não é lida; o ataque do inimigo nem tinha papel); o foco volta
// ao cartão da rolagem quando o Lançar some (antes caía no começo da página); o nome do palco da tela cheia diz o que
// fazer em cada momento; o dado 3D e o dado 2D que gira ficam fora do leitor (os números ao acaso não são o resultado).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// DOM mínimo com o que o palco usa: mover nós (insertBefore, nextSibling), closest, eventos e cabeça/corpo.
class No {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.children = [];
    this.parent = null;
    this.ouvintes = {};
    this.dataset = {};
    this.atributos = {};
    this.style = {};
    this.hidden = false;
    this.disabled = false;
    this.textContent = "";
    this.className = "";
    this.id = "";
    this.classList = { add: (c) => { this.className += " " + c; } };
  }
  get parentNode() { return this.parent; }
  get nextSibling() {
    if (!this.parent) return null;
    const irmaos = this.parent.children;
    return irmaos[irmaos.indexOf(this) + 1] || null;
  }
  get isConnected() { let n = this; while (n.parent) n = n.parent; return n === globalThis.document.raiz; }
  addEventListener(tipo, fn, opcoes) { (this.ouvintes[tipo] ||= []).push({ fn, once: opcoes && opcoes.once }); }
  removeEventListener(tipo, fn) { this.ouvintes[tipo] = (this.ouvintes[tipo] || []).filter((o) => o.fn !== fn); }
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
  _soltar(n) { if (n.parent) n.parent.children = n.parent.children.filter((c) => c !== n); n.parent = this; }
  append(...nos) { nos.forEach((n) => { this._soltar(n); this.children.push(n); }); }
  insertBefore(n, ref) {
    this._soltar(n);
    const i = ref ? this.children.indexOf(ref) : -1;
    if (i < 0) this.children.push(n); else this.children.splice(i, 0, n);
    return n;
  }
  replaceChildren(...nos) { this.children = []; this.append(...nos); }
  setAttribute(n, v) { this.atributos[n] = String(v); }
  getAttribute(n) { return this.atributos[n]; }
  remove() { if (this.parent) this.parent.children = this.parent.children.filter((c) => c !== this); this.parent = null; }
  focus() { globalThis.document.activeElement = this; }
  scrollIntoView() {}
  contains(n) { for (; n; n = n.parent) if (n === this) return true; return false; }
  closest(sel) {
    for (let n = this; n; n = n.parent) if (sel === "dialog[open]" && n.tagName === "DIALOG" && n.open) return n;
    return null;
  }
  achar(classe) {
    for (const c of this.children) {
      if (c.className.split(" ").includes(classe)) return c;
      const dentro = c.achar(classe);
      if (dentro) return dentro;
    }
    return null;
  }
  todos(classe) {
    return this.children.flatMap((c) => [...(c.className.split(" ").includes(classe) ? [c] : []), ...c.todos(classe)]);
  }
}
const raiz = new No("html");
const head = new No("head");
const body = new No("body");
raiz.append(head, body);
globalThis.document = Object.assign(new No("#document"), {
  raiz, head, body, activeElement: null, createElement: (tag) => new No(tag),
});

let reduzido = false;
globalThis.matchMedia = (q) => ({ matches: reduzido && q.includes("reduce") });
const animacoes = [];
globalThis.window = { rpgAnimar: { sequencia: (passos, teto) => { animacoes.push({ passos, teto }); return true; } } };

await import("../../static/rolagem-tela-cheia.js?v=2"); // a mesma URL que a mesa importa (uma instância só)
const { jogarPedido, fraseDoPlacar, placarDoResumo, placarDoInimigo, somaDoResumo, AVISO_FICA } = await import("../../static/mesa/mesa-jogo.js");
const ler = (p) => readFileSync(new URL("../../" + p, import.meta.url), "utf-8");
head.children.find((n) => n.tagName === "LINK").onload(); // a folha do palco chegou: a tela cheia abre
const tick = () => new Promise((r) => setImmediate(r));
const PAUSAS = { passo: 0, veredito: 0, destaque: 0 };

function mesaFalsa() {
  const registro = { lances: 0 };
  const abrirMesa = async () => ({
    modo: "falsa",
    lancar: async () => { registro.lances += 1; },
    pular: () => {},
    posicao: () => null,
    limpar: () => {},
    fechar: () => {},
  });
  return { registro, abrirMesa };
}
const frases = (caixa) => (caixa.achar("mesa-jogo-aviso") || { children: [] }).children.map((p) => p.textContent);

const ataque = {
  grupos: [
    { rotulo: "Seu ataque", quem: "jogador", lado: "jogador", acao: "a1", dados: [{ tipo: "d20", valor: 14 }] },
    { rotulo: "Seu dano", quem: "jogador", acao: "a1", dados: [{ tipo: "d8", valor: 6 }] },
    { rotulo: "Ataque de Crocodilo", quem: "inimigo", lado: "inimigo", acao: "a2", dados: [{ tipo: "d20", valor: 9 }], ataque: { usado: 9, mod: 3, total: 12, ca: 17, resultado: "erro" } },
  ],
  resumo: {
    tipo: "ataque", dados: [14], modo: "normal", natural: 14, total: 19, cd: 15, alvo: "CA", resultado: "sucesso", critico: false, dano: 9,
    modificadores: [{ rotulo: "Força", valor: 3 }, { rotulo: "Proficiência", valor: 2 }],
  },
};

test("a frase do placar diz quem rolou, o dado, a conta, contra o quê e o veredito, com os números do motor", () => {
  const meu = placarDoResumo(ataque.resumo);
  assert.equal(fraseDoPlacar("Seu ataque", meu, somaDoResumo(ataque.resumo)),
    "Seu ataque: d20 14, 14 + 5 = 19, contra a defesa 15, Acerto, Dano 9.");
  const croc = placarDoInimigo(ataque.grupos[2]);
  assert.equal(fraseDoPlacar("Ataque de Crocodilo", croc, croc.soma, ["dano: 4 de dano"]),
    "Ataque de Crocodilo: d20 9, 9 + 3 = 12, contra a defesa 17, Erro, dano: 4 de dano.");
  // Vantagem: os dois d20 e o que valeu.
  const vant = placarDoResumo({ dados: [5, 17], modo: "vantagem", natural: 17, total: 17, cd: 12, resultado: "sucesso" });
  assert.equal(fraseDoPlacar("Atletismo", vant, ""), "Atletismo: d20 5 e 17 (vantagem) → 17, contra CD 12, Sucesso.");
  assert.equal(fraseDoPlacar("x", null), "");
});

test("a região viva nasce vazia com a cena e recebe uma frase por resultado, na ordem em que aconteceu", async () => {
  const host = new No("div");
  body.append(host);
  const { abrirMesa } = mesaFalsa();
  const fim = jogarPedido(host, ataque, { abrirMesa, pausas: PAUSAS });
  await tick();
  const caixa = host.achar("mesa-jogo");
  const aviso = caixa.achar("mesa-jogo-aviso");
  assert.ok(aviso, "a região viva está na caixa desde o começo");
  assert.equal(aviso.getAttribute("role"), "status");
  assert.equal(aviso.getAttribute("aria-live"), "polite");
  assert.equal(aviso.children.length, 0, "vazia antes do lance: o leitor só lê o que entra depois");
  body.achar("rtc-palco").achar("mesa-jogo-lancar").click();
  await fim;
  assert.deepEqual(frases(caixa), [
    "Seu ataque: d20 14, 14 + 5 = 19, contra a defesa 15, Acerto, Dano 9, Força +3 · Proficiência +2.",
    "Seu dano: 1d8 = 6.",
    "Ataque de Crocodilo: d20 9, 9 + 3 = 12, contra a defesa 17, Erro.",
  ]);
  // Uma voz só: os itens da lista não são mais regiões vivas (a frase não sai duas vezes).
  const vivos = caixa.achar("mesa-jogo-lista").todos("mesa-jogo-resumo").filter((n) => n.getAttribute("role"));
  assert.deepEqual(vivos, []);
  host.remove();
});

test("iniciativa: quem começa entra na região viva, e o item da lista não é outra região viva", async () => {
  const host = new No("div");
  body.append(host);
  const { abrirMesa } = mesaFalsa();
  const pedido = {
    grupos: [
      { rotulo: "Sua iniciativa", quem: "iniciativa", lado: "jogador", acao: "a0", dados: [{ tipo: "d20", valor: 15 }], iniciativaConta: { mod: 3, total: 18 } },
      { rotulo: "Iniciativa de Goblin", quem: "iniciativa", lado: "inimigo", acao: "a1", dados: [{ tipo: "d20", valor: 9 }], iniciativaConta: { mod: 0, total: 9 } },
    ],
    iniciativa: { veredito: "Você começa.", explicacao: "" },
  };
  const caixa = await jogarPedido(host, pedido, { abrirMesa, ritmo: "rapido", pausas: PAUSAS });
  assert.ok(frases(caixa).includes("Você começa."));
  assert.equal(caixa.achar("mesa-jogo-veredito").getAttribute("role"), undefined);
  host.remove();
});

test("o foco volta ao cartão da rolagem quando o Lançar some, e a caixa tem nome", async () => {
  const host = new No("div");
  body.append(host);
  const { abrirMesa } = mesaFalsa();
  const fim = jogarPedido(host, ataque, { abrirMesa, pausas: PAUSAS });
  await tick();
  const lancar = body.achar("rtc-palco").achar("mesa-jogo-lancar");
  assert.equal(document.activeElement, lancar, "na espera o foco está no Lançar");
  lancar.click();
  const caixa = await fim;
  assert.equal(document.activeElement, caixa, "o foco não cai no começo da página");
  assert.equal(caixa.tabIndex, -1);
  assert.match(caixa.getAttribute("aria-label"), /^Mesa de dados: Seu ataque/);
  host.remove();
});

test("o lance que rola sozinho não tira o foco de onde o jogador está (o campo de ação)", async () => {
  const campo = new No("input");
  body.append(campo);
  campo.focus();
  const host = new No("div");
  body.append(host);
  const { abrirMesa } = mesaFalsa();
  await jogarPedido(host, ataque, { abrirMesa, ritmo: "rapido", pausas: PAUSAS });
  assert.equal(document.activeElement, campo);
  host.remove();
  campo.remove();
});

test("o Pular com foco nele, que sai com a barra, devolve o foco ao cartão", async () => {
  const host = new No("div");
  body.append(host);
  const { abrirMesa } = mesaFalsa();
  const fim = jogarPedido(host, ataque, { abrirMesa, pausas: PAUSAS });
  await tick();
  const pular = host.achar("mesa-jogo-pular");
  pular.focus();
  pular.click();
  const caixa = await fim;
  assert.equal(pular.isConnected, false);
  assert.equal(document.activeElement, caixa);
  host.remove();
});

test("o palco da tela cheia diz o que fazer: na espera, o Lançar; no lance, tocar ou Enter", async () => {
  const host = new No("div");
  body.append(host);
  let lanceNome = null;
  const abrirMesa = async () => ({
    modo: "falsa",
    lancar: async () => { lanceNome = body.achar("rtc-palco").getAttribute("aria-label"); },
    pular: () => {}, posicao: () => null, limpar: () => {}, fechar: () => {},
  });
  const fim = jogarPedido(host, ataque, { abrirMesa, pausas: PAUSAS });
  await tick();
  const palco = body.achar("rtc-palco");
  assert.equal(palco.getAttribute("aria-label"), "Rolagem do dado. Use o botão Lançar para rolar.");
  palco.achar("mesa-jogo-lancar").click();
  await fim;
  assert.equal(lanceNome, "Rolagem do dado. Toque, ou aperte Enter, para ver o resultado.");
  host.remove();
});

test("a região viva sai do cartão depois da leitura, para a crônica não ler o resultado duas vezes", async () => {
  assert.ok(AVISO_FICA >= 5000, "tempo de sobra para o leitor terminar a última frase");
  const fonte = ler("static/mesa/mesa-jogo.js");
  assert.match(fonte, /setTimeout\(\(\) => aviso\.remove\(\), AVISO_FICA\)/);
});

test("o dado 3D e o dado 2D que gira ficam fora do leitor de tela", () => {
  assert.match(ler("static/mesa/render3d.js"), /renderer\.domElement\.setAttribute\("aria-hidden", "true"\)/);
  assert.match(ler("static/mesa/mesa.js"), /this\.raiz\.setAttribute\("aria-hidden", "true"\)/);
  // A região viva fica fora da vista, como o item do cartão em espera.
  assert.match(ler("static/mesa/mesa.css"), /\.mesa-placar-espera, \.mesa-jogo-aviso \{/);
});
