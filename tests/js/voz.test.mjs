// Voz do narrador (Fase 0): fila por frase, limpeza só para a fala, rascunho do streaming, parar e o
// aparelho sem voz pt-BR. O speechSynthesis é simulado: cada fala fica na fila até o teste "terminar" ela.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  limparParaFala, dividirFrases, frasesParaFalar, separarFalas, dramatizar, escolherVoz, vozesPtBr, normalizarPrefs, criarNarrador,
  criarServidorSynth, FalaServidor, ganchoDoDado, generoDaVoz, vozServidorDoGenero, normalizarGenero,
} from "../../static/voz.js";

class FalaFalsa {
  constructor(texto) { this.text = texto; this.onend = null; this.onerror = null; }
}

function synthFalso() {
  const s = {
    faladas: [], // tudo que foi para speak(), na ordem
    atual: null, // a fala em curso
    cancelamentos: 0,
    speak(fala) { s.faladas.push(fala.text); s.atual = fala; },
    cancel() { s.cancelamentos += 1; s.atual = null; },
    // Termina a fala em curso (como o navegador faz ao acabar de ler).
    terminar() { const f = s.atual; s.atual = null; if (f && f.onend) f.onend(); },
    terminarTudo() { let n = 0; while (s.atual && n < 100) { s.terminar(); n += 1; } },
  };
  return s;
}

const VOZES = [
  { name: "English", lang: "en-US" },
  { name: "Portugal", lang: "pt-PT" },
  { name: "Luciana", lang: "pt-BR" },
  { name: "Google português do Brasil", lang: "pt_BR" },
];

function narradorLigado(opcoes = {}) {
  const synth = synthFalso();
  const estados = [];
  const n = criarNarrador({ esperar: (ms, fn) => fn(),
    synth, Utterance: FalaFalsa, prefs: { ligada: true, ...(opcoes.prefs || {}) }, genero: opcoes.genero || null,
    ehMecanica: (linha) => /^\s*(?:⚔️|🎲|◈)/u.test(linha), aoMudar: (e) => estados.push(e),
  });
  n.usarVozes(opcoes.vozes || VOZES);
  return { n, synth, estados };
}

test("limpeza: tira emoji e marcação, lê dados, sinais e siglas por extenso", () => {
  assert.equal(limparParaFala("**A porta** range. 🎲 Role 1d20+3!"), "A porta range. Role 1 dê 20 mais 3!");
  assert.equal(limparParaFala("O d20 cai."), "O dê 20 cai.");
  assert.equal(limparParaFala("Dano 2d6 − 1, e você fica com 12/20 PV."), "Dano 2 dê 6 menos 1, e você fica com 12 de 20 pontos de vida.");
  assert.equal(limparParaFala("Bônus +2 na CA e CD 15."), "Bônus mais 2 na classe de armadura e classe de dificuldade 15.");
  assert.equal(limparParaFala("— Quem vem lá? — pergunta o guarda."), "Quem vem lá?, pergunta o guarda.");
  assert.equal(limparParaFala("_sussurra_ #segredo"), "sussurra segredo");
  // Nomes próprios e acentos passam inteiros.
  assert.equal(limparParaFala("Mestre Brejo e Ícaro Dédalo."), "Mestre Brejo e Ícaro Dédalo.");
});

test("limpeza não muda o texto original (é uma cópia para a fala)", () => {
  const original = "**O d20** rola. ⚔️";
  const copia = original;
  limparParaFala(original);
  assert.equal(original, copia);
});

test("frases: divide no fim de frase, guarda aspas e quebra parágrafos", () => {
  assert.deepEqual(dividirFrases("A chuva cai. O sino toca! Quem é?\nNovo parágrafo… sem fim"),
    ["A chuva cai.", "O sino toca!", "Quem é?", "Novo parágrafo…", "sem fim"]);
  assert.deepEqual(dividirFrases("Ele diz: \"Venha.\" E some."), ["Ele diz: \"Venha.\"", "E some."]);
  // Número com ponto não quebra a frase.
  assert.deepEqual(dividirFrases("São 1.500 runas. Pague."), ["São 1.500 runas.", "Pague."]);
});

test("frases parciais: a última, ainda chegando, espera", () => {
  assert.deepEqual(dividirFrases("A chuva cai. O si", { parcial: true }), ["A chuva cai."]);
  assert.deepEqual(dividirFrases("A chuva cai. ", { parcial: true }), ["A chuva cai."]);
  assert.deepEqual(dividirFrases("A chuva cai.", { parcial: true }), []);
});

test("frase longa demais é quebrada na vírgula", () => {
  const longa = ("O vento sopra sobre as torres antigas, " ).repeat(8) + "e tudo silencia.";
  const partes = dividirFrases(longa);
  assert.ok(partes.length > 1);
  assert.ok(partes.every((p) => p.length <= 220));
  assert.equal(partes.join(" ").replace(/\s+/g, " "), longa.replace(/\s+/g, " "));
});

test("só a narração: linhas do motor ficam de fora", () => {
  const texto = "🎲 Atletismo: 14 + 2 = 16 contra CD 12 — sucesso.\n⚔️ Ataque: acerto.\nVocê salta o muro. A guarda não vê.";
  assert.deepEqual(frasesParaFalar(texto, { ehMecanica: (l) => /^\s*(?:🎲|⚔️)/u.test(l) }), ["Você salta o muro.", "A guarda não vê."]);
});

