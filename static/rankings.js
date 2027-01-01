// Painel de Rankings: a aba Rankings do lobby, o perfil público e "Minha vitrine".
// Carregado sob demanda por rankings-entrada.js. Usa api() e say() do app.js, rpgRetrato e rpgCosmeticos.
// O servidor é o juiz: posições, Fragmentos, variação e o que cada um pode exibir vêm de /api/rankings/*.
// Aqui só se desenha. Regras e textos: docs/rankings.md.

// As listas são as do catálogo do servidor (/api/rankings/temporada): uma aba por lista, com o nome curto dela.
// Cartão 168 (auditoria 141-A10): o painel não guarda uma cópia própria das listas, para a aba e a lista nunca
// divergirem. Repetida no catálogo, uma lista ganha uma aba só.
export function abasDoCatalogo(catalogo) {
  const vistos = new Set();
  return (catalogo || []).filter((r) => r && r.id && (r.curto || r.nome) && !vistos.has(r.id) && vistos.add(r.id))
    .map((r) => [r.id, r.curto || r.nome]);
}
const LIGAS_COM_EMBLEMA = ["recruta", "andarilho", "guardiao", "veterano", "mestre", "lendas", "trono"];
const LIGA_CURTA = { recruta: "Recruta", andarilho: "Andarilho", guardiao: "Guardião", veterano: "Veterano", mestre: "Mestre", lendas: "Lendas", trono: "Trono" };

// Emblema da liga (arte em static/emblemas/, 96, 256 e 512 px). Decorativo: o nome da liga está sempre escrito ao lado.
export function emblema(liga, tamanho, classe) {
  const id = LIGAS_COM_EMBLEMA.includes(liga) ? liga : "recruta";
  const img = el("img", { className: "rk-emblema " + (classe || ""), alt: "", decoding: "async", draggable: false,
    src: "/static/emblemas/" + id + "-" + (tamanho === "pequeno" ? 96 : 256) + ".webp",
    srcset: tamanho === "pequeno" ? "/static/emblemas/" + id + "-96.webp 1x, /static/emblemas/" + id + "-256.webp 2x"
      : "/static/emblemas/" + id + "-256.webp 1x, /static/emblemas/" + id + "-512.webp 2x" });
  img.width = img.height = tamanho === "pequeno" ? 96 : 256;
  img.dataset.liga = id;
  return img;
}
const SVG = "http://www.w3.org/2000/svg";

const estado = { ranking: "liga", recorte: "geral", dados: null, eu: null, ligas: null, raiz: null, observador: null };

// ------------------------------------------------------------------ utilidades
function el(tag, props, filhos) {
  const n = document.createElement(tag);
  Object.entries(props || {}).forEach(([k, v]) => {
    if (v == null) return;
    if (k === "dataset") Object.assign(n.dataset, v);
    else if (k.startsWith("aria") || k === "role") n.setAttribute(k.replace(/^aria([A-Z])/, (_, l) => "aria-" + l.toLowerCase()), v);
    else n[k] = v;
  });
  (filhos || []).forEach((f) => f != null && f !== false && n.append(f));
  return n;
}
function s(tag, attrs, filhos) {
  const n = document.createElementNS(SVG, tag);
  Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, String(v)));
  (filhos || []).forEach((f) => f && n.append(f));
  return n;
}
const get = (caminho) => window.api(caminho);
const post = (caminho, corpo) => window.api(caminho, { method: "POST", body: JSON.stringify(corpo || {}) });
const plural = (n, um, varios) => n + " " + (n === 1 ? um : varios);
const faltam = (n) => (n === 1 ? "falta 1 Fragmento" : "faltam " + n + " Fragmentos");

function carregarCss() {
  if (document.querySelector('link[data-rankings]')) return;
  const link = el("link", { rel: "stylesheet", href: "/static/rankings.css?v=13" });
  link.dataset.rankings = "";
  document.head.append(link);
}

// Lasca partida (a marca da liga): n facetas em volta de um centro; "rachada" leva o risco do abandono.
export function lasca(facetas, opcoes) {
  const o = opcoes || {};
  const svg = s("svg", { viewBox: "-12 -12 24 24", class: "rk-lasca" + (o.classe ? " " + o.classe : ""), "aria-hidden": "true", focusable: "false" });
  const pontos = [];
  for (let i = 0; i < facetas; i++) {
    const a = (Math.PI * 2 * i) / facetas - Math.PI / 2;
    const r = i % 2 ? 7.2 : 10.5;
    pontos.push([r * Math.cos(a), r * Math.sin(a)]);
  }
  svg.append(s("path", { class: "rk-lasca-corpo", d: "M" + pontos.map((p) => p[0].toFixed(2) + " " + p[1].toFixed(2)).join(" L") + " Z" }));
  pontos.forEach((p, i) => i % 2 === 0 && svg.append(s("path", { class: "rk-lasca-faceta", d: "M0 0 L" + p[0].toFixed(2) + " " + p[1].toFixed(2) })));
  if (o.rachada) svg.append(s("path", { class: "rk-lasca-racha", d: "M-6 -9 L-1 -2 L-4 2 L2 9" }));
  return svg;
}

// Trono vazio: espaldar alto, assento e pernas, sem ninguém.
export function trono(classe) {
  return s("svg", { viewBox: "0 0 24 24", class: "rk-trono" + (classe ? " " + classe : ""), "aria-hidden": "true", focusable: "false" }, [
    s("path", { d: "M7 21v-6h10v6M6 15h12M8 15V5.5L12 3l4 2.5V15M10 8h4" }),
  ]);
}

function escudo(cheio) {
  return s("svg", { viewBox: "0 0 24 24", class: "rk-escudo" + (cheio ? " rk-escudo-cheio" : ""), "aria-hidden": "true", focusable: "false" }, [
    s("path", { d: "M12 3 4.5 6v5.5c0 4.6 3.2 8.2 7.5 9.5 4.3-1.3 7.5-4.9 7.5-9.5V6Z" }),
  ]);
}

function variacao(linha) {
  if (linha.novo) return el("span", { className: "rk-var rk-var-novo", textContent: "novo" });
  const v = linha.variacao;
  if (v == null || v === 0) return null;
  const subiu = v > 0;
  return el("span", { className: "rk-var " + (subiu ? "rk-var-sobe" : "rk-var-desce"), textContent: (subiu ? "▲" : "▼") + Math.abs(v),
    ariaLabel: (subiu ? "subiu " : "caiu ") + plural(Math.abs(v), "posição", "posições") + " desde ontem" });
}

// Cartão 383: nos Rankings, o herói sem foto nem gravura é o capuz da vitrine, nunca o estudo de proporção.
function avatar(heroi, moldura, liga) {
  const caixa = window.rpgRetrato && window.rpgRetrato.avatar ? window.rpgRetrato.avatar({ ...heroi, semEstudo: true }) : el("span", { className: "avatar" });
  caixa.classList.add("rk-avatar");
  caixa.dataset.moldura = moldura || "simples";
  if (liga) caixa.dataset.liga = liga;
  return caixa;
}

// Chip curto da liga ("Guardião II", "Lendas · 4", "Trono"): uma linha só, sem quebrar.
export function textoDoChip(l) {
  if (!l || !l.liga) return "";
  if (l.trono) return "Trono";
  if (l.liga === "lendas") return "Lendas" + (l.fragmentos != null ? " · " + l.fragmentos : "");
  const divisao = String(l.posicaoNome || "").split(" ").pop();
  return LIGA_CURTA[l.liga] + (/^I{1,3}$/.test(divisao) ? " " + divisao : "");
}
function chipLiga(l) {
  const texto = textoDoChip(l);
  if (!texto) return null;
  return el("span", { className: "rk-chip", dataset: { liga: l.trono ? "trono" : l.liga }, title: l.trono ? "Trono Vazio" : l.posicaoNome || "" },
    [emblema(l.trono ? "trono" : l.liga, "pequeno", "rk-chip-emblema"), el("span", { textContent: texto })]);
}

export function valorDaLinha(ranking, l) {
  if (ranking === "liga") return l.posicaoNome + (l.liga === "lendas" ? " · " + l.fragmentos : "");
  if (ranking === "nivel") return "Nível " + l.valor;
  if (ranking === "poder") return l.valor + " de poder";
  if (ranking === "conquistas") return l.valor + " de honra";
  if (ranking === "bestiario") return plural(l.valor, "espécie", "espécies");
  if (ranking === "torre") return l.valor + "º andar";
  return plural(l.valor, "vitória", "vitórias");
}

