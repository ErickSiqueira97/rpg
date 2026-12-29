// Coleção da mesa de dados na janela "Loja": escolher, comprar com Diamantes e ver uma prévia.
// Preço, saldo e posse vêm do servidor; o cliente só manda o id do item e uma chave.
// A prévia toca um exemplo fixo pela MESMA sequência do jogo (jogarPedido): iniciativa, quem
// começa, o seu ataque com a soma e o dano. Os números são de exemplo: não é rolagem do jogo,
// não chama o servidor e não consome nada.

// Mesma URL (com a versão) que app.js, duelos.js e grupo.js usam: um só módulo, sem cache velho.
import { jogarPedido } from "./mesa-jogo.js?v=23";
import { APARENCIAS } from "./temas.js";


// Sem saldo (UX5-01): o botão fica desligado e diz quanto falta ("Faltam 150" + a gema do saldo). Comprar Diamantes
// segue na aba Diamantes da mesma janela. Cartão 304: a gema é a moeda-diamante.svg do saldo, não um losango.
function botaoFaltam(preco, saldo) {
  const falta = preco - saldo;
  const b = no("button", "loja-cartao-comprar loja-faltam", `Faltam ${falta} `);
  const gema = no("img", "loja-faltam-gema");
  gema.src = "/static/art/moeda-diamante.svg";
  gema.alt = "";
  gema.width = gema.height = 20; // 1.25rem, o tamanho da gema do "?" de Diamantes na mesma janela
  gema.style.verticalAlign = "middle"; // CSSOM: a CSP barra o atributo style
  b.append(gema);
  b.type = "button";
  b.disabled = true;
  b.setAttribute("aria-label", `Faltam ${falta} Diamantes para comprar`);
  return [b];
}

// Confirmação no estilo da gravura (static/confirmar.js); cai no confirm do navegador se faltar.
function confirmarCompra(titulo, texto, confirmar) {
  if (window.rpgConfirmar) return window.rpgConfirmar({ titulo, texto, confirmar, cancelar: "Voltar à loja" });
  return Promise.resolve(window.confirm(titulo + " " + texto));
}

function no(tag, classe, texto) {
  const el = document.createElement(tag);
  if (classe) el.className = classe;
  if (texto != null) el.textContent = texto;
  return el;
}

// Miniatura do visual no cartão da loja: ninguém compra o que não vê.
// d20 desenhado em SVG com as cores da aparência; tabuleiro com o fundo do tema; moldura,
// selo e marcador com a mesma prévia de cosmeticos.js.
const SVG = "http://www.w3.org/2000/svg";
function s(tag, attrs) {
  const el = document.createElementNS(SVG, tag);
  Object.entries(attrs || {}).forEach(([k, v]) => el.setAttribute(k, v));
  return el;
}
function d20(aparencia) {
  const a = aparencia || APARENCIAS.padrao;
  const svg = s("svg", { viewBox: "0 0 100 100", class: "loja-d20", "aria-hidden": "true", focusable: "false" });
  svg.append(s("polygon", { points: "50,4 90,27 90,73 50,96 10,73 10,27", fill: a.face, stroke: a.faceBorda, "stroke-width": 2.5, "stroke-linejoin": "round" }));
  svg.append(s("polygon", { points: "50,22 78,68 22,68", fill: a.faceBorda, "fill-opacity": 0.35, stroke: a.contorno || a.faceBorda, "stroke-width": 1.4, "stroke-linejoin": "round" }));
  svg.append(s("path", { d: "M50 22 L50 4 M50 22 L10 27 M50 22 L90 27 M78 68 L90 27 M78 68 L90 73 M78 68 L50 96 M22 68 L10 73 M22 68 L50 96 M22 68 L10 27", stroke: a.contorno || a.faceBorda, "stroke-width": 1.2, fill: "none" }));
  if (a.brilho) svg.append(s("path", { d: "M50 8 L84 28", stroke: a.brilho, "stroke-opacity": 0.55, "stroke-width": 2, "stroke-linecap": "round" }));
  const t = s("text", { x: 50, y: 58, "text-anchor": "middle" });
  t.style.cssText = `font:700 19px Georgia, serif;fill:${a.numero}`; // CSSOM: a CSP barra o atributo style
  t.textContent = "20";
  svg.append(t);
  return svg;
}
// rotulos (só tabuleiro): { nome, selo }. Cartão 141 (e): o nome vai DENTRO da mesa, centralizado, sem fileira
// própria; na folha, o selo (preço ou "Em uso") também. A caixa é aria-hidden: quem lê ouve o rótulo do botão/folha.
// heroi (cartão 303): o herói ativo, para a Moldura sair com a foto dele; null cai na carta de exemplo.
function miniatura(encaixeId, visual, rotulos, heroi) {
  const caixa = no("div", "loja-miniatura");
  caixa.setAttribute("aria-hidden", "true");
  if (encaixeId === "aparencia") {
    caixa.append(d20(APARENCIAS[visual]));
  } else if (encaixeId === "tabuleiro") {
    const mesa = no("div", "mesa-dados loja-miniatura-mesa");
    mesa.dataset.tabuleiro = visual || "padrao";
    if (rotulos && rotulos.selo) mesa.append(no("span", "loja-cartao-selo", rotulos.selo));
    mesa.append(d20(APARENCIAS.padrao));
    if (rotulos && rotulos.nome) mesa.append(no("span", "loja-cartao-nome loja-mesa-nome", rotulos.nome));
    caixa.append(mesa);
  } else if (SEM_DADOS.includes(encaixeId) && window.rpgCosmeticos) {
    caixa.append(window.rpgCosmeticos.previa(encaixeId, visual, heroi));
  } else {
    caixa.append(d20(APARENCIAS.padrao));
    caixa.dataset.movimento = encaixeId;
  }
  return caixa;
}

