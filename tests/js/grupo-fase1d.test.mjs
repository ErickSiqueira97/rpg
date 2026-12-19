// Fase 1d (campanha em grupo): as contas de tela da mesa (static/grupo-estado.js), o pós-partida com o saldo já
// creditado (static/pos-partida.js) e as ligações em grupo.js, grupo-ferramentas.js e app.js.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { barraDaConclusao } from "../../static/pos-partida.js";
import * as estado from "../../static/grupo-estado.js";
const fonte = (nome) => readFileSync(new URL(`../../static/${nome}`, import.meta.url), "utf8");

const mesa = (rodadaGeral, ids, extra = {}) => ({ id: "g1", estado: "ativo", rodadaGeral, mensagens: ids.map((id) => ({ id })), ...extra });

test("bug 3: a resposta do polling mais velha que a tela é descartada", () => {
  const tela = mesa(5, [10, 11, 12]);
  assert.equal(estado.respostaVelha(tela, mesa(4, [10, 11])), true, "rodada anterior");
  assert.equal(estado.respostaVelha(tela, mesa(5, [10, 11])), true, "mesma rodada, crônica mais curta");
  assert.equal(estado.respostaVelha(tela, mesa(5, [10, 11, 12])), false, "igual");
  assert.equal(estado.respostaVelha(tela, mesa(6, [10, 11, 12, 13])), false, "mais nova");
  assert.equal(estado.respostaVelha(mesa(1, [], { estado: "encerrado" }), mesa(9, [1])), true, "estado anterior");
  assert.equal(estado.respostaVelha(tela, { ...mesa(1, []), id: "outra" }), false, "outra mesa não compara");
});

