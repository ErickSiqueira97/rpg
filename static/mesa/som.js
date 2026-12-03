// Som da mesa de dados (Web Audio nativo, sem biblioteca). Sons CC0 do Kenney (Casino Audio e
// Interface Sounds), em MP3 mono de poucos KB, baixados só depois do primeiro toque na página.
//
// Regra do iOS (e dos navegadores em geral): nada toca antes de um gesto da pessoa. O primeiro
// toque/tecla em qualquer lugar da página "libera" o áudio; antes disso, tocar() não faz nada.
// Volume e mudo vêm do perfil (configurarSom); a mesa só chama tocar("critico") etc.

export const SONS = {
  rolarUm: "/static/mesa/recursos/sons/rolar-um.mp3?v=1",
  rolarVarios: "/static/mesa/recursos/sons/rolar-varios.mp3?v=1",
  critico: "/static/mesa/recursos/sons/critico.mp3?v=1",
  falha: "/static/mesa/recursos/sons/falha.mp3?v=1",
};

const estado = { volume: 60, mudo: false, liberado: false, ctx: null, ganho: null, buffers: new Map() };

// Converte o volume do perfil (0 a 100) no ganho do Web Audio (curva suave, 60 ≈ 0,36).
export function ganhoDoVolume(volume) {
  const v = Math.max(0, Math.min(100, Number(volume) || 0)) / 100;
  return +(v * v).toFixed(3);
}

export function configurarSom({ volume, mudo } = {}) {
  if (Number.isFinite(volume)) estado.volume = Math.max(0, Math.min(100, Math.round(volume)));
  if (typeof mudo === "boolean") estado.mudo = mudo;
  if (estado.ganho) estado.ganho.gain.value = ganhoDoVolume(estado.volume);
  if (estado.liberado && !estado.mudo) baixarTodos();
}

export function somAtual() {
  return { volume: estado.volume, mudo: estado.mudo, liberado: estado.liberado };
}

function baixar(nome) {
  if (estado.buffers.has(nome) || !estado.ctx) return estado.buffers.get(nome);
  const promessa = fetch(SONS[nome])
    .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(r.status))))
    .then((dados) => new Promise((ok, falha) => estado.ctx.decodeAudioData(dados, ok, falha)))
    .then((buffer) => { estado.buffers.set(nome, buffer); return buffer; })
    .catch(() => { estado.buffers.delete(nome); return null; });
  estado.buffers.set(nome, promessa);
  return promessa;
}

function baixarTodos() {
  for (const nome of Object.keys(SONS)) baixar(nome);
}

// Chamado no primeiro gesto da pessoa (ver ouvirPrimeiroToque).
export function liberarSom() {
  if (estado.liberado) return;
  const Contexto = typeof window !== "undefined" && (window.AudioContext || window.webkitAudioContext);
  if (!Contexto) return;
  try {
    estado.ctx = new Contexto();
    estado.ganho = estado.ctx.createGain();
    estado.ganho.gain.value = ganhoDoVolume(estado.volume);
    estado.ganho.connect(estado.ctx.destination);
    if (estado.ctx.state === "suspended") estado.ctx.resume();
    estado.liberado = true;
    if (!estado.mudo) baixarTodos();
  } catch {
    estado.ctx = null;
  }
}

let ouvindo = false;
export function ouvirPrimeiroToque(alvo = typeof document !== "undefined" ? document : null) {
  if (ouvindo || !alvo || !alvo.addEventListener) return;
  ouvindo = true;
  const liberar = () => {
    liberarSom();
    for (const tipo of ["pointerdown", "keydown", "touchend"]) alvo.removeEventListener(tipo, liberar, true);
  };
  for (const tipo of ["pointerdown", "keydown", "touchend"]) alvo.addEventListener(tipo, liberar, true);
}

// Toca um som curto. Sem liberação, mudo, volume 0 ou som ainda não baixado: não faz nada.
export function tocar(nome) {
  if (!estado.liberado || estado.mudo || estado.volume <= 0 || !estado.ctx || !SONS[nome]) return false;
  const buffer = estado.buffers.get(nome);
  if (!buffer || typeof buffer.then === "function") {
    baixar(nome);
    return false;
  }
  try {
    if (estado.ctx.state === "suspended") estado.ctx.resume();
    const fonte = estado.ctx.createBufferSource();
    fonte.buffer = buffer;
    fonte.connect(estado.ganho);
    fonte.start();
    return true;
  } catch {
    return false;
  }
}
