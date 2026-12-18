// Turnos de hoje que o jogador vê (chip ⌛ do HUD, menu da conta e confirmação de "Preparar e iniciar").
// Há dois limites independentes: a cota do PLANO (turnosUsados/turnosLimite; null = ilimitado) e o limite
// diário de turnos COM NARRADOR por jogador (turnosIa/turnosIaLimite, NARRADOR_TURNOS_IA_DIA; null = sem
// limite, caso de admin e conta de teste). O jogador vê o que acaba primeiro: o de menor restante.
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

  // Valor do chip: "12/40" ou "∞".
  function valorChip(v) {
    return v ? v.usados + "/" + v.limite : "∞";
  }

  // Parte dos turnos no rótulo do plano: "turnos ilimitados hoje", "turnos hoje 3/10",
  // "turnos com narrador hoje 12/40".
  function textoTurnos(v) {
    if (!v) return "turnos ilimitados hoje";
    return (v.narrador ? "turnos com narrador hoje " : "turnos hoje ") + v.usados + "/" + v.limite;
  }

  function esgotado(v) {
    return Boolean(v) && restam(v) === 0;
  }

  // Frase que vai depois de "Isso gasta 1 turno com IA: ..." na confirmação. Sem limite: nada.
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

  // Motivo curto que fica junto do botão desligado, antes do clique (Fase 1d): "" quando ainda há turno.
  function motivoSemTurnos(v) {
    if (!esgotado(v)) return "";
    return "Sem turnos" + (v.narrador ? " com narrador" : "") + " hoje (" + v.usados + " de " + v.limite + "). "
      + "Eles renovam à meia-noite, horário de Brasília.";
  }

  const api = { visivel, restam, valorChip, textoTurnos, esgotado, textoConfirmacao, textoEsgotado, motivoSemTurnos };
  raiz.rpgCota = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
