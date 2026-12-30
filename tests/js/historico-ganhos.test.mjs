import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

test("311: o Histórico separa ganhos e não inventa Diamantes", () => {
  const fonte = readFileSync(new URL("../../static/aventuras.js", import.meta.url), "utf8");
  const bloco = fonte.match(/function ganhosDoHistorico\(ganhos\) \{[\s\S]*?\n\}/);
  assert.ok(bloco);
  const ganhos = vm.runInNewContext("(" + bloco[0] + ")");
  assert.deepEqual([...ganhos({ xp: 198, runas: 50, diamantes: 2 })], ["XP +198", "Runas +50", "Diamantes +2"]);
  assert.deepEqual([...ganhos({ xp: 0, diamantes: null })], ["XP +0"]);
  assert.deepEqual([...ganhos()], []);
});