test("bug 3: o polling guarda a geração e não desenha a resposta que saiu antes de uma ação", () => {
  const g = fonte("grupo.js");
  const agendar = g.slice(g.indexOf("function agendar()"), g.indexOf("let estadoVisto"));
  assert.match(agendar, /const geracao = geracaoAplicada;/);
  assert.match(agendar, /if \(geracao !== geracaoAplicada\) return agendar\(\);/);
  assert.match(agendar, /respostaVelha\(mesaAtual, d\)/);
  assert.match(g, /function aplicar\(d\) \{\n {4}if \(!d\) return;\n {4}geracaoAplicada \+= 1;/);
});

test("bug 1: o marco pendente mostra o que falta", () => {
  assert.equal(estado.textoMarco({ feito: false, objetivo: "Chegar à Ponte Velha", falta: "um herói chegar à frente Ponte Velha" }),
    "☐ Chegar à Ponte Velha · falta: um herói chegar à frente Ponte Velha");
  assert.equal(estado.textoMarco({ feito: false, rotulo: "Ponte alcançada" }), "☐ Ponte alcançada");
  assert.match(fonte("grupo-ferramentas.js"), /textContent: m\.feito \? "✓ " \+ m\.rotulo : textoMarco\(m\)/);
});

test("bug 9: o Diário lê o diário da campanha, com as pistas mais novas primeiro", () => {
  const d = estado.diarioDaCampanha({ pessoas: ["Zuleica · guarda · na cena"], pistas: ["a", "b"] }, null);
  assert.deepEqual(d, { pessoas: ["Zuleica · guarda · na cena"], pistas: ["b", "a"] });
  assert.deepEqual(estado.diarioDaCampanha(null, { pessoas: ["x"], pistas: [] }), { pessoas: ["x"], pistas: [] });
  assert.match(fonte("grupo-ferramentas.js"), /diario: diarioDaMesa\(mundo, d\)/);
});

test("bug 13: quem jogou com você aparece com a conta e o herói rotulados", () => {
  assert.deepEqual(estado.rotuloParceiro({ usuario: "sasa", nome: "erick" }), { conta: "sasa", heroi: "Herói: erick" });
  assert.match(fonte("grupo.js"), /rotuloParceiro\(j\)\.conta/);
});

test("bug 5: a faixa de quem ficou sem turnos oferece pausar ou seguir sem a pessoa", () => {
  const aviso = estado.avisoSemTurnos({ semTurnos: [{ usuario: "sasa", nome: "Brisa" }], seguindoSem: [] });
  assert.equal(aviso.nomes, "sasa");
  assert.match(aviso.texto, /sasa ficou sem turnos hoje\. A rodada segue sem essa ação\./);
  assert.equal(estado.avisoSemTurnos({ semTurnos: [{ usuario: "sasa" }], seguindoSem: ["sasa"] }), null, "já decidiram seguir");
  assert.equal(estado.avisoSemTurnos({ semTurnos: [{ usuario: "sasa" }], pausa: { motivo: "sem_turnos" } }), null, "pausada");
  const g = fonte("grupo.js");
  assert.match(g, /post\("\/sem-turnos", \{ escolha: "pausar" \}\)/);
  assert.match(g, /post\("\/sem-turnos", \{ escolha: "seguir" \}\)/);
});

test("bug 7: a mesa pausada tem Retomar de onde parou (na mesa e na lista)", () => {
  const g = fonte("grupo.js");
  assert.match(g, /post\("\/retomar"\)/);
  assert.match(g, /botao\("Retomar de onde parou"/);
  assert.match(fonte("index.html"), /id="grupo-retomar"[^>]*>Retomar de onde parou</);
  // As contas da mesa vêm com o módulo da mesa (fora da primeira tela) e ficam em window.rpgGrupoEstado para grupo.js.
  assert.match(fonte("grupo-ferramentas.js"), /from "\/static\/grupo-estado\.js\?v=1"/);
  assert.ok(globalThis.rpgGrupoEstado && globalThis.rpgGrupoEstado.respostaVelha === estado.respostaVelha);
});

test("bug 12: o pós-partida desenha o saldo já creditado e só destaca o Fragmento que mudou", () => {
  const degrau = (fragmentos, nome = "Andarilho II") => ({ liga: "andarilho", posicaoNome: nome, fragmentos, fragmentosPorDivisao: 3 });
  const ganho = barraDaConclusao({ fragmentos: 1, antes: degrau(1), depois: degrau(2) });
  assert.deepEqual(ganho, { degrau: degrau(2), destaque: 1, tipo: "acende", mudouPosicao: false });
  const perda = barraDaConclusao({ fragmentos: -1, antes: degrau(2), depois: degrau(1) });
  assert.deepEqual([perda.degrau.fragmentos, perda.destaque, perda.tipo], [1, 1, "racha"]);
  const subiu = barraDaConclusao({ fragmentos: 1, subiu: "divisao", antes: degrau(2), depois: degrau(0, "Andarilho I") });
  assert.deepEqual([subiu.degrau.fragmentos, subiu.destaque, subiu.mudouPosicao], [0, null, true]);
  assert.doesNotMatch(fonte("pos-partida.js"), /pips\(p\.antes\)/);
});

test("bug 15: a mesa atualiza o topo (turnos, Diamantes, Runas e nível) a cada resposta", () => {
  assert.match(fonte("grupo.js"), /if \(window\.rpgTopo && d\.topo\) window\.rpgTopo\(d\.topo\);/);
  const app = fonte("app.js");
  const corpo = app.slice(app.indexOf("window.rpgTopo = (topo) =>"), app.indexOf("function renderizarHub"));
  assert.match(corpo, /mostrarCota\(topo\.cota\)/);
  assert.match(corpo, /rpgHudDiamantes\(topo\.diamantes\)/);
  assert.match(corpo, /cidadeData\.runas = topo\.runas/);
});

test("bug 14: remover avisa que a pessoa pode voltar pelo código com a sala aberta", () => {
  assert.match(fonte("grupo.js"), /Enquanto a sala estiver aberta, ela pode voltar pelo código\./);
});
