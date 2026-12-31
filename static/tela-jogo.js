// Tela de jogo única (Fase 0 do plano de 15/12): missão, saga, campanha em grupo e duelo com os mesmos blocos, no
// mesmo lugar. No computador, o painel do herói fica na coluna da direita com as abas Missão (ou Duelo), Mochila,
// Técnicas e Diário; no celular, a faixa Mapa · Missão · Mochila · Técnicas · Diário abre o mesmo painel como folha de
// baixo (a mesma marcação e o mesmo CSS da missão, pela classe .tela-jogo). O mapa tem sempre o seu lugar: onde o
// modo ainda não tem mapa, o espaço fica reservado e diz isso.
// Baixado só quando uma partida abre (fora da primeira tela). Usa o que o app.js deixa no escopo global: api(), say(),
// rpgInventario, rpgMapa, rpgFolhaJogo e rpgAtivarAba.

const NOMES_MODO = { ataque: "Ataque", area: "Área", cura: "Cura", vigor: "Vigor", reacao: "Reação", condicao: "Condição", utilidade: "Utilidade" };

function el(tag, props, filhos) {
  const n = document.createElement(tag);
  Object.assign(n, props || {});
  (filhos || []).forEach((f) => f && n.append(f));
  return n;
}

// Custo em PE de uma técnica como o motor cobra: truque grátis; o resto pelo número da carta.
export function custoEmPe(tecnica) {
  // Bug 6 do playtest de 15/12: a API manda o custo em "custoPe" (o mesmo número da Ficha e da cobrança). O painel
  // lia "custo", que não existe, e mostrava 2 PE para tudo.
  if (!tecnica) return 0;
  if (tecnica.custoPe !== undefined && tecnica.custoPe !== null) return Number(tecnica.custoPe) || 0;
  return Number(tecnica.circulo) === 0 ? 0 : 2;
}

// O texto que o "Usar" escreve no campo. Citar a técnica do deck pelo nome faz o motor resolver essa técnica
// (app/engine/acao_fontes.py, _sanity_intent): é o mesmo caminho em todos os modos.
export function textoDaTecnica(tecnica, alvo) {
  const semAlvo = ["cura", "vigor", "utilidade"].includes(tecnica.modo) || !alvo;
  return "Uso " + tecnica.nome + (semAlvo ? "." : " contra " + alvo + ".");
}

// Os dons do herói (item 9 do QA, 22/12): as habilidades sem PE, com o que fazem e como usar — na missão é onde elas
// são usadas. A origem segue a regra de static/arvore.js (origemDoDom).
function origemDoDom(dom) {
  const o = String((dom && dom.origem) || "").trim();
  if (!o || o === "neutro") return "Dom de classe";
  if (o.startsWith("neutro:")) return "Dom de classe (" + o.slice(7).trim() + ")";
  return "Dom de " + o;
}
export function listaDeDons(dons) {
  if (!dons || !dons.length) return null;
  const secao = el("section", { className: "tj-dons" });
  secao.setAttribute("aria-label", "Dons do herói");
  secao.append(el("h3", { textContent: "Dons do herói" }), el("p", { className: "muted", textContent: "Sempre seus, sem custo de PE." }));
  const lista = el("ul", { className: "tj-tecnicas-lista" });
  dons.forEach((dom) => {
    const li = el("li", { className: "tj-tecnica tj-dom" });
    li.dataset.dom = dom.id;
    li.append(el("p", { className: "tj-tecnica-nome" }, [el("strong", { textContent: dom.nome }), el("small", { textContent: " · " + origemDoDom(dom) })]),
      el("p", { className: "tj-tecnica-efeito", textContent: dom.regra || "" }),
      el("p", { className: "muted tj-tecnica-nota" }, [el("b", { textContent: "Como usar: " }), document.createTextNode(dom.comoUsar || "")]));
    lista.append(li);
  });
  secao.append(lista);
  return secao;
}

