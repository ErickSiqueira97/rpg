import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = readFileSync(new URL("../../static/aventuras.js", import.meta.url), "utf8");
const funcao = (nome, js = fonte) => js.match(new RegExp("(?:async )?function " + nome + "\\([^]*?\\n}"))[0];
const montar = (deps, corpo) => new Function(...Object.keys(deps), corpo)(...Object.values(deps));

test("356: Grimdale encontra a solo e a mesa, sem revelar bloqueadas", () => {
  const evento = { titulo: "Grimdale", missoes: [{ id: "solo" }, { id: "mesa" }, { id: "tranca" }] };
  const buscar = montar({ window: { rpgEventosNoAr: [evento] } },
    fonte.match(/const semAcento = .+/)[0] + "\nreturn " + funcao("achados"));
  const itens = [{ id: "solo", titulo: "Longa Geada" }, { id: "mesa", titulo: "Krampus" },
    { id: "tranca", status: "bloqueada" }, { id: "outra", titulo: "Farol" }];
  assert.deepEqual(buscar(itens, "GRIMDALE"), itens.slice(0, 2));
  assert.deepEqual(buscar(itens, "geada grimdale"), itens.slice(0, 1));
  assert.deepEqual(buscar(itens, "farol"), itens.slice(3));
  assert.equal(buscar(itens, " "), null);
});

test("377: o portal abre o rank do histórico e avisa se não há partida do herói", async () => {
  let vista = "jogar", aviso, abriu;
  const ranks = {};
  const abrir = montar({
    esperarPronto: async () => {}, vistaAtual: () => vista, conteudos: () => [],
    daVista: (v) => v === "historico" ? [{ id: "geada", rank: "B", partidas: [true] }] : [],
    doHeroi: Boolean, $: () => ({ click() { vista = "historico"; } }),
    trancaDoRank: (_, v) => v !== "historico", erroDaMesa: (t) => { aviso = t; },
    campoBusca: {}, rankDaVista: ranks, desenhar() {}, document: { querySelectorAll: () => [] },
    abrirDetalhe: (id) => { abriu = id; },
  }, "return " + funcao("abrirConteudo"));
  await abrir("geada");
  assert.equal(abriu, "geada");
  assert.deepEqual(ranks, { historico: "B" });
  vista = "jogar";
  await abrir("faltou");
  assert.match(aviso, /não está disponível/);
});

test("373: bloqueio oferece a mesa atual e libera o botão", async () => {
  let aviso, destino;
  const b = { textContent: "Entrar" };
  const entrar = montar({
    api: async () => { throw { data: { codigo: "mesas_abertas" }, message: "Mesa ativa" }; },
    rpgGrupo: { carregar: async () => {} }, mesasDaConta: [{ id: "atual", estado: "ativo", meuEstado: "aceito" }],
    irAMesa: (id) => { destino = id; }, erroDaMesa: (texto, atalho) => { aviso = { texto, atalho }; },
    carregarSalas: async () => {},
  }, funcao("atalhoDaMesa") + "\nreturn " + funcao("entrarNaSala"));
  const pedido = entrar({ id: "outra" }, b);
  assert.equal(b.disabled, true);
  await pedido;
  assert.equal(aviso.texto, "Mesa ativa");
  aviso.atalho.aoClicar();
  assert.equal(destino, "atual");
  assert.equal(b.disabled, false);
  assert.equal(b.textContent, "Entrar");
});

test("357: só o fim da subida atualiza os saldos do saguão", () => {
  let cargas = 0;
  const js = readFileSync(new URL("../../static/torre.js", import.meta.url), "utf8");
  const aplicar = montar({ window: { atualizarSaguao() { cargas++; } }, voltarAGuilda() {}, desenharSubida() {}, esperarCena() {} },
    "let ultimoFim, estado = {}, vez = 0; return " + funcao("aplicar", js));
  aplicar({ subida: {} });
  assert.equal(cargas, 0);
  aplicar({ fim: { runas: 30 } });
  assert.equal(cargas, 1);
});

