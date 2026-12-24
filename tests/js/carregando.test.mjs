// Tela de carregamento do jogo (static/carregando.js; sugestão do Samuel, 22/12): aparece só quando a espera passa de
// 300 ms, some com fade quando a última espera termina, emenda esperas encadeadas numa tela só e nunca trava a tela:
// no teto, sai sozinha e avisa quem pediu. Na abertura (html[data-abrindo], ligado pelo tema.js), tira a marca no fim.
import { test, mock } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const FONTE = fs.readFileSync(new URL("../../static/carregando.js", import.meta.url), "utf8");

function no(attrs = {}) {
  const classes = new Set();
  return {
    atributos: { ...attrs },
    textContent: "O Mestre embaralha os dados…",
    classList: {
      add: (...c) => c.forEach((x) => classes.add(x)),
      remove: (...c) => c.forEach((x) => classes.delete(x)),
      contains: (c) => classes.has(c),
    },
    setAttribute(n, v) { this.atributos[n] = String(v); },
    removeAttribute(n) { delete this.atributos[n]; },
    hasAttribute(n) { return n in this.atributos; },
  };
}

function montar({ abrindo = false, teto } = {}) {
  const raiz = no(abrindo ? { "data-abrindo": "" } : {});
  const el = no();
  const frase = no();
  const body = no();
  const window = teto ? { RPG_CARREGANDO_TETO: teto } : {};
  const document = { documentElement: raiz, body, getElementById: (id) => ({ carregando: el, "carregando-frase": frase })[id] || null };
  const ctx = { window, document, setTimeout, clearTimeout, setInterval, clearInterval, Promise, Math, Number };
  vm.runInNewContext(FONTE, ctx);
  return { C: window.rpgCarregando, raiz, el, frase, body };
}

const ativa = (t) => t.el.classList.contains("ativo");
const saindo = (t) => t.el.classList.contains("saindo");
let resolver;
const pendente = () => new Promise((r) => { resolver = r; });
// Deixa as promessas resolvidas rodarem os .then do componente (fora do relógio falso).
const microtarefas = async () => { for (let i = 0; i < 5; i++) await Promise.resolve(); };
// O relógio falso não dispara num tick só o timer agendado dentro de outro timer: avança de 10 em 10 ms.
const avancar = (ms) => { for (let feito = 0; feito < ms; feito += 10) mock.timers.tick(Math.min(10, ms - feito)); };

test("carga instantânea (< 300 ms) não mostra a tela", async () => {
  mock.timers.enable({ apis: ["setTimeout", "setInterval"] });
  try {
    const t = montar();
    t.C.durante(pendente());
    avancar(200);
    resolver("ok");
    await microtarefas();
    avancar(500);
    assert.equal(ativa(t), false);
    assert.equal(t.body.hasAttribute("aria-busy"), false);
  } finally { mock.timers.reset(); }
});

test("espera longa mostra a tela depois de 300 ms e some com fade quando termina", async () => {
  mock.timers.enable({ apis: ["setTimeout", "setInterval"] });
  try {
    const t = montar();
    const p = t.C.durante(pendente(), { frase: "Abrindo a mesa…" });
    avancar(299);
    assert.equal(ativa(t), false);
    avancar(1);
    assert.equal(ativa(t), true);
    assert.equal(t.frase.textContent, "Abrindo a mesa…");
    assert.equal(t.body.atributos["aria-busy"], "true");
    resolver("pronto");
    assert.equal(await p, "pronto"); // devolve a mesma promessa
    await microtarefas();
    avancar(60);
    assert.equal(saindo(t), true); // fade
    avancar(250);
    assert.equal(ativa(t), false);
    assert.equal(saindo(t), false);
  } finally { mock.timers.reset(); }
});

test("esperas encadeadas viram uma tela só, sem apagar no meio", async () => {
  mock.timers.enable({ apis: ["setTimeout", "setInterval"] });
  try {
    const t = montar();
    t.C.durante(pendente());
    avancar(400);
    assert.equal(ativa(t), true);
    resolver();
    await microtarefas();
    t.C.durante(pendente()); // a segunda espera chega dentro da emenda
    avancar(100);
    assert.equal(ativa(t), true);
    assert.equal(saindo(t), false);
    resolver();
    await microtarefas();
    avancar(400);
    assert.equal(ativa(t), false);
  } finally { mock.timers.reset(); }
});

test("falha de rede também tira a tela (o erro segue para quem pediu)", async () => {
  mock.timers.enable({ apis: ["setTimeout", "setInterval"] });
  try {
    const t = montar();
    let rejeitar;
    const p = t.C.durante(new Promise((_, r) => { rejeitar = r; }));
    avancar(400);
    rejeitar(new Error("sem rede"));
    await assert.rejects(p, /sem rede/);
    await microtarefas();
    avancar(400);
    assert.equal(ativa(t), false);
  } finally { mock.timers.reset(); }
});

test("no teto a tela sai sozinha e chama aoEstourar; a espera antiga não mexe mais nela", async () => {
  mock.timers.enable({ apis: ["setTimeout", "setInterval"] });
  try {
    const t = montar({ teto: 2000 });
    let avisos = 0;
    t.C.durante(pendente(), { aoEstourar: () => { avisos++; } });
    avancar(300);
    assert.equal(ativa(t), true);
    avancar(2000);
    assert.equal(avisos, 1);
    avancar(250);
    assert.equal(ativa(t), false);
    resolver(); // a resposta chega atrasada
    await microtarefas();
    avancar(1000);
    assert.equal(ativa(t), false);
    assert.equal(avisos, 1);
  } finally { mock.timers.reset(); }
});

test("abertura: a marca do tema.js segura a tela e sai quando o saguão fica pronto", async () => {
  mock.timers.enable({ apis: ["setTimeout", "setInterval"] });
  try {
    const t = montar({ abrindo: true });
    assert.equal(t.C.visivel(), true);
    t.C.abertura(pendente());
    avancar(5000);
    assert.equal(t.raiz.hasAttribute("data-abrindo"), true);
    resolver();
    await microtarefas();
    avancar(60 + 250);
    assert.equal(t.raiz.hasAttribute("data-abrindo"), false);
    assert.equal(t.C.visivel(), false);
  } finally { mock.timers.reset(); }
});

test("a frase troca enquanto espera e nunca repete a anterior", () => {
  mock.timers.enable({ apis: ["setTimeout", "setInterval"] });
  try {
    const t = montar({ abrindo: true, teto: 60000 }); // teto longe: no padrão (12 s) a tela sai antes da 4ª troca
    t.C.abertura(new Promise(() => {}));
    let anterior = t.frase.textContent;
    for (let i = 0; i < 6; i++) {
      avancar(3500);
      assert.notEqual(t.frase.textContent, anterior);
      assert.match(t.frase.textContent, /…$/);
      anterior = t.frase.textContent;
    }
  } finally { mock.timers.reset(); }
});
