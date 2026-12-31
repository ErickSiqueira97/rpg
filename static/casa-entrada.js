// Casa do Herói (cartão 120): liga o botão Casa do hub; a tela (casa.js + casa.css) baixa no primeiro uso.
(function () {
  let p;
  window.rpgCasaCarregar = () => p || (p = new Promise((ok) => {
    const s = document.createElement("script");
    s.src = "/static/casa.js?v=1";
    s.onload = () => ok(window.rpgCasa);
    s.onerror = () => { p = null; };
    document.head.append(s);
  }));
  const b = document.querySelector("#hub-casa");
  if (b) b.onclick = () => rpgCasaCarregar().then((c) => c.abrir(localStorage.getItem("hubPersonagemId")));
})();
