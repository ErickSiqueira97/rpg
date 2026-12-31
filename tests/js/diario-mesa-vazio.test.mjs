// Krampus sem spoiler (achado do Bambu): o Diário da mesa nascia preenchido com os portadores do segredo (os cinco
// elos da vila), porque toda pessoa só PRESENTE na cena entrava em "Pessoas". O servidor marca quem ainda não foi
// conhecido (conhecido: false, app/engine/npcs.py); o Diário deixa essa pessoa de fora até a mesa achar algo dela.
// Cartão 375: o Diário é o do componente único (static/missao-tela.js), o mesmo no solo e na mesa.
import { test } from "node:test";
import assert from "node:assert/strict";
import { diarioDaMissao } from "../../static/missao-tela.js";

const secao = (mundo, id) => (diarioDaMissao(mundo).find((s) => s.id === id) || { itens: [] }).itens;

test("na abertura o Diário nasce vazio: quem só está na cena não é gente conhecida", () => {
  const mundo = { npcs: [
    { nome: "Dona Celeste, a viúva do sineiro", presente: true, conhecido: false },
    { nome: "Bento Mó, o herdeiro do moleiro", presente: true, conhecido: false },
  ], pistas: [] };
  assert.deepEqual(secao(mundo, "pessoas"), []);
  assert.deepEqual(secao(mundo, "pistas"), []);
});

test("depois de achar algo dela (o servidor tira a marca), a pessoa entra no Diário", () => {
  const mundo = { npcs: [
    { nome: "Dona Celeste, a viúva do sineiro", presente: true },
    { nome: "Bento Mó, o herdeiro do moleiro", presente: true, conhecido: false },
    { nome: "Tia Lurdes", papel: "estalajadeira", presente: false },
  ], pistas: ["O badalo sumiu da capela."] };
  assert.deepEqual(secao(mundo, "pessoas"), ["Dona Celeste, a viúva do sineiro · na cena", "Tia Lurdes · estalajadeira"]);
  assert.deepEqual(secao(mundo, "pistas"), ["O badalo sumiu da capela."]);
});
