// Casa do Herói (cartão 120): liga o botão Casa do hub; a tela (casa.js + casa.css) baixa no primeiro uso.
(function () {
  let p;
  window.rpgCasaCarregar = () => p || (p = new Promise((ok, falhou) => {
    const s = document.createElement("script");
    s.src = "/static/casa.js?v=1";
    s.onload = () => ok(window.rpgCasa);
    s.onerror = () => { p = null; falhou(new Error("A Casa não carregou. Tente novamente.")); };
    document.head.append(s);
  }));
  for (const b of document.querySelectorAll("#hub-casa, #lista-casa")) {
    b.onclick = async () => {
      const id = cidadePersonagemId;
      if (!id) return say("Escolha um herói para abrir a Casa.");
      b.disabled = true;
      try {
        const casa = await window.rpgCasaCarregar();
        if (id === cidadePersonagemId) await casa.abrir(id);
      } catch (erro) {
        say(erro.message);
      } finally {
        b.disabled = false;
      }
    };
  }
})();
