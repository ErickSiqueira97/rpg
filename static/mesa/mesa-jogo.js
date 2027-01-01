// Mesa de dados dentro do jogo (histórias e duelos).
//
// Recebe o pedido que o servidor montou (grupos de dados já rolados e resumo mecânico)
// e só encena: o jogador clica no próprio d20; dano, inimigos e perigos rolam sozinhos.
// Nada aqui calcula resultado. Ao terminar, libera a mesa 3D e deixa só o resumo em texto.

import { abrirMesa } from "./mesa.js";
import { tocar, configurarSom, somAtual, ouvirPrimeiroToque } from "./som.js";
import { criarTelaCheia, esperarFolha } from "../rolagem-tela-cheia.js?v=2";

const MAX_POR_LANCE = 12;

const SVG_NS = "http://www.w3.org/2000/svg";
// O alto-falante da voz do narrador (#voz-alternar): corpo, ondas (ligado) ou o X (mudo).
function iconeSom(mudo) {
  if (typeof document.createElementNS !== "function") return null; // DOM mínimo (testes): fica só o aria-label
  const svg = document.createElementNS(SVG_NS, "svg");
  const atributos = { viewBox: "0 0 24 24", width: "22", height: "22", fill: "none", stroke: "currentColor",
    "stroke-width": "1.7", "stroke-linejoin": "round", "stroke-linecap": "round", "aria-hidden": "true", focusable: "false" };
  Object.entries(atributos).forEach(([k, v]) => svg.setAttribute(k, v));
  const caminhos = ["M4 9h4l5-4v14l-5-4H4Z", mudo ? "M16 9l5 6M21 9l-5 6" : "M16 9a4 4 0 0 1 0 6M18.5 6.5a7.5 7.5 0 0 1 0 11"];
  caminhos.forEach((d) => {
    const path = document.createElementNS(SVG_NS, "path");
    path.setAttribute("d", d);
    svg.append(path);
  });
  return svg;
}

function no(tag, classe, texto) {
  const el = document.createElement(tag);
  if (classe) el.className = classe;
  if (texto != null) el.textContent = texto;
  return el;
}

const sinal = (v) => (v >= 0 ? "+" + v : String(v));

// Linha de um cartão: o servidor manda a conta inteira do dano ("1d6+2 = 3 contundente (dado: 1)");
// sem ela, a fórmula e o valor ("1d6 = 3", "2d6 = 3 + 2"). Nunca "D6 3", que se lia "D63".
export function textoDoGrupo(g) {
  return `${g.rotulo}: ${g.conta || valorDosDados(g.dados)}`;
}

function valorDosDados(dados) {
  const valores = dados.map((d) => String(d.valor));
  return `${formulaDosDados(dados)} = ${valores.join(" + ")}`;
}

// Quem assiste à rolagem de outro jogador (duelos): "Seu ataque" vira "Ataque de <nome>".
const DE_OUTRO = [
  [/^Seu dano \(reação\)$/, (n) => `Dano de ${n} (reação)`],
  [/^Seu ataque$/, (n) => `Ataque de ${n}`],
  [/^Seu dano$/, (n) => `Dano de ${n}`],
  [/^Sua técnica$/, (n) => `Técnica de ${n}`],
  [/^Sua reação(.*)$/, (n, resto) => `Reação de ${n}${resto}`],
  [/^Sua (?:resistência|salvaguarda)$/, (n) => `Resistência de ${n}`],
  // Resistência contra a ação especial do inimigo ("Sua resistência de Força contra Bote que Prende").
  [/^Sua resistência (.+)$/, (n, resto) => `Resistência de ${n}, ${resto}`],
];
// O alvo da rolagem na língua do jogador (ARV5): o contrato segue "CA"/"CD"; a tela diz "a defesa" ou "CD".
const nomeDoAlvo = (alvo) => (alvo === "CA" ? "a defesa" : "CD");

export function rotuloDeOutro(rotulo, nome) {
  if (!nome) return rotulo;
  for (const [padrao, troca] of DE_OUTRO) {
    const m = padrao.exec(rotulo);
    if (m) return troca(nome, m[1] || "");
  }
  return rotulo;
}

// Junta os grupos em etapas (passos). O d20 do jogador é um passo com clique; a iniciativa
// nunca junta (cada lado rola o seu dado sozinho, com o seu rótulo e a sua cor).
// Com o campo "acao" do servidor, só juntam o ataque e o dano do MESMO golpe (um passo por
// inimigo e por ação). Sem ele (servidor antigo), grupos automáticos seguidos do mesmo lado
// rolam juntos, exceto os do inimigo, que ficam um por passo.
export function etapas(grupos) {
  const saida = [];
  for (const g of grupos || []) {
    const clicar = g.quem === "jogador" && g.dados.length > 0 && g.dados.every((d) => d.tipo === "d20");
    const iniciativa = g.quem === "iniciativa";
    const dados = g.dados.map((d) => (g.lado ? { ...d, lado: g.lado } : d));
    const ultima = saida[saida.length - 1];
    const cabe = ultima && !ultima.clicar && !ultima.iniciativa && ultima.quem === g.quem && ultima.dados.length + g.dados.length <= MAX_POR_LANCE;
    const mesmaAcao = g.acao != null && ultima && ultima.grupos.every((x) => x.acao === g.acao);
    const junta = g.acao != null ? mesmaAcao : g.quem !== "inimigo";
    if (!clicar && !iniciativa && cabe && junta) {
      ultima.grupos.push(g);
      ultima.dados.push(...dados);
      continue;
    }
    saida.push({ clicar, iniciativa, quem: g.quem, grupos: [g], dados });
  }
  return saida;
}

// Explicação da iniciativa só nas primeiras lutas; depois o veredito basta.
const CHAVE_EXPLICOU = "rpg.iniciativaExplicada";
export const LUTAS_COM_EXPLICACAO = 3;
export function deveExplicarIniciativa(armazem = globalThis.localStorage) {
  try {
    return Number(armazem?.getItem(CHAVE_EXPLICOU) || 0) < LUTAS_COM_EXPLICACAO;
  } catch {
    return true;
  }
}
function contarExplicacao(armazem = globalThis.localStorage) {
  try {
    armazem?.setItem(CHAVE_EXPLICOU, String(Number(armazem.getItem(CHAVE_EXPLICOU) || 0) + 1));
  } catch { /* modo privado: explica de novo, sem problema */ }
}

// Texto do resultado mecânico, só com números do motor.
// 1 natural de Rancor: o recuo psíquico que o servidor aplicou (resumo.psiquico; psiquicoD6 é o
// dado). Fora de combate o recuo não derruba (psiquicoPoupado): o texto diz que fica com 1 PV.
export function textoDoPsiquico(r) {
  if (!r || !(r.psiquicoD6 || r.psiquico)) return "";
  if (!r.psiquico) return "1 natural! Sem dano psíquico: fora de combate o recuo não derruba";
  return `1 natural! -${r.psiquico} de dano psíquico` + (r.psiquicoPoupado ? " (fica com 1 PV)" : "");
}

