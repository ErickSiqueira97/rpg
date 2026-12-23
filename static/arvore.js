// Árvore de Habilidades (Lote A1, PR4): a teia. Uma superfície, dois modos (decisão do Erick, 20/12 19:10):
//   progredir — hub do herói, aba Técnicas: caminhos, Mestres, Aprender;
//   usar      — painel Técnicas da partida: tocar no nó aceso → Usar (custo de PE à vista); apagado = só leitura.
// O servidor é o juiz: estado, motivo e o que falta de cada nó vêm de GET /api/personagens/{id}/arvore
// (app/arvore_tela.py, as mesmas conferências de app/arvore.aprender_no). Aqui só se desenha e se pede.
// Baixado só quando a teia abre (fora da primeira tela); o CSS (static/arvore.css) vem junto, aqui.
//   montar(host, { personagemId, modo, pe, alvo, escrever, bloqueado, voltar, avisar, aoMudar }) → Promise
//   desenharSelo(spec, raio) → <g> SVG do selo (a teia e a carta usam o mesmo desenho)

const NS = "http://www.w3.org/2000/svg";
const TOQUE_MUNDO = 49; // raio de toque em unidades de mundo: metade do espaço mínimo entre nós (100) − 1
const ZOOM_ABERTURA = 0.85; // ≥ 0,45 deixa o toque com 44 px; 0,85 abre com o nome de cada nó legível
const ZOOM_ROTULOS = 0.8;
const ZOOM_TOQUE = 0.45; // abaixo disto o toque de um nó cai sob 44 px: a vista inicial nunca abre mais longe
const FOLGA_ROTULO_X = 40; // meia largura do rótulo (13 letras) além do raio do nó, em unidades de mundo
const FOLGA_CIMA = 16; // anel do ápice e insígnia acima do nó
const FOLGA_BAIXO = 40; // rótulo de 2 linhas abaixo do nó
const MARGEM_PX = 12; // respiro entre o começo da Via e a borda do palco
const ZOOM_MAX = 2.4;
const GALHOS = [["ataque", "Golpe"], ["area", "Devastação"], ["condicao", "Domínio"], ["vigor", "Guarda"],
  ["cura", "Restauração"], ["utilidade", "Ofício"], ["reacao", "Reflexo"]];
const ROMANOS = ["I", "II", "III", "IV", "V", "VI"];
const ESTADOS = {
  aceso: "Aceso — técnica sua", heranca: "Herança — você já sabia", caminho: "Caminho de herança",
  suspenso: "Suspensa", concedida: "Concedida (kit ou recompensa)", disponivel: "Pronta para aprender", travado: "Travada",
};
const TIPOS_FALTA = { ponto: "Ponto", dip: "Outra Via", caminho: "Caminho", atributo: "Atributo", camada: "Camada", mestre: "Mestre", taxa: "Taxa" };

// ---------------------------------------------------------------- gravuras das famílias (24×24, traço)
function engrenagem() {
  const pts = [];
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2;
    const r = i % 2 ? 7.2 : 9.6;
    pts.push((12 + r * Math.cos(a)).toFixed(2) + " " + (12 + r * Math.sin(a)).toFixed(2));
  }
  return "M" + pts.join("L") + "zM12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6z";
}
const GRAVURAS = {
  fogo: "M12 3c.8 2.8-1.8 4.2-1.8 6.6a1.8 1.8 0 0 0 3.6 0c0-.9-.4-1.6-.4-2.4 1.9 1.1 3.1 3 3.1 5.1a4.5 4.5 0 0 1-9 0C7.5 9.6 11 7 12 3z",
  gelo: "M12 3v18M4.2 7.5l15.6 9M19.8 7.5l-15.6 9M12 3l-2 2M12 3l2 2M12 21l-2-2M12 21l2-2",
  raio: "M13 2.5 5 13.5h6l-1 8 8-11h-6z",
  trovao: "M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4",
  luz: "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 2.5V5M12 19v2.5M2.5 12H5M19 12h2.5M5.2 5.2 7 7M17 17l1.8 1.8M18.8 5.2 17 7M7 17l-1.8 1.8",
  sombra: "M19.5 14.5A8 8 0 1 1 9.5 4.5a6.5 6.5 0 0 0 10 10z",
  mente: "M2.5 12S6 6 12 6s9.5 6 9.5 6-3.5 6-9.5 6S2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5z",
  acido: "M12 3c3 4.3 5.6 7.6 5.6 10.6a5.6 5.6 0 0 1-11.2 0C6.4 10.6 9 7.3 12 3zM9.5 13.5h.01M13 16h.01M14 12h.01",
  veneno: "M9.5 3h5M11 3v5L6.8 16a2.6 2.6 0 0 0 2.3 4h5.8a2.6 2.6 0 0 0 2.3-4L13 8V3M8.6 14.5h6.8",
  aura: "M12 3l2.2 5.6 5.8.4-4.5 3.7 1.5 5.8L12 15.3l-5 3.2 1.5-5.8L4 9l5.8-.4z",
  flecha: "M4 20 19 5M12 5h7v7M4 15v5h5",
  lamina: "M5.5 18.5 16.5 7.5M14.8 4.4l4.8 4.8-3.2.7-3.3-3.3zM6.8 13.2l4 4",
  impacto: "M12 8.8a3.2 3.2 0 1 0 0 6.4a3.2 3.2 0 1 0 0-6.4zM12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2",
  cura: "M12 20C6.8 16.4 3.6 13.3 3.6 9.8A4.4 4.4 0 0 1 12 7.3a4.4 4.4 0 0 1 8.4 2.5c0 3.5-3.2 6.6-8.4 10.2zM12 10.5v5M9.5 13h5",
  guarda: "M12 3l7 2.5v5.7c0 4.6-2.9 7.7-7 9.8-4.1-2.1-7-5.2-7-9.8V5.5z",
  reflexo: "M20 12a8 8 0 1 1-2.4-5.7M20.5 3v4h-4",
  sangue: "M12 3c3 4.3 5.8 7.6 5.8 10.8a5.8 5.8 0 0 1-11.6 0C6.2 10.6 9 7.3 12 3zM9.3 14.2a2.8 2.8 0 0 0 2.7 2.6",
  vento: "M3 9h11a3 3 0 1 0-3-3M3 15h15a3 3 0 1 1-3 3M3 12h8",
  terra: "M2.5 19.5 9 8l4 6 2.5-3.5 6 9zM7.5 10.6 9 12.5",
  tempo: "M7 3h10M7 21h10M8 3c0 5 8 5 8 9s-8 4-8 9M16 3c0 5-8 5-8 9s8 4 8 9",
  arcano: "M12 3 20 9l-3 10H7L4 9zM12 3v7M4 9l8 1 8-1M7 19l5-9 5 9",
  alquimia: "M12 3.5 21 19.5H3zM12 10.5a3 3 0 1 0 0 6a3 3 0 1 0 0-6z",
  engrenagem: engrenagem(),
  caldeirao: "M4 10h16M5.5 10l1.2 8.2A2 2 0 0 0 8.7 20h6.6a2 2 0 0 0 2-1.8L18.5 10M9 6.5c0-1 1-1.5 1-2.5M13 6.5c0-1 1-1.5 1-2.5",
  energia: "M12 7a5 5 0 1 0 0 10a5 5 0 1 0 0-10zM12 2.5a9.5 9.5 0 0 1 9.5 9.5M12 21.5A9.5 9.5 0 0 1 2.5 12",
  estrela: "M12 2.5 14 10l7.5 2-7.5 2-2 7.5-2-7.5L2.5 12 10 10z",
};