test("vozes: prefere pt-BR, aceita a salva pelo nome e nunca o português de Portugal", () => {
  assert.deepEqual(vozesPtBr(VOZES).map((v) => v.name), ["Luciana", "Google português do Brasil"]);
  assert.equal(escolherVoz(VOZES, "Luciana").name, "Luciana");
  assert.equal(escolherVoz(VOZES, "").name, "Google português do Brasil");
  assert.equal(escolherVoz(VOZES, "Voz de outro celular").name, "Google português do Brasil");
  assert.equal(escolherVoz([{ name: "Portugal", lang: "pt-PT" }, { name: "English", lang: "en-US" }], ""), null);
});

test("vozes: sem nome salvo, a voz de rede ganha da local marcada como padrão", () => {
  const vozes = [
    { name: "Voz compacta do aparelho", lang: "pt-BR", localService: true, default: true },
    { name: "Português (Brasil)", lang: "pt-BR", localService: false },
  ];
  assert.equal(escolherVoz(vozes, "").name, "Português (Brasil)");
  // Mas a salva pelo nome continua mandando.
  assert.equal(escolherVoz(vozes, "Voz compacta do aparelho").name, "Voz compacta do aparelho");
});

test("gancho do dado: os números do motor viram frase de narrador, com o tema na pontuação", () => {
  const teste = { tipo: "teste", rotulo: "Percepção", dados: [18], modo: "normal", natural: 18, total: 21, cd: 15, alvo: "CD", resultado: "sucesso", critico: false };
  assert.equal(ganchoDoDado(teste), "Teste de Percepção. O dado rolou 18. Total 21 contra CD 15. Sucesso!");
  const critico = { ...teste, natural: 20, total: 24, resultado: "sucesso", critico: true };
  assert.equal(ganchoDoDado(critico), "Teste de Percepção. O dado rolou 20. Total 24 contra CD 15. Vinte natural! É um crítico!");
  const falhaCritica = { ...teste, natural: 1, total: 4, resultado: "falha" };
  assert.equal(ganchoDoDado(falhaCritica), "Teste de Percepção. O dado rolou 1. Total 4 contra CD 15. Um no dado… Falha crítica.");
  const ataque = { tipo: "ataque", rotulo: "Ataque", dados: [14], modo: "vantagem", natural: 14, total: 19, cd: 15, alvo: "CA", resultado: "acerto", critico: false };
  assert.equal(ganchoDoDado(ataque), "Ataque. O dado rolou 14, com vantagem. Total 19 contra a defesa 15. Acerto!");
  // Sem rolagem de teste/ataque, ou sem dados, não há gancho.
  assert.equal(ganchoDoDado(null), "");
  assert.equal(ganchoDoDado({ tipo: "tecnica", dados: [10] }), "");
  assert.equal(ganchoDoDado({ tipo: "teste", dados: [] }), "");
});

test("gancho do dado: ataque extra ganha um gancho por golpe", () => {
  const golpe = (natural, total, resultado) => ({ tipo: "ataque", rotulo: "Ataque", dados: [natural], modo: "normal", natural, total, cd: 15, alvo: "CA", resultado, critico: false });
  const resumo = { ...golpe(14, 19, "acerto"), golpes: [golpe(14, 19, "acerto"), golpe(3, 8, "errou")] };
  const gancho = ganchoDoDado(resumo);
  assert.ok(gancho.startsWith("Primeiro golpe: Ataque."));
  assert.ok(gancho.includes("Segundo golpe: Ataque."));
  assert.ok(gancho.includes("Errou."));
});

test("dado no narrador: o gancho sai antes da prosa e o final não repete nem corta o gancho", () => {
  const { n, synth } = narradorLigado();
  n.dado({ tipo: "teste", rotulo: "Atletismo", dados: [19], modo: "normal", natural: 19, total: 24, cd: 13, alvo: "CD", resultado: "sucesso", critico: false });
  assert.deepEqual(synth.faladas, ["Teste de Atletismo."]);
  n.rascunho("Você cruza o lago. O gelo ");
  synth.terminarTudo();
  n.final("Você cruza o lago. O gelo cede na borda.");
  synth.terminarTudo();
  assert.deepEqual(synth.faladas, [
    "Teste de Atletismo.", "O dado rolou 19.", "Total 24 contra classe de dificuldade 13.", "Sucesso!",
    "Você cruza o lago.", "O gelo cede na borda.",
  ]);
  assert.equal(n.estado(), "parado");
});

test("dado com a voz desligada não enfileira nada", () => {
  const synth = synthFalso();
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth, Utterance: FalaFalsa, prefs: { ligada: false } });
  n.usarVozes(VOZES);
  n.dado({ tipo: "teste", rotulo: "Furtividade", dados: [10], natural: 10, total: 12, cd: 12, alvo: "CD", resultado: "sucesso" });
  n.final("A cena segue.");
  assert.deepEqual(synth.faladas, []);
});

