// Reserva curta (decisão do Erick, 23/12/2026): na criação, Espadachim e Furioso (reserva "nenhuma") dizem que a
// reserva deles é curta, com e sem Via, sem prometer PE cheio. As outras classes seguem com a dica de antes.
// Testa o código real do static/app.js: atualizarDicaVia e as constantes são recortadas do arquivo e rodadas aqui.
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

const constantes = fonte.split("\n").filter((l) => l.startsWith("const DICA_RESERVA_CURTA_")).join("\n");

function dica(classe, via, sugerida) {
  const campos = {
    "#via-dica": { hidden: true, textContent: "" },
    "#via": { value: via },
    "#classe": { value: classe },
  };
  const document = { querySelector: (sel) => campos[sel] };
  const catalogo = {
    classes: [{ id: "espadachim", reserva: "nenhuma" }, { id: "furioso", reserva: "nenhuma" }, { id: "grimorista", reserva: "plena" }],
    vias: [{ id: "aura", nome: "Aura" }],
  };
  new Function("document", "catalogo", `${constantes}\n${recortarFuncao("atualizarDicaVia")}\natualizarDicaVia(${JSON.stringify(sugerida ? { viaSugerida: sugerida } : null)});`)(document, catalogo);
  return campos["#via-dica"];
}

test("a troca de classe atualiza a dica da Via", () => {
  assert.match(recortarFuncao("sincronizarClasse"), /atualizarDicaVia\(sugestaoAtual\)/);
});

for (const classe of ["espadachim", "furioso"]) {
  test(classe + " sem Via: reserva curta e as habilidades da classe na Ficha", () => {
    const p = dica(classe, "");
    assert.equal(p.hidden, false);
    assert.match(p.textContent, /reserva curta de PE/);
    assert.match(p.textContent, /1º círculo/);
    assert.match(p.textContent, /habilidades da classe, na Ficha/);
    assert.doesNotMatch(p.textContent, /para ganhar Pontos de Energia/);
  });

  test(classe + " com Via: a dica continua visível e diz que o PE é curto", () => {
    const p = dica(classe, "aura");
    assert.equal(p.hidden, false);
    assert.match(p.textContent, /^Reserva curta:/);
    assert.match(p.textContent, /1º círculo/);
  });
}

test("classe com reserva: a dica de antes, só sem Via", () => {
  const sem = dica("grimorista", "", "aura");
  assert.equal(sem.hidden, false);
  assert.equal(sem.textContent, "Classes marciais podem escolher uma Via para ganhar Pontos de Energia. Para esta ficha, Aura combina, mas Sem Via também vale.");
  assert.equal(dica("grimorista", "aura").hidden, true);
});
