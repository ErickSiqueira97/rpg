// Chamado do Poço (app/engine/chamado.py). No jogo, o servidor manda mundo.chamado =
// { feitos, total, carga, podeRestaurar, sugerirRestaurar }; na aba Técnicas, dados.chamado =
// { objetivos: [{ id, titulo, feito, xp }], feitos, total, carga: { expira } | null, sistema }.
// HUD: uma linha discreta "Chamado do Poço 1/3". Faixa de sugestões: "Restauração do Poço" (restaura PV e PE).
(function (raiz) {
  const TEXTO_RESTAURAR = "Uso a restauração do Poço.";

  function faixaHud(mundo) {
    const c = mundo && mundo.chamado;
    if (!c || !c.total) return "";
    return "Chamado do Poço " + c.feitos + "/" + c.total + (c.carga ? " · restauração pronta" : "");
  }

  function ideiaRestaurar(mundo) {
    const c = mundo && mundo.chamado;
    if (!c || !c.sugerirRestaurar) return null;
    return { rotulo: "Restauração do Poço", nota: "restaura PV e PE · 1 por missão", texto: TEXTO_RESTAURAR, enviar: true };
  }

  function dataCurta(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || ""));
    return m ? m[3] + "/" + m[2] : "";
  }

  // Card da aba Técnicas: os 3 objetivos com o XP de cada um, e a carga da restauração.
  function card(chamado) {
    if (!chamado) return null;
    const objetivos = (chamado.objetivos || []).map((o) => ({
      texto: o.titulo + (o.feito ? " · cumprido" : " · +" + (o.xp ?? chamado.xpPorObjetivo) + " XP"),
      feito: !!o.feito,
    }));
    const carga = chamado.carga
      ? "Restauração do Poço carregada (vale até " + dataCurta(chamado.carga.expira) + "). Na missão: \"" + TEXTO_RESTAURAR + "\""
      : "Restauração do Poço: cumpra os " + (chamado.total || objetivos.length) + " objetivos de um dia para carregar.";
    const extra = chamado.sistema ? "Sistema: os 3 objetivos do dia também dão Inspiração Heroica." : "";
    return { titulo: "Hoje: " + (chamado.feitos || 0) + "/" + (chamado.total || objetivos.length), objetivos, carga, extra };
  }

  const api = { faixaHud, ideiaRestaurar, card, dataCurta, TEXTO_RESTAURAR };
  raiz.rpgChamado = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
