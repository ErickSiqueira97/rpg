// Torre Infinita: a entrada (aba Torre do lobby) e a subida solo (tela cheia, com o HUD da missão).
// O servidor é o juiz: a tela só mostra o que /api/torre devolve e manda as escolhas reais do motor
// (agir, seguir, descansar, recuar). Nada aqui calcula PV, marco ou recorde.
// Cartão 299: a subida é o componente de missão (missao-tela.js, o mesmo do solo e da mesa) montado em #torre; o HUD
// segue o da missão (hud-missao.js, modo "torre"). Voltar ao início não encerra: a subida fica salva entre andares e na luta.
const ESTILO = "/static/torre.css?v=1";

let entrada = null; // o painel da aba Torre
let tela = null; // a <section id="torre">
let estado = null;
let personagemId = null;
let ultimoFim = null;
let ocupado = false;
let vez = 0; // cartão 448: só a cena pedida pela vista mais nova entra na tela

function el(tag, props, ...filhos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") n.className = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k === "textContent" || k === "hidden" || k === "disabled" || k === "type" || k === "htmlFor") n[k] = v;
    else n.setAttribute(k, v);
  }
  for (const f of filhos.flat()) if (f !== null && f !== undefined && f !== false) n.append(f);
  return n;
}
const txt = (tag, cls, texto) => el(tag, { class: cls, textContent: texto });
const botao = (texto, fn, cls) => el("button", { type: "button", class: cls || "botao-contorno", textContent: texto, onclick: fn });
const runas = (n) => n + (n === 1 ? " Runa" : " Runas");
const andarDe = (n) => n + "º andar";

function carregarEstilo() {
  if (document.querySelector("link[data-torre]")) return Promise.resolve();
  return new Promise((ok) => {
    const l = el("link", { rel: "stylesheet", href: ESTILO, "data-torre": "1" });
    l.addEventListener("load", ok);
    l.addEventListener("error", ok);
    document.head.append(l);
  });
}

const chamar = (caminho, corpo) => api(caminho, corpo === undefined ? {} : { method: "POST", body: JSON.stringify(corpo) });

async function recarregar() {
  estado = await chamar("/api/torre" + (personagemId ? "?personagem=" + encodeURIComponent(personagemId) : ""));
  personagemId = estado.personagemId;
  desenharEntrada();
}

export async function montar(painel) {
  entrada = painel;
  tela = document.getElementById("torre");
  await carregarEstilo();
  try {
    await recarregar();
  } catch (erro) {
    entrada.replaceChildren(txt("h2", "visually-hidden", "Torre Infinita"), txt("p", "torre-aviso", erro.message));
  }
}

async function agirTela(fn) {
  if (ocupado) return;
  ocupado = true;
  (tela && !tela.hidden ? tela : entrada).setAttribute("aria-busy", "true");
  try { await fn(); } catch (erro) { say(erro.message); } finally {
    ocupado = false;
    tela.removeAttribute("aria-busy");
    entrada.removeAttribute("aria-busy");
    // O componente desenha o Agir travado enquanto envia (eventos.ocupado): solto o envio, a subida se redesenha.
    if (!tela.hidden && mt && estado && estado.subida) desenharSubida();
  }
}

// ------------------------------------------------------------------ a entrada (aba Torre do lobby)
function heroiAtual() { return (estado.herois || []).find((h) => h.id === personagemId) || null; }

function cadeado() {
  return window.rpgCarrossel ? window.rpgCarrossel.cadeado() : null;
}

