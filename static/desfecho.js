// Fim de missão sem palavra mágica (app/desfecho.py). Quando só falta a decisão final, o servidor manda
// mundo.decisaoFinal = { ativa: true, decisao, como, opcoes: [{ rotulo, texto }], podeEncerrar, falta }.
// A tela mostra as saídas como chips (um toque envia), um aviso fixo acima do campo e, depois de 3
// turnos sem decisão, o botão "Encerrar a missão agora" (com confirmação). O campo livre continua valendo.
// Fim liberado (liberado: true): um passo do meio ficou impossível (NPC morto, objeto destruído) e a história o
// contornou; o aviso diz que já dá para terminar. Travada sem marco impossível: o aviso é a dica do marco que falta.
(function (raiz) {
  const AVISO = "Falta uma decisão para encerrar a missão.";
  const AVISO_LIBERADO = "A história já pode terminar: falta só a decisão final.";
  const TEXTO_ENCERRAR = "Dou por encerrada a missão e sigo com a decisão que já tomei.";

  function estado(mundo) {
    const d = mundo && mundo.decisaoFinal;
    return d && d.ativa ? d : null;
  }

  // Chips da faixa de sugestões: cada saída envia a frase na hora (enviar: true).
  function ideias(mundo) {
    const d = estado(mundo);
    if (!d) return [];
    return (d.opcoes || [])
      .filter((o) => o && o.rotulo && o.texto)
      .slice(0, 4)
      .map((o) => ({ rotulo: o.rotulo, nota: "decide e encerra a missão", texto: o.texto, enviar: true, desfecho: true }));
  }

  // Aviso fixo acima do campo: o que falta e como decidir ("" quando não há desfecho).
  function aviso(mundo) {
    const d = estado(mundo);
    // Missão travada e nenhum marco impossível: a dica concreta do marco que falta (o que fazer e onde).
    if (!d) return (mundo && mundo.decisaoFinal && mundo.decisaoFinal.dica) || "";
    return (d.liberado ? AVISO_LIBERADO : AVISO) + (d.como ? " " + d.como.charAt(0).toUpperCase() + d.como.slice(1) + "." : "");
  }

  function podeEncerrar(mundo) {
    const d = estado(mundo);
    return Boolean(d && d.podeEncerrar);
  }

  // Painel Missão: "Falta: <rótulo> — <como>" para o marco pendente que o motor apontou.
  function faltaDoMarco(mundo, marco) {
    if (!mundo || !marco) return "";
    const d = mundo.decisaoFinal || {};
    const rotulo = marco.rotulo || marco.id || "";
    const falta = (d.falta || []).includes(rotulo);
    const final = Boolean(d.ativa) && marco.tipo === "final";
    if (!falta && !final) return "";
    const como = marco.como || (final ? d.como : "");
    return "Falta: " + rotulo + (como ? " — " + como : "");
  }

  // Pergunta de confirmação do botão (confirmar.js).
  const CONFIRMAR = {
    titulo: "Encerrar a missão agora?",
    texto: "A missão fecha como concluída, com a decisão que você já tomou na história. Não gasta turno e não dá XP extra.",
    confirmar: "Encerrar a missão",
    cancelar: "Continuar jogando",
  };

  const api = { ideias, aviso, podeEncerrar, faltaDoMarco, AVISO, AVISO_LIBERADO, TEXTO_ENCERRAR, CONFIRMAR };
  raiz.rpgDesfecho = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
