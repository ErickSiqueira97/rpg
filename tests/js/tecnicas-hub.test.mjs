// Hub de Técnicas (static/tecnicas.js): carta com rótulo falado, fallback sem imagem, deck com limite,
// pôr e tirar com salvamento sozinho e reversão se a rede falhar, regra montada dos números do motor.
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { montarTela } from "./dom-minimo.mjs";

const require = createRequire(import.meta.url);
const { window, document } = montarTela(require, ["../../static/arte.js", "../../static/inventario.js", "../../static/tecnicas.js"]);
const { carta, quadroRegra, medalha, rotuloAria, textoBusca } = window.rpgTecnicas.pecas;

const regraAtaque = { atributo: "intelecto", atributoNome: "Intelecto", mod: 3, prof: 2, rolagem: "ataque", bonusAtaque: 5, cd: null,
  dados: { qtd: 3, lados: 6 }, fixo: 0, somaMod: true, media: 13, alvos: 1, dano: "frio" };
function tecnica(extra) {
  return Object.assign({
    id: "grimorio_raio_gelo", nome: "Raio de Gelo", via: "grimorio", viaNome: "Grimório", circulo: 1, modo: "ataque", modoNome: "Ataque",
    dano: "frio", fonte: "via", efeito: "3d6 + mod de dano frio (ataque contra a CA)", custo: "2 PE", estado: "aprendida", requisito: "",
    raridade: "incomum", raridadeNome: "Incomum", naipe: "espadas", tipo: "Ataque", tempo: "Ação", custoPe: 2, alcance: null,
    arte: { url: "/static/img/tecnicas/grimorio-raio-gelo", provisorio: "espada", todo: false }, situacao: "feito", nivelLiberado: null,
    regra: regraAtaque, descricao: "",
  }, extra || {});
}
function dados(extra) {
  return Object.assign({
    usaTecnicas: true, limiteDeck: 2, deck: [], nivel: 4, circuloMax: 2, viaId: "grimorio",
    tecnicas: [
      tecnica(),
      tecnica({ id: "grimorio_centelha", nome: "Centelha", circulo: 0, custoPe: 0, raridade: "comum", arte: { url: null, provisorio: "espada", todo: true } }),
      tecnica({ id: "grimorio_vida_falsa", nome: "Vida Falsa", modo: "vigor", naipe: "copas", tipo: "Suporte", dano: "",
        regra: { ...regraAtaque, rolagem: null, bonusAtaque: null, dados: { qtd: 2, lados: 4 }, fixo: 4, somaMod: false, media: 9 } }),
      tecnica({ id: "grimorio_relampago", nome: "Relâmpago Acorrentado", circulo: 2, estado: "descoberta", situacao: "pronto", fonte: "pergaminho", raridade: "epico" }),
    ],
    semPergaminho: [tecnica({ id: "magia_prender", nome: "Grilhão de Geada", estado: "sem_pergaminho", situacao: "sem_pergaminho", modo: "condicao", naipe: "ouros", tipo: "Magia" })],
    trilha: null, instrutores: [], fontes: [], habilidades: [],
  }, extra || {});
}
const espera = () => new Promise((r) => setTimeout(r, 0));
const texto = (no) => no.textContent;

test("carta tem rótulo falado com tipo, custo e estado", () => {
  const d = dados({ deck: ["grimorio_raio_gelo"] });
  const c = carta(d.tecnicas[0], d, { sel: null }, () => {});
  assert.equal(c.getAttribute("aria-label"), "Raio de Gelo, ataque, custo 2 PE, no deck");
  assert.equal(rotuloAria(d.tecnicas[1], d), "Centelha, ataque, truque, sem custo, aprendida");
  assert.match(texto(c), /Ataque: 3d6 \+ Int de frio/);
  assert.ok(c.querySelector("span.tec-cera"), "selo de cera do custo");
});

test("sem imagem: medalha com aro, losangos e naipe, e ícone provisório no lugar (nada quebrado)", () => {
  const m = medalha(tecnica({ arte: { url: null, provisorio: "escudo", todo: true }, naipe: "paus" }), 48);
  assert.equal(m.querySelector("img"), null);
  assert.ok(m.querySelector("svg.inv-aro"), "aro da raridade");
  assert.ok(m.querySelector("span.inv-pips"), "losangos");
  assert.equal(m.dataset.naipe, "paus");
  assert.equal(m.dataset.provisorio, "true");
});

