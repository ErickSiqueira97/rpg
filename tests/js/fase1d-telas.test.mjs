// Fase 1d (telas): rank com o mesmo nome em todas as telas, botão Ficha do hub e pós-partida só no fim da partida.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { Elemento, montarTela } from "./dom-minimo.mjs";
import { textoDoChip, valorDaLinha } from "../../static/rankings.js";
import * as entradaMissao from "../../static/entrada-missao.js";

const require = createRequire(import.meta.url);
const ler = (arquivo) => readFileSync(new URL("../../static/" + arquivo, import.meta.url), "utf8");

test("bug 4: o chip da liga, a linha do ranking e a pílula do hub usam o mesmo nome (posicaoNome)", () => {
  for (const nome of ["Recruta da Guilda III", "Recruta da Guilda II", "Andarilho da Bruma I", "Guardião das Fendas II"]) {
    const l = { liga: nome.split(" ")[0].toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""), posicaoNome: nome, fragmentos: 1 };
    assert.equal(textoDoChip(l), nome);
    assert.equal(valorDaLinha("liga", l), nome);
  }
  // Nenhum formatador curto de liga sobrou no front ("Recruta III").
  for (const arquivo of ["rankings.js", "rankings-entrada.js", "duelos.js", "pos-partida.js"]) {
    assert.ok(!ler(arquivo).includes("LIGA_CURTA"), arquivo);
  }
  assert.match(ler("rankings-entrada.js"), /pilula\.textContent = liga\.posicaoNome/);
});

test("bug 5: o botão Ficha do hub abre a ficha privada do herói, não o perfil público", () => {
  const js = ler("app.js");
  const i = js.indexOf('querySelector("#hub-perfil").addEventListener');
  assert.ok(i > 0);
  const bloco = js.slice(i, js.indexOf("});", i));
  assert.ok(bloco.includes("rpgFichaAventura("), bloco);
  assert.ok(!bloco.includes("perfilPersonagem"), bloco);
  // O perfil público continua alcançável pelo painel de Rankings.
  assert.ok(ler("rankings.js").includes("export function abrirPerfil") || ler("rankings.js").includes("export async function abrirPerfil"));
});

function montarEntrada() {
  const { window, document } = montarTela(require, []);
  const faixa = document.createElement("div"); faixa.id = "guilda-faixa";
  const pilula = document.createElement("button"); pilula.id = "hub-liga";
  document.body.append(faixa, pilula);
  const chamadas = [];
  const observadores = [];
  globalThis.IntersectionObserver = class { constructor(fn) { this.fn = fn; observadores.push(this); } observe() {} };
  globalThis.MutationObserver = class { observe() {} };
  globalThis.api = (url) => { chamadas.push(url); return new Promise(() => {}); };
  delete require.cache[require.resolve("../../static/rankings-entrada.js")];
  require("../../static/rankings-entrada.js");
  return { window, chamadas, observadores };
}

test("bug 8: a faixa do hub aparecer (ao fechar a ficha) não abre o pós-partida residual", () => {
  const { window, chamadas, observadores } = montarEntrada();
  observadores.forEach((o) => o.fn([{ isIntersecting: true }]));
  assert.deepEqual(chamadas, ["/api/rankings/eu"]);
  // No fim da partida, a tela do duelo pede o pós-partida.
  window.rpgRankings.posPartida();
  assert.deepEqual(chamadas, ["/api/rankings/eu", "/api/rankings/pos-partida"]);
  delete globalThis.api; delete globalThis.IntersectionObserver; delete globalThis.MutationObserver;
});

test("bug 8: o fim do duelo pede o pós-partida uma vez por duelo, não a cada redesenho", () => {
  const js = ler("duelo-tela.js");
  const i = js.indexOf("function renderizarFimDuelo");
  const bloco = js.slice(i, js.indexOf("\n  }\n", i));
  assert.match(bloco, /!posPartidaMostrado\.has\(d\.id\)/);
  assert.match(bloco, /posPartidaMostrado\.add\(d\.id\)/);
});

// ---------------------------------------------------------------- bugs 6 e 7: entrar numa missão ou num ato

const cota = () => montarTela(require, ["../../static/cota.js"]).window.rpgCota;
const entrada = () => entradaMissao;

// O DOM mínimo não tem irmão seguinte nem after(); só este arquivo precisa (cada arquivo roda no seu processo).
Object.defineProperty(Elemento.prototype, "nextElementSibling", {
  get() { if (!this.parentNode) return null; const irmaos = this.parentNode.children; return irmaos[irmaos.indexOf(this) + 1] || null; },
});
Elemento.prototype.after = function (no) {
  const pai = this.parentNode;
  if (!pai) return;
  const [novo] = pai._adotar([no]);
  pai.childNodes.splice(pai.childNodes.indexOf(this) + 1, 0, novo);
};

// aplicarCotaNoBotao do app.js, rodado de verdade no DOM mínimo.
function aplicarDoApp() {
  const js = ler("app.js");
  const i = js.indexOf("function aplicarCotaNoBotao(");
  const fonte = js.slice(i, js.indexOf("\n}\n", i) + 2);
  return new Function("document", fonte + "\nreturn aplicarCotaNoBotao;");
}