test("preferências: velocidade e tom dentro da faixa, desligada por padrão", () => {
  const padrao = { ligada: false, voz: "", velocidade: 1, tom: 1, fonte: "kokoro", vozServidor: "santa_narrador", vozFalas: "auto", dramatizar: true };
  assert.deepEqual(normalizarPrefs(undefined), padrao);
  assert.deepEqual(normalizarPrefs({ ligada: true, velocidade: 3, tom: 0 }), { ...padrao, ligada: true, velocidade: 1.3, tom: 0.5 });
  assert.equal(normalizarPrefs({ fonte: "eleven" }).fonte, "kokoro");
});

test("fila: fala frase a frase conforme o streaming chega, uma de cada vez e com os ajustes", () => {
  const { n, synth } = narradorLigado({ prefs: { velocidade: 1.2, tom: 0.9, voz: "Luciana" } });
  n.rascunho("A chuva ");
  assert.deepEqual(synth.faladas, []); // nada completo ainda
  n.rascunho("A chuva cai. O si");
  assert.deepEqual(synth.faladas, ["A chuva cai."]);
  assert.equal(synth.atual.rate, 1.2);
  assert.equal(synth.atual.pitch, 0.9);
  assert.equal(synth.atual.voice.name, "Luciana");
  n.rascunho("A chuva cai. O sino toca. Alguém ");
  assert.deepEqual(synth.faladas, ["A chuva cai."]); // a segunda espera a primeira acabar
  synth.terminar();
  assert.deepEqual(synth.faladas, ["A chuva cai.", "O sino toca."]);
  n.final("A chuva cai. O sino toca. Alguém bate à porta.");
  synth.terminarTudo();
  assert.deepEqual(synth.faladas, ["A chuva cai.", "O sino toca.", "Alguém bate à porta."]);
  assert.equal(n.estado(), "parado");
});

test("final igual ao rascunho: nada se repete", () => {
  const { n, synth } = narradorLigado();
  n.rascunho("Um. Dois. ");
  synth.terminarTudo();
  n.final("Um. Dois.");
  synth.terminarTudo();
  assert.deepEqual(synth.faladas, ["Um.", "Dois."]);
});

test("final mudou uma frase já lida: a voz corta e retoma da primeira que mudou", () => {
  const { n, synth } = narradorLigado();
  n.rascunho("O guarda dorme. A porta abre. O corredor ");
  synth.terminar(); // "O guarda dorme." acabou; "A porta abre." está saindo
  assert.equal(synth.atual.text, "A porta abre.");
  n.final("O guarda dorme. A porta range e fica fechada. O corredor está escuro.");
  assert.equal(synth.cancelamentos, 1);
  synth.terminarTudo();
  assert.deepEqual(synth.faladas, ["O guarda dorme.", "A porta abre.", "A porta range e fica fechada.", "O corredor está escuro."]);
});

test("rascunho descartado (o narrador recomeça) e parar: silêncio na hora", () => {
  const { n, synth } = narradorLigado();
  n.rascunho("Primeira. Segunda. ");
  n.parar();
  assert.equal(synth.atual, null);
  assert.equal(n.estado(), "parado");
  synth.terminarTudo();
  assert.deepEqual(synth.faladas, ["Primeira."]);
  // O turno novo começa do zero, sem herdar a fila velha.
  n.rascunho("Outra cena. ");
  assert.deepEqual(synth.faladas, ["Primeira.", "Outra cena."]);
});

test("pausar e continuar: retoma da frase interrompida (o pause do Android não volta)", () => {
  const { n, synth, estados } = narradorLigado();
  n.final("Um. Dois. Três.");
  synth.terminar(); // "Dois." saindo
  n.pausar();
  assert.equal(n.estado(), "pausado");
  assert.equal(synth.atual, null);
  n.rascunho("Um. Dois. Três. Quatro. "); // texto chegando com a voz pausada não fala
  assert.equal(synth.atual, null);
  n.continuar();
  synth.terminarTudo();
  assert.deepEqual(synth.faladas, ["Um.", "Dois.", "Dois.", "Três.", "Quatro."]);
  assert.deepEqual(estados, ["falando", "pausado", "falando", "parado"]);
});

test("voz desligada não fala nada; desligar no meio para a fala", () => {
  const synth = synthFalso();
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth, Utterance: FalaFalsa, prefs: { ligada: false } });
  n.usarVozes(VOZES);
  n.final("Nada disso é lido.");
  assert.deepEqual(synth.faladas, []);
  n.configurar({ ligada: true });
  n.final("Agora sim. E mais.");
  n.configurar({ ligada: false });
  assert.equal(synth.atual, null);
  assert.equal(n.estado(), "parado");
});

test("aparelho sem voz pt-BR: não fala, não quebra e avisa que não tem voz", () => {
  const { n, synth } = narradorLigado({ vozes: [{ name: "English", lang: "en-US" }, { name: "Portugal", lang: "pt-PT" }] });
  assert.equal(n.temVoz(), false);
  assert.doesNotThrow(() => { n.rascunho("Uma frase. Outra. "); n.final("Uma frase. Outra."); });
  assert.deepEqual(synth.faladas, []);
  assert.equal(n.exemplo(), false);
});