function chave() {
  return (crypto.randomUUID && crypto.randomUUID()) || String(Date.now()) + Math.random().toString(16).slice(2);
}

let previaAberta = null; // AbortController da prévia em andamento

// Exemplo da prévia: no formato que o servidor manda ao jogo (app/engine/dados.py), com números
// fixos. Ao ver um Efeito, o exemplo é um 20 natural, para o efeito do crítico aparecer.
// natural: o d20 de exemplo (o "Rolar para testar" alterna 14, 20 e 1 para mostrar o crítico e a
// falha crítica). Números fixos e locais: nada vai ao servidor.
export function pedidoDeExemplo(encaixeId, natural = encaixeId === "efeito" ? 20 : 14) {
  return {
    grupos: [
      { rotulo: "Sua iniciativa", quem: "iniciativa", lado: "jogador", dados: [{ tipo: "d20", valor: 15 }] },
      { rotulo: "Iniciativa do Boneco de Treino", quem: "iniciativa", lado: "inimigo", dados: [{ tipo: "d20", valor: 9 }] },
      { rotulo: "Seu ataque", quem: "jogador", lado: "jogador", dados: [{ tipo: "d20", valor: natural }] },
      // Errou (1 natural): sem dano, como no jogo.
      ...(natural === 1 ? [] : [{ rotulo: "Seu dano", quem: "jogador", lado: "jogador", dados: [{ tipo: "d8", valor: 6 }], conta: "D8 6 + modificador 3 = 9 cortante" }]),
    ],
    iniciativa: { veredito: "Você começa.", explicacao: "", abriu: true },
    resumo: {
      tipo: "ataque", rotulo: "", dados: [natural], modo: "normal", natural, total: natural + 5, cd: 15, alvo: "CA",
      resultado: natural === 1 ? "falha" : "sucesso", critico: natural === 20, ...(natural === 1 ? {} : { dano: 9 }),
      modificadores: [{ rotulo: "Força", valor: 3 }, { rotulo: "Proficiência", valor: 2 }],
    },
  };
}

// Peso extra que cada visual baixa na primeira vez que entra numa mesa (KB, já comprimido).
// Só o que a mesa de verdade usa: a miniatura da loja não baixa textura.
export const PESO_EXTRA_KB = {
  tabuleiro: { padrao: 39, taverna: 15, conves: 24, observatorio: 15, obsidiana: 39, carta: 0 },
  aparencia: { padrao: 11 },
};
export function pesoExtra(encaixeId, visual) {
  return (PESO_EXTRA_KB[encaixeId] && PESO_EXTRA_KB[encaixeId][visual]) || 0;
}

