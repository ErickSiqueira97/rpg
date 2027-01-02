// Cartão 323 (D6 do playtest do Quati, 29/12): na mesa em grupo, o PV e o resultado do golpe apareciam ANTES de o dado
// rolar ("As Provas dos Novatos", rodadas 6 e 7: Severino 27→18 e o herói 13→8→0 com a rolagem ainda pendente).
// Causa: static/grupo.js, renderizar(d), pintava o PV de depois da rodada na hora; só a cena do narrador esperava a fila
// do dado. Este teste roda o renderizar/encenar DE VERDADE (extraídos do grupo.js, com um DOM falso e o dado segurado)
// e confere, quadro a quadro, que nada do resultado está na tela antes de a última rolagem terminar.
// GRUPO_JS=<caminho> roda o mesmo teste contra outra versão (a da main falha: é a prova do defeito).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as componente from "../../static/missao-tela.js";

const fonte = readFileSync(process.env.GRUPO_JS || new URL("../../static/grupo.js", import.meta.url), "utf8");

// Corpo de "function nome(" até a chave que fecha (as chaves dos textos do grupo.js são equilibradas).
function funcao(nome) {
  const a = fonte.search(new RegExp("\\n\\s+(async )?function " + nome + "\\("));
  if (a < 0) return "";
  let i = fonte.indexOf("{", fonte.indexOf("(", a));
  for (let fundo = 0; ; i += 1) {
    if (fonte[i] === "{") fundo += 1;
    else if (fonte[i] === "}" && --fundo === 0) return fonte.slice(a, i + 1);
  }
}

// DOM falso: o bastante para o renderizar (texto, filhos, hidden, dataset) e nada de layout.
class No {
  constructor(tag = "div") {
    Object.assign(this, { tag, filhos: [], dataset: {}, style: {}, hidden: false, textContent: "", className: "", pai: null });
    this.classList = { toggle() {}, add() {}, remove() {} };
  }
  append(...nos) { for (const n of nos) { if (n && typeof n === "object") { n.pai = this; this.filhos.push(n); } } }
  replaceChildren(...nos) { this.filhos = []; this.append(...nos); }
  remove() { if (this.pai) this.pai.filhos = this.pai.filhos.filter((n) => n !== this); }
  get firstChild() { return this.filhos[0] || null; }
  get childNodes() { return this.filhos; }
  setAttribute() {} removeAttribute() {} toggleAttribute() {} addEventListener() {} scrollIntoView() {} focus() {}
  getAttribute() { return null; }
}
// O que um jogador lê ali: o texto do nó e dos filhos, pulando o que está escondido.
function lido(no) {
  if (!no || no.hidden) return "";
  return [no.textContent, ...no.filhos.map(lido)].filter(Boolean).join(" ");
}

