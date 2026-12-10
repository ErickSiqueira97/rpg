// Pontos de interesse e rumo (app/pontos.py). O servidor manda mundo.pontosDeInteresse =
// { abertos: [{ id, rotulo, estado: "visto"|"oculto" }], achados, total, rumo }.
// Diário: "Pistas achadas" (as 3 últimas + "ver todas") e "Em aberto: N pontos" só com os rótulos.
// Faixa de sugestões: "Pedir um rumo" quando o jogador está parado (sem IA, sem gastar turno).
(function (raiz) {
  const ULTIMAS = 3;

  function dados(mundo) {
    return (mundo && mundo.pontosDeInteresse) || null;
  }

  // Pistas achadas: as 3 mais novas por cima; o resto só com "ver todas".
  function pistasDoDiario(mundo, todas) {
    const lista = ((mundo && mundo.pistas) || []).map(String).filter(Boolean);
    const visiveis = todas ? lista.slice().reverse() : lista.slice(-ULTIMAS).reverse();
    return { visiveis, total: lista.length, escondidas: todas ? 0 : Math.max(0, lista.length - ULTIMAS) };
  }

  // "Em aberto: 2 pontos": só rótulos. Visto = pontinho; ainda não encontrado = cadeado.
  function emAberto(mundo) {
    const d = dados(mundo);
    const abertos = (d && d.abertos) || [];
    const n = abertos.length;
    return {
      titulo: n ? "Em aberto: " + n + (n === 1 ? " ponto" : " pontos") : "",
      itens: abertos.map((p) => ({ texto: p.rotulo, marca: p.estado === "visto" ? "•" : "🔒", estado: p.estado })),
    };
  }

  function ideiaRumo(mundo) {
    const d = dados(mundo);
    if (!d || !d.rumo) return null;
    return { rotulo: "Pedir um rumo", nota: "grátis · sem gastar turno", rumo: true };
  }

  const api = { pistasDoDiario, emAberto, ideiaRumo, ULTIMAS };
  raiz.rpgPontos = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