function desenharEntrada() {
  const h = heroiAtual();
  const temporada = estado.temporada ? estado.temporada.nome || estado.temporada.id : null;
  const partes = [
    txt("h2", "torre-titulo", "Torre Infinita"),
    // R64 (cartão 387): desde o 336 a Torre não tem topo; o número de andares só aparece numa Torre com topo.
    txt("p", "torre-sub", (estado.catalogo.infinita ? "Um guardião por andar, sem topo" : estado.catalogo.andares + " andares, um guardião por andar") +
      (temporada ? " · " + temporada : "")),
    escada(h),
  ];
  const herois = estado.herois || [];
  if (herois.length > 1) {
    partes.push(el("div", { class: "segmentado torre-herois", role: "group", "aria-label": "Herói na Torre" },
      ...herois.map((x) => el("button", { type: "button", "aria-pressed": String(x.id === personagemId),
        textContent: x.nome, onclick: () => { personagemId = x.id; ultimoFim = null; recarregar().catch((e) => say(e.message)); } }))));
  }
  if (ultimoFim) partes.push(fim(ultimoFim));
  partes.push(porta(h));
  if (h && estado.ultima && !ultimoFim) partes.push(txt("p", "torre-nota", "Última subida de " + h.nome + ": " + resumoFim(estado.ultima)));
  if (h && !h.cadeado) { const m = marcosDoHeroi(estado.marcosTemporada, h.nome); if (m) partes.push(txt("p", "torre-nota torre-marcos-temporada", m)); }
  partes.push(regras());
  entrada.replaceChildren(...partes);
}

// R63 (cartão 387): a capa da entrada é a própria escada, em traço: os andares escritos (apagados acima do ponto
// alcançado), os marcos em ouro, a escada que segue tracejada além do topo (Torre infinita) e o guardião do 1º andar
// em silhueta (a genérica do Bestiário: nada se revela antes da hora). Sem caixa (regra 10); o texto vai na legenda.
const SVG = "http://www.w3.org/2000/svg";
const SILHUETA = "M12 3c-3 0-5 2.2-5 5 0 1.6.6 2.8 1.6 3.7C6.5 13 5 15.4 5 18.5V21h14v-2.5c0-3.1-1.5-5.5-3.6-6.8 1-.9 1.6-2.1 1.6-3.7 0-2.8-2-5-5-5z";
function s(tag, attrs) {
  const n = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs || {})) n.setAttribute(k, v);
  return n;
}

function escada(h) {
  const cat = estado.catalogo;
  const topo = cat.andares || 20;
  const marcos = (cat.marcos || []).map((m) => m.andar).filter((a) => a <= topo);
  const alcancado = Math.min(topo, (h && (h.andar || (estado.ultima && estado.ultima.andarMaximo))) || 0);
  const X0 = 44, BASE = 164, W = 256 / topo, R = 128 / topo;
  const trecho = (de, ate) => {
    let d = "M" + (X0 + (de - 1) * W).toFixed(1) + " " + (BASE - (de - 1) * R).toFixed(1);
    for (let i = de; i <= ate; i++) d += "V" + (BASE - i * R).toFixed(1) + "H" + (X0 + i * W).toFixed(1);
    return d;
  };
  const svg = s("svg", { viewBox: "0 0 320 180", "aria-hidden": "true", focusable: "false" });
  svg.append(s("path", { class: "torre-escada-chao", d: "M4 " + BASE + "H" + X0 }));
  svg.append(s("path", { class: "torre-escada-guardiao", d: SILHUETA, transform: "translate(8 " + (BASE - 27.5) + ") scale(1.3)" }));
  if (alcancado) svg.append(s("path", { class: "torre-escada-degraus torre-escada-feito", d: trecho(1, alcancado) }));
  if (alcancado < topo) svg.append(s("path", { class: "torre-escada-degraus", d: trecho(alcancado + 1, topo) }));
  const fimX = X0 + topo * W, fimY = BASE - topo * R;
  if (cat.infinita) svg.append(s("path", { class: "torre-escada-degraus torre-escada-alem", d: "M" + fimX + " " + fimY + "L316 6" }));
  for (const a of marcos) {
    const x = X0 + (a - 0.5) * W, y = BASE - a * R;
    svg.append(s("path", { class: "torre-escada-marco", d: "M" + x.toFixed(1) + " " + (y - 9).toFixed(1) + "l4 4-4 4-4-4z" }));
    const n = s("text", { class: "torre-escada-num", x: x.toFixed(1), y: (y - 14).toFixed(1) });
    n.textContent = a + "º";
    svg.append(n);
  }
  const legenda = ["O guardião do 1º andar espera sob a névoa."];
  if (marcos.length) legenda.push("Marcos no " + marcos.map((a) => a + "º").join(", ").replace(/, ([^,]*)$/, " e $1") + ".");
  if (cat.infinita) legenda.push("Depois do " + topo + "º, a escada recomeça, mais forte.");
  return el("figure", { class: "torre-escada" }, svg, txt("figcaption", "torre-escada-legenda", legenda.join(" ")));
}