test("erro do navegador numa frase não trava a fila", () => {
  const { n, synth } = narradorLigado();
  n.final("Um. Dois.");
  const f = synth.atual;
  synth.atual = null;
  f.onerror();
  assert.deepEqual(synth.faladas, ["Um.", "Dois."]);
});

test("speak que explode não derruba o turno", () => {
  const synth = synthFalso();
  synth.speak = () => { throw new Error("bloqueado"); };
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth, Utterance: FalaFalsa, prefs: { ligada: true } });
  n.usarVozes(VOZES);
  assert.doesNotThrow(() => n.final("Um. Dois."));
});

test("módulo sem navegador de voz: iniciar devolve false e as chamadas não quebram", async () => {
  const voz = await import("../../static/voz.js");
  assert.equal(await voz.iniciar({ synth: null, Utterance: null }), false);
  assert.doesNotThrow(() => { voz.rascunho("x. "); voz.final("x."); voz.parar(); voz.configurar({ ligada: true }); });
});

// ---------------------------------------------------------------------------------------------
// Vozes do servidor (edge-tts, Kokoro, Piper): um <audio> só, próxima frase pedida antes, reserva no aparelho.

class AudioFalso {
  constructor() { this.tocados = []; this.src = ""; this.onended = null; this.onerror = null; this.pausado = 0; }
  play() { this.tocados.push(this.src); return Promise.resolve(); }
  pause() { this.pausado += 1; }
  terminar() { if (this.onended) this.onended(); }
}
const espera = () => new Promise((r) => setTimeout(r, 0));

function narradorServidor({ falhar = null } = {}) {
  const pedidos = [];
  const audio = new AudioFalso();
  const reserva = synthFalso();
  const avisos = [];
  const buscar = async (f) => {
    pedidos.push(`${f.motor}/${f.vozId}/${f.rate}:${f.text}`);
    if (falhar && falhar(f)) { const e = new Error("x"); e.codigo = "voz_baixando"; e.mensagem = "A voz está sendo baixada."; throw e; }
    return "blob:" + f.text;
  };
  const servidor = { Utterance: FalaServidor, synth: criarServidorSynth({ buscar, audio, reserva, ReservaUtterance: FalaFalsa, aviso: (t) => avisos.push(t) }) };
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth: reserva, Utterance: FalaFalsa, servidor,
    prefs: { ligada: true, fonte: "kokoro", vozServidor: "pf_dora", velocidade: 1.1 } });
  n.usarVozes(VOZES);
  return { n, audio, reserva, pedidos, avisos };
}

test("servidor: toca frase a frase no mesmo <audio> e já pede a próxima", async () => {
  const { n, audio, pedidos, reserva } = narradorServidor();
  n.final("Um. Dois. Três.");
  await espera();
  assert.deepEqual(audio.tocados, ["blob:Um."]);
  // A fila se aquece com até 3 frases: a 2ª e a 3ª já foram pedidas enquanto a 1ª toca.
  assert.deepEqual(pedidos, ["kokoro/pf_dora/1.1:Um.", "kokoro/pf_dora/1.1:Dois.", "kokoro/pf_dora/1.1:Três."]);
  audio.terminar(); await espera();
  audio.terminar(); await espera();
  assert.deepEqual(audio.tocados, ["blob:Um.", "blob:Dois.", "blob:Três."]);
  assert.equal(pedidos.filter((p) => p.endsWith("Dois.")).length, 1); // pedida uma vez só (cache)
  audio.terminar(); await espera();
  assert.equal(n.estado(), "parado");
  assert.deepEqual(reserva.faladas, []);
});

test("servidor: frase curta não espera a síntese da seguinte (janela de 3 já a pediu)", async () => {
  const { n, audio, pedidos } = narradorServidor();
  n.final("Um. Dois. Três. Quatro.");
  await espera();
  // Antes de a 1ª acabar, as três seguintes já entraram em pedido: nenhuma espera a sua vez.
  assert.deepEqual(pedidos.map((p) => p.split(":")[1]), ["Um.", "Dois.", "Três.", "Quatro."]);
  audio.terminar(); await espera();
  assert.deepEqual(audio.tocados, ["blob:Um.", "blob:Dois."]);
});

test("servidor falhou (modelo baixando): a frase sai na voz do aparelho, sem aviso de bastidor (cartão 293)", async () => {
  const { n, audio, reserva, avisos } = narradorServidor({ falhar: () => true });
  n.final("Um. Dois.");
  await espera(); await espera();
  assert.deepEqual(audio.tocados, []);
  assert.deepEqual(reserva.faladas, ["Um."]);
  reserva.terminar(); await espera(); await espera();
  assert.deepEqual(reserva.faladas, ["Um.", "Dois."]);
  assert.deepEqual(avisos, []);
});

test("servidor falhou sem voz no aparelho: um aviso de jogo, nunca a mensagem do servidor (cartão 293)", async () => {
  const avisos = [];
  const synth = criarServidorSynth({ buscar: async () => { const e = new Error("x"); e.mensagem = "A voz da Microsoft não respondeu."; throw e; },
    audio: new AudioFalso(), aviso: (t) => avisos.push(t) });
  synth.speak({ text: "Um." });
  synth.speak({ text: "Dois." });
  await espera(); await espera();
  assert.deepEqual(avisos, ["A voz não leu esta cena. A narração segue em texto."]);
});

