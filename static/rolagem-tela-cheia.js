// Rolagem do dado em tela cheia (Anime.js Onda 2, cartão 104). A moldura da cena da mesa (mesa-jogo.js, jogarPedido):
// a faixa do passo e a área da mesa (os mesmos nós, o mesmo canvas, o dado do próprio jogo) passam para um palco que toma
// a tela inteira: na espera do clique com o "Lançar" embaixo da mesa, e enquanto os dados rolam limpo e sem botões. No
// fim da cena voltam para o lugar no cartão. A sequência de passos continua sendo a verdade: aqui nada decide número nem ritmo.
// - Crítico: anel dourado ao redor do dado e brasas saindo dele, e só isso. Falha crítica: véu escuro e a mesa cai
//   seca. Rolagem comum: nada além do dado ampliado e do destaque de sempre.
// - Só transform/opacity, pelo ajudante (static/animar.js). O estado final é o CSS: anel parado, brasas invisíveis.
// - Durante a animação, toque (ou Enter/Espaço/Esc) no palco = o "Pular" da barra: todos os passos se resolvem e o palco fecha.
// - Movimento reduzido: o palco não abre, a rolagem fica inline como sempre. Sem o Anime.js o palco abre parado.
// - A folha (rolagem-tela-cheia.css) liga quando este módulo chega, fora da primeira tela. Antes dela, o lance fica inline;
//   a cena espera a folha um instante antes do primeiro lance (esperarFolha), senão o Rápido rolava inteiro na caixa.
// - Cartão 270 (o Erick: "já em tela cheia, com o botão de lançar"): quando a cena espera o clique, o palco abre JÁ na
//   espera (espera()), com a faixa, a mesa e os controles do próprio cartão (o "Lançar o d20"). O botão (ou Enter/Espaço)
//   lança e o dado rola no mesmo palco, sem botões.
// - Cartão 320: na espera, tocar no fundo não pode acionar Pular, que também dispara o lance.

const FOLHA = "/static/rolagem-tela-cheia.css?v=2";
const BRASAS = 12;

let folha = null;
let avisarFolha = () => {};
const folhaChegou = new Promise((r) => { avisarFolha = r; });
function ligarFolha() {
  if (folha || typeof document === "undefined" || !document.head || typeof document.createElement !== "function") return;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = FOLHA;
  folha = { pronta: false };
  const marca = folha;
  link.onload = () => { marca.pronta = true; avisarFolha(); };
  link.onerror = () => { link.remove(); if (folha === marca) folha = null; };
  document.head.append(link);
}
ligarFolha();

export const folhaPronta = () => Boolean(folha && folha.pronta);

// Espera a folha chegar por no máximo `ms` (o módulo baixou junto com a cena: a folha costuma estar a caminho). Devolve se
// ela está pronta. Sem folha, o palco não abre (nada de palco sem estilo) e a cena segue inline.
export function esperarFolha(ms = 1200) {
  if (folhaPronta()) return Promise.resolve(true);
  if (!folha || reduzido()) return Promise.resolve(false);
  let teto = null;
  return Promise.race([folhaChegou, new Promise((r) => { teto = setTimeout(r, ms); })])
    .then(() => { clearTimeout(teto); return folhaPronta(); });
}

