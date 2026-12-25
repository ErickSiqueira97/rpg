// Ajudante das animações do jogo (Anime.js PR 1, cartão 135): uma entrada só, window.rpgAnimar.
// - Animação é enfeite: o estado final é o CSS normal. Ela parte de um "from" e, ao terminar, devolve o estilo
//   que pôs (revert); nada espera por ela, e a jogada (botão, rolagem, narração) segue durante.
// - prefers-reduced-motion ligado: nada se move, fica o estado final.
// - Um toque em qualquer ponto leva toda animação em curso ao fim; o toque segue para onde foi dado.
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

  // Cria a animação com o fecho ligado; a rede de segurança encerra do mesmo jeito se o quadro travar (aba em
  // segundo plano, aparelho fraco), para nenhuma carta ficar presa em opacity 0.
  function rodar(alvos, params, teto, fim) {
    const a = motor();
    if (!a || quieto()) return null;
    const item = { anim: null, fim, rede: 0 };
    try {
      item.anim = a.animate(alvos, Object.assign({}, params, { onComplete: () => encerrar(item) }));
    } catch {
      if (fim) fim();
      return null;
    }
    item.rede = setTimeout(() => encerrar(item), teto + 400);
    emCurso.add(item);
    return item;
  }

  // Cartas em cascata: deslocamento curto e fade, 45 ms entre cartas e 600 ms no total; as que passam do teto
  // chegam junto com a última da cascata. Devolve true se animou.
  const PASSO = 45;
  const DURACAO = 300;
  const TETO = 600;
  function cascata(elementos) {
    const alvos = [...(elementos || [])].filter((el) => el && el.isConnected);
    if (!alvos.length) return false;
    return Boolean(rodar(alvos, {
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
    return Boolean(rodar(marca, {
      scale: { from: 0.6, duration: 260, ease: "outBack(1.4)" },
      translateY: { to: -28, duration: 900, ease: "out(2)" },
      opacity: { to: 0, delay: 550, duration: 350, ease: "in(2)" },
    }, 900, () => marca.remove()));
  }

  document.addEventListener("pointerdown", encerrarTodas, { capture: true, passive: true });
  document.addEventListener("visibilitychange", () => { if (document.hidden) encerrarTodas(); });

  window.rpgAnimar = { preparar, cascata, danoFlutuante, encerrarTodas };
})();
