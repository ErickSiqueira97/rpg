// Cartão 375: o componente ÚNICO da tela de missão (static/missao-tela.js). Solo e sala renderizam pelo mesmo
// componente; a sala só acrescenta a presença (lista fechada PRESENCA). A prova central: com o mesmo mundo, a árvore
// do solo e a da sala são IDÊNTICAS depois de tirar os nós de presença.
import { test } from "node:test";
import assert from "node:assert/strict";
import { criarDocumento, Elemento } from "./dom-minimo.mjs";
import {
  PRESENCA, conferirContrato, desenharTelaMissao, diarioDaMissao, npcsDoPainel, linhaDeDirecao, modeloDaMissao, montarTelaMissao, opcoesDaCena,
  presencaDaSala, recursosDoTurno,
} from "../../static/missao-tela.js";

const MARCOS = [
  { id: "pista", rotulo: "Achar a pista do moinho", tipo: "pista" },
  { id: "guarda", rotulo: "Vencer o guarda da ponte", tipo: "inimigo" },
  { id: "decisao", rotulo: "Decidir o destino da caixa de cartas", tipo: "final" },
];

function mundoBase(extra = {}) {
  return {
    objetivo: "Levar a caixa de cartas ao moinho", objetivoStatus: "ativa", local: "Ponte do Vau",
    vida: 14, vidaMax: 20, pe: 3, peMax: 5, condicoes: [],
    marcosConclusao: MARCOS, progressoConclusao: { pista: true }, marcosOrdem: [{ id: "pista" }],
    npcs: [{ nome: "Maíra", papel: "moleira", presente: true }], pistas: ["O selo da caixa é do conde."],
    ideiasDaCena: [{ rotulo: "Falar com Maíra", nota: "conversa", texto: "Falo com Maíra." }],
    ...extra,
  };
}

function mundoEmCombate(extra = {}) {
  return mundoBase({
    inimigos: [{ nome: "Guarda da Ponte", vida: 9, vidaMax: 12, ca: 13, ativo: true }],
    opcoesCombate: [{ id: "atacar", rotulo: "Atacar" }, { id: "tecnica", rotulo: "Técnica", texto: "Uso uma técnica." }, { id: "pocao", rotulo: "Beber poção" }],
    turno: { acao: { usada: true, em: "Ataque" }, bonus: { usada: false }, reacao: { usada: false } },
    ...extra,
  });
}

function sala(extra = {}) {
  return {
    estado: "ativo", rodada: 3, anfitriao: true, narrando: false,
    minhaAcao: { texto: "", pronto: false },
    jogadores: [
      { nome: "Tainá", estado: "aceito", voce: true, anfitriao: true, pronto: false, vida: 14, vidaMax: 20 },
      { nome: "Ravi", estado: "aceito", pronto: true, vida: 18, vidaMax: 18 },
    ],
    ...extra,
  };
}

function tela(modelo, eventos = {}, { ehSala = false } = {}) {
  const doc = criarDocumento();
  const host = doc.createElement("section");
  doc.body.append(host);
  // Os prefixos do roteamento real: "" no solo (#jogo) e "grupo-" na sala (#grupo-mesa).
  montarTelaMissao(host, { prefixo: ehSala ? "grupo-" : "", sala: ehSala });
  desenharTelaMissao(host, modelo, eventos);
  return host;
}

// Serializa a árvore sem os nós de presença: tag, classes, dados, atributos, hidden, disabled e texto. O único nó
// fora deles que a presença toca é o rótulo do botão de envio (Agir × Desmarcar pronto, classe b): ele marca isso em
// data-rotulo-envio e só o TEXTO dele sai da comparação (lugar, classe e envio continuam conferidos).
function arvore(no) {
  if (!(no instanceof Elemento)) return { texto: no.textContent };
  if (no.dataset.presenca !== undefined) return null;
  // Os ids são por instância: a comparação tira o prefixo da sala de ids e referências (for, aria-*, data-folha-aba).
  const semPrefixo = (v) => String(v).replace(/(^|\s)grupo-/g, "$1");
  const dados = Object.fromEntries(Object.entries(no.dataset).map(([k, v]) => [k, k === "folhaAba" ? semPrefixo(v) : v]));
  const attrs = Object.fromEntries(Object.entries(no.atributos).map(([k, v]) => [k, /^(id|for|aria-)/.test(k) ? semPrefixo(v) : v]));
  return {
    tag: no.tagName, classe: no.className, dados, attrs, hidden: Boolean(no.hidden),
    disabled: Boolean(no.disabled), texto: no.dataset.rotuloEnvio !== undefined ? "" : no._texto, filhos: no.childNodes.map(arvore).filter(Boolean),
  };
}

const achar = (raiz, classe) => raiz.querySelector("." + classe);

test("o mesmo mundo dá a MESMA tela no solo e na sala, tirando só a presença (fora de combate)", () => {
  const mundo = mundoBase();
  const p = presencaDaSala(sala());
  const solo = tela(modeloDaMissao({ mundo }));
  const grupo = tela(modeloDaMissao({ mundo, presenca: p }), {}, { ehSala: true });
  // Erick, 31/12: a ação da mesa sai pelo Agir, igual ao solo.
  assert.equal(achar(grupo, "mt-agir").textContent, "Agir");
  assert.equal(solo.dataset.modo, "solo");
  assert.equal(grupo.dataset.modo, "sala");
  assert.deepEqual(arvore(grupo.firstChild), arvore(solo.firstChild));
});