function montar() {
  const nos = new Map();
  const $ = (sel) => { if (!nos.has(sel)) nos.set(sel, new No()); return nos.get(sel); };
  const tela = { hud: [], topo: [], ferramentas: [], modelo: null };
  // Cartão 375: a partida da mesa é desenhada pelo componente único; o modelo real (o que vai para a tela) é o que se lê.
  const mt = { ...componente, desenharTelaMissao: (_host, modelo) => { tela.modelo = modelo; } };
  const window = {
    rpgMedidorHud: (_tipo, rotulo, valor, max) => Object.assign(new No(), { textContent: rotulo + " " + valor + "/" + max }),
    rpgDesenharCombate: (host, mundo) => {
      host.hidden = false;
      host.replaceChildren(...(mundo.inimigos || []).map((i) => Object.assign(new No(), { textContent: i.nome + " " + i.vida + "/" + i.vidaMax + " PV" })));
    },
    rpgCarregarHudMissao: () => Promise.resolve({
      ligar() {}, pe() {}, contexto() {}, turnos() {}, semTurnos() {},
      atualizar: (v) => tela.hud.push(v.vida),
    }),
    rpgTopoDaMesa: (topo) => tela.topo.push(topo.xp),
  };
  const document = { createElement: (tag) => new No(tag), title: "", activeElement: null };
  const lances = [];
  const mesaModulo = { jogarPedido: () => new Promise((soltar) => lances.push(soltar)) };
  const nomes = ["renderizar", "encenar", "rolagemChegando", "vistaDaRodada", "rolagensDaRodada", "desenharPartida", "textoDoFim",
    "eventosDaTela", "escreverNoCampo",
    "desenharCombateDaMesa", "hudMesa", "acoesHudMesa", "ordemDaMesa", "minhaUltimaAcao", "participantesMesa",
    "marcarHomonimos", "quem", "el", "estadoDoPronto", "que", "fimAmigos", "avisoSalaFechada",
    // Cartão 447: a virada de estado, a crônica e o isolamento dos blocos saíram do renderizar.
    "virarEstado", "cronica", "bloco"];
  const codigo = `
    let dadosNaFila = 0, mesaNaTela = null, mesaVista = null, filaDados = Promise.resolve(), desenhos = 0, estadoVisto = "",
      ultimaMensagem = 0, falhasNoDesenho = 0, mesaAtual = null, homonimos = new Map(), hudMesaLigado = false, semTurnosAvisado = "", lerCenas = true, pistasTodasAbertas = false;
    const mensagensVistas = new Set(), narracoesVistas = new Set(), hudMemoria = {}, vistasAgora = [];
    const ROTULO_ECO = {}, enviandoAcao = false, ferramentasModulo = null;
    const acao = () => {}, aplicar = () => {}, post = () => {}, enviarAcao = () => {}, narrar = () => {}, pausar = () => {},
      retomar = () => {}, sozinho = () => {}, trocarFrente = () => {};
    const revelarCena = () => {}, say = () => {}, saguao = () => {}, vistas = () => vistasAgora;
    const marcarVista = (id) => vistasAgora.push(id);
    const ferramentas = (d) => tela.ferramentas.push(d.meuMundo && d.meuMundo.vida);
    ${nomes.map(funcao).join("\n")}
    // Cartão 447: o renderizar engole o erro de um bloco (o jogador não fica preso); aqui um bloco que falha reprova.
    const desenhar = (d) => { const falhas = renderizar(d); if (falhas) throw new Error(falhas + " bloco(s) do renderizar falharam"); };
    return { renderizar: desenhar, filaDados: () => filaDados, mesa: (d) => { mesaAtual = d; } };`;
  const api = new Function("$", "window", "document", "mesaModulo", "tela", "rpgAnimar", "mt", codigo)($, window, document, mesaModulo, tela, undefined, mt);
  return { ...api, $, tela, lances };
}

// "As Provas dos Novatos", mesa em grupo: você (Quati, 13/20) e um parceiro contra Severino (27/30).
const VOCE = "quati";
function mesa({ rodada, vida, severino, parceiro = 15, mensagens = [], rolagens = [], estado = "ativo", resultado = "" }) {
  return {
    id: "provas", titulo: "As Provas dos Novatos", tipo: "missao", estado, resultado, rodada, objetivo: "Vencer as provas",
    minhaAcao: { texto: "", pronto: false }, narrando: false, anfitriao: true,
    jogadores: [
      { usuario: VOCE, nome: "Quati", voce: true, estado: "aceito", assento: 0, vida, vidaMax: 20, pronto: false },
      { usuario: "socio", nome: "Brisa", voce: false, estado: "aceito", assento: 1, vida: parceiro, vidaMax: 20, pronto: false },
    ],
    meuMundo: { vida, vidaMax: 20, pe: 3, peMax: 5, inimigos: [{ nome: "Severino", vida: severino, vidaMax: 30, ca: 13, ativo: true }] },
    meuTopo: { xp: 40, xpProximoNivel: 300, nivel: 2 },
    inimigosPorFrente: [], mensagens, rolagens,
  };
}
const msg = (id, papel, rodada, texto) => ({ id, papel, rodada, texto, usuario: papel === "jogador" ? VOCE : "", nome: "Quati" });
const rolagem = (rodada, usuario, ordem) => ({ id: "provas|" + rodada + "|" + usuario, ordem, voce: usuario === VOCE, nome: usuario, mesa: { grupos: [{}] } });

function telaAgora(m) {
  const modelo = m.tela.modelo;
  const v = modelo && modelo.cena.vitais;
  return {
    hud: v ? "Vida " + v.vida + "/" + v.vidaMax : "",
    inimigos: lido(m.$("#grupo-cena-combate")),
    herois: modelo && modelo.presenca ? modelo.presenca.jogadores.map((j) => j.vida + "/" + j.vidaMax + " PV").join(" ") : "",
    cronica: lido(m.$("#grupo-log")),
    fim: modelo && modelo.encerrada ? modelo.fim.texto : "",
    hudMissao: m.tela.hud.at(-1),
  };
}
const quadro = () => new Promise((r) => setTimeout(r, 0));

