// Voz do narrador (Fase 0 do plano de voz, docs/voz-do-narrador.md): lê a narração em voz alta com a voz
// do próprio aparelho (Web Speech API). Grátis, sem servidor e sem cota. É uma camada opcional: qualquer
// falha aqui é engolida e o turno segue em texto. O app.js só baixa este módulo quando a voz liga.
//
// Regras: lê só a prosa do narrador (as linhas do motor ficam de fora), frase a frase conforme o texto
// chega; o texto do streaming é rascunho até o "done", e se a versão final mudar uma frase a voz retoma
// dali; parar é um toque, e o app para a voz ao mandar outra ação ou sair da missão. A limpeza abaixo vale
// só para a fala: o texto na tela não muda.

export const VELOCIDADE = { min: 0.8, max: 1.3, padrao: 1 };
export const TOM = { min: 0.5, max: 1.5, padrao: 1 };
export const EXEMPLO = "Senta no brejo, que lá vem história. A névoa abre caminho, e a aventura começa.";
// Frases muito longas são quebradas na vírgula: o Chrome corta falas longas no meio.
const FRASE_MAX = 220;

// ---------------------------------------------------------------------------------------------
// Texto: limpeza só para a fala e divisão em frases.

const SIGLAS = [
  [/\bPVs?\b/g, "pontos de vida"],
  [/\bPEs?\b/g, "pontos de energia"],
  [/\bCA\b/g, "classe de armadura"],
  [/\bCD\b/g, "classe de dificuldade"],
  [/\bXP\b/g, "experiência"],
  [/\bNPCs?\b/g, "personagem"],
];

