// Livro dos Achados: todos os épicos e lendários que podem cair nas conclusões (app/achado_epico.py).
// Tudo à vista (decisão do Erick): o que este herói ainda não achou fica em cinza, com o selo "Não achado";
// o que já caiu vem em cor com o selo "Achado". O servidor manda a lista, a ficha de cada peça e as chances
// (GET /api/personagens/{id}/achados). Este arquivo só baixa quando o livro abre (a primeira tela não o usa)
// e monta a própria janela. As peças de desenho vêm do inventario.js (rpgInventario.pecas).

const ESTILO = `
/* O cabeçalho fica preso e só o corpo rola. A janela .loja esconde o que transborda e dá rolagem só ao .loja-painel
   (mesa.css e gravura.css), que o Livro não usa. A folga do fim fica no último grupo: no corpo, ela soltaria o
   detalhe preso (sticky) da borda de baixo. */
#achados-dialog[open] { display: flex; flex-direction: column; overflow: hidden; }
#achados-dialog[open] > .achados-corpo { flex: 1 1 auto; min-height: 0; margin: 0; padding: 0.9rem 1.25rem 0;
  overflow-x: hidden; overflow-y: auto; overscroll-behavior: contain; }
#achados-dialog .achados-grupo:nth-last-child(2) { padding-bottom: calc(1.25rem + env(safe-area-inset-bottom)); }
@media (max-width: 40rem) { #achados-dialog[open] > .achados-corpo { padding-inline: 1rem; } }
#achados-dialog .achados-conta { margin: 0; color: var(--sepia); }
#achados-dialog .achados-como { margin: 0.75rem 0; }
#achados-dialog .achados-como dl { display: grid; grid-template-columns: 1fr auto; gap: 0.25rem 1rem; margin: 0.5rem 0; }
#achados-dialog .achados-como dd { margin: 0; text-align: right; }
#achados-dialog .achados-como ul { margin: 0.5rem 0 0; padding-left: 1.2rem; list-style: disc; }
#achados-dialog .achados-grupo { margin-top: 1rem; }
#achados-dialog .achados-grupo h3 { display: flex; align-items: baseline; justify-content: space-between; }
#achados-dialog .achados-grupo h3 small { color: var(--sepia); font-weight: 400; }
#achados-dialog .inv-celula[data-achado="false"] .inv-medalha { filter: grayscale(1); opacity: 0.55; }
#achados-dialog .inv-celula[data-achado="false"] .inv-celula-nome { color: var(--sepia); }
#achados-dialog .achados-selo { font-size: var(--fs-sm); font-weight: 400; color: var(--sepia); }
#achados-dialog .inv-celula[data-achado="true"] .achados-selo { color: var(--carmim); font-weight: 600; }
#achados-dialog .achados-detalhe { position: sticky; bottom: 0; z-index: 2; max-height: 60vh; overflow: auto; margin-top: 0.75rem;
  box-shadow: 0 -0.5rem 1rem color-mix(in srgb, var(--tinta) 18%, transparent); }
#achados-dialog .achados-detalhe:empty { display: none; }
/* Fase 1d (celular 360 e 412): o "×" tem coluna própria no cabeçalho e não corta nem cobre o texto embaixo;
   o anel de foco fica por dentro do botão (por fora, a borda da janela o cortava). */
#achados-dialog .loja-cabecalho { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center;
  gap: 0.5rem; padding-block: 0.5rem; }
#achados-dialog .loja-cabecalho h2 { margin: 0; min-width: 0; overflow-wrap: break-word; }
#achados-dialog .loja-cabecalho > .fechar-x { position: static; outline-offset: -4px; }
#achados-dialog .inv-celula-nome { overflow-wrap: break-word; word-break: normal; hyphens: manual; }
`;

function montarJanela() {
  const P = window.rpgInventario.pecas;
  const estilo = document.createElement("style");
  estilo.textContent = ESTILO;
  const dialogo = P.html("dialog", "gravura perfil loja");
  dialogo.id = "achados-dialog";
  dialogo.setAttribute("aria-labelledby", "achados-titulo");
  const titulo = P.html("h2", null, "Livro dos Achados");
  titulo.id = "achados-titulo";
  const fechar = P.botao("×", "fechar-dialogo fechar-x", () => dialogo.close());
  fechar.setAttribute("aria-label", "Fechar Livro dos Achados");
  const cabecalho = P.html("header", "loja-cabecalho");
  cabecalho.append(titulo, fechar);
  const corpo = P.html("div", "achados-corpo loja-runas");
  dialogo.append(estilo, cabecalho, corpo);
  document.body.append(dialogo);
  return dialogo;
}

// Aberto de dentro de um rank de Aventuras, o livro mostra só o que cai nele: épicos no rank B, épicos e lendários no A
// e no S. Nos ranks E, D e C nada cai: aparecem os épicos, que são os próximos, com o aviso. A regra é do servidor
// (app/achado_epico.py: RANKS_ELEGIVEIS e pode_ser_lendario).
export function doRank(livro, rank) {
  if (!rank) return livro;
  const grupos = livro.grupos.filter((g) => g.id !== "lendario" || rank === "A" || rank === "S");
  return { ...livro, grupos, total: grupos.reduce((n, g) => n + g.itens.length, 0), achados: grupos.reduce((n, g) => n + g.achados, 0),
    aviso: "EDC".includes(rank) ? "No rank " + rank + " ainda não cai achado: os primeiros caem no rank B." : "" };
}

