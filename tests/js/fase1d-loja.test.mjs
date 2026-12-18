// Fase 1d, bugs 10 e 11: detalhe do pergaminho com custo e aviso de Via (loja e mochila usam o mesmo corpo),
// armas de fogo novas na loja e no boneco.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window } = montarTela(require, ["../../static/inventario.js", "../../static/loja.js"]);
const P = window.rpgInventario.pecas;

test("bug 10: o detalhe do pergaminho mostra o custo e avisa a Via incompatível antes de estudar", () => {
  const aviso = "Esta técnica é da Via Fôlego Interior, e a Via do seu herói é outra: estudar gasta o pergaminho, mas a técnica não pode ser aprendida.";
  const partes = P.corpoItem({ nome: "Pergaminho: Dragão do Trovão", descricao: "Estudar revela a técnica.", avisoTecnica: aviso,
    atributos: [{ rotulo: "Ensina", valor: "Dragão do Trovão" }, { rotulo: "Custo", valor: "2 PE por uso; você paga 1 PE (reserva marcial)" }] }, []);
  const avisoNo = partes.find((p) => p.className === "inv-aviso");
  assert.equal(avisoNo.textContent, aviso);
  const dl = partes.find((p) => p.tagName === "DL");
  assert.match(dl.textContent, /Custo2 PE por uso; você paga 1 PE \(reserva marcial\)/);
  // Sem aviso (da própria Via): nada a mais.
  assert.ok(!P.corpoItem({ nome: "x", atributos: [] }, []).some((p) => p.className === "inv-aviso"));
});
