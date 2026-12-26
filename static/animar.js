// Ajudante das animações do jogo (Anime.js PR 1, cartão 135): uma entrada só, window.rpgAnimar.
// - Animação é enfeite: o estado final é o CSS normal. Ela parte de um "from" e, ao terminar, devolve o estilo
//   que pôs (revert); nada espera por ela, e a jogada (botão, rolagem, narração) segue durante.
// - prefers-reduced-motion ligado: nada se move, fica o estado final.
// - Um toque em qualquer ponto leva toda animação em curso ao fim; o toque segue para onde foi dado.
// - Onda 1: contagem de número (contar) e sequência numa linha do tempo só (sequencia), com as mesmas regras.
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
  function sequencia(passos, teto) {
    const validos = (passos || []).filter((p) => p && [].concat(p.alvos || []).some((el) => el && el.isConnected));
    if (!validos.length) return false;
    return Boolean(rodar((a, fecho) => {
      const linha = a.createTimeline({ onComplete: fecho });
      validos.forEach((p) => linha.add([].concat(p.alvos).filter((el) => el && el.isConnected), p.params, p.em || 0));
      return linha;
    }, teto));
  }

  // Narração se revelando (Onda 3): a prosa já está inteira no DOM (voz e leitor de tela leem tudo); cada frase ganha um
  // <span> e surge por opacity, 110 ms entre frases, teto de 2,4 s. Um relógio por lance: o rascunho (token) começa; o
  // texto trocado (troca) e o final (done) continuam de onde estava, sem piscar nem reencenar; frase cujo horário passou
  // já nasce pronta. Toque ou tecla encerra e o lance fica revelado. No fim os <span> saem e o parágrafo volta ao que
  // era. Nó sem prosa (o "pensando") não conta. Devolve true se animou.
  const FRASE = 110;
  const SURGE = 280;
  const TETO_FRASES = 2400;
  const FIM_FRASE = /[.!?…]["'”»’)]*\s*$/;
  const lances = new WeakMap();
  function embrulhar(p, frases, k) {
    [...p.childNodes].forEach((n) => {
      if (n.nodeType !== 3) { frases.push([n, k]); return; }
      const partes = n.data.match(/[^.!?…]*[.!?…]+["'”»’)]*\s*|[^.!?…]+$/g) || [];
      if (partes.join("") !== n.data) return;
      partes.forEach((t) => {
        const s = document.createElement("span");
        s.textContent = t;
        n.before(s);
        frases.push([s, k, true]);
        if (FIM_FRASE.test(t)) k += 1;
      });
      n.remove();
    });
    return k;
  }
  function desembrulhar(frases) {
    const pais = new Set(frases.map(([s]) => s.parentNode));
    frases.forEach(([s, , criado]) => { if (criado) s.replaceWith(s.textContent); });
    pais.forEach((p) => p && p.normalize());
  }
  function revelar(raiz) {
    if (!raiz || !raiz.isConnected || !motor() || quieto()) return false;
    const chave = raiz.closest(".lance") || raiz;
    const relogio = lances.get(chave) || { t0: 0 };
    if (relogio.item) { relogio.troca = true; encerrar(relogio.item); relogio.troca = false; }
    if (relogio.feito) return false;
    const frases = [];
    const ps = raiz.matches(".narrador") ? [raiz] : [...raiz.querySelectorAll(".prosa .narrador")];
    ps.reduce((k, p) => embrulhar(p, frases, k), 0);
    if (!frases.length) return false;
    relogio.t0 = relogio.t0 || Date.now();
    lances.set(chave, relogio);
    const passou = Date.now() - relogio.t0;
    const atraso = new Map();
    frases.forEach(([s, k]) => { const em = Math.min(k * FRASE, TETO_FRASES - SURGE) - passou; if (em >= 0) atraso.set(s, em); });
    const fim = () => { relogio.item = null; desembrulhar(frases); if (!relogio.troca) relogio.feito = true; };
    if (!atraso.size) { fim(); return false; }
    relogio.item = animar([...atraso.keys()], {
      opacity: { from: 0 }, duration: SURGE, ease: "out(2)", delay: (el) => atraso.get(el),
    }, Math.max(...atraso.values()) + SURGE, fim);
    return Boolean(relogio.item);
  }

  document.addEventListener("pointerdown", encerrarTodas, { capture: true, passive: true });
  document.addEventListener("keydown", encerrarTodas, true);
  document.addEventListener("visibilitychange", () => { if (document.hidden) encerrarTodas(); });

  window.rpgAnimar = { preparar, cascata, danoFlutuante, contar, sequencia, revelar, encerrarTodas };
})();