export function linhasDoResumo(r) {
  // Técnica de cura/vigor/utilidade: o d20 não decide nada, então não há conta a mostrar;
  // só o recuo de Rancor, se o 1 natural veio.
  if (!r) return [];
  if (r.efeito) return textoDoPsiquico(r) ? [`D20: ${r.natural}`, textoDoPsiquico(r)] : [];
  // Ataque Extra (Fase 1d, "rolagens fantasma"): uma linha por golpe, cada uma com os próprios números; antes o
  // resumo mostrava o d20 do último golpe com o resultado e o dano de todos.
  if (Array.isArray(r.golpes) && r.golpes.length > 1) {
    const linhas = r.golpes.map((g) => {
      const res = g.critico ? "Crítico" : g.resultado === "sucesso" ? "Acerto" : "Erro";
      return `${g.rotulo}: d20 ${g.natural} → ${g.total} contra ${nomeDoAlvo(g.alvo || "CA")} ${g.cd} · ${res}` + (g.dano ? ` · dano ${g.dano}` : "");
    });
    if (r.dano) linhas.push(`Dano total: ${r.dano}`);
    return linhas;
  }
  const linhas = [];
  const dados = r.dados || [];
  if (dados.length > 1) linhas.push(`D20: ${dados.join(" e ")} (${r.modo}) → ${r.natural}`);
  else linhas.push(`D20: ${r.natural}`);
  for (const m of r.modificadores || []) linhas.push(`${m.rotulo}: ${sinal(m.valor)}`);
  if (r.total != null) linhas.push(`Total: ${r.total}`);
  // Contra o chefe sem o segredo só o 20 natural decide: a mesa diz a regra, não uma CD que não conta.
  if (r.soNatural) linhas.push("Precisa: 20 natural (bônus e CD não contam)");
  else if (r.cd != null && !r.efeito) linhas.push(`${r.alvo === "CA" ? "Defesa" : "CD"}: ${r.cd}`);
  if (r.resultado && !r.efeito) {
    let res = r.resultado === "sucesso" ? (r.alvo === "CA" ? "Acerto" : "Sucesso") : (r.alvo === "CA" ? "Erro" : "Falha");
    if (r.critico) res = "Crítico";
    // Cartão 434: a lista do cartão diz o mesmo que o placar (o custo só aparecia no destaque).
    if (r.comCusto) res += ` · ${TEXTO_DO_CUSTO}`;
    linhas.push(`Resultado: ${res}`);
  }
  if (r.dano) linhas.push(`Dano: ${r.dano}`);
  if (textoDoPsiquico(r)) linhas.push(textoDoPsiquico(r));
  return linhas;
}

// Placar do lance: o número que decide (total ou d20), contra o quê, e o veredito em palavra.
// A conta completa continua em linhasDoResumo; o placar só dá a hierarquia para o olho.
export function placarDoResumo(r) {
  if (!r || r.efeito) return null;
  const natural = r.natural ?? (r.dados || [])[0];
  if (natural == null) return null;
  const numero = r.total != null ? r.total : natural;
  let veredito = "";
  let tom = "";
  if (r.resultado) {
    const ataque = r.alvo === "CA";
    if (r.critico) { veredito = "Crítico"; tom = "critico"; }
    else if (r.resultado === "sucesso") { veredito = ataque ? "Acerto" : "Sucesso"; tom = "sucesso"; }
    else { veredito = ataque ? "Erro" : "Falha"; tom = "falha"; }
    if (r.comCusto) veredito += ` · ${TEXTO_DO_CUSTO}`;
  }
  const contra = r.soNatural ? "precisa de 20 natural" : r.cd != null ? `contra ${nomeDoAlvo(r.alvo)} ${r.cd}` : "";
  const dano = r.dano ? `Dano ${r.dano}` : "";
  const d20 = (r.dados || []).length > 1 ? `d20 ${r.dados.join(" e ")} (${r.modo}) → ${natural}` : `d20 ${natural}`;
  // Fase 0 (dado peça única): o número grande é a face do dado; o total vai na soma ao lado.
  const placar = { numero, face: natural, contra, veredito, tom, dano, d20 };
  if (r.comCusto && r.resultado) placar.comCusto = true;
  if (textoDoPsiquico(r)) placar.psiquico = textoDoPsiquico(r);
  return placar;
}

// Fase 0 (dado peça única): o que o cartão diz além do placar, sem repetir o resultado.
// O placar já mostra face, soma, contra e veredito; aqui só entra de onde vem o modificador
// ("Força +3 · Proficiência +2") e os dois d20 da vantagem/desvantagem.
export function detalheDoResumo(r) {
  if (!r || r.efeito) return "";
  // Ataque Extra: cada golpe com os próprios números (o placar mostra só o golpe explicado na mesa).
  if (Array.isArray(r.golpes) && r.golpes.length > 1) return linhasDoResumo(r).join(" · ");
  const partes = [];
  const dados = r.dados || [];
  if (dados.length > 1) partes.push(`d20 ${dados.join(" e ")} (${r.modo})`);
  for (const m of r.modificadores || []) partes.push(`${m.rotulo} ${sinal(m.valor)}`);
  return partes.join(" · ");
}

// Soma do placar ao lado da face: "17 + 5 = 22"; sem a conta fechada, "Total 22" (nunca recalculada).
export function somaAoLado(placar, soma) {
  const face = placar.face ?? placar.numero;
  if (soma && soma !== String(face)) return soma;
  return placar.numero != null && placar.numero !== face ? `Total ${placar.numero}` : "";
}

export function explicaResumo(etapa, resumo) {
  if (!resumo || !Array.isArray(resumo.dados)) return false;
  const valores = etapa.dados.map((d) => d.valor);
  return valores.length === resumo.dados.length && valores.every((v, i) => v === resumo.dados[i]);
}


// ---------------------------------------------------------------- sequência
// A rolagem é contada como uma sequência de passos, na ordem que o servidor mandou (iniciativa
// sua, iniciativa de cada inimigo, quem começa, a sua ação e a de cada inimigo). Cada passo
// ganha uma faixa de altura fixa acima da mesa:
//   PASSO 6 DE 9 · Ataque de Goblin
//   d20 + 3 → 9 + 3 = 12 contra a defesa 14 · Erro
//   d6 + 2 → 5 de dano · PV 14 → 7
// Todos os números vêm do servidor; aqui só se escreve a conta que ele já fechou.

// Ritmo (salvo no perfil): Longa ("normal") pede o clique no seu d20; Rápida rola sozinha. "Pular" vale
// só para a rolagem da vez. passo/veredito/destaque: quanto o valor final fica à vista (ms). Cartão 105 (desenho da
// Missão 19): o palco fecha ~1.200 ms depois do resultado na Longa e ~600 ms na Rápida.
export const RITMOS = {
  normal: { nome: "Longa", passo: 800, veredito: 900, destaque: 1200, clicar: true },
  rapido: { nome: "Rápida", passo: 400, veredito: 500, destaque: 600, clicar: false },
};
// Cartão 105: o toque que pula mostra o resultado assente por 400 ms antes de o palco fechar.
export const PULO_MOSTRA = 400;
// Cartão 367: quanto a região viva da rolagem fica no cartão depois do fim da cena (ms), para o leitor terminar a frase.
export const AVISO_FICA = 8000;
export function ritmoValido(r) {
  return r === "rapido" ? "rapido" : "normal";
}

const somaMods = (r) => (r.modificadores || []).reduce((t, m) => t + (Number(m.valor) || 0), 0);
const comEspaco = (v) => (v >= 0 ? `+ ${v}` : `− ${Math.abs(v)}`);
const comMod = (base, mod) => (mod ? `${base} ${comEspaco(mod)}` : base);

// "2d6 + 1d8": os dados do grupo, contados por tipo (o d20 sozinho fica "d20").
function formulaDosDados(dados) {
  const contagem = new Map();
  for (const d of dados) contagem.set(d.tipo, (contagem.get(d.tipo) || 0) + 1);
  return [...contagem].map(([tipo, n]) => (n > 1 || tipo !== "d20" ? `${n}${tipo}` : tipo)).join(" + ");
}