test("o mesmo mundo dá a MESMA tela no solo e na sala também em combate (chips, golpes e barra)", () => {
  const mundo = mundoEmCombate();
  const p = presencaDaSala(sala());
  const tecnicas = (barra) => barra.replaceChildren(Object.assign(barra.ownerDocument.createElement("button"), { className: "golpe-tecnica" }));
  const solo = tela(modeloDaMissao({ mundo }), { tecnicas });
  const grupo = tela(modeloDaMissao({ mundo, presenca: p }), { tecnicas }, { ehSala: true });
  assert.deepEqual(arvore(grupo.firstChild), arvore(solo.firstChild));
});

test("a comparação não é vazia: qualquer diferença fora da presença derruba a igualdade", () => {
  const p = presencaDaSala(sala());
  const solo = tela(modeloDaMissao({ mundo: mundoEmCombate() }));
  const semChips = tela(modeloDaMissao({ mundo: mundoEmCombate({ turno: null }), presenca: p }), {}, { ehSala: true });
  assert.notDeepEqual(arvore(semChips.firstChild), arvore(solo.firstChild));
  const outraDirecao = tela(modeloDaMissao({ mundo: mundoBase({ dicaPendente: { texto: "Falta a ponte." } }), presenca: p }), {}, { ehSala: true });
  assert.notDeepEqual(arvore(outraDirecao.firstChild), arvore(tela(modeloDaMissao({ mundo: mundoBase() })).firstChild));
});

test("a camada de presença só tem chaves da lista fechada", () => {
  const p = presencaDaSala(sala({ votacao: { opcoes: [], meuVoto: null }, frentes: [{ id: "cais", nome: "Cais" }], pausa: null }));
  for (const chave of Object.keys(p)) {
    assert.ok(PRESENCA.includes(chave) || chave === "podeRerrolar", "chave fora da lista fechada: " + chave);
  }
});

test("a sala mostra a presença: faixa de jogadores, Faltam e o Agir (que vira Desmarcar pronto depois de agir)", () => {
  const d = sala();
  const host = tela(modeloDaMissao({ mundo: mundoBase(), presenca: presencaDaSala(d) }), {}, { ehSala: true });
  const faixa = achar(host, "mt-presenca");
  assert.equal(faixa.hidden, false);
  assert.equal(faixa.children.length, 2);
  assert.match(faixa.children[1].textContent, /Ravi.*Pronto/);
  assert.match(achar(host, "mt-faltam").textContent, /Faltam 1 de 2: você\./);
  assert.equal(achar(host, "mt-agir").textContent, "Agir");
  assert.equal(presencaDaSala(sala({ minhaAcao: { texto: "x", pronto: true } })).pronto.rotulo, "Desmarcar pronto");
  assert.ok(achar(host, "mt-sala-botoes").textContent.includes("Narrar agora"));
});

test("#773: a partida solo pelo motor de mesas fala como o solo (sem lista nem Faltam, Agir, Encerrar partida)", () => {
  const d = sala({ solo: true, jogadores: [{ nome: "Tainá", estado: "aceito", voce: true, anfitriao: true, pronto: false, vida: 14, vidaMax: 20 }] });
  const host = tela(modeloDaMissao({ mundo: mundoBase(), presenca: presencaDaSala(d) }), {}, { ehSala: true });
  assert.equal(achar(host, "mt-presenca").children.length, 0);
  assert.doesNotMatch(achar(host, "mt-faltam").textContent, /Faltam|Todos prontos/);
  assert.equal(achar(host, "mt-agir").textContent, "Agir");
  assert.ok(achar(host, "mt-sala-botoes").textContent.includes("Encerrar partida"));
  assert.ok(!achar(host, "mt-sala-botoes").textContent.includes("Encerrar para todos"));
  // Marcado (o mestre narrando), o botão volta a dizer o estado do pronto.
  assert.equal(presencaDaSala({ ...d, narrando: true, minhaAcao: { texto: "x", pronto: true } }).pronto.rotulo, "Desmarcar pronto");
});

test("o solo não tem nenhum nó de presença", () => {
  const host = tela(modeloDaMissao({ mundo: mundoBase() }));
  assert.equal(host.querySelectorAll("[data-presenca]").length, 0);
  assert.equal(achar(host, "mt-agir").textContent, "Agir");
});

test("linha de direção (318): o que falta tem prioridade; sem pendência, o objetivo com o status", () => {
  assert.deepEqual(linhaDeDirecao(mundoBase()), { tipo: "objetivo", texto: "Objetivo: Levar a caixa de cartas ao moinho" });
  assert.deepEqual(linhaDeDirecao(mundoBase({ dicaPendente: { texto: "Falta vencer o guarda. Ele está na ponte." } })),
    { tipo: "falta", texto: "Falta vencer o guarda." });
  const desfecho = { aviso: () => "Falta uma decisão para encerrar a missão.", ideias: () => [] };
  assert.equal(linhaDeDirecao(mundoBase(), { desfecho }).texto, "Falta uma decisão para encerrar a missão.");
  assert.equal(linhaDeDirecao(mundoBase({ objetivoStatus: "concluida" }), { desfecho }).texto, "Objetivo cumprido: Levar a caixa de cartas ao moinho");
});

