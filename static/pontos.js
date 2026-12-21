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

  // Diário: os objetivos da história (marcos do ato ou da missão: o que fazer, onde e como). Cumprido = ✓.
  // Sem objetivos (save antigo), "Em aberto: 2 pontos" só com rótulos: visto = pontinho; não encontrado = cadeado.
  function emAberto(mundo) {
    const d = dados(mundo);
    const objetivos = (d && d.objetivos) || [];
    if (objetivos.length) {
      const feitos = objetivos.filter((o) => o.feito).length;
      return {
        titulo: "Objetivos da história: " + feitos + " de " + objetivos.length,
        itens: objetivos.map((o) => ({
          texto: o.texto + (o.onde ? " (" + o.onde + ")" : "") + (o.como ? ": " + o.como : ""),
          marca: o.feito ? "✓" : "•",
          estado: o.feito ? "feito" : "visto",
        })),
      };
    }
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

  // Linha do tempo do Diário: só o que o motor registrou (marcos cumpridos e decisões), na ordem do turno. O resumo é
  // frase da IA e podia contar o que não aconteceu. Sem Diário no save (anterior a ele), devolve null.
  function linhaDoTempo(mundo) {
    const entradas = mundo && mundo.diarioGuilda;
    if (!Array.isArray(entradas)) return null;
    const peso = { marco: 0, decisao: 1 }; // no mesmo turno, a decisão vem depois do que a liberou
    return entradas.filter((e) => e.tipo in peso && !/\(pulado\)$/.test(e.texto))
      .sort((a, b) => (a.turno || 0) - (b.turno || 0) || peso[a.tipo] - peso[b.tipo])
      .map((e) => e.texto);
  }

  const api = { linhaDoTempo, pistasDoDiario, emAberto, ideiaRumo, ULTIMAS };
  raiz.rpgPontos = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
