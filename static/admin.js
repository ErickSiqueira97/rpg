// Painel /admin. Usa a mesma sessão do jogo (cookie HttpOnly; o JS só vê a marca "sessao" no localStorage).
// Todo texto vindo dos jogadores entra por textContent, nunca como HTML.
(function () {
  "use strict";
  var token = "";
  try { token = localStorage.getItem("sessao") || localStorage.getItem("token") || ""; } catch (e) { token = ""; }

  var STATUS = [["novo", "Novo"], ["visto", "Visto"], ["resolvido", "Resolvido"]];
  var estado = { pagina: 1 };
  var $ = function (id) { return document.getElementById(id); };

  function api(caminho, opcoes) {
    opcoes = opcoes || {};
    var headers = { Accept: "application/json" };
    if (opcoes.body) headers["Content-Type"] = "application/json";
    return fetch(caminho, {
      method: opcoes.method || "GET",
      headers: headers,
      body: opcoes.body ? JSON.stringify(opcoes.body) : undefined,
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (dados) { return { status: r.status, dados: dados }; });
    });
  }

  // Sem acesso: a mesma tela neutra para sem login e para conta comum, sem dizer o que a página é.
  function restrito() {
    $("carregando").hidden = true;
    $("topo").hidden = true;
    $("painel").hidden = true;
    $("restrito").hidden = false;
    document.title = "RPG Multiverso";
  }

  function el(tag, classe, texto) {
    var n = document.createElement(tag);
    if (classe) n.className = classe;
    if (texto != null) n.textContent = texto;
    return n;
  }

  function data(segundos) {
    return new Date(segundos * 1000).toLocaleString("pt-BR", {
      day: "2-digit", month: "2-digit", year: "2-digit", hour: "2-digit", minute: "2-digit",
    });
  }

  function contexto(r) {
    var c = r.contexto || {};
    var partes = [];
    if (c.pagina) partes.push("Página: " + c.pagina);
    if (c.titulo) {
      var extra = [];
      if (c.turnos != null) extra.push(c.turnos + " msgs");
      if (c.local) extra.push(c.local);
      if (c.objetivoStatus) extra.push(c.objetivoStatus);
      partes.push("Aventura: " + c.titulo + (extra.length ? " (" + extra.join(", ") + ")" : ""));
    } else if (r.sagaId) {
      partes.push("Aventura " + r.sagaId.slice(0, 8));
    }
    return partes.join(" · ");
  }

  function desenharRelato(r) {
    var li = el("li", "relato");
    li.dataset.id = r.id;
    var topo = el("header");
    topo.appendChild(el("time", null, data(r.quando)));
    topo.appendChild(el("span", "jogador", r.usuario));
    topo.appendChild(el("span", "etiqueta " + r.tipo, r.tipo));
    topo.appendChild(el("span", "etiqueta st-" + r.status, r.status));
    li.appendChild(topo);
    li.appendChild(el("p", "texto", r.texto));
    var ctx = contexto(r);
    if (ctx) li.appendChild(el("p", "contexto", ctx));
    var acoes = el("div", "acoes");
    STATUS.forEach(function (par) {
      var b = el("button", null, par[1]);
      b.type = "button";
      b.setAttribute("aria-pressed", String(r.status === par[0]));
      b.addEventListener("click", function () { mudarStatus(r, par[0], li); });
      acoes.appendChild(b);
    });
    li.appendChild(acoes);
    return li;
  }

  function mudarStatus(r, status, li) {
    if (r.status === status) return;
    var botoes = li.querySelectorAll(".acoes button");
    botoes.forEach(function (b) { b.disabled = true; });
    api("/api/admin/relatos/" + encodeURIComponent(r.id) + "/status", { method: "POST", body: { status: status } })
      .then(function (res) {
        if (res.status === 401 || res.status === 403) return restrito();
        if (res.status !== 200) { $("resumo").textContent = res.dados.mensagem || "Não deu para mudar o status."; return; }
        r.status = status;
        var filtro = $("filtro-status").value;
        if (filtro && filtro !== status) { carregar(); return; }
        li.replaceWith(desenharRelato(r));
      })
      .catch(function () { $("resumo").textContent = "Sem conexão com o servidor."; })
      .finally(function () { botoes.forEach(function (b) { b.disabled = false; }); });
  }

  function carregar() {
    var q = new URLSearchParams();
    if ($("filtro-tipo").value) q.set("tipo", $("filtro-tipo").value);
    if ($("filtro-status").value) q.set("status", $("filtro-status").value);
    q.set("pagina", String(estado.pagina));
    return api("/api/admin/relatos?" + q.toString()).then(function (res) {
      if (res.status === 401 || res.status === 403) return restrito();
      if (res.status !== 200) { $("resumo").textContent = res.dados.mensagem || "Erro ao carregar."; return; }
      var d = res.dados;
      estado.pagina = d.pagina;
      var lista = $("relatos");
      lista.replaceChildren();
      d.relatos.forEach(function (r) { lista.appendChild(desenharRelato(r)); });
      $("resumo").textContent = d.total === 0 ? "Nenhum relato com esses filtros."
        : d.total + (d.total === 1 ? " relato" : " relatos") + ", mais novos primeiro.";
      $("paginacao").hidden = d.paginas <= 1;
      $("pagina-atual").textContent = d.pagina + " de " + d.paginas;
      $("anterior").disabled = d.pagina <= 1;
      $("proxima").disabled = d.pagina >= d.paginas;
    }).catch(function () { $("resumo").textContent = "Sem conexão com o servidor."; });
  }

  $("filtros").addEventListener("submit", function (e) { e.preventDefault(); });
  $("filtro-tipo").addEventListener("change", function () { estado.pagina = 1; carregar(); });
  $("filtro-status").addEventListener("change", function () { estado.pagina = 1; carregar(); });
  $("anterior").addEventListener("click", function () { estado.pagina -= 1; carregar(); window.scrollTo(0, 0); });
  $("proxima").addEventListener("click", function () { estado.pagina += 1; carregar(); window.scrollTo(0, 0); });

  // ---------------------------------------------------------------- Contas (só leitura)
  var contas = { pagina: 1, ordem: "criacao", direcao: "desc", busca: "" };
  var onlineAgora = {}; // usuário -> true, da última atualização de "Jogando agora"

  function haQuanto(segundos, agora) {
    var s = Math.max(0, agora - segundos);
    if (s < 60) return "agora";
    if (s < 3600) return "há " + Math.floor(s / 60) + " min";
    if (s < 86400) return "há " + Math.floor(s / 3600) + " h";
    var d = Math.floor(s / 86400);
    return "há " + d + (d === 1 ? " dia" : " dias");
  }

  function duracao(segundos) {
    var m = Math.max(0, Math.floor(segundos / 60));
    if (m < 1) return "menos de 1 min";
    if (m < 60) return m + " min";
    return Math.floor(m / 60) + " h " + (m % 60) + " min";
  }

  function celula(rotulo, texto, classe) {
    var td = el("td", classe || null, texto);
    td.dataset.rotulo = rotulo;
    return td;
  }

  function statusCelula(online) {
    var td = celula("Status");
    td.appendChild(el("span", "status" + (online ? " on" : ""), online ? "Online" : "Offline"));
    return td;
  }

  function desenharConta(c, agora) {
    var tr = el("tr");
    tr.dataset.usuario = c.usuario;
    var nome = celula("Usuário", null, "nome-celula");
    nome.appendChild(el("span", "nome", c.usuario));
    tr.appendChild(nome);
    tr.appendChild(celula("Criada em", data(c.criadaEm)));
    var acesso = celula("Último acesso", haQuanto(c.ultimoAcesso, agora));
    acesso.title = data(c.ultimoAcesso);
    tr.appendChild(acesso);
    tr.appendChild(statusCelula(c.online));
    tr.appendChild(planoCelula(c));
    var p = c.principal;
    tr.appendChild(celula("Personagem principal", p ? p.nome + (p.nivel ? " · nível " + p.nivel : "") : "—"));
    var qtd = celula("Personagens", null, "num");
    var qtdCaixa = el("div", "qtd-fichas");
    qtdCaixa.appendChild(el("span", null, String(c.personagens)));
    if (c.personagens > 0) {
      var ver = el("button", "ver-ficha", c.personagens === 1 ? "Ver ficha" : "Ver fichas");
      ver.type = "button";
      ver.setAttribute("aria-label", "Ver fichas de " + c.usuario);
      ver.addEventListener("click", function () { abrirFichas(c.usuario, ver); });
      qtdCaixa.appendChild(ver);
    }
    qtd.appendChild(qtdCaixa);
    tr.appendChild(qtd);
    tr.appendChild(celula("Admin", c.admin ? "Sim" : "Não"));
    tr.appendChild(testeCelula(c));
    tr.appendChild(vidaCelula(c));
    if (c.teste) tr.classList.add("conta-teste");
    return tr;
  }

  // Plano da conta: Pro comprado (até a data), Pro gravado à mão (sem data) ou Grátis. Só mostra.
  function planoCelula(c) {
    var td = celula("Plano");
    if (!c.pro) { td.textContent = "Grátis"; return td; }
    td.appendChild(el("span", "selo-pro", "Pro"));
    var detalhe = c.proAte ? " até " + new Date(c.proAte * 1000).toLocaleDateString("pt-BR") : (c.proFixo ? " (sem data)" : "");
    if (detalhe) td.appendChild(document.createTextNode(detalhe));
    if (c.proAte && c.proFixo) td.title = "Plano pago gravado e Pro comprado";
    return td;
  }

  // Conta de teste: só marca/desmarca (não apaga, não bane, não edita). Fica fora dos totais.
  function testeCelula(c) {
    var td = celula("Teste", null);
    var b = el("button", "marcar-teste", c.teste ? "Desmarcar teste" : "Marcar como teste");
    b.type = "button";
    b.setAttribute("aria-pressed", String(Boolean(c.teste)));
    b.setAttribute("aria-label", (c.teste ? "Desmarcar " : "Marcar ") + c.usuario + " como conta de teste");
    b.addEventListener("click", function () {
      b.disabled = true;
      api("/api/admin/contas/" + encodeURIComponent(c.usuario) + "/teste", { method: "POST", body: { teste: !c.teste } })
        .then(function (res) {
          if (res.status === 401 || res.status === 403) return restrito();
          if (res.status !== 200) { $("contas-resumo").textContent = res.dados.mensagem || "Não deu para mudar."; return; }
          return carregarContas();
        })
        .catch(function () { $("contas-resumo").textContent = "Sem conexão com o servidor."; })
        .finally(function () { b.disabled = false; });
    });
    td.appendChild(b);
    return td;
  }

  // ---------------------------------------------------------------- Resetar vida (única escrita do painel)
  function vidaCelula(c) {
    var td = celula("Vida em missão", null);
    var caixa = el("div", "vida-missao");
    var lista = c.emMissao || [];
    if (!lista.length) caixa.appendChild(el("span", "muted", "Cheia (fora de missão)"));
    lista.forEach(function (m) {
      var linha = el("div", "vida-linha" + (m.vida <= 0 ? " presa" : ""));
      linha.appendChild(el("span", null, m.personagem));
      linha.appendChild(el("span", "vida-num", m.vida + "/" + m.vidaMax));
      var b = el("button", null, "Resetar vida");
      b.type = "button";
      b.setAttribute("aria-label", "Resetar vida de " + m.personagem + " (" + c.usuario + ")");
      b.addEventListener("click", function () {
        confirmarReset(m.personagem + " (" + c.usuario + ") está com " + m.vida + "/" + m.vidaMax + " na missão em andamento. "
          + "A vida volta a " + m.vidaMax + "/" + m.vidaMax + ", sai de Caído/Inconsciente e os testes contra a morte zeram. Nada mais da conta muda.")
          .then(function (ok) {
            if (!ok) return;
            resetar("/api/admin/contas/" + encodeURIComponent(c.usuario) + "/resetar-vida", { personagem: m.personagem }, b);
          });
      });
      linha.appendChild(b);
      caixa.appendChild(linha);
    });
    td.appendChild(caixa);
    return td;
  }

  // ---------------------------------------------------------------- Ver fichas (só leitura)
  function secaoFicha(titulo, filhos) {
    var sec = el("section", "ficha-secao");
    sec.appendChild(el("h4", null, titulo));
    filhos.forEach(function (f) { sec.appendChild(f); });
    return sec;
  }

  function listaSimples(itens, vazio) {
    if (!itens.length) return el("p", "muted", vazio);
    var ul = el("ul", "ficha-lista");
    itens.forEach(function (t) { ul.appendChild(el("li", null, t)); });
    return ul;
  }

  function sinal(n) { return (n >= 0 ? "+" : "") + n; }

  function desenharFicha(f) {
    var art = el("article", "ficha-adm");
    var topo = el("header");
    topo.appendChild(el("h3", null, f.nome));
    var linha = [f.raca, f.classe + (f.subclasse ? " (" + f.subclasse + ")" : ""), "nível " + f.nivel].filter(Boolean).join(" · ");
    topo.appendChild(el("p", "ficha-sub", linha + (f.adormecido ? " · adormecido" : "")));
    if (f.origem) topo.appendChild(el("p", "muted", "Origem: " + f.origem));
    var extra = [f.via && f.via !== "Nenhuma" ? "Via: " + f.via : "", f.traco && f.traco !== "Nenhum" ? "Traço: " + f.traco : "",
      f.faixa ? "Faixa " + f.faixa : "", f.rank ? "Rank da Guilda " + f.rank : ""].filter(Boolean);
    if (extra.length) topo.appendChild(el("p", "muted", extra.join(" · ")));
    if (f.criadoEm) {
      topo.appendChild(el("p", "muted", "Criado em " + data(f.criadoEm) + " · " + duracao(f.segundos || 0) + " em aventuras · "
        + f.aventuras + (f.aventuras === 1 ? " aventura" : " aventuras") + " · " + f.acoes + (f.acoes === 1 ? " ação" : " ações")
        + (f.ultimaAventura ? " · última aventura " + data(f.ultimaAventura) : "")));
    }
    art.appendChild(topo);
    if (f.alertas && f.alertas.length) {
      var alerta = el("div", "ficha-alertas");
      alerta.appendChild(el("strong", null, "Fora do esperado"));
      alerta.appendChild(listaSimples(f.alertas, ""));
      art.appendChild(alerta);
    }

    var nums = el("dl", "ficha-nums");
    [["Vida", f.vida + "/" + f.vidaMax + (f.emMissao ? " (missão)" : ""), f.emMissao && f.vida <= 0],
     ["XP", f.xp + (f.xpProximoNivel ? " / " + f.xpProximoNivel : ""), false],
     ["PE", String(f.peMax), false],
     ["Runas", String(f.runas), false]].concat(
      f.estatisticas.filter(function (e) { return e.nome !== "PV"; }).map(function (e) { return [e.nome, String(e.valor), false]; })
    ).forEach(function (par) {
      var caixa = el("div", par[2] ? "presa" : null);
      caixa.appendChild(el("dt", null, par[0]));
      caixa.appendChild(el("dd", null, par[1]));
      nums.appendChild(caixa);
    });
    art.appendChild(nums);

    var attrs = el("dl", "ficha-attrs");
    var origens = {};
    (f.origemAtributos || []).forEach(function (o) { origens[o.nome] = o; });
    f.atributos.forEach(function (a) {
      var caixa = el("div");
      caixa.appendChild(el("dt", null, a.nome));
      caixa.appendChild(el("dd", null, a.total + " (" + sinal(a.modificador) + ")"));
      var o = origens[a.nome];
      if (o) {
        var partes = ["base " + o.base];
        [["raça", o.raca], ["origem", o.origem], ["classe", o.classe], ["outros", o.outros], ["equipamento", o.equipamento]].forEach(function (p) {
          if (p[1]) partes.push(p[0] + " " + sinal(p[1]));
        });
        caixa.appendChild(el("dd", "ficha-origem", partes.join(" · ")));
      }
      attrs.appendChild(caixa);
    });
    art.appendChild(secaoFicha("Atributos", [attrs]));
    art.appendChild(secaoFicha("Equipado", [listaSimples(f.equipados.map(function (e) { return e.espaco + ": " + e.nome; }), "Nada equipado.")]));
    art.appendChild(secaoFicha("Mochila", [listaSimples(f.mochila.map(function (m) {
      return m.nome + (m.quantidade > 1 ? " ×" + m.quantidade : "") + (m.raridade && m.raridade !== "Comum" ? " · " + m.raridade : "");
    }), "Mochila vazia.")].concat(f.bau && !f.bauItens ? [el("p", "muted", f.bau + (f.bau === 1 ? " item no baú." : " itens no baú."))] : [])));
    if (f.bauItens && f.bauItens.length) {
      art.appendChild(secaoFicha("Baú", [listaSimples(f.bauItens.map(function (b) { return b.nome + (b.quantidade > 1 ? " ×" + b.quantidade : ""); }), "")]));
    }
    art.appendChild(secaoFicha("Perícias", [listaSimples(f.pericias, "Nenhuma.")]));
    if (f.trilha && f.trilha.length) art.appendChild(secaoFicha("Habilidades por nível", [trilhaFicha(f.trilha)]));
    else art.appendChild(secaoFicha("Habilidades", [listaSimples(f.habilidades.map(function (h) { return h.nome + (h.descricao ? ": " + h.descricao : ""); }), "Nenhuma.")]));
    if (f.deckLimite != null) {
      art.appendChild(secaoFicha("Técnicas", [
        el("p", "muted", "Deck " + f.deck.length + " de " + f.deckLimite + " · " + f.tecnicasConhecidas.length + " conhecidas"),
        listaSimples(f.tecnicasConhecidas.map(function (t) { return t + (f.deck.indexOf(t) >= 0 ? " (no deck)" : ""); }), "Nenhuma técnica conhecida."),
      ]));
    } else if (f.tecnicas.length) art.appendChild(secaoFicha("Técnicas", [listaSimples(f.tecnicas.map(function (t) { return t.nome; }), "")]));
    if (f.transformacoes && f.transformacoes.length) {
      art.appendChild(secaoFicha("Transformações", [listaSimples(f.transformacoes.map(function (t) {
        return t.nome + (t.nivel ? " (nível " + t.nivel + ")" : "") + (t.grau ? " · " + t.grau : "");
      }), "")]));
    }
    if (f.especializacao && f.especializacao.length) art.appendChild(secaoFicha("Especialização", [listaSimples(f.especializacao, "")]));
    var feitos = Object.keys(f.feitos || {});
    if (feitos.length) {
      art.appendChild(secaoFicha("Feitos na Guilda", [listaSimples(feitos.map(function (k) { return (NOMES_FEITOS[k] || k) + ": " + f.feitos[k]; }), "")]));
    }
    return art;
  }

  var NOMES_FEITOS = { missao: "Missões", ato: "Atos", chefe: "Chefes", semLuta: "Vitórias sem luta", prova: "Provas",
    derrota: "Derrotas", abandono: "Abandonos", vitoria: "Vitórias" };

  // Habilidades de marco por nível: o que já destravou, o que espera escolha e o que vem depois.
  function trilhaFicha(trilha) {
    var ol = el("ol", "ficha-trilha");
    trilha.forEach(function (t) {
      var li = el("li", t.desbloqueado ? "destravado" : "bloqueado");
      li.appendChild(el("span", "trilha-nivel", "Nível " + t.nivel + (t.desbloqueado ? "" : " (ainda não)")));
      var ul = el("ul", "ficha-lista");
      t.habilidades.forEach(function (h) {
        var item = el("li", h.pendente ? "pendente" : null, h.nome + (h.descricao ? ": " + h.descricao : ""));
        if (h.pendente) item.appendChild(el("em", null, " · escolha pendente" + (h.escolha ? " (" + h.escolha + ")" : "")));
        ul.appendChild(item);
      });
      li.appendChild(ul);
      ol.appendChild(li);
    });
    return ol;
  }

  // foco: nome do herói que abriu a ficha pela aba Heróis (a conta pode ter outros; ele fica marcado e à vista).
  function abrirFichas(usuario, botao, foco) {
    var d = $("fichas-dialog");
    var corpo = $("fichas-corpo");
    $("fichas-titulo").textContent = "Fichas de " + usuario;
    corpo.replaceChildren(el("p", "resumo", "Carregando…"));
    if (!d.open) d.showModal();
    api("/api/admin/contas/" + encodeURIComponent(usuario) + "/fichas").then(function (res) {
      if (res.status === 401 || res.status === 403) { d.close(); return restrito(); }
      if (res.status !== 200) { corpo.replaceChildren(el("p", "resumo", res.dados.mensagem || "Erro ao carregar.")); return; }
      corpo.replaceChildren();
      var conta = res.dados.conta;
      if (conta) {
        corpo.appendChild(el("p", "muted", "Conta criada em " + data(conta.criadaEm) + " · último acesso " + data(conta.ultimoAcesso)
          + " · " + duracao(conta.segundos || 0) + " jogados (contados desde que o painel passou a medir)"));
      }
      if (!res.dados.fichas.length) corpo.appendChild(el("p", "resumo", "Nenhum herói nesta conta."));
      var alvo = null;
      res.dados.fichas.forEach(function (f) {
        var art = desenharFicha(f);
        if (foco && f.nome === foco && !alvo) { alvo = art; art.classList.add("ficha-foco"); }
        corpo.appendChild(art);
      });
      if (alvo) alvo.scrollIntoView({ block: "start" });
    }).catch(function () { corpo.replaceChildren(el("p", "resumo", "Sem conexão com o servidor.")); });
    d.addEventListener("close", function volta() { d.removeEventListener("close", volta); if (botao && botao.isConnected) botao.focus(); });
  }
  $("fichas-fechar").addEventListener("click", function () { $("fichas-dialog").close(); });
  $("fichas-dialog").addEventListener("click", function (e) { if (e.target === $("fichas-dialog")) $("fichas-dialog").close(); });

  function confirmarReset(texto) {
    var d = $("confirmar-reset");
    $("confirmar-reset-texto").textContent = texto;
    return new Promise(function (resolve) {
      function fim(ok) {
        d.querySelector("[data-confirmar]").removeEventListener("click", sim);
        d.querySelector("[data-cancelar]").removeEventListener("click", nao);
        d.removeEventListener("cancel", nao);
        if (d.open) d.close();
        resolve(ok);
      }
      function sim() { fim(true); }
      function nao(e) { if (e) e.preventDefault(); fim(false); }
      d.querySelector("[data-confirmar]").addEventListener("click", sim);
      d.querySelector("[data-cancelar]").addEventListener("click", nao);
      d.addEventListener("cancel", nao);
      d.showModal();
      d.querySelector("[data-cancelar]").focus();
    });
  }

  function resetar(caminho, corpo, botao) {
    if (botao) botao.disabled = true;
    return api(caminho, { method: "POST", body: corpo || {} }).then(function (res) {
      if (res.status === 401 || res.status === 403) return restrito();
      var saida = $("reset-resultado");
      saida.hidden = false;
      saida.textContent = res.status === 200 ? (res.dados.linhas || []).join("\n") : (res.dados.mensagem || "Não deu para resetar a vida.");
      return carregarContas();
    }).catch(function () { $("contas-resumo").textContent = "Sem conexão com o servidor."; })
      .finally(function () { if (botao) botao.disabled = false; });
  }

  $("resetar-presos").addEventListener("click", function () {
    var n = Number($("c-presos").textContent) || 0;
    confirmarReset(n === 0 ? "Nenhum herói aparece preso em 0 PV agora. Conferir e resetar mesmo assim?"
      : "Resetar a vida de " + n + (n === 1 ? " herói preso" : " heróis presos") + " em 0 PV, em todas as contas? "
        + "Cada um volta com a vida cheia, sem Caído/Inconsciente e com os testes contra a morte zerados.")
      .then(function (ok) { if (ok) resetar("/api/admin/resetar-vida-presos", {}, $("resetar-presos")); });
  });

  function marcarOrdem() {
    document.querySelectorAll("#contas-painel th[data-ordem]").forEach(function (th) {
      if (th.dataset.ordem === contas.ordem) th.setAttribute("aria-sort", contas.direcao === "asc" ? "ascending" : "descending");
      else th.removeAttribute("aria-sort");
    });
    var valor = contas.ordem + ":" + contas.direcao;
    var sel = $("ordem-celular");
    if ([].some.call(sel.options, function (o) { return o.value === valor; })) sel.value = valor;
  }

  function mostrarPainel(admin) {
    $("carregando").hidden = true;
    $("restrito").hidden = true;
    $("painel").hidden = false;
    $("topo").hidden = false;
    $("quem").textContent = "Admin: " + admin + " ·";
    document.title = "Painel ADM — RPG Multiverso";
  }

  function carregarContas() {
    var q = new URLSearchParams({ pagina: String(contas.pagina), ordem: contas.ordem, direcao: contas.direcao,
      ocultarTeste: $("ocultar-teste").checked ? "1" : "0", soPro: $("so-pro").checked ? "1" : "0" });
    if (contas.busca) q.set("busca", contas.busca);
    return api("/api/admin/contas?" + q.toString()).then(function (res) {
      if (res.status === 401 || res.status === 403) return restrito();
      if (res.status !== 200) { $("contas-resumo").textContent = res.dados.mensagem || "Erro ao carregar."; return; }
      var d = res.dados;
      var primeiraVez = $("painel").hidden;
      mostrarPainel(d.admin);
      if (primeiraVez) conferirAlertaPagamentos();
      contas.pagina = d.pagina;
      $("c-total").textContent = d.contadores.total;
      $("c-hoje").textContent = d.contadores.hoje;
      $("c-semana").textContent = d.contadores.semana;
      $("c-online").textContent = d.contadores.online;
      $("c-teste").textContent = d.contadores.teste || 0;
      $("c-pro").textContent = d.contadores.pro || 0;
      $("c-presos").textContent = d.contadores.presos || 0;
      $("c-amizades").textContent = d.contadores.amizades || 0;
      $("c-pedidos").textContent = d.contadores.pedidosPendentes || 0;
      $("c-salas").textContent = d.contadores.salasAbertas || 0;
      $("c-campanhas").textContent = d.contadores.campanhasGrupo || 0;
      var corpo = $("contas");
      corpo.replaceChildren();
      d.contas.forEach(function (c) { corpo.appendChild(desenharConta(c, d.agora)); });
      $("contas-resumo").textContent = d.total === 0 ? "Nenhuma conta com esse nome."
        : d.total + (d.total === 1 ? " conta" : " contas") + (contas.busca ? " com “" + contas.busca + "”" : "") + ".";
      $("contas-paginacao").hidden = d.paginas <= 1;
      $("contas-pagina").textContent = d.pagina + " de " + d.paginas;
      $("contas-anterior").disabled = d.pagina <= 1;
      $("contas-proxima").disabled = d.pagina >= d.paginas;
      marcarOrdem();
      if (!iniciado) { iniciado = true; atualizarOnline(); setInterval(atualizarOnline, 10000); }
    }).catch(function () { $("contas-resumo").textContent = "Sem conexão com o servidor."; });
  }

  var buscaTimer = 0;
  $("contas-filtros").addEventListener("submit", function (e) { e.preventDefault(); });
  $("ocultar-teste").addEventListener("change", function () { contas.pagina = 1; carregarContas(); if (iniciado) atualizarOnline(); });
  $("so-pro").addEventListener("change", function () { contas.pagina = 1; carregarContas(); });
  $("busca").addEventListener("input", function () {
    clearTimeout(buscaTimer);
    buscaTimer = setTimeout(function () {
      contas.busca = $("busca").value.trim();
      contas.pagina = 1;
      carregarContas();
    }, 300);
  });
  document.querySelectorAll("#contas-painel th[data-ordem] button").forEach(function (b) {
    b.addEventListener("click", function () {
      var ordem = b.parentNode.dataset.ordem;
      if (contas.ordem === ordem) contas.direcao = contas.direcao === "asc" ? "desc" : "asc";
      else { contas.ordem = ordem; contas.direcao = ordem === "usuario" ? "asc" : "desc"; }
      contas.pagina = 1;
      carregarContas();
    });
  });
  $("ordem-celular").addEventListener("change", function () {
    var partes = $("ordem-celular").value.split(":");
    contas.ordem = partes[0]; contas.direcao = partes[1]; contas.pagina = 1;
    carregarContas();
  });
  $("contas-anterior").addEventListener("click", function () { contas.pagina -= 1; carregarContas(); window.scrollTo(0, 0); });
  $("contas-proxima").addEventListener("click", function () { contas.pagina += 1; carregarContas(); window.scrollTo(0, 0); });

  // ---------------------------------------------------------------- Jogando agora (atualiza a cada 10 s)
  var iniciado = false;

  function atualizarOnline() {
    if (document.visibilityState === "hidden") return;
    api("/api/admin/online?ocultarTeste=" + ($("ocultar-teste").checked ? "1" : "0")).then(function (res) {
      if (res.status === 401 || res.status === 403) return restrito();
      if (res.status !== 200) return;
      var d = res.dados;
      onlineAgora = {};
      var corpo = $("online");
      corpo.replaceChildren();
      d.jogando.forEach(function (j) {
        onlineAgora[j.usuario] = true;
        var tr = el("tr");
        var nome = celula("Usuário", null, "nome-celula");
        nome.appendChild(el("span", "nome status on", j.usuario));
        tr.appendChild(nome);
        tr.appendChild(celula("Onde está", j.onde));
        tr.appendChild(celula("Na sessão há", duracao(d.agora - j.sessaoDesde)));
        tr.appendChild(celula("Último sinal", haQuanto(j.ultimoSinal, d.agora)));
        corpo.appendChild(tr);
      });
      var n = d.jogando.length;
      if (d.ocultarTeste) $("c-online").textContent = n;  // o total só conta jogadores reais
      $("online-qtd").textContent = "(" + n + ")";
      $("online-resumo").textContent = (n === 0 ? "Ninguém jogando agora."
        : n + (n === 1 ? " pessoa jogando agora." : " pessoas jogando agora."))
        + (d.teste ? " " + d.teste + (d.teste === 1 ? " conta de teste " : " contas de teste ") + (d.ocultarTeste ? "oculta" + (d.teste === 1 ? "" : "s") + "." : "na lista.") : "")
        + " Atualiza sozinho a cada 10 s; sai da lista quem fica 2 min sem sinal.";
      document.querySelectorAll("#contas tr[data-usuario]").forEach(function (tr) {
        tr.replaceChild(statusCelula(onlineAgora[tr.dataset.usuario] === true), tr.children[3]);
      });
    }).catch(function () { /* tenta de novo em 10 s */ });
  }
  document.addEventListener("visibilitychange", function () { if (iniciado) atualizarOnline(); });

  // ---------------------------------------------------------------- Narrador hoje
  // Por provedor e por slot (provedor:modelo), no dia do jogo: configurado (nunca a chave), chamadas,
  // sucessos, falhas por cota (429), timeout e formato, tokens, ocupado agora e a pausa de cada slot.
  function hora(segundos) {
    return new Date(segundos * 1000).toLocaleString("pt-BR", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
  }
  var MOTIVO_PAUSA = { cota_diaria: "cota do dia", cota_minuto: "limite por minuto", cota_mensal: "créditos do mês",
                       chave: "chave recusada", modelo: "modelo inexistente", formato: "falha de formato" };
  function textoPausa(p) {
    if (p.pausaAte) return "Em pausa até " + hora(p.pausaAte) + " (" + (MOTIVO_PAUSA[p.pausaMotivo] || p.pausaMotivo) + ")";
    if (p.modelosEmPausa && p.modelosEmPausa.length) {
      return p.modelosEmPausa.length + " de " + p.modelos.length + " modelos em pausa (até " + hora(p.modelosEmPausa[0].pausaAte) + ")";
    }
    if (p.configurado === false) return "–";
    var minuto = p.limiteMinuto ? " · " + p.tokensMinuto + "/" + p.limiteMinuto + " tokens no minuto" : "";
    return "Livre" + minuto;
  }
  // Fase 2, item 32: tokens por turno (total, em cache e o que conta no limite), por modelo hoje e por dia.
  function linhaTokens(rotuloColuna, l) {
    var tr = el("tr");
    tr.appendChild(celula(rotuloColuna, l.rotulo));
    tr.appendChild(celula("Turnos", String(l.turnos), "num"));
    tr.appendChild(celula("Total por turno", String(l.totalPorTurno), "num"));
    tr.appendChild(celula("Em cache por turno", String(l.cachePorTurno), "num"));
    tr.appendChild(celula("Conta no limite por turno", String(l.contaPorTurno), "num"));
    return tr;
  }
  function desenharTokensPorTurno(t) {
    var hoje = $("tokens-turno-hoje");
    hoje.replaceChildren();
    if (!t.hoje.length) {
      var vazio = el("tr");
      var td = el("td", null, "Nenhum turno com IA hoje.");
      td.colSpan = 5;
      vazio.appendChild(td);
      hoje.appendChild(vazio);
    }
    t.hoje.forEach(function (l) { hoje.appendChild(linhaTokens("Modelo", l)); });
    var dias = $("tokens-turno-dias");
    dias.replaceChildren();
    t.dias.forEach(function (l) { dias.appendChild(linhaTokens("Dia", l)); });
  }
  function atualizarNarrador() {
    api("/api/admin/narrador").then(function (res) {
      if (res.status === 401 || res.status === 403) return restrito();
      if (res.status !== 200) return;
      var d = res.dados;
      var corpo = $("narrador");
      corpo.replaceChildren();
      d.provedores.forEach(function (p) {
        var tr = el("tr");
        tr.appendChild(celula("Provedor", p.rotulo || p.provedor));
        tr.appendChild(celula("Configurado", p.configurado === null ? "–" : (p.configurado ? "Sim" : "Não")));
        tr.appendChild(celula("Chamadas", String(p.chamadas), "num"));
        tr.appendChild(celula("Sucessos", String(p.sucessos), "num"));
        tr.appendChild(celula("Falhas por cota", String(p.falhasCota), "num"));
        tr.appendChild(celula("Falhas por timeout", String(p.falhasTimeout), "num"));
        tr.appendChild(celula("Falhas de formato", String(p.falhasFormato), "num"));
        tr.appendChild(celula("Tokens", String(p.tokens), "num"));
        tr.appendChild(celula("Pausa", textoPausa(p)));
        corpo.appendChild(tr);
      });
      desenharTokensPorTurno(d.tokensPorTurno || { hoje: [], dias: [] });
      var corpoSlots = $("narrador-slots");
      corpoSlots.replaceChildren();
      (d.slots || []).forEach(function (s) {
        var tr = el("tr");
        tr.appendChild(celula("Slot", s.slot));
        tr.appendChild(celula("Configurado", s.configurado === null ? "–" : (s.configurado ? "Sim" : "Sem chave (ignorado)")));
        tr.appendChild(celula("Chamadas", String(s.chamadas), "num"));
        tr.appendChild(celula("Sucessos", String(s.sucessos), "num"));
        tr.appendChild(celula("Cota", String(s.falhasCota), "num"));
        tr.appendChild(celula("Timeout", String(s.falhasTimeout), "num"));
        tr.appendChild(celula("Formato", String(s.falhasFormato), "num"));
        tr.appendChild(celula("Tokens hoje", String(s.tokens), "num"));
        var limites = [];
        if (s.limiteMinuto) limites.push(s.tokensMinuto + "/" + s.limiteMinuto + " tokens/min");
        if (s.limiteRpm) limites.push(s.pedidosMinuto + "/" + s.limiteRpm + " pedidos/min");
        if (s.limiteRpd) limites.push(s.pedidosHoje + "/" + s.limiteRpd + " pedidos/dia");
        tr.appendChild(celula("Minuto / dia", limites.join(" · ") || "–"));
        tr.appendChild(celula("Ocupado agora", s.concorrencia ? s.ocupadoAgora + " de " + s.concorrencia
          : (s.ocupadoAgora ? String(s.ocupadoAgora) : "–")));
        tr.appendChild(celula("Pausado até", s.pausaAte ? "Em pausa até " + hora(s.pausaAte) + " ("
          + (MOTIVO_PAUSA[s.pausaMotivo] || s.pausaMotivo) + ")" : (s.configurado === false ? "–" : "Livre")));
        corpoSlots.appendChild(tr);
      });
      var t = d.total;
      $("narrador-resumo").textContent = (t.chamadas === 0 ? "Nenhuma chamada à IA hoje (" + d.dia + ")."
        : "Hoje (" + d.dia + "): " + t.chamadas + " chamadas à IA, " + t.sucessos + " sucessos, " + t.falhasCota
          + " falhas por cota, " + t.falhasTimeout + " por timeout e " + t.falhasFormato + " de formato.")
        + (d.chamadaUnica ? " Modo: chamada única por turno." : " Modo: duas chamadas por turno.")
        + (d.turnosIaPorJogador > 0 ? " Limite por jogador: " + d.turnosIaPorJogador + " turnos com IA por dia." : " Sem limite diário por jogador.");
    }).catch(function () { /* tenta de novo ao abrir a aba */ });
  }

  $("testar-provedores").addEventListener("click", function () {
    var botao = $("testar-provedores");
    botao.disabled = true;
    $("teste-provedores-aviso").textContent = "Testando…";
    api("/api/admin/narrador/testar", { method: "POST", body: {} }).then(function (res) {
      if (res.status === 401 || res.status === 403) return restrito();
      var corpo = $("teste-provedores");
      corpo.replaceChildren();
      var resultados = (res.dados && res.dados.resultados) || [];
      resultados.forEach(function (r) {
        var tr = el("tr");
        tr.appendChild(celula("Slot", r.slot || r.provedor));
        tr.appendChild(celula("Modelo", r.modelo));
        tr.appendChild(celula("Resultado", r.ok ? "OK: " + r.mensagem : "Erro: " + (r.mensagem || r.motivo)
          + (r.status ? " (HTTP " + r.status + ")" : "")));
        tr.appendChild(celula("JSON", r.ok ? (r.jsonValido ? "Válido" : "Inválido") : "–"));
        tr.appendChild(celula("Tempo", r.segundos.toFixed(1) + " s", "num"));
        corpo.appendChild(tr);
      });
      $("teste-provedores-tabela").hidden = resultados.length === 0;
      var oks = resultados.filter(function (r) { return r.ok; }).length;
      $("teste-provedores-aviso").textContent = (res.dados && res.dados.aviso)
        || (oks + " de " + resultados.length + " slots responderam.");
      atualizarNarrador();
    }).catch(function () {
      $("teste-provedores-aviso").textContent = "Não foi possível testar agora.";
    }).then(function () { botao.disabled = false; });
  });

  // ---------------------------------------------------------------- Narrações de reserva (14 dias)
  function diaCurto(iso) {
    var p = iso.split("-");
    return p[2] + "/" + p[1];
  }

  function atualizarReservas() {
    return api("/api/admin/narrador/reservas").then(function (res) {
      if (res.status === 401 || res.status === 403) return restrito();
      if (res.status !== 200) return;
      var dias = res.dados.dias || [];
      var maior = Math.max.apply(null, [1].concat(dias.map(function (d) { return d.reservas; })));
      var total = dias.reduce(function (s, d) { return s + d.reservas; }, 0);
      var turnos = dias.reduce(function (s, d) { return s + d.turnos; }, 0);
      $("reservas-resumo").textContent = total + " narrações de reserva em " + turnos + " turnos nos últimos 14 dias"
        + (turnos ? " (" + Math.round((100 * total) / turnos) + "%)." : ".");
      var grafico = $("grafico-reservas");
      var dica = $("grafico-dica");
      grafico.replaceChildren.apply(grafico, dias.map(function (d, i) {
        var coluna = el("div", "coluna");
        var texto = diaCurto(d.dia) + ": " + d.reservas + " de " + d.turnos + " turnos com narração de reserva";
        coluna.tabIndex = 0;
        coluna.setAttribute("aria-label", texto);
        var mostrar = function () { dica.textContent = texto; };
        coluna.addEventListener("mouseenter", mostrar);
        coluna.addEventListener("focus", mostrar);
        var barra = el("div", "barra");
        var altura = Math.round((d.reservas / maior) * 100);
        barra.style.height = altura + "%";
        coluna.append(barra);
        // Número só no maior dia e em hoje, para não encher o gráfico.
        if (d.reservas > 0 && (d.reservas === maior || i === dias.length - 1)) {
          var valor = el("span", "valor", String(d.reservas));
          valor.style.bottom = "calc(" + altura + "% + 2px)";
          coluna.append(valor);
        }
        return coluna;
      }));
      $("grafico-eixo").replaceChildren.apply($("grafico-eixo"), dias.map(function (d, i) {
        return el("span", null, (dias.length - 1 - i) % 2 === 0 ? diaCurto(d.dia) : "");
      }));
      grafico.onmouseleave = function () { dica.textContent = ""; };
      $("reservas").replaceChildren.apply($("reservas"), dias.slice().reverse().map(function (d) {
        var tr = el("tr");
        tr.append(celula("Dia", diaCurto(d.dia)), celula("Turnos", String(d.turnos), "num"),
          celula("Reservas", String(d.reservas), "num"),
          celula("Parte", d.turnos ? Math.round((100 * d.reservas) / d.turnos) + "%" : "–", "num"));
        return tr;
      }));
    }).catch(function () { $("reservas-resumo").textContent = "Sem conexão com o servidor."; });
  }

  // ---------------------------------------------------------------- Pagamentos (estornos)
  function reais(cents) {
    return (Number(cents || 0) / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
  }

  function linhaVazia(corpo, colunas, texto) {
    var tr = el("tr");
    var td = el("td", null, texto);
    td.colSpan = colunas;
    tr.append(td);
    corpo.replaceChildren(tr);
  }

  function estornar(pedido, motivo, botao) {
    confirmarReset("Estornar o pedido de " + pedido.usuario + " (" + pedido.pacote + ", " + reais(pedido.totalCents) + ")? "
      + "Saem os Diamantes do pedido; o que o saldo não cobrir vira dívida. Não dá para desfazer pelo painel.")
      .then(function (ok) {
        if (!ok) return;
        botao.disabled = true;
        api("/api/admin/pagamentos/" + encodeURIComponent(pedido.id) + "/estornar", { method: "POST", body: { motivo: motivo.value } })
          .then(function (res) {
            if (res.status === 401 || res.status === 403) return restrito();
            $("pagamentos-resumo").textContent = res.status === 200
              ? "Estornado. Dívida da conta agora: " + (res.dados.dividaDiamantes || 0) + " Diamantes."
              : (res.dados.mensagem || "Não deu para estornar.");
            return atualizarPagamentos();
          })
          .catch(function () { $("pagamentos-resumo").textContent = "Sem conexão com o servidor."; })
          .then(function () { botao.disabled = false; });
      });
  }

  // ---------------------------------------------------------------- Aviso de chargeback e dívida (plano de 14/12, Fase A)
  // Ao abrir o painel e a cada 2 minutos: estorno novo que é chargeback, MED ou criou dívida aparece no topo e no
  // contador da aba, até o admin abrir Pagamentos neste navegador. "Visto" é o "quando" do estorno mais novo já visto.
  var CHAVE_VISTO = "admEstornosVisto";
  function estornosVistosAte() { try { return Number(localStorage.getItem(CHAVE_VISTO)) || 0; } catch (e) { return 0; } }
  function marcarEstornosVistos(estornos) {
    var ate = estornos.reduce(function (maior, e) { return Math.max(maior, Number(e.quando) || 0); }, estornosVistosAte());
    try { localStorage.setItem(CHAVE_VISTO, String(ate)); } catch (e) { /* sem localStorage: o aviso volta na próxima */ }
    mostrarAlertaPagamentos([]);
  }
  function estornosQueAvisam(estornos, desde) {
    return estornos.filter(function (e) {
      return !e.desfeito && Number(e.quando) > desde && (e.tipo === "chargeback" || e.tipo === "med" || Number(e.divida) > 0);
    });
  }
  function mostrarAlertaPagamentos(novos) {
    var contestacoes = novos.filter(function (e) { return e.tipo === "chargeback" || e.tipo === "med"; }).length;
    var dividas = novos.filter(function (e) { return Number(e.divida) > 0; });
    var diamantes = dividas.reduce(function (soma, e) { return soma + Number(e.divida); }, 0);
    var partes = [];
    if (contestacoes) partes.push(contestacoes + (contestacoes === 1 ? " chargeback ou MED" : " chargebacks ou MED"));
    if (dividas.length) partes.push(dividas.length + (dividas.length === 1 ? " dívida nova" : " dívidas novas") + " (" + diamantes + " Diamantes)");
    $("alerta-pagamentos").hidden = !novos.length;
    $("pagamentos-novos").hidden = !novos.length;
    $("pagamentos-novos").textContent = novos.length ? String(novos.length) : "";
    $("alerta-pagamentos-texto").textContent = novos.length ? "Pagamentos: " + partes.join(" e ") + " desde a última vez que você abriu Pagamentos." : "";
  }
  function conferirAlertaPagamentos() {
    if ($("painel").hidden || !$("pagamentos-painel").hidden) return;
    api("/api/admin/pagamentos").then(function (res) {
      if (res.status !== 200) return;
      mostrarAlertaPagamentos(estornosQueAvisam((res.dados && res.dados.estornos) || [], estornosVistosAte()));
    }).catch(function () { /* sem rede: tenta de novo no próximo ciclo */ });
  }
  $("alerta-pagamentos-ver").addEventListener("click", function () { $("aba-pagamentos").click(); });
  setInterval(function () { if (!document.hidden) conferirAlertaPagamentos(); }, 120000);

  function atualizarPagamentos() {
    return api("/api/admin/pagamentos").then(function (res) {
      if (res.status === 401 || res.status === 403) return restrito();
      var d = res.dados || {};
      var revisao = d.revisao || [], estornos = d.estornos || [], devedores = d.devedores || [];
      if (res.status === 200) marcarEstornosVistos(estornos);
      $("pagamentos-resumo").textContent = revisao.length + " em revisão ou contestação · " + estornos.length
        + " estornos · " + devedores.length + " contas com dívida.";
      if (!revisao.length) linhaVazia($("pagamentos-revisao"), 6, "Nenhum pedido esperando conferência.");
      else $("pagamentos-revisao").replaceChildren.apply($("pagamentos-revisao"), revisao.map(function (p) {
        var tr = el("tr");
        tr.append(celula("Conta", p.usuario), celula("Pacote", p.pacote), celula("Valor", reais(p.totalCents), "num"),
          celula("Estado", p.status + (p.creditado ? " (creditado)" : " (sem crédito)")), celula("Detalhe", p.detalhe || ""));
        var acao = celula("", "");
        var motivo = el("input");
        motivo.type = "text";
        motivo.maxLength = 200;
        motivo.placeholder = "motivo";
        motivo.setAttribute("aria-label", "Motivo do estorno de " + p.usuario);
        var b = el("button", null, "Estornar");
        b.type = "button";
        b.addEventListener("click", function () {
          if (!motivo.value.trim()) { $("pagamentos-resumo").textContent = "Escreva o motivo do estorno."; motivo.focus(); return; }
          estornar(p, motivo, b);
        });
        acao.append(motivo, b);
        tr.append(acao);
        return tr;
      }));
      if (!estornos.length) linhaVazia($("pagamentos-estornos"), 7, "Nenhum estorno.");
      else $("pagamentos-estornos").replaceChildren.apply($("pagamentos-estornos"), estornos.map(function (e) {
        var tr = el("tr");
        tr.append(celula("Quando", new Date(e.quando * 1000).toLocaleString("pt-BR")), celula("Conta", e.usuario),
          celula("Tipo", { reembolso: "Reembolso", chargeback: "Chargeback", med: "MED (Pix)" }[e.tipo] || e.tipo),
          celula("Valor", reais(e.valorCents), "num"), celula("Diamantes tirados", String(e.diamantesTirados), "num"),
          celula("Dívida criada", String(e.divida), "num"), celula("Situação", e.desfeito ? "Desfeito (contestação ganha)" : "Valendo"));
        return tr;
      }));
      if (!devedores.length) linhaVazia($("pagamentos-devedores"), 2, "Nenhuma conta com dívida.");
      else $("pagamentos-devedores").replaceChildren.apply($("pagamentos-devedores"), devedores.map(function (c) {
        var tr = el("tr");
        tr.append(celula("Conta", c.usuario), celula("Dívida", String(c.divida), "num"));
        return tr;
      }));
    }).catch(function () { $("pagamentos-resumo").textContent = "Sem conexão com o servidor."; });
  }

  // ---------------------------------------------------------------- Abas
  var relatosCarregados = false;
  document.querySelectorAll(".abas [role=tab]").forEach(function (aba) {
    aba.addEventListener("click", function () {
      document.querySelectorAll(".abas [role=tab]").forEach(function (outra) {
        var ativa = outra === aba;
        outra.setAttribute("aria-selected", String(ativa));
        $(outra.dataset.painel).hidden = !ativa;
      });
      if (aba.id === "aba-relatos" && !relatosCarregados) { relatosCarregados = true; carregar(); }
      if (aba.id === "aba-online") atualizarOnline();
      if (aba.id === "aba-narrador") { atualizarNarrador(); atualizarReservas(); }
      if (aba.id === "aba-pagamentos") atualizarPagamentos();
      if (aba.id === "aba-herois") moduloHerois().then(function (m) { m.herois(); });
      if (aba.id === "aba-balanceamento") moduloHerois().then(function (m) { m.balanceamento(); });
    });
  });

  // Heróis e Balanceamento: o código só baixa quando uma das duas abas abre (admin-herois.js).
  var herois = null;
  function moduloHerois() {
    herois = herois || new Promise(function (resolve, reject) {
      window.PainelAdm = { api: api, el: el, data: data, duracao: duracao, haQuanto: haQuanto, celula: celula, abrirFichas: abrirFichas, restrito: restrito };
      var s = document.createElement("script");
      s.src = "/static/admin-herois.js?v=1";
      s.onload = function () { resolve(window.PainelAdmHerois); };
      s.onerror = function () { herois = null; reject(new Error("admin-herois.js")); };
      document.head.appendChild(s);
    });
    return herois.catch(function () {
      $("herois-resumo").textContent = $("balanceamento-resumo").textContent = "Sem conexão com o servidor.";
      return { herois: function () {}, balanceamento: function () {} };
    });
  }

  // Token antigo do localStorage: troca uma vez pelo cookie HttpOnly (o mesmo que o jogo faz).
  function migrarSessaoAntiga() {
    var antigo = "";
    try { antigo = localStorage.getItem("token") || ""; } catch (e) { antigo = ""; }
    if (!antigo) return Promise.resolve();
    return fetch("/api/sessao/cookie", { method: "POST", headers: { Authorization: "Bearer " + antigo } })
      .then(function (r) {
        if (r.ok || r.status === 401) localStorage.removeItem("token");
        if (r.ok) localStorage.setItem("sessao", "1");
      })
      .catch(function () { /* sem rede: tenta de novo na próxima visita */ });
  }

  if (!token) restrito();
  else migrarSessaoAntiga().then(carregarContas);
})();
