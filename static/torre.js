// Torre Infinita (PR 11): a tela da subida (solo e mesa) e o painel público (quadros Solo e Grupo).
// O servidor é o juiz: a tela só mostra o que /api/torre devolve e manda as escolhas reais do motor
// (agir, seguir, descansar ou votar, recuar). Nada aqui calcula PV, marco ou recorde.
const ESTILO = "/static/torre.css?v=1";
const ATAQUE = "Ataco o guardião";

let raiz = null;
let estado = null;
let vista = "subida";
let personagemId = null;
let painelPedido = { quadro: "solo", periodo: "temporada" };
let ultimoFim = null;
let espera = null;
let ocupado = false;

function el(tag, props, ...filhos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") n.className = v;
    else if (k === "dataset") Object.assign(n.dataset, v);
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k in n && typeof v !== "string") n[k] = v;
    else if (k === "textContent" || k === "hidden" || k === "disabled" || k === "type" || k === "value") n[k] = v;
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
  if (document.querySelector('link[data-torre]')) return Promise.resolve();
  return new Promise((ok) => {
    const l = el("link", { rel: "stylesheet", href: ESTILO, "data-torre": "1" });
    l.addEventListener("load", ok);
    l.addEventListener("error", ok);
    document.head.append(l);
  });
}

async function chamar(caminho, corpo) {
  return api(caminho, corpo === undefined ? {} : { method: "POST", body: JSON.stringify(corpo) });
}

async function recarregar() {
  const q = personagemId ? "?personagem=" + encodeURIComponent(personagemId) : "";
  estado = await chamar("/api/torre" + q);
  personagemId = estado.personagemId;
  desenhar();
}

export async function montar(painel, opcoes) {
  raiz = painel;
  if (opcoes && opcoes.vista) vista = opcoes.vista;
  await carregarEstilo();
  try {
    await recarregar();
  } catch (erro) {
    raiz.replaceChildren(txt("h2", "visually-hidden", "Torre Infinita"), txt("p", "torre-aviso", erro.message));
  }
}

// ------------------------------------------------------------------ moldura
function desenhar() {
  clearTimeout(espera);
  const temporada = estado.temporada ? estado.temporada.nome || estado.temporada.id : "A liga ainda não começou";
  const cab = el("header", { class: "torre-cabeca" },
    el("div", { class: "torre-cabeca-texto" },
      txt("h2", "torre-titulo", "Torre Infinita"),
      txt("p", "torre-sub", temporada + " · " + estado.catalogo.andares + " andares · marco a cada " + estado.catalogo.intervaloMarco)),
    el("div", { class: "torre-modos", role: "tablist", "aria-label": "Torre" },
      ...[["subida", "Subida"], ["painel", "Painel"]].map(([id, rotulo]) => el("button", {
        type: "button", role: "tab", id: "torre-modo-" + id, "aria-selected": String(vista === id),
        textContent: rotulo, onclick: () => { vista = id; desenhar(); } }))));
  const corpo = el("div", { class: "torre-corpo", id: "torre-corpo" });
  raiz.replaceChildren(cab, corpo);
  if (vista === "painel") desenharPainel(corpo).catch((e) => corpo.replaceChildren(txt("p", "torre-aviso", e.message)));
  else desenharSubida(corpo);
}

function escolherHeroi() {
  const herois = estado.herois || [];
  if (herois.length < 2) return null;
  return el("div", { class: "torre-herois", role: "radiogroup", "aria-label": "Herói na Torre" },
    ...herois.map((h) => el("button", {
      type: "button", role: "radio", "aria-checked": String(h.id === personagemId), class: "torre-heroi-chip",
      onclick: () => { personagemId = h.id; ultimoFim = null; recarregar().catch((e) => say(e.message)); } },
    txt("span", "torre-heroi-nome", h.nome),
    txt("span", "torre-heroi-meta", "nv " + h.nivel + (h.subidaId ? " · " + andarDe(h.andar) : "")))));
}