// Fórmula curta do passo, antes de rolar: "d20 + 5" (modificador do resumo do motor),
// "2d20 (vantagem) + 5", "2d6", "d8 + d6".
export function formulaDaEtapa(etapa, resumo) {
  if (resumo && explicaResumo(etapa, resumo) && !resumo.efeito) {
    const n = (resumo.dados || []).length;
    return comMod(n > 1 ? `${n}d20 (${resumo.modo})` : "d20", somaMods(resumo));
  }
  return formulaDosDados(etapa.dados);
}

// Soma visível do resultado: "17 + 5 = 22". Só quando a conta do motor fecha com o d20 e os
// modificadores que ele mandou; senão mostra só o total (nada é recalculado aqui).
export function somaDoResumo(r) {
  if (!r || r.efeito || r.total == null) return "";
  const natural = r.natural ?? (r.dados || [])[0];
  if (natural == null) return "";
  const mod = somaMods(r);
  if (!mod) return natural === r.total ? `${natural}` : "";
  return natural + mod === r.total ? `${natural} ${comEspaco(mod)} = ${r.total}` : "";
}

// Valor de um grupo: a conta do servidor, ou os dados como vieram.
export function valorDoGrupo(g) {
  return g.conta || g.dados.map((d) => String(d.valor)).join(" + ");
}

// Ataque do inimigo, com a conta que o motor fechou (grupo.ataque): placar igual ao seu.
export function placarDoInimigo(g) {
  const a = g && g.ataque;
  if (!a || a.total == null) return null;
  const mod = Number(a.mod) || 0;
  let veredito = "Erro";
  let tom = "falha";
  if (a.resultado === "critico") { veredito = "Crítico"; tom = "critico"; }
  else if (a.resultado === "acerto") { veredito = "Acerto"; tom = "sucesso"; }
  else if (a.resultado === "evitado") veredito = "Evitado pela reação";
  else if (a.usado === 1) veredito = "Erro (1 natural)";
  const fecha = a.usado != null && a.usado + mod === a.total;
  // Cartão 421: o golpe passava da defesa e a sua reação o desfez. A mesa diz qual reação e o PE que ela custou.
  const r = a.resultado === "evitado" && a.reacao;
  return {
    reacao: r && r.nome ? `${r.nome}: ${r.efeito || "reação"}` + (r.pe ? `, −${r.pe} PE` : "") : "",
    numero: a.total,
    face: a.usado != null ? a.usado : a.total,
    soma: fecha ? (mod ? `${a.usado} ${comEspaco(mod)} = ${a.total}` : `${a.total}`) : "",
    contra: a.ca != null ? `contra a defesa ${a.ca}` : "",
    veredito, tom, lado: "inimigo",
  };
}

// Por que o total do dado não é o dano: a metade (cura), a resistência ou o teto do golpe da mesa (o Krampus).
// Reteste do Bambu, 24/12: o corte do teto aparecia como "antes da resistência" e o total cru passava por golpe.
function antesDoCorte(d) {
  if (d.tipo === "cura") return "antes da metade";
  if (!d.teto) return "antes da resistência";
  return d.antesDoTeto != null && d.antesDoTeto !== d.bruto ? "antes da resistência e do teto do golpe" : "antes do teto do golpe";
}

// Dano de um golpe: fórmula "d6 + 2" e resultado "5 de dano · PV 14 → 7" (servidor: danoConta e pv).
export function partesDoDano(g) {
  const base = formulaDosDados(g.dados);
  const d = g.danoConta;
  let formula = base;
  let resultado;
  if (d && d.final != null) {
    formula = comMod(base, Number(d.mod) || 0);
    if (d.fonte) formula = `${d.fonte}: ${formula}`; // bug 12: "Adaga: 2d4 + 3"
    // Fase 1d: PV temporário e cura não são "dano"; o valor é o do motor.
    const tipo = d.tipo === "PV temporários" ? "PV temporários" : d.tipo === "cura" ? "PV de cura" : "de dano";
    resultado = `${d.final} ${tipo}`;
    if (d.bruto != null && d.bruto !== d.final) resultado += ` (${d.bruto} ${antesDoCorte(d)})`;
  } else {
    resultado = g.dados.map((x) => x.valor).join(" + ");
  }
  if (g.pv && g.pv.antes != null && g.pv.depois != null) resultado += ` · PV ${g.pv.antes} → ${g.pv.depois}`;
  return { formula, resultado };
}
export function linhaDoDano(g) {
  const { formula, resultado } = partesDoDano(g);
  return `${formula} → ${resultado}`;
}

// Iniciativa: "d20 + 3 (Agilidade)" antes; "17 + 3 = 20" depois (grupo.iniciativaConta).
export function contaDaIniciativa(g) {
  const c = g.iniciativaConta;
  const valor = g.dados[0] ? g.dados[0].valor : null;
  if (!c || c.total == null) return { formula: "d20", valor: valor != null ? String(valor) : "" };
  // O modificador aparece sempre, até o "+ 0" do inimigo (playtest de 15/12: "Boneco 6" sem a conta).
  const mod = Number(c.mod) || 0;
  const formula = `d20 ${comEspaco(mod)}` + (c.atributo ? ` (${c.atributo})` : "");
  const fecha = valor != null && valor + mod === c.total;
  return { formula, valor: fecha ? `${valor} ${comEspaco(mod)} = ${c.total}` : String(c.total) };
}

// Texto do passo, antes e depois do lance: rótulo de uma linha e até duas linhas de conta.
export function textoDoPasso(etapa, resumo, explica) {
  const [g0] = etapa.grupos;
  const rotulo = g0.rotulo;
  if (etapa.iniciativa) {
    const c = contaDaIniciativa(g0);
    return { rotulo, antes: [c.formula], depois: [`${c.formula} → ${c.valor}`] };
  }
  if (explica) {
    // Na faixa vai só o total ("d20 + 5 → 19 contra a defesa 15 · Acerto"): a soma fica no destaque.
    const formula = formulaDaEtapa(etapa, resumo);
    const p = placarDoResumo(resumo);
    let fim = p ? String(p.numero) : "";
    if (p && p.contra) fim += ` ${p.contra}`;
    if (p && p.veredito) fim += ` · ${p.veredito}`;
    // A dificuldade aparece ANTES do clique (playtest de 15/12: o jogador decidia sem saber a CD).
    return { rotulo, antes: [p && p.contra ? `${formula} ${p.contra}` : formula], depois: [`${formula} → ${fim}`] };
  }
  const ataque = etapa.grupos.find((g) => g.ataque);
  if (ataque) {
    const p = placarDoInimigo(ataque);
    const formula = comMod("d20", Number(ataque.ataque.mod) || 0);
    const linha1 = `${formula} → ${p.numero}${p.contra ? " " + p.contra : ""} · ${p.veredito}`;
    const dano = etapa.grupos.filter((g) => g !== ataque);
    return {
      rotulo,
      antes: [formula, ...dano.map((g) => formulaDosDados(g.dados))],
      depois: [linha1, ...(p.reacao ? [p.reacao] : []), ...dano.map(linhaDoDano)],
    };
  }
  if (etapa.grupos.length === 1) {
    const g = etapa.grupos[0];
    const formula = formulaDosDados(g.dados);
    return { rotulo, antes: [formula], depois: [g.danoConta || g.pv ? linhaDoDano(g) : `${formula} → ${valorDoGrupo(g)}`] };
  }
  // Vários grupos automáticos do mesmo lado (poções, perigos): uma linha por grupo.
  return {
    rotulo: etapa.grupos.map((g) => g.rotulo).join(" + "),
    antes: [formulaDosDados(etapa.dados)],
    depois: [etapa.grupos.map((g) => `${g.rotulo}: ${valorDoGrupo(g)}`).join(" · ")],
  };
}

