// Fase 2, item 27: recompensa diária de retorno e convite de amigo. Carregado tarde, no lobby.
// Os números vêm do servidor (GET/POST /api/retorno, GET /api/convite); aqui só se mostra e se pede.
(function () {
  function no(tag, classe, texto) {
    const el = document.createElement(tag);
    if (classe) el.className = classe;
    if (texto != null) el.textContent = texto;
    return el;
  }

  async function montar(caixa, { api, personagemId, aoGanhar }) {
    if (window.rpgJogarAgora) window.rpgJogarAgora.estilo();
    const [estado, convite] = await Promise.all([api("/api/retorno"), api("/api/convite").catch(() => null)]);
    const partes = [];
    // Cartão 385 (Auditoria 108, R14): no primeiro dia da conta não há "retorno" a premiar; o bloco aparece do 2º dia.
    if (estado.disponivel && !estado.primeiroDia) {
      const secao = no("section", "retorno-bloco");
      const titulo = no("h3", null, "Recompensa de retorno");
      const dias = no("ol");
      dias.setAttribute("aria-label", "Sequência de dias");
      for (let d = 1; d <= estado.cosmeticoNoDia; d += 1) {
        const li = no("li", null, d === estado.cosmeticoNoDia ? "★" : String(d));
        li.dataset.feito = String(d < estado.diaDaSequencia);
        if (d === estado.diaDaSequencia) li.setAttribute("aria-current", "step");
        dias.append(li);
      }
      const texto = no("p", "muted", "Dia " + estado.diaDaSequencia + " seguido. No dia " + estado.cosmeticoNoDia
        + ", a Moldura do Assíduo vem junto. Só Runas e cosmético: nada que se compre.");
      const botao = no("button", "botao-selo", "Pegar as Runas de hoje");
      botao.type = "button";
      const saida = no("p", null);
      saida.setAttribute("role", "status");
      botao.addEventListener("click", async () => {
        botao.disabled = true;
        try {
          const r = await api("/api/retorno", { method: "POST", body: JSON.stringify({ personagemId: personagemId() }) });
          saida.textContent = r.linhas.join(" ");
          botao.remove();
          if (window.rpgTom) window.rpgTom("recompensa");
          if (aoGanhar) aoGanhar();
        } catch (falha) {
          saida.textContent = falha.message;
          botao.disabled = false;
        }
      });
      secao.append(titulo, dias, texto, botao, saida);
      partes.push(secao);
    }
    // R15: retorno e convite são duas seções planas, cada uma com o seu título, separadas por filete (antes moravam
    // juntas numa moldura só).
    if (convite) {
      const bloco = no("section", "convite-amigo");
      const link = new URL(convite.link, location.origin).href;
      // Cartão 188: a URL não aparece na tela (era um campo com "127.0.0.1:8795/?convit…"). Fica a frase e o botão.
      // Cartão 350: "Copiar link" no jogo é só o link da sala (#saguao-copiar-link); este copia o convite de amigo.
      const pronto = no("span", "muted", "Seu link de convite está pronto para enviar.");
      const copiar = no("button", "botao-contorno", "Copiar convite");
      copiar.type = "button";
      copiar.addEventListener("click", async () => {
        if (await copiarLink(link)) { copiar.textContent = "Copiado"; return; }
        if (navigator.share) { navigator.share({ url: link }).catch(() => {}); return; }
        say("Não deu para copiar o link aqui. Tente de novo em instantes.");
      });
      bloco.append(no("h3", null, "Convide um amigo"),
        no("p", "muted", "Quando ele concluir a primeira missão, os dois ganham o " + convite.recompensa + "."
          + (convite.concluidos ? " Amigos que já chegaram lá: " + convite.concluidos + "." : "")), pronto, copiar);
      partes.push(bloco);
    }
    caixa.replaceChildren(...partes);
    caixa.hidden = !partes.length;
  }

  // Área de transferência; se o navegador recusar, o comando antigo num campo fora da tela (some na hora).
  async function copiarLink(texto) {
    try { await navigator.clipboard.writeText(texto); return true; } catch (_) { /* plano B */ }
    const campo = document.createElement("textarea");
    campo.value = texto;
    campo.setAttribute("readonly", "");
    campo.style.cssText = "position:fixed;left:-9999px;opacity:0";
    document.body.append(campo);
    campo.select();
    try { return document.execCommand("copy"); } catch (_) { return false; } finally { campo.remove(); }
  }

  window.rpgRetorno = { montar };
})();
