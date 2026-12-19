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
    if (estado.disponivel) {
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
      partes.push(titulo, dias, texto, botao, saida);
    }
    if (convite) {
      const bloco = no("div", "convite-amigo");
      const link = new URL(convite.link, location.origin).href;
      const campo = no("input");
      campo.readOnly = true;
      campo.value = link;
      campo.setAttribute("aria-label", "Seu link de convite");
      const copiar = no("button", "botao-contorno", "Copiar link");
      copiar.type = "button";
      copiar.addEventListener("click", async () => {
        try { await navigator.clipboard.writeText(link); copiar.textContent = "Copiado"; } catch (_) { campo.select(); }
      });
      bloco.append(no("h3", null, "Convide um amigo"),
        no("p", "muted", "Quando ele concluir a primeira missão, os dois ganham o " + convite.recompensa + "."
          + (convite.concluidos ? " Amigos que já chegaram lá: " + convite.concluidos + "." : "")), campo, copiar);
      partes.push(bloco);
    }
    caixa.replaceChildren(...partes);
    caixa.hidden = !partes.length;
  }

  window.rpgRetorno = { montar };
})();
