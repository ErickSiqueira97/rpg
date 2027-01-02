// Cartão 299: a subida da Torre é o componente master de missão (static/missao-tela.js), o mesmo do solo e da mesa,
// montado com o prefixo "torre-". A Torre só entra com dados (torre.js: mundoDaTorre, opcoesDaTorre): a prova do
// andar vira os marcos do painel Missão, o próximo passo vira a ideia, o selo é uma opção na luta, e no intervalo
// Seguir/Descansar/Recuar ficam na Cena com o Agir travado. O Diário guarda os andares vencidos.
import { test } from "node:test";
import assert from "node:assert/strict";
import { criarDocumento } from "./dom-minimo.mjs";
import { desenharTelaMissao, modeloDaMissao, montarTelaMissao } from "../../static/missao-tela.js";

const { mundoDaTorre, opcoesDaTorre, andaresVencidos, vistaDaTorre } = await import("../../static/torre.js");

const HEROI = { pv: 70, pvMax: 76, pe: 5, peMax: 6, pvTemp: 0, consumiveis: [] };
const PREMIOS = [{ andar: 1, runas: 3, pago: true }, { andar: 2, runas: 4, pago: false }, { andar: 3, runas: 5, pago: false }];
const MARCOS = [{ andar: 5, runas: 25, estado: "livre" }];

function prova(mecanica, passos, estado = "em_curso") {
  return { mecanica, titulo: "O Salão das Sentinelas", objetivo: "Passar pelas sentinelas sem ser visto", regra: "", estado,
    falhas: 0, falhasLimite: 2, passos, premio: 3 };
}

const furtividade = (feitos = []) => ({
  id: "s1", andar: 1, andarMaximo: 0, luta: true, etapa: "combate", heroi: HEROI, premios: PREMIOS, marcosTemporada: MARCOS,
  guardiao: { nome: "Arminho Gigante", vida: 6, vidaMax: 6, ca: 13, espera: true },
  prova: prova("furtividade", [{ id: "ronda", rotulo: "Passar pela ronda", feito: feitos.includes("ronda") },
    { id: "galeria", rotulo: "Cruzar a galeria iluminada", feito: feitos.includes("galeria") }]),
  mundo: { vida: 70, vidaMax: 76, pe: 5, peMax: 6, inimigos: [], condicoes: [] },
  narracao: "A porta de pedra da Torre se fecha atrás de você.", relato: [],
});

function tela(s) {
  const doc = criarDocumento();
  const host = doc.createElement("section");
  doc.body.append(host);
  montarTelaMissao(host, { prefixo: "torre-" });
  const modelo = modeloDaMissao({ titulo: "Torre Infinita", mundo: mundoDaTorre(s), extras: opcoesDaTorre(s), linhaDoTempo: andaresVencidos(s) });
  if (!s.luta) modelo.acao = { ...modelo.acao, habilitado: false, motivo: "Entre andares: siga, descanse ou recue." };
  desenharTelaMissao(host, modelo, {});
  return { host, modelo };
}

// O rótulo do botão (o primeiro span; a nota vem no <small>).
const rotulos = (host, sel) => host.querySelectorAll(sel + " .atalho").map((b) => b.querySelector("span").textContent);

test("andar 1: a prova é o painel Missão e o próximo passo é a ideia (sem golpe: o guardião espera)", () => {
  const { host, modelo } = tela(furtividade(["ronda"]));
  assert.equal(host.querySelector(".mt-objetivo").textContent, "Passar pelas sentinelas sem ser visto");
  assert.equal(modelo.cena.emCombate, false);
  assert.deepEqual(modelo.missao.marcos.map((m) => [m.rotulo, m.feito]),
    [["Passar pela ronda", true], ["Cruzar a galeria iluminada", false], ["Vencer o guardião", false]]);
  assert.deepEqual(modelo.opcoes.lista.map((o) => o.texto), ["Tento cruzar a galeria iluminada."]);
  assert.match(host.querySelector(".mt-lugar").textContent, /^Torre Infinita · 1º andar: O Salão das Sentinelas/);
  assert.equal(modelo.acao.habilitado, true);
});

