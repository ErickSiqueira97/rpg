import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

// Cartão 279 (Sol, 26/12): o detalhe do Farol concluído listava "Passar pelo Guardião" e "Decidir o destino da caixa".
// A prévia agora guarda esses passos ("Por descobrir.", app/previa.py); concluída, a janela diz só que cada um foi
// cumprido, sem riscar um "Por descobrir." como se fosse o nome do passo. Antes de concluir, nada muda.
const fonte = readFileSync(new URL("../../static/aventuras.js", import.meta.url), "utf8");
const bloco = fonte.match(/function blocoDosObjetivos\(item\) \{[\s\S]*?\n\}\n/)[0];

function no(tag, classe, texto) {
  return { tag, classe, texto, filhos: [], dataset: {}, append(...f) { this.filhos.push(...f); }, setAttribute() {} };
}
function linhas(item) {
  const ctx = { no };
  vm.runInNewContext(`${bloco}this.blocoDosObjetivos = blocoDosObjetivos;`, ctx);
  const lista = ctx.blocoDosObjetivos(item).filhos.find((f) => f.tag === "ol");
  return lista.filhos.map((li) => ({ estado: li.dataset.estado, textos: li.filhos.map((f) => f.texto) }));
}
const etapas = [{ titulo: "Investigar o farol", estado: "" }, { titulo: "Por descobrir.", estado: "" }, { titulo: "Por descobrir.", estado: "" }];

test("concluída: o passo guardado diz 'Etapa cumprida', nunca 'Por descobrir.' riscado", () => {
  const l = linhas({ status: "concluida", etapas });
  assert.deepEqual(l.map((x) => x.estado), ["feita", "feita", "feita"]);
  assert.deepEqual(l[0].textos, ["✓", "Investigar o farol", " (cumprido)"]);
  for (const x of l.slice(1)) assert.deepEqual(x.textos, ["✓", "Etapa cumprida"]);
  assert.ok(!JSON.stringify(l).includes("Por descobrir"));
});

test("antes de concluir: o fluxo normal, com o 1º passo à vista e os outros por descobrir", () => {
  const l = linhas({ status: "disponivel", etapas });
  assert.deepEqual(l.map((x) => x.textos), [["1", "Investigar o farol"], ["2", "Por descobrir."], ["3", "Por descobrir."]]);
  assert.deepEqual(l.map((x) => x.estado), ["", "", ""]);
});

test("em andamento: o passo cumprido mostra o rótulo que o jogador já viveu", () => {
  const l = linhas({ status: "andamento", etapas: [{ titulo: "Causa do farol descoberta", estado: "feita" }, ...etapas.slice(1)] });
  assert.deepEqual(l[0].textos, ["✓", "Causa do farol descoberta", " (cumprido)"]);
  assert.deepEqual(l[1].textos, ["2", "Por descobrir."]);
});