// ------------------------------------------------------------------ cabeçalho e escada das ligas
function cabecalho(temporada, liga) {
  const nota = temporada
    ? temporada.nome + " · " + (temporada.diasRestantes === 1 ? "falta 1 dia" : "faltam " + temporada.diasRestantes + " dias")
    : "A liga ainda não começou. Os outros rankings já valem.";
  return el("header", { className: "rk-temporada" }, [
    // A marca do painel é o emblema da sua liga (Recruta antes da primeira partida).
    emblema(liga ? (liga.trono ? "trono" : liga.liga) : "recruta", "pequeno", "rk-marca"),
    el("div", {}, [el("h2", { textContent: "Rankings" }), el("p", { className: "rk-temporada-nota", textContent: nota })]),
  ]);
}

function premioTexto(r) {
  // Curto, para caber no cartão: o título tem o nome da própria liga.
  if (!r) return "";
  if (r.banner) return "Prêmio: banner " + r.banner;
  if (r.titulo && r.moldura) return "Prêmio: título e " + r.moldura;
  if (r.titulo) return "Prêmio: o título da liga";
  return "";
}

function assentosDoTrono(c) {
  // 10 assentos em arco (2 fileiras de 5): ocupado = a inicial do jogador num círculo dourado; vazio = o trono apagado.
  const ol = el("ol", { className: "rk-assentos", ariaLabel: "As 10 cadeiras do Trono Vazio: " + c.jogadores + " ocupadas" });
  for (let i = 0; i < c.vagas; i++) {
    const dono = (c.nomes || [])[i];
    const li = el("li", { className: "rk-assento" + (dono ? " rk-assento-ocupado" : ""), dataset: { i: String(i % 5) } });
    if (dono) {
      const b = el("button", { type: "button", className: "rk-assento-botao", ariaLabel: (i + 1) + "ª cadeira: " + dono.usuario + ". Ver perfil",
        title: dono.usuario, textContent: (dono.usuario || "?").slice(0, 1).toUpperCase() });
      b.addEventListener("click", () => abrirPerfil(dono.usuario));
      li.append(b);
    } else {
      li.append(emblema("trono", "pequeno", "rk-assento-vazio"));
    }
    ol.append(li);
  }
  return ol;
}

function cartaoLiga(c, aberta) {
  const ehTrono = c.id === "trono";
  const art = el("article", { className: "rk-liga-carta" + (ehTrono ? " rk-liga-trono" : ""), dataset: { liga: c.id } });
  if (c.voceEsta) art.dataset.atual = "";
  const texto = el("div", { className: "rk-liga-texto" }, [el("h3", { textContent: c.nome })]);
  const regra = c.divisoes.length ? plural(c.fragmentosPorDivisao, "Fragmento", "Fragmentos") + " por divisão"
    : c.id === "lendas" ? "Sem divisão: conta o total" : "Os 10 primeiros das Lendas Vivas";
  texto.append(el("p", { className: "rk-liga-linha", textContent: regra }));
  const meu = estado.eu && estado.eu.liga;
  if (c.voceEsta && meu && !ehTrono) {
    texto.append(pips(meu, { animar: true }));
    if (meu.faltam > 0 && meu.proximaPosicao) texto.append(el("p", { className: "rk-liga-falta", textContent: (meu.faltam === 1 ? "falta 1" : "faltam " + meu.faltam) + " para " + meu.proximaPosicao }));
  } else if (aberta) {
    texto.append(el("p", { className: "rk-liga-linha", textContent: ehTrono ? c.jogadores + " de " + c.vagas + " cadeiras ocupadas"
      : plural(c.jogadores, "jogador", "jogadores") + " nesta liga" }));
  }
  const premio = premioTexto(c.recompensa);
  if (premio) texto.append(el("p", { className: "rk-liga-premio", textContent: premio }));
  if (c.derrotaNaoTira) texto.append(el("p", { className: "rk-liga-nota", textContent: "Derrota não tira Fragmento" }));
  art.append(el("div", { className: "rk-liga-cabeca" }, [el("div", { className: "rk-liga-emblema" }, [emblema(c.id, "grande", "rk-emblema-grande")]), texto]));
  if (c.voceEsta) art.append(el("span", { className: "rk-fita-voce", textContent: "Você está aqui" }));
  if (ehTrono && aberta) art.append(assentosDoTrono(c));
  return art;
}

// Cartão 386 (auditoria 108, R58 e R60): as ligas numa escada vertical, do Trono (em cima) ao Recruta (embaixo). O
// carrossel tinha 7 pontos de 23 px (alvo pequeno demais) e cada liga era um cartão dentro do painel (quadrado
// dentro de quadrado). Agora cada degrau é uma linha plana, sem caixa; a sua liga abre com os Fragmentos, o que
// falta e o prêmio, e as outras ficam no nome e na regra.
// Cartão 424: sem temporada (RPG_LIGA_INICIO vazio no servidor), ninguém pode estar em liga nenhuma. A escada não
// conta jogadores nem mostra as 10 cadeiras apagadas: "0 jogadores nesta liga" em todos os degraus lia como
// ligas vazias. Ficam o nome e a regra de cada liga, e o cabeçalho diz que a liga ainda não começou.
export function escadaLigas(host, ligas) {
  const aberta = Boolean(ligas && ligas.temporada);
  const degraus = [...((ligas && ligas.ligas) || [])].reverse().map((c) =>
    el("li", { className: "rk-degrau", dataset: c.voceEsta ? { atual: "" } : {} }, [cartaoLiga(c, aberta)]));
  host.replaceChildren(el("ol", { className: "rk-escada", ariaLabel: "Ligas da temporada, da mais alta à de entrada" }, degraus));
}

// ------------------------------------------------------------------ Minha posição
// Pips de Fragmento: um segmento por Fragmento da divisão, dourados quando cheios, com "1/2" ao lado.
// Microanimação: se o servidor mandar mais Fragmentos na mesma divisão do que da última vez (guardado no
// aparelho), os pips novos acendem. Só anima; o número é sempre o do servidor.
export function pipsNovos(antes, agora) {
  if (!antes || !agora || antes.chave !== agora.chave || agora.fragmentos <= antes.fragmentos) return [];
  const novos = [];
  for (let i = Math.max(0, antes.fragmentos); i < agora.fragmentos; i++) novos.push(i);
  return novos;
}

function lembrarFragmentos(liga) {
  const temporada = estado.info && estado.info.temporada ? estado.info.temporada.id : "";
  const agora = { chave: liga.liga + ":" + liga.divisao, fragmentos: liga.fragmentos };
  let antes = null;
  try {
    antes = JSON.parse(localStorage.getItem("rkFragmentos:" + temporada) || "null");
    localStorage.setItem("rkFragmentos:" + temporada, JSON.stringify(agora));
  } catch (e) { /* sem armazenamento: sem animação */ }
  return pipsNovos(antes, agora);
}

function pips(liga, opcoes) {
  const total = liga.fragmentosPorDivisao || 0;
  const caixa = el("div", { className: "rk-pips" + (total ? "" : " rk-pips-lenda") });
  if (!total) {
    caixa.append(lasca(8, { classe: "rk-lasca-acesa" }), el("strong", { className: "rk-pips-conta", textContent: String(liga.fragmentos) }),
      el("span", { className: "rk-pips-rotulo", textContent: liga.fragmentos === 1 ? "Fragmento" : "Fragmentos" }));
    return caixa;
  }
  const novos = opcoes && opcoes.animar ? lembrarFragmentos(liga) : [];
  const trilho = el("div", { className: "rk-pips-trilho", role: "img", ariaLabel: liga.fragmentos + " de " + total + " Fragmentos na divisão" });
  for (let i = 0; i < total; i++) {
    trilho.append(el("span", { className: "rk-pip" + (i < liga.fragmentos ? " rk-pip-cheio" : "") + (novos.includes(i) ? " rk-pip-novo" : "") }));
  }
  caixa.append(trilho, el("strong", { className: "rk-pips-conta", ariaHidden: "true", textContent: liga.fragmentos + "/" + total }),
    el("span", { className: "rk-pips-rotulo", textContent: total === 1 ? "Fragmento" : "Fragmentos" }));
  return caixa;
}

function barraFragmentos(liga) {
  return pips(liga, {});
}