// Lista as técnicas do deck com custo, efeito e "Usar". Sem PE para o custo, o botão fica desligado e diz o motivo.
export function listaDeTecnicas(dados, { pe, alvo, escrever, bloqueado }) {
  const porId = Object.fromEntries(((dados && dados.tecnicas) || []).map((t) => [t.id, t]));
  const deck = ((dados && dados.deck) || []).map((id) => porId[id]).filter(Boolean);
  const caixa = el("div", { className: "tj-tecnicas" });
  const dons = listaDeDons(dados && dados.dons);
  if (!dados || !dados.usaTecnicas) {
    caixa.append(el("p", { className: "muted", textContent: "Este herói não usa técnicas (sem Via). Os golpes da classe estão na Ficha." }), ...(dons ? [dons] : []));
    return caixa;
  }
  if (!deck.length) {
    caixa.append(el("p", { className: "muted", textContent: "Nenhuma técnica preparada. Monte o deck na aba Árvore do herói, antes de entrar na partida." }), ...(dons ? [dons] : []));
    return caixa;
  }
  const lista = el("ul", { className: "tj-tecnicas-lista" });
  deck.forEach((t) => {
    const custo = custoEmPe(t);
    const li = el("li", { className: "tj-tecnica" });
    li.dataset.modo = t.modo;
    const cabeca = el("p", { className: "tj-tecnica-nome" }, [el("strong", { textContent: t.nome }),
      el("small", { textContent: " · " + (NOMES_MODO[t.modo] || t.modoNome || t.modo) + " · " + (custo ? custo + " PE" : "não gasta PE") })]);
    li.append(cabeca, el("p", { className: "tj-tecnica-efeito", textContent: t.efeito || "" }));
    if (t.modo === "reacao") {
      li.append(el("p", { className: "muted tj-tecnica-nota", textContent: "Reação: dispara sozinha quando o momento chega." }));
    } else {
      const falta = custo > Number(pe || 0);
      const usar = el("button", { type: "button", className: "botao-selo", textContent: "Usar" });
      usar.disabled = Boolean(bloqueado) || falta;
      if (falta) li.append(el("p", { className: "muted tj-tecnica-nota", textContent: "Faltam PE: custa " + custo + ", você tem " + Number(pe || 0) + "." }));
      usar.addEventListener("click", () => escrever(textoDaTecnica(t, alvo)));
      li.append(usar);
    }
    lista.append(li);
  });
  caixa.append(lista, ...(dons ? [dons] : []));
  return caixa;
}

const cacheTecnicas = new Map();
// O deck se prepara fora da partida: a lista vale para uma partida só. Bug 2 do playtest de 15/12: guardada por
// herói a página inteira, a saga mostrava o deck de antes ("Nenhuma técnica preparada") depois de montá-lo no lobby.
export function chaveDoDeck(personagemId, partida) {
  return String(personagemId) + "|" + String(partida || "");
}

// Árvore (Lote A1, PR4): com a flag ligada, o painel Técnicas da partida é a MESMA teia do hub, em modo uso — nó
// aceso → Usar (o mesmo texto que o "Usar" da lista escreve no campo); apagado, só leitura. A lista-deck não aparece.
// A técnica é um rascunho. Só o formulário de Agir envia a jogada.
export function barraDeTecnicas(barra, teia, { pe, alvo, campo, envio }) {
  const botoes = [];
  for (const no of teia.dados.nos) {
    if (!no.utilizavel || ["passiva", "passivo", "reacao"].includes(no.modo)) continue;
    const custo = custoEmPe(no);
    const falta = custo > Number(pe || 0);
    const titulo = no.nome + " · " + custo + " PE" + (falta ? " (PE insuficiente)" : "");
    const b = el("button", { type: "button", className: "golpe-tecnica", title: titulo, disabled: falta });
    b.setAttribute("aria-label", titulo);
    if (custo) b.dataset.custaPe = "1";
    // Mesmo contorno de pedra e gemas da Árvore, inclusive o selo quando falta a pintura.
    b.append(teia.arteDaCarta(no));
    const texto = textoDaTecnica(no, alvo).replace(/\s+/g, " ").trim();
    b.setAttribute("aria-pressed", String(!falta && campo.value === texto));
    b.addEventListener("click", () => {
      if (falta || envio.ocupado()) return;
      const selecionar = campo.value !== texto;
      envio.preencher(selecionar ? texto : "");
      campo.setSelectionRange(campo.value.length, campo.value.length);
      for (const outro of botoes) outro.setAttribute("aria-pressed", String(selecionar && outro === b));
    });
    botoes.push(b);
  }
  barra.replaceChildren(...botoes);
}

