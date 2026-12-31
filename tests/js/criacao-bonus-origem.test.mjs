// Bônus da origem na etapa 4 da criação: o total nunca passa de +3 (+2 e +1, ou +1 em três atributos),
// a linha "Bônus da origem" diz quanto falta distribuir e o botão que levaria a +4 fica desativado.
// Roda o código real do static/app.js (funções e o listener dos botões [data-bonus] recortados do
// arquivo) sobre uma tela mínima com os seis atributos, tocando os botões como o jogador toca.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");

function recortarBloco(inicio) {
  assert.ok(inicio >= 0, "trecho não encontrado no static/app.js");
  let i = fonte.indexOf("{", inicio);
  let nivel = 0;
  for (; i < fonte.length; i += 1) {
    if (fonte[i] === "{") nivel += 1;
    else if (fonte[i] === "}") { nivel -= 1; if (nivel === 0) break; }
  }
  // Inclui o fechamento da chamada (por exemplo "});") quando o bloco é um listener.
  const fim = fonte.indexOf("\n", i);
  return fonte.slice(inicio, fim);
}

const recortarFuncao = (nome) => recortarBloco(fonte.indexOf("function " + nome + "("));
const listenerBonus = recortarBloco(fonte.indexOf('document.querySelectorAll("[data-bonus]").forEach((button) => {\n  button.addEventListener("click"'));

const NOMES = ["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"];

function montarTela() {
  const elemento = (extra = {}) => ({ textContent: "", hidden: true, disabled: false, title: "", dataset: {}, value: "", ...extra });
  const botoes = NOMES.map((nome) => {
    const ouvintes = [];
    return elemento({ dataset: { bonus: nome }, addEventListener: (tipo, fn) => ouvintes.push(fn), tocar: () => ouvintes.forEach((fn) => fn()) });
  });
  const entradas = Object.fromEntries(NOMES.map((nome, i) => [nome, elemento({ value: String([15, 14, 13, 12, 10, 8][i]) })]));
  const campos = {
    "#origem-id": elemento({ value: "erudito" }),
    "#origem": elemento(),
    "#pontos": elemento(),
    "#bonus-origem": elemento(),
    "#atributos-aviso": elemento(),
    "#pontos-dica": elemento(),
  };
  const document = {
    querySelector: (sel) => campos[sel] || null,
    querySelectorAll: (sel) => (sel === "[data-bonus]" ? botoes : []),
    getElementById: (id) => entradas[id],
  };
  const custos = { 8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 7, 15: 9 };
  const catalogo = {
    orcamentoAtributos: 27,
    custosAtributos: custos,
    origens: [{ id: "erudito", nome: "Erudito", atributos: ["intelecto", "percepcao", "essencia"] }],
  };
  const corpo = `
    let bonusOrigem = { intelecto: 2, percepcao: 1 };
    function invalidarRevisao() {}
    function avisarAtributoDaClasse() {}
    function atualizarDicaVia() {}
    ${recortarFuncao("atributos")}
    ${recortarFuncao("custoCompra")}
    ${fonte.match(/^const BONUS_ORIGEM_TOTAL = \d+;$/m)[0]}
    ${recortarFuncao("somaBonusOrigem")}
    ${recortarFuncao("proximoBonusOrigem")}
    ${recortarFuncao("textoBonusOrigem")}
    ${recortarFuncao("bonusOrigemValido")}
    ${recortarFuncao("atualizarPontos")}
    ${listenerBonus}
    atualizarPontos();
    return { bonus: () => ({ ...bonusOrigem }), valido: () => bonusOrigemValido(), definir: (b) => { bonusOrigem = b; atualizarPontos(); } };`;
  const api = new Function("document", "catalogo", corpo)(document, catalogo);
  const botao = (nome) => botoes[NOMES.indexOf(nome)];
  const soma = () => Object.values(api.bonus()).reduce((s, v) => s + v, 0);
  return { api, botao, campos, soma };
}