// Texto longo (veredito da iniciativa) em até duas linhas da faixa, quebrado em ": " ou ". ".
export function quebrarEmDuas(texto, max = 34) {
  if (!texto || texto.length <= max) return [texto || "", ""];
  for (const sep of [": ", ". ", ", "]) {
    const i = texto.indexOf(sep);
    if (i > 0 && i < texto.length - 2) {
      const a = texto.slice(0, i + 1);
      const b = texto.slice(i + 2);
      return [a, b.charAt(0).toUpperCase() + b.slice(1)];
    }
  }
  return [texto, ""];
}

// Placar (número grande, soma, contra, selo e dano) no formato do cartão e do destaque.
function placarNo(placar, soma, extra) {
  const topo = no("span", "mesa-placar");
  if (placar.lado) topo.dataset.lado = placar.lado;
  topo.append(no("span", "mesa-placar-numero", String(placar.face ?? placar.numero)));
  const aoLado = somaAoLado(placar, soma);
  if (aoLado) topo.append(no("span", "mesa-placar-soma", aoLado));
  if (placar.contra) topo.append(no("span", "mesa-placar-contra", placar.contra));
  if (placar.veredito) {
    const selo = no("span", "mesa-placar-selo", placar.veredito);
    selo.dataset.tom = placar.tom;
    if (placar.lado) selo.dataset.lado = placar.lado;
    topo.append(selo);
  }
  if (placar.dano) topo.append(no("span", "mesa-placar-dano", placar.dano));
  if (placar.psiquico) topo.append(no("span", "mesa-placar-dano mesa-psiquico", placar.psiquico));
  if (placar.reacao) topo.append(no("span", "mesa-placar-dano", placar.reacao));
  if (extra) topo.append(no("span", "mesa-placar-dano", extra));
  return topo;
}

// Cartão 367 (Nota 91, Telas): a frase que o leitor de tela ouve para cada resultado. O placar na tela é uma fila de
// números soltos ("17", "17 + 5 = 22", "contra a defesa 15", "Acerto") e o destaque é só para o olho; aqui vira uma
// frase com quem rolou, o dado, a conta, contra o quê e o veredito. Os números são os do motor, sem conta nova.
export function fraseDoPlacar(quem, placar, soma = "", extras = []) {
  if (!placar) return "";
  const partes = [placar.d20 || `d20 ${placar.face ?? placar.numero}`];
  const aoLado = somaAoLado(placar, soma);
  if (aoLado) partes.push(aoLado);
  for (const p of [placar.contra, placar.veredito, placar.reacao, placar.dano, placar.psiquico, ...extras]) if (p) partes.push(p);
  return (quem ? `${quem}: ` : "") + partes.join(", ") + ".";
}

let mesasCriadas = 0;

// Fase 0: a animação nunca prende o jogador (playtest de 19/12: travou 2× e só saiu com "Pular").
// Passado o teto, o lance é encerrado como no Pular (os números são os mesmos); se nem assim a
// mesa responder, a cena segue mesmo assim.
export const TETO_DO_LANCE = 6000;
export async function comTeto(lance, pular, teto = TETO_DO_LANCE) {
  let relogio;
  const estourou = new Promise((r) => { relogio = setTimeout(() => r(true), teto); });
  const fim = await Promise.race([Promise.resolve(lance).then(() => false, () => false), estourou]);
  clearTimeout(relogio);
  if (!fim) return false;
  try { pular(); } catch { /* a mesa já não responde: segue sem ela */ }
  let folga;
  await Promise.race([Promise.resolve(lance).catch(() => {}), new Promise((r) => { folga = setTimeout(r, 800); })]);
  clearTimeout(folga);
  return true;
}

// host: elemento onde a mesa entra. pedido: { grupos, resumo, iniciativa? } do servidor.
// opcoes.titulo: nome da ação (opcional); opcoes.aoEsperar(bool): avisa quando espera o clique.
// opcoes.ritmo: "normal" | "rapido" (preferência do perfil); opcoes.aoMudarRitmo(r): o jogador
// trocou o ritmo no painel, para salvar no perfil. opcoes.pularAnimacao (antigo) vale como "rapido".
// Momento especial do seu d20: 20 natural (ou crítico do servidor) e 1 natural. Só o visual muda.
export function momentoDoResumo(r) {
  if (!r) return null;
  const natural = r.natural ?? (r.dados || [])[0];
  // Cartão 396: 20 e 1 naturais não decidem testes; o selo nunca contradiz o resultado do servidor.
  if (r.critico || (natural === 20 && r.resultado !== "falha")) return "critico";
  if (natural === 1 && r.resultado !== "sucesso") return "falha";
  return null;
}

export const TEXTO_DO_MOMENTO = { critico: "CRÍTICO!", falha: "FALHA CRÍTICA" };
// Cartão 396/434: a 3ª falha seguida passa com custo; toda superfície do lance diz isso igual.
export const TEXTO_DO_CUSTO = "passa com custo";

// Selo do destaque: a falha crítica troca a palavra do veredito, mas não apaga o custo (cartão 434).
export function seloDoDestaque(placar, momento) {
  if (!placar) return "";
  if (momento !== "falha") return placar.veredito || "";
  return placar.comCusto ? `${TEXTO_DO_MOMENTO.falha} · ${TEXTO_DO_CUSTO}` : TEXTO_DO_MOMENTO.falha;
}
// Pausa no impacto antes do número aparecer (ms). O Rápido corta pela metade; o Pular zera.
export const PAUSA_DO_IMPACTO = { critico: 260, falha: 200 };
// Padrão de vibração do crítico (o celular decide se vibra; sem suporte, nada acontece).
export const VIBRACAO_CRITICO = [40, 30, 80];

function movimentoReduzido() {
  return typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
}

const focoAtual = () => (typeof document !== "undefined" ? document.activeElement : null);
// Foco perdido: em ninguém, no corpo da página ou num nó que já saiu do DOM (o palco da tela cheia, o Lançar).
function focoPerdido() {
  const ativo = focoAtual();
  return !ativo || ativo === document.body || ativo.isConnected === false;
}