test("a sala também ganha a linha de direção (C1 do inventário: antes era o objetivo cru)", () => {
  const mundo = mundoBase({ dicaPendente: { texto: "Falta vencer o guarda." } });
  const host = tela(modeloDaMissao({ mundo, presenca: presencaDaSala(sala()) }), {}, { ehSala: true });
  assert.equal(achar(host, "mt-direcao").textContent, "Falta vencer o guarda.");
  assert.equal(achar(host, "mt-direcao").dataset.tipo, "falta");
});

test("391: a linha 'Falta:' mora no painel Missão, inteira; sem pendência ela some (o objetivo já está no painel)", () => {
  const longa = "Falta: encontrar a passagem escondida ao sul do farol antes que a maré suba e cubra a escada de pedra.";
  for (const ehSala of [false, true]) {
    const host = tela(modeloDaMissao({ mundo: mundoBase({ dicaPendente: { texto: longa } }), ...(ehSala ? { presenca: presencaDaSala(sala()) } : {}) }), {}, { ehSala });
    const linha = achar(host, "mt-direcao");
    assert.equal(linha.textContent, longa);
    assert.equal(linha.hidden, false);
    const dentro = (pai) => { for (let no = linha; no; no = no.parentNode) if (no === pai) return true; return false; };
    assert.ok(dentro(achar(host, "mt-painel-missao")), "no painel Missão");
    assert.ok(!dentro(achar(host, "mt-cena")), "fora da Cena");
  }
  assert.equal(achar(tela(modeloDaMissao({ mundo: mundoBase() })), "mt-direcao").hidden, true);
});

test("chips Ação · Bônus · Reação em combate, também na sala (C5)", () => {
  assert.deepEqual(recursosDoTurno(mundoBase({ turno: { acao: { usada: true } } })), [], "fora de combate não há chips");
  const host = tela(modeloDaMissao({ mundo: mundoEmCombate(), presenca: presencaDaSala(sala()) }), {}, { ehSala: true });
  const chips = host.querySelectorAll(".turno-recurso");
  assert.deepEqual(chips.map((c) => c.dataset.recurso), ["acao", "bonus", "reacao"]);
  assert.equal(chips[0].dataset.usada, "true");
  assert.match(chips[0].dataset.dica, /Usada em Ataque/);
  // Nota 91: a dica do Bônus não cita habilidades de outras classes (o Sentinela lia "Fúria, Retomar Fôlego").
  assert.doesNotMatch(chips[1].dataset.dica, /Fúria|Retomar Fôlego/);
  assert.match(chips[1].dataset.dica, /poção/);
});

test("barra de técnicas (348) nos dois modos; some com a missão encerrada", () => {
  for (const ehSala of [false, true]) {
    const chamadas = [];
    const presenca = ehSala ? presencaDaSala(sala()) : null;
    tela(modeloDaMissao({ mundo: mundoEmCombate(), presenca }), { tecnicas: (barra, campo) => chamadas.push([barra.className, campo.className]) }, { ehSala });
    assert.deepEqual(chamadas, [["mt-tecnicas", "mt-texto"]], ehSala ? "sala" : "solo");
    const fechada = [];
    tela(modeloDaMissao({ mundo: mundoBase({ objetivoStatus: "concluida" }), presenca }), { tecnicas: () => fechada.push(1) }, { ehSala });
    assert.deepEqual(fechada, []);
  }
});

test("391: a barra de técnicas não some com o Agir travado (mestre narrando, pausa, limite de IA)", () => {
  for (const extra of [{ narrando: true }, { pausa: true }]) {
    const chamadas = [];
    const host = tela(modeloDaMissao({ mundo: mundoEmCombate(), presenca: presencaDaSala(sala(extra)) }), {
      tecnicas: (barra) => { chamadas.push(1); barra.append(barra.ownerDocument.createElement("button")); } }, { ehSala: true });
    assert.equal(achar(host, "mt-agir").disabled, true, JSON.stringify(extra));
    assert.deepEqual(chamadas, [1], JSON.stringify(extra));
    assert.equal(achar(host, "mt-tecnicas").childElementCount, 1, JSON.stringify(extra));
  }
  const limite = modeloDaMissao({ mundo: mundoEmCombate(), presenca: presencaDaSala(sala(), { pronto: { habilitado: false, rotulo: "Agir", motivo: "limite" } }) });
  const chamadas = [];
  tela(limite, { tecnicas: () => chamadas.push(1) }, { ehSala: true });
  assert.deepEqual(chamadas, [1]);
});

test("318: em combate as opções são golpes na Cena; fora dele, 'O que fazer agora' no painel Missão", () => {
  const combate = tela(modeloDaMissao({ mundo: mundoEmCombate(), heroi: { arma: "a lança", via: "Brasa" } }));
  const golpes = achar(combate, "mt-golpes");
  assert.equal(golpes.hidden, false);
  assert.deepEqual(golpes.querySelectorAll(".atalho").map((b) => b.getAttribute("aria-label")), ["Atacar", "Técnica de Brasa", "Beber poção"]);
  assert.equal(achar(combate, "mt-opcoes").querySelectorAll(".atalho").length, 0);
  const calma = tela(modeloDaMissao({ mundo: mundoBase() }));
  assert.equal(achar(calma, "mt-golpes").hidden, true);
  assert.deepEqual(achar(calma, "mt-opcoes").querySelectorAll(".atalho").map((b) => b.getAttribute("aria-label")), ["Falar com Maíra"]);
});