const EXEMPLOS = [14, 20, 1];
let testes = 0;

async function previa(host, visual, encaixeId, ritmo, natural, som = {}) {
  fecharPrevia();
  const controle = new AbortController();
  previaAberta = controle;
  host.replaceChildren();
  host.hidden = false;
  host.append(no("p", "loja-nota", "Só visual: um exemplo com números fixos, igual à sequência do jogo. Não é uma rolagem de verdade e não consome nada."));
  host.scrollIntoView({ block: "nearest" });
  try {
    await jogarPedido(host, pedidoDeExemplo(encaixeId, natural), {
      ...visual, ritmo, titulo: "Exemplo de combate", semClique: true, sinal: controle.signal,
      telaCheia: false, // Onda 2: a prévia fica dentro da Loja (a tela cheia é da rolagem de verdade)
      // Som do perfil (volume e mudo); o botão de som da prévia salva no perfil, como no jogo.
      som: som.atual, aoMudarSom: som.aoMudar,
      // A explicação da iniciativa é do jogo de verdade: a prévia não gasta as vezes dela.
      armazem: { getItem: () => "99", setItem: () => {} },
    });
  } finally {
    if (previaAberta === controle) previaAberta = null;
  }
}

// Tipo de visual aberto na loja (Tabuleiro, Dados, Animação, Efeito, Moldura...): fica entre aberturas.
let encaixeAberto = "tabuleiro";
// Espaços que não rolam dados: a prévia é um desenho (moldura, lacre, marcador).
const SEM_DADOS = ["moldura", "selo", "marcador"];

function cartaoConjunto(c, dados, ctx) {
  const { api, avisar, desenhar } = ctx;
  const item = no("li", "loja-cartao loja-conjunto");
  item.append(no("span", "loja-cartao-selo", c.completo ? "Completo" : (c.preco + " Diamantes" + (c.precoCheio > c.preco ? " (de " + c.precoCheio + ")" : ""))),
    no("h3", "loja-cartao-nome", c.nome), no("p", "loja-cartao-desc", c.descricao));
  const lista = no("ul", "loja-conjunto-pecas");
  c.pecas.forEach((p) => lista.append(no("li", p.possui ? "possui" : "", (p.possui ? "✓ " : "· ") + p.nome)));
  item.append(lista);
  const botoes = no("div", "loja-cartao-botoes");
  if (!c.completo) {
    if (dados.diamantes < c.preco) {
      botoes.append(...botaoFaltam(c.preco, dados.diamantes));
      item.append(botoes);
      return item;
    }
    const comprar = no("button", "loja-cartao-comprar", "Comprar o conjunto");
    comprar.type = "button";
    comprar.addEventListener("click", async () => {
      if (!(await confirmarCompra(`Comprar ${c.nome}?`, `Custa ${c.preco} Diamantes. Entra o que falta na sua coleção. É só visual.`, `Comprar por ${c.preco} Diamantes`))) return;
      comprar.disabled = true;
      try {
        desenhar(await api("/api/mesa/conjuntos/comprar", { method: "POST", body: JSON.stringify({ conjuntoId: c.id, chave: chave() }) }));
        avisar(`${c.nome} entrou na sua coleção.`);
        window.rpgCelebrar?.("Na coleção", c.nome, "compra");
      } catch (e) {
        avisar(e.message);
        comprar.disabled = false;
      }
    });
    botoes.append(comprar);
  }
  item.append(botoes);
  return item;
}