const VD = { vitoria: ["V", "Vitória"], derrota: ["D", "Derrota"], abandono: ["A", "Abandono"] };
function ultimasVD(ultimas) {
  const lista = el("ol", { className: "rk-vd", ariaLabel: "Últimas partidas ranqueadas" });
  if (!ultimas.length) lista.append(el("li", { className: "rk-vd-vazio", textContent: "Nenhuma partida ainda." }));
  ultimas.forEach((u) => {
    const [letra, nome] = VD[u.resultado] || ["?", u.rotulo];
    lista.append(el("li", { className: "rk-vd-bola", dataset: { resultado: u.resultado }, title: u.rotulo,
      ariaLabel: nome + (u.fragmentos ? " (" + (u.fragmentos > 0 ? "+" : "") + u.fragmentos + ")" : ""), textContent: letra }));
  });
  return lista;
}

export function jogarRanqueada() {
  // A fila ranqueada mora em Duelos; a partida ranqueada de mesa se liga no saguão.
  if (typeof window.irParaTela === "function") window.irParaTela("duelos");
  // A fila fica dentro da sanfona. Repetir o atalho com o cartão aberto deve mantê-lo aberto.
  const modo = document.getElementById("duelo-modo-ranqueada");
  if (modo?.getAttribute("aria-expanded") === "false") modo.click();
  setTimeout(() => {
    const alvo = document.getElementById("ranqueada");
    if (!alvo) return;
    alvo.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    const botao = document.getElementById("ranqueada-entrar");
    if (botao && !botao.closest("[hidden]")) botao.focus({ preventScroll: true });
  }, 250);
}

// O botão da Liga em Rankings leva à fila de Duelos, onde o botão é "Entrar na fila" (static/index.html).
const IR_PARA_A_FILA = "Ir para a fila";

export function textoDoRival(rival) {
  if (!rival) return "";
  return "Supere " + rival.usuario + " por " + plural(rival.faltam, "Fragmento", "Fragmentos");
}

function duelo(eu) {
  const rival = eu.rival;
  const geral = eu.posicoes && eu.posicoes.liga;
  if (!rival) {
    if (!geral || geral.posicao !== 1) return null;
    return el("p", { className: "rk-duelo rk-duelo-topo" }, [trono("rk-trono-pequeno"), el("span", { textContent: "Você lidera a liga. Segure o 1º lugar." })]);
  }
  const lado = (heroi, moldura, liga, nome, pos, classe) => el("span", { className: "rk-duelo-lado " + classe }, [
    avatar(heroi, moldura, liga), el("span", { className: "rk-duelo-nome" }, [el("strong", { textContent: nome }), el("small", { textContent: pos + "º" })])]);
  const minha = eu.liga;
  const botao = el("button", { type: "button", className: "rk-duelo", ariaLabel: textoDoRival(rival) + ". Ver perfil de " + rival.usuario }, [
    el("span", { className: "rk-duelo-faixa" }, [
      lado({ nome: (rival.voce && rival.voce.heroi) || "Você", racaId: rival.voce && rival.voce.raca, corpo: rival.voce && rival.voce.corpo,
        retrato: rival.voce && rival.voce.foto },
        rival.voce && rival.voce.moldura, minha.trono ? "trono" : minha.liga, "Você", rival.posicao + 1, "rk-duelo-eu"),
      el("span", { className: "rk-duelo-x", textContent: "vs" }),
      lado({ nome: rival.heroi || rival.usuario, racaId: rival.raca, corpo: rival.corpo, retrato: rival.foto }, rival.moldura, rival.liga, rival.usuario, rival.posicao, "rk-duelo-ele"),
    ]),
    el("span", { className: "rk-duelo-texto", textContent: textoDoRival(rival) }),
  ]);
  botao.addEventListener("click", () => abrirPerfil(rival.usuario));
  return botao;
}

export function minhaPosicao(eu) {
  const caixa = el("section", { className: "rk-minha", ariaLabel: "Minha posição" });
  const liga = eu && eu.liga;
  if (!liga) {
    caixa.append(el("h3", { textContent: "Minha posição" }),
      el("p", { className: "rk-minha-vazio", textContent: "A Liga Ranqueada começa com a temporada. Até lá, veja onde você está nos outros rankings." }));
    return caixa;
  }
  // A escada das ligas já mostra a liga, os pips e quanto falta: aqui fica o que é só seu (posição, rival, escudos, últimas 5).
  const geral = eu.posicoes && eu.posicoes.liga;
  const escudos = el("span", { className: "rk-escudos", ariaLabel: liga.escudos + " de " + liga.maxEscudos + " escudos" });
  for (let i = 0; i < liga.maxEscudos; i++) escudos.append(escudo(i < liga.escudos));
  // Achado jogando em 30/12: este botão dizia "Jogar ranqueada" e o de Duelos, aonde ele leva, "Entrar na fila": o mesmo
  // caminho com dois nomes. Ele não entra na fila sozinho, só leva até lá; o nome agora diz isso (IR_PARA_A_FILA).
  const jogar = el("button", { type: "button", className: "rk-jogar", textContent: IR_PARA_A_FILA });
  jogar.addEventListener("click", jogarRanqueada);
  caixa.append(...[
    el("div", { className: "rk-minha-topo" }, [
      emblema(liga.trono ? "trono" : liga.liga, "pequeno", "rk-emblema-medio"),
      el("div", { className: "rk-minha-quem" }, [
        el("p", { className: "rk-minha-rotulo", textContent: "Minha posição" }),
        el("h3", {}, geral && geral.posicao ? [el("span", { className: "rk-ordinal", textContent: geral.posicao + "º" }), variacao({ variacao: geral.variacao })]
          : [document.createTextNode("Sem posição ainda")]),
        el("p", { className: "rk-minha-sub", textContent: liga.posicaoNome
          + (liga.fragmentosPorDivisao ? " · " + liga.fragmentos + "/" + liga.fragmentosPorDivisao + " Fragmentos" : "")
          + " · " + (liga.totalTemporada > 0 ? "+" : "") + liga.totalTemporada + " na temporada" }),
      ]),
    ]),
    duelo(eu),
    el("div", { className: "rk-minha-linha" }, [
      el("div", { className: "rk-minha-bloco" }, [el("p", { className: "rk-minha-rotulo", textContent: "Últimas 5" }), ultimasVD(liga.ultimas || [])]),
      el("div", { className: "rk-minha-bloco" }, [el("p", { className: "rk-minha-rotulo", textContent: "Escudos" }), escudos,
        el("small", { textContent: liga.escudos >= liga.maxEscudos ? "no máximo" : "próximo: " + liga.proximoEscudo.partidas + " de " + liga.proximoEscudo.de })]),
    ]),
    jogar,
  ].filter(Boolean));
  return caixa;
}

// ------------------------------------------------------------------ abas, recortes e lista
// Cartão 386 (R59): as abas e os recortes são faixas de uma linha que rolam para o lado (antes, grade 3+3+1 com
// "Torre" sozinha na largura toda). Rola só a faixa, nunca a página, até o item escolhido ficar inteiro à vista.
export function mostrarNaFaixa(faixa, alvo, folga = 8) {
  if (!faixa || !alvo || typeof faixa.getBoundingClientRect !== "function") return;
  const f = faixa.getBoundingClientRect();
  const a = alvo.getBoundingClientRect();
  if (a.left < f.left) faixa.scrollLeft -= f.left - a.left + folga;
  else if (a.right > f.right) faixa.scrollLeft += a.right - f.right + folga;
}

export function abas(catalogo) {
  const itens = abasDoCatalogo(catalogo);
  const lista = el("div", { role: "tablist", className: "rk-abas", ariaLabel: "Rankings" });
  itens.forEach(([id, nome]) => {
    const b = el("button", { type: "button", role: "tab", id: "rk-aba-" + id, textContent: nome, ariaSelected: String(id === estado.ranking),
      ariaControls: "rk-lista" });
    b.tabIndex = id === estado.ranking ? 0 : -1;
    b.addEventListener("click", () => trocarRanking(id));
    b.addEventListener("keydown", (e) => {
      const i = itens.findIndex(([r]) => r === id);
      const alvo = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : e.key === "Home" ? 0 : e.key === "End" ? itens.length - 1 : null;
      if (alvo == null) return;
      e.preventDefault();
      const novo = itens[(alvo + itens.length) % itens.length][0];
      trocarRanking(novo).then(() => document.getElementById("rk-aba-" + novo).focus());
    });
    lista.append(b);
  });
  return lista;
}

function rotuloRecorte(recorte) {
  if (recorte.startsWith("mundo:")) return recorte.slice(6);
  if (recorte.startsWith("guilda:")) return "Rank " + recorte.slice(7);
  return recorte === "amigos" ? "Amigos" : "Geral";
}

