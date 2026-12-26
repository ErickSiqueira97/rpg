// Anime.js Onda 3: a narração da missão se revela frase a frase (rpgAnimar.revelar, static/animar.js) e os ganchos do
// app.js. O texto inteiro está no DOM do começo ao fim (a revelação só muda opacity); toque ou tecla leva ao estado
// final; movimento reduzido mostra tudo de uma vez. Cartão 273: na missão solo só o texto final (done) se revela, com
// relógio que começa nele; o rascunho (token, troca) entra parado. O mecanismo de continuar o relógio do lance segue no
// ajudante (a mesa em grupo da Onda 4 usa o mesmo revelar) e tem os seus testes aqui, marcados "(mecanismo)".
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const fonteAnimar = await readFile(new URL("../../static/animar.js", import.meta.url), "utf8");
const fonteApp = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");

// --- DOM mínimo: texto e elemento, com o que o ajudante usa.
class Nodo {
  constructor() { this.parentNode = null; }
  get isConnected() { return this.parentNode ? this.parentNode.isConnected : Boolean(this.raiz); }
  remove() { if (this.parentNode) { const f = this.parentNode.childNodes; f.splice(f.indexOf(this), 1); this.parentNode = null; } }
  before(n) { const f = this.parentNode.childNodes; n.remove(); n.parentNode = this.parentNode; f.splice(f.indexOf(this), 0, n); }
  replaceWith(n) {
    if (!this.parentNode) return;
    const novo = typeof n === "string" ? new Texto(n) : n;
    this.before(novo);
    this.remove();
  }
}
class Texto extends Nodo {
  constructor(data) { super(); this.data = data; this.nodeType = 3; }
  get textContent() { return this.data; }
}
class Elemento extends Nodo {
  constructor(tag, className = "") { super(); this.tagName = tag; this.className = className; this.nodeType = 1; this.childNodes = []; }
  append(...nos) { nos.forEach((n) => { n = typeof n === "string" ? new Texto(n) : n; n.remove(); n.parentNode = this; this.childNodes.push(n); }); return this; }
  get textContent() { return this.childNodes.map((n) => n.textContent).join(""); }
  set textContent(t) { this.childNodes.forEach((n) => { n.parentNode = null; }); this.childNodes = []; if (t) this.append(t); }
  get classes() { return this.className.split(/\s+/).filter(Boolean); }
  matches(sel) { return sel.startsWith(".") && this.classes.includes(sel.slice(1)); }
  closest(sel) { for (let n = this; n; n = n.parentNode) if (n.matches && n.matches(sel)) return n; return null; }
  descendentes() { return this.childNodes.flatMap((n) => (n.nodeType === 1 ? [n, ...n.descendentes()] : [])); }
  querySelectorAll(sel) {
    const [pai, filho] = sel.split(" ");
    const dentro = this.descendentes();
    return dentro.filter((n) => n.matches(filho) && dentro.includes(n.parentNode.closest(pai)));
  }
  normalize() {
    const juntos = [];
    this.childNodes.forEach((n) => {
      const ant = juntos.at(-1);
      if (n.nodeType === 3 && ant && ant.nodeType === 3) ant.data += n.data;
      else if (!(n.nodeType === 3 && n.data === "")) juntos.push(n);
    });
    this.childNodes = juntos;
  }
}
const el = (tag, className, ...filhos) => new Elemento(tag, className).append(...filhos);

// Um log com um lance: a jogada, o rascunho (p.narrador solto, como o token deixa) e nada mais.
function logComRascunho(texto) {
  const log = el("section", "log");
  log.raiz = true;
  const lance = el("article", "lance", el("p", "jogador", "Sigo a trilha"));
  const rascunho = el("p", "narrador", texto);
  lance.append(rascunho);
  log.append(lance);
  return { log, lance, rascunho };
}
// O final do done: linhas do motor (estado, nunca animadas) e a prosa em parágrafos, com um nome realçado.
function finalDoDone() {
  const nome = el("strong", "realce", "Maíra");
  const p1 = el("p", "narrador", "A névoa cede. ", nome, " ergue a lanterna! O vau aparece.");
  const p2 = el("p", "narrador fala", "— Agora ou nunca.");
  const mecanica = el("ul", "mecanica", el("li", "", "Teste de Percepção: 14 (sucesso)"));
  return { frag: [mecanica, el("div", "prosa", p1, p2)], p1, p2, nome, mecanica };
}

