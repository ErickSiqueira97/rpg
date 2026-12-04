// Ajuste 1 (origem): trocar de origem tira o bônus da anterior e aplica só o da nova;
// o "Continuar" (bonusOrigemValido) nunca trava por bônus sobrando. Testa o código real do
// static/app.js: as funções e o listener do select são recortados do arquivo e rodados aqui.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");

function recortarFuncao(nome) {
  const inicio = fonte.indexOf("function " + nome + "(");
  assert.ok(inicio >= 0, "função " + nome + " não encontrada");
  let i = fonte.indexOf("{", inicio);
  let nivel = 0;
  for (; i < fonte.length; i += 1) {
    if (fonte[i] === "{") nivel += 1;
    else if (fonte[i] === "}") { nivel -= 1; if (nivel === 0) break; }
  }
  return fonte.slice(inicio, i + 1);
}

const linhaListener = fonte.split("\n").find((l) => l.startsWith('document.querySelector("#origem-id").addEventListener("change"'));

function montar() {
  const ouvintes = [];
  const campos = {
    "#origem-id": { value: "", addEventListener: (tipo, fn) => ouvintes.push(fn) },
    "#origem": { value: "" },
  };
  const document = { querySelector: (sel) => campos[sel] };
  const catalogo = {
    origens: [
      { id: "a", nome: "Origem A", atributos: ["forca", "vigor", "agilidade"] },
      { id: "b", nome: "Origem B", atributos: ["intelecto", "percepcao", "essencia"] },
    ],
  };
  const corpo = `
    let bonusOrigem = { forca: 2, agilidade: 1 };
    function atualizarPontos() {}
    function atualizarDicaVia() {}
    ${recortarFuncao("bonusOrigemValido")}
    ${recortarFuncao("sincronizarOrigem")}
    ${linhaListener}
    return {
      bonus: () => ({ ...bonusOrigem }),
      definirBonus: (b) => { bonusOrigem = b; },
      valido: () => bonusOrigemValido(),
      sincronizar: (manter) => sincronizarOrigem(manter),
    };`;
  const api = new Function("document", "catalogo", corpo)(document, catalogo);
  const trocar = (id) => {
    campos["#origem-id"].value = id;
    // O navegador chama o listener com o evento como 1º argumento.
    ouvintes.forEach((fn) => fn({ type: "change", target: campos["#origem-id"] }));
  };
  return { api, trocar, campos };
}

test("o listener do select existe e não repassa o evento como manterBonus", () => {
  assert.ok(linhaListener, "listener de #origem-id não encontrado");
  assert.match(linhaListener, /\(\) => sincronizarOrigem\(\)/);
});

test("origem A → B → A: atributos corretos e Continuar liberado em cada passo", () => {
  const { api, trocar, campos } = montar();
  trocar("a");
  // O jogador muda o bônus em A para Vigor +1.
  api.definirBonus({ forca: 2, vigor: 1 });
  assert.equal(api.valido(), true);

  trocar("b");
  assert.deepEqual(api.bonus(), { intelecto: 2, percepcao: 1 });
  assert.equal(api.bonus().vigor, undefined, "o Vigor +1 da origem A não pode sobrar");
  assert.equal(campos["#origem"].value, "Origem B");
  assert.equal(api.valido(), true);

  trocar("a");
  assert.deepEqual(api.bonus(), { forca: 2, vigor: 1 });
  assert.equal(api.valido(), true);
});

test("sincronizarOrigem(true) ainda guarda o bônus de uma sugestão pronta", () => {
  const { api, campos } = montar();
  campos["#origem-id"].value = "b";
  api.definirBonus({ intelecto: 1, percepcao: 1, essencia: 1 });
  api.sincronizar(true);
  assert.deepEqual(api.bonus(), { intelecto: 1, percepcao: 1, essencia: 1 });
  assert.equal(api.valido(), true);
});
