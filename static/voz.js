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

export function normalizarPrefs(prefs) {
  const p = prefs || {};
  return {
    ligada: p.ligada === true,
    voz: typeof p.voz === "string" ? p.voz.slice(0, 120) : "",
    velocidade: limitar(p.velocidade, VELOCIDADE),
    tom: limitar(p.tom, TOM),
  };
}

// ---------------------------------------------------------------------------------------------
// Narrador: fila de frases, uma fala por vez (o próximo sai no fim do anterior).

const normal = (f) => f.replace(/\s+/g, " ").trim().toLowerCase();

export function criarNarrador({ synth, Utterance, prefs = {}, ehMecanica = () => false, aoMudar = () => {} } = {}) {
  let config = normalizarPrefs(prefs);
  let vozes = [];
  let frases = []; // frases do turno atual, na ordem (já limpas)
  let proxima = 0; // índice da próxima a sair
  let falando = -1; // índice da que está saindo (-1: nenhuma)
  let pausado = false;
  let geracao = 0; // cancelar invalida os callbacks das falas antigas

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
    try { synth.cancel(); } catch (erro) { /* nada a fazer */ }
  }

  function falar() {
    if (pausado || falando >= 0 || proxima >= frases.length || !config.ligada) { avisar(); return; }
    const voz = escolherVoz(vozes, config.voz);
    if (!voz) { avisar(); return; }
    const indice = proxima;
    proxima += 1;
    falando = indice;
    const minha = geracao;
    let fala;
    try {
      fala = new Utterance(frases[indice]);
      fala.voice = voz;
      fala.lang = voz.lang || "pt-BR";
      fala.rate = config.velocidade;
      fala.pitch = config.tom;
      const seguir = () => {
        if (minha !== geracao) return;
        falando = -1;
        falar();
      };
      fala.onend = seguir;
      fala.onerror = seguir;
      synth.speak(fala);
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
    config = normalizarPrefs({ ...config, ...mudanca });
    if (!config.ligada) parar();
  }

  function usarVozes(lista) {
    vozes = Array.from(lista || []);
    falar();
  }

  // "Ouvir exemplo": fala só a frase de exemplo com os ajustes da vez, mesmo com a voz desligada.
  function exemplo() {
    const voz = escolherVoz(vozes, config.voz);
    if (!voz) return false;
    parar();
    try {
      const fala = new Utterance(EXEMPLO);
      fala.voice = voz;
      fala.lang = voz.lang || "pt-BR";
      fala.rate = config.velocidade;
      fala.pitch = config.tom;
      synth.speak(fala);
      return true;
    } catch (erro) {
      return false;
    }
  }

  return {
    rascunho, final, parar, pausar, continuar, configurar, usarVozes, exemplo, estado,
    temVoz: () => Boolean(escolherVoz(vozes, config.voz)),
    get config() { return { ...config }; },
    get frases() { return frases.slice(); },
  };
}

// ---------------------------------------------------------------------------------------------
// Ligação com a página (o app.js chama iniciar uma vez, ao baixar o módulo).

let narrador = null;
let opcoesApp = {};

function el(id) {
  return typeof document !== "undefined" ? document.getElementById(id) : null;
}

function carregarVozes(synth) {
  return new Promise((pronto) => {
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

function avisoSemVoz() {
  if (opcoesApp.aviso) opcoesApp.aviso("Este aparelho não tem voz em português. A narração segue em texto.");
}

function preencherAjustes() {
  const seletor = el("voz-escolha");
  if (!seletor || !narrador) return;
  const vozes = vozesPtBr(narrador._vozes || []);
  const escolhida = escolherVoz(narrador._vozes || [], narrador.config.voz);
  seletor.replaceChildren(...vozes.map((v) => {
    const opcao = document.createElement("option");
    opcao.value = v.name;
    opcao.textContent = v.name.replace(/^(Microsoft|Google)\s+/i, "").replace(/\s*\(.*\)\s*$/, "") || v.name;
    opcao.selected = Boolean(escolhida && v.name === escolhida.name);
    return opcao;
  }));
  seletor.disabled = !vozes.length;
  const semVoz = el("voz-sem-pt");
  if (semVoz) semVoz.hidden = vozes.length > 0;
  const velocidade = el("voz-velocidade");
  if (velocidade) velocidade.value = String(narrador.config.velocidade);
  const tom = el("voz-tom");
  if (tom) tom.value = String(narrador.config.tom);
  const exemplo = el("voz-exemplo");
  if (exemplo) exemplo.disabled = !vozes.length;
}

function salvar(mudanca) {
  if (!narrador) return;
  narrador.configurar(mudanca);
  if (opcoesApp.salvar) opcoesApp.salvar(narrador.config);
}

function ligarControles() {
  const pausar = el("voz-pausar");
  if (pausar) pausar.addEventListener("click", () => (narrador.estado() === "pausado" ? narrador.continuar() : narrador.pausar()));
  const parar = el("voz-parar");
  if (parar) parar.addEventListener("click", () => narrador.parar());
  const seletor = el("voz-escolha");
  if (seletor) seletor.addEventListener("change", () => salvar({ voz: seletor.value }));
  const velocidade = el("voz-velocidade");
  if (velocidade) velocidade.addEventListener("change", () => salvar({ velocidade: Number(velocidade.value) }));
  const tom = el("voz-tom");
  if (tom) tom.addEventListener("change", () => salvar({ tom: Number(tom.value) }));
  const exemplo = el("voz-exemplo");
  if (exemplo) exemplo.addEventListener("click", () => { if (!narrador.exemplo()) avisoSemVoz(); });
}

// Baixa as vozes do aparelho e liga os botões. Devolve false se o navegador não fala.
export async function iniciar(opcoes = {}) {
  if (narrador) return true;
  const janela = typeof window !== "undefined" ? window : globalThis;
  const synth = opcoes.synth || janela.speechSynthesis;
  const Utterance = opcoes.Utterance || janela.SpeechSynthesisUtterance;
  if (!synth || !Utterance) return false;
  opcoesApp = opcoes;
  narrador = criarNarrador({ synth, Utterance, prefs: opcoes.prefs, ehMecanica: opcoes.ehMecanica, aoMudar: mostrarFaixa });
  ligarControles();
  const vozes = await carregarVozes(synth);
  narrador._vozes = vozes;
  narrador.usarVozes(vozes);
  try { synth.addEventListener("voiceschanged", () => { narrador._vozes = synth.getVoices(); narrador.usarVozes(narrador._vozes); preencherAjustes(); }); } catch (erro) { /* nada */ }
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
export function ajustes() { preencherAjustes(); }