test("403: ignora resposta atrasada e troca rank vazio pelo de uma sala aberta", async () => {
  const fila = [];
  const rankDaVista = { salas: "E" };
  const tela = montar({ rankDaVista, semTipo: (t) => t, normalizarRank: (r) => r, api: () => new Promise((resolve) => fila.push(resolve)), desenhar() {} },
    "let salas, pedidoSalas = 0; " + funcao("carregarSalas") + "; return { carregarSalas, lista: () => salas };");
  const antigo = tela.carregarSalas();
  const novo = tela.carregarSalas();
  fila[1]({ salas: [{ rank: "D", titulo: "Ponte" }] });
  await novo;
  fila[0]({ salas: [] });
  await antigo;
  assert.equal(rankDaVista.salas, "D");
  assert.equal(tela.lista().length, 1);
});

test("446: com a vista Salas na tela, a lista se relê sozinha e a sala aberta depois do toque aparece", async () => {
  let servidor = [];
  const estado = { vista: "salas", oculta: false, naTela: true, desenhos: 0 };
  const tela = montar({
    rankDaVista: { salas: "E" }, semTipo: (t) => t, normalizarRank: (r) => r, desenhar() { estado.desenhos++; },
    api: async () => ({ salas: servidor }), vistaAtual: () => estado.vista, avisar() { throw new Error("avisou"); }, say() {},
    document: { get hidden() { return estado.oculta; } }, $: () => ({ getClientRects: () => (estado.naTela ? [1] : []) }),
  }, "let salas, pedidoSalas = 0; " + funcao("carregarSalas") + funcao("vigiarSalas")
    + "; return { carregarSalas, vigiarSalas, lista: () => salas };");
  await tela.carregarSalas(); // o toque em Salas, antes de a Sol deixar a mesa pública
  assert.equal(tela.lista().length, 0);
  servidor = [{ id: "relicario", rank: "D", titulo: "Rotina D" }];
  tela.vigiarSalas();
  await new Promise((r) => setTimeout(r, 0));
  assert.deepEqual(tela.lista().map((s) => s.id), ["relicario"]);
  // Fora da tela (outra vista, aba do navegador escondida ou a mesa por cima), não pede nada.
  for (const fora of [{ vista: "jogar" }, { oculta: true }, { naTela: false }]) {
    Object.assign(estado, { vista: "salas", oculta: false, naTela: true }, fora);
    servidor = [];
    tela.vigiarSalas();
    await new Promise((r) => setTimeout(r, 0));
    assert.equal(tela.lista().length, 1, JSON.stringify(fora));
  }
  assert.match(fonte, /setInterval\(vigiarSalas, SALAS_A_CADA\)/);
});

test("446: a releitura de fundo que falha não avisa a cada volta", async () => {
  let avisos = 0;
  const tela = montar({ rankDaVista: {}, semTipo: (t) => t, normalizarRank: (r) => r, desenhar() {}, vistaAtual: () => "salas",
    api: async () => { throw new Error("sem rede"); }, avisar() { avisos++; }, say() {} },
  "let salas, pedidoSalas = 0; return " + funcao("carregarSalas"));
  await tela(true);
  assert.equal(avisos, 0);
  await tela();
  assert.equal(avisos, 1);
});

test("419: distingue o resultado da busca do total e explica o que conta em cada vista", () => {
  const legenda = montar({ plural: (n, um, varios) => n + " " + (n === 1 ? um : varios) },
    funcao("legendaDaContagem") + "; return legendaDaContagem;");
  const itens = [{ rotina: true }, { status: "bloqueada" }, {}];
  assert.match(legenda("jogar", itens, 0), /0 de 3/);
  assert.match(legenda("jogar", itens, null), /1 bloqueada.*1 contrato do dia/);
  assert.match(legenda("historico", itens, null), /uma vez/);
});

test("418: a Escolta avisa sobre o limite compartilhado antes de iniciar", async () => {
  const id = "rotina-escolta-porto-e";
  let restantes = 1;
  const conferir = montar({ cidadePersonagemId: "a", api: async () => ({
    missoes: [{ id, rotinaLimite: 3, rotinaRestantesHoje: restantes }],
  }) }, funcao("avisoRotina") + funcao("conferirRotina") + "; return conferirRotina;");
  assert.match(await conferir(id, "a"), /1 de 3/);
  restantes = 0;
  assert.match(await conferir(id, "a"), /não paga XP nem Runas/);
  assert.equal(await conferir(id, "b"), null);
  assert.equal(await conferir("farol-de-vespera", "a"), "");
});
