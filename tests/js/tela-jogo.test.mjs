// Fase 0 (plano de 15/12): as regras puras do painel de técnicas, iguais nos quatro modos.
import { test } from "node:test";
import assert from "node:assert/strict";

const { custoEmPe, textoDaTecnica, chaveDoDeck } = await import(new URL("../../static/tela-jogo.js", import.meta.url));

test("bug 6: o custo é o custoPe da API (o da Ficha e da cobrança), não um padrão de 2 PE", () => {
  assert.equal(custoEmPe({ circulo: 1, custoPe: 1 }), 1);
  assert.equal(custoEmPe({ circulo: 0, custoPe: 0 }), 0);
  assert.equal(custoEmPe({ circulo: 2, custoPe: 4 }), 4);
  assert.equal(custoEmPe(null), 0);
});

test("bug 2: a lista do deck vale para uma partida só", () => {
  assert.notEqual(chaveDoDeck("h1", "saga:a"), chaveDoDeck("h1", "saga:b"));
  assert.equal(chaveDoDeck("h1", "grupo:x"), chaveDoDeck("h1", "grupo:x"));
});

test("Usar escreve a técnica pelo nome, com alvo só quando ela ataca", () => {
  assert.equal(textoDaTecnica({ nome: "Raio de Gelo", modo: "ataque" }, "Lobo"), "Uso Raio de Gelo contra Lobo.");
  assert.equal(textoDaTecnica({ nome: "Toque Curativo", modo: "cura" }, "Lobo"), "Uso Toque Curativo.");
  assert.equal(textoDaTecnica({ nome: "Raio de Gelo", modo: "ataque" }, ""), "Uso Raio de Gelo.");
});

test("bug 4: a sincronização da mesa não redesenha a mochila igual (o detalhe aberto continua aberto)", async () => {
  const { criarDocumento } = await import("./dom-minimo.mjs");
  const document = criarDocumento();
  globalThis.document = document;
  let desenhos = 0;
  globalThis.window = { document, rpgInventario: { renderizar: () => { desenhos += 1; } } };
  const { atualizarPainel } = await import(new URL("../../static/tela-jogo.js", import.meta.url));
  const corpo = document.createElement("div");
  const tela = { querySelector: (sel) => (sel === "#grupo-painel-mochila" ? corpo : null) };
  const dados = (inventario) => ({ prefixo: "grupo", vitais: {}, inventario, mochila: { titulo: "Mochila", usar: () => {} } });
  atualizarPainel(tela, dados(["Poção de Cura"]));
  atualizarPainel(tela, dados(["Poção de Cura"]));
  assert.equal(desenhos, 1);
  atualizarPainel(tela, dados([]));
  assert.equal(desenhos, 2);
});

test("cartão 141: o Diário do grupo e do duelo é folha de livro, parágrafos no lugar de ul/li", async () => {
  const { criarDocumento } = await import("./dom-minimo.mjs");
  const document = criarDocumento();
  globalThis.document = document;
  globalThis.window = { document };
  const { atualizarPainel, diarioDoDuelo } = await import(new URL("../../static/tela-jogo.js", import.meta.url));
  const corpo = document.createElement("div");
  const tela = { querySelector: (sel) => (sel === "#grupo-painel-diario" ? corpo : null) };
  const tags = (no) => [no.tagName, ...no.children.flatMap(tags)];
  atualizarPainel(tela, { prefixo: "grupo", vitais: {}, diario: { pessoas: ["Dona Ilda"], pistas: ["Óleo na escada.", "Sal no chão."] } });
  assert.ok(!tags(corpo).some((t) => t === "UL" || t === "OL" || t === "LI"));
  const folhas = corpo.children.filter((n) => n.className === "diario-folha");
  assert.deepEqual(folhas.map((f) => f.children.map((p) => [p.tagName, p.textContent])),
    [[["P", "Dona Ilda"]], [["P", "Óleo na escada."], ["P", "Sal no chão."]]]);
  // Seção vazia continua um parágrafo discreto; o duelo usa a mesma folha.
  atualizarPainel(tela, { prefixo: "grupo", vitais: {}, diario: { pessoas: [], pistas: [] } });
  assert.deepEqual(corpo.children.filter((n) => n.tagName === "P").map((n) => n.className), ["muted", "muted"]);
  atualizarPainel(tela, { prefixo: "grupo", vitais: {}, diario: diarioDoDuelo({ mensagens: [] }) });
  assert.ok(!tags(corpo).some((t) => t === "UL" || t === "LI"));
});