function recortes(info) {
  const caixa = el("div", { className: "rk-recortes", role: "group", ariaLabel: "Recorte" });
  const atual = estado.recorte;
  const pilula = (texto, ativo, acao, abre) => {
    const b = el("button", { type: "button", className: "rk-pilula", textContent: texto + (abre ? " ▾" : ""), ariaPressed: String(ativo) });
    if (abre) b.setAttribute("aria-haspopup", "dialog");
    b.addEventListener("click", acao);
    return b;
  };
  caixa.append(
    pilula("Geral", atual === "geral", () => trocarRecorte("geral")),
    pilula(atual.startsWith("mundo:") ? rotuloRecorte(atual) : "Mundo", atual.startsWith("mundo:"),
      () => folha("Mundo", info.mundos.map((m) => [m, "mundo:" + m])), true),
    pilula(atual.startsWith("guilda:") ? rotuloRecorte(atual) : "Guilda", atual.startsWith("guilda:"),
      () => folha("Rank de Guilda", info.ranks.map((r) => ["Rank " + r, "guilda:" + r])), true),
    pilula("Amigos", atual === "amigos", () => trocarRecorte("amigos")),
  );
  return caixa;
}

function folha(titulo, opcoes) {
  const lista = el("div", { className: "rk-folha-opcoes", role: "group", ariaLabel: titulo });
  opcoes.forEach(([rotulo, valor]) => {
    const b = el("button", { type: "button", className: "rk-pilula", textContent: rotulo, ariaPressed: String(estado.recorte === valor) });
    b.addEventListener("click", () => { window.rpgFolha.fechar(); trocarRecorte(valor); });
    lista.append(b);
  });
  window.rpgFolha.abrir({ titulo, subtitulo: "Escolha o recorte do ranking", corpo: [lista], classe: "rk-folha" });
}

// O que o leitor de tela ouve na linha e no pódio (cartão 383). Na Torre o recorde é do herói: ele vem primeiro, com a
// conta entre parênteses, porque é o perfil da conta que o toque abre.
export function rotuloDaLinha(ranking, l) {
  const quem = ranking === "torre" && l.heroi ? l.heroi + " (" + l.usuario + ")" : l.usuario;
  return l.posicao + "º, " + quem + ", " + valorDaLinha(ranking, l) + ". Ver perfil";
}

export function linha(ranking, l) {
  const li = el("li", { className: "rk-linha" + (l.voce ? " rk-linha-voce" : ""), dataset: { posicao: String(l.posicao) } });
  const botao = el("button", { type: "button", className: "rk-linha-botao", ariaLabel: rotuloDaLinha(ranking, l) });
  const pos = el("span", { className: "rk-pos" }, [el("span", { className: "rk-pos-num", textContent: String(l.posicao) }), variacao(l)]);
  // Cartão 188: o herói só vira 2ª linha quando diz algo novo ("liga_beta / Beta" e "quati / Quati" eram espelho).
  // Torre (cartão 215): o recorde é do herói, então a 2ª linha diz sempre quem subiu, o nível e a Via (ou a classe).
  const heroi = ranking === "torre" ? [l.heroi, l.nivel ? "nv " + l.nivel : "", l.via || l.classe].filter(Boolean).join(" · ")
    : l.heroi && !String(l.usuario).toLocaleLowerCase("pt-BR").includes(l.heroi.toLocaleLowerCase("pt-BR")) ? l.heroi : "";
  const nome = el("span", { className: "rk-nome" }, [
    el("strong", { textContent: l.voce ? l.usuario + " (você)" : l.usuario }),
    heroi || l.rankGuilda ? el("span", { className: "rk-nome-linha2" }, [
      heroi ? el("small", { textContent: heroi }) : null,
      l.rankGuilda ? el("span", { className: "rk-chip-guilda", dataset: { rank: l.rankGuilda }, textContent: "Rank " + l.rankGuilda }) : null,
    ]) : null,
  ]);
  const valor = el("span", { className: "rk-valor" }, ranking === "liga" ? [chipLiga(l)]
    : [el("span", { className: "rk-valor-num", textContent: valorDaLinha(ranking, l) }), chipLiga(l)]);
  botao.append(pos, avatar({ nome: l.heroi || l.usuario, racaId: l.raca, corpo: l.corpo, retrato: l.foto }, l.moldura, l.trono ? "trono" : l.liga), nome, valor);
  botao.addEventListener("click", () => abrirPerfil(l.usuario));
  li.append(botao);
  return li;
}

const LUGAR = { 1: "ouro", 2: "prata", 3: "bronze" };
export function podio(ranking, linhas) {
  const top = linhas.slice(0, 3);
  const ol = el("ol", { className: "rk-podio", ariaLabel: "Pódio" });
  top.forEach((l) => {
    const ligaId = l.trono ? "trono" : l.liga;
    const b = el("button", { type: "button", className: "rk-podio-botao", ariaLabel: rotuloDaLinha(ranking, l) }, [
      el("span", { className: "rk-podio-retrato" }, [
        avatar({ nome: l.heroi || l.usuario, racaId: l.raca, corpo: l.corpo, retrato: l.foto }, l.moldura, ligaId),
        ligaId ? emblema(ligaId, "pequeno", "rk-podio-emblema") : null,
      ]),
      el("strong", { className: "rk-podio-nome", textContent: l.voce ? "Você" : l.usuario }),
      el("span", { className: "rk-podio-valor", textContent: ranking === "liga" ? textoDoChip(l) : valorDaLinha(ranking, l) }),
      el("span", { className: "rk-podio-degrau" }, [el("span", { textContent: l.posicao + "º" })]),
    ]);
    b.addEventListener("click", () => abrirPerfil(l.usuario));
    ol.append(el("li", { className: "rk-podio-lugar" + (l.voce ? " rk-podio-voce" : ""), dataset: { lugar: LUGAR[l.posicao] } }, [b]));
  });
  return ol;
}

function vazio(dados) {
  const minhaLiga = estado.eu && estado.eu.liga ? (estado.eu.liga.trono ? "trono" : estado.eu.liga.liga) : "recruta";
  const caixa = el("div", { className: "rk-vazio" }, [emblema(minhaLiga, "pequeno", "rk-vazio-emblema")]);
  if (dados.ranking === "liga" && dados.temporada) {
    const jogar = el("button", { type: "button", className: "rk-jogar", textContent: IR_PARA_A_FILA });
    jogar.addEventListener("click", jogarRanqueada);
    caixa.append(el("p", { className: "rk-vazio-titulo", textContent: "Seja o primeiro da liga" }),
      el("p", { textContent: "Ninguém jogou uma partida ranqueada nesta temporada ainda." }), jogar);
    return caixa;
  }
  if (dados.ranking === "torre") {
    caixa.append(el("p", { className: "rk-vazio-titulo", textContent: dados.temporada ? "Ninguém subiu a Torre nesta temporada ainda"
      : "A Torre abre junto com a temporada da liga" }));
    return caixa;
  }
  caixa.append(el("p", { className: "rk-vazio-titulo", textContent: dados.ranking === "liga" ? "A liga ainda não começou"
    : estado.recorte === "amigos" ? "Seus amigos ainda não aparecem aqui" : "Ninguém neste recorte ainda" }));
  return caixa;
}

function lista(dados, caixaAncora) {
  const caixa = el("div", { className: "rk-lista-corpo", id: "rk-lista", role: "tabpanel", ariaLabelledby: "rk-aba-" + dados.ranking });
  if (!dados.linhas.length) {
    caixa.append(vazio(dados), caixaAncora);
    return caixa;
  }
  caixa.append(podio(dados.ranking, dados.linhas));
  // A âncora mora junto das linhas do 4º em diante: só gruda no pé enquanto elas estão na tela, nunca em cima do pódio.
  const ol = el("ol", { className: "rk-lista", start: 4 });
  dados.linhas.slice(3).forEach((l) => ol.append(linha(dados.ranking, l)));
  caixa.append(el("div", { className: "rk-lista-caixa" }, [ol, caixaAncora]));
  return caixa;
}

function ancora(dados) {
  const eu = dados.eu;
  const caixa = el("div", { className: "rk-ancora", ariaLabel: "Sua linha" });
  if (!eu) return caixa;
  const ol = el("ol", { className: "rk-lista rk-lista-ancora" }, [linha(dados.ranking, eu)]);
  caixa.append(ol);
  caixa.hidden = !dados.euForaDoTopo;
  return caixa;
}

// Barras presas que cobrem a lista: a de abas do lobby (embaixo, no celular) e a do topo, quando fixas.
const BARRAS_PRESAS = ["#lobby .lobby-nav", "body > .barra-superior", "[data-barra-fixa-baixo]"];