function escada(atual, maximo) {
  const marcos = new Map((estado.catalogo.marcos || []).map((m) => [m.andar, m]));
  const lista = el("ol", { class: "torre-escada", "aria-label": "A escada: " + estado.catalogo.andares + " andares" });
  for (let n = 1; n <= estado.catalogo.andares; n++) {
    const m = marcos.get(n);
    const li = el("li", { class: "torre-degrau", dataset: {
      marco: m ? "1" : "", vencido: maximo && n <= maximo ? "1" : "", atual: atual === n ? "1" : "" },
    title: m ? andarDe(n) + ": " + runas(m.runas) + (m.extra ? " · " + m.extra : "") : andarDe(n) },
    txt("span", "torre-degrau-n", String(n)));
    if (atual === n) li.setAttribute("aria-current", "step");
    lista.append(li);
  }
  return lista;
}

function barra(rotulo, valor, maximo, tipo) {
  const pct = maximo > 0 ? Math.max(0, Math.min(100, Math.round((100 * valor) / maximo))) : 0;
  const cheio = el("span");
  cheio.style.width = pct + "%"; // CSSOM: o atributo style é barrado pela CSP da casa
  return el("div", { class: "torre-barra", dataset: { tipo } },
    txt("span", "torre-barra-rotulo", rotulo + " " + valor + "/" + maximo),
    el("span", { class: "torre-barra-trilho", role: "meter", "aria-valuemin": "0", "aria-valuemax": String(maximo),
      "aria-valuenow": String(valor), "aria-label": rotulo }, cheio));
}

// ------------------------------------------------------------------ a subida
function desenharSubida(corpo) {
  const s = estado.subida;
  corpo.append(...[escolherHeroi()].filter(Boolean));
  if (ultimoFim) corpo.append(fim(ultimoFim));
  if (!s) { corpo.append(entrada()); return; }
  corpo.append(escada(s.andar, s.andarMaximo));
  if (s.luta) corpo.append(...luta(s));
  else if (s.intervalo) corpo.append(...intervalo(s));
  if (s.modalidade === "grupo") agendar();
}

function regras() {
  const marcos = (estado.catalogo.marcos || []).map((m) => andarDe(m.andar) + ": " + runas(m.runas) + (m.extra ? " e " + m.extra.replace(/^Título /, "o título ").replace(/^Troféu/, "o troféu") : ""));
  return el("section", { class: "torre-regras", "aria-labelledby": "torre-regras-titulo" },
    txt("h3", "torre-secao", "Como a Torre funciona"),
    el("ul", { class: "torre-lista" },
      txt("li", "", "PV e PE não voltam entre andares: cura só com as poções que você leva e técnicas que gastam PE."),
      txt("li", "", "Entre andares: seguir, descansar (+25% do PV máximo e +2 PE, uma vez por intervalo) ou recuar."),
      txt("li", "", "Recuar guarda 100% dos marcos. Cair (0 PV) tira você da subida com 1 PV e leva metade dos marcos em risco."),
      txt("li", "", "Marcos pagam uma vez por temporada, somando solo e mesa: " + marcos.join(" · ") + ".")));
}

function entrada() {
  const h = (estado.herois || []).find((x) => x.id === personagemId);
  const sec = el("section", { class: "torre-entrada", "aria-label": "Entrar na Torre" });
  sec.append(escada(0, 0));
  if (!h) {
    sec.append(txt("p", "torre-aviso", "Crie um herói para subir a Torre."));
    return sec;
  }
  const ultima = estado.ultima;
  if (ultima && !ultimoFim) sec.append(txt("p", "torre-ultima", "Última subida de " + h.nome + ": " + resumoFim(ultima)));
  sec.append(regras());
  if ((estado.direitos || []).length) sec.append(direitos());
  const acoes = el("div", { class: "torre-acoes" });
  if (h.motivo) acoes.append(txt("p", "torre-aviso", h.motivo));
  else if (!estado.temporada) acoes.append(txt("p", "torre-aviso", "A Torre abre junto com a temporada da liga."));
  else {
    acoes.append(botao("Subir sozinho", () => agirTela(async () => {
      const d = await chamar("/api/torre/subir", { personagemId: h.id });
      estado = d; personagemId = d.personagemId; ultimoFim = null; desenhar();
    }), "botao-selo"));
    if (estado.mesa) acoes.append(botao("Voltar à mesa da Torre", () => window.rpgGrupo && rpgGrupo.abrir(estado.mesa.id)));
    else acoes.append(botao("Subir com a mesa", () => agirTela(async () => {
      const mesa = await chamar("/api/grupos", { historiaId: "torre-infinita", personagemId: h.id, convidados: [] });
      if (window.rpgGrupo) await rpgGrupo.abrir(mesa.id);
    })));
    acoes.append(txt("p", "torre-nota", "A mesa vai de 2 a 8 heróis; o guardião cresce com o número de jogadores."));
  }
  sec.append(acoes);
  return sec;
}

