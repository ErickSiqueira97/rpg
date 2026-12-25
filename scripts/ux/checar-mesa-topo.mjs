// Mesa espelho (QA do dono, 22/12 04:09: "olha a diferença das telas"): a tela da MESA em grupo tem o MESMO topo
// da tela da MISSÃO. Em 360×640, 412×892 e 1366×768, a mesma conta abre a missão solo e depois a mesa ativa, e confere:
//   - foto do herói, moedas (Diamantes e Runas) e sininho à vista na mesa, nas MESMAS posições da missão (±2 px);
//   - Início, som, Ficha e ⋯ na mesma linha do título, na mesma ordem, posição, altura e cor da missão (±2 px);
//   - "ao vivo" e a rodada na linha fina sob o título; abrir a mesa não rola a página (o topo fica à vista);
//   - Vida, PE e XP do herói do jogador logo abaixo do objetivo, com as mesmas alturas das barras da missão e os
//     valores do herói dele nesta mesa;
//   - a foto do topo é a do herói que o jogador LEVOU para a mesa (não a do herói ativo do lobby) e volta ao
//     herói ativo quando ele sai por Início;
//   - nada de caixa dentro de caixa no topo e no HUD (Regra 10); nada vaza para o lado; a linha
//     Mapa/Missão/Mochila/Técnicas/Diário e o "Marcar pronto" continuam; sem erro de JS;
//   - "Licença SRD" no FIM da página (regra do #427: no fluxo, depois do conteúdo da mesa, nunca fixa no canto) e
//     NADA por cima do "Pausar" da mesa, nem no topo da página nem rolada até o fim.
//   Esperas pela condição (fase checadores-espera): PRAZO de 45 s, e "quieto" = nenhum fetch em andamento e as peças
//   medidas paradas por 5 leituras seguidas (100 ms cada). Nada de esperar o relógio.
//   Desde a Missão 13 (HUD enxuto, checar-hud-missao.mjs), o topo com a partida em jogo é o HUD; o topo espelho daqui é
//   o que fica se o HUD não baixar. Por isso este checador barra o hud-missao.css/js e prova a reserva.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 CHARACTERS_FREE=3 CADASTRO_MAX_POR_IP=50 PORT=8765 python -m app.main
//   NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-mesa-topo.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/mesa-topo";
fs.mkdirSync(out, { recursive: true });
const TELAS = [[360, 640, "360x640"], [412, 892, "412x892"], [1366, 768, "1366x768"]];
const PNG_1PX = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64");
const PRAZO = 45000;
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
// Quieto: a condição vale, nenhum fetch da página está pendente e as peças (seletores) não mudaram de lugar em 5 leituras.
const quieto = (p, condicao, seletores) => esperar(p, ([cond, sels]) => {
  const vale = new Function("return (" + cond + ")()")();
  const foto = sels.map((s) => { const e = document.querySelector(s); if (!e) return "-"; const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(Math.round).join(","); }).join("|") + "|" + scrollY;
  const q = (window.__quieto ||= { foto: "", vezes: 0 });
  if (!vale || window.__fetches > 0 || foto !== q.foto) { q.foto = foto; q.vezes = 0; return false; }
  return ++q.vezes >= 5;
}, [condicao.toString(), seletores]).then((v) => p.evaluate(() => { window.__quieto = null; }).then(() => v));
const TOPO = ["#menu-conta > summary", "#abrir-loja", "#avisos-sino"];
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token, bruto) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: bruto ? corpo : corpo ? JSON.stringify(corpo) : undefined,
    headers: { ...(bruto ? { "content-type": "image/png" } : { "content-type": "application/json" }), ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}