function s(tag, attrs, filhos) {
  const n = document.createElementNS(NS, tag);
  for (const k in attrs || {}) if (attrs[k] !== undefined && attrs[k] !== null) n.setAttribute(k, attrs[k]);
  (filhos || []).forEach((f) => f && n.append(f));
  return n;
}
function h(tag, props, filhos) {
  const n = document.createElement(tag);
  Object.assign(n, props || {});
  (filhos || []).forEach((f) => f && n.append(typeof f === "string" ? document.createTextNode(f) : f));
  return n;
}

function defs() {
  return s("defs", {}, Object.entries(GRAVURAS).map(([nome, d]) => s("symbol", { id: "arv-g-" + nome, viewBox: "0 0 24 24" }, [
    s("path", { d, fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round" }),
  ])));
}

function gravura(familia, lado, x, y, extra) {
  return s("use", { href: "#arv-g-" + (GRAVURAS[familia] ? familia : "estrela"), x: (x - lado / 2).toFixed(1), y: (y - lado / 2).toFixed(1),
    width: lado.toFixed(1), height: lado.toFixed(1), ...(extra || {}) });
}

// O miolo (forma × detalhe) diferencia a técnica; a moldura diferencia a camada. Coordenadas locais (centro em 0,0).
function miolo(spec, r) {
  const lado = r * 1.25;
  const f = spec.familia;
  const partes = {
    unica: () => [gravura(f, lado, 0, 0)],
    dupla: () => [gravura(f, lado * 0.62, -lado * 0.27, 0), gravura(f, lado * 0.62, lado * 0.27, 0)],
    orbe: () => [s("circle", { r: (lado * 0.5).toFixed(1), fill: "none", stroke: "currentColor", "stroke-width": 1.4 }), gravura(f, lado * 0.62, 0, 0)],
    espelho: () => [gravura(f, lado, 0, 0), gravura(f, lado, 0, 0, { transform: "scale(-1 1)", opacity: 0.45 })],
    inclinada: () => [gravura(f, lado * 0.9, 0, 0, { transform: "rotate(-32)" }),
      s("path", { d: `M${(-lado * 0.45).toFixed(1)} ${(lado * 0.5).toFixed(1)}h${(lado * 0.9).toFixed(1)}`, stroke: "currentColor", "stroke-width": 1.5, "stroke-linecap": "round" })],
    tripla: () => [gravura(f, lado * 0.5, 0, -lado * 0.27), gravura(f, lado * 0.5, -lado * 0.28, lado * 0.2), gravura(f, lado * 0.5, lado * 0.28, lado * 0.2)],
  };
  const rd = r * 0.8;
  const ponto = (a, raio) => s("circle", { cx: (rd * Math.cos(a)).toFixed(1), cy: (rd * Math.sin(a)).toFixed(1), r: raio || 1.8, fill: "currentColor" });
  const grau = Math.PI / 180;
  const detalhes = {
    nenhum: () => [],
    ponto: () => [ponto(-90 * grau)],
    par: () => [ponto(180 * grau), ponto(0)],
    trio: () => [ponto(-90 * grau), ponto(30 * grau), ponto(150 * grau)],
    barra: () => [s("path", { d: `M${(-r * 0.35).toFixed(1)} ${rd.toFixed(1)}h${(r * 0.7).toFixed(1)}`, stroke: "currentColor", "stroke-width": 1.8, "stroke-linecap": "round" })],
    losango: () => [s("path", { d: `M0 ${(-rd - 2.6).toFixed(1)}l2.6 2.6-2.6 2.6-2.6-2.6z`, fill: "currentColor" })],
    crescente: () => [s("path", { d: `M${(rd * 0.55).toFixed(1)} ${(rd * 0.35).toFixed(1)}a3.4 3.4 0 1 0 1.6 4.6a2.6 2.6 0 0 1-1.6-4.6z`, fill: "currentColor" })],
    raios: () => [45, 135, 225, 315].map((g) => {
      const a = g * grau;
      return s("path", { d: `M${((rd - 2) * Math.cos(a)).toFixed(1)} ${((rd - 2) * Math.sin(a)).toFixed(1)}L${((rd + 2) * Math.cos(a)).toFixed(1)} ${((rd + 2) * Math.sin(a)).toFixed(1)}`,
        stroke: "currentColor", "stroke-width": 1.6, "stroke-linecap": "round" });
    }),
  };
  return [...(partes[spec.forma] || partes.unica)(), ...(detalhes[spec.detalhe] || detalhes.nenhum)()];
}

function poligono(n, raio, rotacao) {
  const pts = [];
  for (let i = 0; i < n; i++) {
    const a = rotacao + (i / n) * Math.PI * 2;
    pts.push((raio * Math.cos(a)).toFixed(1) + " " + (raio * Math.sin(a)).toFixed(1));
  }
  return "M" + pts.join("L") + "z";
}
function circulo(raio) {
  return `M${raio.toFixed(1)} 0a${raio.toFixed(1)} ${raio.toFixed(1)} 0 1 0 ${(-2 * raio).toFixed(1)} 0a${raio.toFixed(1)} ${raio.toFixed(1)} 0 1 0 ${(2 * raio).toFixed(1)} 0z`;
}
function moldura(nome, r) {
  const m = r + 4.5;
  const pontas = (n, comp, de, ate) => {
    let d = "";
    for (let i = 0; i < n; i++) {
      const a = de + (n === 1 ? 0 : (i / (n - 1)) * (ate - de));
      const b = 0.16;
      d += `M${(m * Math.cos(a - b)).toFixed(1)} ${(m * Math.sin(a - b)).toFixed(1)}L${((m + comp) * Math.cos(a)).toFixed(1)} ${((m + comp) * Math.sin(a)).toFixed(1)}L${(m * Math.cos(a + b)).toFixed(1)} ${(m * Math.sin(a + b)).toFixed(1)}`;
    }
    return d;
  };
  const caminhos = {
    anel: () => circulo(m),
    anel_duplo: () => circulo(m - 1.2) + circulo(m + 2.6),
    entalhe: () => circulo(m) + [0, 90, 180, 270].map((g) => {
      const a = (g * Math.PI) / 180;
      return `M${((m - 3) * Math.cos(a)).toFixed(1)} ${((m - 3) * Math.sin(a)).toFixed(1)}L${((m + 3.5) * Math.cos(a)).toFixed(1)} ${((m + 3.5) * Math.sin(a)).toFixed(1)}`;
    }).join(""),
    estrela: () => circulo(m) + pontas(6, 6, -Math.PI / 2, -Math.PI / 2 + (5 / 6) * Math.PI * 2),
    octogono: () => poligono(8, m + 2.5, Math.PI / 8) + circulo(m - 1.5),
    coroa: () => circulo(m) + circulo(m + 3.2) + pontas(5, 8, -Math.PI / 2 - 0.9, -Math.PI / 2 + 0.9),
  };
  return (caminhos[nome] || caminhos.anel)();
}

// O selo inteiro (moldura + miolo) num <g>. A teia e a carta chamam esta mesma função: fonte única.
export function desenharSelo(spec, r) {
  const g = s("g", { class: "arv-selo-inteiro", "data-selo": [spec.familia, spec.forma, spec.detalhe, spec.moldura].join("·") });
  g.append(s("path", { class: "arv-moldura", d: moldura(spec.moldura, r) }), s("circle", { class: "arv-miolo", r: r.toFixed(1) }),
    s("g", { class: "arv-selo" }, miolo(spec, r)));
  return g;
}

// ---------------------------------------------------------------- carga
let cssPronto = null;
function carregarCss() {
  if (document.querySelector('link[data-arvore-css]')) return Promise.resolve();
  cssPronto = cssPronto || new Promise((pronto) => {
    const link = h("link", { rel: "stylesheet", href: "/static/arvore.css?v=5" });
    link.dataset.arvoreCss = "";
    link.onload = pronto;
    link.onerror = pronto;
    document.head.append(link);
  });
  return cssPronto;
}
function pedir(caminho, corpo) {
  return window.api(caminho, corpo ? { method: "POST", body: JSON.stringify(corpo) } : undefined);
}
function dobrar(texto) {
  return String(texto || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}
function linhasDoRotulo(nome) {
  const palavras = String(nome).split(" ");
  const linhas = [""];
  palavras.forEach((p) => {
    const atual = linhas[linhas.length - 1];
    if (atual && (atual + " " + p).length > 13 && linhas.length < 2) linhas.push(p);
    else linhas[linhas.length - 1] = atual ? atual + " " + p : p;
  });
  return linhas;
}
export function textoDeUso(no, alvo) {
  const semAlvo = ["cura", "vigor", "utilidade"].includes(no.modo) || !alvo;
  return "Uso " + no.nome + (semAlvo ? "." : " contra " + alvo + ".");
}

// ---------------------------------------------------------------- a teia
export async function montar(host, opcoes) {
  if (!host) return null;
  const o = Object.assign({ modo: "progredir" }, opcoes || {});
  const [dados] = await Promise.all([pedir("/api/personagens/" + o.personagemId + "/arvore"), carregarCss()]);
  const teia = new Teia(host, o, dados);
  teia.desenhar();
  return teia;
}

class Teia {
  constructor(host, o, dados) {
    this.host = host;
    this.o = o;
    this.dados = dados;
    this.cam = null;
    this.selecionado = null;
    this.filtroVia = null;
    this.filtroGalho = null;
    this.caminho = null;
  }

  get porId() {
    if (this._porIdDe !== this.dados) {
      this._porId = Object.fromEntries(this.dados.nos.map((n) => [n.id, n]));
      this._porIdDe = this.dados;
    }
    return this._porId;
  }

  troncoDoHeroi() {
    const proprios = this.dados.troncosProprios || [];
    return proprios.includes(this.dados.viaId) ? this.dados.viaId : (proprios.find((t) => t !== "*") ?? proprios[0] ?? null);
  }

  desenhar() {
    const d = this.dados;
    const raiz = h("section", { className: "arvore" });
    raiz.dataset.modo = this.o.modo;
    raiz.setAttribute("aria-label", "Árvore de Habilidades");
    this.raiz = raiz;
    // Filtros em cima, a busca colada no palco (os resultados abrem por cima da teia). Em paisagem na tela cheia
    // (arvore.css), esse bloco vira a coluna da esquerda e a teia fica com o resto da tela.
    const lateral = h("div", { className: "arv-lateral" });
    lateral.append(this.cabeca(), this.troncos());
    if (this.o.modo === "progredir") lateral.append(this.galhos());
    lateral.append(this.ferramentas());
    // Fechar a tela cheia (static/app.js ouve o evento): só aparece com a Árvore por cima de tudo.
    const fechar = h("button", { type: "button", className: "arv-fechar", textContent: "×" });
    fechar.setAttribute("aria-label", "Fechar a Árvore");
    fechar.addEventListener("click", () => raiz.dispatchEvent(new CustomEvent("arvore-fechar", { bubbles: true })));
    raiz.append(lateral, fechar);
    const corpo = h("div", { className: "arv-corpo" });
    this.palco = h("div", { className: "arv-palco" });
    this.svg = s("svg", { role: "group", "aria-label": "Teia da Árvore: arraste para mover, pinça ou roda para aproximar" });
    this.mundo = s("g", { class: "arv-mundo" });
    this.svg.append(defs(), this.mundo);
    this.palco.append(this.svg, h("p", { className: "arv-legenda", textContent: "Arraste para mover · pinça para aproximar" }));
    this.carta = h("aside", { className: "arv-carta" });
    this.carta.dataset.vazia = "";
    this.carta.setAttribute("aria-live", "polite");
    corpo.append(this.palco, this.carta);
    raiz.append(corpo);
    this.host.replaceChildren(raiz);
    this.desenharMundo();
    this.ligarCamera();
    this.enquadrar();
    this.rolarAteATeia();
    this.observarTamanho();
    this.mostrarCarta();
    if (!d.usaTecnicas) this.aviso("Este herói não usa técnicas (sem Via nem reserva de energia). A teia fica só para ler.");
    else if (!d.temArvore) this.aviso("Sua Árvore abre quando a ficha migrar: por enquanto, a teia é só para ler.");
  }

  aviso(texto) {
    this.raiz.querySelector(".arv-cabeca").append(h("p", { className: "arv-aviso", textContent: texto }));
  }

  cabeca() {
    const d = this.dados;
    const cab = h("header", { className: "arv-cabeca" });
    if (this.o.voltar) {
      const volta = h("button", { type: "button", className: "tec-voltar", textContent: "‹ Heróis" });
      volta.setAttribute("aria-label", "Voltar para o herói");
      volta.addEventListener("click", () => this.o.voltar());
      cab.append(volta);
    }
    cab.append(h("h2", { className: "arv-titulo", textContent: this.o.modo === "usar" ? "Suas técnicas" : "Árvore de Habilidades" }));
    const pe = this.o.modo === "usar" && this.o.pe != null ? Number(this.o.pe) : d.pe.atual;
    const numeros = h("dl", { className: "arv-numeros" });
    const par = (rotulo, valor, chave) => {
      const div = h("div", {}, [h("dd", {}, [h("b", { textContent: valor })]), h("dt", {}, [h("span", { textContent: rotulo })])]);
      div.dataset.numero = chave;
      return div;
    };
    if (this.o.modo === "progredir") numeros.append(par("Pontos", d.saldo + " de " + d.pontosTotais, "saldo"));
    if (d.tier && d.usaTecnicas) {
      const rotuloTier = d.tier.proximoNivel ? "Círculo · próx. no nv " + d.tier.proximoNivel : "Círculo";
      numeros.append(par(rotuloTier, ROMANOS[d.tier.circulo], "tier"));
    }
    numeros.append(par("PE", pe + "/" + d.pe.max, "pe"));
    if (this.o.modo === "progredir") numeros.append(par("Runas", String(d.runas), "runas"));
    cab.append(numeros);
    if (this.o.modo === "progredir" && d.temArvore) {
      // PR4b: respec mínimo. A prévia diz o que volta e o que apaga antes de qualquer mudança.
      const refazer = h("button", { type: "button", className: "botao-contorno arv-refazer", textContent: "Refazer a Árvore" });
      refazer.addEventListener("click", () => this.refazer(refazer));
      cab.append(refazer);
    }
    return cab;
  }

  troncos() {
    const linha = h("div", { className: "arv-troncos" });
    linha.setAttribute("role", "group");
    linha.setAttribute("aria-label", "Troncos: filtro por Via e progresso");
    const todos = h("button", { type: "button", className: "arv-chip", textContent: "Toda a Árvore" });
    todos.setAttribute("aria-pressed", "true");
    todos.addEventListener("click", () => { this.filtroVia = null; this.marcar(linha, todos); this.aplicarFiltros(); this.enquadrar(true); this.mexeu = true; this.trazerPalco(); });
    linha.append(todos);
    const meu = this.troncoDoHeroi();
    const ordem = [...this.dados.progresso].sort((a, b) => (a.tronco === meu ? -1 : b.tronco === meu ? 1 : 0));
    ordem.forEach((p) => {
      const b = h("button", { type: "button", className: "arv-chip" }, [h("i"), p.nome.replace(" (sem Via)", ""), h("small", { textContent: p.acesos + "/" + p.total })]);
      b.dataset.via = p.tronco;
      b.dataset.tronco = p.tronco;
      b.setAttribute("aria-pressed", "false");
      b.setAttribute("aria-label", p.nome + ": " + p.acesos + " de " + p.total + " acesos");
      b.addEventListener("click", () => { this.filtroVia = p.tronco; this.marcar(linha, b); this.aplicarFiltros(); this.focarSetor(p.tronco); });
      linha.append(b);
    });
    return linha;
  }

  galhos() {
    const linha = h("div", { className: "arv-galhos" });
    linha.setAttribute("role", "group");
    linha.setAttribute("aria-label", "Filtro por galho");
    [[null, "Todos os galhos"], ...GALHOS].forEach(([id, nome]) => {
      const b = h("button", { type: "button", className: "arv-chip", textContent: nome });
      b.setAttribute("aria-pressed", id === null ? "true" : "false");
      b.addEventListener("click", () => { this.filtroGalho = id; this.marcar(linha, b); this.aplicarFiltros(); });
      linha.append(b);
    });
    return linha;
  }

  marcar(linha, ativo) {
    linha.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b === ativo ? "true" : "false"));
  }

  ferramentas() {
    const caixa = h("div", { className: "arv-ferramentas" });
    const busca = h("input", { type: "search", className: "arv-busca", placeholder: "Buscar técnica pelo nome" });
    busca.setAttribute("aria-label", "Buscar técnica pelo nome");
    const lista = h("ul", { className: "arv-resultados", hidden: true });
    busca.addEventListener("input", () => {
      const q = dobrar(busca.value.trim());
      lista.replaceChildren();
      if (q.length < 2) { lista.hidden = true; return; }
      const achados = this.dados.nos.filter((n) => dobrar(n.nome).includes(q)).slice(0, 8);
      achados.forEach((n) => {
        const b = h("button", { type: "button" }, [h("strong", { textContent: n.nome }),
          h("small", { textContent: n.troncoNome + " · " + n.galhoNome + " · camada " + ROMANOS[n.camada] + " · " + (ESTADOS[n.estado] || "") })]);
        b.addEventListener("click", () => { lista.hidden = true; busca.value = ""; this.selecionar(n.id, true); });
        lista.append(h("li", {}, [b]));
      });
      lista.hidden = !achados.length;
    });
    // ESC com texto limpa a busca (e só isso); com a busca vazia, o ESC segue e fecha a tela cheia (static/app.js).
    busca.addEventListener("keydown", (e) => {
      if (e.key !== "Escape" || (!busca.value && lista.hidden)) return;
      e.preventDefault();
      lista.hidden = true;
      busca.value = "";
    });
    const menos = h("button", { type: "button", className: "arv-zoom", textContent: "−" });
    menos.setAttribute("aria-label", "Afastar");
    menos.addEventListener("click", () => this.zoomNoCentro(0.8));
    const mais = h("button", { type: "button", className: "arv-zoom", textContent: "+" });
    mais.setAttribute("aria-label", "Aproximar");
    mais.addEventListener("click", () => this.zoomNoCentro(1.25));
    caixa.append(busca, menos, mais, lista);
    return caixa;
  }

  // -------------------------------------------------------------- mundo
  desenharMundo() {
    const d = this.dados;
    const m = d.mundo;
    const mundo = this.mundo;
    mundo.replaceChildren();
    const fundo = s("g", { class: "arv-fundo" });
    m.camadas.forEach((c) => {
      const meio = (c.de + c.ate) / 2;
      fundo.append(s("circle", { class: "arv-anel", r: meio.toFixed(1) }));
    });
    Object.values(m.portoes).forEach((r) => fundo.append(s("circle", { class: "arv-anel-portao", r: Number(r).toFixed(1) })));
    const meu = this.troncoDoHeroi();
    const angRotulo = meu !== null && d.centros[meu] !== undefined ? d.centros[meu] - d.larguras[meu] / 2 : -Math.PI / 2;
    m.camadas.forEach((c) => {
      const t = s("text", { class: "arv-camada-rotulo", x: (c.de * Math.cos(angRotulo)).toFixed(1), y: (c.de * Math.sin(angRotulo)).toFixed(1) });
      t.textContent = ROMANOS[c.camada];
      fundo.append(t);
    });
    Object.entries(d.centros).forEach(([tronco, a]) => {
      const p = d.progresso.find((x) => x.tronco === tronco);
      if (!p) return;
      const r = m.raio - 50;
      const t = s("text", { class: "arv-via-rotulo", x: (r * Math.cos(a)).toFixed(1), y: (r * Math.sin(a)).toFixed(1), "data-via": tronco });
      t.textContent = p.nome.replace(" (sem Via)", "").toUpperCase();
      fundo.append(t);
    });
    const fios = s("g", { class: "arv-fios" });
    const nos = s("g", { class: "arv-nos" });
    this.elNos = {};
    this.elFios = {};
    d.nos.forEach((n) => {
      const pai = n.preRequisito && this.porId[n.preRequisito];
      if (pai || n.camada === 0) {
        const de = pai || { x: n.x * 0.32, y: n.y * 0.32 };
        const mx = (de.x + n.x) / 2;
        const my = (de.y + n.y) / 2;
        const caminho = s("path", { class: "arv-fio", d: `M${de.x} ${de.y}Q${(mx * 1.05).toFixed(1)} ${(my * 1.05).toFixed(1)} ${n.x} ${n.y}`, "data-via": n.tronco });
        const aceso = (x) => x && ["aceso", "heranca", "concedida", "suspenso"].includes(x.estado);
        if (n.estado === "caminho" || (pai && pai.estado === "caminho" && (aceso(n) || n.estado === "caminho"))) caminho.dataset.estado = "caminho";
        else if (aceso(n) && (!pai || aceso(pai))) caminho.dataset.estado = "aceso";
        if (!pai) caminho.setAttribute("opacity", "0.35");
        fios.append(caminho);
        this.elFios[n.id] = caminho;
      }
      const g = this.no(n);
      nos.append(g);
      this.elNos[n.id] = g;
    });
    mundo.append(fundo, fios, this.medalhao(), this.portoes(), nos);
    this.efeitos = s("g", { class: "arv-efeitos" });
    mundo.append(this.efeitos);
    this.aplicarFiltros();
    this.marcarCaminho();
  }

  no(n) {
    const g = s("g", { class: "arv-no", transform: `translate(${n.x} ${n.y})`, "data-no": n.id, "data-via": n.tronco, "data-estado": n.estado,
      role: "button", tabindex: "0", "aria-label": `${n.nome}, ${n.troncoNome}, ${n.galhoNome}, camada ${ROMANOS[n.camada]}: ${ESTADOS[n.estado] || n.estado}` });
    if (n.apice) g.dataset.apice = "";
    const r = n.r;
    g.append(s("circle", { class: "arv-toque", r: TOQUE_MUNDO }), s("circle", { class: "arv-brilho", r: r + 11 }), s("circle", { class: "arv-pulso", r }));
    if (n.apice) g.append(s("circle", { class: "arv-apice", r: r + 15 }));
    if (n.estado === "caminho") {
      // A14: sem a gravura da técnica; só a marca do caminho.
      g.append(s("path", { class: "arv-moldura", d: moldura(n.selo ? n.selo.moldura : "anel", r) }), s("circle", { class: "arv-miolo", r }),
        s("path", { class: "arv-marca-caminho", d: "M0 -4l4 4-4 4-4-4z" }));
    } else if (n.selo) {
      g.append(...desenharSelo(n.selo, r).childNodes);
    }
    const insignia = { heranca: "H", concedida: "K", suspenso: "…" }[n.estado];
    if (insignia) {
      const ix = r * 0.78;
      const iy = -r * 0.78;
      const t = s("text", { class: "arv-insignia-texto", x: ix.toFixed(1), y: (iy + 3.2).toFixed(1) });
      t.textContent = insignia;
      g.append(s("circle", { class: "arv-insignia", cx: ix.toFixed(1), cy: iy.toFixed(1), r: 6.5 }), t);
    }
    const rotulo = s("text", { class: "arv-rotulo", y: (r + 20).toFixed(1) });
    linhasDoRotulo(n.nome).forEach((linha, i) => {
      const t = s("tspan", { x: 0, dy: i ? "1.1em" : 0 });
      t.textContent = linha;
      rotulo.append(t);
    });
    g.append(rotulo);
    g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.selecionar(n.id); } });
    return g;
  }

  medalhao() {
    const r = this.dados.mundo.medalhao;
    const g = s("g", { class: "arv-medalhao", "aria-hidden": "true" });
    const t = s("text", { y: 5 });
    t.textContent = "GUILDA";
    g.append(s("circle", { r: r - 10 }), s("circle", { class: "arv-medalhao-giro", r: r - 20 }),
      s("path", { d: `M0 ${-r + 30}L${r - 30} 0L0 ${r - 30}L${-r + 30} 0z` }), t);
    return g;
  }

  portoes() {
    const g = s("g", { class: "arv-portoes" });
    this.elPortoes = {};
    const meu = this.troncoDoHeroi();
    if (meu === null || this.dados.centros[meu] === undefined) return g;
    const a = this.dados.centros[meu];
    this.dados.mestres.forEach((mestre) => {
      const r = Number(this.dados.mundo.portoes[mestre.camada]);
      const x = r * Math.cos(a);
      const y = r * Math.sin(a);
      const p = s("g", { class: "arv-portao", transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})`, "data-mestre": mestre.id, "data-estado": mestre.estado,
        role: "button", tabindex: "0", "aria-label": `${mestre.nome}: portão da camada ${ROMANOS[mestre.camada]}` });
      const t = s("text", { y: 48 });
      t.textContent = mestre.nome;
      p.append(s("circle", { class: "arv-toque", r: TOQUE_MUNDO, fill: "transparent" }), s("circle", { class: "arv-portao-aro", r: 30 }),
        s("path", { class: "arv-portao-coroa", d: "M-15 9h30M-14 9-16 -7l8 6 8-12 8 12 8-6-2 16" }), t);
      p.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.selecionar("mestre:" + mestre.id); } });
      g.append(p);
      this.elPortoes[mestre.id] = p;
    });
    return g;
  }

  aplicarFiltros() {
    if (!this.elNos) return;
    this.dados.nos.forEach((n) => {
      const fora = (this.filtroVia !== null && n.tronco !== this.filtroVia) || (this.filtroGalho && n.galho !== this.filtroGalho);
      const el = this.elNos[n.id];
      if (fora) { el.setAttribute("opacity", "0.14"); el.dataset.fora = ""; } else { el.removeAttribute("opacity"); delete el.dataset.fora; }
      const fio = this.elFios[n.id];
      if (fio) { if (fora) fio.setAttribute("opacity", "0.08"); else fio.setAttribute("opacity", n.preRequisito ? "1" : "0.35"); }
    });
  }

  marcarCaminho() {
    Object.values(this.elNos || {}).forEach((el) => { delete el.dataset.alvo; delete el.dataset.falta; });
    Object.values(this.elFios || {}).forEach((el) => delete el.dataset.alvo);
    if (!this.caminho) return;
    this.caminho.ids.forEach((id) => {
      if (this.elNos[id]) this.elNos[id].dataset.alvo = "";
      if (this.elFios[id] && this.porId[id].preRequisito) this.elFios[id].dataset.alvo = "";
    });
    this.caminho.faltam.forEach((id) => { if (this.elNos[id]) this.elNos[id].dataset.falta = ""; });
  }

  // -------------------------------------------------------------- câmera: arrastar, pinça, roda
  medida() {
    const r = this.svg.getBoundingClientRect();
    return { w: r.width, h: r.height };
  }
  tamanho() {
    // Palco ainda oculto (painel da missão fechado, aba escondida): um tamanho de reserva; o observarTamanho
    // refaz a vista quando o palco ganha tamanho de verdade.
    const { w, h: alt } = this.medida();
    return { w: w || 360, h: alt || 400 };
  }
  aplicarCamera() {
    const c = this.cam;
    this.mundo.setAttribute("transform", `translate(${c.x.toFixed(1)} ${c.y.toFixed(1)}) scale(${c.k.toFixed(4)})`);
    this.raiz.dataset.rotulos = c.k >= ZOOM_ROTULOS ? "todos" : "poucos";
  }
  zoomMin() {
    const { w, h: alt } = this.tamanho();
    return Math.min(w, alt) / (2 * this.dados.mundo.raio);
  }
  zoomEm(fator, cx, cy) {
    const c = this.cam;
    const k = Math.min(ZOOM_MAX, Math.max(this.zoomMin(), c.k * fator));
    const f = k / c.k;
    c.x = cx - (cx - c.x) * f;
    c.y = cy - (cy - c.y) * f;
    c.k = k;
    this.mexeu = true;
    this.aplicarCamera();
  }
  zoomNoCentro(fator) {
    const { w, h: alt } = this.tamanho();
    this.zoomEm(fator, w / 2, alt / 2);
  }
  centrarEm(x, y, k) {
    const { w, h: alt } = this.tamanho();
    this.cam = { k, x: w / 2 - x * k, y: alt / 2 - y * k };
    this.aplicarCamera();
  }
  pontoDoSetor(tronco, raio) {
    const a = this.dados.centros[tronco];
    return { x: raio * Math.cos(a), y: raio * Math.sin(a) };
  }
  // Onde a Árvore começa para o herói: os nós da camada I (círculo inicial) do tronco dele — as raízes da Via.
  // Se couber com o nome legível, entram também os filhos diretos dessas raízes (o primeiro passo da trilha).
  comecoDoHeroi() {
    const meu = this.troncoDoHeroi();
    if (meu === null) return null;
    const doTronco = this.dados.nos.filter((n) => n.tronco === meu);
    if (!doTronco.length) return null;
    const primeira = Math.min(...doTronco.map((n) => n.camada));
    const raizes = doTronco.filter((n) => n.camada === primeira);
    const ids = new Set(raizes.map((n) => n.id));
    const filhos = this.dados.nos.filter((n) => ids.has(n.preRequisito));
    return { raizes, filhos };
  }
  // Caixa em unidades de mundo de um grupo de nós, com folga para a moldura (em cima) e o rótulo de 2 linhas (embaixo).
  caixaDosNos(nos) {
    const xs = nos.flatMap((n) => [n.x - n.r - FOLGA_ROTULO_X, n.x + n.r + FOLGA_ROTULO_X]);
    const ys = nos.flatMap((n) => [n.y - n.r - FOLGA_CIMA, n.y + n.r + FOLGA_BAIXO]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    return { cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, w: x1 - x0, h: y1 - y0 };
  }
  zoomQueCabe(caixa) {
    const { w, h: alt } = this.tamanho();
    return Math.min(ZOOM_ABERTURA, (w - 2 * MARGEM_PX) / caixa.w, (alt - 2 * MARGEM_PX) / caixa.h);
  }
  enquadrar(tudo) {
    this.vistaTudo = Boolean(tudo);
    this.mexeu = false;
    const comeco = tudo ? null : this.comecoDoHeroi();
    if (!comeco) {
      this.centrarEm(0, 0, this.zoomMin());
      return;
    }
    // Abre centrada no começo da Via (o meio das raízes), no zoom de abertura (toque > 44 px, nome legível) ou no que
    // fizer o começo caber inteiro, sem nó nem rótulo cortado na borda; se couber com o nome legível, o primeiro
    // passo da trilha (os filhos das raízes) entra na vista também, sem tirar as raízes do centro.
    const raizes = this.caixaDosNos(comeco.raizes);
    let caixa = this.caixaEmVolta(raizes, this.caixaDosNos([...comeco.raizes, ...comeco.filhos]));
    if (!comeco.filhos.length || this.zoomQueCabe(caixa) < ZOOM_ROTULOS) caixa = raizes;
    const k = Math.max(this.zoomMin(), ZOOM_TOQUE, this.zoomQueCabe(caixa));
    this.centrarEm(raizes.cx, raizes.cy, k);
  }
  // A menor caixa centrada no centro de `meio` que contém `tudo`.
  caixaEmVolta(meio, tudo) {
    const w = 2 * Math.max(meio.cx - (tudo.cx - tudo.w / 2), tudo.cx + tudo.w / 2 - meio.cx);
    const alt = 2 * Math.max(meio.cy - (tudo.cy - tudo.h / 2), tudo.cy + tudo.h / 2 - meio.cy);
    return { cx: meio.cx, cy: meio.cy, w, h: alt };
  }
  // O palco muda de tamanho (painel que abre, aba que aparece, celular que gira): sem o jogador ter mexido, a vista
  // inicial é refeita no tamanho novo; depois que ele mexeu, o ponto do centro fica no centro.
  observarTamanho() {
    if (!window.ResizeObserver) return;
    this.ultimaMedida = this.medida();
    new ResizeObserver(() => {
      const antes = this.ultimaMedida;
      const agora = this.medida();
      this.ultimaMedida = agora;
      if (!agora.w || !agora.h || (agora.w === antes.w && agora.h === antes.h)) return;
      if (!this.mexeu || !antes.w || !antes.h) { this.enquadrar(this.vistaTudo); this.rolarAteATeia(); return; }
      this.cam.x += (agora.w - antes.w) / 2;
      this.cam.y += (agora.h - antes.h) / 2;
      this.aplicarCamera();
    }).observe(this.palco);
  }
  // Tela cheia em pé (arvore.css): a Árvore rola por dentro, com os filtros acima da teia. Ela abre já rolada até a
  // busca, com a teia ocupando o resto da tela; os filtros ficam a um gesto para cima.
  rolarAteATeia(sempre) {
    const r = this.raiz;
    if ((this.mexeu && !sempre) || r.scrollHeight <= r.clientHeight + 1 || getComputedStyle(r).overflowY === "visible") return;
    const busca = r.querySelector(".arv-ferramentas");
    const alvo = Math.max(0, busca.getBoundingClientRect().top - r.getBoundingClientRect().top + r.scrollTop - 4);
    const fim = r.scrollHeight - r.clientHeight;
    r.scrollTop = fim - alvo < 12 ? fim : alvo; // perto do fim, encosta nele: o pé da teia não fica 1 px fora da tela
  }
  focarSetor(tronco) {
    const c = this.dados.mundo.camadas;
    const p = this.pontoDoSetor(tronco, (c[0].de + c[2].ate) / 2);
    this.centrarEm(p.x, p.y, Math.max(this.zoomMin(), 0.5));
    this.mexeu = true;
    this.trazerPalco();
  }
  // O palco pode estar fora da vista (em pé, abaixo dos filtros): traz a teia antes de mostrar o que mudou nela.
  // Na tela cheia a Árvore rola por dentro (e a página atrás não se mexe); fora dela, rola a página.
  trazerPalco() {
    if (getComputedStyle(this.raiz).overflowY !== "visible") this.rolarAteATeia(true);
    else if (this.palco.scrollIntoView) this.palco.scrollIntoView({ block: "center" });
  }
  focarNo(n) {
    this.trazerPalco();
    this.centrarEm(n.x, n.y, Math.max(this.cam.k, 1));
    this.mexeu = true;
  }
  ligarCamera() {
    const svg = this.svg;
    const ponteiros = new Map();
    let arrasto = 0;
    let pinca = 0;
    let alvoDoToque = null;
    svg.addEventListener("pointerdown", (e) => {
      ponteiros.set(e.pointerId, { x: e.clientX, y: e.clientY });
      arrasto = 0;
      alvoDoToque = e.target.closest("[data-no], [data-mestre]");
      try { svg.setPointerCapture(e.pointerId); } catch (_) { /* sem captura: segue sem ela */ }
    });
    svg.addEventListener("pointermove", (e) => {
      const antes = ponteiros.get(e.pointerId);
      if (!antes) return;
      const agora = { x: e.clientX, y: e.clientY };
      ponteiros.set(e.pointerId, agora);
      if (ponteiros.size === 1) {
        arrasto += Math.abs(agora.x - antes.x) + Math.abs(agora.y - antes.y);
        if (arrasto < 6) return;
        this.cam.x += agora.x - antes.x;
        this.cam.y += agora.y - antes.y;
        this.mexeu = true;
        this.aplicarCamera();
      } else if (ponteiros.size === 2) {
        const [a, b] = [...ponteiros.values()];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        const caixa = svg.getBoundingClientRect();
        if (pinca) this.zoomEm(dist / pinca, (a.x + b.x) / 2 - caixa.left, (a.y + b.y) / 2 - caixa.top);
        pinca = dist;
        arrasto = 99;
      }
    });
    const fim = (e) => {
      const tocou = ponteiros.size === 1 && arrasto < 6 && alvoDoToque;
      ponteiros.delete(e.pointerId);
      if (ponteiros.size < 2) pinca = 0;
      if (tocou && e.type === "pointerup") {
        const alvo = alvoDoToque;
        alvoDoToque = null;
        this.selecionar(alvo.dataset.no || "mestre:" + alvo.dataset.mestre);
      }
    };
    svg.addEventListener("pointerup", fim);
    svg.addEventListener("pointercancel", fim);
    svg.addEventListener("wheel", (e) => {
      e.preventDefault();
      const caixa = svg.getBoundingClientRect();
      this.zoomEm(e.deltaY < 0 ? 1.12 : 0.89, e.clientX - caixa.left, e.clientY - caixa.top);
    }, { passive: false });
  }

  // -------------------------------------------------------------- seleção e carta
  selecionar(id, focar) {
    this.selecionado = id;
    Object.values(this.elNos).forEach((el) => delete el.dataset.selecionado);
    if (this.elNos[id]) this.elNos[id].dataset.selecionado = "";
    if (focar && this.porId[id]) this.focarNo(this.porId[id]);
    if (this.caminho && this.caminho.alvo !== id) { this.caminho = null; this.marcarCaminho(); }
    this.mostrarCarta();
  }

  mostrarCarta() {
    const carta = this.carta;
    const id = this.selecionado;
    if (!id) {
      carta.dataset.vazia = "";
      delete carta.dataset.via;
      carta.replaceChildren(h("p", { className: "arv-carta-nota", textContent: "Toque num nó para ver a carta da técnica: o que ela faz, o custo e o que falta." }));
      return;
    }
    if (id.startsWith("mestre:")) return this.cartaDoMestre(this.dados.mestres.find((m) => m.id === id.slice(7)));
    const n = this.porId[id];
    if (!n) { carta.dataset.vazia = ""; return; }
    delete carta.dataset.vazia;
    carta.dataset.via = n.tronco;
    carta.replaceChildren(...this.conteudoDaCarta(n));
  }

  fechar() {
    this.selecionado = null;
    Object.values(this.elNos).forEach((el) => delete el.dataset.selecionado);
    this.mostrarCarta();
  }

  topoDaCarta(arte, titulo, meta) {
    const fechar = h("button", { type: "button", className: "arv-carta-fechar", textContent: "×" });
    fechar.setAttribute("aria-label", "Fechar a carta");
    fechar.addEventListener("click", () => this.fechar());
    return h("div", { className: "arv-carta-topo" }, [arte, h("div", {}, [h("h3", { textContent: titulo }), h("p", { className: "arv-carta-meta", textContent: meta })]), fechar]);
  }

  arteDaCarta(n) {
    const caixa = h("div", { className: "arv-carta-arte" });
    caixa.dataset.via = n.tronco;
    const svg = s("svg", { viewBox: "-40 -40 80 80", "aria-hidden": "true" });
    const g = s("g", { class: "arv-no", "data-via": n.tronco, "data-estado": n.estado === "travado" ? "disponivel" : n.estado });
    if (n.estado === "caminho") {
      g.append(s("path", { class: "arv-moldura", d: moldura(n.selo ? n.selo.moldura : "anel", 26) }), s("circle", { class: "arv-miolo", r: 26 }),
        s("path", { class: "arv-marca-caminho", d: "M0 -6l6 6-6 6-6-6z" }));
    } else if (n.selo) {
      g.append(...desenharSelo(n.selo, 26).childNodes);
    }
    svg.append(g); // as gravuras vêm do <defs> da teia (mesmo documento): ids únicos
    caixa.append(svg);
    return caixa;
  }

  conteudoDaCarta(n) {
    const partes = [this.topoDaCarta(this.arteDaCarta(n), n.nome, `${n.troncoNome} · ${n.galhoNome} · camada ${n.camadaNome}`)];
    const estado = h("p", { className: "arv-carta-estado", textContent: ESTADOS[n.estado] || n.estado });
    estado.dataset.estado = n.estado;
    partes.push(estado);
    if (n.estado === "caminho") {
      partes.push(h("p", { className: "arv-carta-nota", textContent: "Caminho de herança: aceso de graça para ligar a sua herança. Abre o pré-requisito, mas não é técnica utilizável — você não a usa na missão." }));
    } else {
      partes.push(h("p", { className: "arv-carta-efeito", textContent: n.efeito }));
    }
    const numeros = h("dl", { className: "arv-carta-numeros" });
    const par = (dt, dd) => numeros.append(h("div", {}, [h("dt", { textContent: dt }), h("dd", { textContent: dd })]));
    par("Custo", n.custoPe ? n.custoPe + " PE" : "grátis (truque)");
    par("Círculo", ROMANOS[n.circulo] + " de VI");
    par("Aprender", n.custo + " ponto");
    if (n.portao) par("Portão", "atributo " + n.portao.minimo + "+");
    partes.push(numeros);
    if (n.estado === "heranca") partes.push(h("p", { className: "arv-carta-nota", textContent: "Herança: você já sabia esta técnica; ela acendeu sem custo." }));
    if (n.estado === "suspenso" || n.estado === "concedida") partes.push(h("p", { className: "arv-carta-nota", textContent: n.motivo }));
    if (n.faltas && n.faltas.length && n.estado !== "suspenso") {
      partes.push(h("p", { className: "arv-carta-meta", textContent: "O que falta:" }));
      partes.push(h("ul", { className: "arv-faltas" }, n.faltas.map((f) => h("li", {}, [h("b", { textContent: TIPOS_FALTA[f.tipo] || f.tipo }), h("span", { textContent: f.texto })]))));
    }
    partes.push(this.acoesDaCarta(n));
    return partes;
  }

  mestrePendente(n) {
    return (this.dados.mestres || []).filter((m) => m.camada <= n.camada && m.estado !== "concluido").pop() || null;
  }

  acoesDaCarta(n) {
    const acoes = h("div", { className: "arv-carta-acoes" });
    if (this.o.modo === "usar") {
      if (!n.utilizavel) {
        acoes.append(h("p", { className: "arv-carta-nota", textContent: "Apagada: só leitura na missão. Aprende-se fora dela, na tela do herói." }));
      } else if (n.modo === "reacao") {
        acoes.append(h("p", { className: "arv-carta-nota", textContent: "Reação: dispara sozinha quando o momento chega." }));
      } else {
        const pe = Number(this.o.pe || 0);
        const usar = h("button", { type: "button", className: "botao-selo", textContent: "Usar · " + (n.custoPe ? n.custoPe + " PE" : "grátis") });
        usar.disabled = Boolean(this.o.bloqueado) || n.custoPe > pe;
        usar.addEventListener("click", () => this.o.escrever && this.o.escrever(textoDeUso(n, this.o.alvo)));
        acoes.append(usar);
        if (n.custoPe > pe) acoes.append(h("p", { className: "arv-carta-nota", textContent: "Faltam PE: custa " + n.custoPe + ", você tem " + pe + "." }));
      }
      return acoes;
    }
    if (n.preRequisito && !n.utilizavel) {
      const acender = h("button", { type: "button", className: "botao-contorno", textContent: "Acender o caminho" });
      acender.addEventListener("click", () => this.acenderCaminho(n.id));
      acoes.append(acender);
    }
    if (n.podeAprender) {
      const mestre = this.mestrePendente(n);
      const rotulo = (n.estado === "caminho" ? "Aprender (vira técnica sua) · " : "Aprender · ") + n.custo + " ponto" + (mestre ? " + " + mestre.runas + " Runas" : "");
      const aprender = h("button", { type: "button", className: "botao-selo arv-aprender", textContent: rotulo });
      aprender.addEventListener("click", () => this.aprender(n, mestre, aprender));
      acoes.append(aprender);
    }
    return acoes;
  }

  cartaDoMestre(m) {
    const carta = this.carta;
    if (!m) { carta.dataset.vazia = ""; return; }
    delete carta.dataset.vazia;
    carta.dataset.via = this.troncoDoHeroi() ?? "";
    const arte = h("div", { className: "arv-carta-arte" });
    arte.append(s("svg", { viewBox: "-40 -40 80 80", "aria-hidden": "true" }, [s("g", { class: "arv-portao", "data-estado": m.estado }, [
      s("circle", { class: "arv-portao-aro", r: 30 }), s("path", { class: "arv-portao-coroa", d: "M-15 9h30M-14 9-16 -7l8 6 8-12 8 12 8-6-2 16" })])]));
    const estados = { concluido: "Concluído", pronto: "Pronto para concluir", falta_taxa: "Falta a taxa", falta_investimento: "Falta investimento", falta_anterior: "Falta o Mestre anterior" };
    const partes = [this.topoDaCarta(arte, m.nome, "Portão da camada " + m.camadaNome), h("p", { className: "arv-carta-estado", textContent: estados[m.estado] || m.estado })];
    const numeros = h("dl", { className: "arv-carta-numeros" });
    numeros.append(h("div", {}, [h("dt", { textContent: "Investimento" }), h("dd", { textContent: m.temProprios + "/" + m.nosProprios + " técnicas da sua Via" })]),
      h("div", {}, [h("dt", { textContent: "Taxa" }), h("dd", { textContent: m.runas + " Runas" })]));
    partes.push(numeros);
    if (m.motivo) partes.push(h("p", { className: "arv-carta-nota", textContent: m.motivo }));
    partes.push(h("p", { className: "arv-carta-nota", textContent: "Da camada " + ROMANOS[m.camada] + " em diante, todo nó passa por este Mestre. Aprender o primeiro nó da camada conclui o Mestre na mesma hora, se o investimento e as Runas estiverem prontos." }));
    if (this.o.modo === "progredir" && m.estado === "pronto") {
      const b = h("button", { type: "button", className: "botao-selo", textContent: "Concluir o " + m.nome + " · " + m.runas + " Runas" });
      b.addEventListener("click", () => this.concluirMestre(m, b));
      partes.push(h("div", { className: "arv-carta-acoes" }, [b]));
    }
    carta.replaceChildren(...partes);
  }

  // -------------------------------------------------------------- ações
  async acenderCaminho(id) {
    try {
      const dados = await pedir("/api/personagens/" + this.o.personagemId + "/arvore?alvo=" + encodeURIComponent(id));
      this.caminho = dados.caminho;
      this.marcarCaminho();
      const ids = (this.caminho && this.caminho.ids) || [];
      if (ids.length) {
        const xs = ids.map((i) => this.porId[i].x);
        const ys = ids.map((i) => this.porId[i].y);
        const { w, h: alt } = this.tamanho();
        const larg = Math.max(...xs) - Math.min(...xs) + 220;
        const altura = Math.max(...ys) - Math.min(...ys) + 220;
        const k = Math.max(this.zoomMin(), Math.min(1, w / larg, alt / altura));
        this.centrarEm((Math.max(...xs) + Math.min(...xs)) / 2, (Math.max(...ys) + Math.min(...ys)) / 2, k);
        this.mexeu = true;
      }
      if (this.o.avisar && this.caminho) {
        const faltam = this.caminho.faltam.length;
        this.o.avisar(faltam ? "Caminho aceso: faltam " + faltam + " nó(s), pulsando na teia." : "Esse caminho já está todo aceso.");
      }
    } catch (erro) {
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  async confirmar(titulo, texto, botao) {
    if (!window.rpgConfirmar) return true;
    return window.rpgConfirmar({ titulo, texto, confirmar: botao, cancelar: "Agora não" });
  }

  async aprender(n, mestre, botao) {
    if (mestre && !(await this.confirmar("Aprender " + n.nome + "?", "Este nó cruza o portão do " + mestre.nome + ": a taxa de " + mestre.runas + " Runas sai junto com o ponto.", "Aprender · " + mestre.runas + " Runas"))) return;
    botao.disabled = true;
    try {
      const r = await pedir("/api/personagens/" + this.o.personagemId + "/arvore/aprender", { no: n.id, chave: "aprender-" + n.id + "-" + Date.now() });
      this.atualizar(r.arvore);
      this.estouro(n.id);
      if (this.o.avisar) this.o.avisar((r.linhas || []).join(" "));
      if (this.o.aoMudar) this.o.aoMudar(r);
    } catch (erro) {
      botao.disabled = false;
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  async concluirMestre(m, botao) {
    if (!(await this.confirmar("Concluir o " + m.nome + "?", "O " + m.nome + " cobra " + m.runas + " Runas.", "Concluir · " + m.runas + " Runas"))) return;
    botao.disabled = true;
    try {
      const r = await pedir("/api/personagens/" + this.o.personagemId + "/arvore/mestre", { mestre: m.id, chave: "mestre-" + m.id + "-" + Date.now() });
      this.atualizar(r.arvore);
      if (this.o.avisar) this.o.avisar((r.linhas || []).join(" "));
      if (this.o.aoMudar) this.o.aoMudar(r);
    } catch (erro) {
      botao.disabled = false;
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  async refazer(botao) {
    const base = "/api/personagens/" + this.o.personagemId + "/arvore/respec";
    try {
      const previa = await pedir(base + "/previa", {});
      if (!previa.podeFazer) { if (this.o.avisar) this.o.avisar(previa.motivo, "erro"); return; }
      const nomes = (lista) => lista.map((x) => x.nome).join(", ");
      const partes = ["Voltam " + previa.pontosDevolvidos + " ponto(s)."];
      if (previa.apagam.length) partes.push("Apagam: " + nomes(previa.apagam) + ".");
      if (previa.voltamACaminho.length) partes.push("Voltam a ser caminho de herança: " + nomes(previa.voltamACaminho) + ".");
      if (previa.mestresPerdidos.length) partes.push("Deixam de valer: " + nomes(previa.mestresPerdidos) + ".");
      partes.push("Herança, caminho de herança e técnicas do kit ficam.");
      const preco = previa.custo ? previa.custo + " Runas" : "grátis (o primeiro)";
      if (!(await this.confirmar("Refazer a Árvore?", partes.join(" ") + " Custo: " + preco + ".", "Refazer · " + preco))) return;
      botao.disabled = true;
      const r = await pedir(base, { chave: "respec-" + Date.now() });
      this.atualizar(r.arvore);
      if (this.o.avisar) this.o.avisar((r.linhas || []).join(" "));
      if (this.o.aoMudar) this.o.aoMudar(r);
    } catch (erro) {
      botao.disabled = false;
      if (this.o.avisar) this.o.avisar(erro.message, "erro");
    }
  }

  // A teia redesenha sem recarregar a página e sem perder a câmera, o filtro e a carta aberta.
  atualizar(dados) {
    if (!dados) return;
    this.dados = dados;
    const cam = this.cam;
    const sel = this.selecionado;
    const cabeca = this.cabeca();
    this.raiz.querySelector(".arv-cabeca").replaceWith(cabeca);
    const troncos = this.troncos();
    this.raiz.querySelector(".arv-troncos").replaceWith(troncos);
    const ativo = troncos.querySelector(`[data-tronco="${CSS.escape(this.filtroVia ?? "")}"]`);
    if (this.filtroVia !== null && ativo) this.marcar(troncos, ativo);
    this.caminho = null;
    this.desenharMundo();
    this.cam = cam;
    this.mexeu = true; // a câmera do jogador fica, mesmo que o palco mude de tamanho depois
    this.aplicarCamera();
    this.selecionado = null;
    if (sel) this.selecionar(sel);
  }

  // Modo uso: a cada turno a partida manda PE, alvo e bloqueio novos; a teia fica (câmera e carta abertas).
  atualizarUso({ pe, alvo, bloqueado }) {
    Object.assign(this.o, { pe, alvo, bloqueado });
    this.raiz.querySelector(".arv-cabeca").replaceWith(this.cabeca());
    this.mostrarCarta();
  }

  estouro(id) {
    const n = this.porId[id];
    if (!n || !this.efeitos) return;
    const anel = s("circle", { class: "arv-estouro", cx: n.x, cy: n.y, r: n.r + 6 });
    this.efeitos.append(anel);
    setTimeout(() => anel.remove(), 800);
  }
}
