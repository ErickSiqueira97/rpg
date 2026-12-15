// Abas Heróis e Balanceamento do painel ADM. Só baixa quando uma delas abre (ver moduloHerois em admin.js).
// Tudo é só leitura: lista os heróis com os alertas de progressão e as médias por classe, raça e faixa.
(function () {
  "use strict";

  var P = window.PainelAdm;
  var $ = function (id) { return document.getElementById(id); };
  var el = P.el;
  var celula = P.celula;
  var ABREV = { forca: "FOR", agilidade: "AGI", vigor: "VIG", percepcao: "PER", intelecto: "INT", essencia: "ESS" };
  var VITORIAS_MIN = 35, VITORIAS_MAX = 65, LUTAS_MIN = 20;

  // ---------------------------------------------------------------- Heróis

  var estado = { pagina: 1, carregado: false, pedido: 0 };

  function preencherOpcoes(select, itens) {
    var atual = select.value;
    var primeira = select.options[0];
    select.replaceChildren(primeira);
    itens.forEach(function (it) {
      var o = el("option", null, it.nome);
      o.value = it.id;
      select.appendChild(o);
    });
    select.value = atual;
    if (select.value !== atual) select.value = "";
  }

  function textoRitmo(r) {
    if (!r || !r.base) return "Ainda não há heróis suficientes com tempo ou ações para comparar o ritmo de subida.";
    var unidade = r.base === "tempo" ? " níveis por hora de aventura" : " níveis a cada 100 ações";
    return "Ritmo típico: " + String(r.mediana).replace(".", ",") + unidade + " (mediana de " + r.herois + " heróis).";
  }

  function linhaHeroi(h, agora) {
    var tr = document.createElement("tr");
    var nome = celula("Herói", null, "nome-celula");
    nome.appendChild(el("strong", null, h.nome));
    nome.appendChild(el("span", "muted", " · conta " + h.conta + (h.contaTeste ? " (teste)" : "")));
    tr.appendChild(nome);
    tr.appendChild(celula("Classe e raça", h.classe + (h.subclasse ? " (" + h.subclasse + ")" : "") + " · " + h.raca));
    tr.appendChild(celula("Nível", h.nivel + (h.rank ? " · rank " + h.rank : ""), "num"));
    tr.appendChild(celula("PV / CA", h.vidaMax + " / " + h.ca, "num"));
    tr.appendChild(celula("Tempo em aventuras", h.segundos ? P.duracao(h.segundos) : "—", "num"));
    tr.appendChild(celula("Ações", String(h.acoes), "num"));
    tr.appendChild(celula("Criado", h.criadoEm ? P.haQuanto(h.criadoEm, agora) : "—"));
    var alertas = celula("Alertas", null, h.alertas.length ? "alertas-celula" : null);
    if (h.alertas.length) {
      var ul = el("ul", "lista-alertas");
      h.alertas.forEach(function (a) { ul.appendChild(el("li", null, a)); });
      alertas.appendChild(ul);
    } else {
      alertas.textContent = "—";
    }
    tr.appendChild(alertas);
    var ficha = celula("Ficha");
    var btn = el("button", "ver-ficha", "Ver ficha");
    btn.type = "button";
    btn.addEventListener("click", function () { P.abrirFichas(h.conta, btn, h.nome); });
    ficha.appendChild(btn);
    tr.appendChild(ficha);
    return tr;
  }

  function consulta() {
    var ordem = $("herois-ordem").value.split(":");
    var q = new URLSearchParams({
      ordem: ordem[0], direcao: ordem[1], pagina: String(estado.pagina),
      ocultarTeste: $("herois-ocultar-teste").checked ? "1" : "0",
    });
    var busca = $("herois-busca").value.trim();
    if (busca) q.set("busca", busca);
    ["classe", "raca", "faixa"].forEach(function (k) {
      var v = $("herois-" + k).value;
      if (v) q.set(k, v);
    });
    if ($("herois-alertas").checked) q.set("soAlertas", "1");
    return q.toString();
  }

  function herois() {
    var pedido = ++estado.pedido;
    $("herois-resumo").textContent = "Carregando…";
    return P.api("/api/admin/herois?" + consulta()).then(function (res) {
      if (pedido !== estado.pedido) return;
      if (res.status === 401 || res.status === 403) return P.restrito();
      if (res.status !== 200) { $("herois-resumo").textContent = res.dados.mensagem || "Erro ao carregar."; return; }
      var d = res.dados;
      estado.carregado = true;
      preencherOpcoes($("herois-classe"), d.opcoes.classes);
      preencherOpcoes($("herois-raca"), d.opcoes.racas);
      preencherOpcoes($("herois-faixa"), d.opcoes.faixas.map(function (f) { return { id: f, nome: "Rank " + f }; }));
      var agora = Date.now() / 1000;
      var corpo = $("herois");
      corpo.replaceChildren();
      d.herois.forEach(function (h) { corpo.appendChild(linhaHeroi(h, agora)); });
      if (!d.herois.length) {
        var tr = document.createElement("tr");
        var td = el("td", "resumo", "Nenhum herói com esses filtros.");
        td.colSpan = 9;
        tr.appendChild(td);
        corpo.appendChild(tr);
      }
      $("herois-resumo").textContent = d.total + (d.total === 1 ? " herói" : " heróis") + " · "
        + d.comAlerta + " com alerta no total · " + textoRitmo(d.ritmo);
      $("herois-paginacao").hidden = d.paginas <= 1;
      $("herois-pagina").textContent = "Página " + d.pagina + " de " + d.paginas;
      $("herois-anterior").disabled = d.pagina <= 1;
      $("herois-proxima").disabled = d.pagina >= d.paginas;
    }).catch(function () {
      if (pedido === estado.pedido) $("herois-resumo").textContent = "Sem conexão com o servidor.";
    });
  }

  function recomecar() { estado.pagina = 1; herois(); }

  var espera = null;
  $("herois-busca").addEventListener("input", function () {
    clearTimeout(espera);
    espera = setTimeout(recomecar, 300);
  });
  $("herois-filtros").addEventListener("submit", function (e) { e.preventDefault(); recomecar(); });
  ["herois-classe", "herois-raca", "herois-faixa", "herois-ordem", "herois-alertas", "herois-ocultar-teste"].forEach(function (id) {
    $(id).addEventListener("change", recomecar);
  });
  $("herois-anterior").addEventListener("click", function () { if (estado.pagina > 1) { estado.pagina--; herois(); } });
  $("herois-proxima").addEventListener("click", function () { estado.pagina++; herois(); });

  // ---------------------------------------------------------------- Balanceamento

  function numero(v) { return v == null ? "—" : String(v).replace(".", ","); }

  function tabelaGrupo(tabela, titulo, linhas, atributos, comLutas) {
    var cab = [titulo, "Heróis", "Nível médio", "PV médio", "PV/nível", "CA média", "Atributos médios", "Horas médias", "Ações médias", "Com alerta"];
    if (comLutas) cab = cab.concat(["Lutas de treino", "Vitórias"]);
    var thead = document.createElement("thead");
    var trh = document.createElement("tr");
    cab.forEach(function (c, i) {
      var th = el("th", i > 0 && c !== "Atributos médios" ? "num" : null, c);
      th.scope = "col";
      trh.appendChild(th);
    });
    thead.appendChild(trh);
    var tbody = document.createElement("tbody");
    linhas.forEach(function (l) {
      var tr = document.createElement("tr");
      tr.appendChild(celula(titulo, l.nome, "nome-celula"));
      tr.appendChild(celula("Heróis", String(l.herois), "num"));
      tr.appendChild(celula("Nível médio", numero(l.nivelMedio), "num"));
      tr.appendChild(celula("PV médio", numero(l.vidaMaxMedia), "num"));
      tr.appendChild(celula("PV/nível", numero(l.vidaPorNivel), "num"));
      tr.appendChild(celula("CA média", numero(l.caMedia), "num"));
      tr.appendChild(celula("Atributos médios", atributos.map(function (a) {
        return (ABREV[a.id] || a.nome) + " " + numero(l.atributos[a.id]);
      }).join(" · ")));
      tr.appendChild(celula("Horas médias", numero(l.horasMedia), "num"));
      tr.appendChild(celula("Ações médias", numero(l.acoesMedia), "num"));
      tr.appendChild(celula("Com alerta", String(l.comAlerta), "num"));
      if (comLutas) {
        tr.appendChild(celula("Lutas de treino", String(l.lutas), "num"));
        var pct = l.vitoriasPct;
        var fora = pct != null && l.lutas >= LUTAS_MIN && (pct < VITORIAS_MIN || pct > VITORIAS_MAX);
        tr.appendChild(celula("Vitórias", pct == null ? "—" : pct + "%", "num" + (fora ? " fora-faixa" : "")));
      }
      tbody.appendChild(tr);
    });
    if (!linhas.length) {
      var tr = document.createElement("tr");
      var td = el("td", "resumo", "Nenhum herói ainda.");
      td.colSpan = cab.length;
      tr.appendChild(td);
      tbody.appendChild(tr);
    }
    tabela.replaceChildren(thead, tbody);
  }

  var pedidoBalanco = 0;
  function balanceamento() {
    var pedido = ++pedidoBalanco;
    $("balanceamento-resumo").textContent = "Carregando…";
    var oculta = $("balanceamento-ocultar-teste").checked ? "1" : "0";
    return P.api("/api/admin/balanceamento?ocultarTeste=" + oculta).then(function (res) {
      if (pedido !== pedidoBalanco) return;
      if (res.status === 401 || res.status === 403) return P.restrito();
      if (res.status !== 200) { $("balanceamento-resumo").textContent = res.dados.mensagem || "Erro ao carregar."; return; }
      var d = res.dados;
      $("balanceamento-resumo").textContent = d.herois + (d.herois === 1 ? " herói" : " heróis") + " na conta. " + textoRitmo(d.ritmo);
      tabelaGrupo($("balanceamento-classe"), "Classe", d.porClasse, d.atributos, true);
      tabelaGrupo($("balanceamento-raca"), "Raça", d.porRaca, d.atributos, true);
      tabelaGrupo($("balanceamento-faixa"), "Faixa", d.porFaixa, d.atributos, false);
    }).catch(function () {
      if (pedido === pedidoBalanco) $("balanceamento-resumo").textContent = "Sem conexão com o servidor.";
    });
  }

  $("balanceamento-ocultar-teste").addEventListener("change", balanceamento);

  window.PainelAdmHerois = { herois: herois, balanceamento: balanceamento };
})();
