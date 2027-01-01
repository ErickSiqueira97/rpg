// Torre Infinita: a entrada (aba Torre do lobby) e a subida solo (tela cheia, com o HUD da missão).
// O servidor é o juiz: a tela só mostra o que /api/torre devolve e manda as escolhas reais do motor
// (agir, seguir, descansar, recuar). Nada aqui calcula PV, marco ou recorde.
// O HUD é o mesmo da missão (hud-missao.js, modo "torre"): PV e XP no topo, PE junto da ação, o guardião na faixa
// do alvo. Voltar ao início não encerra: a subida fica salva entre andares e no meio da luta.
const ESTILO = "/static/torre.css?v=1";
const ATAQUE = "Ataco o guardião";

let entrada = null; // o painel da aba Torre
let tela = null; // a <section id="torre">
let estado = null;
let personagemId = null;
let ultimoFim = null;
let ocupado = false;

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

// ------------------------------------------------------------------ a subida (tela cheia, com o HUD)
async function abrirSubida(s) {
  if (!s) return;
  document.getElementById("lobby").hidden = true;
  tela.hidden = false;
  window.scrollTo(0, 0);
  try {
    const hud = await window.rpgCarregarHudMissao();
    hud.ligar("torre", {
      titulo: () => "Torre Infinita · " + andarDe(estado.subida ? estado.subida.andar : s.andar),
      voltar: voltarAGuilda,
      guilda: voltarAGuilda,
      preferencias: window.rpgAbrirPreferencias,
    });
  } catch (erro) { /* sem HUD a tela segue: os números também estão na própria subida */ }
  estado.subida = s;
  desenharSubida();
}

function voltarAGuilda() {
  tela.hidden = true;
  tela.replaceChildren();
  document.getElementById("lobby").hidden = false;
  if (window.irParaTela) window.irParaTela("torre");
  recarregar().catch((e) => say(e.message));
}

function hudDaSubida(s, form) {
  const hud = window.rpgHudMissao;
  if (!hud || hud.modoAtivo() !== "torre") return;
  const h = heroiAtual() || {};
  // Cartão 412: os PV temporários entram no HUD, como na missão (sem eles, o golpe absorvido parecia PV travado).
  hud.atualizar({ chave: "torre:" + s.id, vida: s.heroi.pv, vidaMax: s.heroi.pvMax, vidaTemp: s.heroi.pvTemp || 0, xp: h.xp,
    xpProximoNivel: h.xpProximoNivel, nivelSeguinte: h.xpProximoNivel == null ? null : h.nivel + 1 });
  hud.pe(form, s.heroi.pe, s.heroi.peMax);
  const g = s.guardiao;
  hud.contexto(s.luta && g ? { tipo: "combate", alvo: { nome: g.nome, vida: g.vida, vidaMax: g.vidaMax, ca: g.ca,
    condicoes: g.invocador ? ["chama reforço"] : [] }, ordem: [], atual: 0, rodada: null } : null);
}

function desenharSubida() {
  const s = estado.subida;
  const cab = el("header", { class: "torre-cab" },
    // Cartão 336: na Torre infinita não há topo (topo nulo), então o título fica só com o andar.
    txt("h1", "torre-andar", s.luta ? andarDe(s.andar) + (s.topo ? " de " + s.topo : "") : andarDe(s.andarMaximo) + " vencido"),
    txt("p", "torre-sub", "Torre Infinita · " + s.turnos + (s.turnos === 1 ? " turno" : " turnos")));
  const relato = el("div", { class: "torre-relato", role: "log", "aria-label": "O que aconteceu", "aria-live": "polite" },
    ...String(s.narracao || "").split(/\n\s*\n/).filter((p) => p.trim()).map((p) => txt("p", "torre-cena", p.trim())),
    ...(s.relato || []).map((l) => txt("p", "torre-linha", l)));
  const corpo = s.luta ? luta(s) : intervalo(s);
  tela.replaceChildren(cab, relato, ...corpo);
  hudDaSubida(s, tela.querySelector(".torre-acao, .torre-pe"));
}