test("bug 6: com 40/40 turnos o botão de missão nova já vem desligado e com o motivo escrito", () => {
  const c = cota();
  const v = c.visivel({ usados: 3, limite: null, turnosIa: 40, turnosIaLimite: 40 });
  const motivo = c.motivoSemTurnos(v);
  assert.equal(motivo, "Sem turnos com narrador hoje (40 de 40). Eles renovam à meia-noite, horário de Brasília.");
  assert.ok(!motivo.includes("—"));
  assert.equal(c.motivoSemTurnos(c.visivel({ usados: 3, limite: 10 })), "");
  assert.equal(c.motivoSemTurnos(null), "");

  const { document } = montarTela(require, []);
  const aplicar = aplicarDoApp()(document);
  const caixa = document.createElement("div");
  const botao = document.createElement("button");
  botao.dataset.precisaTurno = "";
  caixa.append(botao);
  document.body.append(caixa);
  aplicar(botao, motivo);
  assert.equal(botao.disabled, true);
  const nota = botao.nextElementSibling;
  assert.ok(nota.classList.contains("motivo-sem-turno"));
  assert.equal(nota.textContent, motivo);
  assert.equal(botao.getAttribute("aria-describedby"), nota.id);
  // A cota renovou (o HUD chama de novo): liga e esconde o motivo.
  aplicar(botao, "");
  assert.equal(botao.disabled, false);
  assert.equal(nota.hidden, true);
  // "Continuar missão" não gasta turno: segue ligado.
  const continuar = document.createElement("button");
  caixa.append(continuar);
  aplicar(continuar, motivo);
  assert.equal(continuar.disabled, false);
  // Travado por outro motivo (missão bloqueada) continua desligado com a cota livre.
  botao.dataset.travado = "true";
  aplicar(botao, "");
  assert.equal(botao.disabled, true);
});

test("bug 6: a cota que muda redesenha os botões, e os botões de Jogar e do ato novo são marcados", () => {
  const js = ler("app.js");
  const hud = js.slice(js.indexOf("function atualizarHudTurnos("), js.indexOf("\n}\n", js.indexOf("function atualizarHudTurnos(")));
  assert.ok(hud.includes("aplicarCotaNosBotoes();"));
  assert.ok(js.includes('acao = { texto: "Jogar", aoClicar: () => jogarAto(proximo.roteiroId), precisaTurno: true }'));
  assert.ok(js.includes("if (!emAndamento) botao.dataset.precisaTurno"));
  assert.ok(ler("carrossel.js").includes("botao.dataset.precisaTurno"));
  assert.ok(ler("historias.js").includes("jogar.dataset.precisaTurno"));
});

test("bug 7: aviso quando o ato está acima do nível do herói", () => {
  const e = entrada();
  assert.equal(e.avisoDeNivel(2, 4),
    "Este ato é recomendado a partir do nível 4, e o seu herói está no nível 2. Os inimigos podem ser fortes demais para esse nível.");
  assert.equal(e.avisoDeNivel(4, 4), "");
  assert.equal(e.avisoDeNivel(5, 4), "");
  assert.equal(e.avisoDeNivel(1, null), "");
  assert.ok(e.avisoDeNivel(1, 3, true).startsWith("Esta missão é recomendada a partir do nível 3"));
  const js = ler("app.js");
  const entrar = js.slice(js.indexOf("async function entrarNoAto("), js.indexOf("\n}\n", js.indexOf("async function entrarNoAto(")));
  assert.ok(entrar.includes('confirmar: "Entrar mesmo assim"'));
  assert.ok(entrar.indexOf("avisoDeNivel") < entrar.indexOf("criarMissao"));
  assert.ok(entrar.indexOf("semTurnosHoje()") < entrar.indexOf("criarMissao"));
  // A missão avulsa avisa na mesma confirmação de "Preparar e iniciar".
  const clique = js.slice(js.indexOf('querySelector("#prep-iniciar").addEventListener'));
  assert.ok(clique.indexOf("avisoDeNivel(") < clique.indexOf("criarMissao("));
});

test("bug 7: ação longa (reiniciar o ato) mostra a etapa no botão e não aceita segundo clique", async () => {
  const e = entrada();
  const { document } = montarTela(require, []);
  const botao = document.createElement("button");
  botao.textContent = "Recomeçar a missão";
  const vistos = [];
  let soltar;
  const pronto = new Promise((r) => { soltar = r; });
  const corrida = e.ocupar(botao, "Recomeçando…", async (progresso) => {
    vistos.push(botao.textContent, botao.disabled, botao.getAttribute("aria-busy"));
    progresso("O mestre está narrando a abertura…");
    vistos.push(botao.textContent);
    await pronto;
    return "ok";
  });
  assert.equal(await e.ocupar(botao, "de novo", async () => "segundo"), undefined);
  soltar();
  assert.equal(await corrida, "ok");
  assert.deepEqual(vistos, ["Recomeçando…", true, "true", "O mestre está narrando a abertura…"]);
  assert.equal(botao.textContent, "Recomeçar a missão");
  assert.equal(botao.disabled, false);
  assert.equal(botao.getAttribute("aria-busy"), null);
  // Falha: o botão volta do mesmo jeito.
  await assert.rejects(e.ocupar(botao, "x", async () => { throw new Error("caiu"); }));
  assert.equal(botao.disabled, false);
  const js = ler("app.js");
  const recomecar = js.slice(js.indexOf('querySelector("#fim-recomecar").addEventListener'), js.indexOf("\n});\n", js.indexOf('querySelector("#fim-recomecar").addEventListener')));
  assert.ok(recomecar.includes('comEtapas(botao, "Recomeçando…"'));
  const etapas = js.slice(js.indexOf("async function comEtapas("), js.indexOf("\n}\n", js.indexOf("async function comEtapas(")));
  assert.ok(etapas.includes(".ocupar(botao, texto,") && etapas.includes("etapaDaCriacao = progresso"));
  const criar = js.slice(js.indexOf("async function criarMissao("), js.indexOf("\n}\n", js.indexOf("async function criarMissao(")));
  assert.ok(criar.includes('etapa("O mestre está narrando a abertura…")'));
});
