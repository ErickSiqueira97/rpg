// Créditos do jogo: abre na folha de papel da casa (static/folha.js). Os blocos e os nomes vêm de
// app/dados/creditos.json por /api/creditos. Carregado só no primeiro toque em "Créditos" (app.js importa sob demanda).
let estilo = null;

function no(tag, classe, texto) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (texto) e.textContent = texto;
  return e;
}

// A folha só abre com o estilo pronto; se ele falhar, os créditos abrem mesmo assim, no estilo comum da folha.
function comEstilo() {
  estilo = estilo || new Promise((pronto) => {
    const link = Object.assign(document.createElement("link"), { rel: "stylesheet", href: "/static/creditos.css?v=1" });
    link.onload = link.onerror = pronto;
    document.head.append(link);
  });
  return estilo;
}

function bloco({ titulo, nomes }) {
  const secao = no("section", "creditos-bloco");
  const fio = no("div", "creditos-fio");
  fio.setAttribute("aria-hidden", "true");
  fio.append(no("span"));
  const lista = no("ul", "creditos-nomes");
  lista.append(...nomes.map((nome) => no("li", "", nome)));
  secao.append(no("h3", "", titulo), fio, lista);
  return secao;
}

export async function abrir({ api }) {
  const [dados] = await Promise.all([api("/api/creditos"), comEstilo()]);
  const pagina = no("div", "creditos-pagina");
  pagina.append(...dados.blocos.map(bloco));
  // O item do menu some quando o menu fecha: ao fechar a folha, o foco volta para o avatar.
  document.querySelector("#menu-conta > summary").focus();
  window.rpgFolha.abrir({ titulo: "Créditos", corpo: [pagina], classe: "creditos" });
}
