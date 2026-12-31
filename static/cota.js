// Turnos de hoje que o jogador vê (chip ⌛ do HUD, menu da conta e confirmação de "Preparar e iniciar").
// Fase 1d: o servidor manda um contador só (turnosUsados/turnosLimite; null = sem teto), o mesmo na mesa, no
// lobby e na missão, e turnosIa/turnosIaLimite chegam null. A escolha entre os dois limites fica para respostas
// antigas (uma aba aberta antes do deploy): o jogador vê o que acaba primeiro, o de menor restante.
// É só exibição: quem decide se o turno passa é o servidor.
(function (raiz) {
  // c = { usados, limite, turnosIa, turnosIaLimite } -> { usados, limite, narrador } ou null (sem limite).
  function visivel(c) {
    const d = c || {};
    const plano = d.limite == null ? null : { usados: Number(d.usados) || 0, limite: Number(d.limite), narrador: false };
    const ia = d.turnosIaLimite == null ? null
      : { usados: Number(d.turnosIa) || 0, limite: Number(d.turnosIaLimite), narrador: true };
    if (!plano) return ia;
    if (!ia) return plano;
    // Empate: o do narrador, que o servidor confere primeiro.
    return restam(ia) <= restam(plano) ? ia : plano;
  }

  function restam(v) {
    return v ? Math.max(0, v.limite - v.usados) : Infinity;
  }

  // Valor do chip: "12/60" ou "∞".
  function valorChip(v) {
    return v ? v.usados + "/" + v.limite : "∞";
  }

  // Parte dos turnos no rótulo do plano: "turnos ilimitados hoje", "turnos hoje 3/10",
  // "turnos com narrador hoje 12/60".
  // No teto ou além (61/60), o número fica o real e o rótulo explica: a missão aberta vai até o fim (válvula 1).
  function textoTurnos(v) {
    if (!v) return "turnos ilimitados hoje";
    const base = (v.narrador ? "turnos com narrador hoje " : "turnos hoje ") + v.usados + "/" + v.limite;
    return v.usados >= v.limite ? base + ": missão nova só depois da meia-noite; a aberta vai até o fim" : base;
  }

  function esgotado(v) {
    return Boolean(v) && restam(v) === 0;
  }

  // Frase que vai depois de "Isso gasta 1 turno com narrador: ..." na confirmação. Sem limite: nada.
  function textoConfirmacao(v) {
    if (!v) return "";
    const n = restam(v);
    const tipo = v.narrador ? " com narrador" : "";
    if (n === 0) return " Não restam turnos" + tipo + " hoje (0 de " + v.limite + ").";
    if (n === 1) return " Resta 1 de " + v.limite + " turno" + tipo + " hoje.";
    return " Restam " + n + " de " + v.limite + " turnos" + tipo + " hoje.";
  }

  // Com 0 restantes a abertura seria barrada: o jogador é avisado em vez de começar.
  function textoEsgotado(v) {
    const tipo = v && v.narrador ? "turnos com narrador" : "turnos";
    const de = v ? " (" + v.usados + " de " + v.limite + ")" : "";
    return "Você já usou os " + tipo + " de hoje" + de + ". A abertura da missão vai ser barrada até a "
      + "meia-noite (horário de Brasília), quando eles renovam. Nada foi gasto.";
  }

  const api = { visivel, restam, valorChip, textoTurnos, esgotado, textoConfirmacao, textoEsgotado };
  raiz.rpgCota = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
