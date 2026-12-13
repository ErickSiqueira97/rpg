// Aviso de convite para a mesa: quando um amigo te chama para uma campanha em grupo, aparece um aviso pequeno
// na tela (embaixo no celular, no alto à direita no computador) com Aceitar, Recusar e "Agora não (5 min)".
// Esta parte é a porta de entrada, pequena e sempre carregada: checa a cada 10 s em qualquer tela do jogo, menos
// dentro de uma mesa em grupo. O desenho do aviso (convite-mesa-aviso.js e convite-mesa.css) só baixa quando chega
// o primeiro convite, para não pesar a primeira tela. Ações do aviso: Aceitar, Recusar, "Agora não (5 min)" (/adiar).
// Usa api() e token do app.js.
(function () {
  const INTERVALO = 10000;
  const fechados = new Set(); // "x" do aviso: esconde só este envio; "Convidar de novo" do anfitrião mostra outra vez
  let carregando = null;

  function chave(c) { return c.id + ":" + c.convite; }
  function logado() { return typeof token !== "undefined" && Boolean(token); }
  function visivel(seletor) {
    const n = document.querySelector(seletor);
    return Boolean(n && !n.hidden);
  }
  function aviso() { return window.rpgConviteMesaAviso || null; }

  // Baixa o CSS e o JS do aviso uma vez só; se falhar, tenta de novo no próximo convite.
  function carregarAviso() {
    if (aviso()) return Promise.resolve(aviso());
    if (carregando) return carregando;
    carregando = new Promise((resolve, reject) => {
      if (!document.querySelector('link[href^="/static/convite-mesa.css"]')) {
        const css = Object.assign(document.createElement("link"), { rel: "stylesheet", href: "/static/convite-mesa.css?v=1" });
        document.head.append(css);
      }
      const js = Object.assign(document.createElement("script"), { src: "/static/convite-mesa-aviso.js?v=1", async: true });
      js.onload = () => (aviso() ? resolve(aviso()) : reject(new Error("aviso sem desenho")));
      js.onerror = () => { js.remove(); reject(new Error("aviso não carregou")); };
      document.head.append(js);
    }).catch((erro) => { carregando = null; throw erro; });
    return carregando;
  }

  function esconder() { if (aviso()) aviso().esconder(); }

  async function checar() {
    if (!logado() || document.visibilityState !== "visible" || (aviso() && aviso().ocupado())) return;
    if (visivel("#auth") || visivel("#grupo-mesa")) { esconder(); return; }
    let d;
    try { d = await api("/api/grupos/convites-novos"); } catch (e) { return; }
    const c = (d.convites || []).find((x) => !fechados.has(chave(x)));
    if (!c) { esconder(); return; }
    let a;
    try { a = await carregarAviso(); } catch (e) { return; }
    // O mesmo convite já na tela: não redesenha (não perde o herói escolhido nem o foco).
    const atual = a.atual();
    if (atual && chave(atual) === chave(c)) return;
    a.mostrar(c, (x) => fechados.add(chave(x)));
  }

  setInterval(checar, INTERVALO);
  document.addEventListener("visibilitychange", checar);
  window.addEventListener("resize", () => { if (aviso()) aviso().posicionar(); });
  setTimeout(checar, 1500);
  window.rpgConviteMesa = { checar, esconder };
})();