function animeFalso() {
  const chamadas = [];
  return {
    chamadas,
    animate(alvos, params) {
      const anim = { alvos, params, revertido: 0, revert() { this.revertido += 1; return this; } };
      chamadas.push(anim);
      return anim;
    },
  };
}

function mundo({ anime = null, reduzido = false } = {}) {
  const ouvintes = {};
  const relogios = [];
  const tempo = { agora: 1000 };
  const doc = {
    hidden: false, head: new Elemento("head"),
    createElement: (tag) => new Elemento(tag),
    addEventListener: (tipo, fn) => { ouvintes[tipo] = fn; },
  };
  const win = { anime, matchMedia: (q) => ({ matches: reduzido && q.includes("reduce") }) };
  vm.runInNewContext(fonteAnimar, {
    window: win, document: doc, matchMedia: win.matchMedia, Map, Set, WeakMap, Math,
    Date: { now: () => tempo.agora },
    setTimeout: (fn, ms) => { relogios.push({ fn, ms }); return relogios.length; },
    clearTimeout: (id) => { if (relogios[id - 1]) relogios[id - 1].fn = null; },
  });
  return { api: win.rpgAnimar, ouvintes, relogios, tempo };
}

const TEXTO = "A névoa cede. Maíra ergue a lanterna! O vau aparece.\n\n— Agora ou nunca.";

test("o texto inteiro fica no DOM durante a revelação, e cada frase surge por opacity no ritmo", () => {
  const anime = animeFalso();
  const { api } = mundo({ anime });
  const { rascunho } = logComRascunho(TEXTO);
  assert.equal(api.revelar(rascunho), true);
  assert.equal(rascunho.textContent, TEXTO); // voz e leitor de tela leem tudo desde o primeiro quadro
  const { alvos, params } = anime.chamadas[0];
  assert.deepEqual(Array.from(alvos, (s) => s.textContent), ["A névoa cede. ", "Maíra ergue a lanterna! ", "O vau aparece.\n\n", "— Agora ou nunca."]);
  assert.deepEqual(Array.from(alvos, (s) => params.delay(s)), [0, 110, 220, 330]);
  assert.equal(JSON.stringify(params.opacity), JSON.stringify({ from: 0 })); // termina no CSS normal, nunca preso em 0
  assert.equal(params.duration, 280);
  const animadas = Object.keys(params).filter((k) => !["opacity", "duration", "ease", "delay", "onComplete"].includes(k));
  assert.deepEqual(animadas, []); // só opacity: nada de altura, margem ou posição
});

test("narração longa: tudo chega até 2,4 s (as frases além do teto chegam junto da última)", () => {
  const anime = animeFalso();
  const { api, relogios } = mundo({ anime });
  const { rascunho } = logComRascunho(Array.from({ length: 40 }, (_, i) => "Frase " + i + ".").join(" "));
  api.revelar(rascunho);
  const { alvos, params } = anime.chamadas[0];
  assert.equal(alvos.length, 40);
  assert.ok(Math.max(...Array.from(alvos, (s) => params.delay(s))) + params.duration <= 2400);
  assert.ok(relogios.at(-1).ms <= 2400 + 400); // a rede de segurança cobre o teto
});

test("ao terminar, os trechos saem e o parágrafo volta a ser o que era", () => {
  const anime = animeFalso();
  const { api } = mundo({ anime });
  const { rascunho } = logComRascunho(TEXTO);
  api.revelar(rascunho);
  anime.chamadas[0].params.onComplete();
  assert.equal(anime.chamadas[0].revertido, 1);
  assert.equal(rascunho.childNodes.length, 1);
  assert.equal(rascunho.childNodes[0].nodeType, 3);
  assert.equal(rascunho.textContent, TEXTO);
});

test("(mecanismo) toque ou tecla no meio revela tudo na hora, e o revelar seguinte do lance não reencena", () => {
  for (const evento of ["pointerdown", "keydown"]) {
    const anime = animeFalso();
    const { api, ouvintes } = mundo({ anime });
    const { lance, rascunho } = logComRascunho(TEXTO);
    api.revelar(rascunho);
    ouvintes[evento]();
    assert.equal(anime.chamadas[0].revertido, 1, evento);
    assert.equal(rascunho.childNodes.length, 1, evento);
    const { frag } = finalDoDone();
    rascunho.replaceWith(frag[0]);
    lance.append(frag[1]);
    assert.equal(api.revelar(lance), false, evento);
    assert.equal(anime.chamadas.length, 1, evento);
  }
});