// O que o herói escolhido pode fazer agora: o cadeado da Guilda, o motivo do servidor, continuar ou subir.
function porta(h) {
  const sec = el("div", { class: "torre-porta" });
  if (!h) {
    sec.append(txt("p", "torre-aviso", "Crie um herói para subir a Torre."));
    return sec;
  }
  if (h.cadeado) {
    sec.dataset.bloqueado = "";
    sec.append(el("p", { class: "torre-trava" }, cadeado(), txt("strong", "", "Bloqueado")), txt("p", "torre-aviso", h.motivo));
  } else if (h.motivo) sec.append(txt("p", "torre-aviso", h.motivo));
  else if (h.emGrupo) sec.append(txt("p", "torre-aviso", h.nome + " está numa subida com a mesa."));
  else if (h.subidaId) {
    sec.append(txt("p", "torre-nota", h.nome + " está no " + andarDe(h.andar) + ". A subida ficou salva."),
      botao("Continuar a subida", () => abrirSubida(estado.subida), "botao-selo"));
  } else if (!estado.temporada) sec.append(txt("p", "torre-aviso", "A Torre abre junto com a temporada da liga."));
  else {
    sec.append(botao("Subir a Torre com " + h.nome, () => agirTela(async () => {
      const d = await chamar("/api/torre/subir", { personagemId: h.id });
      estado = d;
      personagemId = d.personagemId;
      ultimoFim = null;
      desenharEntrada();
      abrirSubida(d.subida);
    }), "botao-selo"));
  }
  return sec;
}

// Cartão 412: marco pago uma vez por temporada e marco perdido na queda não voltam. A entrada diz, por herói, o
// que a escada ainda paga; antes o jogador subia de novo, cruzava o 5º e saía sem Runas sem saber por quê.
const lista = (andares) => andares.map((a) => a + "º").join(", ").replace(/, ([^,]*)$/, " e $1");
function marcosDoHeroi(marcos, nome) {
  if (!marcos || !marcos.length) return "";
  const de = (estadoMarco) => marcos.filter((m) => m.estado === estadoMarco).map((m) => m.andar);
  const pagos = de("pago"), perdidos = de("perdido"), livres = marcos.filter((m) => m.estado === "livre");
  if (!pagos.length && !perdidos.length) return "";
  const partes = [];
  if (pagos.length) partes.push("já recebeu o " + lista(pagos));
  if (perdidos.length) partes.push("perdeu o " + lista(perdidos) + " numa queda");
  const resto = livres.length
    ? "Ainda pagam: " + livres.map((m) => m.andar + "º (" + runas(m.runas) + ")").join(", ") + "."
    : "Nenhum marco paga mais nesta temporada: a subida vale pelo recorde.";
  return "Nesta temporada, " + nome + " " + partes.join(" e ") + ". " + resto;
}

// O próximo marco que ainda paga acima do andar (o que o intervalo promete quando nada está em risco).
function proximoQuePaga(s) {
  return (s.marcosTemporada || []).find((m) => m.estado === "livre" && m.andar >= (s.intervalo ? s.intervalo.seguir.andar : s.andar)) || null;
}

function regras() {
  const marcos = (estado.catalogo.marcos || []).map((m) => andarDe(m.andar) + ": " + runas(m.runas) + (m.extra ? " e " + m.extra : ""));
  return el("details", { class: "regra-curta torre-regras" },
    el("summary", {}, "Como a Torre funciona ", el("span", { class: "regra-curta-icone", "aria-hidden": "true", textContent: "?" })),
    el("ul", { class: "torre-lista" },
      txt("li", "", "PV e PE não voltam entre andares: cura só com as poções que você leva e técnicas que gastam PE."),
      txt("li", "", "Entre andares: seguir, descansar (+25% do PV máximo e +2 PE, uma vez por intervalo) ou recuar."),
      txt("li", "", "Recuar guarda 100% dos marcos. Cair (0 PV) encerra a subida e leva metade dos marcos em risco" +
        (estado.queda && estado.queda.arredondamento === "teto" ? ", arredondada para cima: com um marco só, ele se perde." : ".")),
      marcos.length ? txt("li", "", "Marcos pagam uma vez por temporada, por herói: " + marcos.join(" · ") + ". O marco perdido numa queda não volta na mesma temporada.") : null));
}

