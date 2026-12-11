// Bestiário (Fase C1): aba do Perfil com as criaturas do Multiverso. O servidor decide o que o jogador já
// encontrou (GET /api/bestiario); a criatura ainda não encontrada chega como { encontrada: false } e aparece
// como "?", sem nome, número nem mundo. Usa api() e say() do app.js.
(function () {
  const $ = (sel) => document.querySelector(sel);

  function el(tag, props, filhos) {
    const n = document.createElement(tag);
    Object.assign(n, props || {});
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  }

  // Linha curta do cartão: o que o diferencia na grade (mundo e rank ou nível). Os números ficam só na ficha.
  function linhaCartao(c) {
    return [c.mundo, c.rank ? "rank " + c.rank : c.nivel ? "nível " + c.nivel : ""].filter(Boolean).join(" · ");
  }

  const NOME_TIPO = { aberracao: "aberração", besta: "besta", celestial: "celestial", constructo: "constructo",
    corruptor: "corruptor", dragao: "dragão", elemental: "elemental", fada: "fada", gigante: "gigante",
    humanoide: "humanoide", limo: "limo", monstruosidade: "monstruosidade", morto_vivo: "morto-vivo", planta: "planta" };
  const SELO_ETAPA = ["Rastro", "Encontrada", "Vencida", "Estudada"];
  const lista = (v) => (v && v.length ? v.join(", ") : "nenhuma");

  // Bestiário 2: a ficha mostra só o que a etapa revelou (o servidor já manda só esses campos).
  function ficha(c) {
    const linhas = [
      ["Tipo", c.tipo ? NOME_TIPO[c.tipo] || c.tipo : null],
      ["PV", c.pv != null ? String(c.pv) : null],
      ["CA", c.ca != null ? String(c.ca) : null],
      ["Ataque", c.ataque ? c.ataque + " para acertar" : null],
      ["Dano", c.dano || null],
      ["Resistências", c.resistencias ? lista(c.resistencias) : null],
      ["Vulnerabilidades", c.vulnerabilidades ? lista(c.vulnerabilidades) : null],
      ["Imunidades", c.imunidades ? lista(c.imunidades) : null],
      ["Mundo", c.mundo],
      ["Onde aparece", c.onde || null],
      ["Nível sugerido", c.nivel ? String(c.nivel) : null],
      ["Vitórias", c.vitorias ? String(c.vitorias) : null],
    ].filter(([, valor]) => valor != null);
    const dl = el("dl", { className: "bestiario-numeros" });
    linhas.forEach(([rotulo, valor]) => dl.append(el("div", {}, [el("dt", { textContent: rotulo }), el("dd", { textContent: valor })])));
    const etapa = Math.max(0, Number(c.etapa) || 0);
    const topo = el("header", { className: "bestiario-ficha-topo" }, [
      el("h4", { id: "bestiario-ficha-titulo", textContent: c.nome }),
      el("span", { className: "bestiario-selo" + (etapa >= 2 ? " vencida" : ""), textContent: SELO_ETAPA[etapa] }),
    ]);
    const falta = etapa === 1 ? "Vença a criatura para ver os números." : etapa === 2 ? "Vença 3 vezes ou leia com o Olho de Mestre para estudá-la." : "";
    return el("article", { className: "bestiario-ficha" }, [
      topo,
      c.lore ? el("p", { className: "bestiario-lore", textContent: c.lore }) : null,
      dl,
      c.pergunta ? el("p", { className: "bestiario-pergunta", textContent: c.pergunta }) : null,
      c.nota ? el("p", { className: "muted", textContent: c.nota }) : null,
      falta ? el("p", { className: "muted", textContent: falta }) : null,
    ]);
  }

  // UX5-04 (L2): a ficha abre na folha de baixo (celular) ou no painel do meio (computador), não empilhada.
  function mostrarFicha(c) {
    if (window.rpgFolha) {
      const f = ficha(c);
      const topo = f.querySelector(".bestiario-ficha-topo h4");
      if (topo) topo.remove();
      rpgFolha.abrir({ titulo: c.nome, subtitulo: linhaCartao(c), corpo: [f], classe: "folha-bestiario" });
    }
  }

  // Grade densa: só a silhueta (sigilo) e o nome curto; a criatura ainda não encontrada é só a silhueta.
  function cartao(c) {
    if (!c.encontrada) {
      const oculta = el("div", { className: "bestiario-carta oculta", role: "img" }, [
        el("span", { className: "bestiario-sigilo", ariaHidden: "true" }),
      ]);
      oculta.setAttribute("aria-label", "Ainda não encontrada");
      return el("li", {}, [oculta]);
    }
    const botao = el("button", { type: "button", className: "bestiario-carta" + (c.derrotada ? " vencida" : "") }, [
      el("span", { className: "bestiario-sigilo", textContent: c.nome.replace(/^(o|a)\s+/i, "").charAt(0).toUpperCase(), ariaHidden: "true" }),
      el("span", { className: "bestiario-nome", textContent: c.nome }),
    ]);
    botao.setAttribute("aria-haspopup", "dialog");
    botao.addEventListener("click", () => mostrarFicha(c));
    return el("li", {}, [botao]);
  }

  // As seções (Guilda, Sagas, Grupo...) viram abas com o contador "achadas/total".
  let grupoAtivo = null;
  async function carregar() {
    const painel = $("#perfil-bestiario");
    if (!painel) return;
    try {
      const b = await api("/api/bestiario");
      $("#bestiario-conta").textContent = b.encontradas + " de " + b.total + " encontradas";
      if (!b.grupos.some((g) => g.id === grupoAtivo || g.rotulo === grupoAtivo)) grupoAtivo = (b.grupos[0] || {}).rotulo || null;
      const abas = el("div", { className: "segmentado bestiario-abas", role: "tablist" });
      abas.setAttribute("aria-label", "Seções do Bestiário");
      const paineis = [];
      b.grupos.forEach((g, n) => {
        const achadas = g.itens.filter((c) => c.encontrada).length;
        const idPainel = "bestiario-grupo-" + n;
        const aba = el("button", { type: "button", role: "tab", id: idPainel + "-aba" }, [
          document.createTextNode(g.rotulo + " "), el("small", { className: "segmentado-conta", textContent: achadas + "/" + g.itens.length })]);
        aba.setAttribute("aria-controls", idPainel);
        const ativo = g.rotulo === grupoAtivo;
        aba.setAttribute("aria-selected", ativo ? "true" : "false");
        aba.tabIndex = ativo ? 0 : -1;
        const sec = el("section", { className: "bestiario-grupo", id: idPainel, role: "tabpanel" }, [
          el("ul", { className: "bestiario-grade" }, g.itens.map(cartao)),
        ]);
        sec.setAttribute("aria-labelledby", aba.id);
        sec.hidden = !ativo;
        aba.addEventListener("click", () => {
          grupoAtivo = g.rotulo;
          abas.querySelectorAll("[role=tab]").forEach((t) => { const sim = t === aba; t.setAttribute("aria-selected", sim ? "true" : "false"); t.tabIndex = sim ? 0 : -1; });
          paineis.forEach((p) => { p.hidden = p !== sec; });
        });
        abas.append(aba);
        paineis.push(sec);
      });
      $("#bestiario-grupos").replaceChildren(abas, ...paineis);
      const alvo = $("#bestiario-ficha");
      alvo.replaceChildren();
      alvo.hidden = true;
    } catch (erro) {
      say(erro.message);
    }
  }

  window.rpgBestiario = { carregar };
})();
