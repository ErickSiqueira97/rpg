// Casa do Herói (cartão 120): a tela. O servidor é o juiz de tudo (custo, saldo, vagas, visita); aqui só se
// desenha o que ele manda e se pede a melhoria com o degrau que a tela mostrava (contra o clique duplo).
// Usa api(), say() e rpgConfirmar() do jogo. Carregada sob demanda por casa-entrada.js.
(function () {
  if (!document.querySelector('link[href^="/static/casa.css"]')) {
    document.head.append(Object.assign(document.createElement("link"), { rel: "stylesheet", href: "/static/casa.css?v=1" }));
  }
  let dialogo = null;
  let atual = { id: "", dados: null, visita: false };

  const fmt = (n) => Number(n || 0).toLocaleString("pt-BR");
  const runas = (n) => fmt(n) + (Number(n) === 1 ? " Runa" : " Runas");

  function el(tag, props, filhos) {
    const n = document.createElement(tag);
    Object.assign(n, props || {});
    (filhos || []).forEach((f) => f !== null && f !== undefined && f !== false && n.append(f));
    return n;
  }

  function botao(texto, classe, aoClicar, extra) {
    const b = el("button", { type: "button", className: classe, textContent: texto, ...(extra || {}) });
    b.addEventListener("click", async () => {
      if (b.disabled) return;
      b.disabled = true;
      try { await aoClicar(); } catch (e) { say(e.message); } finally { if (b.isConnected) b.disabled = false; }
    });
    return b;
  }

  function montar() {
    dialogo = el("dialog", { id: "casa-dialog", className: "gravura perfil casa" });
    dialogo.setAttribute("aria-labelledby", "casa-titulo");
    dialogo.addEventListener("click", (e) => { if (e.target === dialogo) dialogo.close(); });
    document.body.append(dialogo);
  }

  function cabecalho(d) {
    const fechar = el("button", { type: "button", className: "fechar-x casa-fechar" });
    fechar.setAttribute("aria-label", "Fechar a casa");
    fechar.append(el("span", { textContent: "×" }));
    fechar.addEventListener("click", () => dialogo.close());
    const sobre = atual.visita ? "Visitando a casa de " + d.heroi : d.heroi + ", no Porto de Véspera";
    return el("header", { className: "casa-cabecalho" }, [
      el("div", {}, [
        el("p", { className: "casa-sobre" + (atual.visita ? " casa-visitando" : ""), textContent: sobre }),
        el("h2", { id: "casa-titulo", textContent: d.camada.nome }),
        el("p", { className: "casa-fachada", textContent: d.camada.descricao }),
      ]),
      fechar,
    ]);
  }

  // As 4 camadas são uma sequência de verdade: ouro até a camada alcançada, filete neutro no resto.
  function trilha(d) {
    const nomes = ["Barraco", "Casa de Pedra", "Salão do Herói", "Mansão de Herói"];
    const ol = el("ol", { className: "casa-trilha" });
    ol.setAttribute("aria-label", "Camadas da casa");
    nomes.forEach((nome, i) => {
      const li = el("li", { className: i <= d.camada.indice ? "casa-degrau casa-degrau-feito" : "casa-degrau" },
        [el("span", { className: "casa-degrau-nome", textContent: nome })]);
      if (i === d.camada.indice) li.setAttribute("aria-current", "step");
      ol.append(li);
    });
    return ol;
  }

  async function melhorar(corpo, titulo, custo) {
    const d = atual.dados;
    const ok = await rpgConfirmar({
      titulo,
      texto: "Custa " + runas(custo) + ". Saldo de " + runas(d.runas) + "; ficam " + runas(d.runas - custo) + ".",
      confirmar: "Pagar " + runas(custo),
    });
    if (!ok) return;
    const r = await api("/api/casa/" + atual.id + "/melhorar", { method: "POST", body: JSON.stringify(corpo) });
    desenhar(r.casa);
    if (window.atualizarSaguao) window.atualizarSaguao();
  }

  function blocoMelhoria(d) {
    const prox = d.proximaCamada;
    if (!prox) return el("p", { className: "casa-completa", textContent: "A casa chegou à última camada." });
    const falta = prox.custo - d.runas;
    const acao = falta > 0
      ? el("button", { type: "button", className: "botao-selo", disabled: true,
        textContent: (falta === 1 ? "Falta " : "Faltam ") + runas(falta) })
      : botao("Subir para " + prox.nome, "botao-selo",
        () => melhorar({ alvo: "camada", de: d.camada.indice }, "Subir para " + prox.nome, prox.custo));
    const vagas = prox.vagas > d.camada.vagas ? " Abre mais um lugar no Jardim." : "";
    return el("section", { className: "casa-melhoria" }, [
      el("p", { className: "casa-melhoria-texto" }, [
        el("strong", { textContent: prox.nome }), " por " + runas(prox.custo) + ". " + prox.descricao + vagas]),
      el("p", { className: "casa-saldo", textContent: "Saldo: " + runas(d.runas) }),
      acao,
    ]);
  }

  function niveis(c) {
    const s = el("span", { className: "casa-niveis" });
    s.setAttribute("aria-label", "Nível " + c.nivel + " de " + c.nivelMax);
    for (let i = 1; i <= c.nivelMax; i++) s.append(el("span", { className: i <= c.nivel ? "casa-nivel casa-nivel-feito" : "casa-nivel" }));
    return s;
  }

  function acaoComodo(c, d) {
    if (atual.visita || !c.liberado || c.proximoCusto === null) return null;
    const verbo = c.nivel ? "Melhorar" : "Montar";
    if (c.proximoCusto > d.runas) {
      const falta = c.proximoCusto - d.runas;
      return el("button", { type: "button", className: "botao-contorno", disabled: true,
        textContent: (falta === 1 ? "Falta " : "Faltam ") + runas(falta) });
    }
    return botao(verbo + " por " + runas(c.proximoCusto), "botao-contorno",
      () => melhorar({ alvo: "comodo", comodo: c.id, de: c.nivel }, verbo + " " + c.nome, c.proximoCusto));
  }

  function lista(itens, vazio) {
    if (!itens.length) return el("p", { className: "casa-vazio", textContent: vazio });
    return el("ul", { className: "casa-itens" }, itens.map((t) => el("li", { textContent: t })));
  }

  function conteudoTrofeus(t) {
    const b = t.bestiario;
    const linhas = [];
    if (b.paginas) linhas.push(b.paginas === 1 ? "1 página do Bestiário" : b.paginas + " páginas do Bestiário");
    if (b.estudadas) linhas.push(b.estudadas === 1 ? "1 criatura estudada" : b.estudadas + " criaturas estudadas");
    b.mundos.forEach((m) => linhas.push("Todas as criaturas de " + m + " vencidas"));
    b.titulos.forEach((titulo) => linhas.push("Título: " + titulo));
    t.torre.forEach((x) => {
      const andar = x.melhorAndar ? "andar " + x.melhorAndar : "";
      const marcos = x.marcos.length ? (x.marcos.length === 1 ? "1 marco guardado" : x.marcos.length + " marcos guardados") : "";
      linhas.push("Torre, " + x.temporada + ": " + [andar, marcos].filter(Boolean).join(", "));
    });
    return lista(linhas, "A prateleira espera a primeira conquista.");
  }

  function conteudoJardim(d) {
    const j = d.jardim;
    const moram = j.bestas.map((b) => el("li", {}, [
      el("span", { textContent: b.nome + (b.rank ? " (rank " + b.rank + ")" : "") }),
      atual.visita ? null : botao("Soltar", "botao-contorno",
        async () => desenhar(await api("/api/casa/" + atual.id + "/jardim",
          { method: "POST", body: JSON.stringify({ acao: "soltar", besta: b.id }) }))),
    ]));
    const filhos = [el("p", { className: "casa-vagas", textContent: j.vagas
      ? j.bestas.length + " de " + j.vagas + (j.vagas === 1 ? " lugar ocupado" : " lugares ocupados")
      : "Ainda sem lugar para bestas: a Casa de Pedra abre o primeiro." })];
    if (moram.length) filhos.push(el("ul", { className: "casa-itens casa-bestas" }, moram));
    if (!atual.visita && j.vagas > j.bestas.length && (d.adestradas || []).length) {
      filhos.push(el("p", { className: "casa-vazio", textContent: "Podem morar aqui:" }));
      filhos.push(el("ul", { className: "casa-itens casa-bestas" }, d.adestradas.map((b) => el("li", {}, [
        el("span", { textContent: b.nome + (b.rank ? " (rank " + b.rank + ")" : "") }),
        botao("Trazer", "botao-contorno", async () => desenhar(await api("/api/casa/" + atual.id + "/jardim",
          { method: "POST", body: JSON.stringify({ besta: b.id }) }))),
      ]))));
    } else if (!atual.visita && j.vagas > j.bestas.length) {
      filhos.push(el("p", { className: "casa-vazio", textContent: "Estude uma criatura no Bestiário para trazê-la." }));
    }
    return filhos;
  }

  function conteudo(c, d) {
    if (c.id === "jardim") return conteudoJardim(d);
    if (!c.nivel) return [];
    if (c.id === "trofeus" && d.trofeus) return [conteudoTrofeus(d.trofeus)];
    if (c.id === "galeria" && d.galeria) {
      return [el("p", { className: "casa-quadro", textContent: d.galeria.titulo ? "No quadro: " + d.galeria.titulo
        : (atual.visita ? "O quadro ainda está sem título." : "O quadro espera um título do seu perfil.") })];
    }
    if (c.id === "estandarte" && d.estandarte) return [el("p", { className: "casa-quadro", textContent: "O pano da " + d.estandarte + " na entrada." })];
    if (c.id === "oficina" && d.oficina) return [lista(d.oficina, "Nenhuma arma rara para expor ainda.")];
    return [];
  }

  // O Jardim abriga bestas desde a 1ª vaga (Casa de Pedra); só cuidar dos canteiros espera o Salão.
  function descricao(c, jardimAberto) {
    if (c.liberado) return c.descricao;
    if (jardimAberto) return c.descricao + " Cuidar dos canteiros abre quando a casa vira " + c.abreEm + ".";
    return c.descricao + " Abre quando a casa vira " + c.abreEm + ".";
  }

  function comodo(c, d) {
    if (atual.visita && !c.nivel && c.id !== "jardim") return null;
    const trancado = !c.liberado;
    const jardimAberto = c.id === "jardim" && d.jardim.vagas > 0;
    return el("li", { className: "casa-comodo" + (trancado && !jardimAberto ? " casa-comodo-trancado" : "") }, [
      el("div", { className: "casa-comodo-topo" }, [el("h3", { textContent: c.nome }), niveis(c)]),
      el("p", { className: "casa-comodo-desc", textContent: descricao(c, jardimAberto) }),
      ...conteudo(c, d),
      acaoComodo(c, d),
    ]);
  }

  function visitaControle(d) {
    const caixa = el("input", { type: "checkbox", id: "casa-visita", checked: Boolean(d.visitaAberta) });
    caixa.addEventListener("change", async () => {
      caixa.disabled = true;
      try {
        desenhar(await api("/api/casa/" + atual.id + "/visita", { method: "POST", body: JSON.stringify({ aberta: caixa.checked }) }));
      } catch (e) { caixa.checked = !caixa.checked; say(e.message); } finally { caixa.disabled = false; }
    });
    return el("p", { className: "casa-visita" }, [caixa, el("label", { htmlFor: "casa-visita",
      textContent: "Aberta para visitas: quem abrir o perfil do herói vê a casa, sem saldo, mochila nem ficha." })]);
  }

  function desenhar(d) {
    atual.dados = d;
    const pos = dialogo.scrollTop;
    if (!atual.visita && !d.temCasa) {
      dialogo.replaceChildren(cabecalho({ heroi: d.heroi, camada: { nome: "Barraco trancado", descricao: d.condicao } }));
      return;
    }
    const comodos = el("ul", { className: "casa-comodos" }, d.comodos.map((c) => comodo(c, d)));
    const partes = [cabecalho(d), trilha(d), atual.visita ? null : blocoMelhoria(d), comodos,
      atual.visita ? null : visitaControle(d)];
    dialogo.replaceChildren(...partes.filter(Boolean));
    dialogo.scrollTop = pos;
  }

  async function abrirCom(id, visita) {
    if (!dialogo) montar();
    atual = { id, dados: null, visita };
    const d = await api(visita ? "/api/casa/visita/" + encodeURIComponent(id) : "/api/casa/" + encodeURIComponent(id));
    desenhar(d);
    dialogo.scrollTop = 0;
    if (!dialogo.open) dialogo.showModal();
  }

  // Perfil público do herói (perfis.js): a porta só aparece se o dono abriu a casa para visitas.
  async function porta(personagemId, depoisDe) {
    const antiga = document.querySelector("#pp-casa");
    if (antiga) antiga.remove();
    let d;
    try { d = await api("/api/casa/visita/" + encodeURIComponent(personagemId)); } catch (_e) { return; }
    if (!d || !d.visita || !depoisDe) return;
    const b = botao("Visitar " + d.camada.nome, "botao-contorno", () => abrirCom(personagemId, true));
    depoisDe.after(el("p", { id: "pp-casa" }, [b]));
  }

  window.rpgCasa = {
    abrir: (id) => (id ? abrirCom(id, false) : Promise.resolve()),
    visitar: (id) => abrirCom(id, true),
    porta,
  };
})();
