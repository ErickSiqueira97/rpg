// Cartão 224: a queda de conexão no meio da missão não leva a jogada escrita nem a sessão.
//
// Três regras, uma função cada (o app.js só as chama):
//   ehQuedaDeRede(erro): o fetch ou a leitura do stream caiu porque a rede caiu (não é recusa do servidor). A
//     mensagem crua do navegador ("Failed to fetch", "Load failed", "network error") vira MENSAGEM_QUEDA.
//   sessaoVencida(erro): só o 401 do servidor desloga. Rede caída ou servidor fora na abertura deixam a sessão (o
//     cookie HttpOnly continua valendo) e o jogo tenta abrir de novo sozinho, com quandoVoltar.
//   idDoEnvio / confirmarEnvio / reconciliar: o id do envio (que faz o servidor devolver o turno já gravado em vez
//     de jogar outro) mora no armazenamento do aparelho, não só na memória da página. A rede cai depois de o servidor
//     gravar o turno, a página recarrega, o rascunho volta ao campo: reenviar usa o mesmo id e o dano não vale duas
//     vezes. E, se o mundo da saga já diz que aquele envio foi gravado, o rascunho dele sai do campo ao reabrir.
(function (raiz) {
  const MENSAGEM_QUEDA = "A conexão caiu. Sua jogada continua no campo: envie de novo quando a conexão voltar.";
  const SEM_CONEXAO_NA_ABERTURA = "Sem conexão com a Guilda. Sua sessão continua: o jogo abre sozinho quando a conexão voltar.";
  const PREFIXO = "envioAcao:";
  // Chrome: "Failed to fetch" / "network error"; Safari: "Load failed" / "The network connection was lost.";
  // Firefox: "NetworkError when attempting to fetch resource." / "Error in input stream"; Node (undici): "fetch failed".
  const QUEDA = /failed to fetch|fetch failed|networkerror|network error|network connection|load failed|input stream/i;

  function ehQuedaDeRede(erro, navegador) {
    if (!erro || erro.status) return false; // o servidor respondeu: é recusa, não queda
    if (erro.name === "AbortError" || erro.name === "TimeoutError") return false; // prazo do jogo, tem mensagem própria
    const nav = navegador || (typeof navigator !== "undefined" ? navigator : null);
    if (nav && nav.onLine === false) return true;
    return erro.name === "TypeError" && QUEDA.test(String(erro.message || ""));
  }

  function sessaoVencida(erro) {
    return Boolean(erro) && Number(erro.status) === 401;
  }

  function ler(armazenamento, chave) {
    try {
      const bruto = armazenamento && armazenamento.getItem(chave);
      const valor = bruto ? JSON.parse(bruto) : null;
      return valor && typeof valor.id === "string" && typeof valor.texto === "string" ? valor : null;
    } catch (_e) {
      return null;
    }
  }

  // O mesmo texto na mesma saga reaproveita o id guardado (mesmo depois de recarregar); texto novo, id novo.
  function idDoEnvio(armazenamento, saga, texto, gerar) {
    const chave = PREFIXO + saga;
    const salvo = ler(armazenamento, chave);
    if (salvo && salvo.texto === texto) return salvo.id;
    const id = gerar();
    try { if (armazenamento) armazenamento.setItem(chave, JSON.stringify({ texto, id })); } catch (_e) { /* cheio ou bloqueado: vale o da memória */ }
    return id;
  }

  // O servidor confirmou o turno ("done"): o próximo envio ganha id novo.
  function confirmarEnvio(armazenamento, saga) {
    try { if (armazenamento) armazenamento.removeItem(PREFIXO + saga); } catch (_e) { /* nada a limpar */ }
  }

  const normal = (texto) => String(texto || "").replace(/[ \t]{2,}/g, " ").trim();

  // Ao reabrir a missão: o envio pendente já entrou no mundo da saga (mundo.ultimoIdTurno)? Então o "done" se perdeu
  // na queda, mas o turno está no registro: o id sai e o rascunho igual àquela jogada também. Devolve true se limpou.
  function reconciliar(armazenamento, saga, mundo, chaveRascunho) {
    const salvo = ler(armazenamento, PREFIXO + saga);
    if (!salvo || !mundo || mundo.ultimoIdTurno !== salvo.id) return false;
    confirmarEnvio(armazenamento, saga);
    try {
      if (chaveRascunho && normal(armazenamento.getItem(chaveRascunho)) === normal(salvo.texto)) armazenamento.removeItem(chaveRascunho);
    } catch (_e) { /* o campo só volta com o rascunho */ }
    return true;
  }

  // Chama fn uma vez: quando a rede volta, quando a aba volta a ficar visível ou depois de intervaloMs, o que vier
  // primeiro. Devolve a função que cancela a espera.
  function quandoVoltar(janela, fn, opcoes) {
    const intervalo = opcoes && opcoes.intervaloMs != null ? opcoes.intervaloMs : 30000;
    const doc = janela.document || null;
    let feito = false;
    let timer = 0;
    function limpar() {
      janela.removeEventListener("online", disparar);
      if (doc) doc.removeEventListener("visibilitychange", aoVisivel);
      if (timer) janela.clearTimeout(timer);
    }
    function disparar() {
      if (feito) return;
      feito = true;
      limpar();
      fn();
    }
    function aoVisivel() {
      if (doc.visibilityState === "visible") disparar();
    }
    janela.addEventListener("online", disparar);
    if (doc) doc.addEventListener("visibilitychange", aoVisivel);
    if (intervalo > 0) timer = janela.setTimeout(disparar, intervalo);
    return () => { feito = true; limpar(); };
  }

  const api = { ehQuedaDeRede, sessaoVencida, idDoEnvio, confirmarEnvio, reconciliar, quandoVoltar, MENSAGEM_QUEDA, SEM_CONEXAO_NA_ABERTURA };
  raiz.rpgConexao = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
