import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";
import { iniciar, limparParaFala } from "../../static/voz.js";

test("a fala separa palavras sem deixar pele, bandeira ou tecla", () => {
  assert.equal(limparParaFala("Íris🎲fala👍🏽 ⓘ 🇧🇷 1️⃣!"), "Íris fala!");
});

test("o retrato tem a mesma legenda na placa e no leitor de tela", () => {
  const { window } = montarTela(createRequire(import.meta.url), ["../../static/arte.js", "../../static/retrato.js"]);
  const carta = window.rpgRetrato.desenhar("neutro", "🎲 Íris◆d’Água 👍🏽 ⓘ", { nivel: 3 });
  assert.equal(carta.getAttribute("aria-label"), "Retrato de Íris d’Água, nível 3");
  assert.ok(carta.querySelectorAll("text").some((t) => t.textContent === "Íris d’Água"));
});

test("Ajustes exibe o nome limpo e mantém o valor que o aparelho reconhece", async (t) => {
  const name = "🔊 Microsoft Íris (Brasil)";
  const lista = { addEventListener() {}, replaceChildren(...itens) { this.itens = itens; } };
  const antigo = globalThis.document;
  t.after(() => { globalThis.document = antigo; });
  globalThis.document = {
    getElementById: (id) => id === "voz-escolha" ? lista : null,
    createElement: () => ({}),
  };
  const synth = { getVoices: () => [{ name, lang: "pt-BR" }] };
  await iniciar({ synth, Utterance: class {}, prefs: { fonte: "navegador", voz: name } });
  assert.equal(lista.itens[0].textContent, "Íris");
  assert.equal(lista.itens[0].value, name);
  assert.ok(lista.itens[0].selected);
});
