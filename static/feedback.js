// Relatos dos jogadores (bugs, melhorias, ideias): a aventura aberta vai junto como contexto.
// Carregado só no primeiro toque em "Fale com a gente" (fora da primeira tela; static/app.js importa sob demanda).
let ligado = false;

export function abrir({ api, say, onde }) {
  const dialogo = document.querySelector("#feedback-dialog");
  if (!ligado) {
    ligado = true;
    document.querySelector("#feedback-cancelar").addEventListener("click", () => dialogo.close());
    document.querySelector("[data-feedback-fechar]").addEventListener("click", () => dialogo.close());
    document.querySelector("#feedback-form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const enviar = document.querySelector("#feedback-enviar");
      enviar.disabled = true;
      try {
        const data = await api("/api/feedback", {
          method: "POST",
          body: JSON.stringify({
            tipo: document.querySelector("#feedback-tipo").value,
            texto: document.querySelector("#feedback-texto").value,
            ...onde(),
          }),
        });
        dialogo.close();
        say(data.mensagem);
      } catch (error) {
        say(error.message);
      } finally {
        enviar.disabled = false;
      }
    });
  }
  document.querySelector("#feedback-texto").value = "";
  dialogo.showModal();
}