test("servidor: parar corta o áudio e ignora o que ainda estava chegando", async () => {
  const { n, audio } = narradorServidor();
  n.final("Um. Dois.");
  n.parar();
  await espera();
  assert.deepEqual(audio.tocados, []);
  assert.ok(audio.pausado >= 1);
  assert.equal(n.estado(), "parado");
});

// Cartão 295: cada síntese leva segundos e o navegador abre só 6 conexões por site. Pedido de frase velha (texto
// trocado no final, "Parar", turno novo) era deixado no ar e o POST do turno seguinte esperava atrás dele (38 s medidos).
test("servidor: pedido que ninguém vai tocar é abortado (não segura conexão)", async () => {
  const abertos = new Map(); // texto → signal
  const audio = new AudioFalso();
  const synth = criarServidorSynth({ buscar: (f, signal) => new Promise((ok, falha) => {
    abertos.set(f.text, signal);
    signal.addEventListener("abort", () => falha(new DOMException("abortado", "AbortError")));
  }), audio });
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth: null, Utterance: null, servidor: { Utterance: FalaServidor, synth },
    prefs: { ligada: true, fonte: "kokoro", vozServidor: "pf_dora" } });
  const vivos = () => [...abertos].filter(([, s]) => !s.aborted).map(([t]) => t);
  n.final("Um. Dois. Três. Quatro. Cinco. Seis.");
  // A janela é a da vez e as 3 seguintes, mas só 2 seguram conexão (cartão 400); as outras esperam sem rede.
  assert.deepEqual(vivos(), ["Um.", "Dois."]);
  assert.equal(synth.noAr, 4);
  assert.equal(synth.conexoes, 2);
  // O texto final mudou desde a 1ª frase: tudo que era do texto velho sai do ar e da fila; no ar, só a janela nova.
  n.final("Outro um. Outro dois. Outro três. Outro quatro. Outro cinco.");
  await espera();
  assert.deepEqual(vivos(), ["Outro um.", "Outro dois."]);
  assert.equal(synth.noAr, 4);
  assert.equal(synth.conexoes, 2);
  // "Parar" (e o turno novo, que para a voz): nenhum pedido de voz no ar.
  n.parar();
  await espera();
  assert.deepEqual(vivos(), []);
  assert.equal(synth.noAr, 0);
  assert.equal(synth.conexoes, 0);
  assert.equal(n.estado(), "parado");
  // A frase abortada não fica presa no cache: pedida de novo, sai de novo.
  n.final("Outro um.");
  assert.deepEqual(vivos(), ["Outro um."]);
});

// Cartão 400: com a voz do servidor lendo, o Agir/Atacar esperava. A voz segurava até 4 das 6 conexões que o
// navegador abre por site (cada síntese leva segundos) e o POST do turno, a consulta da mesa e os pedidos do fim do
// turno esperavam vaga. Agora a voz usa no máximo 2; o resto espera numa fila própria, sem conexão, e sai em ordem.
test("servidor: a voz nunca segura mais que 2 conexões, e a fila sai na ordem da leitura (cartão 400)", async () => {
  const pendentes = new Map(); // texto → { ok, signal }
  const pedidos = [];
  let maximo = 0;
  const audio = new AudioFalso();
  const synth = criarServidorSynth({ buscar: (f, signal) => new Promise((ok, falha) => {
    pedidos.push(f.text);
    pendentes.set(f.text, { ok, signal });
    signal.addEventListener("abort", () => falha(new DOMException("abortado", "AbortError")));
  }), audio });
  const medir = () => { maximo = Math.max(maximo, synth.conexoes); };
  const sintetizar = async (texto) => { pendentes.get(texto).ok("blob:" + texto); await espera(); medir(); };
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth: null, Utterance: null, servidor: { Utterance: FalaServidor, synth },
    prefs: { ligada: true, fonte: "kokoro", vozServidor: "pf_dora" } });
  n.final("Um. Dois. Três. Quatro. Cinco. Seis. Sete.");
  medir();
  assert.deepEqual(pedidos, ["Um.", "Dois."]);
  assert.equal(synth.noAr, 4); // a janela inteira continua pedida: Três e Quatro esperam vaga
  await sintetizar("Dois."); // a seguinte ficou pronta antes da da vez: a vaga vai para a próxima da fila
  assert.deepEqual(pedidos, ["Um.", "Dois.", "Três."]);
  await sintetizar("Um.");
  assert.deepEqual(audio.tocados, ["blob:Um."]);
  assert.deepEqual(pedidos, ["Um.", "Dois.", "Três.", "Quatro."]);
  // A 1ª terminou: a 2ª já estava pronta e toca na hora; a janela anda e a Cinco entra na fila.
  audio.terminar(); await espera(); medir();
  assert.deepEqual(audio.tocados, ["blob:Um.", "blob:Dois."]);
  assert.deepEqual(pedidos, ["Um.", "Dois.", "Três.", "Quatro."]);
  await sintetizar("Três.");
  assert.deepEqual(pedidos, ["Um.", "Dois.", "Três.", "Quatro.", "Cinco."]);
  assert.ok(maximo <= 2, "a voz segurou " + maximo + " conexões");
  n.parar();
  await espera();
  assert.equal(synth.conexoes, 0);
  assert.equal(synth.noAr, 0);
});

