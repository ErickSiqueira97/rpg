// Envio da ação do jogador: o botão "Agir" e o Enter no campo passam pela mesma função.
// Regras: um envio por vez; o campo limpa na hora do envio (cartão 327) e o rascunho guardado só sai
// depois que o servidor confirma o turno; com o d20 da mesa esperando o lance, nenhuma ação nova sai;
// em falha, o texto volta ao campo e aparece um aviso com "Tentar de novo".
// O estado do narrador (pensando, escrevendo, recuperando a cena) NÃO aparece aqui: ele tem um lugar só, a linha de
// espera do lance no registro (app.js, .narrando), que segue os eventos do servidor. Um segundo aviso fixo acima do
// campo empilhava dois status quase iguais (QA do Erick de 22/12).
(function (raiz) {
  const DADO_PENDENTE = "Role o dado para continuar.";
  const VAZIO = "Escreva o que você faz.";
  const INCOMPLETA = "Complete a jogada: diga como você faz.";
  const ENVIADA = "Jogada enviada."; // curto: cabe numa linha do campo em 360 px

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
    let ocupado = false;

    function guardarRascunho() {
      const chave = chaveRascunho();
      if (!chave || !armazenamento) return;
      try {
        if (campo.value.trim()) armazenamento.setItem(chave, campo.value);
        else armazenamento.removeItem(chave);
      } catch (_e) { /* armazenamento cheio ou bloqueado: o campo continua funcionando */ }
    }

    // Ao abrir uma missão: o campo mostra o rascunho DESTA missão (ou fica vazio), nunca o de outra.
    // "reserva" é a ação que já tinha dados rolados (retomar.acaoPendente): vale quando não há rascunho.
    function restaurarRascunho(reserva) {
      const chave = chaveRascunho();
      let salvo = "";
      try { salvo = (chave && armazenamento && armazenamento.getItem(chave)) || ""; } catch (_e) { salvo = ""; }
      campo.value = salvo || reserva || "";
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
      // Cartão 327 (D11): a jogada do campo sai do campo na hora, e o placeholder diz que ela entrou. O rascunho guardado
      // só sai com o turno confirmado: recarregar no meio não perde a jogada.
      const placeholder = campo.placeholder;
      if (doCampo) {
        campo.value = "";
        campo.placeholder = ENVIADA;
      }
      let resultado;
      try {
        resultado = await opcoes.enviarTurno(payload);
      } catch (error) {
        resultado = { ok: false, mensagem: (error && error.message) || "Não foi possível enviar a ação." };
      } finally {
        ocupado = false;
        travar(false);
        if (doCampo) campo.placeholder = placeholder;
      }
      if (resultado && resultado.ok) {
        // Só limpa se o campo ainda tem o que foi enviado: o que o jogador digitou depois fica.
        if (payload.texto && campo.value.replace(/[ \t]{2,}/g, " ").trim() === payload.texto) {
          campo.value = "";
        }
        guardarRascunho();
        mostrar("");
        return true;
      }
      // Falhou: a jogada volta ao campo, a menos que o jogador já tenha escrito outra coisa (ou o servidor devolvido a ação).
      if (doCampo && !campo.value.trim()) {
        campo.value = payload.texto;
        guardarRascunho();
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
      const texto = campo.value.replace(/[ \t]{2,}/g, " ").trim();
      // Turno em curso: o campo já esvaziou com a jogada; Enter de novo não acende "escreva o que você faz".
      if (ocupado && !mesaPendente()) return Promise.resolve(false);
      if (!texto) {
        mostrar(VAZIO, "erro");
        campo.focus();
        return Promise.resolve(false);
      }
      // Cartão 327: molde de ideia sem completar ("Tento de outro jeito:") não vira jogada; o jogador diz como.
      if (texto.endsWith(":")) {
        mostrar(INCOMPLETA, "erro");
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
      // Com uma técnica marcada, só Agir confirma. Enter continua valendo para texto livre.
      if (form.querySelector?.('#tecnicas-cena [aria-pressed="true"]')) return;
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

    return { enviar, enviarDoCampo, ocupado: () => ocupado, mostrar, dadoPendente, restaurarRascunho, preencher, guardarRascunho };
  }

  raiz.rpgCriarEnvioDeAcao = criarEnvioDeAcao;
  if (typeof module !== "undefined" && module.exports) module.exports = { criarEnvioDeAcao, DADO_PENDENTE };
})(typeof window !== "undefined" ? window : globalThis);