test("imagem que falha vira o ícone provisório", () => {
  const m = medalha(tecnica(), 48, true);
  const img = m.querySelector("img");
  assert.ok(img && img.src.includes("grimorio-raio-gelo-64.webp"), "carrega na hora no detalhe");
  assert.equal(img.loading, "eager");
  img.dispatch("error");
  assert.equal(m.querySelector("img"), null);
  assert.ok(m.querySelector("svg.inv-icone"));
});

test("quadro de regra usa os números do motor (bônus, dados, média)", () => {
  const q = quadroRegra(tecnica());
  assert.match(texto(q), /Ataque: d20 \+5 \(Intelecto \+3, proficiência \+2\) contra a CA\./);
  assert.match(texto(q), /Acerto: 3d6 \+3 de dano frio/);
  assert.match(texto(q), /média 13/);
  assert.equal(q.querySelectorAll("span.tec-dado").length, 4); // d20 + 3 d6
  const vigor = quadroRegra(dados().tecnicas[2]);
  assert.match(texto(vigor), /Ganha 2d4 \+ 4 PV temporários/);
  assert.match(texto(vigor), /média 9/);
});

test("busca acha por nome, efeito e dado", () => {
  const t = tecnica();
  assert.ok(textoBusca(t).includes("raio de gelo"));
  assert.ok(textoBusca(t).includes("3d6"));
  assert.ok(textoBusca(t).includes("frio"));
});

function montarHub(d, acoes) {
  const host = document.createElement("section");
  document.body.append(host);
  window.rpgTecnicas.renderizar(host, d, acoes);
  return host;
}
function botaoDeck(host) {
  const det = host.querySelector("aside.tec-col-detalhe");
  return det.querySelectorAll("button.tec-botao").find((b) => /deck/.test(b.textContent));
}

test("pôr no deck salva sozinho; tirar também", async () => {
  const chamadas = [];
  const d = dados();
  const host = montarHub(d, { deck: async (ids) => { chamadas.push(ids); } });
  const b = botaoDeck(host);
  assert.equal(b.textContent, "Pôr no deck");
  b.click();
  await espera();
  assert.deepEqual(chamadas, [["grimorio_raio_gelo"]]);
  assert.equal(host.querySelector("span.tec-salvo").textContent, "salvo sozinho");
  const tirar = botaoDeck(host);
  assert.equal(tirar.textContent, "Tirar do deck");
  tirar.click();
  await espera();
  assert.deepEqual(chamadas[1], []);
});

// Desktop (painel fixo à direita): tocar numa carta mostra o detalhe dela no painel.
const comoDesktop = (fn) => async () => {
  window.matchMedia = () => ({ matches: true });
  try { await fn(); } finally { delete window.matchMedia; }
};

test("deck cheio: o botão fica desabilitado e nada é enviado", comoDesktop(async () => {
  const chamadas = [];
  const d = dados({ deck: ["grimorio_centelha", "grimorio_vida_falsa"] });
  const host = montarHub(d, { deck: async (ids) => { chamadas.push(ids); } });
  window.rpgTecnicas.renderizar(host, d, { deck: async (ids) => { chamadas.push(ids); } });
  // A primeira da mão vai para o detalhe; escolhe o Raio (fora do deck) pela grade.
  host.querySelector("button.tec-carta[data-id=\"grimorio_raio_gelo\"]").click();
  const b = botaoDeck(host);
  assert.equal(b.textContent, "Pôr no deck");
  assert.equal(b.disabled, true);
  assert.match(texto(host.querySelector("aside.tec-col-detalhe")), /Deck cheio \(2\/2\)/);
  assert.equal(host.querySelectorAll("li.tec-vaga").length, 2);
  assert.equal(chamadas.length, 0);
}));

test("falha de rede ao equipar: avisa e volta ao deck de antes", async () => {
  const avisos = [];
  const d = dados();
  const host = montarHub(d, {
    deck: async () => { throw new Error("sem conexão"); },
    avisar: (t, tipo) => avisos.push([t, tipo]),
  });
  botaoDeck(host).click();
  await espera();
  await espera();
  assert.deepEqual(d.deck, []);
  assert.equal(avisos.length, 1);
  assert.equal(avisos[0][1], "erro");
  assert.match(avisos[0][0], /voltou ao que era/);
  assert.equal(host.querySelector("span.tec-salvo").dataset.estado, "erro");
});

test("estados vazios: deck vazio, sem técnicas e sem Via", () => {
  const vazio = montarHub(dados());
  assert.match(texto(vazio), /Seu deck está vazio/);
  assert.equal(vazio.querySelectorAll("button.tec-vaga-livre").length, 2);
  assert.match(texto(vazio), /Este herói não tem Via/);
  const nada = montarHub(dados({ tecnicas: [], semPergaminho: [] }));
  assert.match(texto(nada), /Nenhuma técnica ainda/);
  const naoUsa = montarHub(dados({ usaTecnicas: false, tecnicas: [], semPergaminho: [] }));
  assert.match(texto(naoUsa), /não usa técnicas/);
});

