// Contas puras da mesa em grupo (Fase 1d), à parte para testar no node (tests/js/grupo-fase1d.test.mjs).
// Módulo baixado com static/grupo-ferramentas.js quando a mesa abre (fora da primeira tela); grupo.js usa
// window.rpgGrupoEstado, que este módulo deixa no escopo global. É só exibição: quem decide a regra é o servidor.
const ORDEM_ESTADO = { lobby: 0, ativo: 1, encerrado: 2, cancelado: 2 };

export function ultimaMensagem(d) {
  const lista = (d && d.mensagens) || [];
  return lista.length ? Number(lista[lista.length - 1].id) || 0 : 0;
}

// Bug 3: a resposta do polling que saiu antes de uma ação pode chegar depois dela. A resposta mais velha que a
// tela já mostra (estado anterior, rodada anterior ou crônica mais curta) é descartada, senão a tela "volta no
// tempo" (o marco já cumprido aparece desmarcado até a próxima consulta).
export function respostaVelha(atual, nova) {
  if (!atual || !nova || atual.id !== nova.id) return false;
  const ea = ORDEM_ESTADO[atual.estado] ?? 0;
  const en = ORDEM_ESTADO[nova.estado] ?? 0;
  if (en !== ea) return en < ea;
  const ra = Number(atual.rodadaGeral) || 0;
  const rn = Number(nova.rodadaGeral) || 0;
  if (rn !== ra) return rn < ra;
  return ultimaMensagem(nova) < ultimaMensagem(atual);
}

// Bug 1: o marco pendente diz o que falta, em vez de só "☐ objetivo".
export function textoMarco(m) {
  const base = (m.feito ? "☑ " : "☐ ") + (m.objetivo || m.rotulo || "");
  return !m.feito && m.falta ? base + " · falta: " + m.falta : base;
}

// Bug 13: quem jogou com você aparece sem ambiguidade: a conta e o herói, rotulados.
export function rotuloParceiro(j) {
  const usuario = (j && j.usuario) || "";
  const nome = (j && j.nome) || "";
  return { conta: usuario, heroi: nome ? "Herói: " + nome : "" };
}

// Bug 9: o Diário da campanha (todas as noites) que o servidor guarda; sem ele (mesa antiga), o da noite.
// As pistas mais novas primeiro, como no Diário da missão.
export function diarioDaCampanha(diario, daNoite) {
  if (!diario) return daNoite || { pessoas: [], pistas: [] };
  return { pessoas: (diario.pessoas || []).slice(), pistas: (diario.pistas || []).slice().reverse() };
}

// Bug 5: a faixa de quem ficou sem turnos. null = nada a mostrar.
export function avisoSemTurnos(d) {
  const sem = ((d && d.semTurnos) || []).filter((j) => !(d.seguindoSem || []).includes(j.usuario));
  if (!sem.length || (d && d.pausa)) return null;
  const nomes = sem.map((j) => j.usuario).join(", ");
  const um = sem.length === 1;
  return {
    nomes,
    texto: nomes + (um ? " ficou" : " ficaram") + " sem turnos hoje. A rodada segue sem " + (um ? "essa ação" : "essas ações")
      + ". Vocês podem pausar a campanha e voltar juntos quando os turnos renovarem, ou seguir sem " + nomes + ".",
  };
}

globalThis.rpgGrupoEstado = { respostaVelha, textoMarco, rotuloParceiro, diarioDaCampanha, avisoSemTurnos, ultimaMensagem };
