// Pontos de interesse e rumo (app/pontos.py). O servidor manda mundo.pontosDeInteresse =
// { abertos: [{ id, rotulo, estado: "visto"|"oculto" }], achados, total, rumo }.
// Diário: "Pistas achadas" (as 3 últimas + "ver todas") e os objetivos da história, cada um como frase da folha.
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

  const plural = (n, um, varios) => n + " " + (n === 1 ? um : varios);
  // Frase da folha do Diário: termina em ponto (o texto do servidor não muda; só a pontuação final da página).
  function frase(texto) {
    const t = String(texto || "").trim();
    return !t || /[.!?…]$/.test(t) ? t : t + ".";
  }

  // Diário em folha de livro (cartão 141): os objetivos da história (marcos do ato ou da missão: o que fazer, onde e
  // como), cada um uma frase da página, sem marcador. O título não conta o total (regra M31): no máximo "N feitos".
  // O texto vem pronto do servidor, que já guarda o objetivo não descoberto como "Por descobrir." (app/pontos.py).
  // Sem objetivos (save antigo), "Em aberto: 2 pontos" só com rótulos; o não encontrado diz isso na própria frase.
  function emAberto(mundo) {
    const d = dados(mundo);
    const objetivos = (d && d.objetivos) || [];
    if (objetivos.length) {
      const feitos = objetivos.filter((o) => o.feito).length;
      return {
        titulo: "Objetivos da história",
        contagem: feitos ? plural(feitos, "feito", "feitos") : "",
        itens: objetivos.map((o) => {
          const como = String(o.como || "").trim();
          return {
            texto: frase(o.texto + (o.onde ? " (" + o.onde + ")" : "")) + (como ? " " + frase(como.charAt(0).toUpperCase() + como.slice(1)) : ""),
            estado: o.feito ? "feito" : "visto",
          };
        }),
      };
    }
    const abertos = (d && d.abertos) || [];
    const n = abertos.length;
    return {
      titulo: n ? "Em aberto: " + n + (n === 1 ? " ponto" : " pontos") : "",
      contagem: "",
      itens: abertos.map((p) => ({ texto: frase(p.rotulo + (p.estado === "visto" ? "" : " (ainda não encontrado)")), estado: p.estado })),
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

  const api = { linhaDoTempo, pistasDoDiario, emAberto, frase, ideiaRumo, ULTIMAS };
  raiz.rpgPontos = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
