// Loja em Runas (janela Loja, abas Equipamentos, Poções, Pergaminhos e Serviços).
//
// Só desenha. A vitrine vem do servidor já com a aba, o gênero, a ficha de cada item e, para o
// personagem escolhido, se a classe usa e a comparação com o que está vestido (a mesma conta do
// inventário). Comprar chama a rota da cidade, que confere preço e saldo; o navegador não decide nada.
// Ícones, ficha e comparação são os do inventário (rpgInventario.pecas): nada desenhado duas vezes.
(function () {
  const ORDENS = [
    { id: "preco", nome: "Menor preço" },
    { id: "preco_desc", nome: "Maior preço" },
    { id: "raridade", nome: "Raridade" },
    { id: "nome", nome: "Nome" },
  ];
  const estados = new WeakMap();

  function estadoDe(host) {
    if (!estados.has(host)) estados.set(host, { genero: "", conjunto: "", minhaClasse: true, busca: "", ordem: "preco", sel: "", ajuda: false });
    return estados.get(host);
  }

  function ofertasDa(vitrine) {
    const todas = [];
    (vitrine.secoes || []).forEach((s) => s.ofertas.forEach((o) => todas.push(o)));
    return todas;
  }

  function filtrar(ofertas, aba, estado) {
    const termo = estado.busca.trim().toLocaleLowerCase("pt-BR");
    let lista = ofertas.filter((o) => o.aba === aba);
    if (aba === "equipamentos") {
      if (estado.minhaClasse) lista = lista.filter((o) => o.permitido !== false);
      if (estado.conjunto) lista = lista.filter((o) => (o.conjunto || "") === estado.conjunto);
    }
    const semGenero = lista;
    if (aba === "equipamentos" && estado.genero) lista = lista.filter((o) => o.genero === estado.genero);
    if (termo) lista = lista.filter((o) => o.nome.toLocaleLowerCase("pt-BR").includes(termo));
    const ordemRar = (o) => (o.ficha && o.ficha.ordemRaridade) || 0;
    const rotulo = window.rpgInventario.pecas.rotulo;
    const porNome = (a, b) => rotulo(a.nome).localeCompare(rotulo(b.nome), "pt-BR");
    const ordenar = {
      preco: (a, b) => a.preco - b.preco || porNome(a, b),
      preco_desc: (a, b) => b.preco - a.preco || porNome(a, b),
      raridade: (a, b) => ordemRar(b) - ordemRar(a) || a.preco - b.preco,
      nome: porNome,
    }[estado.ordem];
    return { lista: lista.slice().sort(ordenar), semGenero };
  }

  // ------------------------------------------------------------------ saldo e "como ganhar"
  function moeda(P, dados, estado, redesenhar) {
    const caixa = P.html("div", "loja-runas-topo");
    const saldo = P.botao("", "loja-moeda", () => { estado.ajuda = !estado.ajuda; redesenhar(); });
    saldo.setAttribute("aria-expanded", estado.ajuda ? "true" : "false");
    saldo.setAttribute("aria-label", dados.runas + " Runas. Como ganhar Runas");
    const brilho = P.html("span", "loja-moeda-icone");
    const moedaRuna = document.createElement("img");
    moedaRuna.src = "/static/art/moeda-runa.svg";
    moedaRuna.alt = "";
    moedaRuna.width = 28;
    moedaRuna.height = 28;
    brilho.append(moedaRuna);
    saldo.append(brilho, P.html("strong", null, String(dados.runas)), P.html("span", null, " Runas"));
    if (estado.ultimoSaldo != null && estado.ultimoSaldo !== dados.runas) saldo.classList.add("loja-moeda-mudou");
    estado.ultimoSaldo = dados.runas;
    caixa.append(saldo);
    if (dados.personagem) caixa.append(P.html("p", "loja-para", "Comprando para " + dados.personagem));
    if (estado.ajuda) {
      const r = (dados.vitrine.recompensas || {});
      const ajuda = P.html("div", "loja-ajuda");
      ajuda.append(P.html("p", "inv-bloco-titulo", "Como ganhar Runas"));
      const ul = P.html("ul", "inv-lista");
      ul.append(
        P.html("li", null, "Concluindo missões: +" + ((r.missao || {}).runas || 0) + " Runas por missão."),
        P.html("li", null, "Concluindo atos de saga: +" + ((r.saga || {}).runas || 0) + " Runas por ato."),
        P.html("li", null, "As Runas são de cada personagem e só se ganham jogando: não se compram com Diamantes."),
      );
      const diamantes = P.html("ul", "inv-lista");
      diamantes.append(
        P.html("li", null, "Diamantes também vêm jogando: +" + ((r.missao || {}).diamantes || 0) + " por missão e +"
          + ((r.saga || {}).diamantes || 0) + " por ato de saga, para a conta toda."),
        P.html("li", null, "Diamantes só compram visuais (aba Dados): nenhum número do jogo."),
      );
      ajuda.append(ul, P.html("p", "inv-bloco-titulo", "E os Diamantes?"), diamantes);
      if (dados.aoIrMissao) ajuda.append(P.botao("Escolher uma missão", "botao-secundario", dados.aoIrMissao));
      caixa.append(ajuda);
    }
    return caixa;
  }

  // ------------------------------------------------------------------ filtros
  function filtros(P, dados, estado, aba, base, redesenhar) {
    const barra = P.html("div", "loja-filtros-runas");
    const busca = P.html("input", "inv-busca");
    busca.type = "search";
    busca.placeholder = "Buscar pelo nome";
    busca.setAttribute("aria-label", "Buscar item pelo nome");
    busca.value = estado.busca;
    busca.addEventListener("input", () => { estado.busca = busca.value; redesenhar("grade"); });
    const ordem = P.html("select", "inv-ordem");
    ordem.setAttribute("aria-label", "Ordenar");
    ORDENS.forEach((o) => {
      const opt = P.html("option", null, o.nome);
      opt.value = o.id;
      opt.selected = o.id === estado.ordem;
      ordem.append(opt);
    });
    ordem.addEventListener("change", () => { estado.ordem = ordem.value; redesenhar("grade"); });
    const linha = P.html("div", "loja-linha");
    linha.append(busca, ordem);
    barra.append(linha);
    if (aba !== "equipamentos") return barra;

    const extras = P.html("div", "loja-linha");
    const conjunto = P.html("select", "loja-conjunto");
    conjunto.setAttribute("aria-label", "Filtrar por conjunto");
    [{ id: "", nome: "Qualquer conjunto" }].concat((dados.vitrine.conjuntos || []).map((c) => ({ id: c.id, nome: "Conjunto " + c.nome })))
      .forEach((c) => {
        const opt = P.html("option", null, c.nome);
        opt.value = c.id;
        opt.selected = c.id === estado.conjunto;
        conjunto.append(opt);
      });
    conjunto.addEventListener("change", () => { estado.conjunto = conjunto.value; estado.genero = ""; redesenhar(); });
    const rotulo = P.html("label", "loja-minha-classe");
    const marca = P.html("input");
    marca.type = "checkbox";
    marca.checked = estado.minhaClasse;
    marca.addEventListener("change", () => { estado.minhaClasse = marca.checked; redesenhar(); });
    rotulo.append(marca, document.createTextNode(" Só o que minha classe usa"));
    extras.append(conjunto, rotulo);
    barra.append(extras);

    // Gêneros: só os que têm algo com os filtros atuais (contagem ao lado).
    const generos = P.html("div", "inv-filtros");
    generos.setAttribute("role", "group");
    generos.setAttribute("aria-label", "Tipo de equipamento");
    [{ id: "", nome: "Todos" }].concat(dados.vitrine.generos || []).forEach((g) => {
      const qtd = base.filter((o) => !g.id || o.genero === g.id).length;
      if (g.id && !qtd) return;
      const b = P.botao(g.nome + " " + qtd, "inv-filtro", () => { estado.genero = g.id; redesenhar(); });
      b.setAttribute("aria-pressed", estado.genero === g.id ? "true" : "false");
      generos.append(b);
    });
    barra.append(generos);
    return barra;
  }

  // ------------------------------------------------------------------ grade e detalhe
  function grade(P, lista, estado, aoEscolher) {
    if (!lista.length) return P.html("p", "inv-dica", "Nada à venda com esses filtros.");
    const ul = P.html("ul", "inv-grade loja-grade-runas");
    lista.forEach((o) => {
      const li = P.html("li");
      const b = P.botao("", "inv-celula loja-celula", () => aoEscolher(estado.sel === o.id ? "" : o.id));
      const item = o.ficha || { categoria: "servico" };
      b.dataset.raridade = o.raridade || "comum";
      b.setAttribute("aria-pressed", estado.sel === o.id ? "true" : "false");
      b.setAttribute("aria-label", P.rotulo(o.nome) + ", " + o.preco + " Runas" + (o.permitido === false ? ", sua classe não usa" : ""));
      const moldura = P.medalha(item, o.raridade);
      if (o.permitido === false) moldura.append(P.seloEstado("nao"));
      else if (o.comparacao && P.saldoDaTroca(o) > 0) moldura.append(P.seloEstado("melhor"));
      b.append(moldura, P.html("span", "inv-celula-nome", P.rotulo(o.nome)), P.html("span", "loja-preco", o.preco + " Runas"));
      li.append(b);
      ul.append(li);
    });
    return ul;
  }

  function detalhe(P, dados, oferta, estado, fechar) {
    const painel = P.html("section", "inv-detalhes loja-detalhe");
    painel.setAttribute("aria-label", "Detalhes da oferta");
    if (!oferta) {
      painel.dataset.vazio = "true";
      painel.append(P.html("p", "inv-dica", "Toque num item para ver detalhes, comparar com o que você usa e comprar."));
      return painel;
    }
    const fecharB = P.botao("Fechar", "inv-fechar", fechar);
    fecharB.setAttribute("aria-label", "Fechar detalhes");
    const item = Object.assign({ nome: oferta.nome, raridade: oferta.raridade, raridadeNome: oferta.raridadeNome, descricao: oferta.descricao },
      oferta.ficha || { categoria: "servico" });
    const topo = P.html("div", "inv-det-topo");
    const moldura = P.medalha(item, oferta.raridade);
    const textos = P.html("div", "inv-det-textos");
    textos.append(P.html("p", "inv-det-nome", P.rotulo(oferta.nome)));
    if (oferta.raridadeNome) textos.append(P.seloRaridade(item, item.slotNome || item.categoriaNome));
    topo.append(moldura, textos);
    const corpo = P.html("div", "inv-det-corpo");
    corpo.append(topo);
    if (oferta.ficha) corpo.append(...P.corpoItem(item, []));
    else if (oferta.descricao) corpo.append(P.html("p", "inv-det-descricao", oferta.descricao));
    if (oferta.comparacao) {
      const comp = P.comparacao({ comparacao: oferta.comparacao, slotNome: item.slotNome }, null, item);
      if (comp) corpo.append(comp);
    }
    if (oferta.permitido === false && oferta.motivo) corpo.append(P.html("p", "inv-aviso", oferta.motivo));

    const acoes = P.html("div", "inv-det-acoes");
    const falta = oferta.preco - dados.runas;
    const jaTem = oferta.servicoId === "casa" && dados.casa;
    const comprar = P.botao(jaTem ? "Já é sua" : falta > 0 ? "Faltam " + falta + " Runas" : "Comprar por " + oferta.preco + " Runas", "botao-selo",
      () => dados.aoComprar(oferta));
    comprar.disabled = jaTem || falta > 0;
    acoes.append(comprar);
    painel.append(fecharB, corpo, acoes);
    painel.classList.add("inv-surge");
    return painel;
  }

  // ------------------------------------------------------------------ componente
  // dados: { vitrine, runas, casa, personagem, aba, aoComprar(oferta), aoIrMissao() }
  function renderizar(host, dados) {
    if (!host || !window.rpgInventario) return;
    const P = window.rpgInventario.pecas;
    P.garantirIcones();
    const estado = estadoDe(host);
    if (estado.aba !== dados.aba) {
      estado.aba = dados.aba;
      estado.sel = "";
      estado.genero = "";
      estado.busca = "";
    }
    if (!dados.vitrine) {
      const dica = P.html("p", "inv-dica", dados.aviso || "Escolha um personagem para comprar com Runas.");
      // Carregando: esqueleto com o formato da grade, para a tela não pular quando os itens chegam.
      if (dados.aviso && /^Carregando/.test(dados.aviso)) {
        const esqueleto = P.html("div", "loja-esqueleto");
        esqueleto.setAttribute("aria-hidden", "true");
        for (let i = 0; i < 8; i += 1) esqueleto.append(P.html("span", "esqueleto-celula"));
        host.replaceChildren(dica, esqueleto);
      } else {
        host.replaceChildren(dica);
      }
      return;
    }
    const ofertas = ofertasDa(dados.vitrine);
    const { lista, semGenero } = filtrar(ofertas, dados.aba, estado);
    if (estado.sel && !ofertas.some((o) => o.id === estado.sel)) estado.sel = "";

    let gradeAtual;
    const redesenhar = (parte) => {
      if (parte === "grade") {
        const nova = grade(P, filtrar(ofertas, dados.aba, estado).lista, estado, escolher);
        gradeAtual.replaceWith(nova);
        gradeAtual = nova;
        return;
      }
      renderizar(host, dados);
    };
    const escolher = (id) => { estado.sel = id; renderizar(host, dados); };

    const lado = P.html("div", "loja-lista");
    gradeAtual = grade(P, lista, estado, escolher);
    lado.append(filtros(P, dados, estado, dados.aba, semGenero, redesenhar), gradeAtual);
    const arranjo = P.html("div", "loja-arranjo");
    const escolhida = ofertas.find((o) => o.id === estado.sel);
    arranjo.append(lado, detalhe(P, dados, escolhida, estado, () => escolher("")));
    host.classList.add("loja-runas");
    host.dataset.selecionado = escolhida ? "true" : "false";
    host.replaceChildren(moeda(P, dados, estado, redesenhar), arranjo);
  }

  window.rpgLoja = { renderizar };
})();
