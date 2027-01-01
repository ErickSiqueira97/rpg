// Voz do narrador (Fase 0 do plano de voz, docs/voz-do-narrador.md): lê a narração em voz alta com a voz
// do próprio aparelho (Web Speech API). Grátis, sem servidor e sem cota. É uma camada opcional: qualquer
// falha aqui é engolida e o turno segue em texto. O app.js só baixa este módulo quando a voz liga.
//
// Regras: lê a prosa do narrador (as linhas do motor ficam de fora), frase a frase conforme o texto
// chega; a única exceção é o gancho do dado, montado dos números do motor quando a rolagem acontece.
// O texto do streaming é rascunho até o "done", e se a versão final mudar uma frase a voz retoma
// dali; parar é um toque, e o app para a voz ao mandar outra ação ou sair da missão. A limpeza abaixo vale
// só para a fala: o texto na tela não muda.

export const VELOCIDADE = { min: 0.8, max: 1.3, padrao: 1 };
export const TOM = { min: 0.5, max: 1.5, padrao: 1 };
export const EXEMPLO = "Senta no brejo, que lá vem história. A névoa abre caminho devagar… — Quem vem lá? — pergunta o guarda. Ninguém responde. A aventura começa!";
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

function semSimbolos(texto) {
  return String(texto || "").replace(/[#*0-9]\uFE0F?\u20E3|[\p{Extended_Pictographic}\p{Emoji_Modifier}\p{Regional_Indicator}\uFE0E\uFE0F\u200D\u20E3\u2190-\u21FF\u25A0-\u27BF\u2B00-\u2BFFⓘ≋]+/gu, " ").replace(/[ \t]+/g, " ").trim();
}

export function limparParaFala(texto) {
  let t = semSimbolos(texto).replace(/[•·⟶]/g, " ");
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

// Falas de personagens: a linha de diálogo com travessão ("— Parem! — grita o guarda.") vira aspas,
// para que a fala e a narração saiam separadas (cada uma com a sua voz).
function travessaoParaAspas(linha) {
  if (!/^\s*[—–]\s*\S/.test(linha)) return linha;
  const partes = linha.replace(/^\s*[—–]\s*/, "").split(/\s+[—–]\s+/);
  return partes.map((parte, i) => (i % 2 === 0 ? `“${parte.trim()}”` : parte.trim())).join(" ");
}

// Numa linha de narração, travessão logo depois de um fim de frase abre a fala ("Ele sorri. — Chegou
// tarde."): dali em diante a linha segue as regras da linha de diálogo.
function abrirFalaNoMeio(linha) {
  if (/^\s*[—–]/.test(linha)) return linha;
  const m = /[.!?…]\s+(?=[—–]\s*\S)/.exec(linha);
  return m ? linha.slice(0, m.index + 1) + "\n" + linha.slice(m.index + m[0].length) : linha;
}

// Divide a prosa em trechos de narração e de fala (entre aspas). Aspas abertas no fim: a fala ainda
// está chegando pelo streaming e continua sendo fala.
export function separarFalas(texto) {
  const prosa = String(texto || "").split("\n").flatMap((l) => abrirFalaNoMeio(l).split("\n")).map(travessaoParaAspas).join("\n");
  const trechos = [];
  let atual = "";
  let fala = false;
  const fechar = () => {
    if (atual.trim()) trechos.push({ texto: atual.trim(), fala });
    atual = "";
  };
  for (const ch of prosa) {
    const abre = ch === "“" || ch === "«" || (ch === '"' && !fala);
    const fecha = ch === "”" || ch === "»" || (ch === '"' && fala);
    if (abre && !fala) { fechar(); fala = true; } else if (fecha && fala) { fechar(); fala = false; } else atual += ch;
  }
  fechar();
  return trechos;
}

// "De repente, a porta explode!": a abertura vira uma frase própria, para a pausa de suspense antes do
// que vem depois.
const ABERTURA = /^((?:de repente|subitamente|então|e então|até que|sem aviso|num instante|nesse instante|nesse momento|mas então),)\s+(?=\S)/i;
function separarAbertura(frase) {
  const m = ABERTURA.exec(frase);
  return m ? [m[1], frase.slice(m[0].length)] : [frase];
}

const temLetra = (f) => /[\p{L}\p{N}]/u.test(f);

// Frases para falar: tira as linhas do motor, separa as falas, limpa e descarta o que ficou vazio.
// Uma frase de personagem volta entre aspas curvas (“…”), que é como o narrador a reconhece.
export function frasesParaFalar(texto, { parcial = false, ehMecanica = () => false } = {}) {
  const linhas = String(texto || "").split("\n");
  // No parcial, a última linha ainda pode estar chegando: não é descartada como mecânica pela metade.
  const prosa = linhas.filter((linha) => !ehMecanica(linha)).join("\n");
  const trechos = separarFalas(prosa);
  // No parcial, só o último trecho pode estar pela metade (os de antes já foram fechados por aspas).
  const fimCompleto = /["”»]\s*$/.test(prosa) || /[.!?…]+["”»’)]*\s+$/.test(prosa) || /\n\s*$/.test(prosa);
  return trechos.flatMap((trecho, i) => {
    const ultimo = i === trechos.length - 1;
    let pedaco = trecho.texto;
    // Parcial com o texto terminado (aspas fechadas ou fim de frase): a última frase já está inteira.
    if (parcial && ultimo && fimCompleto) pedaco += "\n";
    const frases = dividirFrases(pedaco, { parcial: parcial && ultimo }).map(limparParaFala).flatMap(separarAbertura).filter(temLetra);
    return trecho.fala ? frases.map((f) => `“${f}”`) : frases;
  });
}

// ---------------------------------------------------------------------------------------------
// Dramatização: a voz em si não tem emoção, então cada frase ganha ritmo, tom e pausa conforme a
// pontuação e o clima da cena. Os fatores multiplicam os ajustes do jogador e ficam dentro das faixas.

const CLIMA_TENSO = /\b(sangu|grit|golpe|golpei|ataca|ataqu|explod|corr[aeio]|corre[mu]|rug|fúria|furia|lâmina|lamina|espada|fogo|chamas|morr|mort|cuidado|socorro|agora|rápido|rapido|investe|avança|avanca|dispar|desaba|trov)/i;
const CLIMA_CALMO = /\b(sussurr|silênci|silenci|sombra|escur|névoa|nevoa|frio|devagar|murmur|segredo|eco|lentamente|quiet|calm|sono|dorm|suav|antig|lembr)/i;

export function dramatizar(frase) {
  let texto = String(frase || "");
  const fala = /^“[\s\S]*”$/.test(texto);
  if (fala) texto = texto.slice(1, -1);
  let velocidade = 1;
  let tom = 1;
  let pausa = 280;
  const fim = texto.trim().slice(-3);
  if (ABERTURA.test(texto + " x")) return { texto, fala, velocidade: 0.95, tom: 1, pausa: 420 };
  if (/(…|\.\.\.)$/.test(fim)) { velocidade *= 0.9; tom *= 0.97; pausa = 650; }
  else if (/!$/.test(fim)) { velocidade *= 1.07; tom *= 1.05; pausa = 330; }
  else if (/\?$/.test(fim)) { tom *= 1.04; pausa = 380; }
  else if (/[:;,]$/.test(fim) || !/[.!?…]$/.test(fim)) pausa = 120;
  if (CLIMA_TENSO.test(texto)) { velocidade *= 1.06; tom *= 1.02; }
  else if (CLIMA_CALMO.test(texto)) { velocidade *= 0.92; tom *= 0.96; pausa += 150; }
  // Acelerar demais soa robótico: o ritmo varia no máximo de -10% a +8%.
  velocidade = Math.min(1.08, Math.max(0.9, velocidade));
  return { texto, fala, velocidade, tom, pausa };
}

// Voz dos personagens quando o jogador deixa no automático: a outra voz do mesmo motor que mais
// contrasta com a do narrador.
export const VOZ_DAS_FALAS = {
  santa_narrador: "pm_alex", pm_santa: "pm_alex", pm_alex: "santa_narrador", pf_dora: "pm_alex",
  "pt-BR-FranciscaNeural": "pt-BR-AntonioNeural", "pt-BR-AntonioNeural": "pt-BR-FranciscaNeural",
  "pt-BR-ThalitaMultilingualNeural": "pt-BR-AntonioNeural",
  "pt_BR-faber-medium": "pt_BR-cadu-medium", "pt_BR-cadu-medium": "pt_BR-faber-medium", "pt_BR-jeff-medium": "pt_BR-faber-medium",
};

// ---------------------------------------------------------------------------------------------
// O gancho falado da rolagem: o dado é um momento narrado (padrão da casa: crítico, falha e comum,
// com a pausa do som), mas a prosa do narrador não traz os números e as linhas do motor ficam de
// fora da fala. O gancho nasce do resumo estruturado que o motor já manda com o evento "dados"
// (os mesmos números que a mesa de dados mostra na tela) e entra como a primeira frase do turno.
// O tema vai na pontuação, que é o que a dramatização lê: exclamação acelera e sobe o tom,
// reticências desaceleram e alongam a pausa.

const ORDINAIS_GOLPE = ["Primeiro", "Segundo", "Terceiro", "Quarto", "Quinto", "Sexto"];

function desfechoDaRolagem(r, natural) {
  // Cartão 396: o natural só ganha a frase quando concorda com o resultado do servidor.
  if (r.critico === true || (natural === 20 && r.resultado !== "falha")) return "Vinte natural! É um crítico!";
  if (natural === 1 && r.resultado !== "sucesso") return "Um no dado… Falha crítica.";
  if (r.resultado === "sucesso") return "Sucesso!";
  if (r.resultado === "acerto") return "Acerto!";
  if (r.resultado === "crítico") return "É um crítico!";
  if (r.resultado === "sem testemunhas") return "Sem testemunhas!";
  if (r.resultado === "errou" || r.resultado === "erro") return "Errou.";
  if (r.resultado === "falha") return "Falha.";
  if (r.resultado === "visto") return "Você foi visto.";
  if (r.resultado === "duas falhas") return "Duas falhas.";
  return "";
}

function fraseDaRolagem(r, prefixo) {
  const rotulo = String(r.rotulo || "").trim();
  const cabeca = r.tipo === "ataque" ? (rotulo || "Ataque") : `Teste de ${rotulo || "atributo"}`;
  const partes = [`${prefixo}${cabeca}.`];
  const natural = Number(r.natural);
  if (Number.isFinite(natural)) {
    let rolou = `O dado rolou ${natural}`;
    if (r.modo === "vantagem") rolou += ", com vantagem";
    else if (r.modo === "desvantagem") rolou += ", com desvantagem";
    partes.push(rolou + ".");
  }
  const total = Number(r.total);
  const alvo = Number(r.cd);
  if (r.soNatural) {
    partes.push("Só um 20 natural vale.");
  } else if (Number.isFinite(total) && Number.isFinite(alvo)) {
    partes.push(`Total ${total} contra ${r.alvo === "CA" ? "a defesa" : "CD"} ${alvo}.`);
  }
  const fim = desfechoDaRolagem(r, natural);
  if (fim) partes.push(fim);
  // Cartão 434: com custo, a voz diz o mesmo que a mesa ("Falha · passa com custo") antes da prosa contar o avanço.
  if (fim && r.comCusto) partes.push("Mas passa com custo.");
  return partes.join(" ");
}

// Ataque extra vem com um resumo por golpe: um gancho por golpe, na ordem. Sem rolagem de teste ou
// de ataque (ou sem dados), não há gancho: a fala segue só com a prosa.
export function ganchoDoDado(resumo) {
  if (!resumo || !(resumo.dados || []).length) return "";
  if (resumo.tipo !== "teste" && resumo.tipo !== "ataque") return "";
  const golpes = Array.isArray(resumo.golpes)
    ? resumo.golpes.filter((g) => g && (g.dados || []).length)
    : [];
  if (golpes.length > 1) {
    return golpes.map((g, i) => fraseDaRolagem(g, `${ORDINAIS_GOLPE[i] || `${i + 1}º`} golpe: `)).join(" ");
  }
  return fraseDaRolagem(resumo, "");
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

// ---------------------------------------------------------------------------------------------
// Gênero da voz: quem narra segue o corpo do herói ativo (a ficha guarda "masculino"/"feminino").
// Herói feminino ouve voz feminina; masculino, voz masculina. A voz que o jogador escolheu
// nominalmente nos ajustes é escolha explícita dele e continua mandando: o gênero governa o
// automático.

export function normalizarGenero(valor) {
  return valor === "feminino" || valor === "masculino" ? valor : null;
}

// Nomes de vozes pt-BR de gênero conhecido (Microsoft, Google, Samsung e motores locais). Voz
// fora da lista e sem marcador no nome fica sem gênero: é reserva, nunca passa à frente de uma
// voz do gênero do herói.
const VOZES_FEMININAS = ["maria", "francisca", "luciana", "camila", "fernanda", "thalita", "dora", "bruna", "leticia", "raquel", "vitoria", "mariana", "juliana", "beatriz", "larissa", "gabriela", "aline", "carla", "patricia", "helena", "joana"];
const VOZES_MASCULINAS = ["daniel", "felipe", "ricardo", "antonio", "bruno", "jorge", "alex", "rafael", "lucas", "luciano", "pedro", "tiago", "thiago", "cadu", "faber", "jeff", "marcos", "paulo", "carlos", "fernando", "rodrigo", "gustavo", "leonardo", "henrique"];

function semAcento(texto) {
  return String(texto || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

// O gênero de uma voz pelo nome: marcador explícito ("feminino", "female", "mulher"), o prefixo
// dos ids do Kokoro (pf_/pm_), a voz do Google (a pt-BR dela é feminina) ou um nome conhecido.
export function generoDaVoz(voz) {
  const nome = semAcento(voz && voz.name);
  if (!nome) return null;
  if (/feminin|female|mulher/.test(nome)) return "feminino";
  if (/masculin|male|homem/.test(nome)) return "masculino";
  const prefixo = /^p([fm])_/.exec(nome);
  if (prefixo) return prefixo[1] === "f" ? "feminino" : "masculino";
  if (/^google\b/.test(nome)) return "feminino";
  const tokens = nome.split(/[^a-z]+/).filter(Boolean);
  if (tokens.some((t) => VOZES_FEMININAS.includes(t))) return "feminino";
  if (tokens.some((t) => VOZES_MASCULINAS.includes(t))) return "masculino";
  return null;
}

// A voz salva (pelo nome) se existir neste aparelho: escolha explícita do jogador, manda sempre.
// Sem ela, o gênero do herói filtra primeiro e o ranking de qualidade decide dentro do gênero:
// as vozes de rede (Google/Microsoft online, localService === false) são as menos robóticas do
// aparelho e vêm antes da voz local marcada como padrão, que costuma ser a compacta e metálica.
// Sem voz do gênero no aparelho, lê a melhor de gênero desconhecido; sem nenhuma, a melhor pt-BR.
export function escolherVoz(vozes, nome, genero) {
  const pt = vozesPtBr(vozes);
  if (!pt.length) return null;
  const salva = pt.find((v) => v.name === nome);
  if (salva) return salva;
  let candidatas = pt;
  const alvo = normalizarGenero(genero);
  if (alvo) {
    const doGenero = pt.filter((v) => generoDaVoz(v) === alvo);
    const semGenero = pt.filter((v) => generoDaVoz(v) === null);
    candidatas = doGenero.length ? doGenero : (semGenero.length ? semGenero : pt);
  }
  return candidatas.find((v) => /natural|neural/i.test(v.name))
    || candidatas.find((v) => /google/i.test(v.name))
    || candidatas.find((v) => v.localService === false)
    || candidatas.find((v) => v.default)
    || candidatas[0];
}

// Vozes do servidor: cada motor tem o seu par de narrador (a feminina e a masculina) e o
// automático troca dentro do par conforme o herói; uma voz fora do par, escolhida nominalmente,
// fica como o jogador pôs. Gêneros pelo catálogo (app/voz_servidor.py): Francisca, Thalita e
// Dora (pf_dora) são femininas; Antônio, Alex e a Santa narrador (mistura de pm_santa com
// am_onyx, ambos masculinos) são masculinas. O Piper pt-BR do catálogo só tem vozes masculinas
// (Faber, Cadu, Jeff): sem par feminino, a voz escolhida fica.
export const VOZ_SERVIDOR_DO_GENERO = {
  kokoro: { feminino: "pf_dora", masculino: "santa_narrador" },
  edge: { feminino: "pt-BR-FranciscaNeural", masculino: "pt-BR-AntonioNeural" },
  piper: { masculino: "pt_BR-faber-medium" },
};

export function vozServidorDoGenero(fonte, vozAtual, genero) {
  const par = VOZ_SERVIDOR_DO_GENERO[fonte];
  const alvo = par && par[normalizarGenero(genero) || ""];
  if (!alvo || vozAtual === alvo) return vozAtual;
  return Object.values(par).includes(vozAtual) ? alvo : vozAtual;
}

function limitar(valor, faixa) {
  const n = Number(valor);
  if (!Number.isFinite(n)) return faixa.padrao;
  return Math.min(faixa.max, Math.max(faixa.min, Math.round(n * 100) / 100));
}

// Fontes da voz: a do aparelho (Web Speech) ou uma das vozes do servidor (app/voz_servidor.py).
export const FONTES = ["navegador", "edge", "kokoro", "piper"];
export const FONTE_PADRAO = "kokoro";
export const VOZ_SERVIDOR_PADRAO = "santa_narrador";

export function normalizarPrefs(prefs) {
  const p = prefs || {};
  return {
    ligada: p.ligada === true,
    voz: typeof p.voz === "string" ? p.voz.slice(0, 120) : "",
    velocidade: limitar(p.velocidade, VELOCIDADE),
    tom: limitar(p.tom, TOM),
    // Padrão do jogo (12/12): a Santa (narrador) do Kokoro, no servidor.
    fonte: FONTES.includes(p.fonte) ? p.fonte : FONTE_PADRAO,
    vozServidor: typeof p.vozServidor === "string" ? p.vozServidor.slice(0, 60) : (FONTES.includes(p.fonte) ? "" : VOZ_SERVIDOR_PADRAO),
    // Voz das falas de personagens (vozes do servidor): "auto" (a que contrasta), "mesma" ou o id de uma voz.
    vozFalas: typeof p.vozFalas === "string" && p.vozFalas ? p.vozFalas.slice(0, 60) : "auto",
    dramatizar: p.dramatizar !== false,
  };
}

// ---------------------------------------------------------------------------------------------
// Vozes do servidor: cada frase vira um pedido a /api/voz/falar e toca num <audio> só (o iOS libera um
// elemento por toque). A próxima frase já é pedida enquanto a atual toca. Falhou (servidor fora, modelo
// baixando, limite do dia): a mesma frase sai pela voz do aparelho e o jogador é avisado uma vez.

export class FalaServidor {
  constructor(texto) { this.text = texto; this.onend = null; this.onerror = null; }
}

// Cartão 400: no máximo 2 pedidos de voz ao mesmo tempo. O navegador abre só 6 conexões HTTP/1.1 por site e a voz
// chegava a segurar 4 (a frase da vez e as 3 seguintes), cada uma por segundos de síntese; o turno (stream), a
// consulta da mesa, o POST do Agir/Atacar e os pedidos do fim do turno dividiam as 2 que sobravam e esperavam na
// fila. O servidor sintetiza 2 por vez (voz_simultaneas), então o 3º e o 4º pedido só esperavam lá, segurando conexão.
export const VOZ_NO_AR_MAX = 2;

export function criarServidorSynth({ buscar, audio, reserva = null, ReservaUtterance = null, aviso = () => {}, limite = VOZ_NO_AR_MAX } = {}) {
  const cache = new Map(); // chave → Promise<url>
  // Cartão 295: pedidos ainda no ar ou na fila (chave → AbortController). O navegador abre só 6 conexões por site e
  // cada síntese leva segundos: frase velha que ninguém vai tocar não pode segurar conexão (o turno novo esperava atrás).
  const noAr = new Map();
  // Cartão 400: o que passa de `limite` espera aqui, sem conexão, na ordem da leitura; a frase da vez fura a fila.
  const fila = [];
  const naFila = new Map(); // chave → a partida que ainda espera vaga (para a frase da vez furar a fila)
  let ativos = 0;
  const avisados = new Set();
  let geracao = 0;
  const chave = (f) => [f.motor, f.vozId, f.rate, f.pitch, f.text].join("|");
  function bombear() {
    while (ativos < limite && fila.length) fila.shift()();
  }
  // O pedido só vai para a rede quando há vaga; abortado na fila, sai dela sem ter usado conexão nenhuma.
  function agendar(k, f, signal, urgente) {
    return new Promise((ok, falha) => {
      let saiu = false;
      const partir = () => {
        naFila.delete(k);
        if (signal.aborted) return;
        saiu = true;
        ativos += 1;
        let livre = false;
        const liberar = () => { if (livre) return; livre = true; ativos -= 1; bombear(); };
        // Abortado no ar: a vaga volta na hora (o navegador fecha a conexão), sem esperar a promessa do fetch.
        signal.addEventListener("abort", liberar, { once: true });
        let pedido;
        try { pedido = Promise.resolve(buscar(f, signal)); } catch (erro) { pedido = Promise.reject(erro); }
        pedido.then((url) => { liberar(); ok(url); }, (erro) => { liberar(); falha(erro); });
      };
      signal.addEventListener("abort", () => {
        if (saiu) return;
        const i = fila.indexOf(partir);
        if (i >= 0) fila.splice(i, 1);
        naFila.delete(k);
        falha(new DOMException("abortado", "AbortError"));
      }, { once: true });
      naFila.set(k, partir);
      if (urgente) fila.unshift(partir); else fila.push(partir);
      bombear();
    });
  }
  function obter(f, urgente = false) {
    const k = chave(f);
    if (!cache.has(k)) {
      const controle = new AbortController();
      noAr.set(k, controle);
      const pedido = agendar(k, f, controle.signal, urgente);
      cache.set(k, pedido);
      pedido.then(() => noAr.delete(k), () => { noAr.delete(k); cache.delete(k); });
      while (cache.size > 40) {
        const [velha, url] = cache.entries().next().value;
        cache.delete(velha);
        url.then((u) => { try { URL.revokeObjectURL(u); } catch (erro) { /* nada */ } }).catch(() => {});
      }
    } else if (urgente && naFila.has(k)) {
      // Pedida antes como pré-busca e ainda sem vaga: a frase da vez passa à frente das seguintes.
      const partir = naFila.get(k);
      fila.splice(fila.indexOf(partir), 1);
      fila.unshift(partir);
    }
    return cache.get(k);
  }
  function naReserva(f, erro, minha) {
    if (minha !== geracao) return;
    // Cartão 293: a falha do servidor é bastidor. Com a voz do aparelho no lugar, o jogador só ouve; sem ela, um aviso.
    if (!(reserva && ReservaUtterance && f.reserva) && !avisados.has("sem_voz")) {
      avisados.add("sem_voz");
      aviso("A voz não leu esta cena. A narração segue em texto.");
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
  // Aborta os pedidos no ar que não estão em `manter` (sem lista: todos).
  function soltar(manter = []) {
    const ficam = new Set(manter.map(chave));
    for (const [k, controle] of noAr) if (!ficam.has(k)) controle.abort();
  }
  return {
    speak(f) {
      geracao += 1;
      const minha = geracao;
      obter(f, true).then((url) => {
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
      soltar();
    },
    prefetch(f) { obter(f).catch(() => {}); },
    soltar,
    // Pedidos vivos (no ar e na fila) e, destes, os que seguram conexão agora (nunca mais que `limite`).
    get noAr() { return noAr.size; },
    get conexoes() { return ativos; },
  };
}

// ---------------------------------------------------------------------------------------------
// Narrador: fila de frases, uma fala por vez (o próximo sai no fim do anterior).

const normal = (f) => f.replace(/\s+/g, " ").trim().toLowerCase();

const esperarPadrao = (ms, fn) => (ms > 0 ? setTimeout(fn, ms) : fn());

export function criarNarrador({ synth, Utterance, servidor = null, prefs = {}, genero = null, ehMecanica = () => false, aoMudar = () => {}, esperar = esperarPadrao } = {}) {
  let config = normalizarPrefs(prefs);
  let generoHeroi = normalizarGenero(genero); // corpo do herói ativo: a voz automática o segue
  let vozes = [];
  let frases = []; // frases do turno atual, na ordem (já limpas)
  let prefixo = 0; // frases do gancho do dado, à frente da prosa (a prosa é a cauda da lista)
  let proxima = 0; // índice da próxima a sair
  let falando = -1; // índice da que está saindo (-1: nenhuma)
  let pausado = false;
  let geracao = 0; // cancelar invalida os callbacks das falas antigas
  let forcar = false; // "Ouvir exemplo": fala mesmo com a voz desligada

  const usaServidor = () => Boolean(servidor && config.fonte !== "navegador" && config.vozServidor);
  const vozDoAparelho = () => (synth && Utterance ? escolherVoz(vozes, config.voz, generoHeroi) : null);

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

  // A voz do narrador já com o gênero do herói aplicado (fonte servidor).
  const vozNarradorServidor = () => vozServidorDoGenero(config.fonte, config.vozServidor, generoHeroi);

  function vozDoPersonagem(base) {
    if (config.vozFalas === "mesma") return base;
    if (config.vozFalas === "auto") return VOZ_DAS_FALAS[base] || base;
    return config.vozFalas;
  }

  // Monta a fala de uma frase na fonte escolhida (null se não há como falar), já dramatizada.
  function montar(frase) {
    const d = config.dramatizar ? dramatizar(frase) : { ...dramatizar(frase), velocidade: 1, tom: 1, pausa: 0 };
    let tom = d.tom;
    const rate = limitar(config.velocidade * d.velocidade, VELOCIDADE);
    if (usaServidor()) {
      const vozNarrador = vozNarradorServidor();
      const vozId = d.fala && config.dramatizar ? vozDoPersonagem(vozNarrador) : vozNarrador;
      // Kokoro e Piper mudam o tom reamostrando, o que soa como fita acelerada: lá a dramatização mexe
      // só no ritmo e nas pausas. Na Microsoft, o tom é da própria voz e pode variar.
      if (config.fonte !== "edge") tom = 1;
      // Na mesma voz, o personagem se distingue do narrador pelo tom um pouco mais alto (só na Microsoft).
      else if (d.fala && config.dramatizar && vozId === vozNarrador) tom *= 1.08;
      const fala = new servidor.Utterance(d.texto);
      Object.assign(fala, { motor: config.fonte, vozId, rate, pitch: limitar(config.tom * tom, TOM), reserva: vozDoAparelho() });
      return { fala, alvo: servidor.synth, pausa: d.pausa };
    }
    const voz = vozDoAparelho();
    if (!voz) return null;
    if (d.fala && config.dramatizar) tom *= 1.1;
    const fala = new Utterance(d.texto);
    fala.voice = voz;
    fala.lang = voz.lang || "pt-BR";
    fala.rate = rate;
    fala.pitch = limitar(config.tom * tom, TOM);
    return { fala, alvo: synth, pausa: d.pausa };
  }

  // Voz do servidor: a síntese de uma frase leva ~1s, então a fila se aquece com até 3 frases à
  // frente. Com uma só, frase curta acabava antes de a próxima ficar pronta e a fala seguinte
  // demorava a começar (buraco no meio do turno). O cache do synth deduplica os pedidos.
  // O que saiu da janela (a frase da vez e as 3 seguintes) é solto: o texto mudou e ninguém vai tocar.
  function preaquecer() {
    if (!usaServidor() || !servidor.synth.prefetch) return;
    const janela = [];
    for (let i = falando >= 0 ? falando : proxima; i < Math.min(frases.length, proxima + 3); i += 1) {
      try {
        const m = montar(frases[i]);
        if (!m) continue;
        janela.push(m.fala);
        if (i !== falando) servidor.synth.prefetch(m.fala);
      } catch (erro) { /* aquecer é opcional: a fala da vez pede de novo */ }
    }
    if (servidor.synth.soltar) servidor.synth.soltar(janela);
  }

  function falar() {
    if (pausado || falando >= 0 || proxima >= frases.length || !(config.ligada || forcar)) { forcar = forcar && proxima < frases.length; avisar(); return; }
    let montada;
    try { montada = montar(frases[proxima]); } catch (erro) { montada = null; }
    if (!montada) { avisar(); return; }
    const indice = proxima;
    proxima += 1;
    falando = indice;
    const minha = geracao;
    // Entre uma frase e a outra, a pausa da dramatização (mais longa depois de reticências).
    const seguir = () => {
      if (minha !== geracao) return;
      esperar(montada.pausa || 0, () => {
        if (minha !== geracao) return;
        falando = -1;
        falar();
      });
    };
    montada.fala.onend = seguir;
    montada.fala.onerror = seguir;
    try {
      // O Chrome às vezes deixa o speechSynthesis pausado depois de um cancelamento: sem o resume,
      // a fala seguinte fica na fila sem começar.
      if (montada.alvo === synth && synth && synth.paused) { try { synth.resume(); } catch (erro) { /* nada */ } }
      montada.alvo.speak(montada.fala);
      preaquecer();
    } catch (erro) {
      falando = -1;
    }
    avisar();
  }

  // O dado rolou (evento "dados" do turno): o gancho entra à frente da prosa, que ainda está
  // chegando. Se a prosa já começou a sair, o momento passou e o gancho não entra no meio.
  function dado(resumo) {
    if (!(config.ligada || forcar) || proxima > prefixo || falando >= prefixo) return;
    const texto = ganchoDoDado(resumo);
    if (!texto) return;
    const novas = frasesParaFalar(texto, { ehMecanica });
    if (!novas.length) return;
    frases = frases.slice(0, prefixo).concat(novas, frases.slice(prefixo));
    prefixo += novas.length;
    preaquecer();
    falar();
  }

  // Texto acumulado do streaming (rascunho): fala as frases já completas que ainda não saíram.
  // A comparação é com a cauda (a prosa depois do gancho do dado, que não vem no texto).
  function rascunho(texto) {
    const novas = frasesParaFalar(texto, { parcial: true, ehMecanica });
    const cauda = frases.slice(prefixo);
    if (novas.length < cauda.length) return; // o rascunho nunca encolhe; se encolher, o "done" acerta
    for (let i = 0; i < cauda.length; i += 1) {
      if (normal(novas[i]) !== normal(cauda[i])) return; // mudou no meio: espera o texto final
    }
    frases = frases.slice(0, prefixo).concat(novas);
    preaquecer();
    falar();
  }

  // Texto final do turno (só a prosa do narrador). Se uma frase mudou, retoma da primeira que mudou
  // (ou da que estava saindo, se for antes); o que já foi lido igual não se repete. O gancho do dado
  // (o prefixo) nunca é cortado nem repetido: a retomada é sempre depois dele.
  function final(texto) {
    const finais = frasesParaFalar(texto, { ehMecanica });
    const cauda = frases.slice(prefixo);
    let igual = 0;
    while (igual < cauda.length && igual < finais.length && normal(cauda[igual]) === normal(finais[igual])) igual += 1;
    const jaSaiu = Math.max(0, (falando >= 0 ? falando + 1 : proxima) - prefixo);
    if (igual < jaSaiu) {
      const retomar = falando >= 0 ? Math.min(prefixo + igual, falando) : prefixo + igual;
      cancelar();
      proxima = retomar;
    }
    frases = frases.slice(0, prefixo).concat(finais);
    if (proxima > frases.length) proxima = frases.length;
    preaquecer();
    falar();
  }

  function parar() {
    cancelar();
    forcar = false;
    frases = [];
    prefixo = 0;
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
    else if (antes.fonte !== config.fonte || antes.vozServidor !== config.vozServidor || antes.vozFalas !== config.vozFalas) cancelar();
  }

  function usarVozes(lista) {
    vozes = Array.from(lista || []);
    falar();
  }

  // Trocou o herói (ou o corpo dele na Ficha): a próxima frase já sai na voz do gênero novo.
  // A frase em curso termina como começou; a fila monta cada fala na hora de sair.
  function usarGenero(g) {
    generoHeroi = normalizarGenero(g);
  }

  // "Ouvir exemplo": lê o trecho de exemplo (narração e uma fala) com os ajustes da vez, mesmo com a
  // voz desligada.
  function exemplo() {
    parar();
    let montada;
    try { montada = montar(EXEMPLO); } catch (erro) { montada = null; }
    if (!montada) return false;
    frases = frasesParaFalar(EXEMPLO);
    forcar = true;
    falar();
    return true;
  }

  return {
    rascunho, final, dado, parar, pausar, continuar, configurar, usarVozes, usarGenero, exemplo, estado,
    temVoz: () => usaServidor() || Boolean(vozDoAparelho()),
    get config() { return { ...config }; },
    get genero() { return generoHeroi; },
    get frases() { return frases.slice(); },
  };
}

// ---------------------------------------------------------------------------------------------
// Ligação com a página (o app.js chama iniciar uma vez, ao baixar o módulo).

let narrador = null;
let opcoesApp = {};
let vozesAparelho = [];
let generoAtual = null; // corpo do herói ativo, informado pelo app.js (a voz automática o segue)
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
  aviso("Este aparelho não tem voz em português. Escolha uma voz do jogo nos ajustes, ou a narração segue em texto.");
}

// Pede o áudio de uma frase ao servidor (com o login da conta) e devolve uma URL blob: para o <audio>.
async function buscarAudio(fala, signal) {
  const resposta = await fetch("/api/voz/falar", {
    method: "POST",
    signal,
    headers: { "Content-Type": "application/json" },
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
    const resposta = await fetch("/api/voz/motores");
    motoresServidor = resposta.ok ? (await resposta.json()).motores || [] : [];
  } catch (erro) {
    motoresServidor = [];
  }
  return motoresServidor;
}

function opcao(valor, texto, selecionada, desabilitada = false) {
  const item = document.createElement("option");
  item.value = valor;
  item.textContent = semSimbolos(texto) || "Voz";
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
    const escolhida = escolherVoz(vozesAparelho, config.voz, generoAtual);
    seletor.replaceChildren(...vozes.map((v) => opcao(v.name,
      semSimbolos(v.name).replace(/^(Microsoft|Google)\s+/i, "").replace(/\s*\(.*\)\s*$/, "") || v.name, escolhida && v.name === escolhida.name)));
    quantas = vozes.length;
  } else {
    const motor = (motoresServidor || []).find((m) => m.id === config.fonte);
    const vozes = motor ? motor.vozes : [];
    const efetiva = vozServidorDoGenero(config.fonte, config.vozServidor, generoAtual);
    seletor.replaceChildren(...vozes.map((v) => opcao(v.id, v.nome + (motor.instalado ? "" : " (indisponível)"),
      v.id === efetiva, !motor.instalado)));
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
  preencherFalas(config);
}

// "Voz dos personagens": só faz sentido com voz do servidor e com a emoção ligada.
function preencherFalas(config) {
  const dramatizarCaixa = el("voz-dramatizar");
  if (dramatizarCaixa) dramatizarCaixa.checked = config.dramatizar;
  const falas = el("voz-falas");
  if (!falas) return;
  const motor = (motoresServidor || []).find((m) => m.id === config.fonte);
  const vozes = config.fonte !== "navegador" && motor ? motor.vozes : [];
  const automatica = vozes.find((v) => v.id === VOZ_DAS_FALAS[vozServidorDoGenero(config.fonte, config.vozServidor, generoAtual)]);
  falas.replaceChildren(
    opcao("auto", "Automática" + (automatica ? ` (${automatica.nome})` : ""), config.vozFalas === "auto"),
    opcao("mesma", "A mesma do narrador", config.vozFalas === "mesma"),
    ...vozes.map((v) => opcao(v.id, v.nome, v.id === config.vozFalas)),
  );
  falas.disabled = !vozes.length || !config.dramatizar;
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
  if (motor && !motor.instalado) aviso("Estas vozes ainda estão indisponíveis. A voz do aparelho segue lendo.");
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
  const dramatizarCaixa = el("voz-dramatizar");
  if (dramatizarCaixa) dramatizarCaixa.addEventListener("change", () => { salvar({ dramatizar: dramatizarCaixa.checked }); preencherAjustes(); });
  const falas = el("voz-falas");
  if (falas) falas.addEventListener("change", () => salvar({ vozFalas: falas.value }));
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
  generoAtual = normalizarGenero(opcoes.genero);
  narrador = criarNarrador({ synth, Utterance, servidor, prefs: opcoes.prefs, genero: generoAtual, ehMecanica: opcoes.ehMecanica, aoMudar: mostrarFaixa });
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
export function dado(resumo) { if (narrador) narrador.dado(resumo); }
export function parar() { if (narrador) narrador.parar(); }
// O app.js avisa quando o herói ativo muda (ou o corpo dele, na Ficha): a voz automática passa a
// seguir o gênero novo da próxima frase em diante.
export function generoDoHeroi(corpo) {
  generoAtual = normalizarGenero(corpo);
  if (narrador) {
    narrador.usarGenero(generoAtual);
    preencherAjustes();
  }
}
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