// Botões de um visual: testar, usar ou comprar (ou "Faltam N" com a gema, sem saldo). Feitos para o cartão e para a folha.
function botoesDe(op, encaixe, dados, ctx, caixaPrevia) {
  const { api, avisar, desenhar } = ctx;
  const botoes = no("div", "loja-cartao-botoes");
  const visual = { ...dados.emUso, [encaixe.id]: op.visual };
  const comDados = !SEM_DADOS.includes(encaixe.id);
  const ver = no("button", null, comDados ? "Rolar para testar" : "Prévia");
  ver.type = "button";
  ver.addEventListener("click", () => {
    if (SEM_DADOS.includes(encaixe.id) && window.rpgCosmeticos) {
      fecharPrevia();
      caixaPrevia.replaceChildren(no("p", "loja-nota", "Prévia de " + op.nome + "."), window.rpgCosmeticos.previa(encaixe.id, op.visual, ctx.heroi && ctx.heroi()));
      caixaPrevia.hidden = false;
      caixaPrevia.scrollIntoView({ block: "nearest" });
      return;
    }
    // Cada toque mostra outro exemplo: comum, crítico e falha crítica (o Efeito começa no crítico).
    const inicio = encaixe.id === "efeito" ? 1 : 0;
    const natural = EXEMPLOS[(inicio + testes++) % EXEMPLOS.length];
    caixaPrevia.hidden = false;
    previa(caixaPrevia, visual, encaixe.id, ctx.ritmo && ctx.ritmo(), natural, { atual: ctx.som && ctx.som(), aoMudar: ctx.aoMudarSom }).catch((e) => avisar(e.message));
  });
  botoes.append(ver);
  if (op.emUso) {
    const usando = no("button", null, "Em uso");
    usando.type = "button";
    usando.disabled = true;
    botoes.append(usando);
  } else if (op.possui) {
    const usar = no("button", null, "Usar");
    usar.type = "button";
    usar.addEventListener("click", async () => {
      usar.disabled = true;
      try {
        window.rpgFolha?.fechar();
        desenhar(await api("/api/mesa/cosmeticos/equipar", { method: "POST", body: JSON.stringify({ [encaixe.id]: op.visual }) }));
      } catch (e) {
        avisar(e.message);
        usar.disabled = false;
      }
    });
    botoes.append(usar);
  } else if (dados.diamantes < op.preco) {
    botoes.append(...botaoFaltam(op.preco, dados.diamantes));
  } else {
    const comprar = no("button", "loja-cartao-comprar", "Comprar");
    comprar.type = "button";
    comprar.addEventListener("click", async () => {
      if (!(await confirmarCompra(`Comprar ${op.nome}?`, `Custa ${op.preco} Diamantes. É só visual: não muda nenhum número do jogo.`, `Comprar por ${op.preco} Diamantes`))) return;
      comprar.disabled = true;
      try {
        window.rpgFolha?.fechar();
        desenhar(await api("/api/mesa/cosmeticos/comprar", { method: "POST", body: JSON.stringify({ itemId: op.itemId, chave: chave() }) }));
        avisar(`${op.nome} entrou na sua coleção.`);
        window.rpgCelebrar?.("Na coleção", op.nome, "compra");
      } catch (e) {
        avisar(e.message);
        comprar.disabled = false;
      }
    });
    botoes.append(comprar);
  }
  return botoes;
}

// Visuais em grade (UX5-04, L7): o cartão é a prévia quadrada, o nome e o preço; o toque abre a folha do
// item com a descrição, o "Rolar para testar" (a prévia roda dentro da folha) e a compra.
function cartao(op, encaixe, dados, ctx) {
  const item = no("li", "loja-cartao");
  item.dataset.emUso = op.emUso ? "true" : "false";
  item.dataset.encaixe = encaixe.id;
  const selo = op.gratis ? "Grátis" : op.possui ? "Na coleção" : `${op.preco} Diamantes`;
  // Tabuleiro (cartão 141, e): a mesa é o cartão inteiro e o nome mora nela; os outros visuais seguem com o nome embaixo.
  const naMesa = encaixe.id === "tabuleiro";
  const abrir = no("button", "loja-cartao-abrir");
  abrir.type = "button";
  abrir.setAttribute("aria-haspopup", "dialog");
  abrir.setAttribute("aria-label", `${op.nome}, ${op.emUso ? "em uso" : selo}: ver detalhes`);
  abrir.append(miniatura(encaixe.id, op.visual, naMesa ? { nome: op.nome } : null, ctx.heroi && ctx.heroi()));
  if (!naMesa) abrir.append(no("span", "loja-cartao-nome", op.nome));
  item.append(no("span", "loja-cartao-selo", selo), abrir);
  // Na grade, os botões ficam fora da vista (a ação é na folha); continuam no cartão para quem lê a lista.
  item.append(botoesDe(op, encaixe, dados, ctx, ctx.caixaPrevia));
  abrir.addEventListener("click", () => {
    if (!window.rpgFolha) return;
    const caixa = no("div", "loja-folha-previa");
    caixa.hidden = true;
    const corpo = [no("p", "loja-cartao-desc", op.descricao)];
    corpo.push(caixa, botoesDe(op, encaixe, dados, ctx, caixa));
    const sub = op.emUso ? "Em uso" : selo;
    if (naMesa) {
      // Tabuleiro (cartão 141, e): a folha abre com a prévia da mesa no topo, de borda a borda, com o nome e o selo
      // dentro dela; o cabeçalho de texto sai da vista (o h2 segue rotulando a folha). "Rolar para testar" troca a
      // prévia parada pela rolagem de exemplo no mesmo lugar.
      const tampo = miniatura("tabuleiro", op.visual, { nome: op.nome, selo: sub });
      tampo.classList.add("loja-folha-mesa");
      caixa.append(tampo);
      caixa.hidden = false;
      corpo.splice(corpo.indexOf(caixa), 1);
      corpo.unshift(caixa);
    }
    window.rpgFolha.abrir({ titulo: op.nome, subtitulo: sub, corpo, classe: "folha-loja" + (naMesa ? " folha-tabuleiro" : ""), aoFechar: fecharPrevia });
  });
  return item;
}

