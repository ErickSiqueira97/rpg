// HUD enxuto da missão (Missão 13 do Astra, item 15 do Samuel; docs/fases/fase-hud-missao.md).
// Dentro da missão — solo e mesa em grupo, o MESMO componente — o topo permanente mostra só a barra de PV e a de XP
// do herói, com voltar à esquerda e "⋯" à direita. Saldo, turnos, sininho, avatar e nome saem do topo da missão.
// Fora do HUD, separado dele: a faixa contextual (combate: alvo, barra do inimigo, iniciativa e rodada; diálogo: o
// NPC), o PE junto da ação, o menu "⋯" (painel inferior no celular, lateral no computador) e o caso dos turnos.
//
// Baixado à parte (não pesa na primeira tela): o app.js e o grupo.js chamam window.rpgCarregarHudMissao(). O modo
// liga pelo CSS (static/hud-missao.css): #jogo à vista ou #grupo-mesa[data-em-jogo] à vista. Os botões antigos do
// topo continuam no DOM, escondidos: o HUD e o menu disparam os mesmos botões, então nenhum fluxo é reescrito.
//
// A tela só mostra: quem decide PV, XP e turnos é o servidor. Os números chegam das respostas confirmadas
// (evento "done" da missão, resposta da mesa).
(function (raiz) {
  // ---------------------------------------------------------------- regras puras (testadas em tests/js)
  function numeroBr(n) {
    return Math.round(Number(n) || 0).toLocaleString("pt-BR");
  }

  // 12500 -> "12,5 mil"; 1250000 -> "1,3 mi"; abaixo de 10 mil, o número inteiro ("9.999").
  function abreviar(n) {
    const v = Math.round(Number(n) || 0);
    const abs = Math.abs(v);
    const fmt = (x) => (Math.round(x * 10) / 10).toLocaleString("pt-BR", { maximumFractionDigits: 1 });
    if (abs >= 1e6) return fmt(v / 1e6) + " mi";
    if (abs >= 1e4) return fmt(v / 1e3) + " mil";
    return numeroBr(v);
  }

  // Crítico: 25% ou menos da vida máxima (o herói caído também conta).
  function pvCritico(vida, vidaMax) {
    const max = Math.max(1, Number(vidaMax) || 1);
    return Number(vida) <= max * 0.25;
  }

  // Aviso do último turno: só quando resta exatamente 1, e uma vez só por dia (a chave leva a data e o limite).
  function chaveUltimoTurno(v, hoje) {
    if (!v || v.limite == null) return "";
    const restam = Math.max(0, Number(v.limite) - Number(v.usados || 0));
    return restam === 1 ? "hudUltimoTurno:" + hoje + ":" + v.limite : "";
  }

  // Válvula 4 (cartão 72): avisos ao cruzar 75% e 90% do teto, mais o do último turno. Cada aviso sai uma vez por dia.
  // chaves[0] é a do aviso mostrado; as outras são as faixas abaixo, que ficam marcadas junto (quem pula de 70% para
  // 92% vê só o de 90%). Sem teto, sem turno restante ou abaixo de 75%: null.
  function avisoDeTurnos(v, hoje) {
    if (!v || v.limite == null) return null;
    const limite = Number(v.limite), usados = Number(v.usados || 0), restam = Math.max(0, limite - usados);
    if (!(limite > 0) || restam === 0) return null;
    const faixa = (p) => "hudFaixaTurnos:" + hoje + ":" + limite + ":" + p;
    const ultimo = chaveUltimoTurno(v, hoje);
    if (ultimo) return { chaves: [ultimo, faixa(90), faixa(75)], texto: "Último turno de hoje. Depois dele, a missão fica salva para amanhã." };
    if (usados >= Math.ceil(limite * 0.9)) {
      return { chaves: [faixa(90), faixa(75)], texto: "Restam " + restam + " dos " + limite + " turnos de hoje. Se acabarem, a missão aberta ainda vai até o fim." };
    }
    if (usados >= Math.ceil(limite * 0.75)) {
      return { chaves: [faixa(75)], texto: "Você já usou " + usados + " dos " + limite + " turnos de hoje. Restam " + restam + "." };
    }
    return null;
  }

  // Ordem de iniciativa para a faixa: quem age agora e os 2 seguintes (dando a volta na rodada).
  function janelaIniciativa(ordem, atual) {
    const lista = Array.isArray(ordem) ? ordem : [];
    if (!lista.length) return [];
    const i = Math.max(0, Math.min(lista.length - 1, Number(atual) || 0));
    const saida = [];
    for (let k = 0; k < Math.min(3, lista.length); k += 1) saida.push(Object.assign({ agora: k === 0 }, lista[(i + k) % lista.length]));
    return saida;
  }

  // NPC em conversa: a última ação do herói cita, pelo nome, um NPC presente na cena (sem acento, sem caixa).
  function dobrar(t) {
    return String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }
  function npcEmConversa(npcs, acao) {
    const texto = dobrar(acao);
    if (!texto) return null;
    return (Array.isArray(npcs) ? npcs : []).find((n) => {
      if (!n || !n.nome || n.presente === false || n.criatura) return false;
      const primeiro = dobrar(n.nome).split(/\s+/).filter((p) => p.length > 2 && !["dos", "das", "de", "da", "do"].includes(p));
      const nome = dobrar(n.nome);
      return texto.includes(nome) || primeiro.some((p) => new RegExp("(^|[^a-z])" + p + "([^a-z]|$)").test(texto));
    }) || null;
  }

  const regras = { abreviar, numeroBr, pvCritico, chaveUltimoTurno, avisoDeTurnos, janelaIniciativa, npcEmConversa };
  if (typeof module !== "undefined" && module.exports) module.exports = regras;
  if (typeof document === "undefined") return;

  // ---------------------------------------------------------------- DOM
  const NS = "http://www.w3.org/2000/svg";
  function el(tag, props, filhos) {
    const n = document.createElement(tag);
    Object.entries(props || {}).forEach(([k, v]) => {
      if (k === "texto") n.textContent = v;
      else if (k === "classe") n.className = v;
      else if (k.startsWith("aria-") || k.startsWith("data-") || k === "role") n.setAttribute(k, v);
      else n[k] = v;
    });
    (filhos || []).forEach((f) => f != null && n.append(f));
    return n;
  }
  function svg(viewBox, caminhos, classe) {
    const s = document.createElementNS(NS, "svg");
    s.setAttribute("viewBox", viewBox);
    s.setAttribute("aria-hidden", "true");
    s.setAttribute("focusable", "false");
    if (classe) s.setAttribute("class", classe);
    caminhos.forEach(([d, c]) => {
      const p = document.createElementNS(NS, "path");
      p.setAttribute("d", d);
      if (c) p.setAttribute("class", c);
      s.append(p);
    });
    return s;
  }
  // Coração heráldico (com a fissura que só aparece no crítico) e estrela de 4 pontas.
  const CORACAO = [["M12 20.5 4.2 12.9A4.9 4.9 0 0 1 12 6.6a4.9 4.9 0 0 1 7.8 6.3Z", "hud-coracao"], ["M12.6 7.4 10.9 11l2.4 1.4-1.9 4.2", "hud-fissura"]];
  const ESTRELA = [["M12 2.5 14.2 9.8 21.5 12 14.2 14.2 12 21.5 9.8 14.2 2.5 12 9.8 9.8Z", "hud-estrela"]];

  let hud = null;
  let contexto = null;
  let menu = null;
  let semTurnosDialogo = null;
  const acoesPorModo = {};
  const anterior = {};
  let chaveAtual = "";
  let exatoAte = 0;
  let ultimoEstado = null;

  function modoAtivo() {
    if (document.querySelector("#jogo:not([hidden])")) return "solo";
    if (document.querySelector("#torre:not([hidden])")) return "torre";
    if (document.querySelector("#grupo-mesa[data-em-jogo]:not([hidden])")) return "mesa";
    return "";
  }
  function acoes() { return acoesPorModo[modoAtivo()] || {}; }

  function linha(tipo, sigla, desenho) {
    const trilho = el("span", { classe: "hud-trilho" }, [el("span", { classe: "hud-cheio" })]);
    const l = el("span", { classe: "hud-linha hud-linha-" + tipo, role: "meter", "aria-valuemin": "0" }, [
      el("span", { classe: "hud-icone" }, [desenho]),
      el("span", { classe: "hud-sigla", texto: sigla }),
      trilho,
      el("span", { classe: "hud-num" }),
      el("span", { classe: "hud-delta", "aria-hidden": "true" }),
    ]);
    return l;
  }

  function montar() {
    if (hud) return hud;
    const voltar = el("button", { type: "button", classe: "hud-missao-voltar", "aria-label": "Voltar ao início (a missão fica salva)" },
      [svg("0 0 24 24", [["m14.5 5.5-6.5 6.5 6.5 6.5"]])]);
    voltar.addEventListener("click", () => { const a = acoes(); if (a.voltar) a.voltar(); });
    const barras = el("button", { type: "button", classe: "hud-barras" }, [
      linha("pv", "PV", svg("0 0 24 24", CORACAO, "hud-svg-pv")),
      linha("xp", "XP", svg("0 0 24 24", ESTRELA, "hud-svg-xp")),
    ]);
    // O toque mostra os números exatos por 4 s (o XP grande aparece abreviado: "12,5 mil").
    barras.addEventListener("click", () => {
      exatoAte = Date.now() + 4000;
      hud.dataset.exato = "";
      desenhar(ultimoEstado);
      // Com pouco XP, a pílula já mostra os números exatos e o toque não mudava nada na tela
      // (auditoria T05-B01: "botão sem resposta"). A frase completa dos vitais no aviso do HUD
      // é o retorno visível do toque em qualquer estado do herói, pelos mesmos 4 s.
      const e = ultimoEstado;
      if (e) {
        const aviso = hud.querySelector(".hud-aviso");
        const temp = Number(e.vidaTemp) || 0;
        const xpTexto = e.xpProximoNivel == null
          ? "XP no nível máximo"
          : "XP " + numeroBr(Math.max(0, Number(e.xp) || 0)) + " de " + numeroBr(Math.max(1, Number(e.xpProximoNivel)))
            + (e.nivelSeguinte ? " para o nível " + e.nivelSeguinte : "");
        aviso.textContent = "Vida " + Math.max(0, Number(e.vida) || 0) + " de " + Math.max(1, Number(e.vidaMax) || 1)
          + (temp ? ", mais " + temp + " temporários" : "") + " · " + xpTexto + ".";
        aviso.hidden = false;
        clearTimeout(aviso._t);
        aviso._t = setTimeout(() => { aviso.hidden = true; }, 4100);
      }
      setTimeout(() => { if (Date.now() >= exatoAte) { delete hud.dataset.exato; desenhar(ultimoEstado); } }, 4100);
    });
    const mais = el("button", { type: "button", classe: "hud-missao-mais", "aria-label": "Menu da missão", "aria-haspopup": "dialog",
      "aria-expanded": "false", "aria-controls": "hud-menu", texto: "⋯" });
    mais.addEventListener("click", abrirMenu);
    const aviso = el("p", { classe: "hud-aviso", role: "status", hidden: true });
    const anuncio = el("p", { classe: "visually-hidden", "aria-live": "polite", id: "hud-anuncio" });
    hud = el("header", { id: "hud-missao", classe: "hud-missao", "aria-label": "Seu herói na missão" },
      [el("div", { classe: "hud-missao-conteudo" }, [voltar, barras, mais]), aviso, anuncio]);
    document.body.prepend(hud);
    contexto = el("section", { id: "hud-contexto", classe: "hud-contexto", hidden: true, "aria-label": "Situação da cena", "aria-live": "polite" });
    const barra = document.querySelector("body > .barra-superior");
    if (barra) barra.after(contexto);
    else hud.after(contexto);
    // O HUD (e a faixa, quando gruda no topo, na mesa) cobre o alto da página: quem rola até um elemento
    // (scrollIntoView, foco, âncora) para logo abaixo deles, não por trás. O CSS só usa isso no modo missão.
    // Pedido do Erick (27/12): na missão solo a faixa mora na coluna, logo abaixo de Missão · Mochila · Árvore · Diário;
    // a coluna guarda a altura da fileira (o alvo gruda embaixo dela) e a das duas juntas (scroll-padding).
    const folhas = document.querySelector("#jogo .jogo-folhas");
    const medirRolagem = () => {
      const fixa = contexto.parentElement === document.body && !contexto.hidden && getComputedStyle(contexto).position === "sticky" ? contexto.offsetHeight : 0;
      document.documentElement.style.setProperty("--hud-rolagem", hud.offsetHeight + fixa + "px");
      const coluna = folhas && folhas.parentElement;
      if (!coluna) return;
      const alturaFolhas = folhas.offsetHeight;
      const naColuna = contexto.parentElement === coluna && !contexto.hidden ? contexto.offsetHeight : 0;
      coluna.style.setProperty("--folhas-altura", alturaFolhas + "px");
      coluna.style.setProperty("--topo-coluna", alturaFolhas + naColuna + "px");
      // Cartão 293: a folha de baixo (celular) para embaixo da fileira, sem cobrir os botões em telas baixas.
      coluna.parentElement.style.setProperty("--folhas-fim", Math.round(folhas.getBoundingClientRect().bottom) + "px");
    };
    if (typeof ResizeObserver === "function") {
      const obs = new ResizeObserver(medirRolagem);
      obs.observe(hud);
      obs.observe(contexto);
      if (folhas) obs.observe(folhas);
    }
    // Cartão 105 (C-12): o objetivo é 1 linha no alto da narração e o toque abre a aba Missão. Cartão 378: quem liga
    // o toque é o componente da missão (static/missao-tela.js, evento abrirMissao), no solo e na mesa; ligar aqui
    // dependia de o componente já estar montado quando o HUD chega, o que nem sempre acontece.
    return hud;
  }

  function preencherLinha(l, valor, maximo, texto, rotulo) {
    const pct = maximo > 0 ? Math.max(0, Math.min(100, (100 * valor) / maximo)) : 100;
    l.querySelector(".hud-cheio").style.width = pct + "%";
    l.querySelector(".hud-num").textContent = texto;
    l.setAttribute("aria-valuemax", String(Math.max(0, maximo)));
    l.setAttribute("aria-valuenow", String(Math.max(0, Math.min(valor, maximo || valor))));
    l.setAttribute("aria-valuetext", rotulo);
    l.setAttribute("aria-label", rotulo);
  }

  function desenhar(e) {
    if (!hud || !e) return;
    const exato = hud.dataset.exato != null;
    const vidaMax = Math.max(1, Number(e.vidaMax) || 1);
    const vida = Math.max(0, Number(e.vida) || 0);
    const pv = hud.querySelector(".hud-linha-pv");
    const temp = Number(e.vidaTemp) || 0;
    preencherLinha(pv, vida, vidaMax, numeroBr(vida) + "/" + numeroBr(vidaMax) + (temp ? " +" + temp : ""),
      "Pontos de vida: " + vida + " de " + vidaMax + (temp ? ", mais " + temp + " temporários" : ""));
    const critico = !e.encerrada && pvCritico(vida, vidaMax);
    if (critico && pv.dataset.critico == null) {
      // Entrou no crítico agora: no máximo 2 pulsos (o CSS faz 2 iterações e para).
      pv.dataset.critico = "";
      pv.dataset.pulso = "";
      setTimeout(() => delete pv.dataset.pulso, 1600);
    } else if (!critico) {
      delete pv.dataset.critico;
      delete pv.dataset.pulso;
    }
    const xpL = hud.querySelector(".hud-linha-xp");
    const prox = e.xpProximoNivel == null ? null : Math.max(1, Number(e.xpProximoNivel));
    const xp = Math.max(0, Number(e.xp) || 0);
    if (prox == null) {
      preencherLinha(xpL, 1, 1, "nível máx.", "XP: nível máximo");
    } else {
      const fmt = exato ? numeroBr : abreviar;
      preencherLinha(xpL, xp, prox, fmt(xp) + "/" + fmt(prox),
        "XP: " + numeroBr(xp) + " de " + numeroBr(prox) + (e.nivelSeguinte ? " para o nível " + e.nivelSeguinte : ""));
    }
    hud.querySelector(".hud-barras").setAttribute("aria-label", pv.getAttribute("aria-label") + ". " + xpL.getAttribute("aria-label")
      + ". Tocar mostra os números exatos.");
  }

  function delta(l, texto, tipo) {
    const d = l.querySelector(".hud-delta");
    d.textContent = texto;
    d.dataset.tipo = tipo;
    d.removeAttribute("data-mostra");
    void d.offsetWidth;
    d.dataset.mostra = "";
    clearTimeout(d._t);
    d._t = setTimeout(() => { d.removeAttribute("data-mostra"); d.textContent = ""; }, 800);
  }

  // estado = { chave, vida, vidaMax, vidaTemp, xp, xpProximoNivel, nivelSeguinte, encerrada }.
  // A chave é a sessão (missão ou mesa): na primeira vez que ela aparece, nada de "−17 PV" (é o retrato de partida).
  function atualizar(estado) {
    if (!estado) return;
    montar();
    const chave = String(estado.chave || "");
    const mesma = chave && chave === chaveAtual;
    const antes = mesma ? anterior : null;
    if (!mesma) {
      hud.querySelector("#hud-anuncio").textContent = "";
      for (const d of hud.querySelectorAll(".hud-delta")) {
        clearTimeout(d._t);
        d.removeAttribute("data-mostra");
        d.textContent = "";
      }
      const aviso = hud.querySelector(".hud-aviso");
      clearTimeout(aviso._t);
      aviso.hidden = true;
      aviso.textContent = "";
    }
    chaveAtual = chave;
    ultimoEstado = estado;
    desenhar(estado);
    const vida = Number(estado.vida) || 0;
    const xp = Number(estado.xp) || 0;
    const falas = [];
    if (antes && antes.vida != null && vida !== antes.vida && !estado.encerrada) {
      const dif = vida - antes.vida;
      delta(hud.querySelector(".hud-linha-pv"), (dif > 0 ? "+" : "−") + Math.abs(dif) + " PV", dif > 0 ? "cura" : "dano");
      falas.push(dif > 0 ? "Você recuperou " + dif + " PV." : "Você perdeu " + Math.abs(dif) + " PV.");
    }
    if (antes && antes.xp != null && xp > antes.xp) {
      delta(hud.querySelector(".hud-linha-xp"), "+" + abreviar(xp - antes.xp) + " XP", "xp");
      falas.push("Você ganhou " + numeroBr(xp - antes.xp) + " XP.");
    }
    if (falas.length) {
      // Cartão 293: a frase vale só para este turno; parada ali, o turno seguinte (que só feriu o inimigo) a herdava.
      const anuncio = hud.querySelector("#hud-anuncio");
      anuncio.textContent = falas.join(" ");
      clearTimeout(anuncio._t);
      anuncio._t = setTimeout(() => { anuncio.textContent = ""; }, 5000);
    }
    anterior.vida = vida;
    anterior.xp = xp;
  }

  // ---------------------------------------------------------------- faixa contextual
  function monograma(nome) {
    const letra = (String(nome || "?").trim().charAt(0) || "?").toUpperCase();
    return el("span", { classe: "hud-npc-retrato", "aria-hidden": "true", texto: letra });
  }

  // info = null | { tipo: "combate", alvo: { nome, vida, vidaMax, ca, ataques, condicoes }, ordem: [{ nome, voce }], atual, rodada, ordemCompleta }
  //            | { tipo: "dialogo", npc: { nome, ocupacao } }
  // Missão solo: a fileira Missão · Mochila · Árvore · Diário vem logo abaixo do PV/XP e o alvo desce para baixo dela
  // (pedido do Erick, 27/12: nada de três listras de vida empilhadas no topo). Mesa em grupo: logo abaixo do HUD.
  function posicionarContexto() {
    const folhas = modoAtivo() === "solo" ? document.querySelector("#jogo .jogo-folhas") : null;
    if (folhas) {
      if (folhas.nextElementSibling !== contexto) folhas.after(contexto);
      return;
    }
    if (contexto.parentElement === document.body) return;
    const barra = document.querySelector("body > .barra-superior");
    if (barra) barra.after(contexto);
    else hud.after(contexto);
  }

  function mostrarContexto(info) {
    montar();
    posicionarContexto();
    contexto.replaceChildren();
    contexto.hidden = !info;
    if (!info) { delete contexto.dataset.tipo; return; }
    contexto.dataset.tipo = info.tipo;
    if (info.tipo === "dialogo") {
      const n = info.npc || {};
      contexto.append(el("div", { classe: "hud-contexto-conteudo" }, [
        monograma(n.nome),
        el("p", { classe: "hud-npc" }, [el("strong", { classe: "hud-npc-nome", texto: n.nome || "" }),
          n.ocupacao ? el("span", { classe: "hud-npc-ocupacao", texto: n.ocupacao }) : null]),
      ]));
      contexto.setAttribute("aria-label", "Conversa com " + (n.nome || ""));
      return;
    }
    contexto.setAttribute("aria-label", "Combate");
    const a = info.alvo || null;
    const partes = [];
    if (a) {
      const max = Math.max(1, Number(a.vidaMax) || 1);
      const vida = Math.max(0, Number(a.vida) || 0);
      const barra = el("span", { classe: "hud-alvo-trilho", role: "meter", "aria-label": "Vida de " + a.nome, "aria-valuemin": "0",
        "aria-valuemax": String(max), "aria-valuenow": String(vida) }, [el("span", { classe: "hud-alvo-cheio" })]);
      barra.firstChild.style.width = Math.max(0, Math.min(100, (100 * vida) / max)) + "%";
      // Cartão 212: o bloco único do alvo. A defesa (a CA do servidor, o mesmo número do antigo cartão) vem compacta.
      const defesa = a.ca != null ? el("span", { classe: "hud-alvo-defesa", texto: "Def " + a.ca, title: "Defesa " + a.ca }) : null;
      const extras = [Number(a.ataques) > 1 ? a.ataques + " ataques" : "", ...(a.condicoes || [])].filter(Boolean);
      partes.push(el("div", { classe: "hud-alvo" }, [
        el("p", { classe: "hud-alvo-linha" }, [el("span", { classe: "hud-alvo-rotulo", texto: "Alvo" }), el("strong", { classe: "hud-alvo-nome", texto: a.nome }),
          el("span", { classe: "hud-alvo-num", texto: vida + "/" + max + " PV" }), defesa]),
        barra,
        extras.length ? el("p", { classe: "hud-alvo-extra", texto: extras.join(" · ") }) : null,
      ]));
    }
    const janela = janelaIniciativa(info.ordem, info.atual);
    const ini = el("div", { classe: "hud-iniciativa" });
    if (janela.length) {
      const ol = el("ol", { classe: "hud-ini-lista", "aria-label": "Iniciativa: quem age agora e os próximos" },
        janela.map((j) => {
          const li = el("li", { texto: j.voce ? "Você" : j.nome });
          if (j.agora) li.setAttribute("aria-current", "step");
          if (j.voce) li.dataset.voce = "";
          return li;
        }));
      ini.append(ol);
    }
    if (info.rodada) ini.append(el("span", { classe: "hud-rodada", texto: "Rodada " + info.rodada }));
    if ((info.ordem || []).length) {
      const b = el("button", { type: "button", classe: "hud-ordem", texto: "Ordem", "aria-label": "Ver a ordem de iniciativa completa" });
      b.addEventListener("click", () => abrirIniciativa(info));
      ini.append(b);
    }
    partes.push(ini);
    contexto.append(el("div", { classe: "hud-contexto-conteudo" }, partes));
  }
  let ultimaIniciativa = null;
  function abrirIniciativa(info) {
    const i = info || ultimaIniciativa;
    if (!window.rpgFolha) return;
    const ol = el("ol", { classe: "hud-ordem-completa" }, ((i && i.ordem) || []).map((j, k) => {
      const li = el("li", {}, [el("span", { texto: j.voce ? "Você" : j.nome }), j.valor != null ? el("strong", { texto: String(j.valor) }) : null]);
      if (k === Number(i.atual || 0) && i.temVez !== false) li.setAttribute("aria-current", "step");
      return li;
    }));
    const vazio = !(i && (i.ordem || []).length);
    window.rpgFolha.abrir({ titulo: "Ordem de iniciativa", subtitulo: i && i.rodada ? "Rodada " + i.rodada : "",
      corpo: [vazio ? el("p", { texto: "Fora de combate não há ordem de iniciativa." }) : ol, i && i.nota ? el("p", { classe: "muted", texto: i.nota }) : null] });
  }
  function guardarIniciativa(info) { ultimaIniciativa = info && info.tipo === "combate" ? info : null; }

  // ---------------------------------------------------------------- PE junto da ação
  // Uma linha só: o PE à esquerda e, na missão solo em combate, Ação · Bônus · Reação à direita (pedido do Erick, 27/12:
  // as caixinhas saem da caixa com borda do combate e vêm para cá, sem caixa ao redor).
  function linhaDoPe(host, criar) {
    let linhaPe = host.querySelector(":scope > .hud-pe-linha");
    if (!linhaPe && criar) {
      linhaPe = el("div", { classe: "hud-pe-linha" });
      host.prepend(linhaPe);
    }
    return linhaPe;
  }
  function soltarLinha(linhaPe) { if (linhaPe && !linhaPe.children.length) linhaPe.remove(); }

  function pe(host, valor, maximo) {
    if (!host) return;
    const linhaPe = linhaDoPe(host, Boolean(maximo));
    if (!linhaPe) return;
    let caixa = linhaPe.querySelector(":scope > .hud-pe");
    if (!maximo) { if (caixa) caixa.remove(); soltarLinha(linhaPe); return; }
    if (!caixa) {
      caixa = el("p", { classe: "hud-pe", role: "meter", "aria-valuemin": "0" }, [
        el("span", { classe: "hud-sigla", texto: "PE" }),
        el("span", { classe: "hud-pe-trilho" }, [el("span", { classe: "hud-pe-cheio" })]),
        el("span", { classe: "hud-pe-num" }),
      ]);
      linhaPe.prepend(caixa);
    }
    const v = Math.max(0, Number(valor) || 0);
    const m = Math.max(1, Number(maximo));
    caixa.querySelector(".hud-pe-cheio").style.width = Math.min(100, (100 * v) / m) + "%";
    caixa.querySelector(".hud-pe-num").textContent = v + "/" + m;
    caixa.setAttribute("aria-valuemax", String(m));
    caixa.setAttribute("aria-valuenow", String(v));
    caixa.setAttribute("aria-label", "Pontos de energia: " + v + " de " + m);
  }

  // Ação, Bônus e Reação da rodada: cópia compacta das caixinhas que o app desenha no bloco de combate (o mesmo
  // estado do servidor, a mesma dica no toque). As de lá saem de vista enquanto estas existem (hud-missao.css).
  // "Ação · usada" vira "Ação" + "usada" menor: as três cabem ao lado do PE em 360 px.
  function turno(host, combate) {
    if (!host) return;
    const itens = combate && !combate.hidden ? [...combate.querySelectorAll(":scope > .turno-recursos > .turno-recurso")] : [];
    const linhaPe = linhaDoPe(host, itens.length > 0);
    if (!linhaPe) return;
    let lista = linhaPe.querySelector(":scope > .hud-turno");
    if (!itens.length) { if (lista) lista.remove(); soltarLinha(linhaPe); return; }
    if (!lista) {
      lista = el("ul", { classe: "hud-turno", "aria-label": "Ação, bônus e reação nesta rodada" });
      linhaPe.append(lista);
    }
    lista.replaceChildren(...itens.map((item) => {
      const copia = item.cloneNode(true);
      const [nome, estado] = item.textContent.split(" · ");
      copia.replaceChildren(nome, ...(estado ? [el("span", { classe: "hud-turno-estado", texto: estado })] : []));
      return copia;
    }));
  }

  // ---------------------------------------------------------------- botão "Poço" (Chamado do Poço)
  // Pedido do Erick (27/12): a faixa larga "Chamado do Poço 1/3" vira um botão pequeno no começo da fileira Missão ·
  // Mochila · Árvore · Diário (o lugar do antigo Mapa), só com chamado ativo. O toque abre o card do Chamado que a aba
  // Técnicas já mostrava (rpgChamado.card, os mesmos dados do servidor), na folha de detalhe da casa.
  let pocoBotao = null;
  let pocoHeroi = "";
  let pocoTela = "#jogo";  // cartão 390: a mesa passa "#grupo-partida" (a mesma fileira, montada por tela-jogo.js)
  const modoAmplo = window.matchMedia?.("(min-width: 60rem)");
  function posicionarPoco() {
    if (!pocoBotao) return;
    const destino = document.querySelector(pocoTela + (modoAmplo?.matches ? " .coluna-painel" : " .jogo-folhas"));
    if (destino && destino.firstElementChild !== pocoBotao) destino.prepend(pocoBotao);
  }
  modoAmplo?.addEventListener("change", posicionarPoco);
  function poco(chamado, heroi, tela = "#jogo") {
    pocoTela = tela;
    const faixa = document.querySelector(tela + " .jogo-folhas");
    if (!faixa) return;
    if (!pocoBotao) {
      pocoBotao = el("button", { type: "button", classe: "jogo-folha-botao jogo-folha-poco", "aria-haspopup": "dialog", hidden: true });
      pocoBotao.addEventListener("click", abrirPoco);
    }
    posicionarPoco();
    const ativo = Boolean(chamado && chamado.total);
    pocoBotao.hidden = !ativo;
    if (!ativo) return;
    pocoHeroi = String(heroi || "");
    pocoBotao.replaceChildren("Poço", el("span", { classe: "jogo-folha-poco-num", texto: " " + (chamado.feitos || 0) + "/" + chamado.total }));
    if (chamado.carga) pocoBotao.dataset.carga = "";
    else delete pocoBotao.dataset.carga;
    const frase = window.rpgChamado ? window.rpgChamado.faixaHud({ chamado }) : "Chamado do Poço";
    pocoBotao.setAttribute("aria-label", frase + ". Ver os objetivos de hoje");
  }
  async function abrirPoco() {
    if (!window.rpgFolha || !window.rpgChamado || typeof window.api !== "function" || !pocoHeroi) return;
    let dados = null;
    try {
      dados = await window.api("/api/personagens/" + encodeURIComponent(pocoHeroi) + "/tecnicas");
    } catch (erro) {
      if (window.say) window.say("O Chamado do Poço não abriu agora. " + ((erro && erro.message) || ""));
      return;
    }
    const c = window.rpgChamado.card(dados && dados.chamado);
    if (!c) return;
    const objetivos = el("ul", { classe: "tec-chamado" }, c.objetivos.map((o) => el("li", { texto: o.texto, "data-feito": o.feito ? "true" : "false" })));
    window.rpgFolha.abrir({ titulo: "Chamado do Poço", subtitulo: c.titulo, classe: "folha-chamado", corpo: [
      objetivos,
      el("p", { classe: "tec-chamado-carga", texto: c.carga }),
      c.extra ? el("p", { classe: "tec-chamado-extra", texto: c.extra }) : null,
    ].filter(Boolean) });
  }

  // ---------------------------------------------------------------- menu "⋯"
  function itemMenu(rotulo, fn, extra) {
    const b = el("button", Object.assign({ type: "button", classe: "hud-menu-item", texto: rotulo }, extra || {}));
    b.addEventListener("click", () => {
      fecharMenu();
      fn();
    });
    return b;
  }
  function secao(titulo, itens) {
    const lista = itens.filter(Boolean);
    if (!lista.length) return null;
    const id = "hud-menu-" + titulo.toLowerCase().normalize("NFD").replace(/[^a-z]/g, "");
    return el("section", { classe: "hud-menu-secao", "aria-labelledby": id }, [el("h3", { id, classe: "hud-menu-secao-titulo", texto: titulo }), ...lista]);
  }

  function montarMenu() {
    if (menu) return menu;
    menu = el("dialog", { id: "hud-menu", classe: "hud-menu gravura", "aria-labelledby": "hud-menu-titulo" });
    menu.addEventListener("click", (ev) => { if (ev.target === menu) fecharMenu(); });
    menu.addEventListener("close", () => {
      const mais = hud && hud.querySelector(".hud-missao-mais");
      if (mais) { mais.setAttribute("aria-expanded", "false"); if (document.contains(mais)) mais.focus({ preventScroll: true }); }
    });
    arrastarParaFechar(menu, () => fecharMenu());
    document.body.append(menu);
    return menu;
  }

  function preencherMenu() {
    const a = acoes();
    const mesa = modoAtivo() === "mesa";
    const ligado = (t) => (t && t.ligado ? t.ligado() : false);
    const topo = el("header", { classe: "hud-menu-topo" }, [
      el("div", {}, [el("p", { classe: "hud-menu-sobre", texto: mesa ? "Mesa em grupo" : "Missão" }), el("h2", { id: "hud-menu-titulo", texto: (a.titulo && a.titulo()) || "Missão" })]),
      // Cartão 378 (R33): o × da casa, como nas outras folhas (era o botão "Fechar", além da alça).
      itemMenu("×", () => {}, { classe: "hud-menu-fechar fechar-x", "aria-label": "Fechar o menu" }),
    ]);
    const aventura = secao("Aventura", [
      // Cartão 378 (R33): o mapa em tela cheia também mora no ⋯ (no celular a aba Missão só mostra a miniatura).
      a.mapa && (!a.mapa.visivel || a.mapa.visivel()) && itemMenu("Mapa", a.mapa.abrir),
      a.ficha && itemMenu("Ficha", a.ficha),
      a.inventario && itemMenu("Mochila", a.inventario),
      a.arvore && itemMenu("Árvore de Habilidades", a.arvore),
      a.diario && itemMenu("Diário", a.diario),
      a.historico && itemMenu("Histórico", a.historico),
    ]);
    const mesaSec = mesa ? secao("Mesa", [
      a.participantes && itemMenu("Participantes", a.participantes),
      itemMenu("Iniciativa completa", () => (a.iniciativa ? a.iniciativa() : abrirIniciativa())),
    ]) : null;
    const sistema = secao("Sistema", [
      a.preferencias && itemMenu("Preferências", a.preferencias),
      a.voz && itemMenu(ligado(a.voz) ? "Voz do narrador: ligada" : "Voz do narrador: desligada", a.voz.alternar, { "aria-pressed": String(ligado(a.voz)) }),
      a.sons && itemMenu(ligado(a.sons) ? "Sons: ligados" : "Sons: desligados", a.sons.alternar, { "aria-pressed": String(ligado(a.sons)) }),
      // Cartão 105: Rápida ou Longa, as duas opções do desenho; o toque troca e guarda no perfil.
      a.rolagem && itemMenu("Rolagem: " + a.rolagem.nome(), a.rolagem.alternar),
      itemMenu("Ajuda", ajuda),
      a.guilda && itemMenu("Voltar ao início", a.guilda),
    ]);
    const sair = a.abandonar && (!a.abandonar.visivel || a.abandonar.visivel())
      ? el("div", { classe: "hud-menu-perigo" }, [itemMenu(a.abandonar.rotulo || "Abandonar missão", a.abandonar.fn, { classe: "hud-menu-item hud-menu-abandonar" })])
      : null;
    menu.replaceChildren(el("div", { classe: "hud-menu-alca", "aria-hidden": "true" }), topo,
      el("nav", { classe: "hud-menu-corpo", "aria-label": "Opções da missão" }, [aventura, mesaSec, sistema, sair]));
  }

  function abrirMenu() {
    montarMenu();
    preencherMenu();
    if (!menu.open) menu.showModal();
    hud.querySelector(".hud-missao-mais").setAttribute("aria-expanded", "true");
    const primeiro = menu.querySelector(".hud-menu-corpo .hud-menu-item");
    if (primeiro) primeiro.focus({ preventScroll: true });
  }
  function fecharMenu() { if (menu && menu.open) menu.close(); }

  // Folha inferior do celular (padrão da Missão 12): arrastar a alça ou o topo para baixo fecha a partir de 30% da
  // altura; menos que isso, volta. No computador (painel lateral) o gesto não existe.
  function arrastarParaFechar(dialogo, fechar) {
    let y0 = null;
    let dy = 0;
    dialogo.addEventListener("pointerdown", (ev) => {
      if (!matchMedia("(max-width: 47.99rem)").matches) return;
      if (!ev.target.closest(".hud-menu-alca, .hud-menu-topo, .hud-sem-turnos-alca") || ev.target.closest("button")) return;
      y0 = ev.clientY;
      dy = 0;
      dialogo.setPointerCapture(ev.pointerId);
    });
    dialogo.addEventListener("pointermove", (ev) => {
      if (y0 == null) return;
      dy = Math.max(0, ev.clientY - y0);
      dialogo.style.transform = "translateY(" + dy + "px)";
    });
    const soltar = () => {
      if (y0 == null) return;
      const fecha = dy >= dialogo.offsetHeight * 0.3;
      y0 = null;
      dialogo.style.transform = "";
      if (fecha) fechar();
    };
    dialogo.addEventListener("pointerup", soltar);
    dialogo.addEventListener("pointercancel", soltar);
  }

  function ajuda() {
    if (!window.rpgFolha) return;
    const p = (t) => el("p", { texto: t });
    window.rpgFolha.abrir({ titulo: "Ajuda da missão", corpo: [
      p("No alto ficam só a sua vida (PV) e a sua experiência (XP). Toque nas barras para ver os números exatos."),
      p("Escreva o que o herói faz ou toque numa sugestão. Se houver risco, o Mestre decide o teste, rola o d20 e conta o que aconteceu."),
      p(modoAtivo() === "mesa"
        ? "Em combate, a faixa logo abaixo mostra o alvo, quem age agora e os próximos. Os PE ficam junto das ações."
        : "Em combate, o alvo, quem age agora e os próximos ficam logo abaixo de Missão · Mochila · Árvore · Diário. Os PE, a ação, o bônus e a reação da rodada ficam numa linha junto das ações."),
      // Cartão 285: na missão solo o ⋯ não repete a linha Missão · Mochila · Árvore · Diário; a mesa segue com a seção Aventura.
      ...(modoAtivo() === "mesa"
        ? [p("O ⋯ guarda a ficha, a Mochila, a Árvore, o diário e as preferências. Voltar ao início não abandona: a missão fica salva.")]
        : [p("Missão, Mochila, Árvore e Diário ficam na linha logo abaixo; a ficha do herói abre pela aba Missão. Com o Chamado do Poço ativo, o botão Poço, no começo da linha, mostra os objetivos de hoje."),
          p("O ⋯ guarda as preferências, a voz e os sons. Voltar ao início não abandona: a missão fica salva.")]),
    ] });
  }

  // ---------------------------------------------------------------- turnos
  function hojeBr() {
    try { return new Date().toLocaleDateString("sv-SE", { timeZone: "America/Sao_Paulo" }); } catch { return new Date().toISOString().slice(0, 10); }
  }
  // v = rpgCota.visivel(cota): { usados, limite } ou null (sem teto).
  function turnos(v) {
    const a = avisoDeTurnos(v, hojeBr());
    if (!a || !hud) return;
    try { if (localStorage.getItem(a.chaves[0])) return; a.chaves.forEach((c) => localStorage.setItem(c, "1")); } catch { /* sem armazenamento: avisa assim mesmo */ }
    const aviso = hud.querySelector(".hud-aviso");
    aviso.textContent = a.texto;
    aviso.hidden = false;
    clearTimeout(aviso._t);
    aviso._t = setTimeout(() => { aviso.hidden = true; }, 6000);
  }

  // Painel inferior "Seus turnos acabaram": ver as opções vai à Guilda SEM abandonar (a missão ou a mesa ficam
  // retomáveis); voltar à aventura só fecha.
  function semTurnos(op) {
    const o = op || {};
    if (!semTurnosDialogo) {
      semTurnosDialogo = el("dialog", { id: "hud-sem-turnos", classe: "hud-sem-turnos gravura", "aria-labelledby": "hud-sem-turnos-titulo" });
      semTurnosDialogo.addEventListener("click", (ev) => { if (ev.target === semTurnosDialogo) semTurnosDialogo.close(); });
      arrastarParaFechar(semTurnosDialogo, () => semTurnosDialogo.close());
      document.body.append(semTurnosDialogo);
    }
    const ver = el("button", { type: "button", classe: "botao-selo hud-sem-turnos-ver", texto: "Ver opções de turnos" });
    ver.addEventListener("click", () => { semTurnosDialogo.close(); if (o.verOpcoes) o.verOpcoes(); });
    const voltar = el("button", { type: "button", classe: "botao-contorno hud-sem-turnos-voltar", texto: "Voltar à aventura" });
    voltar.addEventListener("click", () => semTurnosDialogo.close());
    semTurnosDialogo.replaceChildren(
      el("div", { classe: "hud-sem-turnos-alca", "aria-hidden": "true" }),
      el("h2", { id: "hud-sem-turnos-titulo", texto: "Seus turnos acabaram" }),
      el("p", { texto: o.mesa
        ? "Você continua sentado nesta mesa: ela segue sem a sua ação até os turnos renovarem, à meia-noite (horário de Brasília). Ver as opções não é sair da mesa."
        : "A missão fica salva exatamente aqui. Os turnos renovam à meia-noite (horário de Brasília); ver as opções não abandona a missão." }),
      el("div", { classe: "hud-sem-turnos-acoes" }, [ver, voltar]));
    if (!semTurnosDialogo.open) semTurnosDialogo.showModal();
    ver.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- ligação
  // modo = "solo" | "mesa"; a = { voltar, titulo, ficha, inventario, arvore, diario, historico, preferencias,
  //   voz: { ligado, alternar }, sons: { ligado, alternar }, rolagem: { nome, alternar }, guilda, abandonar: { rotulo, fn, visivel },
  //   participantes, iniciativa, info }
  function ligar(modo, a) {
    acoesPorModo[modo] = Object.assign({}, acoesPorModo[modo], a);
    montar();
  }

  raiz.rpgHudMissao = Object.assign({}, regras, {
    ligar, atualizar, contexto: (info) => { guardarIniciativa(info); mostrarContexto(info); }, pe, turno, poco, turnos, semTurnos,
    abrirMenu, fecharMenu, abrirIniciativa, modoAtivo,
  });
})(typeof window !== "undefined" ? window : globalThis);