// opcoes.pausas: { passo, veredito, destaque } em ms (testes); opcoes.sinal: AbortSignal que
// encerra a cena na hora (fechar a loja), com os números já na tela.
// Teclado: o painel recebe o foco; Enter lança o d20 pendente; Esc não cancela o teste.
export async function jogarPedido(host, pedido, opcoes = {}) {
  if (!pedido || !pedido.grupos || !pedido.grupos.length) return null;
  if (opcoes.ator) {
    // opcoes.ator: nome de quem rolou, quando não é o próprio jogador.
    pedido = { ...pedido, grupos: pedido.grupos.map((g) => ({ ...g, rotulo: rotuloDeOutro(g.rotulo, opcoes.ator) })) };
  }
  const caixa = no("div", "mesa-jogo");
  caixa.setAttribute("role", "group");
  caixa.tabIndex = -1;
  const idDica = "mesa-jogo-dica-" + ++mesasCriadas;
  const primeiro = pedido.grupos[0];
  caixa.setAttribute("aria-label", "Mesa de dados: " + (opcoes.titulo || primeiro.rotulo));
  const titulo = no("p", "mesa-jogo-titulo", opcoes.titulo || primeiro.rotulo);
  // Barra de cima: Pular e Ritmo, sempre inteiros e antes da mesa (nunca empurrados pela faixa).
  const barra = no("div", "mesa-jogo-barra");
  const pular = no("button", "mesa-jogo-pular", "Pular");
  pular.type = "button";
  pular.title = "Mostra o resultado agora. Os números são os mesmos.";
  const ritmoCaixa = no("div", "mesa-jogo-ritmo");
  ritmoCaixa.setAttribute("role", "group");
  ritmoCaixa.setAttribute("aria-label", "Ritmo da rolagem");
  const botoesRitmo = Object.entries(RITMOS).map(([id, r]) => {
    const b = no("button", "mesa-jogo-ritmo-opcao", r.nome);
    b.type = "button";
    b.dataset.ritmo = id;
    return b;
  });
  ritmoCaixa.append(...botoesRitmo);
  // Som: liga/desliga na própria mesa (fica no perfil). O volume fica nas opções do jogo.
  if (opcoes.som) configurarSom(opcoes.som);
  ouvirPrimeiroToque();
  const som = no("button", "mesa-jogo-som");
  som.type = "button";
  // Silencioso = mudo ou volume 0 no perfil: o ícone mostra o que de fato sai (nada).
  const silencioso = () => somAtual().mudo || somAtual().volume <= 0;
  const marcarSom = () => {
    const mudo = silencioso();
    // Auditoria de UX (A04): o alto-falante é o mesmo SVG da voz do narrador (static/index.html, #voz-alternar),
    // não o emoji de alto-falante. Tamanho e traço vão nos atributos do SVG, sem CSS novo.
    const icone = iconeSom(mudo);
    if (icone) som.replaceChildren(icone);
    else som.textContent = "";
    som.setAttribute("aria-label", mudo ? "Som desligado. Ligar o som dos dados" : "Som ligado. Desligar o som dos dados");
    som.setAttribute("aria-pressed", String(!mudo));
    som.title = mudo ? "Ligar o som" : "Desligar o som";
  };
  marcarSom();
  som.addEventListener("click", () => {
    let mudanca;
    if (silencioso()) {
      // Ligar: se o volume estava em 0, volta para o padrão (60), senão o botão não faria nada.
      mudanca = { mudo: false, ...(somAtual().volume <= 0 ? { volume: 60 } : {}) };
    } else {
      mudanca = { mudo: true };
    }
    configurarSom(mudanca);
    marcarSom();
    if (opcoes.aoMudarSom) opcoes.aoMudarSom(mudanca);
  });
  const esquerda = no("div", "mesa-jogo-barra-esquerda");
  esquerda.append(pular, som);
  barra.append(esquerda, ritmoCaixa);
  // Faixa do passo, de altura fixa, acima da mesa (não cobre os dados).
  const faixa = no("div", "mesa-faixa");
  faixa.setAttribute("role", "status");
  const faixaPasso = no("span", "mesa-faixa-passo");
  const faixaRotulo = no("span", "mesa-faixa-rotulo");
  const faixaLinha1 = no("span", "mesa-faixa-linha");
  const faixaLinha2 = no("span", "mesa-faixa-linha");
  faixa.append(faixaPasso, faixaRotulo, faixaLinha1, faixaLinha2);
  faixa.dataset.vazia = "true";
  const area = no("div", "mesa-dados");
  const controles = no("div", "mesa-jogo-controles");
  const lancar = no("button", "mesa-jogo-lancar", "Lançar o d20");
  lancar.type = "button";
  lancar.hidden = true;
  lancar.setAttribute("aria-describedby", idDica);
  const dica = no("p", "mesa-jogo-dica", "Enter lança o dado. O teste não pode ser cancelado.");
  dica.id = idDica;
  dica.hidden = true;
  controles.append(lancar, dica);
  const lista = no("ul", "mesa-jogo-lista");
  // O resumo do motor (o seu número) entra na lista na hora em que aconteceu.
  const resumo = no("p", "mesa-jogo-resumo");
  resumo.hidden = true;
  // Cartão 367: o resultado chega ao leitor de tela por uma região viva só, que nasce vazia com a caixa. Antes cada
  // item da lista nascia já com role=status e com o texto dentro, e região viva que entra pronta no DOM não é lida
  // (o ataque do inimigo nem tinha papel). Cada resultado entra como uma frase nova, na ordem em que aconteceu.
  const aviso = no("div", "mesa-jogo-aviso");
  aviso.setAttribute("role", "status");
  aviso.setAttribute("aria-live", "polite");
  aviso.setAttribute("aria-atomic", "false");
  const anunciar = (frase) => { if (frase) aviso.append(no("p", "", frase)); };
  caixa.append(titulo, barra, faixa, area, controles, lista, aviso);
  host.append(caixa);
  margemDoHud(caixa);
  caixa.scrollIntoView({ block: "nearest" });

  let ritmo = ritmoValido(opcoes.ritmo || (opcoes.pularAnimacao ? "rapido" : "normal"));
  const pausa = (qual) => (opcoes.pausas && opcoes.pausas[qual] != null ? opcoes.pausas[qual] : RITMOS[ritmo][qual]);
  let pulando = false;
  let mesa = null;
  // Esperas que o "Pular" encerra na hora.
  const acordar = new Set();
  const esperar = (ms) => (pulando || ms <= 0 ? Promise.resolve() : new Promise((r) => {
    const fim = () => { clearTimeout(t); acordar.delete(fim); r(); };
    const t = setTimeout(fim, ms);
    acordar.add(fim);
  }));
  const pularTudo = () => {
    if (pulando) return;
    pulando = true;
    caixa.dataset.pulando = "true";
    if (mesa) mesa.pular();
    if (!lancar.hidden) lancar.click();
    for (const fim of [...acordar]) fim();
  };
  const marcarRitmo = () => {
    caixa.dataset.ritmo = ritmo;
    for (const b of botoesRitmo) b.setAttribute("aria-pressed", String(b.dataset.ritmo === ritmo));
    if (mesa && mesa.definirRitmo) mesa.definirRitmo(ritmo);
  };
  marcarRitmo();
  for (const b of botoesRitmo) {
    b.addEventListener("click", () => {
      if (b.dataset.ritmo === ritmo) return;
      ritmo = b.dataset.ritmo;
      marcarRitmo();
      if (opcoes.aoMudarRitmo) opcoes.aoMudarRitmo(ritmo);
    });
  }
  pular.addEventListener("click", pularTudo);
  // Anime.js Onda 2 (cartão 104): a faixa e a mesa vão para a tela cheia (a moldura da mesma sequência); o toque nela é
  // este Pular. Cartão 270: na espera do clique o palco já está aberto, com o Lançar (os controles do cartão) embaixo da
  // mesa. Movimento reduzido ou opcoes.telaCheia === false (prévia da Loja): inline.
  const telaCheia = opcoes.telaCheia === false ? null : criarTelaCheia({
    caixa, faixa, area, controles, aoTocar: pularTudo, aoConfirmar: () => { if (!lancar.hidden) lancar.click(); },
  });
  if (opcoes.sinal) {
    if (opcoes.sinal.aborted) pulando = true;
    else opcoes.sinal.addEventListener("abort", pularTudo, { once: true });
  }
  caixa.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      // O teste já foi rolado pelo motor: Esc não fecha nem cancela a mesa.
      event.preventDefault();
      event.stopPropagation();
      return;
    }
    if (event.key === "Enter" && !lancar.hidden && event.target !== pular && event.target !== som && !botoesRitmo.includes(event.target)) {
      event.preventDefault();
      lancar.click();
    }
  });

  const mostrarFaixa = ({ passo, rotulo, linhas, quem, tom } = {}) => {
    delete faixa.dataset.vazia;
    if (passo != null) faixaPasso.textContent = passo;
    if (rotulo != null) { faixaRotulo.textContent = rotulo; faixaRotulo.title = rotulo; }
    if (linhas) {
      faixaLinha1.textContent = linhas[0] || "";
      faixaLinha2.textContent = linhas[1] || "";
      faixaLinha1.title = linhas[0] || "";
      faixaLinha2.title = linhas[1] || "";
    }
    if (quem) faixa.dataset.quem = quem;
    if (tom) faixa.dataset.tom = tom;
    else if (tom === null) delete faixa.dataset.tom;
  };

  // Destaque do resultado por cima da mesa: número grande, a soma, contra o quê e o veredito.
  let destaque = null;
  const mostrarDestaque = (placar, soma, extra, momento) => {
    if (destaque) destaque.remove(); // o momento (tremor, escurecer) continua na mesa
    destaque = no("div", "mesa-destaque");
    destaque.dataset.tom = placar.tom || "neutro";
    if (placar.lado) destaque.dataset.lado = placar.lado;
    destaque.setAttribute("aria-hidden", "true"); // o mesmo texto fica na lista do cartão
    if (momento) destaque.dataset.momento = momento;
    // Crítico: um título por cima do número (sem movimento, também é texto e cor). A falha
    // crítica é sóbria: sem título que grite, o selo dela diz "FALHA CRÍTICA" no lugar do "Erro".
    if (momento === "critico") destaque.append(no("span", "mesa-destaque-momento", TEXTO_DO_MOMENTO[momento]));
    destaque.append(no("span", "mesa-destaque-numero", String(placar.face ?? placar.numero)));
    const aoLado = somaAoLado(placar, soma);
    if (aoLado) destaque.append(no("span", "mesa-destaque-soma", aoLado));
    if (placar.contra) destaque.append(no("span", "mesa-destaque-contra", placar.contra));
    const selo = seloDoDestaque(placar, momento);
    if (selo) destaque.append(no("span", "mesa-destaque-selo", selo));
    if (placar.dano) destaque.append(no("span", "mesa-destaque-dano", placar.dano));
    if (placar.psiquico) destaque.append(no("span", "mesa-destaque-dano mesa-psiquico", placar.psiquico));
    if (placar.reacao) destaque.append(no("span", "mesa-destaque-dano", placar.reacao));
    if (extra) destaque.append(no("span", "mesa-destaque-dano", extra));
    area.append(destaque);
  };
  // Peça única: enquanto o destaque mostra o resultado, o item dele no cartão espera fora da
  // vista (continua lido pelo leitor de tela); quando o destaque sai, o item aparece.
  const emEspera = [];
  const esperarDestaque = (item) => {
    item.classList.add("mesa-placar-espera");
    emEspera.push(item);
  };
  const soltarEspera = () => {
    for (const item of emEspera.splice(0)) item.className = item.className.replace(/\s*mesa-placar-espera/g, "");
  };
  function tirarDestaque() {
    if (destaque) destaque.remove();
    destaque = null;
    delete area.dataset.momento;
    soltarEspera();
  }

  // Efeitos de tela do momento: tremor (crítico) ou escurecer e tremor curto (falha), em CSS,
  // valem na mesa 3D e na 2D. Com movimento reduzido o CSS não anima: fica só texto e cor.
  const marcarMomento = (momento) => {
    if (!momento || pulando) return;
    delete area.dataset.momento;
    void area.offsetWidth; // reinicia a animação se o mesmo momento vier duas vezes seguidas
    area.dataset.momento = momento;
    tocar(momento);
    if (momento === "critico" && !movimentoReduzido() && typeof navigator !== "undefined" && typeof navigator.vibrate === "function") {
      try { navigator.vibrate(VIBRACAO_CRITICO); } catch { /* sem vibração: segue */ }
    }
  };

  // O seu número (resumo do motor), na lista, no lugar em que aconteceu.
  const mostrarResumo = (rotulo) => {
    const linhas = linhasDoResumo(pedido.resumo);
    if (!linhas.length || !resumo.hidden) return null;
    resumo.dataset.resultado = pedido.resumo.critico ? "critico" : pedido.resumo.resultado || "";
    const placar = placarDoResumo(pedido.resumo);
    const soma = somaDoResumo(pedido.resumo);
    const detalhe = detalheDoResumo(pedido.resumo);
    if (placar) resumo.replaceChildren(placarNo(placar, soma), ...(detalhe ? [no("span", "mesa-placar-conta", detalhe)] : []));
    else resumo.textContent = linhas.join(" · ");
    resumo.hidden = false;
    const quem = rotulo || titulo.textContent;
    anunciar(placar ? fraseDoPlacar(quem, placar, soma, detalhe ? [detalhe] : []) : `${quem}: ${linhas.join(", ")}.`);
    const item = no("li", "mesa-jogo-placar-item");
    item.dataset.quem = "jogador";
    // Cartão 330: o título do cartão já diz "Teste de Atletismo"; repetir o rótulo logo abaixo duplicava a linha.
    if (rotulo && rotulo !== titulo.textContent) item.append(no("span", "mesa-placar-quem", rotulo));
    item.append(resumo);
    lista.append(item);
    if (placar) esperarDestaque(item);
    // O número grande não pode ficar embaixo do HUD preso no alto (celular).
    margemDoHud(caixa);
    if (caixa.scrollIntoView) caixa.scrollIntoView({ block: "nearest" });
    vigiarFolga(barra, lancar, 600);
    return placar ? { placar, soma } : null;
  };

  // Ataque inimigo no cartão: o mesmo layout do seu (número, soma, CA, selo) e o dano.
  const itemDoInimigo = (etapa) => {
    const ataque = etapa.grupos.find((g) => g.ataque);
    const placar = placarDoInimigo(ataque);
    const danos = etapa.grupos.filter((g) => g !== ataque).map(partesDoDano);
    const p = no("p", "mesa-jogo-resumo");
    p.dataset.resultado = placar.tom === "critico" ? "critico" : placar.tom === "sucesso" ? "sucesso" : "falha";
    p.dataset.lado = "inimigo";
    p.append(no("span", "mesa-placar-quem", ataque.rotulo), placarNo(placar, placar.soma));
    for (const d of danos) p.append(no("span", "mesa-placar-conta", `Dano: ${d.formula} → ${d.resultado}`));
    anunciar(fraseDoPlacar(ataque.rotulo, placar, placar.soma, danos.map((d) => `dano: ${d.resultado}`)));
    const item = no("li", "mesa-jogo-placar-item");
    item.dataset.quem = "inimigo";
    item.append(p);
    lista.append(item);
    esperarDestaque(item);
    return { placar, danos };
  };

  // Veredito da iniciativa ("Você começa." / "Guardião começa."), com a explicação nas primeiras lutas.
  let vereditoMostrado = false;
  const mostrarVeredito = () => {
    const ini = pedido.iniciativa;
    if (!ini || !ini.veredito || vereditoMostrado) return false;
    vereditoMostrado = true;
    const item = no("li", "mesa-jogo-veredito", ini.veredito);
    lista.append(item);
    anunciar(ini.veredito);
    if (ini.explicacao && deveExplicarIniciativa(opcoes.armazem)) {
      lista.append(no("li", "mesa-jogo-explica", ini.explicacao));
      contarExplicacao(opcoes.armazem);
    }
    return true;
  };

  const itemDoGrupo = (g) => {
    const item = no("li", "mesa-jogo-item");
    item.dataset.quem = g.quem;
    if (g.quem === "iniciativa") item.textContent = `${g.rotulo}: ${contaDaIniciativa(g).valor}`;
    else if (g.danoConta || g.pv) item.textContent = `${g.rotulo}: ${linhaDoDano(g)}`;
    else item.textContent = textoDoGrupo(g);
    lista.append(item);
    anunciar(item.textContent + ".");
  };

  // Cartão 270: enquanto a mesa abre, a faixa, a mesa e o Lançar não aparecem no cartão (seria a mesa dentro da caixa da
  // narração por um instante); o palco abre no mesmo passo em que eles voltam a aparecer. Sem palco, aparecem inline.
  const cenaNoCartao = [faixa, area, controles];
  const mostrarCenaNoCartao = (sim) => {
    if (telaCheia) for (const n of cenaNoCartao) if (n.style) n.style.visibility = sim ? "" : "hidden";
  };
  mostrarCenaNoCartao(false);
  try {
    // A folha do palco baixa junto com este módulo: sem esperar, o primeiro lance (o Rápido não tem clique antes) chegava
    // antes dela e a cena inteira rolava na caixa da narração (cartão 270). Corre junto com a abertura da mesa, com teto
    // curto: os números nunca esperam muito.
    [mesa] = await Promise.all([
      (opcoes.abrirMesa || abrirMesa)(area, {
        tabuleiro: opcoes.tabuleiro, aparencia: opcoes.aparencia, animacao: opcoes.animacao, efeito: opcoes.efeito, qualidade: "auto", ritmo,
      }),
      telaCheia && !pulando ? esperarFolha() : null,
    ]);
    caixa.dataset.modo = mesa.modo;
    // Daqui até o primeiro espera()/lance() do palco não há quadro desenhado (mesmo passo do laço): nada pisca no cartão.
    mostrarCenaNoCartao(true);
    let resumoMostrado = false;
    const todasEtapas = etapas(pedido.grupos);
    // O veredito da iniciativa conta como um passo próprio, entre os dados dela e a ação.
    const temVeredito = Boolean(pedido.iniciativa && pedido.iniciativa.veredito && todasEtapas.some((e) => e.iniciativa));
    const totalPassos = todasEtapas.length + (temVeredito ? 1 : 0);
    let numeroPasso = 0;
    let indiceEtapa = 0;
    for (const etapa of todasEtapas) {
      numeroPasso += 1;
      const explica = etapa.clicar && !resumoMostrado && explicaResumo(etapa, pedido.resumo);
      const texto = textoDoPasso(etapa, pedido.resumo, explica);
      const inimigo = !explica && etapa.grupos.some((g) => g.ataque) ? etapa : null;
      tirarDestaque();
      mostrarFaixa({
        passo: totalPassos > 1 ? `Passo ${numeroPasso} de ${totalPassos}` : "",
        rotulo: texto.rotulo,
        linhas: texto.antes,
        quem: etapa.iniciativa ? (etapa.dados[0]?.lado || "jogador") : etapa.quem,
        tom: null,
      });
      if (etapa.clicar && !pulando && RITMOS[ritmo].clicar && !opcoes.semClique) {
        lancar.textContent = etapa.dados.length > 1 ? `Lançar os ${etapa.dados.length} d20` : "Lançar o d20";
        lancar.hidden = false;
        dica.hidden = false;
        // Cartão 270: a espera do clique já é na tela cheia, com o Lançar (sem palco: o Lançar fica no cartão). O botão
        // aparece antes, para o palco medir a linha dele.
        const noPalco = Boolean(telaCheia && telaCheia.espera());
        opcoes.aoEsperar && opcoes.aoEsperar(true);
        caixa.dataset.esperando = "true";
        await esperarClique(lancar, noPalco ? null : () => folgaDoHud(barra, lancar));
        // Ao sumir o Lançar a crônica e o HUD se reacomodam por cerca de 1 s: segura a folga.
        if (!noPalco) vigiarFolga(barra, lancar);
        delete caixa.dataset.esperando;
        dica.hidden = true;
        opcoes.aoEsperar && opcoes.aoEsperar(false);
      }
      const pedidos = etapa.dados.map((d) => ({
        tipo: d.tipo, valor: d.valor, lado: d.lado || "",
        destaque: d.tipo === "d20" && etapa.quem === "jogador" && (d.valor === 20 || d.valor === 1),
      }));
      const momento = explica ? momentoDoResumo(pedido.resumo) : null;
      if (!pulando) tocar(pedidos.length > 1 ? "rolarVarios" : "rolarUm");
      if (telaCheia && !pulando) telaCheia.lance();
      const lance = mesa.lancar(pedidos, { momento });
      if (pulando) mesa.pular();
      await comTeto(lance, () => mesa.pular());
      if (momento && !pulando) {
        // Pausa no impacto: o dado parou, a mesa "segura" um instante antes do número.
        marcarMomento(momento);
        if (telaCheia) telaCheia.momento(momento, { posicao: mesa.posicao && mesa.posicao(), rapido: ritmo === "rapido" });
        await esperar(PAUSA_DO_IMPACTO[momento] * (ritmo === "rapido" ? 0.5 : 1));
      }
      // Peça única (Fase 0): a faixa diz o que se rola (a fórmula e contra o quê) e não repete o
      // resultado; o resultado aparece uma vez só, no destaque ou no item do cartão.
      const proxima = todasEtapas[indiceEtapa + 1];
      if (explica) {
        resumoMostrado = true;
        const visto = mostrarResumo(etapa.grupos[0].rotulo);
        if (visto) {
          mostrarFaixa({ tom: visto.placar.tom });
          mostrarDestaque(visto.placar, visto.soma, "", momento);
          await esperar(Math.max(pausa("destaque"), pausa("passo")));
        } else {
          await esperar(pausa("passo"));
        }
      } else if (inimigo) {
        const { placar, danos } = itemDoInimigo(inimigo);
        mostrarFaixa({ tom: placar.tom });
        mostrarDestaque(placar, placar.soma, danos.map((d) => d.resultado).join(" · "));
        await esperar(Math.max(pausa("destaque"), pausa("passo")));
      } else {
        for (const g of etapa.grupos) itemDoGrupo(g);
        await esperar(pausa("passo"));
      }
      if (etapa.iniciativa && !(proxima && proxima.iniciativa)) {
        // Fim da iniciativa: diz quem começa e, se houver mais dados, limpa a mesa antes da ação.
        if (mostrarVeredito()) {
          numeroPasso += 1;
          mostrarFaixa({ passo: `Passo ${numeroPasso} de ${totalPassos}`, rotulo: "Quem começa", linhas: quebrarEmDuas(pedido.iniciativa.veredito), quem: "veredito", tom: null });
          await esperar(opcoes.pausaVeredito ?? pausa("veredito"));
        }
        if (proxima && mesa.limpar) mesa.limpar();
      }
      indiceEtapa += 1;
    }
    // Sem d20 explicado na mesa (ex.: o resumo não bate com nenhum passo): o número fica no fim.
    const final = mostrarResumo();
    if (final) {
      mostrarDestaque(final.placar, final.soma);
      await esperar(pausa("destaque"));
    }
  } catch (erro) {
    // Sem mesa (módulo não carregou, WebGL caiu): os números continuam na tela em texto, em ordem.
    console.warn("Mesa de dados indisponível:", erro);
    let resumoNaLista = false;
    for (const etapa of etapas(pedido.grupos)) {
      if (!resumoNaLista && etapa.clicar && explicaResumo(etapa, pedido.resumo) && linhasDoResumo(pedido.resumo).length) {
        resumoNaLista = true;
        mostrarResumo(etapa.grupos[0].rotulo);
      } else if (etapa.grupos.some((g) => g.ataque)) {
        itemDoInimigo(etapa);
      } else {
        for (const g of etapa.grupos) itemDoGrupo(g);
      }
      if (etapa.iniciativa && !etapas(pedido.grupos).slice(etapas(pedido.grupos).indexOf(etapa) + 1).some((x) => x.iniciativa)) mostrarVeredito();
    }
    mostrarResumo();
  } finally {
    if (telaCheia && telaCheia.aberta && pulando && !(opcoes.sinal && opcoes.sinal.aborted)) await new Promise((r) => setTimeout(r, PULO_MOSTRA));
    mostrarCenaNoCartao(true);
    if (telaCheia) telaCheia.fechar();
    opcoes.aoEsperar && opcoes.aoEsperar(false);
    if (opcoes.sinal) opcoes.sinal.removeEventListener?.("abort", pularTudo);
    if (mesa) mesa.fechar();
    // A área da mesa sai do cartão logo abaixo (com o destaque dentro): o item do cartão aparece.
    soltarEspera();
    // O cartão fica com o título da ação de quem rolou primeiro ("Seu ataque"), não com o da
    // última etapa (o ataque do inimigo que veio depois); cada dado segue rotulado na lista.
    titulo.textContent = opcoes.titulo || pedido.grupos[0].rotulo;
    // Cartão 367: o foco estava no Lançar (que some no clique) ou no Pular (que sai com a barra). Sem isto ele caía no
    // começo da página e quem joga pelo teclado ou pelo leitor de tela perdia o lugar. Volta para o cartão da
    // rolagem, onde está o resultado. Se o foco estava em outro lugar (o campo de ação, no lance que rola sozinho),
    // fica onde está.
    const focoNaCena = caixa.contains && caixa.contains(focoAtual());
    barra.remove();
    faixa.remove();
    area.remove();
    controles.remove();
    caixa.classList.add("mesa-jogo-fim");
    if (focoNaCena || focoPerdido()) caixa.focus({ preventScroll: true });
    // A lista do cartão já diz tudo o que a região viva leu: passada a leitura, ela sai, para a crônica não ler duas vezes.
    const saida = setTimeout(() => aviso.remove(), AVISO_FICA);
    if (saida && saida.unref) saida.unref();
  }
  return caixa;
}

