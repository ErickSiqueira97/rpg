// Fase 2, Frente C: o momento de recompensa (itens 19 a 21). Carregado tarde (rpgCarregarTardio), nunca na
// primeira tela. Só anima números que vieram do servidor (world.recompensa, app/recompensa.py):
// - XP, Runas e Diamantes sobem do valor de antes até o final; Diamantes com a origem;
// - itens entram um a um, do comum ao lendário, com destaque crescente, nome, origem e o que muda na ficha;
// - subida de nível tem um cartão próprio com o que destravou; o eco da escolha fecha a tela.
// Com movimento reduzido, tudo aparece de uma vez, sem animação. Nenhum som bloqueia a leitura.
(function () {
  const CSS = "/static/recompensa.css?v=4";
  const reduzido = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function garantirCss() {
    if (document.querySelector('link[data-recompensa]')) return;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = CSS;
    link.dataset.recompensa = "true";
    document.head.append(link);
  }

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto != null) no.textContent = texto;
    return no;
  }

  // Conta de "antes" até "total" em ~1,2 s; o último quadro é sempre o número do servidor.
  function contar(no, antes, total, prefixo, sufixo) {
    const fim = Number(total) || 0;
    const ini = Math.min(Number(antes) || 0, fim);
    const escrever = (v) => { no.textContent = (prefixo || "") + v.toLocaleString("pt-BR") + (sufixo || ""); };
    if (reduzido() || fim === ini) { escrever(fim); return Promise.resolve(); }
    return new Promise((pronto) => {
      const inicio = performance.now();
      const passo = (agora) => {
        const t = Math.min(1, (agora - inicio) / 1200);
        escrever(Math.round(ini + (fim - ini) * (1 - Math.pow(1 - t, 3))));
        if (t < 1) requestAnimationFrame(passo); else pronto();
      };
      requestAnimationFrame(passo);
    });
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

  async function revelar(host, r) {
    if (!host || !r || host.dataset.revelado === "true") return;
    host.dataset.revelado = "true";
    garantirCss();
    host.replaceChildren();
    host.hidden = false;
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
    await Promise.all([
      contar(xp.valor, 0, (r.xp && r.xp.ganho) || 0, "+"),
      runas ? contar(runas.valor, 0, r.runas.ganho, "+") : null,
      dia ? contar(dia.valor, 0, r.diamantes.ganho, "+") : null,
    ]);
    if (Array.isArray(r.itens) && r.itens.length) {
      const lista = el("ul", "rec-itens");
      lista.setAttribute("aria-label", "Itens ganhos");
      host.append(lista);
      for (const item of r.itens) {
        await esperar(450);
        const cartao = cartaoItem(item);
        lista.append(cartao);
        tom(["epico", "lendario", "mitico"].includes(item.raridade) ? "raro" : "recompensa");
      }
    } else {
      tom("recompensa");
    }
    if (r.nivel) {
      await esperar(400);
      host.append(cartaoNivel(r.nivel));
      tom("nivel");
    }
    if (Array.isArray(r.eco) && r.eco.length) {
      const eco = el("div", "rec-eco");
      r.eco.forEach((linha) => eco.append(el("p", null, linha)));
      host.append(eco);
    }
    if (r.convite) {
      // Fase 2, item 26: o fim da Prova convida para a Guilda e leva aos contratos.
      const convite = el("section", "rec-convite");
      const ir = el("button", "botao-selo", "Ver os contratos da Guilda");
      ir.type = "button";
      ir.addEventListener("click", () => {
        const inicio = document.querySelector("#inicio");
        if (inicio) inicio.click();
        const aba = document.querySelector("#tela-tab-aventuras");
        if (aba) aba.click();
      });
      convite.append(el("h4", null, "Convite da Guilda"), el("p", null, r.convite), ir);
      host.append(convite);
    }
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
