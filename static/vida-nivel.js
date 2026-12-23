// Subida de nível com rolagem de vida (pedido do Erick, 23/12). Carregado tarde (rpgCarregarTardio), nunca na
// primeira tela. Quando a ficha tem níveis com o PV pendente (ficha.vidaPendente), abre o momento:
// "Você subiu para o nível N — rode o dado para subir sua vida". O jogador toca em "Rolar o d10"; quem rola é o
// servidor (POST /api/personagens/<id>/vida-nivel), aqui só se encena e se mostra a conta que voltou.
// Várias subidas: uma rolagem por nível, em sequência. Fechou no meio: a pendência fica na ficha e o momento volta.
// Componente plano (regra 10): a borda é só do diálogo e do dado.
(function () {
  const CSS = "/static/vida-nivel.css?v=1";
  const reduzido = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Herói cujo momento o jogador fechou sem rolar: o saguão e a entrada na missão não reabrem na mesma visita;
  // o fim de um turno reabre (forcar), e recarregar a página também. A pendência nunca sai da ficha.
  const adiados = new Set();
  let dialogo = null;
  let aberto = false;

  function garantirCss() {
    if (document.querySelector("link[data-vida-nivel]")) return;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = CSS;
    link.dataset.vidaNivel = "true";
    document.head.append(link);
  }

  function el(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto != null) no.textContent = texto;
    return no;
  }

  const SVG = "http://www.w3.org/2000/svg";
  // Silhueta do dado pela quantidade de faces (d6 quadrado, d8 losango, d10 pipa, d12 pentágono).
  const FORMAS = {
    6: "10,10 90,10 90,90 10,90",
    8: "50,4 94,50 50,96 6,50",
    10: "50,4 94,40 50,96 6,40",
    12: "50,4 96,38 78,94 22,94 4,38",
  };

  function dadoSvg() {
    const svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 100 100");
    svg.setAttribute("class", "vida-dado");
    svg.setAttribute("aria-hidden", "true");
    const forma = document.createElementNS(SVG, "polygon");
    forma.setAttribute("class", "vida-dado-forma");
    const valor = document.createElementNS(SVG, "text");
    valor.setAttribute("class", "vida-dado-valor");
    valor.setAttribute("x", "50");
    valor.setAttribute("y", "52");
    valor.setAttribute("text-anchor", "middle");
    valor.setAttribute("dominant-baseline", "middle");
    svg.append(forma, valor);
    return svg;
  }

  function montar() {
    dialogo = el("dialog", "gravura perfil vida-nivel");
    dialogo.setAttribute("aria-labelledby", "vida-nivel-titulo");
    dialogo.setAttribute("aria-describedby", "vida-nivel-texto");
    const titulo = el("h2", "vida-nivel-titulo");
    titulo.id = "vida-nivel-titulo";
    const texto = el("p", "vida-nivel-texto");
    texto.id = "vida-nivel-texto";
    const conta = el("p", "vida-nivel-conta");
    conta.setAttribute("aria-live", "polite");
    const pv = el("p", "vida-nivel-pv");
    const botao = el("button", "botao-selo vida-nivel-rolar");
    botao.type = "button";
    dialogo.append(titulo, texto, dadoSvg(), conta, pv, botao);
    document.body.append(dialogo);
  }

  const pendentes = (ficha) => {
    const p = ficha && ficha.ficha && ficha.ficha.vidaPendente;
    return Array.isArray(p) ? p.map(Number).filter((n) => n >= 2).sort((a, b) => a - b) : [];
  };
  const dadoDa = (ficha) => Number((ficha && ficha.ficha && ficha.ficha.dado) || 0) || 8;
  const sinal = (v) => (v >= 0 ? "+" + v : String(v));
  // "Rolar o d10": na fonte de título (versalete, algarismos antigos) o "d10" se lia "dio"; o nome do dado vai na
  // fonte do texto, com algarismos alinhados.
  function rotuloRolar(botao, lados) {
    botao.replaceChildren("Rolar o ", el("span", "vida-nivel-nome-dado", "d" + lados));
  }

  function prepararNivel(nivel, lados) {
    dialogo.querySelector(".vida-nivel-titulo").textContent = "Você subiu para o nível " + nivel;
    dialogo.querySelector(".vida-nivel-texto").textContent = "Rode o dado para subir sua vida.";
    dialogo.querySelector(".vida-dado-forma").setAttribute("points", FORMAS[lados] || FORMAS[10]);
    dialogo.querySelector(".vida-dado-valor").textContent = "d" + lados;
    dialogo.querySelector(".vida-dado").dataset.estado = "parado";
    dialogo.querySelector(".vida-nivel-conta").textContent = "";
    dialogo.querySelector(".vida-nivel-pv").textContent = "";
    const botao = dialogo.querySelector(".vida-nivel-rolar");
    rotuloRolar(botao, lados);
    botao.disabled = false;
    botao.dataset.acao = "rolar";
  }

  // Encena o dado girando até a resposta chegar (no mínimo ~0,9 s); com movimento reduzido, só o valor final.
  async function encenar(lados, pedido) {
    const svg = dialogo.querySelector(".vida-dado");
    const valor = dialogo.querySelector(".vida-dado-valor");
    if (reduzido()) return pedido;
    svg.dataset.estado = "rolando";
    let girando = true;
    const giro = setInterval(() => {
      if (girando) valor.textContent = String(1 + Math.floor(Math.random() * lados));
    }, 70);
    try {
      const [resposta] = await Promise.all([pedido, new Promise((r) => setTimeout(r, 900))]);
      return resposta;
    } finally {
      girando = false;
      clearInterval(giro);
    }
  }

  function mostrarResultado(r, resposta, sagaId) {
    const svg = dialogo.querySelector(".vida-dado");
    svg.dataset.estado = "caiu";
    dialogo.querySelector(".vida-dado-valor").textContent = String(r.face);
    const partes = ["Tirou " + r.face + " no d" + r.dado, "Vigor " + sinal(r.vigor)];
    if (r.robustez) partes.push("Robustez +" + r.robustez);
    const minimo = r.face + r.vigor + r.robustez < 1 ? " (mínimo 1)" : "";
    dialogo.querySelector(".vida-nivel-conta").textContent = partes.join(" · ") + " = +" + r.ganho + " PV" + minimo;
    const linhas = ["PV máximo " + r.vidaMaxAntes + " → " + r.vidaMax];
    const missoes = resposta.missoes || [];
    const daqui = missoes.find((m) => sagaId && m.sagaId === sagaId);
    if (daqui) linhas.push("PV agora " + daqui.vidaAntes + " → " + daqui.vida);
    else if (missoes.length) linhas.push("O PV atual das suas missões em andamento subiu junto.");
    dialogo.querySelector(".vida-nivel-pv").textContent = linhas.join(" · ");
    if (window.rpgTom) window.rpgTom("nivel");
  }

  // abrir(ficha, { api, sagaId, aoRolar, forcar }) -> Promise<{ rolou }>. Sem pendência ou já aberto, não faz nada.
  async function abrir(ficha, opcoes) {
    const o = opcoes || {};
    if (!ficha || aberto || !pendentes(ficha).length || typeof o.api !== "function") return { rolou: false };
    if (adiados.has(ficha.id) && !o.forcar) return { rolou: false };
    garantirCss();
    if (!dialogo) montar();
    aberto = true;
    adiados.delete(ficha.id);
    const quemAbriu = document.activeElement;
    let fila = pendentes(ficha);
    let lados = dadoDa(ficha);
    let rolou = false;
    const botao = dialogo.querySelector(".vida-nivel-rolar");
    prepararNivel(fila[0], lados);
    return new Promise((resolver) => {
      botao.onclick = async () => {
        if (botao.dataset.acao === "fechar") { dialogo.close(); return; }
        if (botao.dataset.acao === "proximo") { prepararNivel(fila[0], lados); return; }
        botao.disabled = true;
        botao.textContent = "Rolando…";
        let resposta;
        try {
          resposta = await encenar(lados, o.api("/api/personagens/" + encodeURIComponent(ficha.id) + "/vida-nivel", { method: "POST", body: "{}" }));
        } catch (error) {
          dialogo.querySelector(".vida-dado").dataset.estado = "parado";
          dialogo.querySelector(".vida-dado-valor").textContent = "d" + lados;
          dialogo.querySelector(".vida-nivel-conta").textContent = "Não deu para rolar agora. Tente de novo.";
          rotuloRolar(botao, lados);
          botao.disabled = false;
          return;
        }
        const r = resposta && resposta.rolagem;
        if (resposta && resposta.personagem) {
          fila = pendentes(resposta.personagem);
          lados = dadoDa(resposta.personagem);
        }
        if (r) {
          rolou = true;
          mostrarResultado(r, resposta, o.sagaId || "");
          if (typeof o.aoRolar === "function") {
            try { o.aoRolar(resposta); } catch (error) { console.warn("Vida rolada sem atualizar a tela:", error); }
          }
        }
        botao.disabled = false;
        if (fila.length) {
          botao.textContent = "Rolar a vida do nível " + fila[0];
          botao.dataset.acao = "proximo";
        } else {
          botao.textContent = "Continuar";
          botao.dataset.acao = "fechar";
        }
        botao.focus();
      };
      dialogo.addEventListener("close", () => {
        botao.onclick = null;
        aberto = false;
        if (fila.length) adiados.add(ficha.id);
        if (quemAbriu && typeof quemAbriu.focus === "function") quemAbriu.focus();
        resolver({ rolou });
      }, { once: true });
      dialogo.showModal();
      botao.focus();
    });
  }

  // Momento aberto agora, ou fechado pelo jogador nesta visita: quem chama (a mesa, a cada leitura) não insiste.
  const ocupado = (id) => aberto || adiados.has(id);

  window.rpgVidaNivel = { abrir, pendentes, ocupado };
})();
