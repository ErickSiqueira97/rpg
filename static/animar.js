// Ajudante das animações do jogo (Anime.js PR 1, cartão 135): uma entrada só, window.rpgAnimar.
// - Animação é enfeite: o estado final é o CSS normal. Ela parte de um "from" e, ao terminar, devolve o estilo
//   que pôs (revert); nada espera por ela, e a jogada (botão, rolagem, narração) segue durante.
// - prefers-reduced-motion ligado: nada se move, fica o estado final.
// - Um toque em qualquer ponto leva toda animação em curso ao fim; o toque segue para onde foi dado.
// - Onda 1: contagem de número (contar) e sequência numa linha do tempo só (sequencia), com as mesmas regras.
// - Onda 4: descoberta no mapa (descobrir), luz no ramo da Árvore (acenderRamo) e a vez na mesa (vez).
// - Cartão 271: o carimbo no chip de Ação/Bônus/Reação gasto nesta resposta (gasto).
// - Este arquivo e o Anime.js (static/vendor/, sem CDN) baixam só quando Aventuras ou a missão abrem
//   (app.js, prepararAnimacao), fora da primeira tela. Sem eles (falhou a carga), nada se anima e a tela fica
//   no CSS normal.
(function () {
  const ANIME_JS = "/static/vendor/anime.umd.min.js?v=1";
  const emCurso = new Set();
  let carga = null;

  const quieto = () => Boolean(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  const motor = () => (window.anime && typeof window.anime.animate === "function" ? window.anime : null);

  function preparar() {
    if (motor() || quieto()) return Promise.resolve(motor());
    carga = carga || new Promise((pronto) => {
      const script = document.createElement("script");
      script.src = ANIME_JS;
      script.async = true;
      script.onload = () => pronto(motor());
      script.onerror = () => { script.remove(); carga = null; pronto(null); };
      document.head.append(script);
    });
    return carga;
  }

  // Estado final na hora: desfaz o estilo da animação (o CSS normal volta) e roda o fecho (tirar o nó, por exemplo).
  function encerrar(item) {
    if (!emCurso.delete(item)) return;
    clearTimeout(item.rede);
    try { item.anim.revert(); } catch { /* sem o revert, o fecho abaixo ainda limpa */ }
    if (item.fim) item.fim();
  }
  function encerrarTodas() { [...emCurso].forEach(encerrar); }

  // Cria a animação (criar recebe o motor e o fecho) com o fecho ligado; a rede de segurança encerra do mesmo jeito se
  // o quadro travar (aba em segundo plano, aparelho fraco), para nenhuma carta ficar presa em opacity 0.
  function rodar(criar, teto, fim) {
    const a = motor();
    if (!a || quieto()) return null;
    const item = { anim: null, fim, rede: 0 };
    try {
      item.anim = criar(a, () => encerrar(item));
    } catch {
      if (fim) fim();
      return null;
    }
    item.rede = setTimeout(() => encerrar(item), teto + 400);
    emCurso.add(item);
    return item;
  }
  const animar = (alvos, params, teto, fim) =>
    rodar((a, fecho) => a.animate(alvos, Object.assign({}, params, { onComplete: fecho })), teto, fim);

  // Cartas em cascata: deslocamento curto e fade, 45 ms entre cartas e 600 ms no total; as que passam do teto
  // chegam junto com a última da cascata. Devolve true se animou.
  const PASSO = 45;
  const DURACAO = 300;
  const TETO = 600;
  function cascata(elementos) {
    const alvos = [...(elementos || [])].filter((el) => el && el.isConnected);
    if (!alvos.length) return false;
    return Boolean(animar(alvos, {
      opacity: { from: 0 },
      translateY: { from: 8 },
      duration: DURACAO,
      ease: "out(3)",
      delay: (_el, i) => Math.min(i * PASSO, TETO - DURACAO),
    }, TETO));
  }

  // Dano flutuante: o número (sempre o que o servidor apurou; quem chama passa) nasce sobre o alvo com um leve
  // overshoot de escala, sobe e some. Decorativo: aria-hidden, fora do log, sai sozinho ou no toque.
  function danoFlutuante(alvo, numero) {
    const n = Math.round(Number(numero));
    if (!alvo || !alvo.isConnected || !(n > 0) || !motor() || quieto() || !alvo.getClientRects().length) return false;
    const marca = document.createElement("span");
    marca.className = "dano-flutuante";
    marca.setAttribute("aria-hidden", "true");
    marca.textContent = "−" + n;
    alvo.append(marca);
    return Boolean(animar(marca, {
      scale: { from: 0.6, duration: 260, ease: "outBack(1.4)" },
      translateY: { to: -28, duration: 900, ease: "out(2)" },
      opacity: { to: 0, delay: 550, duration: 350, ease: "in(2)" },
    }, 900, () => marca.remove()));
  }

  // Contagem de um número (Onda 1): troca de texto, não propriedade animada. O valor final (o do servidor; quem chama
  // passa os dois extremos) é escrito primeiro, então sem o Anime.js, com movimento reduzido ou se a animação não
  // nascer, a tela já está certa. Animando, o texto volta ao início e conta; o fecho (fim, toque, rede) escreve o final
  // de novo, então o último texto é sempre o do servidor. Devolve true se animou.
  function contar(de, ate, escrever, opcoes) {
    const fim = Math.round(Number(ate) || 0);
    const ini = Math.round(Number(de) || 0);
    escrever(fim);
    if (ini === fim) return false;
    const { duracao = 900, atraso = 0 } = opcoes || {};
    const valor = { n: ini };
    const item = rodar((a, fecho) => a.animate(valor, {
      n: fim, duration: duracao, delay: atraso, ease: "out(3)", modifier: Math.round,
      onUpdate: () => escrever(valor.n), onComplete: fecho,
    }), duracao + atraso, () => escrever(fim));
    if (item) escrever(ini);
    return Boolean(item);
  }

  // Sequência (Onda 1, cerimônia): passos [{ alvos, params, em }] numa linha do tempo só, uma coreografia e não
  // animações soltas. Um item só na lista: o toque leva a sequência inteira ao fim de uma vez. Passo sem alvo à vista
  // sai da sequência; os outros não mudam de lugar. Devolve true se animou.
  // passou (Onda 4): a linha do tempo nasce adiantada (um redesenho continua a animação de onde ela estava).
  function linhaDoTempo(passos, teto, fim, passou) {
    const validos = (passos || []).filter((p) => p && [].concat(p.alvos || []).some((el) => el && el.isConnected));
    if (!validos.length) return null;
    return rodar((a, fecho) => {
      const linha = a.createTimeline({ onComplete: fecho });
      validos.forEach((p) => linha.add([].concat(p.alvos).filter((el) => el && el.isConnected), p.params, p.em || 0));
      if (passou > 0 && linha.seek) linha.seek(passou);
      return linha;
    }, Math.max(0, teto - (passou || 0)), fim);
  }
  const sequencia = (passos, teto, fim) => Boolean(linhaDoTempo(passos, teto, fim, 0));

  // Filhos de um <g> do SVG que podem ganhar escala: o <g> e os filhos com transform próprio (translate do ponto,
  // de um selo ao lado) ficam de fora, porque a escala do CSS apagaria o deslocamento deles durante o movimento.
  function miolo(g) {
    const filhos = [...g.children].filter((el) => el.tagName !== "title" && !el.hasAttribute("transform"));
    filhos.forEach((el) => { el.style.transformBox = "fill-box"; el.style.transformOrigin = "center"; });
    return filhos;
  }
  const soltar = (els) => els.forEach((el) => { el.style.transformBox = ""; el.style.transformOrigin = ""; });

  // Mapa e névoa (Onda 4, item 5): o mapa (static/mapa.js, desenhar) avisa a cada desenho, com o estado anterior da
  // mesma carta (base; nada no primeiro desenho). O ajudante lembra o último estado de cada mapa que esteve à vista (sem
  // lembrança, vale a base: este ajudante só baixa no primeiro turno); o ponto que saiu da névoa desde então e a clareira nova da revelação são a
  // descoberta. Assim ela acontece onde o jogador olha: no mapa ao lado (computador) logo depois do turno; no celular,
  // onde a miniatura fica abaixo da dobra, quando ele abre o mapa. O desenho novo já tem a clareira aberta e o ponto
  // aceso (estado do servidor); por cima, um tufo de bruma da cor do véu se desfaz (opacity + scale) e o ponto acende
  // (opacity + scale). A bruma é aria-hidden, sem toque, e sai no fim (ou no toque). Mapa escondido não anima nem
  // conta como visto; com movimento reduzido nada se move. Um relógio por descoberta: o turno redesenha o mapa mais de
  // uma vez (rascunho, final); o redesenho que chega no meio continua a animação de onde ela estava, sem recomeçar nem
  // cortar. Devolve true se animou.
  const sobNevoa = (n) => n.icone === "nevoa";
  const vistos = new Map();
  const descobertas = new Map();
  function descobrir(svg, dados, base) {
    // A prévia parada (Aventuras, reduzirMovimento) não conta: o jogador vê a missão em si.
    if (!svg || !dados || !svg.isConnected || svg.closest('[data-movimento="reduzido"]')) return false;
    const chave = dados.tipo + "|" + dados.titulo;
    const viva = descobertas.get(chave);
    const antes = viva ? viva.antes : vistos.get(chave) || base;
    // À vista = dentro da tela: a miniatura abaixo da dobra (celular) não gasta a descoberta.
    const caixa = svg.getBoundingClientRect();
    const aVista = caixa.width > 0 && caixa.bottom > 0 && caixa.top < innerHeight && caixa.right > 0 && caixa.left < innerWidth;
    // Escondido, o que o jogador viu não avança (a primeira lembrança é a base, ou este desenho se não houver base).
    vistos.set(chave, aVista || !antes ? dados : antes);
    if (viva) { viva.troca = true; encerrar(viva.item); viva.troca = false; }
    if (!antes || !aVista || !motor() || quieto()) { descobertas.delete(chave); return false; }
    const eraNevoa = new Map((antes.nos || []).map((n) => [n.id, sobNevoa(n)]));
    const novos = (dados.nos || []).filter((n) => n.tipo !== "jogador" && !sobNevoa(n)
      && (eraNevoa.has(n.id) ? eraNevoa.get(n.id) : Boolean(antes.nevoa)));
    const ponto = (c) => c.x + " " + c.y;
    const velhas = new Set(((antes.nevoa || {}).clareiras || []).map(ponto));
    const clareiras = ((dados.nevoa || {}).clareiras || []).filter((c) => !velhas.has(ponto(c)));
    const veu = svg.querySelector(".mp-veu");
    const brumas = [];
    if (veu && dados.nevoa) {
      const cor = getComputedStyle(veu).fill;
      const id = "mp-bruma-" + Date.now();
      const grad = document.createElementNS(veu.namespaceURI, "radialGradient");
      grad.id = id;
      [[0.45, 1], [1, 0]].forEach(([o, a]) => {
        const st = document.createElementNS(veu.namespaceURI, "stop");
        st.setAttribute("offset", o);
        st.setAttribute("stop-color", cor);
        st.setAttribute("stop-opacity", a);
        grad.append(st);
      });
      const defs = document.createElementNS(veu.namespaceURI, "defs");
      defs.append(grad);
      brumas.push(defs);
      novos.map((n) => ({ x: n.x, y: n.y, raio: dados.nevoa.raio })).concat(clareiras).forEach((c) => {
        const b = document.createElementNS(veu.namespaceURI, "circle");
        [["cx", c.x], ["cy", c.y], ["r", c.raio || dados.nevoa.raio || 60], ["fill", `url(#${id})`], ["pointer-events", "none"], ["aria-hidden", "true"]]
          .forEach(([k, v]) => b.setAttribute(k, v));
        brumas.push(b);
      });
      veu.after(...brumas);
    }
    const grupos = novos.map((n) => svg.querySelector(`.mp-no[data-id="${CSS.escape(n.id)}"]`)).filter(Boolean);
    const escalas = grupos.filter((g) => !g.dataset.recem).flatMap(miolo);
    const nuvens = brumas.slice(1);
    if (!nuvens.length && !grupos.length) { brumas.forEach((b) => b.remove()); descobertas.delete(chave); return false; }
    const relogio = viva || { t0: Date.now(), antes };
    const fim = () => { brumas.forEach((b) => b.remove()); soltar(escalas); if (!relogio.troca) descobertas.delete(chave); };
    relogio.item = linhaDoTempo([
      { alvos: nuvens, params: { opacity: { from: 1, to: 0 }, scale: { from: 1, to: 1.5 }, duration: 750, ease: "out(2)" } },
      { alvos: grupos, params: { opacity: { from: 0 }, duration: 380, ease: "out(2)" }, em: 260 },
      { alvos: escalas, params: { scale: { from: 0.4 }, duration: 520, ease: "outBack(1.6)" }, em: 260 },
    ], 800, fim, Date.now() - relogio.t0);
    if (!relogio.item) { fim(); descobertas.delete(chave); return false; }
    descobertas.set(chave, relogio);
    return true;
  }

  // Árvore de Habilidades (Onda 4, item 6): o nó recém-aprendido. A teia já foi redesenhada com o estado do servidor
  // (o nó e o fio acesos); por cima dos fios reais, uma luz percorre só o ramo tocado — do selo da Via até o nó, um fio
  // depois do outro — e se apaga, e o nó assenta (opacity + scale). As cópias dos fios saem no fim (ou no toque).
  // fios: os <path> do ramo, da raiz ao nó; no: o <g> do nó. Devolve true se animou.
  function acenderRamo(fios, no) {
    const reais = (fios || []).filter((f) => f && f.isConnected);
    if ((!reais.length && !no) || !motor() || quieto()) return false;
    const luzes = reais.map((f) => {
      const luz = f.cloneNode(false);
      [...luz.attributes].forEach((a) => { if (a.name !== "d") luz.removeAttribute(a.name); });
      luz.setAttribute("class", "arv-fio-luz");
      luz.setAttribute("aria-hidden", "true");
      f.parentNode.append(luz);
      return luz;
    });
    const escalas = no ? miolo(no) : [];
    const passo = Math.min(160, 640 / Math.max(1, luzes.length));
    const chega = luzes.length * passo;
    const fim = () => { luzes.forEach((l) => l.remove()); soltar(escalas); };
    const ok = sequencia([
      ...luzes.map((l, i) => ({ alvos: l, params: { opacity: { from: 0, to: 1 }, duration: 220, ease: "out(2)" }, em: i * passo })),
      { alvos: luzes, params: { opacity: { to: 0 }, duration: 380, ease: "in(2)" }, em: chega + 220 },
      { alvos: no, params: { opacity: { from: 0.35 }, duration: 300, ease: "out(2)" }, em: Math.max(0, chega - 60) },
      { alvos: escalas, params: { scale: { from: 0.6 }, duration: 460, ease: "outBack(1.8)" }, em: Math.max(0, chega - 60) },
    ], chega + 620, fim);
    if (!ok) fim();
    return ok;
  }

  // Mesa Viva (Onda 4, item 7): as cartas dos heróis da mesa em grupo (static/grupo.js) são redesenhadas a cada
  // resposta; a de quem a mesa espera tem a borda da vez (classe .vez, CSS: o estado vale sem animação). Aqui só a
  // passagem: quando a vez de uma carta muda (ficou pronto, a rodada nova abriu), a borda vai da cor de antes à de agora
  // (só border-color) e o lacre de quem ficou pronto surge (opacity). A primeira vez que a lista aparece não anima.
  const vezes = new WeakMap();
  function vez(lista) {
    if (!lista || !lista.isConnected) return false;
    const antes = vezes.get(lista);
    const agora = new Map();
    const bordas = [];
    const lacres = [];
    [...lista.children].forEach((carta, i) => {
      const nome = carta.querySelector(".grupo-heroi-nome");
      const chave = nome ? nome.textContent : "#" + i;
      const visto = { vez: carta.classList.contains("vez"), pronto: carta.classList.contains("pronto"), cor: getComputedStyle(carta).borderTopColor };
      agora.set(chave, visto);
      const era = antes && antes.get(chave);
      if (!era || era.vez === visto.vez) return;
      if (era.cor !== visto.cor) bordas.push([carta, era.cor]);
      const lacre = visto.pronto && !era.pronto && carta.querySelector(".selo-cera");
      if (lacre) lacres.push(lacre);
    });
    vezes.set(lista, agora);
    if ((!bordas.length && !lacres.length) || !motor() || quieto()) return false;
    return sequencia([
      ...bordas.map(([carta, cor]) => ({ alvos: carta, params: { borderColor: { from: cor }, duration: 520, ease: "out(2)" } })),
      { alvos: lacres, params: { opacity: { from: 0 }, duration: 360, ease: "out(2)" }, em: 120 },
    ], 560);
  }

  // Cartão 271: o chip de Ação/Bônus/Reação gasto NESTA resposta (app.js, desenharCombate, chama a cada desenho, com
  // e sem luta, antes de limpar o bloco). O chip já nasce com o estado do servidor (data-usada, "· usada", tracejado no CSS); aqui só o carimbo
  // por cima: começa um pouco maior e apagado e assenta (scale + opacity). O motor zera os recursos a cada mensagem e
  // conta as rodadas (mundo.rodadaDoTurno, app/engine/turno.py): dois ataques seguidos deixam a Ação "usada" nas duas
  // respostas. Carimba o que está usado na rodada seguinte à do último desenho, ou o que passou de livre para usado na
  // mesma rodada. Primeiro desenho, redesenho, recusa sem rodada e salto de rodada (outra missão) não carimbam.
  const RECURSOS = ["acao", "bonus", "reacao"];
  const turnos = new WeakMap();
  function retratoDoTurno(mundo) {
    const turno = (mundo && mundo.turno) || {};
    const rodada = Number.isInteger(mundo && mundo.rodadaDoTurno) ? mundo.rodadaDoTurno : null;
    const usadas = {};
    RECURSOS.forEach((id) => { if (turno[id]) usadas[id] = Boolean(turno[id].usada); });
    return { rodada, usadas };
  }
  function gastosNoTurno(antes, agora) {
    const gastos = new Set();
    if (!antes) return gastos;
    const comRodada = antes.rodada !== null && agora.rodada !== null;
    if (comRodada && agora.rodada !== antes.rodada && agora.rodada !== antes.rodada + 1) return gastos;
    const rodadaNova = comRodada && agora.rodada === antes.rodada + 1;
    Object.keys(agora.usadas).forEach((id) => { if (agora.usadas[id] && (rodadaNova || !antes.usadas[id])) gastos.add(id); });
    return gastos;
  }
  // Sem lembrança (o ajudante baixou depois do primeiro desenho da missão): valem os chips ainda à vista, sem rodada.
  function retratoDaTela(combate) {
    const chips = [...combate.querySelectorAll(".turno-recurso")];
    if (chips.length !== RECURSOS.length) return null;
    const usadas = {};
    RECURSOS.forEach((id, i) => { usadas[id] = chips[i].dataset.usada === "true"; });
    return { rodada: null, usadas };
  }
  // O turno redesenha o bloco mais de uma vez (rascunho, final, ~300 ms): um relógio por carimbo, como no descobrir.
  // O redesenho com o mesmo retrato continua o carimbo nos chips novos, de onde estava; toque ou fim encerram de vez.
  const CARIMBO = 420;
  const TETO_CARIMBO = 560;
  const carimbos = new WeakMap();
  const mesmo = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  function gasto(combate, mundo) {
    if (!combate) return Promise.resolve(false);
    const agora = retratoDoTurno(mundo);
    const novos = gastosNoTurno(turnos.get(combate) || retratoDaTela(combate), agora);
    turnos.set(combate, agora);
    const viva = carimbos.get(combate);
    if (viva) { viva.troca = true; encerrar(viva.item); viva.troca = false; }
    const relogio = novos.size ? { t0: Date.now(), ids: novos, agora } : viva && mesmo(viva.agora, agora) ? viva : null;
    carimbos.delete(combate);
    if (!relogio || Date.now() - relogio.t0 >= TETO_CARIMBO) return Promise.resolve(false);
    // O desenho do bloco é síncrono: os chips existem quando a microtarefa roda, antes da pintura.
    return Promise.resolve().then(() => {
      const ids = Object.keys(agora.usadas);
      const chips = [...combate.querySelectorAll(".turno-recurso")];
      if (chips.length !== ids.length || !motor() || quieto()) return false;
      const alvos = chips.filter((chip, i) => relogio.ids.has(ids[i]) && chip.dataset.usada === "true" && chip.getClientRects().length);
      if (!alvos.length) return false;
      relogio.item = linhaDoTempo([{ alvos, params: {
        scale: { from: 1.15 }, opacity: { from: 0.35 }, duration: CARIMBO, ease: "out(2)", delay: (_el, i) => i * 70,
      } }], TETO_CARIMBO, () => { if (!relogio.troca) carimbos.delete(combate); }, Date.now() - relogio.t0);
      if (!relogio.item) return false;
      carimbos.set(combate, relogio);
      return true;
    });
  }

  // Narração se revelando (Onda 3; cartão 322: palavra a palavra, uma vez só). A prosa já está inteira no DOM (voz e
  // leitor de tela leem tudo); cada palavra ganha um <span> e surge por opacity, PALAVRA ms depois da anterior. Um
  // relógio por lance guarda o horário de cada palavra, dado na primeira vez que ela aparece: o rascunho (token), o
  // pedaço novo do streaming, o texto trocado (troca) e o final (done) reusam os horários pela ordem, então o que já
  // apareceu nunca volta a se esconder (o cartão 322 era o final escondendo o rascunho inteiro e voltando em bloco) e
  // a palavra que chega depois do horário surge logo atrás da última. A palavra por vir nasce oculta (opacity inline)
  // no mesmo passo que a embrulha, antes de qualquer pintura. Toque ou tecla encerra e o lance fica revelado; sem o
  // Anime.js ou com movimento reduzido, a primeira prosa entra inteira e o lance também fica revelado (o final não
  // reencena o que já estava à vista). No fim os <span> saem e o parágrafo volta ao que era. Nó sem prosa (o
  // "pensando") não conta; recomecar() zera o lance (a tentativa que caiu). Devolve true se animou.
  const PALAVRA = 30;
  const SURGE = 180;
  const lances = new WeakMap();
  // Cada trecho sem espaço antes dele (", baixo." logo depois do nome realçado) é da mesma palavra que o anterior:
  // o rascunho tem "Maíra," e o final "<strong>Maíra</strong>, baixo.", e as duas contam igual.
  function embrulhar(no, palavras, estado) {
    [...no.childNodes].forEach((n) => {
      if (n.nodeType === 1) { embrulhar(n, palavras, estado); return; }
      if (n.nodeType !== 3) return;
      (n.data.match(/\s+|\S+\s*/g) || []).forEach((t) => {
        if (!t.trim()) { n.before(t); estado.espaco = true; return; }
        const s = document.createElement("span");
        s.textContent = t;
        n.before(s);
        if (estado.espaco || !palavras.length) palavras.push([]);
        palavras[palavras.length - 1].push(s);
        estado.espaco = /\s$/.test(t);
      });
      n.remove();
    });
  }
  function desembrulhar(palavras) {
    const pais = new Set(palavras.map((s) => s.parentNode));
    palavras.forEach((s) => s.replaceWith(s.textContent));
    pais.forEach((p) => p && p.normalize());
  }
  const prosaDe = (raiz) => (raiz.matches(".narrador") ? [raiz]
    // A cena do narrador na crônica da mesa em grupo (Onda 4): o texto está no <span> da linha.
    : raiz.matches(".grupo-narrador") ? [raiz.querySelector("span")].filter(Boolean)
      : [...raiz.querySelectorAll(".prosa .narrador")]).filter((p) => /\S/.test(p.textContent));
  // Opacidade de quem está no meio do surgimento (a mesma curva out(2)), para o redesenho continuar sem salto.
  const meio = (p) => 1 - (1 - p) * (1 - p);
  // O rascunho da chamada única traz as linhas do motor (zona, escolha) antes da prosa; o final as tira para
  // .mecanica. Onde a prosa nova começa no texto velho (3 palavras iguais, ou 2 se o final reescreveu a frase): é dali
  // que os horários continuam.
  function desvio(velhas, novas) {
    if (!velhas.length || velhas[0] === novas[0]) return 0;
    for (let n = Math.min(3, novas.length); n >= 2; n--) {
      for (let k = 1; k + n <= velhas.length; k++) {
        let igual = true;
        for (let i = 0; i < n && igual; i++) igual = velhas[k + i] === novas[i];
        if (igual) return k;
      }
    }
    return 0;
  }
  function revelar(raiz) {
    if (!raiz || !raiz.isConnected) return false;
    const chave = raiz.closest(".lance") || raiz;
    const relogio = lances.get(chave) || { horarios: [] };
    if (relogio.item) { relogio.troca = true; encerrar(relogio.item); relogio.troca = false; }
    if (relogio.feito) return false;
    const ps = prosaDe(raiz);
    if (!ps.length) return false;
    lances.set(chave, relogio);
    if (!motor() || quieto()) { relogio.feito = true; return false; }
    const palavras = [];
    ps.forEach((p) => embrulhar(p, palavras, { espaco: true }));
    const spans = palavras.flat();
    const agora = Date.now();
    const textos = palavras.map((w) => w.map((s) => s.textContent).join("").trim());
    const corte = desvio(relogio.textos || [], textos);
    const horarios = relogio.horarios.slice(corte);
    // As linhas do motor que saíram (agora em .mecanica, na hora) não seguram a prosa: a próxima palavra surge já.
    const vez = horarios.findIndex((h) => h > agora);
    const folga = corte && vez >= 0 ? horarios[vez] - agora : 0;
    for (let i = vez; folga > PALAVRA && i < horarios.length; i++) horarios[i] -= folga;
    Object.assign(relogio, { horarios, textos });
    const plano = new Map();
    palavras.forEach((w, i) => {
      if (horarios[i] === undefined) horarios[i] = Math.max(agora, i ? horarios[i - 1] + PALAVRA : agora);
      const falta = horarios[i] - agora;
      if (falta + SURGE <= 0) return;
      const de = falta >= 0 ? 0 : meio(-falta / SURGE);
      w.forEach((s) => {
        s.style.opacity = String(de);
        plano.set(s, { de, atraso: Math.max(0, falta), dura: falta >= 0 ? SURGE : SURGE + falta });
      });
    });
    const fim = () => {
      relogio.item = null;
      desembrulhar(spans);
      if (!relogio.troca && !relogio.natural) relogio.feito = true;
      relogio.natural = false;
    };
    if (!plano.size) { desembrulhar(spans); return false; }
    const v = (k) => (el) => plano.get(el)[k];
    relogio.item = rodar((a, fecho) => a.animate([...plano.keys()], {
      opacity: { from: v("de"), to: 1 }, duration: v("dura"), delay: v("atraso"), ease: "out(2)",
      onComplete: () => { relogio.natural = true; fecho(); },
    }), horarios[palavras.length - 1] - agora + SURGE, fim);
    return Boolean(relogio.item);
  }
  function recomecar(raiz) {
    const chave = raiz && (raiz.closest(".lance") || raiz);
    const relogio = chave && lances.get(chave);
    if (!relogio) return;
    lances.delete(chave);
    if (relogio.item) { relogio.troca = true; encerrar(relogio.item); }
  }

  document.addEventListener("pointerdown", encerrarTodas, { capture: true, passive: true });
  document.addEventListener("keydown", encerrarTodas, true);
  document.addEventListener("visibilitychange", () => { if (document.hidden) encerrarTodas(); });

  window.rpgAnimar = { preparar, cascata, danoFlutuante, contar, sequencia, revelar, recomecar, descobrir, acenderRamo, vez, gasto, encerrarTodas };
})();
