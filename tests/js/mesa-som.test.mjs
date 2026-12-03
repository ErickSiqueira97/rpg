// Som da mesa: nada toca antes do primeiro toque, mudo e volume 0 silenciam, arquivos pequenos.
import { test } from "node:test";
import assert from "node:assert/strict";
import { statSync } from "node:fs";
import { SONS, tocar, configurarSom, somAtual, ganhoDoVolume } from "../../static/mesa/som.js";

test("antes do primeiro toque nada toca", () => {
  assert.equal(somAtual().liberado, false);
  for (const nome of Object.keys(SONS)) assert.equal(tocar(nome), false);
});

test("volume do perfil vira ganho suave e mudo é guardado", () => {
  assert.equal(ganhoDoVolume(0), 0);
  assert.equal(ganhoDoVolume(100), 1);
  assert.equal(ganhoDoVolume(60), 0.36);
  assert.equal(ganhoDoVolume(150), 1);
  configurarSom({ volume: 30, mudo: true });
  assert.deepEqual(somAtual(), { volume: 30, mudo: true, liberado: false });
  configurarSom({ mudo: false });
  assert.equal(somAtual().mudo, false);
});

test("sons CC0 existem, são versionados e somam menos de 25 KB", () => {
  let total = 0;
  for (const url of Object.values(SONS)) {
    assert.match(url, /\.mp3\?v=\d+$/);
    total += statSync(new URL("../.." + url.split("?")[0], import.meta.url)).size;
  }
  assert.ok(total < 25_000, `${total} B`);
});
