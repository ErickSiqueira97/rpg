// Anime.js Onda 1: o painel de recompensas (static/recompensa.js) e a cerimônia da subida de nível.
// O painel nasce inteiro no estado final; a cascata das linhas, a contagem do "+N" e a cerimônia vêm por cima, pelo
// ajudante (static/animar.js). O número que fica é sempre o do servidor: sem o ajudante, com movimento reduzido, no
// toque e num redesenho (lição do A1).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";
import { criarDocumento, Elemento } from "./dom-minimo.mjs";

const fonteRecompensa = await readFile(new URL("../../static/recompensa.js", import.meta.url), "utf8");
const fonteAnimar = await readFile(new URL("../../static/animar.js", import.meta.url), "utf8");

// O DOM mínimo não tem layout: "à vista" é estar pendurado no body.
Object.defineProperty(Elemento.prototype, "isConnected", {
  configurable: true,
  get() { let no = this; while (no.parentNode) no = no.parentNode; return no.tagName === "BODY"; },
});
Elemento.prototype.getClientRects = function () { return this.isConnected && !this.semLayout ? [{}] : []; };

const RECOMPENSA = {
  xp: { ganho: 70, antes: 250, total: 320, motivo: null },
  runas: { ganho: 30, saldo: 130 },
  diamantes: null,
  itens: [
    { nome: "um broquel", raridade: "comum", raridadeNome: "Comum", origem: "recompensa da missão", muda: "Defesa +1" },
    { nome: "a lâmina do Cervo", raridade: "epico", raridadeNome: "Épico", origem: "achado da conclusão", muda: "Dano +2" },
  ],
  nivel: { de: 1, para: 2, destravou: ["Vida máxima 9 → 15", "PE 2 → 3", "Técnicas de círculo 2 liberadas no catálogo"] },
  eco: ["Porque você poupou o vigia, a ponte segue aberta."],
  convite: null,
};

// Uma tela de missão de mentira: o host do painel e o HUD com a barra de XP. ajudante: "falso", "real" ou null.
function tela({ ajudante = "falso", reduzido = false, anime = null, comHud = true } = {}) {
  const document = criarDocumento();
  document.head = new Elemento(document, "head");
  document.querySelector = (sel) => document.body.querySelector(sel);
  document.querySelectorAll = (sel) => document.body.querySelectorAll(sel);
  const ouvintes = {};
  document.addEventListener = (tipo, fn) => { ouvintes[tipo] = fn; };
  const host = document.createElement("section");
  host.dataset.missao = "saga-1";
  document.body.append(host);
  let barra = null;
  if (comHud) {
    const linha = document.createElement("span");
    linha.className = "hud-linha-xp";
    barra = document.createElement("span");
    barra.className = "hud-cheio";
    linha.append(barra);
    document.body.append(linha);
  }
  const relogios = [];
  const window = { matchMedia: (q) => ({ matches: reduzido && q.includes("reduce") }), anime };
  const ctx = { window, document, matchMedia: window.matchMedia, Promise,
    setTimeout: (fn, ms) => { relogios.push({ fn, ms }); return relogios.length; },
    clearTimeout: (id) => { if (relogios[id - 1]) relogios[id - 1].fn = null; } };
  const chamadas = { cascata: [], contar: [], sequencia: [], encerrar: 0 };
  if (ajudante === "falso") {
    window.rpgAnimar = {
      cascata: (nos) => { chamadas.cascata.push([...nos]); return true; },
      contar: (de, ate, escrever, opcoes) => { escrever(ate); chamadas.contar.push({ de, ate, opcoes, escrever }); return de !== ate; },
      sequencia: (passos, teto) => { chamadas.sequencia.push({ passos, teto }); return true; },
      encerrarTodas: () => { chamadas.encerrar += 1; },
    };
  } else if (ajudante === "real") {
    vm.runInNewContext(fonteAnimar, ctx);
  }
  vm.runInNewContext(fonteRecompensa, ctx);
  return { window, document, host, barra, chamadas, ouvintes, relogios };
}

const textos = (host, classe) => host.querySelectorAll(classe).map((n) => n.textContent);