// ------------------------------------------------------------------ a subida: o componente de missão (cartão 299)
// A subida é o componente master de missão (static/missao-tela.js, cartão 375), o MESMO do solo e da mesa, montado em
// #torre com o prefixo "torre-" (o CSS do componente já vale para #torre). A Torre entra só com dados: o mundo público
// da luta (o servidor manda) e a vista do andar, que vira o painel Missão. Nada aqui calcula teste, PV ou prêmio.
let mt = null;

async function garantirTela() {
  mt = mt || await import("/static/missao-tela.js?v=2");
  if (!tela.querySelector(".mesa")) {
    mt.montarTelaMissao(tela, { prefixo: "torre-" });
    tela.querySelector(".mt-texto").maxLength = 600; // a ação na Torre é curta (app/torre_servico.py, TEXTO_MAX)
  }
  return mt;
}

async function abrirSubida(s) {
  if (!s) return;
  document.getElementById("lobby").hidden = true;
  tela.hidden = false;
  window.scrollTo(0, 0);
  await garantirTela();
  try {
    const hud = await window.rpgCarregarHudMissao();
    hud.ligar("torre", {
      titulo: () => "Torre Infinita · " + andarDe(estado.subida ? estado.subida.andar : s.andar),
      voltar: voltarAGuilda,
      guilda: voltarAGuilda,
      preferencias: window.rpgAbrirPreferencias,
    });
  } catch (erro) { /* sem HUD a tela segue: os números também estão na própria Cena */ }
  estado.subida = s;
  desenharSubida();
}

function voltarAGuilda() {
  tela.hidden = true;
  document.getElementById("lobby").hidden = false;
  if (window.irParaTela) window.irParaTela("torre");
  recarregar().catch((e) => say(e.message));
}

function hudDaSubida(s) {
  const hud = window.rpgHudMissao;
  if (!hud || hud.modoAtivo() !== "torre") return;
  const h = heroiAtual() || {};
  // Cartão 412: os PV temporários entram no HUD, como na missão (sem eles, o golpe absorvido parecia PV travado).
  hud.atualizar({ chave: "torre:" + s.id, vida: s.heroi.pv, vidaMax: s.heroi.pvMax, vidaTemp: s.heroi.pvTemp || 0, xp: h.xp,
    xpProximoNivel: h.xpProximoNivel, nivelSeguinte: h.xpProximoNivel == null ? null : h.nivel + 1 });
  const g = s.guardiao;
  hud.contexto(s.luta && g && !g.espera ? { tipo: "combate", alvo: { nome: g.nome, vida: g.vida, vidaMax: g.vidaMax, ca: g.ca,
    condicoes: g.invocador ? ["chama reforço"] : [] }, ordem: [], atual: 0, rodada: null } : null);
}

const minuscula = (t) => t.charAt(0).toLowerCase() + t.slice(1);

