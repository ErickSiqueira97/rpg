// Perfis (o seu, o de outro jogador e o de um herói): baixado só quando um perfil abre (static/duelos.js),
// para a primeira tela não carregar o que só o perfil usa. Usa api() e say() do app.js.
(function () {
  const $ = (sel) => document.querySelector(sel);
  const RARIDADES = { NORMAL: "Comum", RARA: "Rara", EPICA: "Épica", LENDARIA: "Lendária" };

  function quando(segundos) {
    if (!segundos) return "";
    return new Date(segundos * 1000).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  }

  function el(tag, props, filhos) {
    const node = document.createElement(tag);
    Object.assign(node, props || {});
    (filhos || []).forEach((f) => node.append(f));
    return node;
  }

  // ----------------------------------------------------------------- perfis
  // Registro em "stat tiles" (UX5-04, L1): ícone, número grande e rótulo pequeno, numa grade 3×2.
  // Cada tile é [ícone, rótulo, valor, nota opcional]; o <dl> segue com <dt>/<dd> dentro de um <div> por par.
  const ICONES_STAT = {
    calendario: "M5 6h14v14H5z M5 10h14 M9 4v4 M15 4v4",
    missao: "M12 3a9 9 0 1 0 0.01 0 M15.5 8.5l-2 5-5 2 2-5z",
    duelo: "M14.5 17.5 3 6V3h3l11.5 11.5 M13 19l6-6 M16 16l4 4 M14.5 6.5 18 3h3v3l-3.5 3.5 M5 14l4 4 M7 17l-3 3",
    vitoria: "M8 4h8v5a4 4 0 0 1-8 0z M8 6H5a3 3 0 0 0 3 4 M16 6h3a3 3 0 0 1-3 4 M12 13v4 M8 20h8 M9.5 17h5v3h-5z",
    ranque: "M12 3l7 4v5c0 4-3 7-7 9-4-2-7-5-7-9V7z M9 12l2 2 4-4",
    chama: "M12 21c-4 0-6-3-6-6 0-4 4-6 4-10 3 2 4 4 4 6 1-1 2-2 2-3 2 2 2 4 2 7 0 3-2 6-6 6z",
    guilda: "M4 20V9l8-5 8 5v11 M9 20v-6h6v6",
  };
  function iconeStat(nome) {
    const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    s.setAttribute("viewBox", "0 0 24 24");
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("class", "stat-icone");
    const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    p.setAttribute("d", ICONES_STAT[nome] || ICONES_STAT.missao);
    s.append(p);
    return s;
  }
  function numeros(dl, tiles) {
    dl.replaceChildren(...tiles.map(([icone, rotulo, valor, nota]) => {
      const dd = el("dd", { className: "stat-valor" }, [el("span", { className: "stat-numero", textContent: String(valor) })]);
      if (nota) dd.append(el("small", { className: "stat-nota", textContent: nota }));
      return el("div", { className: "stat-tile" }, [iconeStat(icone), el("dt", { className: "stat-rotulo", textContent: rotulo }), dd]);
    }));
  }

  // Anel de progresso da medalha (UX5-04, L1): o selo no meio e o anel com a fração feita.
  function anelMedalha(feito, alvo, letra) {
    const ns = "http://www.w3.org/2000/svg";
    const s = document.createElementNS(ns, "svg");
    s.setAttribute("viewBox", "0 0 48 48");
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("class", "medalha-anel");
    const fundo = document.createElementNS(ns, "circle");
    [["cx", 24], ["cy", 24], ["r", 21], ["class", "medalha-anel-fundo"]].forEach(([k, v]) => fundo.setAttribute(k, v));
    const arco = document.createElementNS(ns, "circle");
    const comp = 2 * Math.PI * 21;
    [["cx", 24], ["cy", 24], ["r", 21], ["class", "medalha-anel-cheio"], ["stroke-dasharray", comp.toFixed(2)],
      ["stroke-dashoffset", (comp * (1 - Math.min(1, feito / Math.max(1, alvo)))).toFixed(2)], ["transform", "rotate(-90 24 24)"]].forEach(([k, v]) => arco.setAttribute(k, v));
    const miolo = document.createElementNS(ns, "circle");
    [["cx", 24], ["cy", 24], ["r", 15], ["class", "medalha-miolo"]].forEach(([k, v]) => miolo.setAttribute(k, v));
    const txt = document.createElementNS(ns, "text");
    [["x", 24], ["y", 29.5], ["text-anchor", "middle"], ["class", "medalha-letra"]].forEach(([k, v]) => txt.setAttribute(k, v));
    txt.textContent = letra;
    s.append(fundo, arco, miolo, txt);
    return s;
  }
  function detalheConquista(a) {
    const alvo = Math.max(1, a.alvo || 1);
    const feito = Math.min(alvo, a.progresso || 0);
    const corpo = [el("p", { className: "medalha-det-descricao", textContent: a.descricao })];
    if (a.desbloqueada) corpo.push(el("p", { className: "muted", textContent: "Conquistada " + quando(a.em) + "." }));
    else {
      const barra = el("span", { className: "barra-vida medalha-barra" });
      barra.setAttribute("role", "img");
      barra.setAttribute("aria-label", feito + " de " + alvo);
      const cheio = el("span");
      cheio.style.width = Math.round((100 * feito) / alvo) + "%";
      barra.append(cheio);
      corpo.push(el("div", { className: "medalha-progresso" }, [barra, el("small", { className: "medalha-conta", textContent: feito + "/" + alvo })]));
    }
    if (window.rpgFolha) rpgFolha.abrir({ titulo: a.titulo, subtitulo: RARIDADES[a.raridade] || a.raridade, corpo, classe: "folha-medalha" });
  }

  // O herói principal da conta: o de nível mais alto; no empate, o mais novo (a mesma regra de app/amigos.py).
  function heroiPrincipal(personagens) {
    return (personagens || []).reduce((melhor, c) => (!melhor || (c.nivel || 1) >= (melhor.nivel || 1) ? c : melhor), null);
  }

  // Raça e corpo escolhem a gravura certa; sem foto nem gravura, o capuz (nunca o estudo) fora da Ficha.
  function identidade(c) {
    return { nome: c.nome, racaId: c.racaId, corpo: c.corpo, classeId: c.classeId, semEstudo: true };
  }

  // O nome do herói fica escrito no cabeçalho: o retrato pequeno não tem a placa da carta.
  function linhaDoHeroi(c) {
    let linha = $("#perfil-heroi");
    if (!linha) {
      linha = el("p", { id: "perfil-heroi", className: "perfil-heroi" });
      $("#perfil-nome").after(linha);
    }
    linha.textContent = c ? c.nome + " · nível " + (c.nivel || 1) : "";
    linha.hidden = !c;
  }

  async function perfil(usuario) {
    try {
      const p = await api(usuario ? "/api/perfil/" + encodeURIComponent(usuario) : "/api/perfil");
      const dialog = $("#perfil-dialog");
      dialog.dataset.moldura = p.moldura || "simples";
      $("#perfil-nome").textContent = p.usuario;
      $("#perfil-titulo").textContent = p.titulo || "Sem título";
      $("#perfil-bio").textContent = p.bio || (p.voce ? "Escreva uma bio em Editar perfil." : "");
      // Cartão 383: o rosto e o nome do perfil são os do herói principal, o mesmo dos Rankings e dos Amigos.
      const principal = heroiPrincipal(p.personagens);
      const fig = $("#perfil-retrato");
      if (window.rpgRetrato && principal) rpgRetrato.mostrar(fig, principal.retrato || null, identidade(principal));
      else fig.replaceChildren();
      linhaDoHeroi(principal);
      const e = p.estatisticas;
      numeros($("#perfil-estatisticas"), [
        ["missao", "Missões", e.missoesConcluidas],
        ["duelo", "Duelos", e.duelos, e.derrotas + (e.derrotas === 1 ? " derrota" : " derrotas")],
        ["vitoria", "Vitórias", e.vitorias],
        ["ranque", "Liga", p.ranqueada.divisao, p.ranqueada.temporada ? p.ranqueada.fragmentos + (p.ranqueada.fragmentos === 1 ? " Fragmento · " : " Fragmentos · ") + p.ranqueada.temporada : "Os outros rankings já valem"],
        ["chama", "Dias seguidos", e.diasSeguidos, "melhor: " + e.melhorSequencia],
        ["calendario", "Membro desde", new Date(p.membroDesde * 1000).toLocaleDateString("pt-BR", { month: "short", year: "numeric" }).replace(" de ", "/").replace(".", "")],
      ]);
      const conquistas = $("#perfil-conquistas");
      // Medalhas (UX-4): selo com a inicial, raridade na cor da borda e barra de progresso nas que faltam.
      const ganhas = p.conquistas.filter((a) => a.desbloqueada).length;
      $("#perfil-conquistas-conta").textContent = ganhas + " de " + p.conquistas.length;
      const ordenadas = p.conquistas.slice().sort((a, b) => Number(b.desbloqueada) - Number(a.desbloqueada)
        || (b.progresso || 0) / Math.max(1, b.alvo || 1) - (a.progresso || 0) / Math.max(1, a.alvo || 1));
      // Grade de medalhas (UX5-04, L1): 3 por linha no celular, 5 ou 6 no computador; o detalhe abre na folha.
      conquistas.replaceChildren(...ordenadas.map((a) => {
        const li = el("li", { className: "medalha-item" });
        li.dataset.raridade = a.raridade;
        li.dataset.desbloqueada = a.desbloqueada ? "true" : "false";
        const alvo = Math.max(1, a.alvo || 1);
        const feito = a.desbloqueada ? alvo : Math.min(alvo, a.progresso || 0);
        const b = el("button", { type: "button", className: "medalha-tile" });
        b.setAttribute("aria-label", a.titulo + ", " + (RARIDADES[a.raridade] || a.raridade) + (a.desbloqueada ? ", conquistada" : ", " + feito + " de " + alvo));
        b.append(anelMedalha(feito, alvo, a.desbloqueada ? (a.titulo || "?").charAt(0) : (a.progresso ? Math.round((100 * feito) / alvo) + "%" : "?")),
          el("span", { className: "medalha-nome", textContent: a.titulo }));
        b.addEventListener("click", () => detalheConquista(a));
        li.append(b);
        return li;
      }));
      const lista = $("#perfil-personagens");
      lista.replaceChildren(...(p.personagens || []).map((c) => {
        const botao = el("button", { type: "button", className: "botao-contorno", textContent: (c.rotulo || c.nome) + " · " + c.arquetipo + " · nível " + c.nivel });
        botao.addEventListener("click", () => perfilPersonagem(c.id));
        return el("li", {}, [botao]);
      }));
      const form = $("#perfil-editar");
      // Editar perfil em aba própria (UX-4): só aparece no seu perfil; abre sempre na aba Perfil.
      $("#perfil-abas").hidden = !p.voce;
      if (!dialog.open || !p.voce) abaPerfil("ver");
      if (p.voce && p.opcoes) {
        $("#perfil-campo-titulo").replaceChildren(el("option", { value: "", textContent: "Sem título" }), ...p.opcoes.titulos.map((t) => el("option", { value: t.id, textContent: t.titulo })));
        $("#perfil-campo-titulo").value = p.tituloId || "";
        const nomes = { simples: "Simples", ouro: "Dourada (5 conquistas)", carmim: "Carmim (vitória ranqueada)" };
        $("#perfil-campo-moldura").replaceChildren(...p.opcoes.molduras.map((m) => el("option", { value: m, textContent: nomes[m] || m })));
        $("#perfil-campo-moldura").value = p.moldura;
        $("#perfil-campo-bio").value = p.bio || "";
        campoEmail();
      }
      if (!dialog.open) dialog.showModal();
    } catch (error) {
      say(error.message);
    }
  }

  function registroDoHeroi(dl, c) {
    const e = c.estatisticas;
    numeros(dl, [
      ["missao", "Missões", e.missoesConcluidas, e.semLuta ? e.semLuta + " sem lutar" : ""],
      ["duelo", "Duelos", e.duelos, e.vitorias + " V · " + e.derrotas + " D"],
      ["vitoria", "Ranqueadas", e.vitoriasRanqueadas, "vitórias"],
      ["guilda", "Guilda", (c.guilda && c.guilda.rank) || "—", (c.guilda && c.guilda.rank) ? "rank" : "sem rank"],
    ]);
  }

  // Herói sentado na sala de espera da mesa: a ficha na folha, com o que a mesa já mostra (nome, classe, retrato) e o
  // que o perfil público do herói já conta (nível, conceito e registro). As ações do assento ficam embaixo.
  async function heroiDaMesa(j, papel, acoes) {
    const fig = el("figure", { className: "retrato retrato-pequeno" });
    if (window.rpgRetrato) rpgRetrato.mostrar(fig, j.retrato || null, { nome: j.nome, racaId: j.racaId, corpo: j.corpo });
    const conceito = el("p", { className: "heroi-mesa-conceito" });
    const registro = el("dl", { className: "stat-tiles" });
    const dialogo = rpgFolha.abrir({ titulo: j.nome, subtitulo: j.classe || "", classe: "folha-heroi", corpo: [
      el("div", { className: "heroi-mesa" }, [fig, el("div", {}, [
        el("p", { textContent: "Jogador: " + j.usuario + (papel ? " · " + papel : "") }), conceito])]),
      registro, acoes.length ? el("div", { className: "saguao-botoes" }, acoes) : null] });
    try {
      const { personagens } = await api("/api/perfil/" + encodeURIComponent(j.usuario));
      // A mesa não manda o id do herói dos outros. Dois heróis de mesmo nome na conta: melhor não mostrar o errado.
      const iguais = (personagens || []).filter((c) => (j.personagemId ? c.id === j.personagemId : c.nome === j.nome));
      if (iguais.length !== 1) return;
      const c = await api("/api/personagens/" + iguais[0].id + "/perfil");
      if (!registro.isConnected) return;  // a folha já mostra outra coisa
      const sub = dialogo.querySelector(".folha-baixo-sub");
      sub.textContent = [j.classe || c.arquetipo, c.subclasse, "nível " + c.nivel].filter(Boolean).join(" · ");
      sub.hidden = false;
      conceito.textContent = c.conceito || "";
      registroDoHeroi(registro, c);
    } catch (error) {
      say(error.message);
    }
  }

  async function perfilPersonagem(id) {
    try {
      const c = await api("/api/personagens/" + id + "/perfil");
      $("#pp-nome").textContent = c.nome;
      $("#pp-identidade").textContent = [c.arquetipo, c.subclasse, "nível " + c.nivel].filter(Boolean).join(" · ");
      $("#pp-conceito").textContent = c.conceito || "";
      $("#pp-dono").textContent = "Jogador: " + c.dono;
      $("#pp-dono").onclick = () => { $("#personagem-perfil-dialog").close(); perfil(c.dono); };
      if (window.rpgRetrato) rpgRetrato.mostrar($("#pp-retrato"), c.retrato || null, identidade(c));
      registroDoHeroi($("#pp-estatisticas"), c);
      const cronica = (c.guilda && c.guilda.cronica) || [];
      $("#pp-cronica").replaceChildren(...cronica.map((texto) => el("li", { textContent: texto })));
      $("#pp-cronica-secao").hidden = !cronica.length;
      if (window.rpgCasaCarregar) rpgCasaCarregar().then((casa) => casa.porta(id, $("#pp-cronica-secao"))).catch(() => {});
      const dialog = $("#personagem-perfil-dialog");
      if (!dialog.open) dialog.showModal();
    } catch (error) {
      say(error.message);
    }
  }

  // Abas do seu perfil: Perfil, Bestiário (C1) e Editar perfil.
  const ABAS_PERFIL = { ver: ["#perfil-tab-ver", "#perfil-painel-ver"], bestiario: ["#perfil-tab-bestiario", "#perfil-bestiario"],
    editar: ["#perfil-tab-editar", "#perfil-editar"] };
  function abaPerfil(qual) {
    Object.entries(ABAS_PERFIL).forEach(([nome, [aba, painel]]) => {
      $(aba).setAttribute("aria-selected", nome === qual ? "true" : "false");
      $(painel).hidden = nome !== qual;
    });
    if (qual === "bestiario" && window.rpgCarregarTardio) rpgCarregarTardio("/static/bestiario.js?v=2").then(() => rpgBestiario.carregar()).catch(() => {});
  }
  Object.keys(ABAS_PERFIL).forEach((nome) => $(ABAS_PERFIL[nome][0]).addEventListener("click", () => abaPerfil(nome)));

  // Cartão 369: e-mail opcional para recuperar a senha, no Editar perfil. Pôr ou trocar pede a senha atual
  // (o servidor confere); apagar o campo tira o e-mail da conta. Os campos nascem aqui, não no index.html (peso).
  let emailSalvo = null;
  function campoEmail() {
    const form = $("#perfil-editar");
    if (!$("#perfil-campo-email")) {
      const email = el("input", { id: "perfil-campo-email", type: "email", maxLength: 254, autocomplete: "email", autocapitalize: "none", spellcheck: false });
      const senha = el("input", { id: "perfil-campo-senha", type: "password", maxLength: 72, autocomplete: "current-password" });
      const linhaSenha = [el("label", { htmlFor: "perfil-campo-senha", textContent: "Sua senha atual (para pôr ou trocar o e-mail)" }), senha];
      email.addEventListener("input", () => {
        const pede = email.value.trim() !== "" && email.value.trim().toLowerCase() !== (emailSalvo || "");
        linhaSenha.forEach((n) => { n.hidden = !pede; });
      });
      linhaSenha.forEach((n) => { n.hidden = true; });
      form.querySelector("[type=submit]").before(
        el("label", { htmlFor: "perfil-campo-email", textContent: "E-mail para recuperar a senha (opcional)" }), email,
        el("p", { className: "muted", textContent: "Só para mandar o código se você esquecer a senha. Nunca aparece no perfil." }),
        ...linhaSenha);
    }
    api("/api/eu/email").then((r) => {
      emailSalvo = r.email;
      $("#perfil-campo-email").value = r.email || "";
      $("#perfil-campo-email").dispatchEvent(new Event("input"));
    }).catch(() => {});
  }

  async function salvarEmail() {
    const email = $("#perfil-campo-email") ? $("#perfil-campo-email").value.trim() : (emailSalvo || "");
    if (email.toLowerCase() === (emailSalvo || "")) return;
    const r = await api("/api/eu/email", { method: "POST", body: JSON.stringify({ email, senha: $("#perfil-campo-senha").value }) });
    emailSalvo = r.email;
    $("#perfil-campo-senha").value = "";
  }

  $("#perfil-editar").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await salvarEmail();
      await api("/api/perfil", {
        method: "POST",
        body: JSON.stringify({ titulo: $("#perfil-campo-titulo").value || null, moldura: $("#perfil-campo-moldura").value, bio: $("#perfil-campo-bio").value }),
      });
      say("Perfil salvo.");
      await perfil();
    } catch (error) {
      say(error.message);
    }
  });
  $("#perfil-fechar").addEventListener("click", () => $("#perfil-dialog").close());
  $("#pp-fechar").addEventListener("click", () => $("#personagem-perfil-dialog").close());

  window.rpgPerfis = { perfil, perfilPersonagem, heroiDaMesa };
})();