test("servidor: a frase da vez fura a fila da pré-busca (cartão 400)", async () => {
  const pendentes = new Map();
  const pedidos = [];
  const synth = criarServidorSynth({ buscar: (f, signal) => new Promise((ok, falha) => {
    pedidos.push(f.text);
    pendentes.set(f.text, ok);
    signal.addEventListener("abort", () => falha(new DOMException("abortado", "AbortError")));
  }), audio: new AudioFalso() });
  ["A.", "B.", "C.", "D."].forEach((text) => synth.prefetch({ text }));
  assert.deepEqual(pedidos, ["A.", "B."]);
  synth.speak({ text: "D." }); // já estava na fila como pré-busca: passa à frente da C
  synth.speak({ text: "E." }); // nova e da vez: também entra na frente
  pendentes.get("A.")("blob:A."); await espera();
  assert.deepEqual(pedidos, ["A.", "B.", "E."]);
  pendentes.get("B.")("blob:B."); await espera();
  assert.deepEqual(pedidos, ["A.", "B.", "E.", "D."]);
  assert.equal(synth.conexoes, 2);
  // Abortada ainda na fila, a C sai sem ter usado conexão.
  synth.soltar([{ text: "D." }, { text: "E." }]);
  pendentes.get("E.")("blob:E."); pendentes.get("D.")("blob:D."); await espera();
  assert.deepEqual(pedidos, ["A.", "B.", "E.", "D."]);
  assert.equal(synth.conexoes, 0);
  assert.equal(synth.noAr, 0);
});

test("trocar de fonte volta para a voz do aparelho", async () => {
  const { n, audio, reserva } = narradorServidor();
  n.configurar({ fonte: "navegador" });
  n.final("Agora no aparelho.");
  await espera();
  assert.deepEqual(audio.tocados, []);
  assert.deepEqual(reserva.faladas, ["Agora no aparelho."]);
});

test("sem voz pt-BR no aparelho, a voz do servidor ainda fala", async () => {
  const pedidos = [];
  const audio = new AudioFalso();
  const servidor = { Utterance: FalaServidor, synth: criarServidorSynth({ buscar: async (f) => { pedidos.push(f.text); return "blob:" + f.text; }, audio }) };
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth: null, Utterance: null, servidor, prefs: { ligada: true, fonte: "edge", vozServidor: "pt-BR-FranciscaNeural" } });
  assert.equal(n.temVoz(), true);
  n.final("Olá, aventureiro.");
  await espera();
  assert.deepEqual(audio.tocados, ["blob:Olá, aventureiro."]);
});

// ---------------------------------------------------------------------------------------------
// Dramatização: falas de personagens e clima de cada frase.

test("falas: travessão e aspas viram frases de personagem, separadas da narração", () => {
  assert.deepEqual(frasesParaFalar("— Parem! — grita o guarda. — Agora!"), ["“Parem!”", "grita o guarda.", "“Agora!”"]);
  assert.deepEqual(frasesParaFalar("O velho diz: “Fujam. Agora.” E some na névoa."), ["O velho diz:", "“Fujam.”", "“Agora.”", "E some na névoa."]);
  assert.deepEqual(separarFalas('Ela ri: "Nunca." Fim.').map((t) => t.fala), [false, true, false]);
  assert.deepEqual(frasesParaFalar("O velho sorri. — Chegou tarde. — E vira as costas."), ["O velho sorri.", "“Chegou tarde.”", "E vira as costas."]);
});

test("falas no streaming: aspas abertas esperam, aspas fechadas já saem", () => {
  assert.deepEqual(frasesParaFalar("O guarda grita: “Parem", { parcial: true }), ["O guarda grita:"]);
  assert.deepEqual(frasesParaFalar("O guarda grita: “Parem!”", { parcial: true }), ["O guarda grita:", "“Parem!”"]);
  assert.deepEqual(frasesParaFalar("A chuva cai. O sino", { parcial: true }), ["A chuva cai."]);
  assert.deepEqual(frasesParaFalar("A chuva cai. ", { parcial: true }), ["A chuva cai."]);
});

test("dramatizar: pontuação e clima mudam ritmo, tom e pausa", () => {
  const neutra = dramatizar("A porta abre.");
  assert.deepEqual([neutra.velocidade, neutra.tom, neutra.fala], [1, 1, false]);
  const grito = dramatizar("Corra!");
  assert.ok(grito.velocidade > 1 && grito.tom > 1);
  const suspense = dramatizar("A sombra se move…");
  assert.ok(suspense.velocidade < 1 && suspense.pausa > neutra.pausa);
  assert.ok(dramatizar("Quem está aí?").tom > 1);
  const fala = dramatizar("“Fujam.”");
  assert.deepEqual([fala.fala, fala.texto], [true, "Fujam."]);
});