// O mundo que o componente lê (o contrato dele), a partir da vista do servidor: só a forma, nenhuma regra. Na luta,
// o mundo público do motor; a prova do andar vira os marcos do painel Missão (o guardião é o marco final).
export function mundoDaTorre(s) {
  const prova = s.luta ? s.prova : null;
  const mundo = s.luta && s.mundo ? { ...s.mundo }
    : { vida: s.heroi.pv, vidaMax: s.heroi.pvMax, pe: s.heroi.pe, peMax: s.heroi.peMax, inimigos: [] };
  delete mundo.quando; // a hora da cena na Torre é o andar
  mundo.local = "Torre Infinita · " + andarDe(s.andar) + (prova && prova.titulo ? ": " + prova.titulo : "");
  mundo.objetivo = s.luta ? (prova && prova.objetivo) || "Vencer o guardião do " + andarDe(s.andar)
    : andarDe(s.andarMaximo) + " vencido. Siga, descanse ou recue";
  mundo.marcosConclusao = prova ? [...prova.passos.map((p) => ({ id: p.id, rotulo: p.rotulo, objetivo: p.rotulo })),
    { id: "guardiao", rotulo: "Vencer o guardião", objetivo: "Vencer o guardião", tipo: "final" }] : [];
  mundo.progressoConclusao = prova ? Object.fromEntries(prova.passos.filter((p) => p.feito).map((p) => [p.id, true])) : {};
  // Antes do guardião não há golpe: a ideia é o próximo passo da prova (o toque só escreve; o servidor monta o teste).
  const passo = prova && prova.estado === "em_curso" && prova.mecanica !== "selo" ? prova.passos.find((p) => !p.feito) : null;
  if (passo) mundo.ideiasDaCena = [{ rotulo: passo.rotulo, nota: "o Mestre rola o teste", texto: "Tento " + minuscula(passo.rotulo) + "." }];
  return mundo;
}

// As opções que são da Torre, no formato do componente: quebrar o selo na luta; no intervalo, Seguir, Descansar e
// Recuar (escolhas reais do motor, na Cena: cartão 378, a escolha consequente fica logo abaixo da narração).
export function opcoesDaTorre(s) {
  if (s.luta) {
    const p = s.prova;
    if (p && p.mecanica === "selo" && p.estado === "em_curso") {
      return [{ rotulo: "Quebrar o selo", nota: "teste · tira a proteção do guardião", texto: "Tento quebrar o selo do guardião." }];
    }
    // Passou escondido: o guardião está na cena sem ter despertado (o componente, com razão, não conta isso como
    // luta). O golpe de surpresa fica na Cena; o motor dá a iniciativa ao herói.
    const quieto = ((s.mundo && s.mundo.inimigos) || []).find((e) => e.torre && e.desprevenido && e.ativo === false && e.vida > 0);
    return quieto ? [{ rotulo: "Atacar de surpresa", nota: "ele não te viu · você age primeiro", naCena: true,
      texto: "Ataco " + quieto.nome + " de surpresa." }] : [];
  }
  const i = s.intervalo;
  if (!i) return [];
  const g = s.guardiao;
  const lista = [];
  if (i.seguir.pode) {
    lista.push({ tipo: "viagem", naCena: true, acao: { tipo: "seguir" }, rotulo: "Seguir para o " + andarDe(i.seguir.andar),
      nota: (g ? "espera: " + g.nome + " · " : "") + (i.seguir.emRisco.length ? "se cair, perde " + emRisco(i.seguir.emRisco) : minuscula(semRisco(s))) });
  }
  if (i.descansar.pode) lista.push({ tipo: "viagem", naCena: true, acao: { tipo: "descansar" }, rotulo: "Descansar", nota: ganhoTexto(i.descansar.ganho) });
  lista.push({ tipo: "viagem", naCena: true, acao: { tipo: "recuar" }, rotulo: "Recuar e guardar",
    nota: i.recuar.guarda.length ? "guarda " + emRisco(i.recuar.guarda) : "a subida acaba aqui" });
  return lista;
}

// O Diário guarda os andares vencidos (o passado da subida), com o prêmio de cada andar do piloto.
export function andaresVencidos(s) {
  const premio = new Map((s.premios || []).map((p) => [p.andar, p]));
  return Array.from({ length: s.andarMaximo || 0 }, (_, i) => {
    const p = premio.get(i + 1);
    return andarDe(i + 1) + " vencido" + (p && p.pago ? " · " + runas(p.runas) : "");
  });
}

