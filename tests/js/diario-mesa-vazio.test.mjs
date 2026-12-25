// Krampus sem spoiler (achado do Bambu): o Diário da mesa nascia preenchido com os portadores do segredo (os cinco
// elos da vila), porque toda pessoa só PRESENTE na cena entrava em "Pessoas". O servidor marca quem ainda não foi
// conhecido (conhecido: false, app/engine/npcs.py); o Diário deixa essa pessoa de fora até a mesa achar algo dela.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

// grupo-ferramentas.js importa por caminho absoluto (/static/...), que o node não resolve: a função é pura e sai do
// próprio arquivo, sem cópia.
const fonte = await readFile(new URL("../../static/grupo-ferramentas.js", import.meta.url), "utf8");
const corpo = fonte.match(/function diarioDaMesa\(mundo\) \{[\s\S]*?\n\}/);
assert.ok(corpo, "diarioDaMesa sumiu de static/grupo-ferramentas.js");
const diarioDaMesa = new Function("window", corpo[0] + "\nreturn diarioDaMesa;")({});

test("na abertura o Diário nasce vazio: quem só está na cena não é gente conhecida", () => {
  const d = diarioDaMesa({ npcs: [
    { nome: "Dona Celeste, a viúva do sineiro", presente: true, conhecido: false },
    { nome: "Bento Mó, o herdeiro do moleiro", presente: true, conhecido: false },
  ], pistas: [] });
  assert.deepEqual(d, { pessoas: [], pistas: [] });
});

test("depois de achar algo dela (o servidor tira a marca), a pessoa entra no Diário", () => {
  const d = diarioDaMesa({ npcs: [
    { nome: "Dona Celeste, a viúva do sineiro", presente: true },
    { nome: "Bento Mó, o herdeiro do moleiro", presente: true, conhecido: false },
    { nome: "Tia Lurdes", papel: "estalajadeira", presente: false },
  ], pistas: ["O badalo sumiu da capela."] });
  assert.deepEqual(d.pessoas, ["Dona Celeste, a viúva do sineiro · na cena", "Tia Lurdes · estalajadeira"]);
  assert.deepEqual(d.pistas, ["O badalo sumiu da capela."]);
});