function reduzido() {
  return typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function no(classe) {
  const el = document.createElement("div");
  el.className = classe;
  return el;
}

// Destino de cada brasa: ângulos fixos, em leque, com distância alternada (nada aqui depende do resultado).
export function destinosDasBrasas(n = BRASAS) {
  return Array.from({ length: n }, (_, i) => {
    const angulo = (i / n) * Math.PI * 2 - Math.PI / 2 + (i % 2 ? 0.18 : -0.12);
    const raio = 92 + (i % 3) * 22;
    return { x: Math.round(Math.cos(angulo) * raio), y: Math.round(Math.sin(angulo) * raio) - 18 };
  });
}

// opcoes: { caixa, faixa, area, controles, aoTocar, aoConfirmar }. aoTocar é o "Pular" da cena; controles é a linha do
// "Lançar" do cartão e aoConfirmar o Enter/Espaço que lança, os dois só valem na espera. Devolve null quando a tela cheia
// não vale (movimento reduzido, sem DOM de página): a cena segue inline, sem nenhum gancho a mais.
export function criarTelaCheia({ caixa, faixa, area, controles, aoTocar, aoConfirmar } = {}) {
  if (typeof document === "undefined" || !document.body || !faixa || !area || reduzido()) return null;
  if (typeof window !== "undefined" && typeof window.rpgPrepararAnimacao === "function") window.rpgPrepararAnimacao();
  const palco = no("rtc-palco");
  palco.setAttribute("role", "group");
  // Cartão 367: o nome do palco segue o momento. Na espera, quem decide é o Lançar (tocar no fundo não pula, cartão 320);
  // durante o lance, tocar ou Enter, Espaço e Esc mostram o resultado na hora.
  const NOME_ESPERA = "Rolagem do dado. Use o botão Lançar para rolar.";
  const NOME_LANCE = "Rolagem do dado. Toque, ou aperte Enter, para ver o resultado.";
  palco.setAttribute("aria-label", NOME_LANCE);
  const veu = no("rtc-veu");
  const mesa = no("rtc-mesa");
  const dica = no("rtc-dica");
  dica.textContent = "Toque para ver o resultado";
  dica.setAttribute("aria-hidden", "true");
  palco.append(veu, mesa, dica);
  let aberta = false;
  let volta = null;
  let voltaControles = null;
  let efeitos = [];
  const esperando = () => palco.dataset.esperando === "true";

  // Na espera, o clique do botão segue para esperarClique e mesa.lancar sem passar por pularTudo.
  const tocou = () => {
    if (aberta && !esperando() && aoTocar) aoTocar();
  };
  const tecla = (evento) => {
    if (!aberta || !["Enter", " ", "Escape"].includes(evento.key)) return;
    evento.preventDefault();
    evento.stopPropagation();
    if (esperando() && evento.key !== "Escape") { if (aoConfirmar) aoConfirmar(); }
    else tocou();
  };
  palco.addEventListener("pointerdown", tocou);

  const animar = () => (typeof window !== "undefined" && window.rpgAnimar ? window.rpgAnimar : null);

  function limparMomento() {
    for (const el of efeitos.splice(0)) el.remove();
    delete palco.dataset.momento;
  }

  // Abre o palco (a entrada anima uma vez só). Devolve se está aberto.
  function abrir() {
    if (aberta) return true;
    if (!folhaPronta() || reduzido()) return false;
    volta = { pai: area.parentNode, antes: area.nextSibling };
    if (!volta.pai) return false;
    const destino = (caixa && typeof caixa.closest === "function" && caixa.closest("dialog[open]")) || document.body;
    mesa.append(area);
    palco.insertBefore(faixa, mesa);
    destino.append(palco);
    aberta = true;
    document.addEventListener("keydown", tecla, true);
    const a = animar();
    if (a) a.sequencia([
      { alvos: veu, params: { opacity: { from: 0 }, duration: 160, ease: "out(2)" } },
      { alvos: mesa, params: { scale: { from: 0.94 }, opacity: { from: 0 }, duration: 240, ease: "out(3)" }, em: 0 },
    ], 260);
    return true;
  }

  // Um lance começa: abre o palco (se ainda não estava), sai da espera e limpa o momento do lance anterior.
  function lance() {
    if (!abrir()) return false;
    delete palco.dataset.esperando;
    palco.setAttribute("aria-label", NOME_LANCE);
    limparMomento();
    return true;
  }

  // A cena vai esperar o clique: o palco abre (ou continua aberto) com os controles do cartão embaixo da mesa.
  function espera() {
    if (!abrir()) return false;
    limparMomento();
    palco.dataset.esperando = "true";
    palco.setAttribute("aria-label", NOME_ESPERA);
    if (controles && controles.parentNode !== palco) {
      voltaControles = { pai: controles.parentNode, antes: controles.nextSibling };
      palco.insertBefore(controles, dica);
      // A linha do Lançar guarda a altura da espera: no clique o botão some (o [hidden] da casa tira o espaço), mas a
      // mesa não pode mudar de tamanho no meio do lance.
      const alto = typeof controles.getBoundingClientRect === "function" ? controles.getBoundingClientRect().height : 0;
      if (alto > 0 && controles.style) controles.style.minHeight = Math.ceil(alto) + "px";
    }
    return true;
  }

  // O momento do seu d20 (o servidor decidiu: 20 ou 1 natural). posicao: { x, y } do dado em fração da mesa.
  function momento(tipo, { posicao, rapido } = {}) {
    if (!aberta || (tipo !== "critico" && tipo !== "falha")) return false;
    limparMomento();
    palco.dataset.momento = tipo;
    const k = rapido ? 0.6 : 1;
    const a = animar();
    if (tipo === "falha") {
      // Peso: a sombra fecha em volta da mesa e a mesa cai curta e para seca (sem quique, sem brilho).
      const peso = no("rtc-peso");
      mesa.append(peso);
      efeitos.push(peso);
      if (a) a.sequencia([
        { alvos: peso, params: { opacity: { from: 0 }, duration: 380 * k, ease: "out(2)" } },
        { alvos: mesa, params: { translateY: { from: -18 }, scale: { from: 1.03 }, duration: 260 * k, ease: "in(3)" }, em: 0 },
      ], 400 * k);
      return true;
    }
    const centro = posicao && Number.isFinite(posicao.x) && Number.isFinite(posicao.y) ? posicao : { x: 0.5, y: 0.5 };
    const anel = no("rtc-anel");
    anel.style.left = (centro.x * 100).toFixed(2) + "%";
    anel.style.top = (centro.y * 100).toFixed(2) + "%";
    const brasas = destinosDasBrasas().map(() => no("rtc-brasa"));
    const nucleo = no("rtc-anel-nucleo");
    anel.append(nucleo, ...brasas);
    mesa.append(anel);
    efeitos.push(anel);
    if (a) {
      const destinos = destinosDasBrasas();
      a.sequencia([
        { alvos: nucleo, params: { scale: { from: 0.45 }, opacity: { from: 0 }, duration: 420 * k, ease: "outBack(1.6)" } },
        { alvos: brasas, params: {
          translateX: { to: (_el, i) => destinos[i].x }, translateY: { to: (_el, i) => destinos[i].y },
          scale: { from: 1.2, to: 0.4 }, opacity: { from: 1 }, duration: 760 * k, ease: "out(3)",
          delay: (_el, i) => (i % 4) * 30 * k,
        }, em: 90 * k },
      ], 900 * k);
    }
    return true;
  }

  // Fecha na hora (o estado volta inteiro ao cartão, controles inclusive): no fim da cena.
  function fechar() {
    if (!aberta) return;
    aberta = false;
    document.removeEventListener("keydown", tecla, true);
    limparMomento();
    delete palco.dataset.esperando;
    if (voltaControles && voltaControles.pai) {
      const antes = voltaControles.antes && voltaControles.antes.parentNode === voltaControles.pai ? voltaControles.antes : null;
      voltaControles.pai.insertBefore(controles, antes);
      if (controles.style) controles.style.minHeight = "";
    }
    voltaControles = null;
    if (volta && volta.pai) {
      const antes = volta.antes && volta.antes.parentNode === volta.pai ? volta.antes : null;
      volta.pai.insertBefore(faixa, antes);
      volta.pai.insertBefore(area, antes);
    }
    volta = null;
    palco.remove();
  }

  return { lance, espera, momento, fechar, get aberta() { return aberta; }, palco };
}
