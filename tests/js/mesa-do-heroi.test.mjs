import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

// Cartões 153/156 (Quati, 24/12): a mesa do Farol, jogada com um herói da conta, deixava o cartão do Farol
// "Concluída" para o outro herói, que seguia em "concluir a primeira missão". A mesa conta só para o herói que sentou
// nela (o servidor manda o personagemId da conta na linha da mesa; tests/test_cartoes_153_156_farol_em_mesa.py).
const fonte = readFileSync(new URL("../../static/aventuras.js", import.meta.url), "utf8");
// Cartão 147: a sala própria do anfitrião (convidado dela até aceitar) já é a mesa dele, por isso o naMesa vem junto.
const naMesa = fonte.match(/const naMesa = [\s\S]*?;\n/)[0];
const doHeroi = fonte.match(/const doHeroi = [\s\S]*?;\n/)[0];
const estado = fonte.match(/function estado\(item, lista\) \{[\s\S]*?\n\}\n/)[0];

function tela(heroiDoTopo) {
  const ctx = { cidadePersonagemId: heroiDoTopo };
  vm.runInNewContext(`${naMesa}${doHeroi}${estado}this.doHeroi = doHeroi; this.estado = estado;`, ctx);
  return ctx;
}

const farol = { id: "farol-de-vespera", liberada: true };
const mesaVencida = (personagemId) => ({ mesa: { meuEstado: "aceito", estado: "encerrado", resultado: "vitoria", personagemId },
  aberta: false });

test("a mesa vencida conta para o herói que sentou nela", () => {
  const t = tela("heroi-1");
  const minhas = [mesaVencida("heroi-1")].filter(t.doHeroi);
  assert.equal(minhas.length, 1);
  assert.equal(t.estado(farol, minhas), "concluida");
});

test("a mesa do outro herói da conta não conclui o Farol do herói do topo", () => {
  const t = tela("heroi-2");
  const minhas = [mesaVencida("heroi-1")].filter(t.doHeroi);
  assert.equal(minhas.length, 0);
  assert.equal(t.estado(farol, minhas), "disponivel");
});

test("convite ainda não aceito não conta para herói nenhum", () => {
  const t = tela("heroi-1");
  assert.equal(t.doHeroi({ mesa: { meuEstado: "convidado", personagemId: "" } }), false);
});

test("a sala própria do anfitrião conta para o herói dele, mesmo antes do próprio aceite (cartão 147)", () => {
  const t = tela("heroi-1");
  assert.equal(t.doHeroi({ mesa: { meuEstado: "convidado", anfitriao: true, personagemId: "heroi-1" } }), true);
  assert.equal(t.doHeroi({ mesa: { meuEstado: "convidado", anfitriao: true, personagemId: "heroi-2" } }), false);
});

test("a partida solo segue contando pelo herói dela", () => {
  const t = tela("heroi-1");
  assert.equal(t.doHeroi({ solo: { personagemId: "heroi-1" } }), true);
  assert.equal(t.doHeroi({ solo: { personagemId: "heroi-2" } }), false);
});
