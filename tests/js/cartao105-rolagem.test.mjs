// Cartão 105 (desenho da Missão 19, decisões do Erick de 23/12): a rolagem em tela cheia tem só dois ritmos, Longa e
// Rápida, com faixas de duração do lance; quem nunca escolheu vê a Longa na 1ª rolagem da sessão e a Rápida nas outras.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { duracaoDoLance } from "../../static/mesa/temas.js";
import { RITMOS, PULO_MOSTRA } from "../../static/mesa/mesa-jogo.js";

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const appJs = fs.readFileSync(path.join(raiz, "static/app.js"), "utf-8");

test("faixas do lance: Longa 2,8–3,6 s e Rápida 0,9–1,4 s; o extra do tema só alarga o teto", () => {
  assert.deepEqual(duracaoDoLance("normal"), [2.8, 3.6]);
  assert.deepEqual(duracaoDoLance("rapido"), [0.9, 1.4]);
  assert.deepEqual(duracaoDoLance("rapido", 0.35), [0.9, 1.75]);
});

test("os dois ritmos se chamam Longa e Rápida; o palco fecha ~1.200 ms (Longa) e ~600 ms (Rápida) depois do resultado", () => {
  assert.equal(RITMOS.normal.nome, "Longa");
  assert.equal(RITMOS.rapido.nome, "Rápida");
  assert.equal(RITMOS.normal.destaque, 1200);
  assert.equal(RITMOS.rapido.destaque, 600);
  assert.equal(PULO_MOSTRA, 400, "o toque que pula mostra o resultado assente por 400 ms");
});

// As funções do app.js são globais de script: extrai o texto delas e roda num escopo com o estado do perfil.
function trecho(nome) {
  const ini = appJs.indexOf("function " + nome + "(");
  assert.ok(ini >= 0, nome + " existe no app.js");
  let i = appJs.indexOf("{", ini), prof = 0;
  for (; i < appJs.length; i++) {
    if (appJs[i] === "{") prof++;
    else if (appJs[i] === "}" && --prof === 0) break;
  }
  return appJs.slice(ini, i + 1);
}
function perfil({ escolhido, ritmo }) {
  const salvos = [];
  const corpo = `let ritmoMesa = ${JSON.stringify(ritmo)}, ritmoEscolhido = ${escolhido}, rolouNaSessao = false;
    const visualMesa = {}, somMesa = null, salvarSomMesa = () => {};
    function salvarRitmoMesa(r) { ritmoMesa = r; ritmoEscolhido = true; salvos.push(r); }
    ${trecho("ritmoDaRolagem")}\n${trecho("visualDaMesa")}\n${trecho("rolagemDoMenu")}
    return { visualDaMesa, rolagemDoMenu };`;
  return { ...new Function("salvos", corpo)(salvos), salvos };
}

test("quem nunca escolheu: Longa na 1ª rolagem da sessão, Rápida nas outras; o mapa não gasta a 1ª", () => {
  const p = perfil({ escolhido: false, ritmo: "normal" });
  assert.equal(p.visualDaMesa().ritmo, "normal", "o mapa lê o marcador sem contar como rolagem");
  assert.equal(p.visualDaMesa(true).ritmo, "normal");
  assert.equal(p.visualDaMesa(true).ritmo, "rapido");
  assert.equal(p.visualDaMesa(true).ritmo, "rapido");
});

test("quem escolheu fica no que escolheu; ⋯ → Rolagem troca entre as duas e guarda no perfil", () => {
  const p = perfil({ escolhido: true, ritmo: "normal" });
  assert.equal(p.visualDaMesa(true).ritmo, "normal");
  assert.equal(p.visualDaMesa(true).ritmo, "normal");
  const menu = p.rolagemDoMenu();
  assert.equal(menu.nome(), "Longa");
  menu.alternar();
  assert.deepEqual(p.salvos, ["rapido"]);
  assert.equal(menu.nome(), "Rápida");
  assert.equal(p.visualDaMesa(true).ritmo, "rapido");
});