// "N de M achados" e a garantia do herói.
function topo(P, livro) {
  const conta = P.html("p", "achados-conta", (livro.aviso ? livro.aviso + " " : "") + livro.achados + " de " + livro.total + " achados por este herói. " + livro.garantia);
  conta.setAttribute("aria-live", "polite");
  return conta;
}

function comoCaem(P, livro) {
  const caixa = P.html("details", "achados-como");
  caixa.append(P.html("summary", null, "Como os achados caem"));
  const dl = P.html("dl");
  livro.chances.forEach((c) => dl.append(P.html("dt", null, c.rotulo), P.html("dd", null, c.valor)));
  const regras = P.html("ul");
  livro.regras.forEach((r) => regras.append(P.html("li", null, r)));
  caixa.append(dl, regras);
  return caixa;
}

function detalhe(P, item, fechar) {
  const painel = P.html("section", "inv-detalhes loja-detalhe");
  painel.setAttribute("aria-label", "Detalhes do achado");
  const cabecalho = P.html("div", "det-cabecalho");
  const topoDet = P.html("div", "inv-det-topo");
  const textos = P.html("div", "inv-det-textos");
  textos.append(P.html("h3", "inv-det-nome", P.rotulo(item.nome)));
  textos.append(P.seloRaridade(item, item.slotNome || item.categoriaNome));
  textos.append(P.html("p", "achados-selo", item.achado ? "Achado por este herói" : "Ainda não achado"));
  topoDet.append(P.medalha(item, item.raridade), textos);
  cabecalho.append(topoDet, P.botaoFecharDetalhe(fechar));
  const corpo = P.html("div", "inv-det-corpo");
  corpo.append(...P.corpoItem(item, []));
  painel.append(cabecalho, corpo);
  painel.classList.add("inv-surge");
  return painel;
}

function cartao(P, item, aoEscolher) {
  const li = P.html("li");
  const b = P.botao("", "inv-celula loja-celula", () => aoEscolher(item, b));
  b.dataset.raridade = item.raridade;
  b.dataset.achado = item.achado ? "true" : "false";
  b.dataset.item = item.id;
  b.setAttribute("aria-label", P.rotulo(item.nome) + ", " + item.raridadeNome + ", " + (item.achado ? "achado" : "ainda não achado"));
  b.append(P.medalha(item, item.raridade), P.html("span", "inv-celula-nome", P.rotulo(item.nome)),
    P.html("span", "achados-selo", item.achado ? "Achado" : "Não achado"));
  li.append(b);
  return li;
}

export function desenhar(corpo, livro) {
  const P = window.rpgInventario.pecas;
  const area = P.html("div", "achados-detalhe");
  area.setAttribute("aria-live", "polite");
  let aberto = null;
  const fechar = () => {
    area.replaceChildren();
    if (aberto) { aberto.setAttribute("aria-pressed", "false"); aberto.focus(); }
    aberto = null;
  };
  const escolher = (item, botao) => {
    if (aberto === botao) return fechar();
    if (aberto) aberto.setAttribute("aria-pressed", "false");
    aberto = botao;
    botao.setAttribute("aria-pressed", "true");
    area.replaceChildren(detalhe(P, item, fechar));
  };
  const grupos = livro.grupos.map((g) => {
    const sec = P.html("section", "achados-grupo");
    const h = P.html("h3", null, g.nome);
    h.append(P.html("small", null, g.achados + " de " + g.itens.length));
    const ul = P.html("ul", "inv-grade loja-grade-runas");
    g.itens.forEach((item) => ul.append(cartao(P, item, escolher)));
    sec.append(h, ul);
    return sec;
  });
  // O detalhe fica preso embaixo da janela (folha que sobe), perto de onde o jogador tocou.
  corpo.replaceChildren(topo(P, livro), comoCaem(P, livro), ...grupos, area);
}

let janela = null;
let pedidos = 0;

// Cartão 165: a janela abre no toque, com "Abrindo o livro…" no lugar das peças (o mesmo aviso discreto do
// "Abrindo os rankings…"), e as peças entram quando o servidor responde. Antes, o toque não mostrava nada até a lista
// chegar. Fechou antes da resposta, a janela não reabre sozinha; o pedido falhou, ela fecha e o app mostra o erro.
export async function abrir(api, personagemId, rank) {
  if (!personagemId) return;
  janela = janela || montarJanela();
  const P = window.rpgInventario.pecas;
  const corpo = janela.querySelector(".achados-corpo");
  janela.querySelector("#achados-titulo").textContent = "Livro dos Achados" + (rank ? " · Rank " + rank : "");
  corpo.replaceChildren(P.html("p", "muted abrindo", "Abrindo o livro…"));
  if (!janela.open) janela.showModal();
  const pedido = ++pedidos;
  let livro;
  try {
    livro = await api("/api/personagens/" + encodeURIComponent(personagemId) + "/achados");
  } catch (erro) {
    if (pedido === pedidos && janela.open) janela.close();
    throw erro;
  }
  if (pedido !== pedidos || !janela.open) return;
  desenhar(corpo, doRank(livro, rank));
}
