// Trilha original do anúncio, gerada por código (sem amostras de terceiros: livre de direitos).
// Drone em ré menor + impactos nas trocas de cena + chacoalhar dos dados + sino nos críticos.
// Uso: node gerar-trilha.mjs  →  public/audio/trilha.wav (44,1 kHz, estéreo, 16 bits)
import fs from "node:fs";
import path from "node:path";

const TAXA = 44100;
const FPS = 30;
const DURACAO = 1062 / FPS; // igual a DURACAO em src/Anuncio.tsx
const N = Math.ceil(DURACAO * TAXA);
const E = new Float32Array(N), D = new Float32Array(N);

// Sorteio determinístico (a trilha sai igual toda vez).
let semente = 1234567;
const rnd = () => ((semente = (semente * 1664525 + 1013904223) >>> 0) / 4294967296);
const q = (f) => f / FPS; // quadro → segundos

function somar(t0, dur, fn, pan = 0) {
  const i0 = Math.max(0, Math.floor(t0 * TAXA)), i1 = Math.min(N, Math.floor((t0 + dur) * TAXA));
  const ge = Math.cos((pan + 1) * Math.PI / 4), gd = Math.sin((pan + 1) * Math.PI / 4);
  for (let i = i0; i < i1; i++) {
    const v = fn((i - i0) / TAXA);
    E[i] += v * ge;
    D[i] += v * gd;
  }
}

// ------------------------------------------------------------------ drone (ré menor)
const NOTAS = [73.42, 110.0, 146.83, 174.61, 220.0];
let lpE = 0, lpD = 0;
for (let i = 0; i < N; i++) {
  const t = i / TAXA;
  const entrada = Math.min(1, t / 1.8), saida = Math.min(1, (DURACAO - t) / 1.6);
  let v = 0;
  NOTAS.forEach((f, k) => {
    const lfo = 0.6 + 0.4 * Math.sin(2 * Math.PI * (0.07 + k * 0.031) * t + k);
    v += Math.sin(2 * Math.PI * f * t + Math.sin(2 * Math.PI * 0.2 * t) * 0.6) * lfo * (k < 2 ? 0.16 : 0.07);
    v += Math.sin(2 * Math.PI * f * 2.003 * t) * 0.015; // brilho leve
  });
  const vento = (rnd() * 2 - 1) * 0.05;
  lpE += 0.02 * (v + vento - lpE);
  lpD += 0.02 * (v - vento - lpD);
  const g = entrada * saida * 0.9;
  E[i] += (lpE * 0.55 + v * 0.45) * g;
  D[i] += (lpD * 0.55 + v * 0.45) * g;
}

// ------------------------------------------------------------------ efeitos
const impacto = (t0, forca = 1) => somar(t0, 1.6, (t) => {
  const f = 38 + 70 * Math.exp(-t * 9);
  const corpo = Math.sin(2 * Math.PI * f * t) * Math.exp(-t * 3.2);
  const ataque = (rnd() * 2 - 1) * Math.exp(-t * 40) * 0.5;
  return (corpo * 0.9 + ataque) * forca;
});

const clique = (t0, pan, forca = 1) => somar(t0, 0.06, (t) => {
  const tom = Math.sin(2 * Math.PI * (1900 + rnd() * 1400) * t) * 0.5;
  return ((rnd() * 2 - 1) * 0.7 + tom) * Math.exp(-t * 95) * 0.55 * forca;
}, pan);

// Dados quicando: batidas cada vez mais próximas e fracas, depois o rolar curto.
function chacoalhar(t0, dados = 1, dur = 1.25) {
  for (let d = 0; d < dados; d++) {
    let t = t0 + 0.12 * d + rnd() * 0.05, intervalo = 0.2, forca = 1;
    // Para quando o tempo acaba OU quando as batidas ficam rápidas/fracas demais (a série converge).
    while (t < t0 + dur && intervalo > 0.012 && forca > 0.05) {
      clique(t, (rnd() * 2 - 1) * 0.6, forca);
      t += intervalo * (0.7 + rnd() * 0.5);
      intervalo *= 0.82;
      forca *= 0.86;
    }
  }
}

const sino = (t0, base = 880, forca = 1) => somar(t0, 3.2, (t) => {
  const parciais = [[1, 1], [2.01, 0.5], [2.76, 0.35], [4.07, 0.2], [5.4, 0.12]];
  let v = 0;
  for (const [m, a] of parciais) v += Math.sin(2 * Math.PI * base * m * t) * a * Math.exp(-t * (1.6 + m * 0.6));
  return v * 0.32 * forca * Math.min(1, t * 400);
});