test("padrão +2 e +1: total +3, a linha diz que está distribuído e o Continuar libera", () => {
  const { api, botao, campos, soma } = montarTela();
  assert.deepEqual(api.bonus(), { intelecto: 2, percepcao: 1 });
  assert.equal(soma(), 3);
  assert.equal(api.valido(), true);
  assert.equal(campos["#bonus-origem"].textContent, "Bônus da origem: +3 distribuído.");
  assert.equal(botao("intelecto").textContent, "+2");
  assert.equal(botao("percepcao").textContent, "+1");
  assert.equal(campos["#atributos-aviso"].hidden, true);
});

test("o +4 não monta: com +2 e +1, o terceiro atributo fica desativado e o toque não soma", () => {
  const { api, botao, campos, soma } = montarTela();
  assert.equal(botao("essencia").disabled, true, "o terceiro atributo levaria a +4");
  assert.match(botao("essencia").title, /já soma \+3/);
  botao("essencia").tocar();
  assert.deepEqual(api.bonus(), { intelecto: 2, percepcao: 1 });
  assert.equal(soma(), 3);
  assert.equal(botao("essencia").textContent, "+0");
  assert.equal(campos["#bonus-origem"].textContent, "Bônus da origem: +3 distribuído.");
  // Fora da origem o botão segue desativado, como antes.
  assert.equal(botao("forca").disabled, true);
});

test("padrão +1 em três: tirar o +2, somar +1 nos três e nenhum passo passa de +3", () => {
  const { api, botao, campos, soma } = montarTela();
  botao("intelecto").tocar(); // +2 → 0
  assert.deepEqual(api.bonus(), { percepcao: 1 });
  assert.equal(campos["#bonus-origem"].textContent, "Bônus da origem: falta distribuir +2 de +3.");
  assert.equal(api.valido(), false);
  assert.equal(botao("essencia").disabled, false);
  botao("essencia").tocar(); // 0 → +1
  assert.equal(campos["#bonus-origem"].textContent, "Bônus da origem: falta distribuir +1 de +3.");
  botao("intelecto").tocar(); // 0 → +1
  assert.deepEqual(api.bonus(), { percepcao: 1, essencia: 1, intelecto: 1 });
  assert.equal(soma(), 3);
  assert.equal(api.valido(), true);
  assert.equal(campos["#bonus-origem"].textContent, "Bônus da origem: +3 distribuído.");
  // Com +1 nos três, subir um deles para +2 daria +4: o atributo volta a 0 e faltam +1.
  botao("percepcao").tocar();
  assert.deepEqual(api.bonus(), { essencia: 1, intelecto: 1 });
  assert.ok(soma() <= 3);
  assert.equal(campos["#bonus-origem"].textContent, "Bônus da origem: falta distribuir +1 de +3.");
});

test("em toda sequência de toques o total fica em no máximo +3", () => {
  const { api, botao, soma } = montarTela();
  const daOrigem = ["intelecto", "percepcao", "essencia"];
  for (let i = 0; i < 200; i += 1) {
    botao(daOrigem[(i * 7 + (i >> 2)) % 3]).tocar();
    assert.ok(soma() <= 3, "passou de +3: " + JSON.stringify(api.bonus()));
    const valores = Object.values(api.bonus()).sort((a, b) => b - a).join(",");
    if (soma() === 3) assert.ok(valores === "2,1" || valores === "1,1,1", valores);
  }
});

test("rascunho antigo com +2/+1/+1 aparece como passou de +3 e bloqueia o Continuar", () => {
  const { api, campos } = montarTela();
  api.definir({ intelecto: 2, percepcao: 1, essencia: 1 });
  assert.equal(api.valido(), false);
  assert.equal(campos["#bonus-origem"].textContent, "Bônus da origem: passou de +3; tire +1.");
  assert.equal(campos["#atributos-aviso"].hidden, false);
  assert.equal(campos["#atributos-aviso"].dataset.grave, "true");
});