// Um dado avulso, fora do turno (o dado de vida da subida de nível, static/vida-nivel.js): a MESMA mesa do jogo
// (abrirMesa: 3D, ou o recuo 2D sem WebGL e com movimento reduzido), o mesmo visual e ritmo do perfil, o mesmo som e
// o mesmo teto do lance da cena do turno, só sem a barra, a faixa e a lista do turno. Uma animação de dado só no jogo.
// lancar(tipo, valor): o valor é o do servidor; a mesa só encena. O dado fica parado na mesa até fechar().
export async function abrirLanceAvulso(area, opcoes = {}) {
  if (opcoes.som) configurarSom(opcoes.som);
  ouvirPrimeiroToque();
  const mesa = await (opcoes.abrirMesa || abrirMesa)(area, {
    tabuleiro: opcoes.tabuleiro, aparencia: opcoes.aparencia, animacao: opcoes.animacao, efeito: opcoes.efeito,
    qualidade: "auto", ritmo: ritmoValido(opcoes.ritmo),
  });
  let pulou = false;
  return {
    modo: mesa.modo,
    async lancar(tipo, valor) {
      if (!pulou) tocar("rolarUm");
      const lance = mesa.lancar([{ tipo, valor: Number(valor) }]);
      if (pulou) mesa.pular();
      await comTeto(lance, () => mesa.pular());
    },
    // Pular (ou fechar no meio): o dado assenta na hora, com o mesmo número.
    pular() {
      pulou = true;
      try { mesa.pular(); } catch { /* mesa já fechada */ }
    },
    fechar() {
      pulou = true;
      try { mesa.pular(); } catch { /* idem */ }
      mesa.fechar();
    },
  };
}