// A vista da Torre no painel Missão: o recorde, o próximo marco que paga e o prêmio deste andar.
export function vistaDaTorre(s) {
  const proximo = proximoQuePaga(s);
  const premio = (s.premios || []).find((p) => p.andar === s.andar);
  return ["Recorde nesta subida: " + (s.andarMaximo ? andarDe(s.andarMaximo) : "nenhum andar ainda"),
    proximo ? "Próximo marco: " + andarDe(proximo.andar) + " (" + runas(proximo.runas) + ")" : "",
    premio ? "Este andar paga " + runas(premio.runas) + (premio.pago ? " (já pago nesta temporada)" : "") : ""].filter(Boolean).join(" · ");
}

// A linha do motor na marcação da crônica da missão (a li é grade: glifo | linha; app.js, linhaMecanica).
function linhaDoMotor(linha) {
  const m = String(linha).trim().match(/^([^\p{L}\p{N}\s]+)\s*(.*)$/u);
  return el("li", {}, el("span", { class: "glifo", "aria-hidden": "true", textContent: m ? m[1] : "·" }),
    el("span", { class: "linha", textContent: m ? m[2] : String(linha).trim() }));
}

function desenharLog(s) {
  const log = tela.querySelector(".mt-log");
  const prosa = String(s.narracao || "").split(/\n\s*\n/).filter((p) => p.trim());
  const partes = [];
  if ((s.relato || []).length) partes.push(el("ul", { class: "mecanica", "aria-label": "Resultado da jogada" }, ...s.relato.map(linhaDoMotor)));
  // Cartão 448: o motor já respondeu; a cena chega depois (esperarCena) e, até lá, o log diz que ela vem.
  if (s.narrando) partes.push(el("div", { class: "prosa" }, el("p", { role: "status", textContent: "O narrador está escrevendo…" })));
  else if (prosa.length) partes.push(el("div", { class: "prosa" }, ...prosa.map((p) => txt("p", "", p.trim()))));
  log.replaceChildren(...partes);
}

function desenharSubida() {
  const s = estado.subida;
  const mundo = mundoDaTorre(s);
  const modelo = mt.modeloDaMissao({ titulo: "Torre Infinita", mundo, extras: opcoesDaTorre(s), linhaDoTempo: andaresVencidos(s) });
  if (!s.luta) modelo.acao = { ...modelo.acao, habilitado: false, motivo: "Entre andares: siga, descanse ou recue." };
  mt.desenharTelaMissao(tela, modelo, {
    preencher: (texto) => { const c = tela.querySelector(".mt-texto"); c.value = texto; c.focus(); },
    enviar,
    viajar: (o) => escolher(s, o.acao.tipo),
    abrirMochila: () => window.rpgFolhaJogo && window.rpgFolhaJogo.abrir("torre-tab-inventario", tela),
    ativarAba: (id) => window.rpgAtivarAba && window.rpgAtivarAba(id),
    voltar: voltarAGuilda,
    ocupado: () => ocupado,
  });
  tela.querySelector("#torre-mundo").textContent = vistaDaTorre(s);
  tela.querySelector("#torre-missao-ficha").hidden = true; // a ficha da luta não abre daqui ainda (frente seguinte)
  desenharLog(s);
  hudDaSubida(s);
}

function escolher(s, tipo) {
  if (tipo === "recuar") return recuar(s);
  agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/" + tipo, { personagemId })));
}

// Cartão 412: "nenhum marco em risco" dizia pouco a quem já recebeu os marcos da temporada. Agora diz qual é o
// próximo que paga, ou que nenhum paga mais.
function semRisco(s) {
  const p = proximoQuePaga(s);
  if (p) return "Nenhum marco em risco ainda. O próximo que paga é o " + andarDe(p.andar) + " (" + runas(p.runas) + ").";
  return (s.marcosTemporada || []).length ? "Nenhum marco em risco: os desta temporada já foram pagos ou perdidos." : "Nenhum marco em risco ainda.";
}

function emRisco(lista) { return lista.map((m) => andarDe(m.andar) + " (" + runas(m.runas) + ")").join(", "); }

function ganhoTexto(g) {
  if (!g.pv && !g.pe) return "PV e PE já estão no máximo: descansar agora não recupera nada.";
  return "Recupera +" + g.pv + " PV e +" + g.pe + " PE (25% do PV máximo e 2 PE). Vale uma vez neste intervalo.";
}