test("bug 18: o duelo tem Diário, com a crônica (mais nova primeiro) e as regras", async () => {
  const { diarioDoDuelo, REGRAS_DO_DUELO } = await import(new URL("../../static/tela-jogo.js", import.meta.url));
  const d = diarioDoDuelo({ mensagens: [
    { papel: "jogador", texto: "Ataco" },
    { papel: "narrador", texto: "⚔️ Ataque: 15 vs CA 13 — acerto\n\nA lâmina corta." },
    { papel: "narrador", texto: "🛡️ Esquiva\nO golpe passa." },
  ] });
  assert.deepEqual(d.secoes[0].itens, ["🛡️ Esquiva", "⚔️ Ataque: 15 vs CA 13 — acerto"]);
  assert.equal(d.secoes[1].itens, REGRAS_DO_DUELO);
});

test("bug 17: as regras do duelo são procuradas dentro do #duelo (o grupo tem outra .duelo-regras)", async () => {
  const { readFile } = await import("node:fs/promises");
  const fonte = await readFile(new URL("../../static/duelo-tela.js", import.meta.url), "utf8");
  assert.ok(!/\$\("\.duelo-regras"\)/.test(fonte));
  assert.ok(fonte.includes('$("#duelo .duelo-regras")'));
});

test("bug 23: duelo e grupo trazem a faixa de Pausar/Parar da voz; a missão a pega de volta", async () => {
  const { readFile } = await import("node:fs/promises");
  const ler = (f) => readFile(new URL("../../static/" + f, import.meta.url), "utf8");
  assert.match(await ler("duelo-tela.js"), /form\.prepend\(faixa\)/);
  assert.match(await ler("grupo-ferramentas.js"), /\$\("#grupo-acao"\)\.prepend\(faixa\)/);
  assert.match(await ler("app.js"), /querySelector\("#acao"\)\.prepend\(document\.querySelector\("#voz-faixa"\)\)/);
});

// Cartão 378 (Auditoria 108, R34): a faixa do duelo no celular não tem botão Mapa (a missão não tem desde o cartão
// 285) e a aba Duelo não guarda o quadro tracejado do mapa que o duelo não tem.
test("cartão 378: a faixa e a aba Duelo não falam de mapa", async () => {
  const { criarDocumento, Elemento } = await import("./dom-minimo.mjs");
  const document = criarDocumento();
  globalThis.document = document;
  globalThis.window = { document, rpgAtivarAba: () => {} };
  // O que o DOM mínimo não tem e o montarPainel usa: inserir antes de um nó.
  Elemento.prototype.before ??= function (...nos) {
    const pai = this.parentNode;
    const adotados = pai._adotar(nos);
    pai.childNodes.splice(pai.childNodes.indexOf(this), 0, ...adotados);
  };
  Elemento.prototype.insertBefore ??= function (no, ref) { ref.before(no); return no; };
  const { montarPainel, atualizarPainel } = await import(new URL("../../static/tela-jogo.js", import.meta.url));
  const tela = document.createElement("section");
  const mesa = document.createElement("div");
  mesa.className = "mesa";
  const coluna = document.createElement("div");
  const ancora = document.createElement("form");
  coluna.append(ancora);
  mesa.append(coluna);
  tela.append(mesa);
  const busca = tela.querySelector.bind(tela);
  tela.querySelector = (sel) => (sel.startsWith(":scope") ? null : busca(sel));
  mesa.querySelector = (sel) => (sel.startsWith(":scope") ? null : Elemento.prototype.querySelector.call(mesa, sel));
  montarPainel(tela, { prefixo: "duelo", rotuloMissao: "Duelo", diario: true, ancora });
  const faixa = coluna.children.find((n) => n.className === "jogo-folhas");
  assert.deepEqual(faixa.children.map((b) => b.textContent), ["Duelo", "Mochila", "Árvore", "Diário"]);
  assert.ok(faixa.children.every((b) => b.dataset.folhaAba));
  const missao = document.createElement("div");
  const telaFalsa = { querySelector: (sel) => (sel === "#duelo-painel-missao .tj-missao" ? missao : null) };
  atualizarPainel(telaFalsa, { prefixo: "duelo", vitais: { vida: 10, vidaMax: 12 } });
  assert.ok(!/mapa/i.test(missao.textContent), missao.textContent);
  assert.match(missao.textContent, /Vida 10\/12/);
});

test("437 · custo ausente não vira 2 PE e o zero do truque é preservado", () => {
  assert.equal(custoEmPe({ nome: "Palavra de Rumo", custoPe: "0" }), 0);
  assert.equal(custoEmPe({ camada: 0 }), 0);
  assert.equal(custoEmPe({ nome: "Sem dados" }), null);
});