const teias = new WeakMap();
let arvoreModulo = null;
async function desenharArvore(host, { personagemId, partida, pe, alvo, escrever, bloqueado, recarregar }) {
  const chave = chaveDoDeck(personagemId, partida);
  const atual = teias.get(host);
  if (atual && atual.chave === chave && !recarregar && host.querySelector(".arvore")) {
    atual.teia.atualizarUso({ pe, alvo, bloqueado });
    return atual.teia;
  }
  arvoreModulo = arvoreModulo || import("/static/arvore.js?v=12");
  const m = await arvoreModulo;
  // Usar escreve a jogada no campo: a Árvore em tela cheia (static/app.js) fecha antes, para o campo ficar à vista.
  const usar = (texto) => {
    if (window.rpgArvoreCheia && window.rpgArvoreCheia.aberta()) window.rpgArvoreCheia.fechar();
    if (escrever) escrever(texto);
  };
  const teia = await m.montar(host, { personagemId, modo: "usar", pe, alvo, escrever: usar, bloqueado,
    avisar: (texto) => window.say && window.say(texto) });
  teias.set(host, { chave, teia });
  return teia;
}

export async function desenharTecnicas(host, { personagemId, partida, pe, alvo, escrever, bloqueado, recarregar, barra, campo, envio }) {
  if (!host) return;
  if (!personagemId) {
    host.replaceChildren(el("p", { className: "muted", textContent: "Seu herói ainda não está na partida." }));
    return;
  }
  if (window.rpgArvoreLigada) {
    try {
      const teia = await desenharArvore(host, { personagemId, partida, pe, alvo, escrever, bloqueado, recarregar });
      if (barra && !bloqueado && barra.isConnected) barraDeTecnicas(barra, teia, { pe, alvo, campo, envio });
    } catch (erro) {
      host.replaceChildren(el("p", { className: "muted", textContent: "A Árvore não abriu agora. " + (erro.message || "") }));
    }
    return;
  }
  try {
    const chave = chaveDoDeck(personagemId, partida);
    if (recarregar || !cacheTecnicas.has(chave)) cacheTecnicas.set(chave, await window.api("/api/personagens/" + personagemId + "/tecnicas"));
    host.replaceChildren(listaDeTecnicas(cacheTecnicas.get(chave), { pe, alvo, escrever, bloqueado }));
  } catch (erro) {
    host.replaceChildren(el("p", { className: "muted", textContent: "As técnicas não abriram agora. " + (erro.message || "") }));
  }
}

// O lugar do mapa: com mapa, o botão abre o mapa em tela cheia; sem mapa, o espaço fica e diz que é o mapa futuro.
export function caixaDoMapa(mapa, aoAbrir) {
  const caixa = el("section", { className: "tj-mapa" });
  caixa.setAttribute("aria-label", "Mapa");
  if (mapa && aoAbrir) {
    caixa.append(el("p", { className: "tj-mapa-titulo", textContent: "Mapa" }));
    const abrir = el("button", { type: "button", className: "botao-contorno", textContent: "Ver o mapa" });
    abrir.addEventListener("click", aoAbrir);
    caixa.append(abrir);
  } else {
    caixa.dataset.reservado = "true";
    caixa.append(el("p", { className: "tj-mapa-titulo", textContent: "Mapa" }),
      el("p", { className: "muted", textContent: "Este modo ainda não tem mapa. O espaço fica reservado para ele." }));
  }
  return caixa;
}

function vitais(v) {
  const p = el("p", { className: "tj-vitais" });
  if (!v) return p;
  p.textContent = "Vida " + v.vida + "/" + v.vidaMax + (Number(v.vidaTemp) > 0 ? " +" + v.vidaTemp + " temp." : "") + (v.peMax ? " · PE " + (v.pe ?? 0) + "/" + v.peMax : "") + (v.ca != null ? " · defesa " + v.ca : "");
  return p;
}