// raiz: a janela da Loja. api: a função api() do app. aoMudar(emUso): avisa o app do visual em uso.
// ritmo(): ritmo da rolagem do perfil ("normal" | "rapido"), para a prévia tocar igual ao jogo.
// som(): { volume, mudo } do perfil; aoMudarSom(mudança): salva no perfil.
// heroi(): o herói ativo {nome, nivel, retrato, racaId, corpo} ou null (cartão 303: a prévia da Moldura).
export async function montarColecao(raiz, { api, aoMudar, avisar, ritmo, som, aoMudarSom, heroi }) {
  const filtros = raiz.querySelector("#mesa-filtros");
  const grade = raiz.querySelector("#mesa-encaixes");
  const caixaPrevia = raiz.querySelector("#mesa-previa");

  const desenhar = (dados) => {
    if (window.rpgHudDiamantes) window.rpgHudDiamantes(dados.diamantes);
    aoMudar && aoMudar(dados.emUso);
    const abas = [...dados.encaixes, ...(dados.conjuntos && dados.conjuntos.length ? [{ id: "conjuntos", nome: "Conjuntos" }] : [])];
    if (!abas.some((e) => e.id === encaixeAberto)) encaixeAberto = abas[0].id;
    filtros.replaceChildren(...abas.map((encaixe) => {
      const botao = no("button", "loja-filtro", encaixe.nome);
      botao.type = "button";
      botao.setAttribute("aria-pressed", encaixe.id === encaixeAberto ? "true" : "false");
      botao.addEventListener("click", () => {
        encaixeAberto = encaixe.id;
        desenhar(dados);
      });
      return botao;
    }));
    const ctx = { api, avisar, desenhar, caixaPrevia, ritmo, som, aoMudarSom, heroi };
    if (encaixeAberto === "conjuntos") {
      grade.replaceChildren(...dados.conjuntos.map((c) => cartaoConjunto(c, dados, ctx)));
      return;
    }
    const encaixe = dados.encaixes.find((e) => e.id === encaixeAberto);
    grade.replaceChildren(...encaixe.opcoes.map((op) => cartao(op, encaixe, dados, ctx)));
  };

  // Até a vitrine chegar, a grade mostra o "Abrindo a loja…" do index.html (cartão 165), que o desenho substitui.
  // Se o pedido falhar, o aviso sai (o app mostra o erro): ele não fica prometendo uma vitrine que não vem.
  const dados = await api("/api/mesa/cosmeticos").catch((erro) => {
    grade.querySelectorAll(":scope > .abrindo").forEach((aviso) => aviso.remove());
    throw erro;
  });
  desenhar(dados);
}

// Fecha a prévia em andamento (ao fechar a janela da loja), liberando a GPU.
export function fecharPrevia() {
  if (previaAberta) {
    previaAberta.abort();
    previaAberta = null;
  }
}