// ------------------------------------------------------------------ semente
const sufixo = Date.now().toString(36);
async function conta(prefixo) {
  const usuario = prefixo + sufixo;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  return { usuario, token };
}
async function heroi(dono, nome, extra) {
  const f = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "checador do topo da mesa",
    atributos: ATRIBUTOS, racaId: "humano", corpo: "masculino", ...extra }, dono.token);
  ok(Boolean(f.id), `semente: herói ${nome} criado${f.id ? "" : " (" + (f.mensagem || "") + ")"}`);
  return f;
}
const A = await conta("espelho");
const doLobby = await heroi(A, "Lobo Ativo");        // o herói ativo do lobby (gravura da raça)
const daMesa = await heroi(A, "Taro da Mesa");       // o herói que vai para a mesa (com foto enviada)
const foto = await api(`/api/personagens/${daMesa.id}/retrato`, PNG_1PX, A.token, true);
ok(Boolean(foto && foto.ficha && foto.ficha.retrato && foto.ficha.retrato.tipo === "upload"), "semente: foto enviada para o herói da mesa");
const B = await conta("parceiro");
const daMesaB = await heroi(B, "Rin");
// Missão solo para comparar (o herói da mesa, a mesma história).
const saga = await api("/api/sagas", { personagemId: daMesa.id }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
ok(Boolean(saga.id), "semente: missão solo aberta");
const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: daMesa.id, convidados: [] }, A.token);
// Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: daMesa.id }, A.token);
const { link } = await api(`/api/grupos/${sala.id}`, null, A.token);
await api("/api/salas/entrar", { token: link }, B.token);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: daMesaB.id }, B.token);
const iniciada = await api(`/api/grupos/${sala.id}/iniciar`, {}, A.token);
ok(iniciada.estado === "ativo", `semente: mesa com 2 heróis rolando (${iniciada.estado || iniciada.mensagem})`);
const mundo = iniciada.meuMundo || {};

