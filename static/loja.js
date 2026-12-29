// Loja em Runas (janela Loja, abas Equipamentos, Poções, Pergaminhos e Serviços).
//
// Só desenha. A vitrine vem do servidor já com a aba, o gênero, a ficha de cada item e, para o
// personagem escolhido, se a classe usa e a comparação com o que está vestido (a mesma conta do
// inventário). Comprar chama a rota da cidade, que confere preço e saldo; o navegador não decide nada.
// Ícones, ficha e comparação são os do inventário (rpgInventario.pecas): nada desenhado duas vezes.
(function () {
  // Auditoria de UX (A11): "1 Runa", "2 Runas" (antes saía "1 Runas").
  function rotuloRunas(n) {
    return n + (Number(n) === 1 ? " Runa" : " Runas");
  }
  // Cartão 200 (R1): "Falta 1 Runa", "Faltam 2 Runas" (antes saía "Faltam 1 Runa").
  function faltamRunas(n) {
    return (Number(n) === 1 ? "falta " : "faltam ") + rotuloRunas(n);
  }
  const maiuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  const ORDENS = [
    { id: "preco", nome: "Menor preço" },
    { id: "preco_desc", nome: "Maior preço" },
    { id: "raridade", nome: "Raridade" },
    { id: "nome", nome: "Nome" },
  ];
  // Cartão 200 (R3): a grade mostra a lista inteira, sem botão de carregar mais (padrão anti-IA, §4). Com até POUCOS itens
  // na aba (R7: Serviços), a busca e a ordem saem e o cartão vira largo, com a descrição ao lado do nome.
  const POUCOS = 6;
  const PRIMEIROS = 24;
  const LOTE = 48;
  const estados = new WeakMap();

  function estadoDe(host) {
    if (!estados.has(host)) estados.set(host, { genero: "", conjunto: "", minhaClasse: true, busca: "", ordem: "preco", sel: "", ajuda: null });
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
    const totalDaAba = lista.length;
    if (aba === "equipamentos") {
      // Fase 1d: arma nova ("Novo") aparece mesmo fora da classe, marcada como "sua classe não usa".
      if (estado.minhaClasse) lista = lista.filter((o) => o.permitido !== false || o.novo);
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
    return { lista: lista.slice().sort(ordenar), semGenero, totalDaAba };
  }

  // ------------------------------------------------------------------ reputação e a explicação das moedas
  // UX5-02 (R9): "Como ganhar Runas" e "Diamantes só visuais" moram uma vez só, no "?" ao lado de cada
  // saldo, no cabeçalho da Loja (#loja-explica). Para quem é a compra o topo da tela já diz (foto + nome
  // do herói): o "Comprando para" daqui saiu por redundância (QA do Erick, 22/12).
  function topo(P, dados) {
    const caixa = P.html("div", "loja-runas-topo");
    // Fase 2, item 24: a Guilda lembra do herói (fama baixa o preço, infâmia sobe).
    const rep = dados.vitrine && dados.vitrine.reputacao;
    if (rep) caixa.append(P.html("p", "loja-reputacao", rep.texto));
    explicarMoedas(P, dados);
    caixa.hidden = !caixa.children.length; // sem reputação, a caixa vazia não abre vão sobre a busca
    return caixa;
  }

  function explicarMoedas(P, dados) {
    const lista = typeof document !== "undefined" && document.querySelector("#loja-explica-runas");
    if (!lista) return;
    const r = (dados.vitrine.recompensas || {});
    const pr = (r.porRank || {}).runasPorRank;
    const linhas = pr
      ? ["Concluindo missões: de +" + rotuloRunas(pr.E) + " (rank E) a +" + rotuloRunas(pr.S) + " (rank S). Quanto mais alto o rank da missão, mais Runas.",
        "Atos de saga e noites em grupo pagam 1,5 vez o valor do rank. Repetir a mesma missão paga menos."]
      : ["Concluindo missões: +" + rotuloRunas(((r.missao || {}).runas || 0)) + " por missão.",
        "Concluindo atos de saga: +" + rotuloRunas(((r.saga || {}).runas || 0)) + " por ato."];
    linhas.push("As Runas são de cada personagem e só se ganham jogando: não se compram com Diamantes.");
    lista.replaceChildren(...linhas.map((t) => P.html("li", null, t)));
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
    // Cartão 200 (R3): "minha classe" e o conjunto ficam à vista, numa segunda linha (antes atrás de "Mais filtros").
    extras.append(rotulo, conjunto);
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
  // Nome do conjunto pelo id (para o selo no cartão: peças de conjuntos têm nomes parecidos).
  function nomeDoConjunto(vitrine, oferta) {
    const ficha = oferta.ficha || {};
    if (ficha.conjuntoNome) return ficha.conjuntoNome;
    const c = (vitrine.conjuntos || []).find((x) => x.id === oferta.conjunto);
    return c ? c.nome : "";
  }

  function cartao(P, o, estado, aoEscolher, vitrine, largo) {
    const li = P.html("li");
    const b = P.botao("", "inv-celula loja-celula", () => aoEscolher(estado.sel === o.id ? "" : o.id));
    const item = o.ficha || { categoria: "servico" };
    b.dataset.raridade = o.raridade || "comum";
    b.dataset.oferta = o.id;
    b.setAttribute("aria-pressed", estado.sel === o.id ? "true" : "false");
    const conjunto = nomeDoConjunto(vitrine, o);
    b.setAttribute("aria-label", P.rotulo(o.nome) + (conjunto ? ", conjunto " + conjunto : "") + ", " + (o.raridadeNome || "Comum")
      + ", " + rotuloRunas(o.preco) + (o.permitido === false ? ", sua classe não usa" : ""));
    const moldura = P.medalha(item, o.raridade);
    if (o.permitido === false) moldura.append(P.seloEstado("nao"));
    else if (o.comparacao && P.saldoDaTroca(o) > 0) moldura.append(P.seloEstado("melhor"));
    b.append(moldura, P.html("span", "inv-celula-nome", P.rotulo(o.nome)));
    if (conjunto) b.append(P.html("span", "loja-selo-conjunto", conjunto));
    if (o.novo) b.append(P.html("span", "inv-novo", "Novo"));
    // 3c: o que muda em relação ao que está vestido (setas + palavra, não só cor).
    const resumo = P.resumoDaTroca ? P.resumoDaTroca(o.comparacao) : null;
    if (resumo && o.permitido !== false) {
      b.append(resumo);
      b.setAttribute("aria-label", b.getAttribute("aria-label") + ", " + resumo.dataset.falado);
    }
    const desc = o.descricao || item.descricao;
    if (largo && desc) b.append(P.html("span", "loja-celula-desc", desc));
    b.append(P.html("span", "loja-preco", rotuloRunas(o.preco)));
    li.append(b);
    return li;
  }

  // Grade (lista inteira) + contagem. Auditoria de UX (A11): plural de verdade e sem o "Mostrando 1 de 1 itens".
  // Cartão 200 (R4): uma frase só. Sem filtro, "271 itens à venda."; só com o "minha classe" (ligado por padrão),
  // "214 de 271 itens servem para a sua classe."; com filtro do jogador, "12 de 271 itens com esses filtros.".
  function resultados(P, lista, totalDaAba, estado, aoEscolher, vitrine) {
    const caixa = P.html("div", "loja-resultados");
    const contagem = P.html("p", "loja-contagem");
    contagem.setAttribute("aria-live", "polite");
    const itens = (n) => n + (n === 1 ? " item" : " itens");
    if (!lista.length) {
      contagem.textContent = "Nenhum item com esses filtros.";
      caixa.append(contagem, P.html("p", "inv-dica", "A aba tem " + itens(totalDaAba) + ": limpe a busca ou troque os filtros."));
      return caixa;
    }
    const doJogador = Boolean(estado.busca.trim() || estado.genero || estado.conjunto);
    const n = lista.length;
    contagem.textContent = n === totalDaAba ? itens(n) + " à venda."
      : n + " de " + itens(totalDaAba) + (doJogador ? " com esses filtros." : (n === 1 ? " serve" : " servem") + " para a sua classe.");
    const largo = totalDaAba <= POUCOS;
    const ul = P.html("ul", "inv-grade loja-grade-runas" + (largo ? " loja-grade-larga" : ""));
    const desenhar = (de, ate) => { for (let i = de; i < ate; i += 1) ul.append(cartao(P, lista[i], estado, aoEscolher, vitrine, largo)); };
    caixa.append(contagem, ul);
    // Cartão 200 (R3): a lista é inteira, mas no navegador os primeiros cartões saem na hora e o resto vem nos
    // quadros seguintes (sem botão); uma grade substituída (nova busca, outro filtro) para de crescer.
    if (typeof requestAnimationFrame !== "function") { desenhar(0, lista.length); return caixa; }
    let feitos = Math.min(PRIMEIROS, lista.length);
    desenhar(0, feitos);
    const crescer = () => {
      if (feitos >= lista.length || !ul.isConnected) return;
      const ate = Math.min(feitos + LOTE, lista.length);
      desenhar(feitos, ate);
      feitos = ate;
      requestAnimationFrame(crescer);
    };
    requestAnimationFrame(crescer);
    return caixa;
  }

  function detalhe(P, dados, oferta, estado, fechar) {
    const painel = P.html("section", "inv-detalhes loja-detalhe");
    painel.setAttribute("aria-label", "Detalhes da oferta");
    if (!oferta) {
      painel.dataset.vazio = "true";
      painel.append(P.html("p", "inv-dica", "Toque num item para ver detalhes, comparar com o que você usa e comprar."));
      return painel;
    }
    const item = Object.assign({ nome: oferta.nome, raridade: oferta.raridade, raridadeNome: oferta.raridadeNome, descricao: oferta.descricao },
      oferta.ficha || { categoria: "servico" });
    // 1a: cabeçalho em duas colunas. O botão tem a coluna dele e nunca passa por cima do título.
    const cabecalho = P.html("div", "det-cabecalho");
    const topo = P.html("div", "inv-det-topo");
    const moldura = P.medalha(item, oferta.raridade);
    const textos = P.html("div", "inv-det-textos");
    textos.append(P.html("h3", "inv-det-nome", P.rotulo(oferta.nome)));
    if (oferta.raridadeNome) textos.append(P.seloRaridade(item, item.slotNome || item.categoriaNome));
    topo.append(moldura, textos);
    cabecalho.append(topo, P.botaoFecharDetalhe(fechar));
    const corpo = P.html("div", "inv-det-corpo");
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
    const nome = P.rotulo(oferta.nome);
    // Um CTA só (UX5-01): com saldo, "Comprar por N Runas"; sem saldo, desligado e dizendo quanto falta.
    const comprar = P.botao(jaTem ? "Já é sua" : falta > 0 ? maiuscula(faltamRunas(falta)) : "Comprar por " + rotuloRunas(oferta.preco),
      "botao-selo", () => dados.aoComprar(oferta));
    comprar.setAttribute("aria-label", jaTem ? nome + ": já é sua" : falta > 0 ? "Comprar " + nome + ": " + faltamRunas(falta)
      : "Comprar " + nome + " por " + rotuloRunas(oferta.preco));
    comprar.disabled = jaTem || falta > 0;
    acoes.append(comprar);
    if (!jaTem) acoes.append(P.html("span", "loja-saldo-ao-lado", "Você tem " + rotuloRunas(dados.runas)));
    painel.append(cabecalho, corpo, acoes);
    painel.classList.add("inv-surge");
    return painel;
  }

  // ------------------------------------------------------------------ loja durante aventura ou duelo (1c)
  // Plano da janela: que abas de Runas aparecem, qual abre e o aviso do topo. Puro (testado em node).
  // contexto: { naCidade, emDuelo, temPersonagem, comerciante: [nomes] | null }
  function planoDaLoja(contexto) {
    const c = contexto || {};
    if (c.naCidade) {
      return { abasRunas: true, abaInicial: "loja-tab-mesa", aviso: c.temPersonagem ? "" : "Crie um personagem para comprar com Runas." };
    }
    if (c.emDuelo) {
      return {
        abasRunas: false, abaInicial: "loja-tab-mesa", comerciante: null,
        aviso: "Você está num duelo: as compras com Runas ficam fechadas até o fim da luta. Visuais e Diamantes continuam aqui.",
      };
    }
    const vende = Array.isArray(c.comerciante) && c.comerciante.length > 0;
    return {
      abasRunas: false, abaInicial: "loja-tab-mesa", comerciante: vende ? c.comerciante.slice() : [],
      aviso: "Você está numa aventura: as compras com Runas são feitas no comerciante do lugar, no painel Missão. Na volta à cidade, as abas de Runas voltam aqui.",
    };
  }

  // Aviso em destaque no topo da janela, com a prévia (só leitura) do que o comerciante vende.
  function renderizarAviso(host, plano, aoAbrirComerciante) {
    if (!host) return;
    const P = window.rpgInventario.pecas;
    if (!plano || plano.abasRunas) {
      host.hidden = true;
      host.replaceChildren();
      return;
    }
    host.hidden = false;
    const texto = P.html("p", "loja-aviso-texto", plano.aviso);
    const partes = [texto];
    if (Array.isArray(plano.comerciante)) {
      if (plano.comerciante.length) {
        const bloco = P.html("div", "loja-comerciante");
        bloco.append(P.html("p", "inv-bloco-titulo", "O comerciante deste lugar vende"));
        const ul = P.html("ul", "loja-comerciante-lista");
        ul.setAttribute("aria-label", "Prévia do comerciante (só leitura)");
        plano.comerciante.forEach((nome) => ul.append(P.html("li", null, nome)));
        bloco.append(ul);
        partes.push(bloco);
        if (aoAbrirComerciante) partes.push(P.botao("Abrir o comerciante", "botao-selo loja-abrir-comerciante", aoAbrirComerciante));
      } else {
        partes.push(P.html("p", "inv-dica", "Não há comerciante neste local agora. Quando houver, ele aparece no painel Missão."));
      }
    }
    host.replaceChildren(...partes);
  }

  // ------------------------------------------------------------------ componente
  // dados: { vitrine, runas, casa, personagem, aba, primeiraVisita, aoComprar(oferta), aoIrMissao() }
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
    const { lista, semGenero, totalDaAba } = filtrar(ofertas, dados.aba, estado);
    if (estado.sel && !ofertas.some((o) => o.id === estado.sel)) estado.sel = "";

    let resultadosAtuais;
    const redesenhar = (parte) => {
      if (parte === "grade") {
        const f = filtrar(ofertas, dados.aba, estado);
        const nova = resultados(P, f.lista, f.totalDaAba, estado, escolher, dados.vitrine);
        resultadosAtuais.replaceWith(nova);
        resultadosAtuais = nova;
        return;
      }
      renderizar(host, dados);
    };
    // Cartão 200 (R3): escolher um item troca só a marca e o detalhe; a grade inteira (até 271 cartões) não é
    // redesenhada a cada toque.
    const escolher = (id) => {
      estado.sel = id;
      const arranjoAtual = host.querySelector(".loja-arranjo");
      if (!arranjoAtual) { renderizar(host, dados); return; }
      host.querySelectorAll('.loja-celula[aria-pressed="true"]').forEach((c) => c.setAttribute("aria-pressed", "false"));
      const cartaoSel = id ? host.querySelector('.loja-celula[data-oferta="' + id + '"]') : null;
      if (cartaoSel) cartaoSel.setAttribute("aria-pressed", "true");
      const velho = [...arranjoAtual.children].find((c) => c.classList.contains("loja-detalhe"));
      const nova = ofertas.find((o) => o.id === id);
      const novo = nova ? detalhe(P, dados, nova, estado, () => escolher("")) : null;
      if (velho && novo) velho.replaceWith(novo);
      else if (velho) velho.remove();
      else if (novo) arranjoAtual.append(novo);
      host.dataset.selecionado = nova ? "true" : "false";
      host._fecharDetalhe = nova ? () => escolher("") : null;
      // Fechar o detalhe devolve o foco ao cartão que o abriu.
      if (!id && estado.ultimoCartao) {
        const cartaoB = host.querySelector('.loja-celula[data-oferta="' + estado.ultimoCartao + '"]');
        if (cartaoB) cartaoB.focus();
      }
      if (id) estado.ultimoCartao = id;
    };

    const lado = P.html("div", "loja-lista");
    resultadosAtuais = resultados(P, lista, totalDaAba, estado, escolher, dados.vitrine);
    if (totalDaAba > POUCOS) lado.append(filtros(P, dados, estado, dados.aba, semGenero, redesenhar));
    lado.append(resultadosAtuais);
    const arranjo = P.html("div", "loja-arranjo");
    const escolhida = ofertas.find((o) => o.id === estado.sel);
    // Sem seleção, o detalhe NÃO entra no DOM: o painel vazio com o aviso "Toque num
    // item..." era a coluna/barra morta que empurrava a grade (relato do Erick, 21/12).
    // O detalhe nasce no toque e some no fechar; a grade usa a largura inteira.
    arranjo.append(lado);
    if (escolhida) arranjo.append(detalhe(P, dados, escolhida, estado, () => escolher("")));
    host.classList.add("loja-runas");
    host.dataset.selecionado = escolhida ? "true" : "false";
    host._fecharDetalhe = escolhida ? () => escolher("") : null;
    host.replaceChildren(topo(P, dados), arranjo);
  }

  // Esc com um detalhe aberto fecha o detalhe (e não a Loja inteira). Devolve true se fechou.
  function fecharDetalhe(host) {
    if (!host || typeof host._fecharDetalhe !== "function") return false;
    host._fecharDetalhe();
    return true;
  }

  const api = { renderizar, renderizarAviso, planoDaLoja, fecharDetalhe, POUCOS };
  if (typeof window !== "undefined") window.rpgLoja = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})();
