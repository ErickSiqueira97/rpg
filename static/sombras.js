// Sombras do Pastor de Sombras (app/engine/sombras.py). O servidor manda mundo.sombras =
// { naLuta: [{ nome, guarda, menor }], alvo, guardadas, limite, podeErguer, podeChamar, custoErguer, custoChamar }.
// Painel de combate: uma linha "Sombras: Sombra de Lobo · Sombra de Urso (guarda)".
// Faixa de sugestões: "Erguer sombra" (há inimigo derrotado) e "Chamar sombras" (no começo da luta).
(function (raiz) {
  function dados(mundo) {
    return (mundo && mundo.sombras) || null;
  }

  // Sombras menores viram uma contagem no fim ("2 menores"), para a linha caber no celular.
  function linhaSombras(mundo) {
    const d = dados(mundo);
    const na = (d && d.naLuta) || [];
    if (!na.length) return "";
    const nomes = na.filter((s) => !s.menor).map((s) => s.nome + (s.guarda ? " (guarda)" : ""));
    const menores = na.filter((s) => s.menor).length;
    if (menores) nomes.push(menores + (menores === 1 ? " menor" : " menores"));
    return "Sombras: " + nomes.join(" · ") + (d.alvo ? " → " + d.alvo : "");
  }

  function ideias(mundo) {
    const d = dados(mundo);
    if (!d) return [];
    const pe = Number(mundo.pe ?? mundo.energia ?? 0);
    const saida = [];
    if (d.podeChamar && pe >= Number(d.custoChamar || 2)) {
      saida.push({ rotulo: "Chamar sombras", nota: "custa " + (d.custoChamar || 2) + " PE · uma vez por combate", texto: "Chamo minhas sombras.", enviar: true });
    }
    if (d.podeErguer && pe >= Number(d.custoErguer || 3)) {
      saida.push({ rotulo: "Erguer sombra", nota: "custa " + (d.custoErguer || 3) + " PE", texto: "Ergo a sombra.", enviar: true });
    }
    return saida;
  }

  const api = { linhaSombras, ideias };
  raiz.rpgSombras = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