test("327: ideia é rascunho nos dois modos — o toque preenche o campo e não envia", () => {
  for (const ehSala of [false, true]) {
    const eventos = { preenchido: [], enviado: [] };
    const host = tela(modeloDaMissao({ mundo: mundoEmCombate(), presenca: ehSala ? presencaDaSala(sala()) : null }),
      { preencher: (t) => eventos.preenchido.push(t), enviar: (t) => eventos.enviado.push(t) }, { ehSala });
    achar(host, "mt-golpes").querySelector(".atalho").click();
    assert.deepEqual(eventos.preenchido, ["Ataco o Guarda da Ponte com os punhos."]);
    assert.deepEqual(eventos.enviado, []);
  }
});

test("Agir (solo) e Pronto (sala) enviam o campo pelo mesmo formulário", () => {
  for (const ehSala of [false, true]) {
    const enviados = [];
    const host = tela(modeloDaMissao({ mundo: mundoBase(), presenca: ehSala ? presencaDaSala(sala()) : null }), { enviar: (t) => enviados.push(t) }, { ehSala });
    host.querySelector(".mt-texto").value = "Abro a caixa.";
    achar(host, "mt-acao").dispatch("submit");
    assert.deepEqual(enviados, ["Abro a caixa."]);
  }
});

test("a poção abre a Mochila sem preencher nada", () => {
  const ev = { mochila: 0, preenchido: [] };
  const host = tela(modeloDaMissao({ mundo: mundoEmCombate() }), { abrirMochila: () => { ev.mochila += 1; }, preencher: (t) => ev.preenchido.push(t) });
  achar(host, "mt-golpes").querySelectorAll(".atalho")[2].click();
  assert.deepEqual(ev, { mochila: 1, preenchido: [] });
});

test("escolha consequente: chips no solo; na sala vira voto (classe b), com as mesmas opções", () => {
  const escolha = { opcoes: [{ id: "a", rotulo: "Entregar ao conde", texto: "Entrego a caixa ao conde." }, { id: "b", rotulo: "Queimar as cartas", texto: "Queimo as cartas." }] };
  const solo = opcoesDaCena(mundoBase({ escolhaAberta: escolha }));
  assert.deepEqual(solo.opcoes.map((o) => [o.tipo, o.rotulo]), [["rascunho", "Entregar ao conde"], ["rascunho", "Queimar as cartas"]]);
  const votos = [];
  const p = presencaDaSala(sala({ votacao: { opcoes: escolha.opcoes, meuVoto: "b", votaram: [], faltam: [] } }));
  const host = tela(modeloDaMissao({ mundo: mundoBase({ escolhaAberta: escolha }), presenca: p }), { votar: (id) => votos.push(id) }, { ehSala: true });
  const botoes = achar(host, "mt-opcoes").querySelectorAll(".atalho");
  assert.deepEqual(botoes.map((b) => [b.dataset.tipo, b.getAttribute("aria-label"), b.getAttribute("aria-pressed")]),
    [["voto", "Entregar ao conde", "false"], ["voto", "Queimar as cartas", "true"]]);
  botoes[0].click();
  assert.deepEqual(votos, ["a"]);
});

test("marcos: feitos primeiro, pulado diz pulado e o 'falta' da sala entra no marco aberto", () => {
  const mundo = mundoBase({ progressoConclusao: { pista: true, guarda: "pulado: fugiu" } });
  const host = tela(modeloDaMissao({ mundo, faltas: [{ rotulo: "Decidir o destino da caixa de cartas", falta: "escolher com quem a caixa fica" }] }));
  const itens = achar(host, "mt-marcos").children;
  assert.deepEqual(itens.map((li) => li.textContent), [
    "Achar a pista do moinho", "Vencer o guarda da ponte: pulado", "Decidir o destino da caixa de cartas · Falta: escolher com quem a caixa fica"]);
  assert.equal(itens[2].dataset.final, "true");
});

test("Diário igual nos dois modos: pessoas, pistas e linha do tempo", () => {
  const modelo = modeloDaMissao({ mundo: mundoBase({ pergunta: "Quem selou a caixa?" }), linhaDoTempo: ["Você chegou à ponte."] });
  // Cartão 319: as decisões têm página própria no Diário-livro (vazia: "Nenhuma decisão ainda.").
  assert.deepEqual(modelo.diario.map((s) => s.id), ["pergunta", "decisoes", "pessoas", "pistas", "linha"]);
  const host = tela(modelo);
  const texto = achar(host, "mt-painel-diario").textContent;
  for (const trecho of ["Maíra · moleira · na cena", "O selo da caixa é do conde.", "Você chegou à ponte."]) assert.ok(texto.includes(trecho), trecho);
});