const RODADA6 = [msg(10, "jogador", 6, "Ataco Severino com a espada."), msg(11, "narrador", 6, "A lâmina abre o ombro de Severino."),
  msg(12, "sistema", 6, "Severino está muito ferido.")];
const RODADA7 = [msg(20, "jogador", 7, "Ataco de novo."), msg(21, "narrador", 7, "Severino acerta em cheio e Quati cai."),
  msg(22, "sistema", 7, "Todos os heróis caíram. Fim da missão.")];

test("rodada 6: o PV do inimigo e o do herói só mudam depois da última rolagem", async () => {
  const m = montar();
  const antes = mesa({ rodada: 6, vida: 13, severino: 27 });
  m.mesa(antes);
  m.renderizar(antes);
  await quadro();
  assert.match(telaAgora(m).inimigos, /Severino 27\/30 PV/);

  const depois = mesa({ rodada: 7, vida: 8, severino: 18, mensagens: RODADA6, rolagens: [rolagem(6, VOCE, 1), rolagem(6, "socio", 2)] });
  m.mesa(depois);
  m.renderizar(depois);
  // Um polling no meio do lance traz a mesma mesa: nada pode vazar por ele.
  for (const passo of ["seu dado na espera do Lançar", "polling durante o lance", "o dado do parceiro rolando"]) {
    await quadro();
    const t = telaAgora(m);
    assert.match(t.inimigos, /Severino 27\/30 PV/, passo + ": " + t.inimigos);
    assert.doesNotMatch(t.inimigos + t.herois + t.hud, /18\/30|8\/20/, passo);
    assert.match(t.hud, /Vida 13\/20/, passo);
    assert.match(t.herois, /13\/20 PV/, passo);
    assert.equal(t.hudMissao, 13, passo + ": HUD da missão");
    assert.doesNotMatch(t.cronica, /ombro de Severino|muito ferido/, passo + ": a cena e o resultado esperam o dado");
    if (passo === "polling durante o lance") m.renderizar({ ...depois });
    if (passo === "seu dado na espera do Lançar") m.lances.shift()();  // o seu lance termina; falta o do parceiro
  }
  assert.equal(m.lances.length, 1, "o dado do parceiro ainda rola");
  m.lances.shift()();
  await m.filaDados();
  await quadro();
  const t = telaAgora(m);
  assert.match(t.inimigos, /Severino 18\/30 PV/);
  assert.match(t.hud, /Vida 8\/20/);
  assert.match(t.herois, /8\/20 PV/);
  assert.equal(t.hudMissao, 8);
  assert.match(t.cronica, /ombro de Severino/);
  assert.match(t.cronica, /muito ferido/);
});

test("rodada 7: o herói cai (8→0) e o fim da missão só aparecem depois do dado", async () => {
  const m = montar();
  const antes = mesa({ rodada: 7, vida: 8, severino: 18 });
  m.mesa(antes);
  m.renderizar(antes);
  const fim = mesa({ rodada: 8, vida: 0, parceiro: 0, severino: 18, estado: "encerrado", resultado: "derrota",
    mensagens: RODADA7, rolagens: [rolagem(7, "socio", 1)] });
  m.mesa(fim);
  m.renderizar(fim);
  await quadro();
  let t = telaAgora(m);
  assert.match(t.hud, /Vida 8\/20/, "antes do dado: " + t.hud);
  assert.doesNotMatch(t.herois, /0\/20 PV/);
  assert.equal(t.fim, "", "o painel do fim espera o dado");
  assert.doesNotMatch(t.cronica, /caíram|Quati cai/);
  m.lances.shift()();
  await m.filaDados();
  await quadro();
  t = telaAgora(m);
  assert.match(t.hud, /Vida 0\/20/);
  assert.match(t.fim, /Todos os heróis caíram/);
  assert.match(t.cronica, /Quati cai/);
  assert.match(t.cronica, /Todos os heróis caíram\. Fim da missão\./);
});

test("sem rolagem na rodada, o PV muda na hora (nada fica preso)", async () => {
  const m = montar();
  m.renderizar(mesa({ rodada: 3, vida: 13, severino: 27 }));
  const d = mesa({ rodada: 4, vida: 11, severino: 27, mensagens: [msg(5, "narrador", 3, "Você bebe a poção amarga.")] });
  m.mesa(d);
  m.renderizar(d);
  await quadro();
  assert.match(telaAgora(m).hud, /Vida 11\/20/);
  assert.equal(m.lances.length, 0);
});
