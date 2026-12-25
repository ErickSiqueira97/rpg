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


// O crédito SRD mora SÓ aqui (cartão 186): um lugar único, dentro da folha de Créditos — fora do
// fluxo das telas, sem dobra solta no rodapé, sem cópia na Loja, no Bestiário ou na Mesa.
// O texto de atribuição é o exigido pela licença CC BY 4.0 e fica como letra miúda da folha.
function blocoSrd() {
  const secao = no("section", "creditos-bloco creditos-srd-bloco");
  const fio = no("div", "creditos-fio");
  fio.setAttribute("aria-hidden", "true");
  fio.append(no("span"));
  const texto = no("p", "creditos-srd-texto");
  texto.append("Regras traduzidas e adaptadas do SRD 5.2.1. This work includes material from the System Reference Document 5.2.1 (\u201cSRD 5.2.1\u201d) by Wizards of the Coast LLC, available at ");
  const a1 = no("a", "", "https://www.dndbeyond.com/srd");
  a1.href = "https://www.dndbeyond.com/srd"; a1.rel = "noopener noreferrer"; a1.target = "_blank";
  texto.append(a1, ". The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at ");
  const a2 = no("a", "", "https://creativecommons.org/licenses/by/4.0/legalcode");
  a2.href = "https://creativecommons.org/licenses/by/4.0/legalcode"; a2.rel = "noopener noreferrer"; a2.target = "_blank";
  texto.append(a2, ".");
  secao.append(no("h3", "", "Regras e licença"), fio, texto);
  return secao;
}

export async function abrir({ api }) {
  const [dados] = await Promise.all([api("/api/creditos"), comEstilo()]);
  const pagina = no("div", "creditos-pagina");
  pagina.append(...dados.blocos.map(bloco), blocoSrd());
  // O item do menu some quando o menu fecha: ao fechar a folha, o foco volta para o avatar.
  document.querySelector("#menu-conta > summary").focus();
  window.rpgFolha.abrir({ titulo: "Créditos", corpo: [pagina], classe: "creditos" });
}