// A faixa onde o jogador enxerga a lista é a janela menos essas barras. Devolve o rootMargin do observador
// (negativo em cima e embaixo). `barras` são retângulos (top, bottom) das barras presas visíveis.
export function margemDaFaixa(alturaJanela, barras) {
  let topo = 0;
  let baixo = 0;
  (barras || []).forEach((r) => {
    if (!r || r.bottom <= r.top) return;
    if (r.top <= 0 && r.bottom > 0) topo = Math.max(topo, r.bottom);
    else if (r.bottom >= alturaJanela - 2 && r.top < alturaJanela) baixo = Math.max(baixo, alturaJanela - r.top);
  });
  const px = (n) => (n > 0 ? "-" + Math.ceil(n) + "px" : "0px");
  return px(topo) + " 0px " + px(baixo) + " 0px";
}

function barrasPresas() {
  if (typeof getComputedStyle !== "function") return [];
  return BARRAS_PRESAS.flatMap((sel) => Array.from(document.querySelectorAll(sel)))
    .filter((b) => !b.hidden && b.getClientRects().length && /fixed|sticky/.test(getComputedStyle(b).position))
    .map((b) => b.getBoundingClientRect());
}

// Cartão 168 (auditoria 141-A10): a linha do jogador aparece UMA vez. A âncora no pé ("Sua linha") só existe
// enquanto a linha de verdade não está à vista NEM um pouco, medida na faixa que o jogador enxerga. Antes o
// observador usava a janela inteira com limiar de 0,6: saindo por cima, com 31% da linha ainda à vista, a
// âncora já aparecia (a linha duas vezes); entrando por baixo, atrás da barra de abas, a âncora sumia com a
// linha ainda coberta (nenhuma vez).
export function vigiarMinhaLinha(raiz, caixaAncora, dados) {
  if (estado.observador) estado.observador.disconnect();
  estado.observador = null;
  if (!dados.eu || dados.euForaDoTopo || typeof IntersectionObserver !== "function") return;
  const minha = raiz.querySelector(".rk-podio-voce, .rk-lista:not(.rk-lista-ancora) .rk-linha-voce");
  if (!minha) return;
  // Minha linha está no topo 100, mas pode estar fora da tela: começa escondida e o observador decide.
  caixaAncora.hidden = true;
  const altura = (typeof window !== "undefined" && window.innerHeight) || 0;
  estado.margem = margemDaFaixa(altura, barrasPresas());
  estado.observador = new IntersectionObserver((entradas) => {
    entradas.forEach((e) => { caixaAncora.hidden = e.isIntersecting; });
  }, { threshold: 0, rootMargin: estado.margem });
  estado.observador.observe(minha);
}

// ------------------------------------------------------------------ montar a tela
async function desenharLista() {
  const raiz = estado.raiz;
  const area = raiz.querySelector(".rk-area-lista");
  const torre = estado.ranking === "torre"; // a Torre não tem recortes: o quadro é geral
  const q = "/api/rankings/" + estado.ranking + "?recorte=" + encodeURIComponent(torre ? "geral" : estado.recorte);
  area.setAttribute("aria-busy", "true");
  try {
    const dados = await get(q);
    estado.dados = dados;
    const cab = el("div", { className: "rk-lista-cabeca" }, [
      el("h3", { textContent: dados.nome }),
      el("p", { textContent: torre ? "Quem chegou mais longe · " + plural(dados.total, "herói", "heróis")
        : rotuloRecorte(estado.recorte) + " · " + plural(dados.total, "jogador", "jogadores") }),
    ]);
    const caixaAncora = ancora(dados);
    const faixaAbas = abas(estado.info.rankings);
    const faixaRecortes = torre ? null : recortes(estado.info);
    area.replaceChildren(...[faixaAbas, faixaRecortes, cab, lista(dados, caixaAncora)].filter(Boolean));
    // Cartão 386 (R59): abas e recortes rolam numa linha só; a escolhida entra à vista na própria faixa.
    const mostrar = () => {
      mostrarNaFaixa(faixaAbas, faixaAbas.querySelector('[aria-selected="true"]'));
      if (faixaRecortes) mostrarNaFaixa(faixaRecortes, faixaRecortes.querySelector('[aria-pressed="true"]'));
    };
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(mostrar); else mostrar();
    vigiarMinhaLinha(raiz, caixaAncora, dados);
    // Girar o celular ou mudar de largura muda as barras presas: a faixa da âncora é medida de novo.
    // (No celular o resize também vem da barra do navegador ao rolar: só refaz se a faixa mudou.)
    estado.revigiar = () => {
      if (margemDaFaixa(window.innerHeight || 0, barrasPresas()) !== estado.margem) vigiarMinhaLinha(raiz, caixaAncora, dados);
    };
    if (!estado.ouveTamanho) {
      estado.ouveTamanho = true;
      window.addEventListener("resize", () => estado.revigiar && estado.revigiar());
    }
  } finally {
    area.removeAttribute("aria-busy");
  }
}

async function trocarRanking(id) {
  estado.ranking = id;
  await desenharLista().catch((e) => window.say && window.say(e.message));
}

async function trocarRecorte(valor) {
  estado.recorte = valor;
  await desenharLista().catch((e) => window.say && window.say(e.message));
}

// A Guilda do herói escolhido (decisão do Erick, 21/12 22:04): o rank da Guilda e o "Pedir reavaliação" moram
// aqui, junto da liga — os botões saíram do topo de Aventuras. Quem sabe do herói é o app.js, pelas pontes
// window.rpgGuildaDoHeroi/rpgPedirReavaliacao; sem ponte ou sem herói escolhido, o bloco não nasce.
export function blocoGuilda() {
  if (typeof window.rpgGuildaDoHeroi !== "function" || typeof window.rpgPedirReavaliacao !== "function") return null;
  if (!window.rpgGuildaDoHeroi()) return null;
  const caixa = el("section", { className: "rk-guilda", ariaLabel: "Guilda do herói" });
  const desenhar = () => {
    const g = window.rpgGuildaDoHeroi();
    if (!g) { caixa.replaceChildren(); return; }
    const filhos = [el("h3", { textContent: "Guilda" }),
      el("p", { className: "rk-guilda-rank", textContent: g.rank ? "Rank " + g.rank + " da Guilda do Arremate"
        : "Sem rank · a Prova da Guilda abre os contratos" })];
    if (g.reavaliacaoDisponivel) {
      const botao = el("button", { type: "button", className: "botao-contorno rk-guilda-reavaliar", textContent: "Pedir reavaliação" });
      botao.addEventListener("click", async () => { await window.rpgPedirReavaliacao(botao); desenhar(); });
      filhos.push(botao);
    }
    caixa.replaceChildren(...filhos);
  };
  desenhar();
  return caixa;
}

export async function montar(host) {
  carregarCss();
  if (!estado.raiz || !host.contains(estado.raiz)) {
    estado.raiz = el("div", { className: "rk" });
    host.replaceChildren(estado.raiz);
  }
  const raiz = estado.raiz;
  const [info, eu, ligas] = await Promise.all([get("/api/rankings/temporada"), get("/api/rankings/eu"), get("/api/rankings/ligas")]);
  estado.info = info;
  estado.eu = eu;
  estado.ligas = ligas;
  const host_ligas = el("div", { className: "rk-ligas" });
  // Minha posição e a Guilda andam juntas: no computador, o par é a peça presa da coluna esquerda.
  const lado = el("div", { className: "rk-lado" }, [minhaPosicao(eu), blocoGuilda()]);
  const coluna = el("div", { className: "rk-coluna-liga" }, [cabecalho(info.temporada, eu && eu.liga), host_ligas, lado]);
  const area = el("div", { className: "rk-area-lista" });
  raiz.replaceChildren(coluna, area);
  escadaLigas(host_ligas, ligas);
  await desenharLista();
}

// ------------------------------------------------------------------ perfil público
const ROTULO_AMIZADE = { "": "Adicionar aos amigos", enviado: "Convite enviado", amigo: "Amigo", recebido: "Aceitar convite" };

function bannerArte(id, liga) {
  const caixa = el("div", { className: "rk-banner", dataset: { banner: id || "lasca" } });
  caixa.append(id === "trono" ? trono("rk-banner-marca") : lasca(id && id.startsWith("mundo_") ? 6 : 8, { classe: "rk-banner-marca" }));
  // A arte da liga atravessa o banner, grande e suave: o perfil mostra de onde a pessoa vem.
  if (liga) caixa.append(emblema(liga, "grande", "rk-banner-liga"));
  return caixa;
}