test("cartão 319: o Diário-livro abre na biografia e guarda todas as decisões, boas e ruins", () => {
  const mundo = mundoBase({
    biografia: ["Lia Prumo, do povo humano, veio de Véspera.", "Nas próprias palavras: “andarilha do cais”"],
    diarioGuilda: [{ tipo: "decisao", texto: "Socorreu o guarda preso nas pedras do cais." },
      { tipo: "decisao", texto: "Foi direto ao chefe, pagando o atalho" }, { tipo: "npc", texto: "Maíra, moleira" }],
  });
  const modelo = modeloDaMissao({ mundo });
  assert.deepEqual(modelo.diario.map((s) => s.id).slice(0, 2), ["biografia", "decisoes"]);
  const host = tela(modelo);
  const livro = achar(host, "mt-painel-diario");
  assert.ok(livro.classList.contains("diario-livro"));
  const paginas = [...livro.querySelectorAll(".diario-pagina")];
  assert.equal(paginas[0].dataset.pagina, "biografia");
  assert.match(paginas[0].textContent, /^Quem souLia Prumo, do povo humano, veio de Véspera\./);
  const decisoes = livro.querySelector('[data-secao="decisoes"]').textContent;
  assert.ok(decisoes.includes("Socorreu o guarda preso nas pedras do cais."));
  assert.ok(decisoes.includes("Foi direto ao chefe, pagando o atalho."), "a decisão ruim também fica, com ponto de frase");
  assert.ok(!decisoes.includes("Maíra"), "NPC não é decisão");
  // Regra 10: página não tem página dentro.
  assert.equal(livro.querySelectorAll(".diario-pagina .diario-pagina").length, 0);
});

test("cartão 319: sem biografia, a página dela fica escondida e as decisões dizem o vazio", () => {
  const host = tela(modeloDaMissao({ mundo: mundoBase() }));
  const livro = achar(host, "mt-painel-diario");
  assert.equal(livro.querySelector('[data-secao="biografia"]').hidden, true);
  assert.equal(livro.querySelector('[data-secao-titulo="biografia"]').hidden, true);
  assert.equal(livro.querySelector('[data-secao="decisoes"]').textContent, "Nenhuma decisão ainda.");
});

test("missão encerrada: vida cheia ao sair, sem formulário e com o fim à vista", () => {
  const host = tela(modeloDaMissao({ mundo: mundoBase({ objetivoStatus: "concluida", vida: 2 }) }));
  assert.equal(achar(host, "mt-acao").hidden, true);
  assert.equal(achar(host, "mt-fim").hidden, false);
  assert.match(achar(host, "mt-estado").textContent, /20\/20 · vida cheia ao sair/);
});

test("contrato (espelho do 359): um marco final, ele por último", () => {
  assert.deepEqual(conferirContrato(mundoBase()), []);
  assert.deepEqual(conferirContrato(mundoBase({ marcosConclusao: [] })), ["sem marcos de conclusão"]);
  assert.deepEqual(conferirContrato(mundoBase({ marcosConclusao: [MARCOS[2], MARCOS[0]] })), ["o marco final não é o último"]);
  assert.deepEqual(conferirContrato(mundoBase({ marcosConclusao: MARCOS.slice(0, 2) })), ["precisa de exatamente um marco final"]);
  assert.deepEqual(conferirContrato(mundoBase({ objetivo: "" })), ["sem objetivo"]);
});