function luta(s) {
  const partes = [];
  if ((s.inimigos || []).length) partes.push(txt("p", "torre-nota", "Com o guardião: " + s.inimigos.map((i) => i.nome + " " + i.vida + "/" + i.vidaMax + " PV").join(", ")));
  const campo = el("textarea", { id: "torre-texto", rows: 1, maxlength: 600, placeholder: "O que você faz?" });
  const atalhos = el("div", { class: "torre-atalhos", role: "group", "aria-label": "Ações rápidas (um toque envia)" },
    botao(ATAQUE, () => enviar(ATAQUE.toLowerCase())),
    ...(s.heroi.consumiveis || []).filter((c) => c.usar).map((c) =>
      botao("Usar " + c.nome + (c.quantidade > 1 ? " (" + c.quantidade + ")" : ""), () => enviar("uso " + c.nome.toLowerCase()))));
  const form = el("form", { class: "torre-acao", onsubmit: (e) => { e.preventDefault(); enviar(campo.value); } },
    atalhos,
    el("div", { class: "acao-campo" }, el("label", { htmlFor: "torre-texto", class: "visually-hidden", textContent: "Sua ação" }), campo,
      el("button", { type: "submit", textContent: "Agir" })),
    txt("p", "torre-nota", "Fugir não vale na Torre: recuar é só entre andares."));
  campo.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } });
  partes.push(form);
  return partes;
}

// Cartão 412: "nenhum marco em risco" dizia pouco a quem já recebeu os marcos da temporada. Agora diz qual é o
// próximo que paga, ou que nenhum paga mais.
function semRisco(s) {
  const p = proximoQuePaga(s);
  if (p) return "Nenhum marco em risco ainda. O próximo que paga é o " + andarDe(p.andar) + " (" + runas(p.runas) + ").";
  return (s.marcosTemporada || []).length ? "Nenhum marco em risco: os desta temporada já foram pagos ou perdidos." : "Nenhum marco em risco ainda.";
}

function emRisco(lista) { return lista.map((m) => andarDe(m.andar) + " (" + runas(m.runas) + ")").join(", "); }

function intervalo(s) {
  const i = s.intervalo;
  const escolhas = el("ul", { class: "torre-escolhas", "aria-label": "Entre andares" });
  const g = s.guardiao;
  if (i.seguir.pode) {
    escolhas.append(escolha("Seguir para o " + andarDe(i.seguir.andar),
      (g ? "Espera: " + g.nome + " (" + g.vidaMax + " PV, Def " + g.ca + "). " : "") +
      (i.seguir.emRisco.length ? "Se cair lá, perde " + emRisco(i.seguir.emRisco) + "." : semRisco(s)),
      () => agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/seguir", { personagemId }))), "botao-selo"));
  }
  const d = i.descansar;
  escolhas.append(escolha(d.feito ? "Descansou neste intervalo" : "Descansar",
    d.feito ? "O descanso vale uma vez por intervalo." : ganhoTexto(d.ganho),
    d.pode ? () => agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/descansar", { personagemId }))) : null));
  const guarda = i.recuar.guarda;
  escolhas.append(escolha("Recuar e guardar",
    (guarda.length ? "Guarda 100% dos marcos: " + emRisco(guarda) + ". " : "") + "O " + andarDe(i.recuar.recorde) + " fica no seu recorde. A subida acaba aqui.",
    () => recuar(s)));
  const restam = (s.heroi.consumiveis || []).map((c) => c.nome + (c.quantidade > 1 ? " ×" + c.quantidade : ""));
  return [txt("p", "torre-nota", "PV e PE seguem como terminaram. Consumíveis: " + (restam.length ? restam.join(", ") : "nenhum") + "."),
    el("div", { class: "torre-pe" }), escolhas];
}

function ganhoTexto(g) {
  if (!g.pv && !g.pe) return "PV e PE já estão no máximo: descansar agora não recupera nada.";
  return "Recupera +" + g.pv + " PV e +" + g.pe + " PE (25% do PV máximo e 2 PE). Vale uma vez neste intervalo.";
}

function escolha(titulo, texto, fn, cls) {
  return el("li", { class: "torre-escolha" },
    fn ? botao(titulo, fn, cls || "botao-contorno") : txt("p", "torre-escolha-feita", titulo), txt("p", "torre-escolha-texto", texto));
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
}

function enviar(texto) {
  const s = estado.subida;
  texto = String(texto || "").trim();
  if (!texto || !s) return;
  agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/agir", { personagemId, texto })));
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