const sopro = (t0, dur = 0.7, forca = 0.5) => somar(t0, dur, (t) => {
  const env = Math.sin(Math.PI * Math.min(1, t / dur));
  return (rnd() * 2 - 1) * env * env * 0.22 * forca;
});

const acorde = (t0, forca = 1) => [146.83, 220, 293.66, 349.23, 440].forEach((f, k) => somar(t0, 3.4, (t) =>
  Math.sin(2 * Math.PI * f * t) * Math.exp(-t * 0.9) * Math.min(1, t * 30) * 0.09 * forca, (k - 2) * 0.3));

// Tempos das cenas (quadros, iguais a CENAS em src/Anuncio.tsx).
const CENAS = { mundo: 96, historia: 198, mesa: 348, saga: 504, campanha: 624, ranqueado: 744, cosmeticos: 882, chamada: 954 };

// 1. Gancho: o d20 cai e para no 20.
chacoalhar(q(2) + 0.28, 1, 1.15);
impacto(q(46), 0.9);
sino(q(48), 880, 1.1);
sino(q(49), 1318.5, 0.5);

// Trocas de cena.
Object.values(CENAS).forEach((f, k) => { impacto(q(f), k === 0 ? 0.85 : 0.6); sopro(q(f) - 0.35, 0.5, 0.5); });

// 4. Mesa: três dados rolando, linhas do resultado entrando e o SUCESSO.
chacoalhar(q(CENAS.mesa + 10) + 0.25, 3, 1.3);
for (let i = 0; i < 4; i++) clique(q(CENAS.mesa + 82 + 6 + i * 7), 0, 0.5);
sino(q(CENAS.mesa + 82 + 34), 783.99, 1);
sino(q(CENAS.mesa + 82 + 35), 1174.7, 0.45);

// 7. Ranqueado: destaque do crítico e a subida de divisão até Mestre.
sopro(q(CENAS.ranqueado + 30), 0.6, 0.8);
sino(q(CENAS.ranqueado + 34), 659.25, 0.5);
for (let k = 0; k < 6; k++) clique(q(CENAS.ranqueado + 64 + k * 12), (k - 2.5) * 0.25, 0.7);
sino(q(CENAS.ranqueado + 124), 1046.5, 1);

// 8. Cosméticos: brilho.
[1318.5, 1567.98, 2093].forEach((f, k) => sino(q(CENAS.cosmeticos + 4 + k * 5), f, 0.35));

// 9. Chamada: acorde final e o botão.
acorde(q(CENAS.chamada), 1.2);
impacto(q(CENAS.chamada + 26), 0.5);
sino(q(CENAS.chamada + 26), 587.33, 0.7);

// ------------------------------------------------------------------ mixagem e WAV
let pico = 0;
for (let i = 0; i < N; i++) pico = Math.max(pico, Math.abs(E[i]), Math.abs(D[i]));
const ganho = 0.89 / pico; // -1 dBFS
const dados = Buffer.alloc(N * 4);
for (let i = 0; i < N; i++) {
  const sat = (x) => Math.tanh(x * ganho * 1.15) / Math.tanh(1.15);
  dados.writeInt16LE(Math.round(Math.max(-1, Math.min(1, sat(E[i]))) * 32767), i * 4);
  dados.writeInt16LE(Math.round(Math.max(-1, Math.min(1, sat(D[i]))) * 32767), i * 4 + 2);
}
const cab = Buffer.alloc(44);
cab.write("RIFF", 0); cab.writeUInt32LE(36 + dados.length, 4); cab.write("WAVE", 8);
cab.write("fmt ", 12); cab.writeUInt32LE(16, 16); cab.writeUInt16LE(1, 20); cab.writeUInt16LE(2, 22);
cab.writeUInt32LE(TAXA, 24); cab.writeUInt32LE(TAXA * 4, 28); cab.writeUInt16LE(4, 32); cab.writeUInt16LE(16, 34);
cab.write("data", 36); cab.writeUInt32LE(dados.length, 40);
const saida = path.resolve("public/audio/trilha.wav");
fs.mkdirSync(path.dirname(saida), { recursive: true });
fs.writeFileSync(saida, Buffer.concat([cab, dados]));
console.log("trilha:", saida, (DURACAO).toFixed(2) + " s");