test("o componente não importa nada por caminho absoluto nem lê #jogo/#grupo-mesa", async () => {
  const { readFile } = await import("node:fs/promises");
  const fonte = await readFile(new URL("../../static/missao-tela.js", import.meta.url), "utf8");
  assert.doesNotMatch(fonte, /^\s*import /m);
  assert.doesNotMatch(fonte, /querySelector\(["'`]#/);
  assert.doesNotMatch(fonte, /window\./);
});

// Os ids da missão-modelo (a marcação do solo que o index.html tinha até a etapa 3 do cartão 375): o app.js, a mesa e
// os módulos da missão leem por eles. A faixa da voz é uma só no documento e fica fora do componente.
const IDS_DA_MISSAO_MODELO = ("cena cena-local missao-bussola ate-aqui ate-aqui-lista cena-estado cena-combate " +
  "bestiario-novidade log fim-missao fim-missao-texto fim-recompensa fim-recomecar fim-voltar fim-gancho fim-gancho-titulo fim-gancho-frase " +
  "fim-gancho-proximo dicas-primeiro-turno dicas-primeiro-turno-titulo dicas-primeiro-turno-ok tutorial-dica tutorial-dica-titulo " +
  "tutorial-dica-texto tutorial-dica-ok tutorial-dica-pular acao aviso-desfecho acao-dado aviso-caido aviso-caido-abandonar " +
  "acao-aviso golpes tecnicas-cena texto acao-dica comecar coluna-painel tab-missao tab-inventario tab-tecnicas tab-diario " +
  "painel-missao painel-vitais atalhos-rotulo atalhos missao-ficha objetivo painel-local mundo missao-mapa missao-mapa-tela " +
  "painel-marcos loja-contexto loja-item comprar npcs painel-inventario inventario-missao painel-tecnicas painel-diario " +
  "painel-pergunta-titulo painel-pergunta painel-pistas painel-pistas-todas painel-pistas-vazio painel-abertos-titulo " +
  "painel-abertos painel-guilda painel-perguntas-titulo painel-perguntas diario diario-vazio").split(" ");

test("o index.html não tem mais a marcação da missão: o solo e a mesa nascem do componente", async () => {
  const { readFile } = await import("node:fs/promises");
  const html = await readFile(new URL("../../static/index.html", import.meta.url), "utf8");
  const jogo = html.slice(html.indexOf('<section id="jogo"'), html.indexOf('<section id="grupo-mesa"'));
  assert.doesNotMatch(jogo, /class="mesa"/);
  const sobrando = IDS_DA_MISSAO_MODELO.filter((i) => html.includes(' id="' + i + '"') || html.includes(' id="grupo-' + i + '"'));
  assert.deepEqual(sobrando, [], "caminho antigo ainda no index.html");
  const app = await readFile(new URL("../../static/app.js", import.meta.url), "utf8");
  assert.match(app, /import\("\/static\/missao-tela\.js\?v=\d+"\)/);
  assert.match(app, /montarTelaMissao\(jogoEl, \{ prefixo: "" \}\)/);
});

test("a árvore do componente é a da missão-modelo: todo id da tela do solo existe nele, e na sala com o prefixo", async () => {
  const ids = IDS_DA_MISSAO_MODELO;
  for (const [prefixo, ehSala] of [["", false], ["grupo-", true]]) {
    const doc = criarDocumento();
    const host = doc.createElement("section");
    doc.body.append(host);
    montarTelaMissao(host, { prefixo, sala: ehSala });
    const tem = new Set(host._descendentes().map((n) => n.id).filter(Boolean));
    const faltam = ids.filter((i) => !tem.has(prefixo + i));
    assert.deepEqual(faltam, [], (ehSala ? "sala" : "solo") + " sem: " + faltam.join(", "));
  }
});

// 3f-4: o painel do solo (NPCs com Falar, "Ver todas" das pistas, objetivos da história) mora no componente, nos dois modos.
test("NPCs do painel: chip com a inicial, Falar só para quem está na cena, recorrente não narrado só no Diário", () => {
  const npcs = [{ nome: "Maíra", presente: true, notas: "moleira" }, { nome: "Conde", presente: false },
    { nome: "Oculto", apresentado: false }, { nome: "Velho Bento", apresentado: false, recorrente: true }];
  const falados = [];
  for (const ehSala of [false, true]) {
    const host = tela(modeloDaMissao({ mundo: mundoBase({ npcs }) }), { falar: (n) => falados.push(n) }, { ehSala });
    const chips = host.querySelectorAll(".npc-chip");
    // Cartão 365: o painel é fiel à cena; o recorrente que a narração ainda não apresentou fica fora dele.
    assert.deepEqual(chips.map((c) => c.querySelector(".npc-nome").textContent), ["Maíra", "Conde (fora de cena)"]);
    assert.deepEqual(chips.map((c) => Boolean(c.querySelector(".npc-falar"))), [true, false]);
    assert.equal(chips[0].querySelector(".npc-avatar").textContent, "M");
    chips[0].querySelector(".npc-falar").click();
  }
  assert.deepEqual(falados, ["Maíra", "Maíra"]);
});

test("pistas: as 3 mais novas primeiro, com ponto final; Ver todas mostra o resto", () => {
  const mundo = mundoBase({ pistas: ["p1", "p2", "p3", "p4", "p5"] });
  let host = tela(modeloDaMissao({ mundo }));
  assert.deepEqual(host.querySelector('.mt-painel-diario [data-secao="pistas"]').childNodes.map((p) => p.textContent), ["p5.", "p4.", "p3."]);
  const ver = host.querySelector(".mt-pistas-todas");
  assert.equal(ver.hidden, false);
  assert.equal(ver.textContent, "Ver todas (5)");
  let pedidos = 0;
  host = tela(modeloDaMissao({ mundo, pistasTodas: true }), { verPistas: () => { pedidos += 1; } });
  assert.equal(host.querySelector('.mt-painel-diario [data-secao="pistas"]').childNodes.length, 5);
  assert.equal(host.querySelector(".mt-pistas-todas").textContent, "Ver só as últimas");
  host.querySelector(".mt-pistas-todas").click();
  assert.equal(pedidos, 1);
  assert.equal(tela(modeloDaMissao({ mundo: mundoBase({ pistas: ["só uma"] }) })).querySelector(".mt-pistas-todas").hidden, true);
});

test("a pergunta do gancho do solo entra no Diário como a da sala", () => {
  const modelo = modeloDaMissao({ mundo: mundoBase({ gancho: { pergunta: "Quem selou a caixa?" } }) });
  assert.deepEqual(modelo.diario[0], { id: "pergunta", titulo: "A pergunta desta história", itens: ["Quem selou a caixa?"] });
});

test("marcos com a regra da missão-modelo: o 'Falta' do desfecho, o objetivo do aberto e a dica do marco", () => {
  const desfecho = { faltaDoMarco: (m, marco) => (marco.tipo === "final" ? "Falta: " + marco.rotulo + " — escolha" : "") };
  const mundo = mundoBase({ progressoConclusao: { pista: "seguiu a pista" }, dicaPendente: { marco: "guarda", texto: "Ele vigia a ponte" },
    marcosConclusao: [MARCOS[0], { ...MARCOS[1], objetivo: "Passar pelo guarda" }, MARCOS[2]] });
  const itens = achar(tela(modeloDaMissao({ mundo, desfecho })), "mt-marcos").children.map((li) => li.textContent);
  assert.deepEqual(itens, ["Achar a pista do moinho: seguiu a pista", "Passar pelo guarda. Ele vigia a ponte",
    "Falta: Decidir o destino da caixa de cartas — escolha"]);
});

test("sem mapa o espaço fica reservado (nos dois modos) e o painel mostra a Vida com a barra e o lugar", () => {
  for (const ehSala of [false, true]) {
    const host = tela(modeloDaMissao({ mundo: mundoBase() }), {}, { ehSala });
    const mapa = achar(host, "mt-mapa");
    assert.equal(mapa.dataset.reservado, "true");
    assert.equal(mapa.childNodes[0].textContent, "Mapa");
    const vitais = achar(host, "vitais");
    assert.equal(vitais.childNodes[0].textContent, "Vida 14/20 · PE 3/5");
    assert.equal(vitais.querySelector(".barra-vida").getAttribute("aria-valuenow"), "14");
    assert.equal(achar(host, "mt-painel-local").textContent, "Você está em: Ponte do Vau");
  }
});

test("Até aqui (resumo do motor) e o aviso do desfecho saem do componente, nos dois modos", () => {
  const desfecho = { aviso: () => "Falta decidir o destino da caixa.", ideias: () => [] };
  for (const ehSala of [false, true]) {
    const host = tela(modeloDaMissao({ mundo: mundoBase(), desfecho, resumo: "- Cruzou a ponte\n\n- Falou com Maíra" }), {}, { ehSala });
    const ateAqui = achar(host, "ate-aqui");
    assert.equal(ateAqui.hidden, false);
    assert.equal(ateAqui.querySelector("summary").textContent, "Até aqui na missão (2)");
    assert.deepEqual([...ateAqui.querySelector("ol").childNodes].map((li) => li.textContent), ["Cruzou a ponte", "Falou com Maíra"]);
    const aviso = achar(host, "aviso-desfecho");
    assert.equal(aviso.textContent, "Falta decidir o destino da caixa.");
    assert.equal(aviso.hidden, false);
    // Sem resumo e com a missão encerrada: os dois somem.
    const fim = tela(modeloDaMissao({ mundo: mundoBase({ objetivoStatus: "concluida" }), desfecho }), {}, { ehSala });
    assert.equal(achar(fim, "ate-aqui").hidden, true);
    assert.equal(achar(fim, "aviso-desfecho").hidden, true);
  }
});

test("caído a 0 PV: o aviso do motor sai do componente; Abandonar só com eventos.abandonar (o solo)", () => {
  const mundo = mundoBase({ vida: 0, avisoCaido: "Você está caído: role o teste contra a morte." });
  for (const ehSala of [false, true]) {
    let abandonou = 0;
    const eventos = ehSala ? {} : { abandonar: () => { abandonou += 1; } };
    const host = tela(modeloDaMissao({ mundo }), eventos, { ehSala });
    const aviso = achar(host, "aviso-caido");
    assert.equal(aviso.hidden, false);
    assert.equal(achar(aviso, "aviso-caido-texto").textContent, "Você está caído: role o teste contra a morte.");
    const botao = aviso.querySelector("button");
    assert.equal(botao.hidden, ehSala);
    if (!ehSala) { botao.click(); assert.equal(abandonou, 1); }
  }
});

// ------------------------------------------------------------------ correção de 31/12 (mesa ao vivo do Erick)
// Mesa = solo + presença, e a presença mora no painel Missão; a Cena (narração, barra, campo e Agir) é a do solo.

test("31/12: a presença da sala (heróis, Faltam, botões da sala) fica no painel Missão, nunca na Cena/narração", () => {
  const host = tela(modeloDaMissao({ mundo: mundoBase(), presenca: presencaDaSala(sala()) }), {}, { ehSala: true });
  const painelMissao = achar(host, "mt-painel-missao");
  const coluna = achar(host, "coluna-log");
  for (const classe of ["mt-presenca", "mt-faltam", "mt-sala-botoes"]) {
    const no = achar(host, classe);
    assert.ok(no.closest(".mt-painel-missao") === painelMissao, classe + " fora do painel Missão");
    assert.equal(no.closest(".coluna-log"), null, classe + " dentro da coluna da Cena");
  }
  // Na Cena só sobra o "Jogaram com você" do cartão de fim, escondido durante a partida.
  assert.deepEqual(coluna.querySelectorAll("[data-presenca]").map((n) => [n.dataset.presenca, n.hidden]), [["amigosNoFim", true]]);
  assert.match(achar(host, "mt-presenca").textContent, /Tainá.*Ravi/);
});

test("31/12: a mesa tem o campo 'O que você faz?' e o Agir; a técnica marcada sai pelo Agir com o texto", () => {
  const enviados = [];
  let campo = null;
  // A barra real (tela-jogo.js, barraDeTecnicas): o toque só põe a técnica no campo (envio.preencher); quem envia é o Agir.
  const tecnicas = (barra, c) => {
    campo = c;
    const b = Object.assign(barra.ownerDocument.createElement("button"), { className: "golpe-tecnica", type: "button" });
    b.addEventListener("click", () => { c.value = "Uso Chama Curta contra o Guarda da Ponte."; b.setAttribute("aria-pressed", "true"); });
    barra.replaceChildren(b);
  };
  const host = tela(modeloDaMissao({ mundo: mundoEmCombate(), presenca: presencaDaSala(sala()) }), { tecnicas, enviar: (t) => enviados.push(t) }, { ehSala: true });
  const form = achar(host, "mt-acao");
  const texto = host.querySelector(".mt-texto");
  const agir = achar(host, "mt-agir");
  assert.equal(form.hidden, false);
  assert.equal(texto.placeholder, "O que você faz?");
  assert.equal(texto.disabled, false);
  assert.equal(agir.textContent, "Agir");
  assert.equal(agir.disabled, false);
  assert.ok(campo === texto, "a barra de técnicas recebe o campo da ação");
  // Barra, campo e Agir na mesma ordem do solo, dentro do formulário da ação.
  assert.ok(achar(host, "mt-tecnicas").closest(".mt-acao") === form && agir.closest(".mt-acao") === form);
  achar(host, "mt-tecnicas").querySelector(".golpe-tecnica").click();
  assert.deepEqual(enviados, [], "o toque na técnica não envia sozinho");
  form.dispatch("submit");
  assert.deepEqual(enviados, ["Uso Chama Curta contra o Guarda da Ponte."]);
});

test("31/12: a mesa em jogo usa o quadro do solo (altura da tela) e a barra de técnicas rola para o lado", async () => {
  const { readFileSync } = await import("node:fs");
  const css = (nome) => readFileSync(new URL("../../static/" + nome, import.meta.url), "utf8").replace(/\s+/g, " ");
  const hud = css("hud-missao.css");
  // O quadro do solo (ux.css: body:has(#jogo…) na altura da tela, sem rolagem da página) vale para a mesa em jogo.
  assert.ok(css("ux.css").includes("body:has(#jogo:not([hidden])) { height: var(--vv-altura, 100dvh); }"));
  assert.ok(hud.includes("body:has(#grupo-mesa[data-em-jogo]:not([hidden]) #grupo-partida:not([hidden])) { height: var(--vv-altura, 100dvh); overflow: hidden; display: flex; flex-direction: column; padding-top: 0; padding-bottom: 0; }"));
  assert.ok(hud.includes("#grupo-mesa[data-em-jogo]:not([hidden]) { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; }"));
  // A barra: a mesma regra nos dois modos, 6 à vista e o resto pela rolagem lateral (sem corte).
  const barra = hud.match(/:is\(#jogo, #grupo-partida, #torre\) :is\(#tecnicas-cena, #grupo-tecnicas-cena, #torre-tecnicas-cena\):not\(:empty\) \{([^}]*)\}/);
  assert.ok(barra, "a regra da barra vale para #grupo-tecnicas-cena");
  assert.match(barra[1], /overflow-x: auto/);
  assert.match(barra[1], /grid-auto-columns: calc\(\(100% - 5 \* var\(--vao\)\) \/ 6\)/);
});

// Cartão 365: o passo pulado se diz pelo objetivo ("Investigar o farol: pulado"), nunca pelo rótulo do resultado
// ("Causa do farol descoberta"), que contava uma descoberta que não aconteceu.
test("cartão 365: marco pulado mostra o objetivo, não o resultado", () => {
  const marcos = [{ id: "causa", rotulo: "Causa do farol descoberta", objetivo: "Investigar o farol", tipo: "narrativo" }, MARCOS[2]];
  const mundo = mundoBase({ marcosConclusao: marcos, progressoConclusao: { causa: "pulado (contornado pela história)" } });
  const textos = achar(tela(modeloDaMissao({ mundo })), "mt-marcos").children.map((li) => li.textContent);
  assert.equal(textos[0], "Investigar o farol: pulado");
  assert.ok(!textos.join(" ").includes("Causa do farol descoberta"));
});

test("cartão 365: recorrente não narrado sai do painel da cena e segue no Diário", () => {
  const npcs = [{ nome: "Velho Bento", apresentado: false, recorrente: true }, { nome: "Oculto", apresentado: false }];
  assert.deepEqual(npcsDoPainel({ npcs }), []);
  assert.deepEqual(npcsDoPainel({ npcs: [{ ...npcs[0], apresentado: true }] }).map((n) => n.nome), ["Velho Bento"]);
  const pessoas = diarioDaMissao({ npcs }).find((s) => s.id === "pessoas");
  assert.ok(pessoas && pessoas.itens.some((t) => t.startsWith("Velho Bento")));
});

test("161: redesenhar no envio separa o bloqueio temporário do pronto marcado", () => {
  for (const pronto of [true, false]) {
    const presenca = presencaDaSala(sala({ minhaAcao: { pronto, texto: "" } }));
    const modelo = modeloDaMissao({ mundo: mundoBase(), presenca });
    const host = tela(modelo, { ocupado: () => true }, { ehSala: true });
    const ideia = host.querySelector(".atalho");
    assert.ok(ideia.disabled);
    assert.equal(ideia.dataset.aguardaEnvio, pronto ? undefined : "1");
  }
});

test("404 · Cena e painel usam o local atual ou, em saves antigos, o lugar", () => {
  for (const local of ["Ponte", ""]) {
    const modelo = modeloDaMissao({ mundo: { local, lugar: "Vale" } });
    assert.equal(modelo.cena.lugar, local || "Vale");
    assert.equal(modelo.missao.local, "Você está em: " + (local || "Vale"));
  }
});
