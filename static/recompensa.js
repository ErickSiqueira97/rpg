// Fase 2, Frente C: o momento de recompensa (itens 19 a 21). Carregado tarde (rpgCarregarTardio), nunca na
// primeira tela. Só anima números que vieram do servidor (world.recompensa, app/recompensa.py):
// - XP, Runas e Diamantes sobem do valor de antes até o final; Diamantes com a origem;
// - itens do comum ao lendário, com destaque crescente, nome, origem e o que muda na ficha;
// - subida de nível tem um cartão próprio com o que destravou; o eco da escolha fecha a tela.
// Anime.js Onda 1: tudo nasce de uma vez no estado final; a cascata, a contagem e a cerimônia do nível vêm por cima,
// pelo ajudante da casa (static/animar.js). Com movimento reduzido ou sem o ajudante, fica o estado final.
// Nenhum som bloqueia a leitura.
(function () {
  const CSS = "/static/recompensa.css?v=5";
  const reduzido = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function garantirCss() {
    if (document.querySelector('link[data-recompensa]')) return;
    for (const href of [CSS, "/static/desfecho.css?v=1"]) {
      const link = document.createElement("link");
      link.rel = "stylesheet";
      link.href = href;
      link.dataset.recompensa = "true";
      document.head.append(link);
    }
  }

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto != null) no.textContent = texto;
    return no;
  }

  // Anime.js Onda 1: o "+N" conta pelo ajudante (static/animar.js, rpgAnimar.contar), de "antes" até o número do
  // servidor. O número final é escrito primeiro: sem o ajudante, com movimento reduzido (prefers-reduced-motion) ou no
  // toque, é ele que fica; o último texto é sempre o do servidor.
  function contar(no, antes, total, prefixo, opcoes) {
    const fim = Number(total) || 0;
    const ini = Math.min(Number(antes) || 0, fim);
    const escrever = (v) => { no.textContent = (prefixo || "") + v.toLocaleString("pt-BR"); };
    if (!window.rpgAnimar || reduzido()) { escrever(fim); return false; }
    return window.rpgAnimar.contar(ini, fim, escrever, opcoes);
  }

  const esperar = (ms) => (reduzido() ? Promise.resolve() : new Promise((r) => setTimeout(r, ms)));
  const tom = (nome) => { if (window.rpgTom) window.rpgTom(nome); };

  function contador(rotulo, extra) {
    const linha = el("p", "rec-contador");
    const r = el("span", "rec-rotulo", rotulo);
    const v = el("strong", "rec-valor", "0");
    linha.append(r, v);
    if (extra) linha.append(el("span", "rec-origem", extra));
    return { linha, valor: v };
  }

  function cartaoItem(item) {
    const c = el("li", "rec-item");
    c.dataset.raridade = item.raridade || "comum";
    const topo = el("p", "rec-item-topo");
    topo.append(el("strong", "rec-item-nome", item.nome), el("span", "rec-item-raridade", item.raridadeNome || "Comum"));
    c.append(topo, el("p", "rec-item-origem", "Origem: " + (item.origem || "recompensa")));
    if (item.muda) c.append(el("p", "rec-item-muda", "Na ficha: " + item.muda));
    return c;
  }

  // Cartão 282: o XP itemizado, como o servidor gravou na conclusão (missão, Chamado do Poço...) e, à parte, o que o
  // guardião já tinha dado na luta. Lista plana (regra 10): sem caixa, só texto. Uma parcela só e nada na luta: o
  // número de cima já diz tudo.
  function parcelasDoXp(xp) {
    const partes = (xp && Array.isArray(xp.parcelas) ? xp.parcelas : []).filter((p) => p && p.rotulo);
    const luta = xp && xp.naLuta && xp.naLuta.xp ? xp.naLuta : null;
    if (partes.length < 2 && !luta) return null;
    const ul = el("ul", "rec-parcelas");
    ul.setAttribute("aria-label", "De onde veio o XP");
    partes.forEach((p) => ul.append(el("li", null, p.rotulo + " +" + Number(p.xp || 0).toLocaleString("pt-BR"))));
    if (luta) ul.append(el("li", "rec-parcela-luta", luta.rotulo + " +" + Number(luta.xp).toLocaleString("pt-BR") + ", já somado na luta"));
    return ul;
  }

  // Estado primeiro (Anime.js Onda 1): o painel inteiro nasce de uma vez, já no estado final (números do servidor, todos
  // os itens, o nível, o eco e o convite com o botão). Nada espera animação; ela vem por cima (animarPainel).
  // Cartão 106: cerimonia = { rank, nome } no fim da Prova da Guilda; o painel abre com o selo do rank e o nome do herói.
  function revelar(host, r, cerimonia) {
    if (!host || !r || host.dataset.revelado === "true") return;
    host.dataset.revelado = "true";
    garantirCss();
    // Lição do A1 (cartão 164): só a primeira revelação de cada missão anima. Se o servidor mandar outra recompensa
    // (o painel se redesenha), ela vem pronta, sem contar de novo, e a animação em curso termina antes.
    const missao = host.dataset.missao || "";
    const anima = host.dataset.animado !== missao;
    host.dataset.animado = missao;
    if (window.rpgAnimar) window.rpgAnimar.encerrarTodas();
    host.replaceChildren();
    host.hidden = false;
    const rank = (cerimonia && cerimonia.rank) || "E";
    if (cerimonia) {
      const cab = el("header", "rec-cerimonia");
      const selo = el("span", "rank-letra", rank);
      selo.dataset.rank = rank;
      selo.setAttribute("aria-hidden", "true");
      cab.append(selo, el("h2", "rec-cerimonia-nome", cerimonia.nome || "Seu herói"), el("p", "rec-cerimonia-linha", "Herói da Guilda — Rank " + rank));
      host.append(cab);
    }
    const titulo = el("h3", "rec-titulo", "Recompensas");
    const nums = el("div", "rec-numeros");
    host.append(titulo, nums);
    // XP com o motivo do corte quando houve (teto do dia, repetição...): "+0" sem motivo parece erro.
    const xp = contador("XP", r.xp && r.xp.motivo ? r.xp.motivo : null);
    nums.append(xp.linha);
    const runas = r.runas && r.runas.ganho ? contador("Runas", "saldo " + (r.runas.saldo || 0)) : null;
    if (runas) nums.append(runas.linha);
    const dia = r.diamantes && r.diamantes.ganho ? contador("Diamantes", r.diamantes.origem) : null;
    if (dia) nums.append(dia.linha);
    const numeros = [[xp, (r.xp && r.xp.ganho) || 0], [runas, runas && r.runas.ganho], [dia, dia && r.diamantes.ganho]]
      .filter(([c]) => c);
    numeros.forEach(([c, ganho]) => contar(c.valor, ganho, ganho, "+")); // o final, já escrito
    const parcelas = parcelasDoXp(r.xp);
    if (parcelas) host.append(parcelas);
    const itens = Array.isArray(r.itens) ? r.itens.map(cartaoItem) : [];
    if (itens.length) {
      const lista = el("ul", "rec-itens");
      lista.setAttribute("aria-label", "Itens ganhos");
      lista.append(...itens);
      host.append(lista);
    }
    const nivel = r.nivel ? cartaoNivel(r.nivel) : null;
    if (nivel) host.append(nivel);
    if (Array.isArray(r.eco) && r.eco.length) {
      const eco = el("div", "rec-eco");
      r.eco.forEach((linha) => eco.append(el("p", null, linha)));
      host.append(eco);
    }
    if (r.convite) {
      // Fase 2, item 26 + cartão 106: o fim da Prova leva às missões do rank; um botão principal e o link do lobby.
      const acoes = el("div", "rec-convite");
      const ir = el("button", "botao-selo", "Ver as missões do rank " + rank);
      ir.type = "button";
      ir.addEventListener("click", () => {
        voltar();
        if (typeof irParaAventuras !== "function") return;
        irParaAventuras();
        // O rank escolhido pelo próprio botão do rank de Aventuras, com a lista e o rank novo do herói já carregados.
        Promise.all([painelAventuras(), carregarMissoes()]).then(() => {
          const botao = document.querySelector('#aventuras-ranks > button[data-rank="' + rank + '"]');
          if (botao) botao.click();
        }).catch(() => {});
      });
      const lobby = el("button", "rec-cerimonia-lobby", "Voltar ao lobby");
      lobby.type = "button";
      lobby.addEventListener("click", voltar);
      acoes.append(ir, lobby);
      host.append(acoes);
    }
    // A cerimônia abre do começo: o selo à vista, logo abaixo do HUD (a coluna vinha rolada até o fim da narração).
    // De novo quando o recompensa.css chega: é ele que tira a narração de cima.
    if (cerimonia && host.scrollIntoView) {
      const rolar = () => host.closest("#fim-missao").scrollIntoView({ block: "start" });
      const css = document.querySelector("link[data-recompensa]");
      rolar();
      if (css && !css.sheet) css.addEventListener("load", rolar, { once: true });
    }
    // Os tons seguem a ordem de antes (os itens, depois o nível), sem segurar nada da tela.
    const raro = (r.itens || []).some((i) => ["epico", "lendario", "mitico"].includes(i.raridade));
    tom(raro ? "raro" : "recompensa");
    if (nivel) esperar(400).then(() => tom("nivel"));
    if (anima) animarPainel(numeros, itens, nivel, r);
  }

  // A cascata das linhas ganhas (a mesma do PR 1: 45 ms entre linhas, teto de 600 ms) com cada "+N" contando junto da
  // sua linha; depois, a cerimônia do nível. Sem o ajudante ou com movimento reduzido, nada disso roda.
  const PASSO = 45;
  const CASCATA = 600;
  function animarPainel(numeros, itens, nivel, r) {
    const A = window.rpgAnimar;
    if (!A || reduzido()) return;
    const linhas = [...numeros.map(([c]) => c.linha), ...itens];
    if (A.cascata(linhas)) {
      numeros.forEach(([c, ganho], i) => contar(c.valor, 0, ganho, "+", { duracao: 900, atraso: Math.min(i * PASSO, CASCATA - 300) }));
    }
    if (nivel) cerimonia(nivel, r, linhas.length ? CASCATA : 0);
  }

  // Subida de nível: uma coreografia só, em sequência (rpgAnimar.sequencia, interrompível de uma vez pelo toque):
  // (a) o selo do nível (o cartão "Nível N!", bloco: o título é inline e não escala) aparece; (b) a barra de XP do HUD enche até o ponto do servidor (scaleX, nunca a largura:
  // parte de xp.antes / xp.total, os dois do servidor); (c) cada linha do que o servidor destravou acende.
  // Sem HUD à vista, o passo (b) sai e os outros ficam no lugar.
  function cerimonia(cartao, r, inicio) {
    const pontos = [...cartao.querySelectorAll(".rec-nivel-lista li")];
    const barra = document.querySelector(".hud-linha-xp .hud-cheio");
    const xp = r.xp || {};
    const total = Number(xp.total) || 0;
    const partida = total > 0 ? Math.max(0, Math.min(1, (Number(xp.antes) || 0) / total)) : 0;
    const visivel = (no) => no && no.getClientRects().length > 0;
    const passos = [
      { alvos: [cartao], params: { opacity: { from: 0, duration: 240, ease: "out(2)" }, scale: { from: 0.9, duration: 420, ease: "outBack(1.6)" } },
        em: inicio },
      { alvos: visivel(barra) && partida < 1 ? [barra] : [], params: { scaleX: { from: partida }, duration: 600, ease: "out(3)" }, em: inicio + 380 },
      { alvos: pontos, params: { opacity: { from: 0.15 }, translateX: { from: -6 }, duration: 260, ease: "out(2)",
        delay: (_el, i) => i * 140 }, em: inicio + 1000 },
    ];
    const teto = inicio + 1000 + Math.max(0, pontos.length - 1) * 140 + 260;
    window.rpgAnimar.sequencia(passos, teto);
  }

  function voltar() {
    const inicio = document.querySelector("#inicio");
    if (inicio) inicio.click();
  }

  function cartaoNivel(n) {
    const c = el("section", "rec-nivel");
    c.setAttribute("aria-label", "Subida de nível");
    c.append(el("strong", "rec-nivel-titulo", "Nível " + n.para + "!"));
    if (Array.isArray(n.destravou) && n.destravou.length) {
      const ul = el("ul", "rec-nivel-lista");
      n.destravou.forEach((d) => ul.append(el("li", null, d)));
      c.append(ul);
    }
    return c;
  }

  // Crítico do herói: selo curto no alto (não cobre narração nem controles) e o tom de crítico.
  function critico(detalhe) {
    if (window.rpgCelebrar) window.rpgCelebrar("Crítico!", detalhe || "", "critico");
    tom("critico");
  }

  // Subida de nível no meio da missão (prêmio do guardião): o momento próprio, com o que destravou.
  function nivel(n, nome) {
    if (window.rpgCelebrar) window.rpgCelebrar("Nível " + n.para + "!", (n.destravou || []).join(" · ") || ((nome || "Seu herói") + " subiu de nível"), "nivel");
    tom("nivel");
  }

  window.rpgRecompensa = { revelar, critico, nivel, contar };
})();