function direitos() {
  return el("section", { class: "torre-direitos", "aria-label": "Seus direitos na Torre" },
    txt("h3", "torre-secao", "Seus direitos"),
    el("ul", { class: "torre-lista" }, ...estado.direitos.filter((d) => d.titulo || d.trofeu).map((d) =>
      txt("li", "", (d.titulo ? "Título «" + d.titulo + "»" : "Troféu do " + andarDe(d.marco)) + " · " + d.temporada))));
}

function guardiao(s) {
  const g = s.guardiao;
  if (!g) return null;
  return el("section", { class: "torre-guardiao", "aria-label": "Guardião" },
    txt("p", "torre-andar", (g.proximo ? "Próximo: " : "") + andarDe(g.andar) + " de " + s.topo),
    txt("h3", "torre-guardiao-nome", g.nome),
    barra("PV", g.vida, g.vidaMax, "inimigo"),
    txt("p", "torre-nota", "CA " + g.ca + (g.invocador ? " · chama reforço" : "") +
      ((s.inimigos || []).length ? " · com " + s.inimigos.map((i) => i.nome + " " + i.vida + "/" + i.vidaMax).join(", ") : "")));
}

function herois(s) {
  return el("ul", { class: "torre-time", "aria-label": s.modalidade === "grupo" ? "A mesa" : "Seu herói" },
    ...s.herois.map((h) => el("li", { class: "torre-heroi", dataset: { voce: h.voce ? "1" : "", estado: h.estado } },
      el("p", { class: "torre-heroi-linha" }, txt("strong", "", h.nome), txt("span", "torre-heroi-meta",
        [h.classe, "nv " + h.nivel, situacao(s, h)].filter(Boolean).join(" · "))),
      barra("PV", h.pv, h.pvMax, "pv"), barra("PE", h.pe, h.peMax, "pe"),
      h.voce && !s.luta ? txt("p", "torre-nota", "Consumíveis que restam: " + ((h.consumiveis || []).length
        ? h.consumiveis.map((c) => c.nome + (c.quantidade > 1 ? " ×" + c.quantidade : "")).join(", ") : "nenhum")) : null)));
}

function situacao(s, h) {
  if (h.estado === "caido" || h.caido) return "caiu";
  if (h.estado === "recuou") return "recuou";
  if (h.estado !== "ativo") return h.estado;
  if (s.modalidade === "grupo" && s.luta) return h.pronto ? "ação enviada" : "decidindo";
  return "";
}

function meu(s) { return s.herois.find((h) => h.voce) || s.herois[0]; }

function relato(s) {
  if (!(s.relato || []).length) return null;
  return el("section", { class: "torre-relato", "aria-label": "O que aconteceu", "aria-live": "polite" },
    el("ul", { class: "torre-lista" }, ...s.relato.map((l) => txt("li", "", l))));
}

