// Amigos (aba Amigos do lobby), aviso discreto de pedidos/convites e "Sua mesa em grupo está rolando".
// Usa api(), say() e rpgConfirmar() do app.js e rpgGrupo do grupo.js. Sem notificação push: o contador
// é consultado a cada 45 s enquanto o lobby está aberto e visível.
(function () {
  const $ = (sel) => document.querySelector(sel);
  const INTERVALO = 45000;
  const STATUS_CLASSE = { em_campanha: "campanha", em_missao: "missao", online: "online", offline: "offline" };
  let ultimo = null;
  let carregando = null;

  function el(tag, props, filhos) {
    const n = document.createElement(tag);
    Object.assign(n, props || {});
    (filhos || []).forEach((f) => f && n.append(f));
    return n;
  }
  function botao(texto, aoClicar, classe) {
    const b = el("button", { type: "button", textContent: texto, className: classe || "botao-contorno" });
    b.addEventListener("click", async () => {
      b.disabled = true;
      try { await aoClicar(); } catch (erro) { say(erro.message); } finally { b.disabled = false; }
    });
    return b;
  }
  const post = (caminho, corpo) => api(caminho, { method: "POST", body: JSON.stringify(corpo || {}) });

  // ------------------------------------------------------------------ lista
  function linhaHeroi(h) {
    if (!h) return "Ainda sem herói";
    const tipo = [h.raca, h.arquetipo].filter(Boolean).join(" ");
    return h.nome + (tipo ? " · " + tipo : "") + " · nível " + h.nivel;
  }

  function selo(a) {
    // Cartão 349: o amigo sentado numa sala pública aparece "Em sala" com a missão (a sala privada nunca aparece).
    if (a.sala) return el("span", { className: "amigo-status amigo-campanha", textContent: "Em sala · " + a.sala.titulo });
    return el("span", { className: "amigo-status amigo-" + (STATUS_CLASSE[a.status] || "offline"), textContent: a.statusRotulo });
  }

  // "Pedir pra entrar" (cartão 349): o pedido chega ao anfitrião no saguão; aqui só se espera a resposta, com aviso
  // discreto. Aceito, a sala abre sozinha, sem link.
  const pedindo = new Set(); // salas com pedido seu esperando resposta
  const avisar = (texto, tipo) => (window.rpgAviso ? rpgAviso.mostrar(texto, tipo) : say(texto));
  function botaoPedir(sala) {
    if (sala.voce) return botao("Ir para a sala", () => window.rpgGrupo && rpgGrupo.abrir(sala.id), "botao-contorno");
    if (sala.cheia || pedindo.has(sala.id)) {
      return el("button", { type: "button", className: "botao-contorno", disabled: true, textContent: sala.cheia ? "Sala cheia" : "Pedido enviado" });
    }
    return botao("Pedir pra entrar", async () => {
      const d = await post("/api/grupos/" + sala.id + "/pedir");
      pedindo.add(sala.id);
      avisar("Pedido enviado. O anfitrião tem " + Math.max(1, Math.round(d.segundos / 60)) + " min para responder.");
      if (ultimo) desenhar(ultimo);
      const vez = setInterval(async () => {
        let r;
        try { r = await api("/api/grupos/" + sala.id + "/pedido"); } catch (e) { r = { estado: "erro" }; }
        if (r.estado === "pendente") return;
        clearInterval(vez);
        pedindo.delete(sala.id);
        if (r.estado === "aceito" && window.rpgGrupo) { await rpgGrupo.abrir(sala.id); avisar("Pedido aceito: você entrou na sala."); }
        else avisar(r.mensagem || "O pedido não foi aceito.");
        carregar().catch(() => {});
      }, 4000);
    }, "botao-selo");
  }

  function cartaoAmigo(a) {
    const li = el("li", { className: "amigo-cartao" + (a.online ? " amigo-online" : "") });
    if (window.rpgRetrato && rpgRetrato.avatar) li.append(rpgRetrato.avatar(a.heroi, a.status));
    const info = el("div", { className: "amigo-info" }, [
      el("p", { className: "amigo-nome" }, [el("strong", { textContent: a.usuario }), document.createTextNode(" "), selo(a)]),
      el("p", { className: "muted amigo-heroi", textContent: linhaHeroi(a.heroi) }),
    ]);
    const mais = el("details", { className: "amigo-mais" });
    mais.append(el("summary", { className: "botao-icone", textContent: "⋯", title: "Mais opções", ariaLabel: "Mais opções" }),
      botao("Desfazer amizade", async () => {
        const ok = await rpgConfirmar({ titulo: "Desfazer amizade?", texto: "Você e " + a.usuario + " deixam de ser amigos. Dá para mandar outro pedido depois.",
          confirmar: "Desfazer", cancelar: "Voltar" });
        if (!ok) return;
        say((await post("/api/amigos/desfazer", { usuario: a.usuario })).mensagem);
        await carregar();
      }, "botao-contorno"),
      botaoBloquear(a.usuario));
    if (a.sala) li.append(info, el("div", { className: "amigo-botoes" }, [botaoPedir(a.sala)]), mais);
    else li.append(info, mais);
    return li;
  }

  function botaoBloquear(usuario) {
    return botao("Bloquear", async () => {
      const ok = await rpgConfirmar({ titulo: "Bloquear " + usuario + "?",
        texto: "A amizade e os pedidos somem, e essa pessoa não consegue mais te mandar pedido nem convite de campanha.",
        confirmar: "Bloquear", cancelar: "Voltar" });
      if (!ok) return;
      say((await post("/api/amigos/bloquear", { usuario })).mensagem);
      await carregar();
    }, "botao-contorno");
  }

  function linhaSimples(texto, botoes, sub) {
    return el("li", { className: "amigo-cartao" }, [
      el("div", { className: "amigo-info" }, [el("p", { className: "amigo-nome" }, [el("strong", { textContent: texto })]),
        sub ? el("p", { className: "muted", textContent: sub }) : null]),
      el("div", { className: "amigo-botoes" }, botoes),
    ]);
  }

  function desenhar(d) {
    ultimo = d;
    $("#amigos-qtd").textContent = d.amigos.length ? "(" + d.amigos.length + " de " + d.limites.amigos + ")" : "";
    $("#amigos-lista").replaceChildren(...d.amigos.map(cartaoAmigo));
    $("#amigos-vazio").hidden = d.amigos.length > 0;
    $("#amigos-recebidos-caixa").hidden = !d.recebidos.length;
    $("#amigos-recebidos").replaceChildren(...d.recebidos.map((p) => linhaSimples(p.usuario, [
      botao("Aceitar", async () => { say((await post("/api/amigos/pedidos/" + p.id + "/aceitar")).mensagem); await atualizarTudo(); }, "botao-selo"),
      botao("Recusar", async () => { await post("/api/amigos/pedidos/" + p.id + "/recusar"); await atualizarTudo(); }, "botao-contorno"),
      botaoBloquear(p.usuario),
    ], "quer ser seu amigo")));
    $("#amigos-enviados-caixa").hidden = !d.enviados.length;
    $("#amigos-enviados").replaceChildren(...d.enviados.map((p) => linhaSimples(p.usuario, [
      botao("Cancelar", async () => { await post("/api/amigos/pedidos/" + p.id + "/cancelar"); await carregar(); }, "botao-contorno"),
    ], "esperando resposta")));
    $("#amigos-junto-caixa").hidden = !d.jogaramJunto.length;
    $("#amigos-junto").replaceChildren(...d.jogaramJunto.map((j) => linhaSimples(j.usuario, [botaoAdicionar(j.usuario, j.relacao, carregar)])));
    $("#amigos-bloqueados-caixa").hidden = !d.bloqueados.length;
    $("#amigos-bloqueados").replaceChildren(...d.bloqueados.map((u) => linhaSimples(u, [
      botao("Desbloquear", async () => { await post("/api/amigos/desbloquear", { usuario: u }); await carregar(); }, "botao-contorno"),
    ])));
  }

  // "Adicionar amigo" (fim da campanha, saguão e "Jogaram com você").
  function botaoAdicionar(usuario, relacao, depois) {
    if (relacao === "enviado") return el("span", { className: "muted", textContent: "Pedido enviado" });
    if (relacao === "amigo") return el("span", { className: "muted", textContent: "Amigos" });
    return botao(relacao === "recebido" ? "Aceitar amizade" : "Adicionar amigo", async () => {
      say((await post("/api/amigos/pedidos", { usuario })).mensagem);
      if (depois) await depois();
      avisos();
    });
  }

  async function carregar() {
    if (carregando) return carregando;
    carregando = api("/api/amigos").then((d) => { desenhar(d); return d; }).finally(() => { carregando = null; });
    return carregando;
  }

  async function atualizarTudo() {
    await carregar();
    await avisos();
  }

  // Amigos para o convite de 1 clique no saguão (online primeiro, como a lista já vem).
  let cache = { em: 0, amigos: [] };
  async function paraConvite() {
    if (Date.now() - cache.em < 20000) return cache.amigos;
    const d = await api("/api/amigos");
    cache = { em: Date.now(), amigos: d.amigos };
    return d.amigos;
  }

  // ------------------------------------------------------------------ aviso do lobby e reconexão
  let pedidoDeAvisos = 0; // só a resposta do pedido mais novo pinta: a volta de 45 s que saiu antes de um Sair não reacende o banner
  async function avisos() {
    if ($("#lobby").hidden) return null;
    const meu = ++pedidoDeAvisos;
    let d;
    try { d = await api("/api/amigos/avisos"); } catch (e) { return null; }
    if (meu !== pedidoDeAvisos) return null;
    const cont = document.querySelector('[data-contador="amigos"]');
    if (cont) {
      cont.textContent = String(d.total);
      cont.hidden = !d.total;
      cont.dataset.urgente = "true"; // pedido e convite pedem resposta sua
      cont.setAttribute("aria-label", d.pedidos + (d.pedidos === 1 ? " pedido" : " pedidos") + " de amizade e " + d.convites + (d.convites === 1 ? " convite" : " convites") + " para mesa");
    }
    const conv = $("#amigos-convites");
    conv.hidden = !d.convites;
    $("#amigos-convites-texto").textContent = d.convites === 1 ? "Você tem 1 convite para uma mesa." : "Você tem " + d.convites + " convites para mesas.";
    const rolando = $("#campanha-rolando");
    rolando.hidden = !d.campanha;
    if (d.campanha) {
      $("#campanha-rolando-titulo").textContent = "“" + d.campanha.titulo + "”";
      rolando.dataset.id = d.campanha.id;
    }
    return d;
  }

  $("#campanha-rolando-voltar").addEventListener("click", () => {
    const id = $("#campanha-rolando").dataset.id;
    if (id && window.rpgGrupo) rpgGrupo.abrir(id).catch((erro) => say(erro.message));
  });
  $("#amigos-ver-convites").addEventListener("click", () => {
    irParaAventuras(null, "andamento");
    if (window.rpgGrupo) rpgGrupo.carregar().catch(() => {});
  });

  // ------------------------------------------------------------------ formulários
  $("#amigos-form").addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const campo = $("#amigos-nome");
    const nome = campo.value.trim();
    if (!nome) { say("Digite o nome de usuário de quem você quer adicionar."); campo.focus(); return; }
    try {
      say((await post("/api/amigos/pedidos", { usuario: nome })).mensagem);
      campo.value = "";
      await carregar();
    } catch (erro) { say(erro.message); }
  });

  // Entrar numa sala pelo link (/?sala=<token>): a mesa em grupo ou, quando houver, a sala de duelo.
  // Quem não está logado entra primeiro; o token espera na URL. Não existe mais código digitado.
  async function entrarPorLink(token) {
    const d = await post("/api/salas/entrar", { token });
    if (d.sala === "mesa") {
      if (window.rpgGrupo) await rpgGrupo.abrir(d.id);
      // O servidor já senta com um herói que serve para a aventura (troca no saguão até começar).
      say("Você entrou na sala." + (d.meuEstado === "aceito" ? " Dá para trocar o herói até começar." : " Escolha o herói."));
    }
    return d;
  }

  function tokenDaUrl() {
    try { return (new URLSearchParams(location.search).get("sala") || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 64); } catch (e) { return ""; }
  }
  function limparUrl() {
    try {
      const url = new URL(location.href);
      url.searchParams.delete("sala");
      history.replaceState(null, "", url.pathname + (url.search || "") + url.hash);
    } catch (e) { /* sem history: fica na URL */ }
  }
  let tokenPendente = tokenDaUrl();

  function aoAbrirLobby() {
    if ($("#lobby").hidden) return;
    avisos();
    if (document.querySelector("#tela-tab-amigos[aria-selected=true]")) carregar().catch(() => {});
    if (tokenPendente) {
      const token = tokenPendente;
      tokenPendente = "";
      limparUrl();
      // Link vencido, sala que começou ou fechou: o aviso diz o porquê, sem entrar.
      entrarPorLink(token).catch(async (erro) => {
        if (!["link", "link_vencido", "link_fechou", "link_comecou"].includes(erro.data?.codigo)) {
          if (window.rpgAviso) rpgAviso.mostrar(erro.message, "erro");
          else say(erro.message);
          return;
        }
        const ver = await rpgConfirmar({
          titulo: "Não foi possível entrar pelo link",
          texto: erro.message + " Se você já recebeu um convite pelo nome, abra Em andamento. Senão, peça ao anfitrião para convidar de novo.",
          confirmar: "Ver meus convites", cancelar: "Voltar ao jogo",
        });
        if (ver) $("#amigos-ver-convites").click();
      });
    }
  }
  new MutationObserver(aoAbrirLobby).observe($("#lobby"), { attributes: true, attributeFilter: ["hidden"] });
  // Cartão 325: a lista de mesas da conta chegou de novo (Abandonar ou Sair da mesa em Aventuras, Recusar, a volta da
  // mesa). O banner "Sua mesa em grupo está rolando" e o contador de convites são a mesma conta do servidor: conferem
  // na hora, e quem saiu da mesa não fica com um "Voltar para a mesa" que não leva a lugar nenhum.
  document.addEventListener("rpg:mesas", () => { avisos(); });
  setInterval(() => { if (document.visibilityState === "visible") avisos(); }, INTERVALO);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") avisos(); });
  $("#tela-tab-amigos").addEventListener("click", () => atualizarTudo().catch((erro) => say(erro.message)));
  aoAbrirLobby();

  window.rpgAmigos = { carregar, avisos, paraConvite, botaoAdicionar, entrarPorLink, ultimo: () => ultimo };
})();