export function limparParaFala(texto) {
  let t = String(texto || "");
  t = t.replace(/[\p{Extended_Pictographic}\u{1F1E6}-\u{1F1FF}︎️‍⃣]/gu, "");
  // Glifos do motor e enfeites que não são letras.
  t = t.replace(/[\u2190-\u21FF\u2022\u00B7\u25A0-\u25FF\u2600-\u27BF\u27F6\u224B]/g, " ");
  // Marcações (negrito, itálico, títulos, código).
  t = t.replace(/[*_`#~^|<>{}[\]\\]/g, "");
  // Dados: "2d6+3" → "2 dê 6 mais 3"; "d20" → "dê 20".
  t = t.replace(/\b(\d*)[dD](\d+)\b(?:\s*([+\-−])\s*(\d+))?/g, (_m, qtd, faces, sinal, extra) => {
    let fala = (qtd ? qtd + " " : "") + "dê " + faces;
    if (sinal) fala += (sinal === "+" ? " mais " : " menos ") + extra;
    return fala;
  });
  t = t.replace(/(^|[\s(])\+(\d)/g, "$1mais $2");
  t = t.replace(/(^|[\s(])[−-](\d)/g, "$1menos $2");
  t = t.replace(/(\d)\s*\/\s*(\d)/g, "$1 de $2");
  t = t.replace(/(\d)\s*%/g, "$1 por cento");
  t = t.replace(/\s&\s/g, " e ");
  for (const [sigla, fala] of SIGLAS) t = t.replace(sigla, fala);
  // Travessão de fala no começo some; no meio vira pausa.
  t = t.replace(/^\s*[—–]\s*/gm, "");
  t = t.replace(/\s+[—–]\s+/g, ", ");
  t = t.replace(/[—–]/g, ", ");
  t = t.replace(/\s+/g, " ").replace(/\s+([,.!?;:…])/g, "$1").replace(/,\s*,/g, ",").trim();
  return t;
}

// Fim de frase: ponto, exclamação, interrogação ou reticências, com aspas ou parêntese de fecho.
const FIM = /[.!?…]+["”»’)]*/g;

function quebrarLonga(frase) {
  if (frase.length <= FRASE_MAX) return [frase];
  const partes = [];
  let resto = frase;
  while (resto.length > FRASE_MAX) {
    const corte = Math.max(resto.lastIndexOf(", ", FRASE_MAX), resto.lastIndexOf("; ", FRASE_MAX));
    const ponto = corte > 40 ? corte + 1 : resto.lastIndexOf(" ", FRASE_MAX);
    if (ponto <= 0) break;
    partes.push(resto.slice(0, ponto).trim());
    resto = resto.slice(ponto).trim();
  }
  if (resto) partes.push(resto);
  return partes;
}

// Divide o texto em frases. Com `parcial`, o trecho depois do último fim de frase fica de fora
// (ainda está chegando pelo streaming); sem ele, o resto também vira frase.
export function dividirFrases(texto, { parcial = false } = {}) {
  const frases = [];
  for (const bloco of String(texto || "").split(/\n+/)) {
    let inicio = 0;
    FIM.lastIndex = 0;
    let m;
    while ((m = FIM.exec(bloco))) {
      const fim = m.index + m[0].length;
      // Fim de frase só conta quando vem espaço ou o fim do bloco depois.
      if (fim < bloco.length && !/\s/.test(bloco[fim])) continue;
      const frase = bloco.slice(inicio, fim).trim();
      if (frase) frases.push(frase);
      inicio = fim;
    }
    const resto = bloco.slice(inicio).trim();
    if (resto) frases.push(resto);
  }
  // No parcial, a última frase pode estar pela metade: só sai quando outra começar depois dela.
  if (parcial) {
    const texto2 = String(texto || "");
    const completo = /[.!?…]+["”»’)]*\s+$/.test(texto2) || /\n\s*$/.test(texto2);
    if (!completo) frases.pop();
  }
  return frases.flatMap(quebrarLonga);
}

// Frases para falar: tira as linhas do motor, limpa e descarta o que ficou vazio.
export function frasesParaFalar(texto, { parcial = false, ehMecanica = () => false } = {}) {
  const linhas = String(texto || "").split("\n");
  // No parcial, a última linha ainda pode estar chegando: não é descartada como mecânica pela metade.
  const prosa = linhas.filter((linha) => !ehMecanica(linha)).join("\n");
  return dividirFrases(prosa, { parcial }).map(limparParaFala).filter((f) => /[\p{L}\p{N}]/u.test(f));
}

// ---------------------------------------------------------------------------------------------
// Vozes do aparelho.

function idioma(voz) {
  return String((voz && voz.lang) || "").replace("_", "-").toLowerCase();
}

export function vozesPtBr(vozes) {
  const lista = Array.from(vozes || []);
  const br = lista.filter((v) => idioma(v) === "pt-br");
  // Sem pt-BR exato, aceita "pt" genérico, mas não o português de Portugal.
  return br.length ? br : lista.filter((v) => idioma(v) === "pt");
}

// A voz salva (pelo nome) se existir neste aparelho; senão a melhor pt-BR que houver.
export function escolherVoz(vozes, nome) {
  const pt = vozesPtBr(vozes);
  if (!pt.length) return null;
  return pt.find((v) => v.name === nome)
    || pt.find((v) => /natural|neural|google|online/i.test(v.name))
    || pt.find((v) => v.default)
    || pt[0];
}

function limitar(valor, faixa) {
  const n = Number(valor);
  if (!Number.isFinite(n)) return faixa.padrao;
  return Math.min(faixa.max, Math.max(faixa.min, Math.round(n * 100) / 100));
}

// Fontes da voz: a do aparelho (Web Speech) ou uma das vozes do servidor (app/voz_servidor.py).
export const FONTES = ["navegador", "edge", "kokoro", "piper"];

export function normalizarPrefs(prefs) {
  const p = prefs || {};
  return {
    ligada: p.ligada === true,
    voz: typeof p.voz === "string" ? p.voz.slice(0, 120) : "",
    velocidade: limitar(p.velocidade, VELOCIDADE),
    tom: limitar(p.tom, TOM),
    fonte: FONTES.includes(p.fonte) ? p.fonte : "navegador",
    vozServidor: typeof p.vozServidor === "string" ? p.vozServidor.slice(0, 60) : "",
  };
}

// ---------------------------------------------------------------------------------------------
// Vozes do servidor: cada frase vira um pedido a /api/voz/falar e toca num <audio> só (o iOS libera um
// elemento por toque). A próxima frase já é pedida enquanto a atual toca. Falhou (servidor fora, modelo
// baixando, limite do dia): a mesma frase sai pela voz do aparelho e o jogador é avisado uma vez.

export class FalaServidor {
  constructor(texto) { this.text = texto; this.onend = null; this.onerror = null; }
}

export function criarServidorSynth({ buscar, audio, reserva = null, ReservaUtterance = null, aviso = () => {} } = {}) {
  const cache = new Map(); // chave → Promise<url>
  const avisados = new Set();
  let geracao = 0;
  const chave = (f) => [f.motor, f.vozId, f.rate, f.pitch, f.text].join("|");
  function obter(f) {
    const k = chave(f);
    if (!cache.has(k)) {
      const pedido = buscar(f);
      cache.set(k, pedido);
      pedido.catch(() => cache.delete(k));
      while (cache.size > 40) {
        const [velha, url] = cache.entries().next().value;
        cache.delete(velha);
        url.then((u) => { try { URL.revokeObjectURL(u); } catch (erro) { /* nada */ } }).catch(() => {});
      }
    }
    return cache.get(k);
  }
  function naReserva(f, erro, minha) {
    if (minha !== geracao) return;
    const codigo = (erro && erro.codigo) || "voz_falhou";
    if (!avisados.has(codigo)) {
      avisados.add(codigo);
      aviso((erro && erro.mensagem) || "A voz do servidor não respondeu. A voz do aparelho leu no lugar.");
    }
    if (reserva && ReservaUtterance && f.reserva) {
      try {
        const u = new ReservaUtterance(f.text);
        u.voice = f.reserva;
        u.lang = f.reserva.lang || "pt-BR";
        u.rate = f.rate;
        u.pitch = f.pitch;
        u.onend = () => { if (minha === geracao && f.onend) f.onend(); };
        u.onerror = () => { if (minha === geracao && f.onerror) f.onerror(); };
        reserva.speak(u);
        return;
      } catch (erro2) { /* cai no pular */ }
    }
    if (f.onerror) f.onerror();
  }
  return {
    speak(f) {
      geracao += 1;
      const minha = geracao;
      obter(f).then((url) => {
        if (minha !== geracao) return undefined;
        audio.onended = () => { if (minha === geracao && f.onend) f.onend(); };
        audio.onerror = () => naReserva(f, null, minha);
        audio.src = url;
        return audio.play();
      }).catch((erro) => naReserva(f, erro, minha));
    },
    cancel() {
      geracao += 1;
      try { audio.pause(); } catch (erro) { /* nada */ }
      try { if (reserva) reserva.cancel(); } catch (erro) { /* nada */ }
    },
    prefetch(f) { obter(f).catch(() => {}); },
  };
}

// ---------------------------------------------------------------------------------------------
// Narrador: fila de frases, uma fala por vez (o próximo sai no fim do anterior).

const normal = (f) => f.replace(/\s+/g, " ").trim().toLowerCase();

export function criarNarrador({ synth, Utterance, servidor = null, prefs = {}, ehMecanica = () => false, aoMudar = () => {} } = {}) {
  let config = normalizarPrefs(prefs);
  let vozes = [];
  let frases = []; // frases do turno atual, na ordem (já limpas)
  let proxima = 0; // índice da próxima a sair
  let falando = -1; // índice da que está saindo (-1: nenhuma)
  let pausado = false;
  let geracao = 0; // cancelar invalida os callbacks das falas antigas

  const usaServidor = () => Boolean(servidor && config.fonte !== "navegador" && config.vozServidor);
  const vozDoAparelho = () => (synth && Utterance ? escolherVoz(vozes, config.voz) : null);

  const estado = () => (pausado ? "pausado" : falando >= 0 || proxima < frases.length ? "falando" : "parado");
  let ultimoEstado = "parado";
  function avisar() {
    const agora = estado();
    if (agora === ultimoEstado) return;
    ultimoEstado = agora;
    try { aoMudar(agora); } catch (erro) { /* a tela não pode derrubar a voz */ }
  }

  function cancelar() {
    geracao += 1;
    falando = -1;
    try { if (synth) synth.cancel(); } catch (erro) { /* nada a fazer */ }
    try { if (servidor) servidor.synth.cancel(); } catch (erro) { /* nada a fazer */ }
  }

  // Monta a fala de uma frase na fonte escolhida (null se não há como falar).
  function montar(texto) {
    if (usaServidor()) {
      const fala = new servidor.Utterance(texto);
      Object.assign(fala, { motor: config.fonte, vozId: config.vozServidor, rate: config.velocidade, pitch: config.tom, reserva: vozDoAparelho() });
      return { fala, alvo: servidor.synth };
    }
    const voz = vozDoAparelho();
    if (!voz) return null;
    const fala = new Utterance(texto);
    fala.voice = voz;
    fala.lang = voz.lang || "pt-BR";
    fala.rate = config.velocidade;
    fala.pitch = config.tom;
    return { fala, alvo: synth };
  }

  function falar() {
    if (pausado || falando >= 0 || proxima >= frases.length || !config.ligada) { avisar(); return; }
    let montada;
    try { montada = montar(frases[proxima]); } catch (erro) { montada = null; }
    if (!montada) { avisar(); return; }
    const indice = proxima;
    proxima += 1;
    falando = indice;
    const minha = geracao;
    const seguir = () => {
      if (minha !== geracao) return;
      falando = -1;
      falar();
    };
    montada.fala.onend = seguir;
    montada.fala.onerror = seguir;
    try {
      montada.alvo.speak(montada.fala);
      // Voz do servidor: a próxima frase já vai sendo pedida enquanto esta toca.
      if (montada.alvo.prefetch && proxima < frases.length) {
        const seguinte = montar(frases[proxima]);
        if (seguinte) montada.alvo.prefetch(seguinte.fala);
      }
    } catch (erro) {
      falando = -1;
    }
    avisar();
  }

  // Texto acumulado do streaming (rascunho): fala as frases já completas que ainda não saíram.
  function rascunho(texto) {
    const novas = frasesParaFalar(texto, { parcial: true, ehMecanica });
    if (novas.length < frases.length) return; // o rascunho nunca encolhe; se encolher, o "done" acerta
    for (let i = 0; i < frases.length; i += 1) {
      if (normal(novas[i]) !== normal(frases[i])) return; // mudou no meio: espera o texto final
    }
    frases = novas;
    falar();
  }

  // Texto final do turno (só a prosa do narrador). Se uma frase mudou, retoma da primeira que mudou
  // (ou da que estava saindo, se for antes); o que já foi lido igual não se repete.
  function final(texto) {
    const finais = frasesParaFalar(texto, { ehMecanica });
    let igual = 0;
    while (igual < frases.length && igual < finais.length && normal(frases[igual]) === normal(finais[igual])) igual += 1;
    const jaSaiu = falando >= 0 ? falando + 1 : proxima;
    if (igual < jaSaiu) {
      const retomar = falando >= 0 ? Math.min(igual, falando) : igual;
      cancelar();
      proxima = retomar;
    }
    frases = finais;
    if (proxima > frases.length) proxima = frases.length;
    falar();
  }

  function parar() {
    cancelar();
    frases = [];
    proxima = 0;
    pausado = false;
    avisar();
  }

  // Pausa por conta própria (o pause() do Android não volta): cancela e lembra a frase da vez.
  function pausar() {
    if (pausado || estado() === "parado") return;
    const voltar = falando >= 0 ? falando : proxima;
    cancelar();
    proxima = voltar;
    pausado = true;
    avisar();
  }

  function continuar() {
    if (!pausado) return;
    pausado = false;
    falar();
  }

  function configurar(mudanca) {
    const antes = config;
    config = normalizarPrefs({ ...config, ...mudanca });
    if (!config.ligada) parar();
    else if (antes.fonte !== config.fonte || antes.vozServidor !== config.vozServidor) cancelar();
  }

  function usarVozes(lista) {
    vozes = Array.from(lista || []);
    falar();
  }

  // "Ouvir exemplo": fala só a frase de exemplo com os ajustes da vez, mesmo com a voz desligada.
  function exemplo() {
    parar();
    let montada;
    try { montada = montar(EXEMPLO); } catch (erro) { montada = null; }
    if (!montada) return false;
    try {
      montada.alvo.speak(montada.fala);
      return true;
    } catch (erro) {
      return false;
    }
  }

  return {
    rascunho, final, parar, pausar, continuar, configurar, usarVozes, exemplo, estado,
    temVoz: () => usaServidor() || Boolean(vozDoAparelho()),
    get config() { return { ...config }; },
    get frases() { return frases.slice(); },
  };
}

// ---------------------------------------------------------------------------------------------
// Ligação com a página (o app.js chama iniciar uma vez, ao baixar o módulo).

let narrador = null;
let opcoesApp = {};
let vozesAparelho = [];
let motoresServidor = null; // resposta de /api/voz/motores (baixada ao abrir os ajustes)

function el(id) {
  return typeof document !== "undefined" ? document.getElementById(id) : null;
}

function carregarVozes(synth) {
  return new Promise((pronto) => {
    if (!synth) { pronto([]); return; }
    const agora = synth.getVoices();
    if (agora && agora.length) { pronto(agora); return; }
    let feito = false;
    const fim = () => { if (feito) return; feito = true; pronto(synth.getVoices() || []); };
    try { synth.addEventListener("voiceschanged", fim, { once: true }); } catch (erro) { /* navegador antigo */ }
    setTimeout(fim, 1500);
  });
}

function mostrarFaixa(estado) {
  const faixa = el("voz-faixa");
  if (!faixa) return;
  faixa.hidden = estado === "parado";
  const pausar = el("voz-pausar");
  if (pausar) {
    pausar.textContent = estado === "pausado" ? "Continuar" : "Pausar";
    pausar.setAttribute("aria-pressed", String(estado === "pausado"));
  }
}

function aviso(texto) {
  if (opcoesApp.aviso) opcoesApp.aviso(texto);
}

function avisoSemVoz() {
  aviso("Este aparelho não tem voz em português. Escolha uma voz do servidor nos ajustes, ou a narração segue em texto.");
}

// Pede o áudio de uma frase ao servidor (com o login da conta) e devolve uma URL blob: para o <audio>.
async function buscarAudio(fala) {
  const token = opcoesApp.token ? opcoesApp.token() : "";
  const resposta = await fetch("/api/voz/falar", {
    method: "POST",
    headers: Object.assign({ "Content-Type": "application/json" }, token ? { Authorization: "Bearer " + token } : {}),
    body: JSON.stringify({ motor: fala.motor, voz: fala.vozId, texto: fala.text, velocidade: fala.rate, tom: fala.pitch }),
  });
  if (!resposta.ok) {
    const dados = await resposta.json().catch(() => ({}));
    const erro = new Error(dados.mensagem || "A voz do servidor não respondeu.");
    erro.codigo = dados.codigo || "voz_falhou";
    erro.mensagem = dados.mensagem;
    throw erro;
  }
  return URL.createObjectURL(await resposta.blob());
}

async function carregarMotores() {
  if (motoresServidor) return motoresServidor;
  try {
    const token = opcoesApp.token ? opcoesApp.token() : "";
    const resposta = await fetch("/api/voz/motores", { headers: token ? { Authorization: "Bearer " + token } : {} });
    motoresServidor = resposta.ok ? (await resposta.json()).motores || [] : [];
  } catch (erro) {
    motoresServidor = [];
  }
  return motoresServidor;
}

function opcao(valor, texto, selecionada, desabilitada = false) {
  const item = document.createElement("option");
  item.value = valor;
  item.textContent = texto;
  item.selected = Boolean(selecionada);
  item.disabled = Boolean(desabilitada);
  return item;
}

function preencherAjustes() {
  const seletor = el("voz-escolha");
  if (!seletor || !narrador) return;
  const config = narrador.config;
  const fonte = el("voz-fonte");
  if (fonte) fonte.value = config.fonte;
  const ajustes = el("voz-ajustes");
  if (ajustes) ajustes.dataset.fonte = config.fonte;
  let quantas = 0;
  if (config.fonte === "navegador") {
    const vozes = vozesPtBr(vozesAparelho);
    const escolhida = escolherVoz(vozesAparelho, config.voz);
    seletor.replaceChildren(...vozes.map((v) => opcao(v.name,
      v.name.replace(/^(Microsoft|Google)\s+/i, "").replace(/\s*\(.*\)\s*$/, "") || v.name, escolhida && v.name === escolhida.name)));
    quantas = vozes.length;
  } else {
    const motor = (motoresServidor || []).find((m) => m.id === config.fonte);
    const vozes = motor ? motor.vozes : [];
    seletor.replaceChildren(...vozes.map((v) => opcao(v.id, v.nome + (motor.instalado ? "" : " (não instalada no servidor)"),
      v.id === config.vozServidor, !motor.instalado)));
    quantas = motor && motor.instalado ? vozes.length : 0;
  }
  seletor.disabled = !quantas;
  const semVoz = el("voz-sem-pt");
  if (semVoz) semVoz.hidden = config.fonte !== "navegador" || quantas > 0;
  const velocidade = el("voz-velocidade");
  if (velocidade) velocidade.value = String(config.velocidade);
  const tom = el("voz-tom");
  if (tom) tom.value = String(config.tom);
  const exemplo = el("voz-exemplo");
  if (exemplo) exemplo.disabled = !quantas;
}

function salvar(mudanca) {
  if (!narrador) return;
  narrador.configurar(mudanca);
  if (opcoesApp.salvar) opcoesApp.salvar(narrador.config);
}

// Trocou a fonte: a primeira voz dela entra no lugar (a do servidor precisa da lista de vozes).
async function trocarFonte(fonte) {
  if (fonte === "navegador") {
    salvar({ fonte });
    preencherAjustes();
    return;
  }
  const motores = await carregarMotores();
  const motor = motores.find((m) => m.id === fonte);
  const atual = narrador.config.vozServidor;
  const vozServidor = motor && motor.vozes.some((v) => v.id === atual) ? atual : (motor && motor.vozes[0] ? motor.vozes[0].id : "");
  salvar({ fonte, vozServidor });
  preencherAjustes();
  if (motor && !motor.instalado) aviso(motor.nome + " ainda não está instalado no servidor. A voz do aparelho segue lendo.");
}

function ligarControles() {
  const pausar = el("voz-pausar");
  if (pausar) pausar.addEventListener("click", () => (narrador.estado() === "pausado" ? narrador.continuar() : narrador.pausar()));
  const parar = el("voz-parar");
  if (parar) parar.addEventListener("click", () => narrador.parar());
  const fonte = el("voz-fonte");
  if (fonte) fonte.addEventListener("change", () => { trocarFonte(fonte.value); });
  const seletor = el("voz-escolha");
  if (seletor) seletor.addEventListener("change", () => salvar(narrador.config.fonte === "navegador" ? { voz: seletor.value } : { vozServidor: seletor.value }));
  const velocidade = el("voz-velocidade");
  if (velocidade) velocidade.addEventListener("change", () => salvar({ velocidade: Number(velocidade.value) }));
  const tom = el("voz-tom");
  if (tom) tom.addEventListener("change", () => salvar({ tom: Number(tom.value) }));
  const exemplo = el("voz-exemplo");
  if (exemplo) exemplo.addEventListener("click", () => { if (!narrador.exemplo()) avisoSemVoz(); });
}

// Baixa as vozes do aparelho e liga os botões. Sem Web Speech, só as vozes do servidor funcionam.
export async function iniciar(opcoes = {}) {
  if (narrador) return true;
  const janela = typeof window !== "undefined" ? window : globalThis;
  const synth = "synth" in opcoes ? opcoes.synth : janela.speechSynthesis;
  const Utterance = "Utterance" in opcoes ? opcoes.Utterance : janela.SpeechSynthesisUtterance;
  // Um <audio> só, o mesmo que o app.js libera no toque (no iPhone, só o elemento liberado toca).
  if (!opcoes.audio && !janela.rpgVozAudio && typeof Audio !== "undefined") janela.rpgVozAudio = new Audio();
  const audio = opcoes.audio || janela.rpgVozAudio || null;
  if (!(synth && Utterance) && !audio) return false;
  opcoesApp = opcoes;
  const servidor = audio ? {
    Utterance: FalaServidor,
    synth: criarServidorSynth({ buscar: opcoes.buscar || buscarAudio, audio, reserva: synth, ReservaUtterance: Utterance, aviso }),
  } : null;
  narrador = criarNarrador({ synth, Utterance, servidor, prefs: opcoes.prefs, ehMecanica: opcoes.ehMecanica, aoMudar: mostrarFaixa });
  if (typeof document !== "undefined") ligarControles();
  vozesAparelho = await carregarVozes(synth);
  narrador.usarVozes(vozesAparelho);
  try {
    if (synth) synth.addEventListener("voiceschanged", () => { vozesAparelho = synth.getVoices(); narrador.usarVozes(vozesAparelho); preencherAjustes(); });
  } catch (erro) { /* nada */ }
  preencherAjustes();
  if (narrador.config.ligada && !narrador.temVoz()) avisoSemVoz();
  return true;
}

// Chamadas do app.js (todas seguras antes do iniciar e com a voz desligada).
export function rascunho(texto) { if (narrador) narrador.rascunho(texto); }
export function final(texto) { if (narrador) narrador.final(texto); }
export function parar() { if (narrador) narrador.parar(); }
export function configurar(prefs) {
  if (!narrador) return;
  narrador.configurar(prefs);
  preencherAjustes();
  if (narrador.config.ligada && !narrador.temVoz()) avisoSemVoz();
}
export async function ajustes() {
  preencherAjustes();
  await carregarMotores();
  preencherAjustes();
}