// Monta (uma vez) a faixa do celular, o fundo da folha e o painel com as abas na tela de grupo ou de duelo.
export function montarPainel(tela, { prefixo, rotuloMissao, diario, ancora }) {
  if (tela.querySelector(":scope .mesa > .coluna-painel[data-tela-jogo]")) return tela.querySelector(".coluna-painel[data-tela-jogo]");
  tela.classList.add("tela-jogo");
  const mesa = tela.querySelector(".mesa");
  let painel = mesa.querySelector(":scope > .coluna-painel");
  if (!painel) {
    painel = el("div", { className: "coluna-painel" });
    mesa.append(painel);
  }
  painel.dataset.telaJogo = "";
  const abas = [["missao", rotuloMissao], ["mochila", "Mochila"], ["tecnicas", "Árvore"], ...(diario ? [["diario", "Diário"]] : [])];
  const tablist = el("div", { role: "tablist" });
  tablist.setAttribute("role", "tablist");
  tablist.setAttribute("aria-label", "Seu herói na partida");
  const paineis = abas.map(([id, rotulo], i) => {
    const tab = el("button", { type: "button", id: prefixo + "-tab-" + id, textContent: rotulo });
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-controls", prefixo + "-painel-" + id);
    tab.setAttribute("aria-selected", i ? "false" : "true");
    tab.addEventListener("click", () => window.rpgAtivarAba(tab.id));
    tablist.append(tab);
    const corpo = el("div", { id: prefixo + "-painel-" + id, hidden: i > 0 });
    corpo.setAttribute("role", "tabpanel");
    corpo.setAttribute("aria-labelledby", tab.id);
    return corpo;
  });
  const fechar = el("button", { type: "button", className: "folha-fechar fechar-x", textContent: "×" });
  fechar.dataset.folhaFechar = "";
  fechar.setAttribute("aria-label", "Fechar o painel");
  const antigos = [...painel.childNodes];
  painel.replaceChildren(fechar, tablist, ...paineis);
  paineis[0].append(el("div", { className: "tj-missao" }), ...antigos);
  const fundo = el("div", { className: "folha-fundo", hidden: true });
  fundo.dataset.folhaFechar = "";
  mesa.insertBefore(fundo, painel);
  // Faixa do celular: Mapa primeiro (como na missão), depois as mesmas abas, na mesma ordem.
  const faixa = el("nav", { className: "jogo-folhas" });
  faixa.setAttribute("aria-label", "Painéis da partida");
  const mapa = el("button", { type: "button", className: "jogo-folha-botao", textContent: "Mapa" });
  mapa.dataset.tjMapa = "";
  faixa.append(mapa, ...abas.map(([id, rotulo]) => {
    const b = el("button", { type: "button", className: "jogo-folha-botao", textContent: rotulo });
    b.dataset.folhaAba = prefixo + "-tab-" + id;
    b.setAttribute("aria-controls", prefixo + "-painel-" + id);
    return b;
  }));
  ancora.before(faixa);
  return painel;
}

// A Mochila da partida (mesa, duelo): só Usar e Ler. Bug 4 (15/12): a mesa sincroniza a cada poucos segundos;
// redesenhar igual fechava o detalhe do item aberto, então ela só é redesenhada quando o que mostra mudou.
export function desenharMochila(corpo, inventario, mochila) {
  if (!corpo) return;
  // Bug 4 (15/12): a mesa sincroniza a cada poucos segundos. Redesenhar a mochila igual fechava o detalhe do item
  // que a pessoa tinha aberto; agora ela só é redesenhada quando o que ela mostra mudou.
  const assinatura = JSON.stringify([inventario || null, mochila && mochila.titulo, mochila && mochila.aviso, !!(mochila && mochila.usar)]);
  if (corpo) corpo.lerPergaminho = mochila && mochila.ler;
  if (corpo && corpo.dataset.assinatura !== assinatura) {
    corpo.dataset.assinatura = assinatura;
    const acoes = {};
    if (mochila && mochila.usar) acoes.usar = mochila.usar;
    // O alvo muda sem redesenhar a mochila: o "Ler" chama sempre a versão mais nova.
    if (mochila && mochila.ler) acoes.ler = (linha) => corpo.lerPergaminho(linha);
    if (inventario && window.rpgInventario) {
      // Um corpo que já é a seção da Mochila (a da tela de missão) recebe o desenho direto; os outros, uma seção nova.
      if (!corpo.classList.contains("inventario")) corpo.replaceChildren(el("section", { className: "inventario" }));
      // Preparar antes, usar durante: na partida, nada de equipar, desequipar ou descartar; só usar consumíveis.
      // Na partida a troca de equipamento fica fechada (bug 16): o detalhe do item diz por quê, em vez de esconder o botão.
      window.rpgInventario.renderizar(corpo.classList.contains("inventario") ? corpo : corpo.firstChild, { inventario, titulo: mochila.titulo || "", avisoUsar: mochila.aviso || "",
        avisoTroca: "Na partida, só Usar: o equipamento se troca antes de começar (na tela do herói).",
        acoes });
    } else {
      corpo.replaceChildren(el("p", { className: "muted", textContent: "A mochila aparece quando a partida começa." }));
    }
  }
}