test("servidor: falas de personagens saem na outra voz, e dá para desligar", async () => {
  const { n, pedidos, audio } = narradorServidor();
  n.final("— Parem! — grita o guarda.");
  await espera();
  assert.equal(pedidos[0].split(":")[0].split("/")[1], "pm_alex"); // fala na voz que contrasta
  assert.equal(pedidos[1].split(":")[0].split("/")[1], "pf_dora"); // narração na voz escolhida
  n.parar();
  pedidos.length = 0;
  n.configurar({ dramatizar: false });
  n.final("— Parem! — grita o guarda.");
  await espera();
  assert.ok(pedidos.every((p) => p.includes("/pf_dora/")));
  assert.ok(audio.tocados.length >= 1);
});

test("pausa entre frases: a próxima só sai depois da espera da dramatização", () => {
  const synth = synthFalso();
  const esperas = [];
  const n = criarNarrador({ synth, Utterance: FalaFalsa, prefs: { ligada: true }, esperar: (ms, fn) => esperas.push([ms, fn]) });
  n.usarVozes(VOZES);
  n.final("A sombra se move… Silêncio.");
  assert.deepEqual(synth.faladas, ["A sombra se move…"]);
  synth.terminar();
  assert.deepEqual(synth.faladas, ["A sombra se move…"]);
  assert.ok(esperas[0][0] >= 600);
  esperas[0][1]();
  assert.deepEqual(synth.faladas, ["A sombra se move…", "Silêncio."]);
});

test("abertura de suspense vira frase própria, e o ritmo não passa de +8%", () => {
  assert.deepEqual(frasesParaFalar("De repente, a porta explode em pedaços!"), ["De repente,", "a porta explode em pedaços!"]);
  const abertura = dramatizar("De repente,");
  assert.ok(abertura.pausa >= 400 && abertura.velocidade < 1);
  assert.ok(dramatizar("A porta explode em pedaços!").velocidade <= 1.08);
});

test("Kokoro e Piper: a dramatização não mexe no tom (soaria como fita acelerada)", async () => {
  const tons = [];
  const audio = new AudioFalso();
  const servidor = { Utterance: FalaServidor, synth: criarServidorSynth({ buscar: async (f) => { tons.push(f.pitch); return "blob:" + f.text; }, audio }) };
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth: null, Utterance: null, servidor, prefs: { ligada: true, fonte: "kokoro", vozServidor: "santa_narrador", tom: 0.9 } });
  n.final("Corra! Quem está aí?");
  await espera();
  assert.ok(tons.length >= 1 && tons.every((t) => t === 0.9));
});

// ---------------------------------------------------------------------------------------------
// Gênero da voz: a voz automática segue o corpo do herói ativo (relato do Erick, 21/12: herói
// feminino narrado com voz masculina).

test("gênero da voz: nome conhecido, marcador no nome, prefixo do Kokoro e a voz do Google", () => {
  assert.equal(generoDaVoz({ name: "Microsoft Francisca" }), "feminino");
  assert.equal(generoDaVoz({ name: "Microsoft Antonio" }), "masculino");
  assert.equal(generoDaVoz({ name: "Microsoft Antônio" }), "masculino"); // acento não atrapalha
  assert.equal(generoDaVoz({ name: "Luciana" }), "feminino");
  assert.equal(generoDaVoz({ name: "Daniel" }), "masculino");
  assert.equal(generoDaVoz({ name: "Português (Brasil) Feminino" }), "feminino");
  assert.equal(generoDaVoz({ name: "Voz Masculina do aparelho" }), "masculino");
  assert.equal(generoDaVoz({ name: "Female Voice" }), "feminino"); // "female" antes de "male"
  assert.equal(generoDaVoz({ name: "pf_dora" }), "feminino");
  assert.equal(generoDaVoz({ name: "pm_alex" }), "masculino");
  assert.equal(generoDaVoz({ name: "Google português do Brasil" }), "feminino");
  assert.equal(generoDaVoz({ name: "Voz compacta do aparelho" }), null);
  assert.equal(generoDaVoz({ name: "" }), null);
  assert.equal(generoDaVoz(null), null);
  assert.equal(normalizarGenero("feminino"), "feminino");
  assert.equal(normalizarGenero("outro"), null);
});

test("vozes: o gênero do herói filtra antes do ranking de qualidade (regressão do #371)", () => {
  // Aparelho do relato: a voz feminina do Google vem antes na lista e há vozes naturais dos
  // dois gêneros. Sem gênero, o ranking do #371 escolhe a primeira natural (a masculina, pela
  // ordem da lista); com o herói feminino, quem fala é uma voz feminina.
  const vozes = [
    { name: "Google português do Brasil", lang: "pt-BR", localService: false },
    { name: "Microsoft Antonio Natural", lang: "pt-BR", localService: false },
    { name: "Microsoft Francisca Natural", lang: "pt-BR", localService: false },
  ];
  assert.equal(escolherVoz(vozes, "").name, "Microsoft Antonio Natural"); // o ranking puro do #371
  assert.equal(escolherVoz(vozes, "", "feminino").name, "Microsoft Francisca Natural");
  assert.equal(escolherVoz(vozes, "", "masculino").name, "Microsoft Antonio Natural");
  // A salva pelo nome é a escolha explícita do jogador: vence o gênero do herói.
  assert.equal(escolherVoz(vozes, "Microsoft Antonio Natural", "feminino").name, "Microsoft Antonio Natural");
  assert.equal(escolherVoz(vozes, "", "sem-corpo").name, "Microsoft Antonio Natural"); // gênero inválido = sem filtro
});