// HUD preso no alto (Vida/PE/XP da missão). Depois de rolar até o "Lançar o d20", a barra com o
// Pular pode parar colada embaixo dele: devolve a rolagem para deixar FOLGA_HUD px de folga,
// desde que o Lançar continue inteiro na tela (e dentro da crônica, se ela rola por conta própria).
export const FOLGA_HUD = 12;
function rolador(el) {
  for (let p = el.parentElement; p; p = p.parentElement) {
    const o = getComputedStyle(p).overflowY;
    if ((o === "auto" || o === "scroll") && p.scrollHeight > p.clientHeight) return p;
  }
  return null;
}
const hudDaCena = () => (typeof document !== "undefined" && document.querySelector ? document.querySelector("#cena-estado") : null);
export function folgaDoHud(barra, lancarOuNada, hud = hudDaCena()) {
  if (!hud || !barra || !barra.getBoundingClientRect || typeof window === "undefined") return 0;
  // Com o Lançar escondido (logo depois do clique), quem precisa continuar à vista é a própria barra.
  const lancar = lancarOuNada && !lancarOuNada.hidden ? lancarOuNada : barra;
  const falta = () => hud.getBoundingClientRect().bottom + FOLGA_HUD - barra.getBoundingClientRect().top;
  const cronica = rolador(barra);
  // Mede de novo a cada passo: rolar a página também pode mover o HUD (sticky).
  for (let i = 0; i < 4 && falta() > 0.5; i++) {
    const f = Math.ceil(falta());
    // 1) a crônica sobe de volta, se o Lançar ainda couber nela;
    if (cronica && cronica.scrollTop > 0) {
      const sobra = cronica.getBoundingClientRect().bottom - 8 - lancar.getBoundingClientRect().bottom;
      const passo = Math.min(f, Math.floor(sobra), cronica.scrollTop);
      if (passo > 0) { cronica.scrollTop -= passo; continue; }
    }
    // 2) senão, a página, se o Lançar ainda couber na janela.
    const sobraJanela = window.innerHeight - 8 - lancar.getBoundingClientRect().bottom;
    const passo = Math.min(f, Math.floor(sobraJanela), window.scrollY);
    if (passo > 0) window.scrollBy(0, -passo);
    else break;
  }
  return Math.max(0, falta());
}