function luta(s) {
  const eu = meu(s);
  const partes = [guardiao(s), herois(s), relato(s)];
  const grupoEsperando = s.modalidade === "grupo" && eu.pronto;
  const form = el("form", { class: "torre-acao", onsubmit: (e) => { e.preventDefault(); enviar(campo.value); } });
  const campo = el("textarea", { id: "torre-texto", rows: 2, maxlength: 600, placeholder: "Ex.: uso a técnica no guardião",
    disabled: grupoEsperando });
  const itens = (eu.consumiveis || []).length ? el("ul", { class: "torre-itens", "aria-label": "Consumíveis que restam" },
    ...eu.consumiveis.map((c) => el("li", { class: "torre-item" }, txt("span", "", c.nome + (c.quantidade > 1 ? " ×" + c.quantidade : "")),
      c.usar ? botao("Usar", () => enviar("uso " + c.nome.toLowerCase()), "botao-contorno torre-usar") : null)))
    : txt("p", "torre-nota", "Sem consumíveis: o que você não trouxe não entra na Torre.");
  form.append(txt("h3", "torre-secao", "Sua vez"), itens,
    el("label", { htmlFor: "torre-texto", textContent: "O que " + eu.nome + " faz?" }), campo,
    el("div", { class: "torre-botoes" },
      botao(ATAQUE, () => enviar(ATAQUE.toLowerCase())), el("button", { type: "submit", class: "botao-selo", textContent: "Agir",
        disabled: grupoEsperando })));
  if (grupoEsperando) {
    const nomes = s.herois.filter((h) => (s.rodada ? s.rodada.faltam : []).includes(h.id)).map((h) => h.nome);
    form.append(txt("p", "torre-nota", "Ação enviada. A rodada fecha quando todos mandarem" + (nomes.length ? " (falta: " + nomes.join(", ") + ")." : ".")));
    for (const b of form.querySelectorAll("button")) b.disabled = true;
  }
  form.append(txt("p", "torre-nota", "Fugir não vale na Torre: recuar é só entre andares."));
  partes.push(form);
  return partes.filter(Boolean);
}

function emRisco(lista) {
  return lista.map((m) => andarDe(m.andar) + " (" + runas(m.runas) + ")").join(", ");
}