function dadosArte(visual, nome) {
  // O conjunto de dados exibido: um d20 em traço, pintado pela classe do visual (a mesa 3D fica para a mesa).
  return el("figure", { className: "rk-dado", dataset: { visual: visual || "padrao" } }, [
    s("svg", { viewBox: "0 0 40 40", "aria-hidden": "true", focusable: "false" }, [
      s("path", { class: "rk-dado-corpo", d: "M20 3 35 11.5v17L20 37 5 28.5v-17Z" }),
      s("path", { class: "rk-dado-aresta", d: "M20 3 12 16h16Zm-8 13L5 11.5M28 16l7-4.5M12 16l8 13 8-13M20 29v8M12 16 5 28.5M28 16l7 12.5M20 29 5 28.5M20 29l15-.5" }),
      s("text", { class: "rk-dado-num", x: 20, y: 24, "text-anchor": "middle" }, [document.createTextNode("20")]),
    ]),
    el("figcaption", { textContent: nome || "Pedra Rúnica" }),
  ]);
}

export function cartaoPerfil(p, opcoes) {
  const o = opcoes || {};
  const v = p.vitrine || {};
  const art = el("article", { className: "rk-perfil-cartao" });
  const heroi = p.heroiPrincipal || {};
  const liga = p.liga ? (p.liga.trono ? "trono" : p.liga.liga) : null;
  const topo = el("div", { className: "rk-perfil-topo" }, [bannerArte(v.banner && v.banner.id, liga),
    avatar({ nome: heroi.nome || p.usuario, racaId: heroi.racaId, corpo: heroi.corpo, retrato: v.foto }, v.moldura && v.moldura.id, liga)]);
  art.append(topo);
  art.append(el("header", { className: "rk-perfil-nome" }, [
    o.semNome ? null : el("p", { className: "rk-perfil-usuario", textContent: p.usuario }),
    v.titulo ? el("p", { className: "rk-perfil-titulo", textContent: v.titulo.nome }) : null,
    v.titulo2 && v.titulo2.nome ? el("p", { className: "rk-perfil-titulo2", textContent: v.titulo2.nome }) : null,
    heroi.nome ? el("p", { className: "rk-perfil-heroi", textContent: heroi.nome + (heroi.rankGuilda ? " · rank " + heroi.rankGuilda : "") + (heroi.mundo ? " · " + heroi.mundo : "") }) : null,
  ]));
  return art;
}

function placas(p, aoEscolher) {
  const grade = el("div", { className: "rk-placas" });
  // As placas seguem as posições que o servidor mandou (mesma ordem do catálogo), menos a Liga, que tem bloco próprio.
  Object.entries(p.posicoes || {}).filter(([id]) => id !== "liga").forEach(([id, pos]) => {
    const nome = pos.curto || pos.nome;
    const b = el("button", { type: "button", className: "rk-placa", ariaLabel: nome + ": " + (pos.posicao ? pos.posicao + "º de " + pos.de : "sem posição") }, [
      el("span", { className: "rk-placa-nome", textContent: nome }),
      el("strong", { textContent: pos.posicao ? pos.posicao + "º" : "—" }),
    ]);
    b.addEventListener("click", () => aoEscolher(id));
    grade.append(b);
  });
  return grade;
}

function botaoAmizade(p, recarregar) {
  if (p.voce) return null;
  const caixa = el("div", { className: "rk-amizade" });
  const rel = p.amizade || "";
  if (rel === "bloqueado") return null;
  const acao = async (fn) => {
    try { const r = await fn(); if (r && r.mensagem && window.say) window.say(r.mensagem); await recarregar(); }
    catch (e) { if (window.say) window.say(e.message); }
  };
  const principal = el("button", { type: "button", className: rel === "" || rel === "recebido" ? "botao-selo" : "botao-contorno",
    textContent: ROTULO_AMIZADE[rel] || "Adicionar aos amigos", dataset: { estado: rel || "nenhum" } });
  if (rel === "amigo") principal.disabled = true;
  if (rel === "") principal.addEventListener("click", () => acao(() => post("/api/amigos/pedidos", { usuario: p.usuario })));
  if (rel === "recebido") principal.addEventListener("click", () => acao(() => post("/api/amigos/pedidos/" + p.pedidoId + "/aceitar")));
  if (rel === "enviado") {
    principal.disabled = true;
    const desfazer = el("button", { type: "button", className: "botao-contorno", textContent: "Desfazer convite" });
    desfazer.addEventListener("click", () => acao(() => post("/api/amigos/pedidos/" + p.pedidoId + "/cancelar")));
    caixa.append(principal, desfazer);
    return caixa;
  }
  caixa.append(principal);
  if (rel === "recebido") {
    const recusar = el("button", { type: "button", className: "botao-contorno", textContent: "Recusar" });
    recusar.addEventListener("click", () => acao(() => post("/api/amigos/pedidos/" + p.pedidoId + "/recusar")));
    caixa.append(recusar);
  }
  return caixa;
}

function secao(titulo, filhos) {
  return el("section", { className: "rk-perfil-secao" }, [el("h3", { textContent: titulo }), ...filhos]);
}

function corpoPerfil(p, recarregar) {
  const v = p.vitrine || {};
  const partes = [cartaoPerfil(p, { semNome: true })];
  const amizade = botaoAmizade(p, recarregar);
  if (amizade) partes.push(amizade);
  if (p.voce) {
    const editar = el("button", { type: "button", className: "botao-contorno rk-vitrine-abrir", textContent: "Minha vitrine" });
    editar.addEventListener("click", () => { window.rpgFolha.fechar(); abrirVitrine(); });
    partes.push(editar);
  }
  if (p.liga) {
    partes.push(secao("Liga", [el("div", { className: "rk-perfil-liga" }, [
      emblema(p.liga.trono ? "trono" : p.liga.liga, "pequeno", "rk-emblema-medio"),
      el("p", { className: "rk-perfil-liga-nome", textContent: p.liga.posicaoNome + (p.posicoes.liga && p.posicoes.liga.posicao ? " · " + p.posicoes.liga.posicao + "º" : "") }),
      barraFragmentos(p.liga),
      el("p", { className: "rk-minha-faltam", textContent: p.liga.faltam == null ? "Total de " + plural(p.liga.fragmentos, "Fragmento", "Fragmentos") : faltam(p.liga.faltam) + " para a próxima divisão" }),
    ])]));
  }
  partes.push(secao("Nos outros rankings", [placas(p, (id) => { window.rpgFolha.fechar(); if (estado.raiz) trocarRanking(id); })]));
  if (v.destaques && v.destaques.length) {
    partes.push(secao("Conquistas em destaque", [el("ul", { className: "rk-destaques" },
      v.destaques.map((d) => el("li", { className: "rk-destaque", dataset: { raridade: d.raridade } }, [lasca(6, { classe: "rk-lasca-acesa" }), el("span", { textContent: d.nome })])))]));
  }
  const exibidos = el("div", { className: "rk-exibidos" });
  // A moldura exibida leva o herói principal de verdade (foto, gravura ou o capuz), como o avatar do topo.
  const hp = p.heroiPrincipal || {};
  const heroi = { nome: hp.nome || p.usuario, nivel: hp.nivel || 0, retrato: v.foto || null, racaId: hp.racaId, corpo: hp.corpo };
  (v.cosmeticos || []).forEach((c) => {
    const fig = el("figure", { className: "rk-exibido" });
    if (window.rpgCosmeticos && window.rpgCosmeticos.previa) fig.append(window.rpgCosmeticos.previa(c.encaixe, c.visual, heroi));
    fig.append(el("figcaption", { textContent: c.nome }));
    exibidos.append(fig);
  });
  if (v.dados) exibidos.append(dadosArte(v.dados.visual, v.dados.nome));
  partes.push(secao("Na vitrine", [exibidos]));
  const h = p.historico || {};
  const vd = [h.liga ? "Liga: " + plural(h.liga.vitorias, "vitória", "vitórias") + ", " + plural(h.liga.derrotas, "derrota", "derrotas") : null,
    h.duelos ? "Duelos: " + plural(h.duelos.vitorias, "vitória", "vitórias") + ", " + plural(h.duelos.derrotas, "derrota", "derrotas") : null].filter(Boolean);
  partes.push(secao("Histórico", [
    ultimasVD(h.ultimasRanqueadas || []),
    el("ul", { className: "rk-herois" }, (h.herois || []).map((x) => el("li", {}, [el("strong", { textContent: x.nome }),
      el("span", { textContent: [x.classe, "nível " + x.nivel, plural(x.partidas, "partida", "partidas")].filter(Boolean).join(" · ") })]))),
    ...vd.map((t) => el("p", { className: "rk-vd", textContent: t })),
  ]));
  return partes;
}

