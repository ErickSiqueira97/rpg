// Achado jogando em 30/12 (frente da Árvore): a técnica que já é do herói ainda mostrava "Aprender · 1 ponto" na carta,
// como se faltasse aprender. Agora a linha diz "já aprendida"; o custo só aparece no que falta aprender. Roda o método
// de verdade da Teia (static/arvore.js) numa VM, com um DOM de mentira.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const fonte = await readFile(new URL("../../static/arvore.js", import.meta.url), "utf8");
const no = (tag) => ({ tag, filhos: [], dataset: {}, append(...f) { this.filhos.push(...f); }, setAttribute() {} });
const documento = { createElement: no, createElementNS: (_, tag) => no(tag), createTextNode: (t) => ({ textContent: t, filhos: [] }) };
const contexto = { window: {}, document: documento, matchMedia: () => ({ matches: false }), console };
vm.createContext(contexto);
vm.runInContext(fonte.replace(/^export /gm, "") + "\nglobalThis.Teia = Teia;", contexto);

const linhasDosNumeros = (estado) => {
  const t = Object.create(contexto.Teia.prototype);
  t.dados = { usaTecnicas: false, mestres: [] };
  t.o = { modo: "progredir" };
  t.topoDaCarta = () => no("div");
  t.arteDaCarta = () => no("div");
  t.semTecnicas = () => "";
  const n = { nome: "Golpe Certo", troncoNome: "Energia", galhoNome: "Golpe", camadaNome: "I — Entrada", estado, efeito: "x",
    custoPe: 0, circulo: 1, custo: 1, faltas: [] };
  const dl = t.conteudoDaCarta(n).find((p) => p.tag === "dl");
  return Object.fromEntries(dl.filhos.map((div) => [div.filhos[0].textContent, div.filhos[1].textContent]));
};

test("arvore.js: técnica já sua diz 'já aprendida', não 'Aprender · 1 ponto'", () => {
  for (const estado of ["aceso", "heranca", "concedida"]) assert.equal(linhasDosNumeros(estado).Aprender, "já aprendida", estado);
});

test("arvore.js: o que falta aprender segue mostrando o custo em pontos", () => {
  for (const estado of ["disponivel", "travado", "caminho"]) assert.equal(linhasDosNumeros(estado).Aprender, "1 ponto", estado);
});