// Redesenha o conteúdo do painel com o estado da partida.
export function atualizarPainel(tela, { prefixo, vitais: v, mapa, abrirMapa, extraMissao, inventario, mochila, tecnicas, diario }) {
  const missao = tela.querySelector("#" + prefixo + "-painel-missao .tj-missao");
  if (missao) missao.replaceChildren(vitais(v), caixaDoMapa(mapa, abrirMapa), ...(extraMissao || []));
  const botaoMapa = tela.querySelector("[data-tj-mapa]");
  if (botaoMapa) {
    botaoMapa.onclick = () => (mapa && abrirMapa ? abrirMapa() : window.rpgFolhaJogo.abrir(prefixo + "-tab-missao", tela));
  }
  desenharMochila(tela.querySelector("#" + prefixo + "-painel-mochila"), inventario, mochila);
  const corpoTecnicas = tela.querySelector("#" + prefixo + "-painel-tecnicas");
  if (corpoTecnicas && tecnicas) desenharTecnicas(corpoTecnicas, tecnicas);
  const corpoDiario = tela.querySelector("#" + prefixo + "-painel-diario");
  if (corpoDiario && diario) {
    // Cartão 141: o Diário é folha de livro (a mesma da missão solo), cada entrada um parágrafo, sem lista.
    const lista = (itens, vazio) => (itens.length ? el("div", { className: "diario-folha" }, itens.map((t) => el("p", { textContent: t }))) : el("p", { className: "muted", textContent: vazio }));
    // Missão e grupo: pessoas e pistas. Duelo (bug 18): crônica e regras, nas mesmas seções.
    const secoes = diario.secoes || [
      { titulo: "Pessoas", itens: diario.pessoas || [], vazio: "Ninguém conhecido ainda. Quem a mesa encontrar na história aparece aqui: explorem e conversem com quem estiver na cena." },
      { titulo: "Pistas achadas", itens: diario.pistas || [], vazio: "Nenhuma pista ainda. Observar, perguntar e investigar revelam pistas." },
    ];
    corpoDiario.replaceChildren(...secoes.flatMap((s) => [el("h3", { textContent: s.titulo }), lista(s.itens || [], s.vazio || "")]));
  }
}

export const REGRAS_DO_DUELO = [
  "Vence quem levar a vida do oponente a zero.",
  "Render-se, ou deixar passar o prazo de 24 h do turno, dá a vitória ao outro.",
  "Cada turno é uma ação. Beber poção e entrar em Fúria são ação bônus e podem vir junto do ataque.",
  "Rerrolar com a Inspiração Heroica, depois de um teste que falhou, não passa a vez.",
  "A mochila do duelo é a que o herói levou: o que ele usa aqui não sai da mochila da saga.",
];

// Bug 18 (15/12): o duelo também tem Diário. A crônica é a linha do motor de cada turno narrado, da mais nova
// para a mais antiga.
export function diarioDoDuelo(duelo) {
  const cronica = ((duelo && duelo.mensagens) || [])
    .filter((m) => m && m.papel === "narrador" && m.texto)
    .map((m) => String(m.texto).split("\n").find((linha) => linha.trim()) || "")
    .filter(Boolean)
    .slice(-12)
    .reverse();
  return { secoes: [
    { titulo: "Crônica do duelo", itens: cronica, vazio: "Nada aconteceu ainda. O primeiro turno abre a crônica." },
    { titulo: "Regras", itens: REGRAS_DO_DUELO, vazio: "" },
  ] };
}
