// Envio da ação do jogador: o botão "Agir" e o Enter no campo passam pela mesma função.
// Regras: um envio por vez; o campo só é limpo depois que o servidor confirma o turno;
// com o d20 da mesa esperando o lance, nenhuma ação nova sai; em falha, o texto fica e
// aparece um aviso com "Tentar de novo".
// O estado do narrador (pensando, escrevendo, recuperando a cena) NÃO aparece aqui: ele tem um lugar só, a linha de
// espera do lance no registro (app.js, .narrando), que segue os eventos do servidor. Um segundo aviso fixo acima do
// campo empilhava dois status quase iguais (QA do Erick de 22/12).
(function (raiz) {
  const DADO_PENDENTE = "Role o dado para continuar.";
  const VAZIO = "Escreva o que você faz.";
  // Cartão 224: a queda de conexão. O texto fica no campo e o envio fica guardado no aparelho (texto + idTurno): o
  // servidor aplica um turno por id (app/narrator.py, ultimoIdTurno), então reenviar a mesma frase nunca joga duas vezes.
  const QUEDA = "A conexão caiu. Sua ação está guardada no campo.";
  const NAO_CHEGOU = "A conexão voltou, mas a sua ação não chegou ao narrador.";
  const NO_NARRADOR = "O narrador ainda está com a sua ação. A cena aparece aqui assim que ficar pronta.";
  const PREFIXOS = ["rascunhoAcao:", "envioAcao:"];
  const normalizar = (texto) => String(texto || "").replace(/[ \t]{2,}/g, " ").trim();
  const idAleatorio = () => ((typeof crypto !== "undefined" && crypto.randomUUID) ? crypto.randomUUID()
    : Date.now().toString(36) + Math.random().toString(36).slice(2));

  // O fetch caiu pela rede (não por resposta do servidor): as mensagens cruas variam por navegador e são em inglês.
  // "online" é o navigator.onLine; sem rede, qualquer falha conta como queda.
  function ehQuedaDeRede(erro, online) {
    if (!erro || erro.status) return false;
    if (erro.name === "TimeoutError" || erro.name === "AbortError" || erro.queda) return true;
    if (online === false) return true;
    return erro.name === "TypeError" && /fetch|network|load failed|conex/i.test(String(erro.message || ""));
  }

  // opcoes.form, opcoes.campo, opcoes.botao: o formulário #acao, o campo "Sua ação" e o botão "Agir".
  // opcoes.aviso: onde aparecem "escreva o que você faz", "role o dado" e os erros com "Tentar de novo".
  // opcoes.outros: botões que também ficam travados durante o envio (ex.: "Abrir a cena").
  // opcoes.enviarTurno(payload): faz o turno e devolve { ok: true } ou { ok: false, mensagem }.
  // opcoes.mesaPendente(): true enquanto o painel do d20 espera o lance do jogador.
  // opcoes.avisoDado: aviso acima do campo, mostrado enquanto o d20 espera o lance.
  // opcoes.chaveRascunho(): chave do rascunho da missão aberta (ou "" sem missão); opcoes.armazenamento:
  // onde o rascunho fica (localStorage no navegador). O rascunho sobrevive a sair e voltar e a recarregar.
  function criarEnvioDeAcao(opcoes) {
    const { form, campo, botao, aviso } = opcoes;
    const outros = opcoes.outros || [];
    const aoTravar = opcoes.aoTravar || null;
    const mesaPendente = opcoes.mesaPendente || (() => false);
    const chaveRascunho = opcoes.chaveRascunho || (() => "");
    const armazenamento = opcoes.armazenamento || null;
    const novoId = opcoes.novoId || idAleatorio;
    // opcoes.aoCair(resultado): a ação caiu na rede ou o servidor ainda a narra; quem chama concilia na volta.
    const aoCair = opcoes.aoCair || null;
    let ocupado = false;

    const ler = (chave) => { try { return (chave && armazenamento && armazenamento.getItem(chave)) || ""; } catch (_e) { return ""; } };
    const gravar = (chave, valor) => {
      if (!chave || !armazenamento) return;
      try { if (valor) armazenamento.setItem(chave, valor); else armazenamento.removeItem(chave); } catch (_e) { /* cheio ou bloqueado */ }
    };
    const chavePendente = () => { const c = chaveRascunho(); return c ? "envioAcao:" + c.slice(c.indexOf(":") + 1) : ""; };

    // O envio que ainda não teve resposta do servidor nesta missão ({ texto, id }), ou null.
    // Sem armazenamento (ou bloqueado), o envio fica na memória da aba, como antes do cartão 224.
    let naMemoria = null;
    function pendente() {
      let p = null;
      try { p = JSON.parse(ler(chavePendente()) || "null"); } catch (_e) { p = null; }
      if (!p && naMemoria && naMemoria.chave === chavePendente()) p = naMemoria;
      return p && p.id ? p : null;
    }
    function guardarPendente(p) {
      naMemoria = p ? { ...p, chave: chavePendente() } : null;
      gravar(chavePendente(), p ? JSON.stringify(p) : "");
    }
    // A mesma frase reenviada (clique de novo, outra aba, depois de recarregar) leva o mesmo id; frase nova, id novo.
    function idDoEnvio(texto) {
      const atual = pendente();
      if (atual && atual.texto === texto) return atual.id;
      const id = novoId();
      guardarPendente({ texto, id });
      return id;
    }

    function guardarRascunho() {
      gravar(chaveRascunho(), campo.value.trim() ? campo.value : "");
    }

    // A volta da conexão (ou a missão reaberta): o servidor diz qual foi o último envio que ele aplicou.
    // "chegou": o turno vale, o envio sai e o texto enviado sai do campo e do rascunho (o escrito depois fica).
    // "nao_chegou": nada foi aplicado; o texto e o id ficam para o reenvio. "nada": não havia envio pendente.
    function conciliar(ultimoIdTurno) {
      const p = pendente();
      if (!p) return "nada";
      if (p.id !== ultimoIdTurno) return "nao_chegou";
      guardarPendente(null);
      if (normalizar(ler(chaveRascunho())) === p.texto) gravar(chaveRascunho(), "");
      if (normalizar(campo.value) === p.texto) campo.value = "";
      return "chegou";
    }

    // Ao abrir uma missão: o campo mostra o rascunho DESTA missão (ou fica vazio), nunca o de outra.
    // "reserva" é a ação que já tinha dados rolados (retomar.acaoPendente): vale quando não há rascunho.
    function restaurarRascunho(reserva) {
      const chave = chaveRascunho();
      campo.value = ler(chave) || reserva || "";
      return campo.value;
    }

    function mostrar(texto, tipo, tentar, rotuloTentar) {
      aviso.replaceChildren();
      aviso.hidden = !texto;
      aviso.dataset.tipo = tipo || "";
      if (!texto) return;
      const frase = aviso.ownerDocument.createElement("span");
      frase.textContent = texto;
      aviso.append(frase);
      if (tentar) {
        const botaoTentar = aviso.ownerDocument.createElement("button");
        botaoTentar.type = "button";
        botaoTentar.className = "acao-tentar";
        botaoTentar.textContent = rotuloTentar || "Tentar de novo";
        botaoTentar.addEventListener("click", tentar);
        aviso.append(botaoTentar);
      }
    }

    function travar(sim) {
      botao.disabled = sim;
      if (sim) botao.setAttribute("aria-busy", "true");
      else botao.removeAttribute("aria-busy");
      outros.forEach((outro) => { outro.disabled = sim; });
      if (aoTravar) aoTravar(sim);
    }

    async function enviar(payload, doCampo = false) {
      if (mesaPendente()) {
        mostrar(DADO_PENDENTE, "dado");
        return false;
      }
      // Já há um turno em curso: o "Agir" travado (aria-busy) e a linha de espera no registro já dizem isso.
      if (ocupado) return false;
      ocupado = true;
      travar(true);
      mostrar("");
      if (payload.texto && !payload.abertura) payload = { ...payload, idTurno: idDoEnvio(payload.texto) };
      let resultado;
      try {
        resultado = await opcoes.enviarTurno(payload);
      } catch (error) {
        resultado = { ok: false, mensagem: (error && error.message) || "Não foi possível enviar a ação." };
      } finally {
        ocupado = false;
        travar(false);
      }
      if (resultado && resultado.ok) {
        if (payload.idTurno && (pendente() || {}).id === payload.idTurno) guardarPendente(null);
        // Só limpa se o campo ainda tem o que foi enviado: o que o jogador digitou depois fica.
        if (payload.texto && normalizar(campo.value) === payload.texto) {
          campo.value = "";
        }
        guardarRascunho();
        mostrar("");
        return true;
      }
      // Caiu na rede, ou o servidor ainda narra o envio que caiu antes: nada de "Tentar de novo" às cegas. O texto
      // fica e quem chamou concilia com o servidor quando a conexão voltar.
      const noNarrador = resultado && resultado.codigo === "ocupado" && resultado.emAndamento && payload.idTurno;
      if (resultado && (resultado.queda || noNarrador)) {
        mostrar(noNarrador ? NO_NARRADOR : (resultado.mensagem || QUEDA), "erro");
        if (aoCair) aoCair(resultado);
        return false;
      }
      const mensagem = (resultado && resultado.mensagem) || "Não foi possível enviar a ação.";
      // A1 (Fase 0): recusa pelo termo de conduta. O botão diz o que faz: abre o termo e, aceito,
      // a mesma ação segue (o reenvio passa pelo modal de aceite).
      // Se o envio veio do campo, relê o campo; se veio direto (sugestão, chip, mapa), reenvia o mesmo payload.
      const termo = resultado && resultado.codigo === "termo";
      mostrar(mensagem, "erro", () => (doCampo ? enviarDoCampo() : enviar(payload)), termo ? "Ler e aceitar o termo" : "");
      return false;
    }

    // A única porta de entrada para a ação escrita: clique em "Agir" e Enter chamam esta função.
    function enviarDoCampo() {
      // Sugestão + texto digitado não deixa espaço duplo ("Falo com Maíra:  e pergunto").
      const texto = normalizar(campo.value);
      if (!texto) {
        mostrar(VAZIO, "erro");
        campo.focus();
        return Promise.resolve(false);
      }
      return enviar({ texto }, true);
    }

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      enviarDoCampo();
    });
    campo.addEventListener("input", guardarRascunho);
    campo.addEventListener("keydown", (event) => {
      if (event.key !== "Enter" || event.shiftKey) return;
      event.preventDefault();
      if (event.isComposing || event.keyCode === 229) return;
      enviarDoCampo();
    });

    // Chamado pela mesa quando o d20 começa ou termina de esperar o lance. Explica por que o
    // "Agir" está travado: o aviso acima do campo diz o que fazer.
    function dadoPendente(pendente) {
      if (opcoes.avisoDado) {
        opcoes.avisoDado.textContent = pendente ? DADO_PENDENTE : "";
        opcoes.avisoDado.hidden = !pendente;
      }
      if (pendente || aviso.dataset.tipo === "dado") mostrar("");
    }

    // Sugestões e chips preenchem o campo por código: o rascunho acompanha.
    function preencher(texto) {
      campo.value = texto;
      guardarRascunho();
    }

    // A conciliação disse "não chegou": o texto continua no campo e o reenvio usa o mesmo id (o servidor decide).
    function naoChegou() {
      mostrar(NAO_CHEGOU, "erro", () => enviarDoCampo(), "Enviar de novo");
    }

    // Sair da conta: rascunhos e envios pendentes de todas as missões saem do aparelho.
    function esquecerTudo() {
      if (!armazenamento) return;
      try {
        const chaves = [];
        for (let i = 0; i < armazenamento.length; i += 1) chaves.push(armazenamento.key(i));
        chaves.filter((c) => c && PREFIXOS.some((p) => c.startsWith(p))).forEach((c) => armazenamento.removeItem(c));
      } catch (_e) { /* sem armazenamento */ }
    }

    return { enviar, enviarDoCampo, ocupado: () => ocupado, mostrar, dadoPendente, restaurarRascunho, preencher, guardarRascunho,
      pendente, conciliar, naoChegou, esquecerTudo };
  }

  raiz.rpgCriarEnvioDeAcao = criarEnvioDeAcao;
  raiz.rpgQuedaDeRede = ehQuedaDeRede;
  if (typeof module !== "undefined" && module.exports) module.exports = { criarEnvioDeAcao, DADO_PENDENTE, QUEDA, ehQuedaDeRede };
})(typeof window !== "undefined" ? window : globalThis);