test("andar 1 vencido escondido: o guardião que não te viu vira o golpe de surpresa, na Cena", () => {
  const s = { ...furtividade(["ronda", "galeria"]), guardiao: { nome: "Arminho Gigante", vida: 6, vidaMax: 6, ca: 13 },
    mundo: { vida: 70, vidaMax: 76, pe: 5, peMax: 6, condicoes: [], quando: "a chegada",
      inimigos: [{ nome: "Arminho Gigante", vida: 6, vidaMax: 6, torre: true, ativo: false, desprevenido: true }] } };
  s.prova.estado = "feita";
  const { host, modelo } = tela(s);
  assert.equal(modelo.cena.emCombate, false); // o critério do componente não muda
  assert.deepEqual(rotulos(host, ".mt-golpes"), ["Atacar de surpresa"]);
  assert.equal(host.querySelector(".mt-golpes").hidden, false);
  assert.equal(modelo.cena.lugar, "Torre Infinita · 1º andar: O Salão das Sentinelas");
});

test("andar 3: o selo é uma opção da luta, junto dos golpes do componente", () => {
  const s = { ...furtividade(), andar: 3, guardiao: { nome: "Lobo", vida: 20, vidaMax: 20, ca: 17 },
    prova: prova("selo", [{ id: "selo", rotulo: "Quebrar o selo", feito: false }]),
    mundo: { vida: 70, vidaMax: 76, pe: 5, peMax: 6, condicoes: [], inimigos: [{ nome: "Lobo", vida: 20, vidaMax: 20, ativo: true, torre: true }] } };
  const { host, modelo } = tela(s);
  assert.equal(modelo.opcoes.lugar, "cena");
  const golpes = rotulos(host, ".mt-golpes");
  assert.equal(golpes[0], "Quebrar o selo");
  assert.ok(golpes.some((r) => r.startsWith("Atacar")));
  assert.deepEqual(opcoesDaTorre({ ...s, prova: { ...s.prova, estado: "feita" } }), []);
});

test("intervalo: Seguir, Descansar e Recuar na Cena; o Agir trava; o Diário guarda os andares vencidos", () => {
  const s = { id: "s1", andar: 2, andarMaximo: 1, luta: false, etapa: "intervalo", heroi: HEROI, premios: PREMIOS,
    marcosTemporada: MARCOS, guardiao: { nome: "Corvo", vida: 9, vidaMax: 9, ca: 12, proximo: true }, prova: null, mundo: null,
    intervalo: { seguir: { pode: true, andar: 2, emRisco: [] }, descansar: { pode: true, ganho: { pv: 6, pe: 1 }, feito: false },
      recuar: { guarda: [], recorde: 1 } }, narracao: "", relato: ["⚔️ O Arminho Gigante cai."] };
  const { host, modelo } = tela(s);
  assert.deepEqual(rotulos(host, ".mt-golpes"), ["Seguir para o 2º andar", "Descansar", "Recuar e guardar"]);
  assert.equal(modelo.opcoes.lista[0].acao.tipo, "seguir");
  assert.equal(host.querySelector(".mt-agir").disabled, true);
  assert.equal(host.querySelector(".mt-motivo").textContent, "Entre andares: siga, descanse ou recue.");
  assert.deepEqual(andaresVencidos(s), ["1º andar vencido · 3 Runas"]);
  assert.ok(host.querySelector('[data-secao="linha"]').textContent.includes("1º andar vencido · 3 Runas"));
  assert.equal(vistaDaTorre(s), "Recorde nesta subida: 1º andar · Próximo marco: 5º andar (25 Runas) · Este andar paga 4 Runas");
});