function intervalo(s) {
  const i = s.intervalo;
  const eu = meu(s);
  const venceu = s.andarMaximo;
  const partes = [txt("p", "torre-andar", andarDe(venceu) + " vencido. Seus PV e PE seguem como terminaram."), herois(s), relato(s), guardiao(s)];
  const escolhas = el("ul", { class: "torre-escolhas", "aria-label": "O que fazer agora" });
  const perde = i.seguir.emRisco.length ? "Se cair lá, perde " + emRisco(i.seguir.emRisco) + "." : "Nenhum marco em risco ainda.";
  if (i.seguir.pode) escolhas.append(escolha("Seguir para o " + andarDe(i.seguir.andar),
    "Guarda: nada ainda, os marcos seguem em risco até você sair. " + perde, () => seguir(s), "botao-selo"));
  else if (i.votacao && i.votacao.aberta) escolhas.append(escolha("Seguir para o " + andarDe(i.seguir.andar),
    "O próximo andar abre quando a votação fechar (todos os de pé votam). " + perde, null));
  if (i.descansar) {
    escolhas.append(escolha(i.descansar.feito ? "Descansou neste intervalo" : "Descansar",
      i.descansar.feito ? "O descanso vale uma vez por intervalo." :
        ganhoTexto(i.descansar.ganho) + " Não perde nada; vale uma vez neste intervalo.",
      i.descansar.pode ? () => agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/descansar", { personagemId: eu.id }))) : null));
  }
  if (i.votacao) escolhas.append(votacao(s, i.votacao, eu));
  escolhas.append(escolha("Recuar e guardar",
    "Guarda 100%: " + (i.recuar.guarda.length ? emRisco(i.recuar.guarda) + " · " + runas(i.recuar.guarda.reduce((a, m) => a + m.runas, 0)) : "nenhum marco ainda") +
    ", e o recorde do " + andarDe(i.recuar.recorde) + ". Perde: a subida acaba aqui.", () => recuar(s)));
  partes.push(txt("h3", "torre-secao", "Entre andares"), escolhas);
  return partes.filter(Boolean);
}

function ganhoTexto(g) {
  if (!g.pv && !g.pe) return "PV e PE já estão no máximo: descansar agora não recupera nada.";
  return "Recupera +" + g.pv + " PV e +" + g.pe + " PE agora (25% do PV máximo e 2 PE, até o máximo).";
}

function escolha(titulo, texto, fn, cls) {
  return el("li", { class: "torre-escolha" },
    fn ? botao(titulo, fn, cls || "botao-contorno") : txt("p", "torre-escolha-feita", titulo), txt("p", "torre-escolha-texto", texto));
}

function votacao(s, v, eu) {
  const li = el("li", { class: "torre-escolha torre-votacao" });
  const placar = "Votos: " + v.votos.descansar + " descansar · " + v.votos.seguir + " seguir" + (v.faltam.length ? " · falta: " + v.faltam.join(", ") : "");
  const ganho = "Descansar: " + ganhoTexto(v.ganho) + " Cada um recebe o dele. " + v.regra[0].toUpperCase() + v.regra.slice(1) + ".";
  if (v.resultado) li.append(txt("p", "torre-escolha-feita", v.resultado === "descansar" ? "A mesa descansou" : "A mesa votou seguir"), txt("p", "torre-escolha-texto", placar));
  else if (v.pode) li.append(el("div", { class: "torre-botoes" },
    botao("Votar descansar", () => votar(s, eu, true)), botao("Votar seguir", () => votar(s, eu, false))),
  txt("p", "torre-escolha-texto", ganho + " " + placar));
  else li.append(txt("p", "torre-escolha-feita", v.meuVoto ? "Você votou " + v.meuVoto : "Votação do descanso"), txt("p", "torre-escolha-texto", placar));
  return li;
}

// ------------------------------------------------------------------ ações
async function agirTela(fn) {
  if (ocupado) return;
  ocupado = true;
  raiz.setAttribute("aria-busy", "true");
  try { await fn(); } catch (erro) { say(erro.message); } finally { ocupado = false; raiz.removeAttribute("aria-busy"); }
}

function aplicar(d) {
  if (d.fim) ultimoFim = d.fim;
  if (d.subida !== undefined && estado) estado.subida = d.subida;
  if (d.fim || !d.subida) return recarregar();
  desenhar();
  return null;
}

function enviar(texto) {
  const s = estado.subida;
  texto = String(texto || "").trim();
  if (!texto || !s) return;
  agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/agir", { personagemId: meu(s).id, texto })));
}

function seguir(s) {
  agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/seguir", { personagemId: meu(s).id })));
}

function votar(s, eu, descansar) {
  agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/votar", { personagemId: eu.id, descansar })));
}

async function recuar(s) {
  const ok = window.rpgConfirmar ? await rpgConfirmar({ titulo: "Recuar da Torre?", texto: "A subida acaba aqui e você guarda 100% dos marcos.",
    confirmar: "Recuar e guardar", cancelar: "Continuar na Torre" }) : true;
  if (ok) agirTela(async () => aplicar(await chamar("/api/torre/subidas/" + s.id + "/recuar", { personagemId: meu(s).id })));
}

function agendar() {
  clearTimeout(espera);
  espera = setTimeout(async () => {
    if (!raiz || raiz.hidden || document.hidden || vista !== "subida" || ocupado) return agendar();
    const antes = JSON.stringify(estado.subida);
    try {
      const d = await chamar("/api/torre?personagem=" + encodeURIComponent(personagemId));
      if (JSON.stringify(d.subida) !== antes && !ocupado && !document.activeElement?.matches?.("#torre-texto")) { estado = d; desenhar(); return; }
    } catch (erro) { /* tenta de novo */ }
    agendar();
  }, 3000);
}

// ------------------------------------------------------------------ fim da subida
const MOTIVO = { recuo: "recuou", queda: "caiu", conclusao: "venceu a Torre", abandono: "abandonou" };

function resumoFim(f) {
  const partes = [(MOTIVO[f.motivo] || f.motivo) + (f.recorde ? " com recorde no " + andarDe(f.recorde.andar) : "")];
  if (f.marcos && f.marcos.liquidado && f.marcos.liquidado.length) partes.push("guardou " + f.marcos.liquidado.map(andarDe).join(", ") + " (" + runas(f.runas) + ")");
  if (f.marcos && f.marcos.perdido && f.marcos.perdido.length) partes.push("perdeu " + f.marcos.perdido.map(andarDe).join(", "));
  if (f.estado === "caido") partes.push("saiu com 1 PV");
  return partes.join(" · ") + ".";
}

function fim(f) {
  const titulo = f.motivo === "queda" ? "Você caiu" : f.motivo === "conclusao" ? "A Torre foi vencida" : "Você recuou";
  return el("section", { class: "torre-fim", role: "status", "aria-label": "Fim da subida" },
    txt("h3", "torre-secao", titulo), txt("p", "", "Você " + resumoFim(f)),
    el("div", { class: "torre-botoes" }, botao("Ver o painel", () => { vista = "painel"; ultimoFim = null; desenhar(); }),
      botao("Fechar", () => { ultimoFim = null; desenhar(); })));
}

// ------------------------------------------------------------------ painel público
async function desenharPainel(corpo) {
  const filtros = el("div", { class: "torre-filtros" },
    grupoBotoes("Quadro", [["solo", "Solo"], ["grupo", "Grupo"]], "quadro"),
    grupoBotoes("Período", [["temporada", "Temporada"], ["historico", "Histórico"]], "periodo"));
  const lista = el("div", { class: "torre-quadro-casca", "aria-live": "polite" }, txt("p", "torre-nota", "Carregando o quadro…"));
  corpo.append(filtros, lista);
  const q = painelPedido;
  const d = await chamar("/api/torre/painel?quadro=" + q.quadro + "&periodo=" + q.periodo + (personagemId ? "&personagem=" + encodeURIComponent(personagemId) : ""));
  const titulo = (q.quadro === "solo" ? "Quadro Solo" : "Quadro Grupo") + " · " + (q.periodo === "historico" ? "todos os tempos" : (d.temporadaNome || "temporada"));
  const cab = el("p", { class: "torre-quadro-cab" }, txt("strong", "", titulo), txt("span", "", d.total + (d.total === 1 ? " registro" : " registros")));
  if (!d.linhas.length) {
    lista.replaceChildren(cab, txt("p", "torre-vazio", q.quadro === "solo" ? "Ninguém subiu sozinho neste período ainda." : "Nenhuma mesa subiu neste período ainda."),
      botao("Subir agora", () => { vista = "subida"; desenhar(); }, "botao-selo"));
    return;
  }
  const ol = el("ol", { class: "torre-quadro", "aria-label": titulo }, ...d.linhas.map((l) => linhaQuadro(l, q.quadro)));
  lista.replaceChildren(cab, ol);
  if (d.euForaDoTopo && d.eu) lista.append(el("ol", { class: "torre-quadro torre-quadro-eu", "aria-label": "Sua posição" }, linhaQuadro(d.eu, q.quadro)));
}

function grupoBotoes(rotulo, opcoes, chave) {
  return el("div", { class: "torre-segmento", role: "group", "aria-label": rotulo },
    ...opcoes.map(([id, texto]) => el("button", { type: "button", "aria-pressed": String(painelPedido[chave] === id), textContent: texto,
      onclick: () => { painelPedido = { ...painelPedido, [chave]: id }; desenhar(); } })));
}

function dataCurta(s) {
  try { return new Date(s * 1000).toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" }); } catch (e) { return ""; }
}

function linhaQuadro(l, quadro) {
  const marcos = (l.nosMarcos || []).map((m) => andarDe(m.andar) + ": " + ({ descansou: "descansou", seguiu: "seguiu", nao_descansou: "não descansou", sem_votacao: "sem votação" }[m.descanso] || m.descanso));
  const quem = quadro === "solo"
    ? el("div", { class: "torre-quem" }, txt("strong", "", l.heroi ? l.heroi.nome : "?"),
      txt("span", "torre-heroi-meta", l.heroi ? [l.heroi.classe, l.heroi.via, "nv " + l.heroi.nivel, l.heroi.faixa ? "rank " + l.heroi.faixa : ""].filter(Boolean).join(" · ") : ""))
    : el("div", { class: "torre-quem" }, txt("strong", "", "Mesa de " + l.tamanho),
      txt("span", "torre-heroi-meta", (l.elenco || []).map((h) => h.nome + " (" + h.classe + ")").join(", ")));
  return el("li", { class: "torre-linha", dataset: { minha: l.minha ? "1" : "" } },
    txt("span", "torre-pos", String(l.posicao)), quem,
    el("div", { class: "torre-marca" }, txt("strong", "torre-marca-andar", andarDe(l.andar)),
      txt("span", "torre-heroi-meta", l.turnos + (l.turnos === 1 ? " turno · " : " turnos · ") + dataCurta(l.data) + (painelPedido.periodo === "historico" && l.temporada ? " · " + l.temporada.replace("temporada-", "T") : ""))),
    marcos.length ? txt("p", "torre-linha-marcos", "Nos marcos: " + marcos.join(" · ")) : null);
}
