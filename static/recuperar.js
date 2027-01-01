// Cartão 369: recuperar a senha pelo e-mail da conta. Baixa só quando o jogador abre "Receba um código" em
// "Esqueci a senha" ou chega pelo link do e-mail (?recuperar=), para não pesar na primeira tela.
// Dois passos na mesma folha (rpgFolha): pedir o código pelo e-mail e trocar a senha com o código. Usa api() e say().
(function () {
  function el(tag, props, filhos) {
    const node = document.createElement(tag);
    Object.assign(node, props || {});
    (filhos || []).forEach((f) => node.append(f));
    return node;
  }

  function campo(id, rotulo, props) {
    return [el("label", { htmlFor: id, textContent: rotulo }), el("input", Object.assign({ id, required: true }, props))];
  }

  function abrir(codigo) {
    const aviso = el("p", { role: "alert" });
    // Erro em carmim (.campo-erro); a confirmação do pedido, em tinta comum.
    const avisar = (texto, ok) => { aviso.textContent = texto || ""; aviso.className = texto && !ok ? "campo-erro" : "muted"; };

    const pedir = el("form", { className: "recuperar-pedir" }, [
      el("p", { textContent: "Digite o e-mail que você pôs na conta. O código vale por 30 minutos." }),
      ...campo("recuperar-email", "E-mail", { type: "email", maxLength: 254, autocomplete: "email", autocapitalize: "none", spellcheck: false }),
      el("button", { type: "submit", className: "botao-selo", textContent: "Mandar código" }),
      el("button", { type: "button", className: "botao-link", textContent: "Já tenho um código" }),
    ]);
    const trocar = el("form", { className: "recuperar-trocar", hidden: true }, [
      ...campo("recuperar-codigo", "Código do e-mail", { maxLength: 20, autocomplete: "one-time-code", autocapitalize: "characters", spellcheck: false }),
      ...campo("recuperar-senha", "Senha nova (mínimo 6 caracteres)", { type: "password", minLength: 6, maxLength: 72, autocomplete: "new-password" }),
      ...campo("recuperar-senha2", "Repita a senha nova", { type: "password", minLength: 6, maxLength: 72, autocomplete: "new-password" }),
      el("button", { type: "submit", className: "botao-selo", textContent: "Trocar a senha" }),
    ]);
    const mostrarTroca = () => { trocar.hidden = false; pedir.hidden = true; trocar.querySelector("input").focus(); };
    pedir.querySelector(".botao-link").addEventListener("click", () => { avisar(""); mostrarTroca(); });

    pedir.addEventListener("submit", async (event) => {
      event.preventDefault();
      const botao = pedir.querySelector("[type=submit]");
      botao.disabled = true;
      try {
        const r = await api("/api/recuperar/pedir", { method: "POST", body: JSON.stringify({ email: pedir.querySelector("input").value.trim() }) });
        mostrarTroca();
        avisar(r.mensagem, true);
      } catch (error) {
        avisar(error.message);
      } finally {
        botao.disabled = false;
      }
    });

    trocar.addEventListener("submit", async (event) => {
      event.preventDefault();
      const senha = trocar.querySelector("#recuperar-senha").value;
      if (senha !== trocar.querySelector("#recuperar-senha2").value) {
        avisar("As duas senhas não são iguais.");
        trocar.querySelector("#recuperar-senha2").focus();
        return;
      }
      const botao = trocar.querySelector("[type=submit]");
      botao.disabled = true;
      try {
        const r = await api("/api/recuperar/trocar", { method: "POST", body: JSON.stringify({ codigo: trocar.querySelector("#recuperar-codigo").value, senha }) });
        dialogo.close();
        // De volta ao "Já tenho conta", com o usuário preenchido: falta só a senha nova.
        const usuario = document.querySelector("#usuario");
        if (usuario) {
          usuario.value = r.usuario;
          document.querySelector("#senha").value = "";
          document.querySelector("#senha").focus();
        }
        say(r.mensagem);
      } catch (error) {
        avisar(error.message);
      } finally {
        botao.disabled = false;
      }
    });

    if (codigo) {
      trocar.querySelector("#recuperar-codigo").value = codigo;
      // O código sai da barra de endereço: não fica no histórico nem vai junto se a página for compartilhada.
      history.replaceState(null, "", location.pathname);
    }
    const dialogo = rpgFolha.abrir({ titulo: "Criar outra senha", corpo: [aviso, pedir, trocar], classe: "folha-recuperar" });
    if (codigo) mostrarTroca();
    else pedir.querySelector("input").focus();
  }

  window.rpgRecuperar = { abrir };
})();