test("estado primeiro: sem o ajudante, o painel inteiro nasce de uma vez com os números do servidor", () => {
  const { window, host } = tela({ ajudante: null });
  window.rpgRecompensa.revelar(host, { ...RECOMPENSA, convite: "A Guilda quer você." });
  assert.deepEqual(textos(host, "strong.rec-valor"), ["+70", "+30"]);
  assert.deepEqual(textos(host, "strong.rec-item-nome"), ["um broquel", "a lâmina do Cervo"]);
  assert.equal(host.querySelector("strong.rec-nivel-titulo").textContent, "Nível 2!");
  assert.equal(host.querySelectorAll("ul.rec-nivel-lista li").length, 3);
  assert.equal(host.querySelector("div.rec-convite button").textContent, "Ver as missões do rank E"); // o botão não espera nada
});

// Cartão 106 (C-13, C-16): o fim da Prova abre com o selo do rank e o nome; um botão principal e o link do lobby.
test("cerimônia da Prova: selo do rank, nome do herói, um botão principal e o link de voltar", () => {
  const { window, host } = tela({ ajudante: null });
  window.rpgRecompensa.revelar(host, { ...RECOMPENSA, convite: "A Guilda quer você." }, { rank: "D", nome: "Ilsa Brasa" });
  assert.equal(host.children[0].className, "rec-cerimonia"); // a cerimônia vem antes das recompensas
  assert.equal(host.querySelector("span.rank-letra").textContent, "D");
  assert.equal(host.querySelector("h2.rec-cerimonia-nome").textContent, "Ilsa Brasa");
  assert.equal(host.querySelector("p.rec-cerimonia-linha").textContent, "Herói da Guilda — Rank D");
  const botoes = host.querySelectorAll("div.rec-convite button").map((b) => [b.className, b.textContent]);
  assert.deepEqual(botoes, [["botao-selo", "Ver as missões do rank D"], ["rec-cerimonia-lobby", "Voltar ao lobby"]]);
  assert.equal(host.querySelectorAll("p").filter((p) => p.textContent === "A Guilda quer você.").length, 0);
});

test("cascata das linhas ganhas, na ordem, e cada +N conta de 0 até o ganho do servidor junto da sua linha", () => {
  const { window, host, chamadas } = tela();
  window.rpgRecompensa.revelar(host, RECOMPENSA);
  assert.equal(chamadas.cascata.length, 1);
  const linhas = chamadas.cascata[0];
  assert.deepEqual(linhas.map((n) => n.className), ["rec-contador", "rec-contador", "rec-item", "rec-item"]);
  assert.ok(!linhas.some((n) => n.className === "rec-nivel")); // o nível é da cerimônia, não da cascata
  const contagens = chamadas.contar.filter((c) => c.de !== c.ate);
  assert.deepEqual(contagens.map((c) => [c.de, c.ate, c.opcoes.atraso]), [[0, 70, 0], [0, 30, 45]]);
  assert.deepEqual(textos(host, "strong.rec-valor"), ["+70", "+30"]); // o texto que fica é o final
});

test("cerimônia: uma sequência só, selo, barra de XP e pontos do servidor, nessa ordem e depois da cascata", () => {
  const { window, host, barra, chamadas } = tela();
  window.rpgRecompensa.revelar(host, RECOMPENSA);
  assert.equal(chamadas.sequencia.length, 1);
  const { passos, teto } = chamadas.sequencia[0];
  const [selo, barraXp, pontos] = passos;
  assert.equal(selo.alvos[0].className, "rec-nivel");
  assert.equal(barraXp.alvos[0], barra);
  assert.equal(barraXp.params.scaleX.from, 250 / 320); // de xp.antes a xp.total, os dois do servidor
  assert.ok(!("width" in barraXp.params)); // só transform/opacity
  assert.deepEqual([...pontos.alvos].map((li) => li.textContent), RECOMPENSA.nivel.destravou); // só acende o que o servidor deu
  assert.ok(selo.em >= 600 && selo.em < barraXp.em && barraXp.em < pontos.em); // a cascata (teto 600 ms) e depois em ordem
  assert.ok(teto >= pontos.em + 2 * 140 + 260);
  for (const p of passos) {
    for (const prop of Object.keys(p.params)) assert.ok(["opacity", "scale", "scaleX", "translateX", "duration", "ease", "delay"].includes(prop), prop);
  }
});

