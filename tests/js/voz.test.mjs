// Voz do narrador (Fase 0): fila por frase, limpeza só para a fala, rascunho do streaming, parar e o
// aparelho sem voz pt-BR. O speechSynthesis é simulado: cada fala fica na fila até o teste "terminar" ela.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  limparParaFala, dividirFrases, frasesParaFalar, escolherVoz, vozesPtBr, normalizarPrefs, criarNarrador,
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
  const n = criarNarrador({
    synth, Utterance: FalaFalsa, prefs: { ligada: true, ...(opcoes.prefs || {}) },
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

test("preferências: velocidade e tom dentro da faixa, desligada por padrão", () => {
  assert.deepEqual(normalizarPrefs(undefined), { ligada: false, voz: "", velocidade: 1, tom: 1 });
  assert.deepEqual(normalizarPrefs({ ligada: true, velocidade: 3, tom: 0 }), { ligada: true, voz: "", velocidade: 1.3, tom: 0.5 });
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
  const n = criarNarrador({ synth, Utterance: FalaFalsa, prefs: { ligada: false } });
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
  const n = criarNarrador({ synth, Utterance: FalaFalsa, prefs: { ligada: true } });
  n.usarVozes(VOZES);
  assert.doesNotThrow(() => n.final("Um. Dois."));
});

test("módulo sem navegador de voz: iniciar devolve false e as chamadas não quebram", async () => {
  const voz = await import("../../static/voz.js");
  assert.equal(await voz.iniciar({ synth: null, Utterance: null }), false);
  assert.doesNotThrow(() => { voz.rascunho("x. "); voz.final("x."); voz.parar(); voz.configurar({ ligada: true }); });
});