test("filtros por tipo têm contagem e só a descoberta pronta pode ser aprendida", comoDesktop(() => {
  const host = montarHub(dados());
  const filtros = host.querySelectorAll("button.tec-filtro").map((b) => b.getAttribute("aria-label"));
  assert.deepEqual(filtros, ["Todas, 5 técnicas", "Ataque, 3 técnicas", "Defesa, 0 técnicas", "Magia, 1 técnica", "Suporte, 1 técnica"]);
  host.querySelector("button.tec-carta[data-id=\"grimorio_relampago\"]").click();
  const aprender = host.querySelector("aside.tec-col-detalhe").querySelectorAll("button.tec-botao").find((b) => b.textContent === "Aprender");
  assert.equal(aprender.disabled, false);
}));

test("sem gravura: cada técnica tem o seu glifo provisório (não a mesma espada)", () => {
  const golpe = medalha(tecnica({ id: "energia_golpe", arte: { url: null, provisorio: "raio", todo: true } }), 48);
  const explosao = medalha(tecnica({ id: "energia_explosao", arte: { url: null, provisorio: "explosao", todo: true } }), 48);
  const g = golpe.querySelector("svg.tec-glifo");
  const e = explosao.querySelector("svg.tec-glifo");
  assert.ok(g && e, "glifo desenhado na medalha");
  assert.equal(g.getAttribute("data-glifo"), "raio");
  assert.equal(e.getAttribute("data-glifo"), "explosao");
  assert.notEqual(g.querySelector("path").getAttribute("d"), e.querySelector("path").getAttribute("d"));
  assert.equal(golpe.dataset.provisorio, "true");
});

test("erro de rede em português, com Tentar de novo que manda o mesmo deck", async () => {
  const { mensagemErro } = window.rpgTecnicas;
  assert.equal(mensagemErro(new TypeError("Failed to fetch")), "Sem conexão. Tente de novo.");
  assert.equal(mensagemErro(new Error("NetworkError when attempting to fetch resource.")), "Sem conexão. Tente de novo.");
  assert.equal(mensagemErro(new Error("Deck cheio.")), "Deck cheio.");
  const avisos = [];
  const chamadas = [];
  let falhar = true;
  const d = dados();
  const host = montarHub(d, {
    deck: async (ids) => { chamadas.push(ids); if (falhar) throw new TypeError("Failed to fetch"); },
    avisar: (t) => avisos.push(t),
  });
  botaoDeck(host).click();
  await espera();
  await espera();
  assert.match(avisos[0], /^Sem conexão\. Tente de novo\./);
  assert.doesNotMatch(avisos[0], /Failed to fetch/);
  const de = host.querySelector("button.tec-tentar");
  assert.ok(de, "botão Tentar de novo ao lado de não salvou");
  falhar = false;
  de.click();
  await espera();
  await espera();
  assert.deepEqual(chamadas, [["grimorio_raio_gelo"], ["grimorio_raio_gelo"]]);
  assert.deepEqual(d.deck, ["grimorio_raio_gelo"]);
  assert.equal(host.querySelector("button.tec-tentar"), null);
});

test("carga das técnicas falhou: mensagem em português e Tentar de novo", () => {
  let recarregou = 0;
  const host = document.createElement("section");
  window.rpgTecnicas.renderizar(host, null, { erro: new TypeError("Failed to fetch"), recarregar: () => { recarregou += 1; } });
  assert.match(texto(host), /Sem conexão\. Tente de novo\./);
  host.querySelector("button.tec-tentar").click();
  assert.equal(recarregou, 1);
});

test("Fase 1d, bug 3: a carta do Folhear o Amanhã diz a leitura do d20 e que não tem dano", () => {
  const q = quadroRegra(tecnica({ id: "magia_adivinhacao", nome: "Folhear o Amanhã", modo: "utilidade", dano: "",
    regra: { ...regraAtaque, rolagem: "leitura", leituraClara: 8, bonusAtaque: null, dados: null, media: null, somaMod: false } }));
  assert.match(texto(q), /Leitura: d20\. Com 8 ou mais, a resposta vem clara e verdadeira; abaixo disso, vaga\. Sem dano\./);
  assert.doesNotMatch(texto(q), /\dd\d+ \+/);
  assert.equal(q.querySelectorAll("span.tec-dado").length, 0);
});