// ------------------------------------------------------------------ leituras (rodam na página)
function medir(secao) {
  const r = (el) => { if (!el || !el.checkVisibility()) return null; const b = el.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height, cy: b.y + b.height / 2 }; };
  const s = document.querySelector(secao);
  const ids = secao === "#jogo"
    ? { inicio: "#inicio", titulo: "#saga-titulo", som: "#voz-alternar", ficha: "#abrir-ficha-aventura", mais: ".jogo-menu > summary", hud: "#cena-estado" }
    : { inicio: "#grupo-voltar", titulo: "#grupo-titulo", som: "#grupo-voz-alternar", ficha: "#grupo-ficha", mais: ".jogo-menu > summary", hud: "#grupo-estado" };
  const q = (sel) => s.querySelector(sel);
  const cor = (el) => el ? getComputedStyle(el).borderTopColor : "";
  const medidores = [...(q(ids.hud) || document.createElement("i")).querySelectorAll(".hud-medidor")].map((m) => ({
    tipo: m.dataset.tipo, texto: m.querySelector(".hud-topo")?.textContent.replace(/\s+/g, " ").trim() || "", h: m.querySelector(".barra-pequena")?.getBoundingClientRect().height || 0 }));
  return {
    avatar: r(document.querySelector("#menu-conta > summary")), moedas: r(document.querySelector("#abrir-loja")), sino: r(document.querySelector("#avisos-sino")),
    inicio: r(q(ids.inicio)), titulo: r(q(ids.titulo)), som: r(q(ids.som)), ficha: r(q(ids.ficha)), mais: r(q(ids.mais)),
    corInicio: cor(q(ids.inicio)), corFicha: cor(q(ids.ficha)), corMais: cor(q(ids.mais)), hud: r(q(ids.hud)), medidores,
  };
}
function caixaEmCaixa(seletores) {
  // Elemento com borda visível dentro de outro com borda visível (os botões e as barras são as folhas).
  const temBorda = (el) => { const c = getComputedStyle(el); return ["Top", "Right", "Bottom", "Left"].filter((l) => parseFloat(c["border" + l + "Width"]) > 0 && c["border" + l + "Style"] !== "none").length >= 3; };
  const achados = [];
  seletores.forEach((sel) => document.querySelectorAll(sel).forEach((raiz) => raiz.querySelectorAll("*").forEach((el) => {
    if (!el.checkVisibility() || !temBorda(el)) return;
    let pai = el.parentElement;
    while (pai && pai !== raiz.parentElement) { if (temBorda(pai) && pai.checkVisibility()) { achados.push((pai.id || pai.className) + " > " + (el.id || el.className)); break; } pai = pai.parentElement; }
  })));
  return achados;
}
const perto = (a, b, tol = 2) => a && b && Math.abs(a.x - b.x) <= tol && Math.abs(a.y - b.y) <= tol && Math.abs(a.w - b.w) <= tol && Math.abs(a.h - b.h) <= tol;
const fmt = (r) => r ? `${Math.round(r.x)},${Math.round(r.y)} ${Math.round(r.w)}×${Math.round(r.h)}` : "sumiu";

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h, tag] of TELAS) {
  const celular = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.route(/\/static\/hud-missao\.(css|js)/, (r) => r.abort());
  await ctx.addInitScript(() => {
    // Conta os fetches em andamento: "quieto" só passa com a página sem nada pendente.
    window.__fetches = 0;
    const original = window.fetch;
    window.fetch = (...a) => { window.__fetches++; return original(...a).finally(() => { window.__fetches--; }); };
  });
  await ctx.addInitScript(([t, ativo]) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("hubPersonagemId", ativo); }, [A.token, doLobby.id]);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: PRAZO });
  // Lobby montado e assentado: sem isso a carga do lobby chegava depois e escondia a missão já aberta (1ª corrida
  // sobre a main: a "missão" medida era o lobby).
  ok(await quieto(p, () => typeof window.rpgGrupo === "object" && document.querySelector("#lobby")?.hidden === false
    && document.querySelector("#abrir-loja")?.checkVisibility() && document.querySelectorAll("#personagens .card-personagem").length >= 2,
    [...TOPO, "#personagens"]), `${tag}: lobby montado`);

  // Missão solo: a referência.
  await p.evaluate((id) => abrirSaga(id), saga.id);
  ok(await quieto(p, () => !document.querySelector("#jogo").hidden && document.querySelector("#lobby").hidden
    && document.querySelectorAll("#cena-estado .hud-medidor").length >= 2 && document.querySelector("#saga-titulo")?.textContent.trim(),
    [...TOPO, "#inicio", "#voz-alternar", "#abrir-ficha-aventura", "#jogo .jogo-menu > summary", "#cena-estado"]), `${tag}: missão aberta e assentada`);
  const missao = await p.evaluate(medir, "#jogo");
  await p.screenshot({ path: `${out}/missao-${tag}.png` });

  // Mesa ativa.
  await p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id);
  ok(await quieto(p, () => !document.querySelector("#grupo-mesa").hidden && document.querySelector("#jogo").hidden
    && document.querySelectorAll("#grupo-estado .hud-medidor").length >= 2 && !document.querySelector("#grupo-ficha").hidden
    && /Rodada \d/.test(document.querySelector("#grupo-meta")?.textContent || "") && document.querySelector("#grupo-pausar")?.checkVisibility(),
    [...TOPO, "#grupo-voltar", "#grupo-voz-alternar", "#grupo-ficha", "#grupo-mesa .jogo-menu > summary", "#grupo-estado", "#grupo-acao", "body > footer"]),
    `${tag}: mesa aberta e assentada (com o Pausar do anfitrião)`);
  const mesa = await p.evaluate(medir, "#grupo-mesa");
  await p.screenshot({ path: `${out}/mesa-${tag}.png` });

  ok(await p.evaluate(() => window.scrollY === 0), `${tag}: abrir a mesa não rola a página (o topo fica à vista)`);
  for (const peca of ["avatar", "moedas", "sino"]) {
    ok(perto(mesa[peca], missao[peca]), `${tag}: ${peca} na mesa na mesma posição da missão (mesa ${fmt(mesa[peca])} · missão ${fmt(missao[peca])})`);
  }
  for (const peca of ["inicio", "som", "ficha", "mais"]) {
    ok(perto(mesa[peca], missao[peca]), `${tag}: botão ${peca} na mesa igual ao da missão (mesa ${fmt(mesa[peca])} · missão ${fmt(missao[peca])})`);
  }
  const linha = ["inicio", "som", "ficha", "mais"].map((k) => mesa[k] && mesa[k].cy);
  ok(linha.every((c) => c != null && Math.abs(c - linha[0]) <= 2), `${tag}: Início, som, Ficha e ⋯ na mesma linha (${linha.map(Math.round).join(", ")})`);
  ok(mesa.inicio.x < mesa.titulo.x && mesa.titulo.x < mesa.som.x && mesa.som.x < mesa.ficha.x && mesa.ficha.x < mesa.mais.x,
    `${tag}: ordem Início · título · som · Ficha · ⋯`);
  ok(mesa.titulo.y < mesa.inicio.y + mesa.inicio.h && mesa.titulo.y + mesa.titulo.h > mesa.inicio.y, `${tag}: título na mesma linha dos botões`);
  ok(mesa.corInicio === missao.corInicio && mesa.corFicha === missao.corFicha && mesa.corMais === missao.corMais,
    `${tag}: Início, Ficha e ⋯ com a cor da missão (${mesa.corInicio} / ${missao.corInicio})`);
  const meta = await p.evaluate(() => ({ vivo: document.querySelector("#grupo-mesa .ao-vivo").checkVisibility(),
    rodada: document.querySelector("#grupo-meta").textContent, y: document.querySelector("#grupo-mesa .grupo-meta-linha").getBoundingClientRect().y,
    base: document.querySelector("#grupo-voltar").getBoundingClientRect().bottom }));
  ok(meta.vivo && /Rodada \d/.test(meta.rodada) && meta.y >= meta.base - 1, `${tag}: "ao vivo" e a rodada na linha sob o título (${meta.rodada})`);

  // HUD do herói do jogador.
  const tipos = mesa.medidores.map((m) => m.tipo).join(",");
  ok(tipos === missao.medidores.map((m) => m.tipo).join(",") && tipos === "vida,pe,xp", `${tag}: HUD com Vida, PE e XP como na missão (${tipos})`);
  const vida = mesa.medidores.find((m) => m.tipo === "vida") || {};
  ok(vida.texto.replace(/\s/g, "") === `Vida${mundo.vida}/${mundo.vidaMax}`, `${tag}: Vida do herói desta mesa (${vida.texto})`);
  ok(mesa.medidores.every((m, i) => missao.medidores[i] && Math.abs(m.h - missao.medidores[i].h) <= 1), `${tag}: barras com a altura das da missão (${mesa.medidores.map((m) => Math.round(m.h)).join("/")})`);
  const ordem = await p.evaluate(() => {
    const y = (s) => document.querySelector(s).getBoundingClientRect().y;
    return y(".grupo-objetivo") < y("#grupo-estado") && y("#grupo-estado") < y("#grupo-log");
  });
  ok(ordem, `${tag}: objetivo, depois Vida/PE/XP, depois a crônica`);
  ok(mesa.hud && mesa.hud.y < h, `${tag}: Vida/PE/XP aparecem sem rolar (y=${mesa.hud && Math.round(mesa.hud.y)})`);

  // Foto do topo: o herói da mesa (com foto), não o herói ativo do lobby.
  const fotoNoTopo = () => p.evaluate(() => [...document.querySelectorAll("#avatar-conta image, #avatar-conta img")].some((i) => (i.getAttribute("href") || i.getAttribute("src") || "").startsWith("/api/retratos/")));
  ok(await fotoNoTopo(), `${tag}: a foto do topo é a do herói que foi para a mesa`);

  // Regra 10, largura e o que é da mesa.
  const caixas = await p.evaluate(caixaEmCaixa, ["#grupo-mesa > .topo", "#grupo-estado"]);
  ok(!caixas.length, `${tag}: sem caixa dentro de caixa no topo e no HUD${caixas.length ? " (" + caixas.slice(0, 3).join(" | ") + ")" : ""}`);
  const vaza = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
  ok(vaza[0] <= vaza[1] + 1, `${tag}: nada vaza para o lado (${vaza.join(" / ")})`);
  const resto = await p.evaluate(() => {
    const vis = (s) => { const e = document.querySelector(s); return Boolean(e && e.checkVisibility()); };
    // No celular, a linha Mapa/Missão/Mochila/Técnicas/Diário; no computador (como na missão) ela vira as abas do painel.
    const rotulos = (s) => [...document.querySelectorAll(s)].filter((e) => e.checkVisibility()).map((e) => e.textContent.trim().split(/\s/)[0]);
    return { folhas: [...rotulos("#grupo-mesa .jogo-folha-botao"), ...rotulos('#grupo-mesa .coluna-painel [role="tab"]')].join(","),
      pronto: vis("#grupo-pronto") };
  });
  ok(/Missão/.test(resto.folhas) && /Mochila/.test(resto.folhas) && /Árvore/.test(resto.folhas) && /Diário/.test(resto.folhas) && (!celular || /Mapa/.test(resto.folhas)),
    `${tag}: Mapa/Missão/Mochila/Árvore/Diário continuam (${resto.folhas})`);
  ok(resto.pronto, `${tag}: o "Marcar pronto" continua`);

  // Licença SRD (regra do #427): no fluxo, no fim da página, depois do conteúdo da mesa; nunca fixa no canto.
  const lic = await p.evaluate(() => {
    const rodape = document.querySelector("body > footer");
    const link = rodape.querySelector(".credito-srd-dobra > summary");
    const r = link.getBoundingClientRect(), m = document.querySelector("#grupo-mesa").getBoundingClientRect();
    return { pos: getComputedStyle(rodape).position, visivel: link.checkVisibility(), topoDoc: r.top + scrollY, fimMesa: m.bottom + scrollY,
      altDoc: document.documentElement.scrollHeight };
  });
  ok(lic.visivel && lic.pos !== "fixed" && lic.pos !== "absolute", `${tag}: "Licença SRD" no fluxo da página, não fixa (position: ${lic.pos})`);
  ok(lic.topoDoc >= lic.fimMesa - 1 && lic.topoDoc <= lic.altDoc, `${tag}: "Licença SRD" no fim da página, depois da mesa (link y=${Math.round(lic.topoDoc)} · fim da mesa ${Math.round(lic.fimMesa)} · página ${lic.altDoc})`);

  // Nada por cima do "Pausar": no topo da página, rolada até o fim e com o Pausar no meio da tela. Em cada estado,
  // o elemento de cima nos 5 pontos do botão (centro e quatro cantos recuados) é o próprio Pausar, e a caixa da Licença
  // não cruza a dele.
  const pausar = async (estado) => p.evaluate((estado) => {
    const bt = document.querySelector("#grupo-pausar");
    if (estado === "fim") scrollTo(0, document.documentElement.scrollHeight);
    if (estado === "meio") bt.scrollIntoView({ block: "center" });
    const r = bt.getBoundingClientRect();
    const l = document.querySelector("body > footer .credito-srd-dobra > summary").getBoundingClientRect();
    const cruza = l.width > 0 && l.left < r.right && r.left < l.right && l.top < r.bottom && r.top < l.bottom;
    const pontos = [[0.5, 0.5], [0.12, 0.2], [0.88, 0.2], [0.12, 0.8], [0.88, 0.8]].map(([fx, fy]) => [r.left + r.width * fx, r.top + r.height * fy])
      .filter(([x, y]) => x >= 0 && y >= 0 && x < innerWidth && y < innerHeight);
    const cobre = pontos.map(([x, y]) => document.elementFromPoint(x, y)).filter((e) => e && e !== bt && !bt.contains(e))
      .map((e) => e.id || e.tagName.toLowerCase() + "." + [...e.classList].join("."));
    const meioLic = document.elementFromPoint(l.left + l.width / 2, l.top + l.height / 2);
    const licVista = l.top >= 0 && l.bottom <= innerHeight && Boolean(meioLic && meioLic.closest("body > footer"));
    return { visivel: bt.checkVisibility(), pontos: pontos.length, cobre: [...new Set(cobre)], cruza, scroll: scrollY, licTopo: l.top, licVista,
      licCobre: meioLic ? meioLic.id || meioLic.tagName.toLowerCase() : "-" };
  }, estado);
  const estados = {};
  for (const estado of ["topo", "fim", "meio"]) {
    estados[estado] = await pausar(estado);
    if (estado !== "topo") await quieto(p, () => true, ["#grupo-pausar", "body > footer"]);
    if (estado !== "topo") estados[estado] = await pausar("ler");
  }
  ok(Object.values(estados).every((e) => e.visivel) && estados.meio.pontos === 5, `${tag}: o "Pausar" do anfitrião à mostra (pontos lidos: topo ${estados.topo.pontos}, fim ${estados.fim.pontos}, meio ${estados.meio.pontos})`);
  const rolou = estados.fim.scroll - estados.topo.scroll;
  ok(rolou <= 0 || Math.abs((estados.topo.licTopo - estados.fim.licTopo) - rolou) <= 1,
    `${tag}: "Licença SRD" rola junto com a página, não fica presa no canto (rolou ${Math.round(rolou)} px, o link subiu ${Math.round(estados.topo.licTopo - estados.fim.licTopo)} px)`);
  ok(estados.fim.licVista, `${tag}: no fim da página a "Licença SRD" fica à vista, acima da barra de ação e sem nada por cima (${estados.fim.licCobre})`);
  for (const [estado, e] of Object.entries(estados)) {
    ok(!e.cobre.length && !e.cruza, `${tag}: nada por cima do "Pausar" (${estado}, scroll ${Math.round(e.scroll)}${e.cobre.length ? "; cobrem: " + e.cobre.join(", ") : ""}${e.cruza ? "; a Licença cruza o botão" : ""})`);
  }
  await p.evaluate(() => scrollTo(0, 0));
  await quieto(p, () => scrollY === 0, ["#grupo-mesa .jogo-menu > summary"]);

  // ⋯ da mesa: o mesmo "Silenciar os sons" da missão.
  await p.click("#grupo-mesa .jogo-menu > summary");
  ok(await esperar(p, () => document.querySelector("#grupo-som-alternar").checkVisibility() && /sons/.test(document.querySelector("#grupo-som-alternar").textContent)),
    `${tag}: o ⋯ da mesa abre com o botão de som`);
  await p.click("#grupo-mesa .jogo-menu > summary");

  // Saindo por Início, a foto volta ao herói ativo do lobby (gravura da raça, sem foto).
  await p.click("#grupo-voltar");
  await quieto(p, () => document.querySelector("#grupo-mesa").hidden && document.querySelector("#lobby")?.hidden === false
    && document.querySelector("#avatar-conta")?.classList.contains("com-retrato")
    && ![...document.querySelectorAll("#avatar-conta image, #avatar-conta img")].some((i) => (i.getAttribute("href") || i.getAttribute("src") || "").startsWith("/api/retratos/")),
    [...TOPO, "#avatar-conta"]);
  ok(!(await fotoNoTopo()) && await p.evaluate(() => document.querySelector("#avatar-conta").classList.contains("com-retrato")),
    `${tag}: ao sair da mesa, o topo volta ao herói ativo do lobby`);
  // Cartão 160: a outra sala usa o mesmo cenário, mas tem uma ação própria no servidor.
  const abrirSala = (id) => p.evaluate((chave) => window.rpgGrupo.abrir(chave), id);
  await abrirSala(sala.id);
  const campo = p.locator("#grupo-texto");
  await campo.fill("Procuro pistas no cais");
  await abrirSala(sala.id);
  ok(await campo.inputValue() === "Procuro pistas no cais", `${tag}: reabrir a mesma mesa preserva o rascunho`);
  const outra = { ...iniciada, id: "outra-mesa", minhaAcao: { ...iniciada.minhaAcao, texto: "Examino a torre" } };
  await p.route("**/api/grupos/outra-mesa", (rota) => rota.fulfill({ json: outra }));
  await abrirSala(outra.id);
  ok(await campo.inputValue() === outra.minhaAcao.texto && !await campo.getAttribute("data-sujo"),
    `${tag}: outra mesa mostra sua própria ação sem o rascunho anterior`);
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