test("(mecanismo) um segundo revelar no mesmo lance continua o relógio: frase cujo horário passou nasce pronta", () => {
  const anime = animeFalso();
  const { api, tempo } = mundo({ anime });
  const { lance, rascunho } = logComRascunho(TEXTO);
  api.revelar(rascunho);
  tempo.agora += 150; // o done chega com a 2ª frase já na vez
  const { frag, p1, p2, nome, mecanica } = finalDoDone();
  rascunho.replaceWith(frag[0]);
  lance.append(frag[1]);
  assert.equal(api.revelar(lance), true);
  assert.equal(anime.chamadas[0].revertido, 1); // a revelação do rascunho saiu de cena sem marcar o lance como revelado
  const { alvos, params } = anime.chamadas[1];
  // A 1ª frase (0 ms) e a 2ª (110 ms, que começa com o nome realçado) já passaram; seguem a 3ª e a fala, no mesmo ritmo.
  assert.deepEqual(Array.from(alvos, (s) => s.textContent), ["O vau aparece.", "— Agora ou nunca."]);
  assert.deepEqual(Array.from(alvos, (s) => params.delay(s)), [220 - 150, 330 - 150]);
  assert.ok(!alvos.includes(nome) && !alvos.some((s) => mecanica.descendentes().includes(s))); // linhas do motor: na hora
  assert.equal(p1.textContent + p2.textContent, "A névoa cede. Maíra ergue a lanterna! O vau aparece.— Agora ou nunca.");
  params.onComplete();
  assert.equal(p1.childNodes.length, 3); // texto, o nome realçado, texto: idêntico ao que o done desenhou
  assert.equal(p1.childNodes[1], nome);
  assert.equal(p2.childNodes.length, 1);
});

test("(mecanismo) texto trocado no meio da revelação segue o relógio, sem reesconder o que já apareceu", () => {
  const anime = animeFalso();
  const { api, tempo } = mundo({ anime });
  const { rascunho } = logComRascunho("A névoa se move. A cena espera.");
  api.revelar(rascunho);
  tempo.agora += 150;
  rascunho.textContent = "Escolha: socorrer o guarda ou seguir o símbolo? " + TEXTO; // o que o app faz na troca
  assert.equal(api.revelar(rascunho), true);
  const { alvos, params } = anime.chamadas[1];
  assert.deepEqual(Array.from(alvos, (s) => s.textContent).slice(0, 2), ["Maíra ergue a lanterna! ", "O vau aparece.\n\n"]);
  assert.deepEqual(Array.from(alvos, (s) => params.delay(s)).slice(0, 2), [220 - 150, 330 - 150]);
});

test("o \"pensando\" (nó sem prosa) não gasta a revelação do lance nem dispara o relógio", () => {
  const anime = animeFalso();
  const { api, tempo } = mundo({ anime });
  const { lance, rascunho } = logComRascunho("");
  rascunho.className = "narrando";
  rascunho.textContent = "O narrador está escrevendo";
  assert.equal(api.revelar(rascunho), false);
  tempo.agora += 5000; // o relógio só começa quando a prosa aparece
  rascunho.className = "narrador";
  rascunho.textContent = TEXTO;
  assert.equal(api.revelar(lance), false); // ainda sem .prosa: o rascunho solto é revelado pelo gancho do token
  assert.equal(api.revelar(rascunho), true);
  assert.equal(anime.chamadas[0].params.delay(anime.chamadas[0].alvos[0]), 0);
});

