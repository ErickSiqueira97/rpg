// Tutorial da primeira missão (app/tutorial.py): escolhe qual dica mostrar agora, uma por vez.
// Cada dica aparece uma vez e só na primeira missão da conta; "Pular as dicas" desliga todas.
(function (raiz) {
  "use strict";

  function emCombate(mundo) {
    return ((mundo && mundo.inimigos) || []).some((e) => {
      const vida = Number(e.vida || 0);
      if (vida <= 0 || e.superado || e.recuou) return false;
      return e.ativo !== false || vida < Number(e.vidaMax || vida);
    });
  }

  function dobrar(texto) {
    return String(texto || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }

  // Poção de Cura (ou Maior) na mochila da missão: sem ela, a dica ensinaria a beber o que não existe.
  function temPocaoDeCura(mundo) {
    return ((mundo && mundo.inventario) || []).some((item) => {
      const nome = dobrar(typeof item === "string" ? item : item && (item.nome || item.id));
      return nome.includes("pocao de cura") || nome.includes("pocao_cura") || nome.includes("pocao_maior");
    });
  }

  // Missão acabou (Vitória, Derrota, morte ou abandono): nenhuma dica depois da tela final.
  const ENCERRADA = new Set(["concluida", "falhou", "abandonada"]);
  function missaoAcabou(mundo) {
    return Boolean(mundo.derrota || mundo.morto) || ENCERRADA.has(String(mundo.objetivoStatus || "").toLowerCase());
  }

  // Quando cada dica vale. contexto: { teveDado, turnosFeitos }.
  const GATILHOS = {
    morte: (m) => Number(m.vida) <= 0 && !m.morto && !m.derrota,
    pocao: (m) => Number(m.vida) > 0 && Number(m.vida) * 2 <= Number(m.vidaMax || 0) && temPocaoDeCura(m),
    dado: (m, c) => Boolean(c.teveDado || (m.ultimaRolagem && m.ultimaRolagem.tipo === "teste")),
    pv: (m) => Number(m.vida) < Number(m.vidaMax || 0),
    tecnica: (m) => emCombate(m),
    sair: (_m, c) => Number(c.turnosFeitos || 0) >= 1,
  };

  // Próxima dica a mostrar (ou null). tutorial: { ativo, vistas, dicas } vindo de GET /api/sagas/:id.
  function proximaDica(tutorial, mundo, contexto) {
    if (!tutorial || !tutorial.ativo || !mundo || missaoAcabou(mundo)) return null;
    const vistas = new Set(tutorial.vistas || []);
    const ctx = contexto || {};
    return (tutorial.dicas || []).find((dica) => !vistas.has(dica.id) && GATILHOS[dica.id] && GATILHOS[dica.id](mundo, ctx)) || null;
  }

  function marcarVista(tutorial, id) {
    if (!tutorial) return tutorial;
    const vistas = (tutorial.vistas || []).filter((v) => v !== id).concat([id]);
    return { ...tutorial, vistas, ativo: tutorial.ativo && vistas.length < (tutorial.dicas || []).length };
  }

  function pular(tutorial) {
    return { ...(tutorial || {}), ativo: false, dicas: [] };
  }

  const api = { proximaDica, marcarVista, pular, emCombate, temPocaoDeCura, missaoAcabou };
  raiz.rpgTutorial = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