test("vozes: sem voz do gênero no aparelho, a melhor disponível lê (teto do aparelho)", () => {
  const vozes = [
    { name: "Daniel", lang: "pt-BR", localService: true, default: true },
    { name: "Microsoft Antonio Natural", lang: "pt-BR", localService: false },
  ];
  // Herói feminino num aparelho que só tem vozes masculinas conhecidas: não fica mudo.
  assert.equal(escolherVoz(vozes, "", "feminino").name, "Microsoft Antonio Natural");
  // Uma voz de gênero desconhecido vem antes de uma do gênero contrário.
  const comNeutra = [...vozes, { name: "Português (Brasil)", lang: "pt-BR", localService: false }];
  assert.equal(escolherVoz(comNeutra, "", "feminino").name, "Português (Brasil)");
});

test("narrador do aparelho: trocou de herói, a próxima frase já sai na voz do gênero novo", () => {
  const vozes = [
    { name: "Luciana", lang: "pt-BR", localService: true },
    { name: "Daniel", lang: "pt-BR", localService: true },
  ];
  const { n, synth } = narradorLigado({ vozes, genero: "feminino" });
  n.final("A névoa abre. O sino toca longe.");
  assert.equal(synth.atual.voice.name, "Luciana"); // 1ª frase: herói feminino
  n.usarGenero("masculino");
  synth.terminar(); // a 1ª acaba e a 2ª sai
  assert.equal(synth.atual.voice.name, "Daniel"); // 2ª frase: herói masculino
  assert.equal(n.genero, "masculino");
});

function narradorServidorGenero(prefs, genero) {
  const pedidos = [];
  const audio = new AudioFalso();
  const servidor = { Utterance: FalaServidor, synth: criarServidorSynth({
    buscar: async (f) => { pedidos.push(`${f.motor}/${f.vozId}:${f.text}`); return "blob:" + f.text; }, audio,
  }) };
  const n = criarNarrador({ esperar: (ms, fn) => fn(), synth: null, Utterance: null, servidor,
    prefs: { ligada: true, ...prefs }, genero });
  return { n, audio, pedidos };
}

test("servidor: o par de narrador do motor segue o gênero do herói (Kokoro e Edge)", async () => {
  // Kokoro: o padrão Santa narrador é masculino; herói feminino ouve a Dora (pf_dora).
  const kokoroF = narradorServidorGenero({ fonte: "kokoro", vozServidor: "santa_narrador" }, "feminino");
  kokoroF.n.final("A névoa abre.");
  await espera();
  assert.deepEqual(kokoroF.pedidos, ["kokoro/pf_dora:A névoa abre."]);
  const kokoroM = narradorServidorGenero({ fonte: "kokoro", vozServidor: "santa_narrador" }, "masculino");
  kokoroM.n.final("A névoa abre.");
  await espera();
  assert.deepEqual(kokoroM.pedidos, ["kokoro/santa_narrador:A névoa abre."]);
  // Edge: Antônio vira Francisca para a herói feminino.
  const edgeF = narradorServidorGenero({ fonte: "edge", vozServidor: "pt-BR-AntonioNeural" }, "feminino");
  edgeF.n.final("A névoa abre.");
  await espera();
  assert.deepEqual(edgeF.pedidos, ["edge/pt-BR-FranciscaNeural:A névoa abre."]);
});

test("servidor: trocou de herói no meio do turno, a frase seguinte muda de voz", async () => {
  const { n, audio, pedidos } = narradorServidorGenero({ fonte: "kokoro", vozServidor: "santa_narrador" }, "masculino");
  n.final("Um. Dois.");
  await espera();
  assert.ok(pedidos.includes("kokoro/santa_narrador:Um."));
  n.usarGenero("feminino");
  audio.terminar(); // a 1ª acaba e a 2ª sai — já na voz da herói nova
  await espera();
  assert.ok(pedidos.includes("kokoro/pf_dora:Dois."));
});

test("servidor: voz fora do par é escolha explícita e fica; Piper não tem feminina no catálogo", () => {
  assert.equal(vozServidorDoGenero("kokoro", "santa_narrador", "feminino"), "pf_dora");
  assert.equal(vozServidorDoGenero("kokoro", "pf_dora", "masculino"), "santa_narrador");
  assert.equal(vozServidorDoGenero("kokoro", "pm_alex", "feminino"), "pm_alex"); // Alex: fora do par
  assert.equal(vozServidorDoGenero("edge", "pt-BR-ThalitaMultilingualNeural", "masculino"), "pt-BR-ThalitaMultilingualNeural");
  // Piper pt-BR só tem vozes masculinas: herói feminino segue na voz escolhida (teto do motor).
  assert.equal(vozServidorDoGenero("piper", "pt_BR-faber-medium", "feminino"), "pt_BR-faber-medium");
  assert.equal(vozServidorDoGenero("kokoro", "santa_narrador", null), "santa_narrador"); // sem herói, sem troca
});
