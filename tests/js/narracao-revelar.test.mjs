// Anime.js Onda 3 + cartão 322: a narração da missão se revela palavra a palavra, uma vez só por lance
// (rpgAnimar.revelar, static/animar.js), e os ganchos do app.js. O texto inteiro está no DOM do começo ao fim (a
// revelação só muda opacity); toque ou tecla leva ao estado final; movimento reduzido mostra tudo de uma vez.
// Cartão 322 (playtest do Erick, 29/12): o rascunho aparecia inteiro, o done o escondia e o final voltava em bloco.
// Agora a revelação começa na primeira prosa (o rascunho) e o final continua dela: nenhum quadro mostra o texto
// inteiro antes da hora, e o que já apareceu não volta a se esconder. Os testes de fluxo simulam os quadros (16 ms).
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
  before(n) {
    if (!this.parentNode) return;
    const novo = typeof n === "string" ? new Texto(n) : n;
    novo.remove();
    novo.parentNode = this.parentNode;
    const f = this.parentNode.childNodes;
    f.splice(f.indexOf(this), 0, novo);
  }
  replaceWith(n) {
    if (!this.parentNode) return;
    this.before(n);
    this.remove();
  }
}
class Texto extends Nodo {
  constructor(data) { super(); this.data = data; this.nodeType = 3; }
  get textContent() { return this.data; }
}
class Elemento extends Nodo {
  constructor(tag, className = "") { super(); this.tagName = tag; this.className = className; this.nodeType = 1; this.childNodes = []; this.style = {}; }
  append(...nos) { nos.forEach((n) => { n = typeof n === "string" ? new Texto(n) : n; n.remove(); n.parentNode = this; this.childNodes.push(n); }); return this; }
  get textContent() { return this.childNodes.map((n) => n.textContent).join(""); }
  set textContent(t) { this.childNodes.forEach((n) => { n.parentNode = null; }); this.childNodes = []; if (t) this.append(t); }
  get classes() { return this.className.split(/\s+/).filter(Boolean); }
  matches(sel) { return sel.startsWith(".") && this.classes.includes(sel.slice(1)); }
  closest(sel) { for (let n = this; n; n = n.parentNode) if (n.matches && n.matches(sel)) return n; return null; }
  descendentes() { return this.childNodes.flatMap((n) => (n.nodeType === 1 ? [n, ...n.descendentes()] : [])); }
  querySelector(sel) { return this.descendentes().find((n) => n.tagName === sel) || null; }
  querySelectorAll(sel) {
    const [pai, filho] = sel.split(" ");
    const dentro = this.descendentes();
    if (!filho) return dentro.filter((n) => n.matches(pai));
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
const textos = (no) => (no.nodeType === 3 ? [no] : no.childNodes.flatMap(textos));
const palavras = (t) => (t.match(/\S+/g) || []).length;

const PROSA = "A névoa recua devagar sobre as pedras molhadas do cais. Uma lanterna balança no fim do píer. "
  + "Alguém assobia uma melodia antiga atrás das redes. O vento traz cheiro de sal e de fumaça.";
const FALA = "— Se procura o farol, vai pelas pedras — diz Maíra, baixo.";
// O rascunho da chamada única: a narração inteira num token só, com a linha do motor no começo (como no servidor).
const RASCUNHO = "Zona: corpo → perto.\n\n" + PROSA + "\n\n" + FALA;

// Um log com um lance: a jogada e o rascunho (p.narrador solto, como o token deixa).
function logComRascunho(texto = RASCUNHO) {
  const log = el("section", "log");
  log.raiz = true;
  const lance = el("article", "lance", el("p", "jogador", "Observo o cais"));
  const rascunho = el("p", "narrador", texto);
  lance.append(rascunho);
  log.append(lance);
  return { log, lance, rascunho };
}
// O final do done: a linha do motor (estado, nunca animada) e a prosa em parágrafos, com um nome realçado.
function finalDoDone(prosa = PROSA) {
  const nome = el("strong", "realce", "Maíra");
  const p1 = el("p", "narrador", prosa);
  const p2 = el("p", "narrador fala", "— Se procura o farol, vai pelas pedras — diz ", nome, ", baixo.");
  const mecanica = el("ul", "mecanica", el("li", "", "Zona: corpo → perto."));
  return { frag: [mecanica, el("div", "prosa", p1, p2)], p1, p2, nome, mecanica };
}
function trocarPeloFinal(lance, rascunho, final = finalDoDone()) {
  rascunho.replaceWith(final.frag[0]);
  lance.append(final.frag[1]);
  return final;
}

// Anime.js falso que sabe a opacidade de cada alvo num instante (a curva out(2) do ajudante).
function animeFalso(tempo) {
  const chamadas = [];
  return {
    chamadas,
    animate(alvos, params) {
      const anim = { alvos, params, t0: tempo.agora, revertido: 0, revert() { this.revertido += 1; return this; } };
      chamadas.push(anim);
      return anim;
    },
  };
}
const valor = (v, alvo) => (typeof v === "function" ? v(alvo) : v);
function opacidade(span, anime, agora) {
  const viva = anime.chamadas.filter((a) => !a.revertido && a.alvos.includes(span)).at(-1);
  if (!viva) return span.style && span.style.opacity !== undefined ? Number(span.style.opacity) : 1;
  const { opacity, delay, duration } = viva.params;
  const de = valor(opacity.from, span);
  const p = (agora - viva.t0 - valor(delay, span)) / valor(duration, span);
  if (p <= 0) return de;
  if (p >= 1) return 1;
  return de + (1 - de) * (1 - (1 - p) ** 2);
}
// O que o jogador vê num quadro: palavras do narrador e do motor no lance (o rascunho traz as linhas do motor dentro
// do .narrador e o final as passa para .mecanica, na hora) com opacidade >= 0,5.
function quadro(lance, anime, agora) {
  let total = 0;
  let vistas = 0;
  [...lance.querySelectorAll(".narrador"), ...lance.querySelectorAll(".mecanica")].forEach((p) => textos(p).forEach((t) => {
    const k = palavras(t.data);
    total += k;
    if (opacidade(t.parentNode, anime, agora) >= 0.5) vistas += k;
  }));
  return { total, vistas };
}

function mundo({ semAnime = false, reduzido = false } = {}) {
  const ouvintes = {};
  const relogios = [];
  const tempo = { agora: 1000 };
  const anime = semAnime ? null : animeFalso(tempo);
  const doc = {
    hidden: false, head: new Elemento("head"),
    createElement: (tag) => new Elemento(tag),
    addEventListener: (tipo, fn) => { ouvintes[tipo] = fn; },
  };
  const win = { anime, matchMedia: (q) => ({ matches: reduzido && q.includes("reduce") }) };
  vm.runInNewContext(fonteAnimar, {
    window: win, document: doc, matchMedia: win.matchMedia, Map, Set, WeakMap, Math, String,
    Date: { now: () => tempo.agora },
    setTimeout: (fn, ms) => { relogios.push({ fn, ms }); return relogios.length; },
    clearTimeout: (id) => { if (relogios[id - 1]) relogios[id - 1].fn = null; },
  });
  // Avança o relógio quadro a quadro, anotando o que estava à vista em cada um; termina as animações que acabaram.
  const filme = [];
  const rodar = (lance, ate) => {
    for (; tempo.agora <= ate; tempo.agora += 16) {
      filme.push({ t: tempo.agora, ...quadro(lance, anime, tempo.agora) });
      anime.chamadas.filter((a) => !a.revertido && !a.fim).forEach((a) => {
        const fimAnim = a.t0 + Math.max(...a.alvos.map((s) => valor(a.params.delay, s) + valor(a.params.duration, s)));
        if (tempo.agora >= fimAnim) { a.fim = true; a.params.onComplete(); }
      });
    }
  };
  return { api: win.rpgAnimar, anime, ouvintes, relogios, tempo, filme, rodar };
}
// O filme do lance não pisca: nenhuma palavra que estava à vista some, e o texto não entra em bloco.
function semPiscar(filme, rotulo) {
  for (let i = 1; i < filme.length; i++) {
    assert.ok(filme[i].vistas >= filme[i - 1].vistas, `${rotulo}: quadro ${filme[i].t} esconde palavra (${filme[i - 1].vistas} → ${filme[i].vistas})`);
    assert.ok(filme[i].vistas - filme[i - 1].vistas <= 2, `${rotulo}: quadro ${filme[i].t} entra em bloco (+${filme[i].vistas - filme[i - 1].vistas})`);
  }
}

test("cartão 322: rascunho da chamada única e done 700 ms depois — nenhum quadro com o texto inteiro antes da hora", () => {
  const { api, anime, tempo, filme, rodar } = mundo();
  const { lance, rascunho } = logComRascunho();
  assert.equal(api.revelar(rascunho), true); // o token: a revelação começa na primeira prosa
  assert.equal(rascunho.textContent, RASCUNHO); // voz e leitor de tela leem tudo desde o primeiro quadro
  rodar(lance, 1700);
  const { p1, p2, nome, mecanica } = trocarPeloFinal(lance, rascunho);
  assert.equal(api.revelar(lance), true); // o done continua de onde estava
  rodar(lance, 6000);
  assert.ok(filme[0].vistas <= 1, `1º quadro: ${filme[0].vistas} palavras à vista`);
  semPiscar(filme, "fluxo");
  const cheio = filme.find((q) => q.vistas === q.total);
  assert.ok(cheio && cheio.t - 1000 >= (cheio.total - 1) * 30, `texto inteiro só no fim da revelação (${cheio && cheio.t - 1000} ms)`);
  assert.ok(!mecanica.descendentes().some((n) => n.tagName === "span")); // a linha do motor: estado, na hora
  assert.equal(p1.childNodes.length, 1); // no fim os <span> saem e o parágrafo volta ao que o done desenhou
  assert.equal(p2.childNodes.length, 3);
  assert.equal(p2.childNodes[1], nome);
  assert.equal(api.revelar(lance), false); // revelado uma vez, não reencena
  assert.ok(anime.chamadas.every((a) => Object.keys(a.params).every((k) => ["opacity", "duration", "ease", "delay", "onComplete"].includes(k))));
  assert.equal(tempo.agora > 1000, true);
});

test("cartão 322: as linhas do motor saem do rascunho no done e a prosa continua da palavra em que estava, sem salto", () => {
  const { api, anime, tempo, rodar } = mundo();
  const { lance, rascunho } = logComRascunho();
  api.revelar(rascunho);
  rodar(lance, 1600); // ~20 palavras à vista: a linha do motor (4) e o começo da prosa
  // O que o jogador vê, contando também a linha do motor (no final ela fica em .mecanica, na hora).
  const tudo = () => quadro(lance, anime, tempo.agora).vistas;
  const antes = tudo();
  trocarPeloFinal(lance, rascunho);
  api.revelar(lance);
  const depois = tudo();
  assert.ok(depois >= antes && depois - antes <= 2, `no done: ${antes} → ${depois} palavras à vista`);
});

test("cartão 322: combate — rascunho e done no mesmo instante (depois do dado): a prosa começa já, sem esperar as linhas do motor", () => {
  const { api, anime } = mundo();
  const linhas = "Ataque: d20 14 + 3 = 17 contra defesa 12, acerta. Dano: 1d8 5 + 3 = 8. O boneco de treino fica com 4 de 12 PV.";
  const { lance, rascunho } = logComRascunho(linhas + "\n\n" + PROSA);
  api.revelar(rascunho); // token e done tratados juntos: o rascunho nem chega a ser pintado
  const final = finalDoDone();
  final.mecanica.append(el("li", "", linhas));
  trocarPeloFinal(lance, rascunho, final);
  assert.equal(api.revelar(lance), true);
  const { alvos, params } = anime.chamadas.at(-1);
  assert.equal(alvos[0].textContent.trim(), PROSA.split(" ")[0]);
  assert.equal(params.delay(alvos[0]), 0, "a 1ª palavra da prosa surge na hora");
  assert.equal(params.delay(alvos[1]), 30);
});

test("cartão 322: a palavra por vir nasce oculta no mesmo passo que a embrulha (nada depende do 1º quadro do Anime.js)", () => {
  const { api, anime } = mundo();
  const { rascunho } = logComRascunho();
  api.revelar(rascunho);
  const { alvos, params } = anime.chamadas[0];
  assert.equal(alvos.length, palavras(RASCUNHO));
  assert.deepEqual(Array.from(alvos.slice(0, 4), (s) => s.textContent), ["Zona: ", "corpo ", "→ ", "perto.\n\n"]);
  assert.deepEqual(Array.from(alvos.slice(0, 4), (s) => params.delay(s)), [0, 30, 60, 90]);
  assert.ok(alvos.every((s) => s.style.opacity === "0"), "toda palavra ainda por surgir já está em opacity 0");
  assert.equal(JSON.stringify(params.opacity.to), "1");
  assert.equal(params.duration(alvos[5]), 180);
});

test("cartão 322: o done que chega depois da revelação acabar não esconde nada (o final só troca no lugar)", () => {
  const { api, anime, filme, rodar, tempo } = mundo();
  const { lance, rascunho } = logComRascunho();
  api.revelar(rascunho);
  rodar(lance, 1000 + 3000); // o servidor valida por segundos; o rascunho já se revelou inteiro
  assert.equal(filme.at(-1).vistas, palavras(RASCUNHO));
  const { p1 } = trocarPeloFinal(lance, rascunho);
  assert.equal(api.revelar(lance), false);
  assert.equal(anime.chamadas.length, 1);
  assert.equal(p1.childNodes.length, 1); // nada ficou embrulhado nem oculto
  assert.equal(quadro(lance, anime, tempo.agora).vistas, quadro(lance, anime, tempo.agora).total);
});

test("cartão 322: final mais longo que o rascunho — as palavras novas surgem logo atrás da última, sem bloco", () => {
  const { api, filme, rodar } = mundo();
  const { lance, rascunho } = logComRascunho("Zona: corpo → perto.\n\nA névoa recua. O cais espera.");
  api.revelar(rascunho);
  rodar(lance, 1500);
  trocarPeloFinal(lance, rascunho);
  assert.equal(api.revelar(lance), true);
  rodar(lance, 6000);
  semPiscar(filme, "final maior");
  assert.equal(filme.at(-1).vistas, filme.at(-1).total);
});

test("cartão 322: streaming — cada pedaço cai no mesmo relógio, sem reesconder nem reencenar o que já apareceu", () => {
  const { api, filme, rodar } = mundo();
  const { lance, rascunho } = logComRascunho("");
  const pedacos = PROSA.match(/\S+\s*\S*\s*\S*\s*/g);
  pedacos.forEach((pedaco, i) => {
    rascunho.textContent += pedaco; // o que o app faz a cada token (os <span> do pedaço anterior saem)
    api.revelar(rascunho);
    rodar(lance, 1000 + (i + 1) * 40);
  });
  rodar(lance, 6000);
  semPiscar(filme, "streaming");
  assert.equal(filme.at(-1).vistas, palavras(PROSA));
  assert.equal(rascunho.childNodes.length, 1);
});

test("cartão 322: a troca (cena revisada) no meio continua o relógio; a recuperação recomeça a cena nova do zero", () => {
  const { api, anime, tempo, filme, rodar } = mundo();
  const { lance, rascunho } = logComRascunho("A névoa se move. A cena espera a sua próxima ação.");
  api.revelar(rascunho);
  rodar(lance, 1150);
  rascunho.textContent = PROSA; // troca: o texto que fica, no mesmo relógio
  api.revelar(rascunho);
  rodar(lance, 1300);
  semPiscar(filme, "troca");
  // A tentativa caiu (troca com rascunho): o app zera o lance; o 1º token da nova tentativa começa do zero.
  api.recomecar(rascunho);
  rascunho.textContent = PROSA;
  assert.equal(api.revelar(rascunho), true);
  assert.equal(quadro(lance, anime, tempo.agora).vistas, 0);
});

test("toque ou tecla no meio revela tudo na hora, e o done seguinte do lance não reencena", () => {
  for (const evento of ["pointerdown", "keydown"]) {
    const { api, anime, ouvintes, tempo } = mundo();
    const { lance, rascunho } = logComRascunho();
    api.revelar(rascunho);
    tempo.agora += 200;
    ouvintes[evento]();
    assert.equal(anime.chamadas[0].revertido, 1, evento);
    assert.equal(rascunho.childNodes.length, 1, evento);
    const { p1 } = trocarPeloFinal(lance, rascunho);
    assert.equal(api.revelar(lance), false, evento);
    assert.equal(anime.chamadas.length, 1, evento);
    assert.equal(p1.childNodes.length, 1, evento);
  }
});

test("movimento reduzido ou sem o Anime.js: texto inteiro de uma vez, e o done também não esconde nada", () => {
  for (const opcoes of [{ reduzido: true }, { semAnime: true }]) {
    const { api, anime } = mundo(opcoes);
    const { lance, rascunho } = logComRascunho();
    assert.equal(api.revelar(rascunho), false);
    assert.equal(rascunho.childNodes.length, 1);
    const { p1 } = trocarPeloFinal(lance, rascunho);
    assert.equal(api.revelar(lance), false, "o lance já entrou inteiro: o final não reencena");
    assert.equal(p1.childNodes.length, 1);
    if (anime) assert.equal(anime.chamadas.length, 0);
  }
  const { api } = mundo();
  assert.equal(api.revelar(null), false);
  assert.equal(api.revelar(el("p", "narrador", "Solto, fora da tela.")), false);
});

test("o \"pensando\" (nó sem prosa) não gasta a revelação do lance nem dispara o relógio", () => {
  const { api, anime, tempo } = mundo();
  const { lance, rascunho } = logComRascunho("");
  rascunho.className = "narrando";
  rascunho.textContent = "O narrador está escrevendo";
  assert.equal(api.revelar(rascunho), false);
  assert.equal(api.revelar(lance), false); // sem .prosa e o rascunho é .narrando: nada a revelar
  tempo.agora += 5000; // o relógio só começa quando a prosa aparece
  rascunho.className = "narrador";
  rascunho.textContent = PROSA;
  assert.equal(api.revelar(rascunho), true);
  assert.equal(anime.chamadas[0].params.delay(anime.chamadas[0].alvos[0]), 0);
});

test("a rede de segurança leva ao estado final se o quadro travar, e o lance fica revelado", () => {
  const { api, anime, relogios } = mundo();
  const { lance, rascunho } = logComRascunho();
  api.revelar(rascunho);
  assert.ok(relogios.at(-1).ms >= (palavras(RASCUNHO) - 1) * 30 + 180); // cobre a última palavra
  relogios.at(-1).fn();
  assert.equal(anime.chamadas[0].revertido, 1);
  assert.equal(rascunho.childNodes.length, 1);
  trocarPeloFinal(lance, rascunho);
  assert.equal(api.revelar(lance), false);
});

// --- app.js: os ganchos.
test("app.js: o rascunho (token, troca) e o final (done) passam pelo mesmo revelar do lance; a recuperação recomeça", () => {
  const corpo = (de, ate) => fonteApp.slice(fonteApp.indexOf(de), fonteApp.indexOf(ate, fonteApp.indexOf(de)));
  const token = corpo('} else if (event === "token") {', '} else if (event === "done")');
  assert.match(token, /atual\.textContent \+= data\.texto \|\| "";\n\s*voz\("rascunho", atual\.textContent\);\n\s*revelarLance\(atual, contexto\);/);
  const done = corpo("atual.replaceWith(renderizado);", "if (consequencias");
  assert.match(done, /^atual\.replaceWith\(renderizado\);\n\s*revelarLance\(contexto\.lance, contexto\);\n\s*$/);
  const recuperacao = corpo('} else if (event === "troca" && data.rascunho) {', "mostrarRecuperacao(atual);");
  assert.match(recuperacao, /rpgAnimar\.recomecar\(atual\)/);
  assert.match(recuperacao, /contexto\.parada = false;/);
  const troca = corpo('atual.textContent = semEmoji(data.texto || "");', "} else if");
  assert.match(troca, /revelarLance\(atual, contexto\);/);
  assert.equal((fonteApp.match(/rpgAnimar\.revelar\(/g) || []).length, 1); // só pelo revelarLance
  assert.equal((fonteApp.match(/revelarLance\(/g) || []).length, 4); // a definição + token, troca e done
  assert.doesNotMatch(fonteApp.slice(fonteApp.indexOf("function renderizarHistorico"), fonteApp.indexOf("function consequenciasDoTurno")), /revelar/);
  const turno = fonteApp.indexOf("// Nova ação: a fala do turno anterior para na hora.");
  assert.match(fonteApp.slice(turno, turno + 250), /voz\("parar"\);\n\s*prepararAnimacao\(\);/);
});

test("app.js: rascunho que entrou com o ajudante ainda baixando fica inteiro, e o done não o esconde para revelar", () => {
  const fonte = fonteApp.slice(fonteApp.indexOf("function revelarLance("), fonteApp.indexOf("async function lerEventos("));
  const chamadas = [];
  const janela = {};
  const ctx = { window: janela, rpgAnimar: { revelar: (n) => chamadas.push(n) } };
  vm.runInNewContext(fonte + ";this.revelarLance = revelarLance;", ctx);
  const contexto = {};
  ctx.revelarLance("rascunho", contexto); // o token chegou antes do animar.js
  janela.rpgAnimar = ctx.rpgAnimar; // o ajudante baixou durante a validação
  ctx.revelarLance("lance", contexto); // done
  assert.deepEqual(chamadas, []);
  const outro = {};
  ctx.revelarLance("rascunho", outro);
  ctx.revelarLance("lance", outro);
  assert.deepEqual(chamadas, ["rascunho", "lance"]);
});