function titulosDe(v) {
  return [v && v.titulo && v.titulo.nome, v && v.titulo2 && v.titulo2.nome].filter(Boolean).join(" · ");
}

export async function abrirPerfil(nome) {
  carregarCss();
  const desenhar = async () => {
    const p = await get("/api/rankings/perfil/" + encodeURIComponent(nome));
    window.rpgFolha.abrir({ titulo: p.usuario, subtitulo: titulosDe(p.vitrine), corpo: corpoPerfil(p, desenhar), classe: "rk-perfil" });
  };
  try { await desenhar(); } catch (e) { if (window.say) window.say(e.message); }
}

// ------------------------------------------------------------------ Minha vitrine
const ENCAIXES = [
  ["banners", "banner", "Banner", 1], ["titulos", "titulo", "Título principal", 1], ["titulos", "titulo2", "Título secundário", 1],
  ["molduras", "moldura", "Moldura", 1], ["destaques", "destaques", "Conquistas em destaque", 3],
  ["cosmeticos", "cosmeticos", "Cosméticos exibidos", 3], ["dados", "dados", "Conjunto de dados", 1],
];

function escolhaInicial(atual) {
  return {
    banner: atual.banner && atual.banner.id, titulo: atual.titulo ? atual.titulo.id : null, titulo2: atual.titulo2 ? atual.titulo2.id : null,
    moldura: atual.moldura && atual.moldura.id, destaques: (atual.destaques || []).map((d) => d.id),
    cosmeticos: (atual.cosmeticos || []).map((c) => c.id), dados: atual.dados ? atual.dados.id : null,
  };
}

function previaVitrine(base, opcoes, escolha, foto) {
  const achar = (chave, id) => (opcoes[chave] || []).find((o) => o.id === id);
  const t = achar("titulos", escolha.titulo);
  const t2 = achar("titulos", escolha.titulo2);
  const p = { ...base, vitrine: {
    banner: { id: escolha.banner }, moldura: { id: escolha.moldura }, foto,
    titulo: t ? { nome: t.nome } : null, titulo2: t2 && t2 !== t ? { nome: t2.nome } : null,
  } };
  return cartaoPerfil(p, {});
}

function opcaoBotao(o, selecionado, aoTocar) {
  const b = el("button", { type: "button", className: "rk-opcao" + (o.possui === false ? " rk-opcao-bloqueada" : ""), ariaPressed: String(selecionado),
    dataset: { id: o.id } });
  if (o.possui === false) {
    // Bloqueada: o nome e um selo curto ("3/10", "Liga Guardião"); a condição inteira fica no title e no leitor de tela.
    // Tocar mostra a condição inteira embaixo do selo (e esconde de novo); a peça continua sem poder ser escolhida.
    b.setAttribute("aria-disabled", "true");
    b.setAttribute("aria-expanded", "false");
    b.title = o.condicao || "";
    const detalhe = el("span", { className: "rk-opcao-detalhe", textContent: o.condicao || "", hidden: true });
    b.append(el("span", { className: "rk-opcao-nome", textContent: o.nome }),
      el("span", { className: "rk-opcao-selo", textContent: o.requisito || "Bloqueada" }), detalhe);
    b.addEventListener("click", () => {
      detalhe.hidden = !detalhe.hidden;
      b.setAttribute("aria-expanded", String(!detalhe.hidden));
    });
  } else {
    b.append(el("span", { className: "rk-opcao-nome", textContent: o.nome }));
    b.addEventListener("click", aoTocar);
  }
  return b;
}

// ------------------------------------------------------------------ foto de perfil (recorte em círculo no navegador)
const FOTO_LADO = 512;

// Conta do recorte: dado o tamanho da imagem, o zoom (1 = cobre o círculo) e o deslocamento (-1..1 em cada eixo),
// devolve o quadrado da imagem original que vira a foto. Exportada para teste.
export function recorteQuadrado(largura, altura, zoom, dx, dy) {
  const lado = Math.min(largura, altura) / Math.max(1, zoom);
  const folgaX = (largura - lado) / 2;
  const folgaY = (altura - lado) / 2;
  const limitar = (v) => Math.max(-1, Math.min(1, v || 0));
  return { x: folgaX + limitar(dx) * folgaX, y: folgaY + limitar(dy) * folgaY, lado };
}

function lerImagem(arquivo) {
  return new Promise((ok, falha) => {
    const url = URL.createObjectURL(arquivo);
    const img = new Image();
    img.onload = () => ok({ img, url });
    img.onerror = () => { URL.revokeObjectURL(url); falha(new Error("Não deu para abrir essa imagem. Use PNG, JPG ou WEBP.")); };
    img.src = url;
  });
}

function recortador(img, aoUsar, aoCancelar) {
  const est = { zoom: 1, dx: 0, dy: 0 };
  const palco = el("div", { className: "rk-recorte-palco" });
  const tela = el("canvas", { className: "rk-recorte-tela", width: 320, height: 320, ariaLabel: "Prévia do recorte" });
  tela.setAttribute("role", "img");
  palco.append(tela, el("span", { className: "rk-recorte-mascara", ariaHidden: "true" }));
  const desenhar = () => {
    const r = recorteQuadrado(img.naturalWidth, img.naturalHeight, est.zoom, est.dx, est.dy);
    const c = tela.getContext("2d");
    c.clearRect(0, 0, tela.width, tela.height);
    c.drawImage(img, r.x, r.y, r.lado, r.lado, 0, 0, tela.width, tela.height);
  };
  const zoom = el("input", { type: "range", min: "1", max: "3", step: "0.01", value: "1", className: "rk-recorte-zoom" });
  zoom.addEventListener("input", () => { est.zoom = Number(zoom.value); desenhar(); });
  // Arrastar move a imagem por baixo do círculo (dedo ou mouse); as setas do teclado também.
  let toque = null;
  palco.addEventListener("pointerdown", (e) => { toque = { x: e.clientX, y: e.clientY, dx: est.dx, dy: est.dy }; palco.setPointerCapture(e.pointerId); });
  palco.addEventListener("pointermove", (e) => {
    if (!toque) return;
    const passo = palco.clientWidth / 2;
    est.dx = Math.max(-1, Math.min(1, toque.dx - (e.clientX - toque.x) / passo));
    est.dy = Math.max(-1, Math.min(1, toque.dy - (e.clientY - toque.y) / passo));
    desenhar();
  });
  const soltar = () => { toque = null; };
  palco.addEventListener("pointerup", soltar);
  palco.addEventListener("pointercancel", soltar);
  palco.tabIndex = 0;
  palco.setAttribute("aria-label", "Arraste ou use as setas para posicionar a foto no círculo");
  palco.addEventListener("keydown", (e) => {
    const m = { ArrowLeft: [-0.1, 0], ArrowRight: [0.1, 0], ArrowUp: [0, -0.1], ArrowDown: [0, 0.1] }[e.key];
    if (!m) return;
    e.preventDefault();
    est.dx = Math.max(-1, Math.min(1, est.dx + m[0]));
    est.dy = Math.max(-1, Math.min(1, est.dy + m[1]));
    desenhar();
  });
  const usar = el("button", { type: "button", className: "rk-jogar", textContent: "Usar esta foto" });
  const cancelar = el("button", { type: "button", className: "botao-contorno", textContent: "Cancelar" });
  usar.addEventListener("click", () => {
    const r = recorteQuadrado(img.naturalWidth, img.naturalHeight, est.zoom, est.dx, est.dy);
    const saida = el("canvas", { width: FOTO_LADO, height: FOTO_LADO });
    const c = saida.getContext("2d");
    c.beginPath();
    c.arc(FOTO_LADO / 2, FOTO_LADO / 2, FOTO_LADO / 2, 0, Math.PI * 2);
    c.clip();
    c.drawImage(img, r.x, r.y, r.lado, r.lado, 0, 0, FOTO_LADO, FOTO_LADO);
    usar.disabled = true;
    saida.toBlob((blob) => aoUsar(blob, () => { usar.disabled = false; }), "image/webp", 0.88);
  });
  cancelar.addEventListener("click", aoCancelar);
  desenhar();
  return el("div", { className: "rk-recorte" }, [palco,
    el("label", { className: "rk-recorte-rotulo" }, [el("span", { textContent: "Zoom" }), zoom]),
    el("div", { className: "rk-recorte-botoes" }, [cancelar, usar])]);
}

