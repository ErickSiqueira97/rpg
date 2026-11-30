// Painel /admin. Usa o mesmo token do jogo (localStorage "token").
// Todo texto vindo dos jogadores entra por textContent, nunca como HTML.
(function () {
  "use strict";
  var token = "";
  try { token = localStorage.getItem("token") || ""; } catch (e) { token = ""; }

  var STATUS = [["novo", "Novo"], ["visto", "Visto"], ["resolvido", "Resolvido"]];
  var estado = { pagina: 1 };
  var $ = function (id) { return document.getElementById(id); };

  function api(caminho, opcoes) {
    opcoes = opcoes || {};
    var headers = { Accept: "application/json", Authorization: "Bearer " + token };
    if (opcoes.body) headers["Content-Type"] = "application/json";
    return fetch(caminho, {
      method: opcoes.method || "GET",
      headers: headers,
      body: opcoes.body ? JSON.stringify(opcoes.body) : undefined,
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (dados) { return { status: r.status, dados: dados }; });
    });
  }

  function restrito(motivo) {
    $("carregando").hidden = true;
    $("painel").hidden = true;
    $("restrito").hidden = false;
    if (motivo) $("restrito-motivo").textContent = motivo;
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
        if (res.status === 401 || res.status === 403) return restrito(res.dados.mensagem);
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
      if (res.status === 401) return restrito("Entre no jogo com uma conta de administração e volte aqui.");
      if (res.status === 403) return restrito();
      if (res.status !== 200) { $("resumo").textContent = res.dados.mensagem || "Erro ao carregar."; return; }
      var d = res.dados;
      $("carregando").hidden = true;
      $("restrito").hidden = true;
      $("painel").hidden = false;
      $("quem").textContent = "Admin: " + d.admin + " ·";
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

  if (!token) restrito("Entre no jogo com uma conta de administração e volte aqui.");
  else carregar();
})();