// O scrollIntoView da caixa respeita o HUD: para FOLGA_HUD px abaixo dele, não atrás.
export function margemDoHud(caixa, hud = hudDaCena()) {
  if (!hud || !caixa || !caixa.style || !hud.getBoundingClientRect) return;
  caixa.style.scrollMarginTop = `${Math.ceil(hud.getBoundingClientRect().height) + FOLGA_HUD}px`;
}

// Por `ms` depois do clique, cada quadro confere a folga e devolve a rolagem se a barra encostar
// no HUD. Se a pessoa rolar por conta própria (dedo, roda, teclado), a vigia para na hora.
export function vigiarFolga(barra, lancar, ms = 1500, hud = hudDaCena()) {
  if (!hud || typeof window === "undefined" || typeof requestAnimationFrame !== "function") return () => {};
  const fim = performance.now() + ms;
  let parado = false;
  const parar = () => {
    parado = true;
    for (const t of ["wheel", "touchstart", "keydown"]) window.removeEventListener(t, parar, true);
  };
  for (const t of ["wheel", "touchstart", "keydown"]) window.addEventListener(t, parar, { capture: true, passive: true });
  const quadro = () => {
    if (parado) return;
    if (!barra.isConnected || performance.now() > fim) { parar(); return; }
    folgaDoHud(barra, lancar, hud);
    requestAnimationFrame(quadro);
  };
  folgaDoHud(barra, lancar, hud);
  requestAnimationFrame(quadro);
  return parar;
}

function esperarClique(botao, depoisDeRolar) {
  return new Promise((resolve) => {
    botao.hidden = false;
    botao.disabled = false;
    // Destaque (pulso dourado no CSS) enquanto o teste espera o lance.
    botao.dataset.pendente = "true";
    botao.focus({ preventScroll: true });
    // A crônica rola só o bastante para o botão aparecer inteiro (a barra de cima continua à vista).
    if (botao.scrollIntoView) botao.scrollIntoView({ block: "nearest" });
    if (depoisDeRolar) depoisDeRolar();
    botao.addEventListener("click", () => {
      botao.hidden = true;
      delete botao.dataset.pendente;
      resolve();
    }, { once: true });
  });
}