test("cartão 273: o done chega segundos depois do rascunho e o texto final se revela inteiro, com relógio próprio", () => {
  const anime = animeFalso();
  const { api, tempo } = mundo({ anime });
  const { lance, rascunho } = logComRascunho(TEXTO); // o rascunho chegou (token) e ficou parado: o app não o revela
  tempo.agora += 3000; // o servidor valida a cena por segundos, como em produção
  const { frag, p1, p2, nome, mecanica } = finalDoDone();
  rascunho.replaceWith(frag[0]);
  lance.append(frag[1]);
  assert.equal(api.revelar(lance), true);
  const { alvos, params } = anime.chamadas[0];
  // O relógio começa no done: as frases do final, todas, no ritmo de sempre (o nome realçado surge com a frase dele).
  assert.deepEqual(Array.from(alvos, (s) => s.textContent), ["A névoa cede. ", "Maíra", " ergue a lanterna! ", "O vau aparece.", "— Agora ou nunca."]);
  assert.equal(alvos[1], nome);
  assert.deepEqual(Array.from(alvos, (s) => params.delay(s)), [0, 110, 110, 220, 330]);
  assert.ok(!alvos.some((s) => mecanica.descendentes().includes(s))); // linhas do motor: na hora
  params.onComplete();
  assert.equal(p1.childNodes.length, 3); // idêntico ao que o done desenhou
  assert.equal(p1.childNodes[1], nome);
  assert.equal(p2.childNodes.length, 1);
  assert.equal(api.revelar(lance), false); // revelado uma vez, não reencena
});

test("(mecanismo) revelar de novo um lance cujo relógio já gastou não anima nada", () => {
  const anime = animeFalso();
  const { api, tempo } = mundo({ anime });
  const { lance, rascunho } = logComRascunho(TEXTO);
  api.revelar(rascunho);
  tempo.agora += 3000;
  const { frag, p1 } = finalDoDone();
  rascunho.replaceWith(frag[0]);
  lance.append(frag[1]);
  assert.equal(api.revelar(lance), false);
  assert.equal(anime.chamadas.length, 1);
  assert.equal(p1.childNodes.length, 3); // nada ficou embrulhado
});

test("movimento reduzido ou sem o Anime.js: texto inteiro de uma vez, sem tocar no DOM", () => {
  for (const opcoes of [{ anime: animeFalso(), reduzido: true }, {}]) {
    const { api } = mundo(opcoes);
    const { rascunho } = logComRascunho(TEXTO);
    assert.equal(api.revelar(rascunho), false);
    assert.equal(rascunho.childNodes.length, 1);
    if (opcoes.anime) assert.equal(opcoes.anime.chamadas.length, 0);
  }
  const { api } = mundo({ anime: animeFalso() });
  assert.equal(api.revelar(null), false);
  assert.equal(api.revelar(el("p", "narrador", "Solto, fora da tela.")), false);
});

test("a rede de segurança leva ao estado final se o quadro travar", () => {
  const anime = animeFalso();
  const { api, relogios } = mundo({ anime });
  const { rascunho } = logComRascunho(TEXTO);
  api.revelar(rascunho);
  relogios.at(-1).fn();
  assert.equal(anime.chamadas[0].revertido, 1);
  assert.equal(rascunho.childNodes.length, 1);
});

// --- app.js: os ganchos são mínimos e ficam nos dois pontos em que a narração ao vivo aparece.
test("app.js: só o texto final (done) se revela; o rascunho (token, troca) entra parado; o ajudante baixa a cada turno", () => {
  const token = fonteApp.indexOf('atual.textContent += data.texto || "";');
  assert.ok(token > 0);
  const fimToken = fonteApp.indexOf('} else if (event === "done")', token);
  assert.doesNotMatch(fonteApp.slice(token, fimToken), /revelar/); // streaming: nada de <span> para o próximo token destruir
  const done = fonteApp.indexOf("atual.replaceWith(renderizado);");
  assert.match(fonteApp.slice(done, done + 200), /\n\s*if \(window\.rpgAnimar\) rpgAnimar\.revelar\(contexto\.lance\);/);
  const turno = fonteApp.indexOf('// Nova ação: a fala do turno anterior para na hora.');
  assert.match(fonteApp.slice(turno, turno + 250), /voz\("parar"\);\n\s*prepararAnimacao\(\);/);
  const troca = fonteApp.indexOf('atual.textContent = semEmoji(data.texto || "");');
  assert.ok(troca > 0);
  assert.doesNotMatch(fonteApp.slice(troca, fonteApp.indexOf("} else if", troca)), /revelar/);
  assert.equal((fonteApp.match(/rpgAnimar\.revelar\(/g) || []).length, 1); // histórico e turno fechado ficam parados
  assert.doesNotMatch(fonteApp.slice(fonteApp.indexOf("function renderizarHistorico"), fonteApp.indexOf("function consequenciasDoTurno")), /revelar/);
});