test("cerimônia sem HUD à vista: o passo da barra sai vazio e o resto segue", () => {
  const { window, host, chamadas } = tela({ comHud: false });
  window.rpgRecompensa.revelar(host, RECOMPENSA);
  const [, barraXp] = chamadas.sequencia[0].passos;
  assert.equal(barraXp.alvos.length, 0);
});

test("sem subida de nível não há cerimônia", () => {
  const { window, host, chamadas } = tela();
  window.rpgRecompensa.revelar(host, { ...RECOMPENSA, nivel: null });
  assert.equal(chamadas.sequencia.length, 0);
  assert.equal(chamadas.cascata.length, 1);
});

test("movimento reduzido: estado final na hora, nada se anima", () => {
  const { window, host, chamadas } = tela({ reduzido: true });
  window.rpgRecompensa.revelar(host, RECOMPENSA);
  assert.equal(chamadas.cascata.length + chamadas.sequencia.length, 0);
  assert.equal(chamadas.contar.length, 0);
  assert.deepEqual(textos(host, "strong.rec-valor"), ["+70", "+30"]);
});

test("lição do A1: o redesenho da mesma missão vem pronto, sem reencenar a correção", () => {
  const { window, host, chamadas } = tela();
  window.rpgRecompensa.revelar(host, RECOMPENSA);
  delete host.dataset.revelado; // o app.js faz isso quando world.recompensa muda
  window.rpgRecompensa.revelar(host, { ...RECOMPENSA, xp: { ganho: 55, antes: 250, total: 305 }, runas: { ganho: 20, saldo: 120 } });
  assert.equal(chamadas.cascata.length, 1);
  assert.equal(chamadas.sequencia.length, 1);
  assert.equal(chamadas.encerrar, 2); // a animação em curso termina antes de repintar
  assert.deepEqual(textos(host, "strong.rec-valor"), ["+55", "+20"]);
  host.dataset.missao = "saga-2"; // missão nova: anima de novo
  delete host.dataset.revelado;
  window.rpgRecompensa.revelar(host, RECOMPENSA);
  assert.equal(chamadas.cascata.length, 2);
});

// Com o ajudante de verdade e um motor falso: o toque leva tudo ao estado final do servidor, de uma vez.
function animeFalso() {
  const feitas = [];
  return {
    feitas,
    animate(alvos, params) { const a = { alvos, params, revertido: 0, revert() { this.revertido += 1; } }; feitas.push(a); return a; },
    createTimeline(params) {
      const l = { params, passos: [], revertido: 0, add(alvos, p, em) { this.passos.push({ alvos, p, em }); return this; }, revert() { this.revertido += 1; } };
      feitas.push(l);
      return l;
    },
  };
}

test("toque no meio: contagem, cascata e cerimônia caem no estado final do servidor", () => {
  const anime = animeFalso();
  const { window, host, ouvintes } = tela({ ajudante: "real", anime });
  window.rpgRecompensa.revelar(host, RECOMPENSA);
  assert.deepEqual(textos(host, "strong.rec-valor"), ["+0", "+0"]); // animando: a contagem parte do começo
  const contagem = anime.feitas.find((a) => a.params && a.params.onUpdate);
  contagem.alvos.n = 33;
  contagem.params.onUpdate();
  assert.equal(host.querySelector("strong.rec-valor").textContent, "+33");
  const linha = anime.feitas.find((a) => a.passos);
  assert.deepEqual(linha.passos.map((p) => p.alvos[0].className), ["rec-nivel", "hud-cheio", ""]);
  ouvintes.pointerdown();
  assert.deepEqual(textos(host, "strong.rec-valor"), ["+70", "+30"]);
  assert.ok(anime.feitas.every((a) => a.revertido === 1)); // nenhum estilo da animação sobra
});

test("ajudante sem o Anime.js (falhou a carga): o painel fica no estado final", () => {
  const { window, host } = tela({ ajudante: "real", anime: null });
  window.rpgRecompensa.revelar(host, RECOMPENSA);
  assert.deepEqual(textos(host, "strong.rec-valor"), ["+70", "+30"]);
});
