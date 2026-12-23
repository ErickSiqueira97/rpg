// Envio da ação do jogador: o botão "Agir" e o Enter no campo passam pela mesma função.
// Regras: um envio por vez; o campo só é limpo depois que o servidor confirma o turno;
// com o d20 da mesa esperando o lance, nenhuma ação nova sai; em falha, o texto fica e
// aparece um aviso com "Tentar de novo".
(function (raiz) {
  const PENSANDO = "O narrador está pensando… o texto começa a aparecer em poucos segundos.";
  const DADO_PENDENTE = "Role o dado para continuar.";
  const VAZIO = "Escreva o que você faz.";

  // opcoes.form, opcoes.campo, opcoes.botao: o formulário #acao, o campo "Sua ação" e o botão "Agir".
  // opcoes.aviso: onde aparecem "pensando", "lance o d20" e os erros com "Tentar de novo".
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
      ajustarAltura();
      return campo.value;
    }

    // O campo cresce com o texto até 3 linhas; dali em diante rola por dentro.
    function ajustarAltura() {
      if (!campo.style) return;
      campo.style.height = "auto";
      const estilo = typeof getComputedStyle === "function" ? getComputedStyle(campo) : null;
      const linha = estilo ? parseFloat(estilo.lineHeight) || 24 : 24;
      const extra = estilo ? (parseFloat(estilo.paddingTop) || 0) + (parseFloat(estilo.paddingBottom) || 0) + (parseFloat(estilo.borderTopWidth) || 0) + (parseFloat(estilo.borderBottomWidth) || 0) : 0;
      const alvo = Math.min(campo.scrollHeight || 0, linha * 3 + extra);
      if (alvo > 0) campo.style.height = alvo + "px";
    }

    function mostrar(texto, tipo, tentar, rotuloTentar) {
      aviso.replaceChildren();
      aviso.hidden = !texto;
      aviso.dataset.tipo = tipo || "";
      if (!texto) return;
      // Enquanto o narrador escreve: indicador animado (três pontos) antes da frase.
      if (tipo === "pensando") {
        const pontos = aviso.ownerDocument.createElement("span");
        pontos.className = "escrevendo-pontos";
        pontos.setAttribute("aria-hidden", "true");
        aviso.append(pontos);
      }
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
      if (ocupado) {
        mostrar(PENSANDO, "pensando");
        return false;
      }
      ocupado = true;
      travar(true);
      mostrar(PENSANDO, "pensando");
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
        // Só limpa se o campo ainda tem o que foi enviado: o que o jogador digitou depois fica.
        if (payload.texto && campo.value.replace(/[ \t]{2,}/g, " ").trim() === payload.texto) {
          campo.value = "";
          ajustarAltura();
        }
        guardarRascunho();
        mostrar("");
        return true;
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
    campo.addEventListener("input", () => {
      guardarRascunho();
      ajustarAltura();
    });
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
      if (pendente) mostrar("");
      else if (ocupado) mostrar(PENSANDO, "pensando");
      else if (aviso.dataset.tipo === "dado") mostrar("");
    }

    // Sugestões e chips preenchem o campo por código: o rascunho e a altura acompanham.
    function preencher(texto) {
      campo.value = texto;
      guardarRascunho();
      ajustarAltura();
    }

    return { enviar, enviarDoCampo, ocupado: () => ocupado, mostrar, dadoPendente, restaurarRascunho, preencher, guardarRascunho };
  }

  raiz.rpgCriarEnvioDeAcao = criarEnvioDeAcao;
  if (typeof module !== "undefined" && module.exports) module.exports = { criarEnvioDeAcao, PENSANDO, DADO_PENDENTE };
})(typeof window !== "undefined" ? window : globalThis);