function blocoFoto(dados, aoMudar) {
  const caixa = el("div", { className: "rk-foto" });
  const erro = el("p", { className: "rk-vitrine-erro", role: "alert" });
  const enviar = async (corpo, tipo) => {
    erro.textContent = "";
    try {
      const r = await window.api("/api/rankings/vitrine/foto", tipo
        ? { method: "POST", body: corpo, headers: { "Content-Type": tipo } }
        : { method: "POST", body: JSON.stringify(corpo) });
      aoMudar(r.atual.foto);
      if (window.say) window.say("Foto de perfil trocada.");
    } catch (e) { erro.textContent = e.message; }
  };
  const desenhar = () => {
    const foto = dados.atual.foto;
    const arquivo = el("input", { type: "file", accept: "image/png,image/jpeg,image/webp", className: "visually-hidden" });
    const subir = el("label", { className: "rk-foto-enviar" }, [arquivo, el("span", { textContent: "Enviar foto" })]);
    arquivo.addEventListener("change", async () => {
      const f = arquivo.files && arquivo.files[0];
      if (!f) return;
      try {
        const { img, url } = await lerImagem(f);
        caixa.replaceChildren(recortador(img, (blob, reabrir) => {
          URL.revokeObjectURL(url);
          if (!blob) { erro.textContent = "Não deu para recortar a imagem."; reabrir(); return; }
          enviar(blob, blob.type || "image/webp").then(desenhar);
        }, () => { URL.revokeObjectURL(url); desenhar(); }), erro);
      } catch (e) { erro.textContent = e.message; }
    });
    const heroi = dados.heroiPrincipal || {};
    const atual = avatar({ nome: heroi.nome || dados.usuario, racaId: heroi.racaId, corpo: heroi.corpo, retrato: foto }, null,
      dados.liga ? (dados.liga.trono ? "trono" : dados.liga.liga) : null);
    atual.classList.add("rk-foto-atual");
    const usarHeroi = el("button", { type: "button", className: "botao-contorno", textContent: "Usar o herói", disabled: !foto });
    usarHeroi.addEventListener("click", () => enviar({ remover: true }).then(desenhar));
    const galeria = el("div", { className: "rk-foto-galeria", role: "group", ariaLabel: "Galeria do jogo" });
    (dados.opcoes.fotos || []).forEach((o) => {
      const b = el("button", { type: "button", className: "rk-foto-opcao", ariaLabel: o.nome,
        ariaPressed: String(Boolean(foto && foto.tipo === "galeria" && foto.id === o.id)), title: o.nome });
      b.append(avatar({ nome: o.nome, retrato: { tipo: "galeria", id: o.id } }, null, null));
      b.addEventListener("click", () => enviar({ galeria: o.id }).then(desenhar));
      galeria.append(b);
    });
    caixa.replaceChildren(
      el("div", { className: "rk-foto-topo" }, [atual, el("div", { className: "rk-foto-acoes" }, [subir, usarHeroi]),
        el("small", { className: "rk-foto-dica", textContent: "PNG, JPG ou WEBP até 2 MB. Você ajusta o círculo antes de enviar." })]),
      el("p", { className: "rk-minha-rotulo", textContent: "Ou escolha uma gravura do jogo" }), galeria, erro);
  };
  desenhar();
  return caixa;
}

function resumoDaEscolha(opcoes, campo, chave, escolha) {
  const valor = escolha[campo];
  const nomes = (Array.isArray(valor) ? valor : [valor]).map((id) => ((opcoes[chave] || []).find((o) => o.id === id) || {}).nome).filter(Boolean);
  return nomes.length ? nomes.join(", ") : "Nenhum";
}

export async function abrirVitrine() {
  carregarCss();
  let dados;
  try {
    dados = await get("/api/rankings/vitrine");
  } catch (e) { if (window.say) window.say(e.message); return; }
  const base = { usuario: dados.usuario, heroiPrincipal: dados.heroiPrincipal, liga: dados.liga };
  const escolha = escolhaInicial(dados.atual);
  const areaPrevia = el("div", { className: "rk-vitrine-previa", ariaLive: "polite" });
  const erro = el("p", { className: "rk-vitrine-erro", role: "alert" });
  const desenharPrevia = () => areaPrevia.replaceChildren(previaVitrine(base, dados.opcoes, escolha, dados.atual.foto));
  // Prévia tocável: o avatar abre a Foto de perfil, o banner abre Banner, os títulos abrem Título principal.
  const secoes = {};
  const abrirSecao = (chave) => {
    const det = secoes[chave];
    if (!det) return;
    det.open = true;
    det.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    det.querySelector("summary").focus({ preventScroll: true });
  };
  areaPrevia.addEventListener("click", (e) => {
    const alvo = e.target.closest(".rk-avatar, .rk-banner, .rk-perfil-titulo, .rk-perfil-titulo2, .rk-perfil-usuario");
    if (!alvo) return;
    abrirSecao(alvo.classList.contains("rk-avatar") ? "foto" : alvo.classList.contains("rk-banner") ? "banner"
      : alvo.classList.contains("rk-perfil-titulo2") ? "titulo2" : "titulo");
  });
  // Cada encaixe é uma seção que abre e fecha com um toque; o resumo mostra o que está escolhido.
  const secaoVitrine = (titulo, resumo, corpo, aberta) => {
    const det = el("details", { className: "rk-vitrine-bloco", open: Boolean(aberta) });
    const res = el("span", { className: "rk-vitrine-resumo", textContent: resumo });
    det.append(el("summary", {}, [el("span", { className: "rk-vitrine-titulo", textContent: titulo }), res]), corpo);
    return { det, res };
  };
  const foto = secaoVitrine("Foto de perfil", dados.atual.foto ? "Sua foto" : "O herói principal", blocoFoto(dados, (nova) => {
    dados.atual.foto = nova;
    foto.res.textContent = nova ? "Sua foto" : "O herói principal";
    desenharPrevia();
    if (estado.raiz && estado.dados) desenharLista().catch(() => {});
  }), true);
  secoes.foto = foto.det;
  const blocos = ENCAIXES.map(([chave, campo, titulo, maximo]) => {
    const grade = el("div", { className: "rk-opcoes", role: "group", ariaLabel: titulo });
    let sec = null;
    const desenhar = () => {
      const opcoes = (dados.opcoes[chave] || []);
      grade.replaceChildren(...(maximo === 1 && (campo === "titulo" || campo === "titulo2")
        ? [{ id: null, nome: "Nenhum", possui: true }, ...opcoes] : opcoes).map((o) => {
        const atual = escolha[campo];
        const marcado = Array.isArray(atual) ? atual.includes(o.id) : atual === o.id;
        return opcaoBotao(o, marcado, () => {
          if (Array.isArray(escolha[campo])) {
            const lista = escolha[campo];
            if (lista.includes(o.id)) escolha[campo] = lista.filter((x) => x !== o.id);
            else if (lista.length < maximo) escolha[campo] = [...lista, o.id];
            else { erro.textContent = "Escolha no máximo " + maximo + "."; return; }
          } else {
            escolha[campo] = o.id;
          }
          erro.textContent = "";
          desenhar();
          desenharPrevia();
        });
      }));
      if (sec) sec.res.textContent = resumoDaEscolha(dados.opcoes, campo, chave, escolha);
    };
    const sub = maximo > 1 ? " (até " + maximo + ")" : "";
    const corpo = (dados.opcoes[chave] || []).length ? grade : el("p", { className: "muted", textContent: "Nada aqui ainda." });
    sec = secaoVitrine(titulo + sub, "", corpo, false);
    secoes[campo] = sec.det;
    desenhar();
    return sec.det;
  });
  const salvar = el("button", { type: "button", className: "botao-selo rk-vitrine-salvar", textContent: "Salvar vitrine" });
  salvar.addEventListener("click", async () => {
    salvar.disabled = true;
    erro.textContent = "";
    try {
      await post("/api/rankings/vitrine", escolha);
      if (window.say) window.say("Vitrine salva.");
      window.rpgFolha.fechar();
      if (estado.raiz && estado.dados) desenharLista().catch(() => {});
    } catch (e) {
      erro.textContent = e.message;
    } finally {
      salvar.disabled = false;
    }
  });
  desenharPrevia();
  window.rpgFolha.abrir({ titulo: "Minha vitrine", subtitulo: "O que os outros veem no seu perfil", classe: "rk-vitrine",
    corpo: [areaPrevia, foto.det, ...blocos, erro, el("div", { className: "rk-vitrine-rodape" }, [salvar])] });
}