function aplicar(d) {
  if (d.fim) {
    ultimoFim = d.fim;
    if (window.atualizarSaguao) window.atualizarSaguao();
    voltarAGuilda();
    return;
  }
  if (d.subida) estado.subida = d.subida;
  desenharSubida();
  vez += 1;
  if (d.subida && d.subida.narrando) esperarCena(d.subida.id, vez);
}

// Cartão 448: o botão solta com o resultado do motor; a cena do narrador entra quando fica pronta.
async function esperarCena(id, minha) {
  let texto = "";
  try { texto = (await chamar("/api/torre/subidas/" + id + "/narracao", { personagemId })).narracao || ""; } catch (_) { /* sem cena: fica o relato */ }
  const s = estado && estado.subida;
  if (minha !== vez || !s || s.id !== id) return;
  s.narracao = texto;
  s.narrando = false;
  if (!tela.hidden && mt) desenharSubida();
}

function enviar(texto) {
  const s = estado.subida;
  texto = String(texto || "").trim();
  if (!texto || !s) return;
  agirTela(async () => {
    const d = await chamar("/api/torre/subidas/" + s.id + "/agir", { personagemId, texto });
    tela.querySelector(".mt-texto").value = "";
    // Cartão 299: o andar vencido paga na hora (uma vez por temporada e herói).
    if (d.premio && d.premio.aplicada) say(andarDe(d.premio.andar) + " vencido: +" + runas(d.premio.runas) + ".");
    aplicar(d);
  });
}

async function recuar(s) {
  const ok = window.rpgConfirmar ? await window.rpgConfirmar({ titulo: "Recuar da Torre?", texto: "A subida acaba aqui e você guarda 100% dos marcos.",
    confirmar: "Recuar e guardar", cancelar: "Continuar na Torre" }) : true;
  if (ok) agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/recuar", { personagemId })));
}

// ------------------------------------------------------------------ fim da subida (volta à aba Torre)
const MOTIVO = { recuo: "recuou", queda: "caiu", conclusao: "venceu a Torre", abandono: "abandonou" };

// semMotivo: no fim da subida o título já diz o motivo ("Você recuou"); a frase não repete.
function resumoFim(f, semMotivo) {
  const recorde = f.recorde ? (semMotivo ? "Recorde no " : " com recorde no ") + andarDe(f.recorde.andar) : "";
  const partes = [semMotivo ? recorde : (MOTIVO[f.motivo] || f.motivo) + recorde].filter(Boolean);
  if (f.marcos && f.marcos.liquidado && f.marcos.liquidado.length) partes.push("guardou " + f.marcos.liquidado.map(andarDe).join(", ") + " (" + runas(f.runas) + ")");
  if (f.marcos && f.marcos.perdido && f.marcos.perdido.length) partes.push("perdeu " + f.marcos.perdido.map(andarDe).join(", "));
  // Cartão 412: sem Runas, a frase diz por quê (marco já pago antes nesta temporada, ou a queda levou os abertos).
  const anteriores = (f.anteriores || []).filter((m) => m.estado === "pago").map((m) => m.andar);
  if (!f.runas && anteriores.length) partes.push("o " + lista(anteriores) + " já " + (anteriores.length > 1 ? "tinham" : "tinha") + " sido pago nesta temporada");
  if (f.estado === "caido") partes.push("saiu com 1 PV da Torre (fora dela a vida volta cheia)");
  const frase = partes.join(" · ");
  return frase && semMotivo ? frase[0].toUpperCase() + frase.slice(1) + "." : frase ? frase + "." : "";
}

function fim(f) {
  const titulo = f.motivo === "queda" ? "Você caiu" : f.motivo === "conclusao" ? "A Torre foi vencida" : "Você recuou";
  return el("section", { class: "torre-fim", role: "status", "aria-label": "Fim da subida" },
    txt("h3", "torre-fim-titulo", titulo), txt("p", "", resumoFim(f, true) || "Andar alcançado: " + andarDe(f.andarMaximo) + "."));
}

// Só as frases (sem DOM), para os testes do cartão 412.
export const textos = { marcosDoHeroi, semRisco, resumoFim };
