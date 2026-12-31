// HUD enxuto da missão (Missão 13 do Astra, item 15 do Samuel; docs/fases/fase-hud-missao.md).
// Em 360×640, 412×892 (celular) e 1366×768 (computador), na missão solo e na mesa em grupo em jogo, prova os
// critérios HUD-01..25: o topo da missão é SÓ PV e XP (voltar e ⋯ nas pontas), nas alturas 56/64/68 px; PV com
// coração, #8C1C22 e o crítico além da cor; XP com estrela, #CFA94A e mais fino; "−17 PV" / "+12 PV" no resultado
// confirmado; faixa contextual de combate e de diálogo; PE junto da ação; menu ⋯ (Aventura, Mesa só na mesa, Sistema,
// Abandonar separado e com confirmação) em painel inferior no celular e lateral no computador; aviso do último turno
// uma vez; "Seus turnos acabaram" sem abandonar; espelho único na mesa; saldo do #424 fora da missão e a Licença SRD
// fora da missão (#427); toque ≥ 44 px, nada vazando para o lado, contraste ≥ 4,5:1 e nada de violeta.
//
// O resultado confirmado (dano, cura, XP, combate, diálogo) entra pelo MESMO caminho do evento "done" do servidor
// (atualizarCena/hudSolo com o mundo novo), sem narrador de verdade: o modo falso não garante um golpe por turno.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=50 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-hud-missao.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";

const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/hud-missao";
const PRAZO = 45000;
const VISTAS = [
  { tag: "360x640", w: 360, h: 640, celular: true, altura: 56, menuMax: 0.85 },
  { tag: "412x892", w: 412, h: 892, celular: true, altura: 64, menuMax: 0.75 },
  { tag: "768x1024", w: 768, h: 1024, celular: false, altura: 68, menuMax: 1 },
  { tag: "1024x768", w: 1024, h: 768, celular: false, altura: 68, menuMax: 1 },
  { tag: "1366x768", w: 1366, h: 768, celular: false, altura: 68, menuMax: 1 },
];
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const ATRIB = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
async function conta(prefixo, nome) {
  const { token } = await api("/api/cadastro", { usuario: prefixo + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), senha: "senha-de-teste-123", termo: true });
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol", atributos: ATRIB }, token);
  return { token, ficha };
}

// ------------------------------------------------------------------ medidas (rodam na página)
function medirTopo() {
  const vis = (el) => !!el && el.checkVisibility() && el.getBoundingClientRect().width > 0 && el.getBoundingClientRect().height > 0;
  const hud = document.querySelector("#hud-missao");
  const r = hud ? hud.getBoundingClientRect() : null;
  const conteudo = hud && hud.querySelector(".hud-missao-conteudo").getBoundingClientRect();
  const voltar = hud && hud.querySelector(".hud-missao-voltar").getBoundingClientRect();
  const mais = hud && hud.querySelector(".hud-missao-mais");
  const maisR = mais && mais.getBoundingClientRect();
  const fora = ["#abrir-loja", "#hud-turnos", "#avisos", "#menu-conta", "#hud-heroi", "#meta-jogo", "#inicio", "#grupo-voltar", "#abrir-ficha-aventura", "#grupo-ficha", "#grupo-meta", "#grupo-mesa .jogo-menu", "#grupo-estado"]
    .filter((s) => vis(document.querySelector(s)));
  const cs = (el, p) => getComputedStyle(el)[p];
  const pv = hud && hud.querySelector(".hud-linha-pv");
  const xp = hud && hud.querySelector(".hud-linha-xp");
  return {
    visivel: vis(hud), altura: r && Math.round(r.height), topo: r && Math.round(r.top), largura: r && r.width,
    conteudoLargura: conteudo && Math.round(conteudo.width), conteudoCentro: conteudo && Math.round(conteudo.left + conteudo.width / 2),
    voltar: voltar && { w: voltar.width, h: voltar.height, l: voltar.left, nome: hud.querySelector(".hud-missao-voltar").getAttribute("aria-label") },
    mais: maisR && { w: maisR.width, h: maisR.height, r: maisR.right, popup: mais.getAttribute("aria-haspopup"), expandido: mais.getAttribute("aria-expanded") },
    fora,
    dentro: hud ? [...hud.querySelectorAll("*")].filter((e) => vis(e) && e.matches(".moeda-saldo, .contador, .hud-chip, .avatar, [class*=selo], img")).length : -1,
    textosDoHud: hud ? hud.querySelector(".hud-missao-conteudo").textContent.replace(/\s+/g, " ").trim() : "",
    pv: pv && { sigla: vis(pv.querySelector(".hud-sigla")) && pv.querySelector(".hud-sigla").textContent, coracao: vis(pv.querySelector(".hud-coracao")),
      cheio: cs(pv.querySelector(".hud-cheio"), "backgroundColor"), num: pv.querySelector(".hud-num").textContent,
      numDireita: pv.querySelector(".hud-num").getBoundingClientRect().left > pv.querySelector(".hud-trilho").getBoundingClientRect().right - 1,
      trilho: pv.querySelector(".hud-trilho").getBoundingClientRect().height },
    xp: xp && { sigla: vis(xp.querySelector(".hud-sigla")) && xp.querySelector(".hud-sigla").textContent, estrela: vis(xp.querySelector(".hud-estrela")),
      cheio: cs(xp.querySelector(".hud-cheio"), "backgroundColor"), num: xp.querySelector(".hud-num").textContent, trilho: xp.querySelector(".hud-trilho").getBoundingClientRect().height },
    licenca: vis(document.querySelector("body > footer")),
    vaza: document.documentElement.scrollWidth - innerWidth,
    hudVaza: hud ? hud.scrollWidth - hud.clientWidth : 0,
  };
}

// Contraste (WCAG) e violeta: cores calculadas de cada texto à vista dentro dos seletores dados.
function medirCores(seletores) {
  const parse = (c) => {
    const m = c.match(/rgba?\(([^)]+)\)/);
    if (m) { const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p[3] == null ? 1 : p[3] }; }
    const s = c.match(/color\(srgb ([^)]+)\)/);
    if (s) { const p = s[1].split(/[ /]+/).filter(Boolean).map(Number); return { r: p[0] * 255, g: p[1] * 255, b: p[2] * 255, a: p[3] == null ? 1 : p[3] }; }
    return null;
  };
  const lum = ({ r, g, b }) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const mistura = (top, base) => ({ r: top.r * top.a + base.r * (1 - top.a), g: top.g * top.a + base.g * (1 - top.a), b: top.b * top.a + base.b * (1 - top.a), a: 1 });
  const fundo = (el) => {
    const pilha = [];
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) { const c = parse(getComputedStyle(n).backgroundColor); if (c && c.a > 0) pilha.push(c); if (c && c.a >= 1) break; }
    let cor = { r: 255, g: 255, b: 255, a: 1 };
    for (let i = pilha.length - 1; i >= 0; i--) cor = mistura(pilha[i], cor);
    return cor;
  };
  const violeta = (c) => { const r = c.r / 255, g = c.g / 255, b = c.b / 255; const mx = Math.max(r, g, b), mn = Math.min(r, g, b); if (mx - mn < 0.15) return false;
    let h = mx === r ? ((g - b) / (mx - mn)) % 6 : mx === g ? (b - r) / (mx - mn) + 2 : (r - g) / (mx - mn) + 4; h = (h * 60 + 360) % 360; return h >= 255 && h <= 320; };
  const piores = [];
  let roxos = 0;
  let total = 0;
  document.querySelectorAll(seletores.join(",")).forEach((raiz) => {
    if (!raiz.checkVisibility()) return;
    [raiz, ...raiz.querySelectorAll("*")].forEach((el) => {
      if (!el.checkVisibility() || el.closest(".visually-hidden")) return;
      const st = getComputedStyle(el);
      [st.color, st.backgroundColor, st.borderTopColor].forEach((c) => { const p = parse(c); if (p && p.a > 0.2 && violeta(p)) roxos++; });
      const direto = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      if (!direto || parseFloat(st.opacity) < 0.5) return;
      const cor = parse(st.color);
      if (!cor) return;
      const bg = fundo(el);
      const L1 = lum(mistura(cor, bg)), L2 = lum(bg);
      const razao = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
      total++;
      if (razao < 4.5) piores.push(el.className + " «" + el.textContent.trim().slice(0, 18) + "» " + razao.toFixed(2));
    });
  });
  return { piores, roxos, total };
}

function alvosPequenos(seletores) {
  const pequenos = [];
  document.querySelectorAll(seletores.join(",")).forEach((raiz) => {
    if (!raiz.checkVisibility()) return;
    raiz.querySelectorAll("button, a[href], summary, [role=button]").forEach((b) => {
      if (!b.checkVisibility()) return;
      const r = b.getBoundingClientRect();
      if (r.width < 43.5 || r.height < 43.5) pequenos.push((b.className || b.tagName) + " " + Math.round(r.width) + "×" + Math.round(r.height));
    });
  });
  return pequenos;
}

// ------------------------------------------------------------------ preparo
const herois = await conta("hudm", "Aurelianna");
const amigo = await conta("huda", "Bertolino");
ok(!!herois.ficha.id && !!amigo.ficha.id, "duas contas com herói");
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });

async function pagina(v, token) {
  const ctx = await b.newContext({ viewport: { width: v.w, height: v.h }, isMobile: v.celular, hasTouch: v.celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  p.setDefaultTimeout(PRAZO);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/");
  await p.waitForFunction(() => typeof abrirSaga === "function" && document.querySelector("#lobby") && !document.querySelector("#lobby").hidden, null, { timeout: PRAZO });
  return { ctx, p };
}
const esperarHud = (p) => p.waitForFunction(() => { const h = document.querySelector("#hud-missao"); return h && h.checkVisibility() && h.getBoundingClientRect().height > 40; }, null, { timeout: PRAZO });

for (const v of VISTAS) {
  const tag = v.tag;
  // Uma missão nova por vista: o HUD parte do retrato de abertura (sem "−PV" na entrada).
  const saga = await api("/api/sagas", { personagemId: herois.ficha.id }, herois.token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, herois.token);
  const { ctx, p } = await pagina(v, herois.token);

  // HUD-23 (fora da missão): o topo da Guilda segue com o saldo do #424 e sem HUD.
  const lobby = await p.evaluate(() => ({ saldo: document.querySelector("#abrir-loja")?.checkVisibility(), hud: !!document.querySelector("#hud-missao")?.checkVisibility() }));
  ok(lobby.saldo && !lobby.hud, `${tag} HUD-23: fora da missão o saldo (#424) fica no topo e não há HUD`);

  await p.evaluate((id) => abrirSaga(id), saga.id);
  await esperarHud(p);
  await p.waitForTimeout(400);
  const t = await p.evaluate(medirTopo);
  await p.screenshot({ path: `${out}/solo-${tag}.png` });
  ok(t.visivel && t.topo === 0, `${tag} HUD-01: a faixa do HUD está no alto da missão`);
  ok(t.fora.length === 0, `${tag} HUD-01: saldo, turnos, sino, avatar, nome e o cabeçalho antigo saem do topo (à vista: ${t.fora.join(", ") || "nada"})`);
  ok(/^PV.*XP/.test(t.textosDoHud) && !/Aurelianna|nv \d|Diamante|Runa|\/40/.test(t.textosDoHud), `${tag} HUD-01: o HUD só fala de PV e XP («${t.textosDoHud}»)`);
  ok(t.altura === v.altura, `${tag} HUD-0${v.altura === 56 ? 2 : v.altura === 64 ? 3 : 4}: altura do HUD ${t.altura}px (esperado ${v.altura})`);
  if (!v.celular) ok(t.conteudoLargura <= 760 && Math.abs(t.conteudoCentro - v.w / 2) <= 2, `${tag} HUD-04: conteúdo do HUD com ${t.conteudoLargura}px (≤ 760), centrado`);
  ok(t.voltar.w >= 44 && t.voltar.h >= 44 && t.voltar.l < v.w / 4 && /Voltar/.test(t.voltar.nome), `${tag} HUD-05: voltar à esquerda, ${t.voltar.w}×${t.voltar.h}, «${t.voltar.nome}»`);
  ok(t.mais.w >= 44 && t.mais.h >= 44 && t.mais.r > v.w * 0.75 && t.mais.popup === "dialog" && t.mais.expandido === "false", `${tag} HUD-06: ⋯ à direita, ${t.mais.w}×${t.mais.h}, aria-haspopup=dialog`);
  ok(t.dentro === 0, `${tag} HUD-07: nenhuma moldura de moeda, contador, selo ou avatar dentro do HUD`);
  ok(t.pv.sigla === "PV" && t.pv.coracao && t.pv.cheio === "rgb(140, 28, 34)" && t.pv.numDireita && /^\d+\/\d+/.test(t.pv.num), `${tag} HUD-08: PV com coração, sigla, #8C1C22 e «${t.pv.num}» à direita`);
  ok(t.xp.sigla === "XP" && t.xp.estrela && t.xp.cheio === "rgb(207, 169, 74)" && t.xp.trilho < t.pv.trilho, `${tag} HUD-10: XP com estrela, #CFA94A e barra mais fina (${t.xp.trilho}px < ${t.pv.trilho}px)`);
  ok(t.licenca === false, `${tag} HUD-23: a Licença SRD some na missão (#427)`);
  ok(t.vaza <= 0 && t.hudVaza <= 0, `${tag} HUD-24: nada vaza para o lado (página ${t.vaza}, HUD ${t.hudVaza})`);

  // HUD-15: PE junto da ação, nunca no topo. Cartão 105 (C-16): só com custo (uma escolha que gasta PE) ou em combate
  // (a linha leva Ação · Bônus · Reação); na abertura, sem nada que custe PE, a linha some.
  const lerPe = () => p.evaluate(() => { const e = document.querySelector(".hud-pe"); const visTopo = [...document.querySelectorAll("#hud-missao *, #cena-estado .hud-medidor[data-tipo=pe]")].some((x) => x.checkVisibility() && /^PE\b/.test(x.textContent.trim()));
    return { vis: !!e && e.checkVisibility(), naAcao: !!e && !!e.closest("#acao, #grupo-acao"), noTopo: visTopo, texto: e && e.textContent }; });
  const pe = await lerPe();
  await p.evaluate(() => { const b = document.querySelector("#atalhos .atalho"); if (b) b.dataset.custaPe = "1"; });
  const peComCusto = await lerPe();
  await p.evaluate(() => { const b = document.querySelector("#atalhos .atalho[data-custa-pe]"); if (b) delete b.dataset.custaPe; });
  ok(!pe.vis && peComCusto.vis && peComCusto.naAcao && !pe.noTopo && !peComCusto.noTopo,
    `${tag} HUD-15/C-16: PE junto da ação só com custo («${peComCusto.texto}»; sem custo: ${pe.vis ? "à vista" : "fora"}), nada de PE no topo`);

  // HUD-11: XP grande abreviado e o exato no toque.
  await p.evaluate(() => { fichaAtual.detalhamento.progresso = { ...fichaAtual.detalhamento.progresso, xp: 12500, xpProximoNivel: 20000, nivelSeguinte: 5 }; hudSolo(); });
  await p.waitForTimeout(950);
  const xpAbrev = await p.evaluate(() => document.querySelector(".hud-linha-xp .hud-num").textContent);
  await p.click("#hud-missao .hud-barras");
  const xpExato = await p.evaluate(() => document.querySelector(".hud-linha-xp .hud-num").textContent);
  ok(xpAbrev === "12,5 mil/20 mil" && xpExato === "12.500/20.000", `${tag} HUD-11: XP «${xpAbrev}», no toque «${xpExato}»`);
  await p.waitForTimeout(4300);

  // HUD-12/13: dano e cura confirmados, pelo mesmo caminho do "done" (atualizarCena com o mundo novo).
  await p.evaluate(() => { const m = structuredClone(mundoAtual); m.vidaMax = 20; m.vida = 20; atualizarCena(m, ""); });
  await p.waitForTimeout(950);
  const dano = await p.evaluate(async () => {
    // O tempo conta de quando o "−17 PV" entra até quando sai (observador no próprio elemento), não do início do
    // atualizarCena: a cena inteira redesenhada sob 3 navegadores somava 100–200 ms que não são do aviso.
    const d = document.querySelector(".hud-linha-pv .hud-delta");
    let entra = 0, sai = 0;
    const obs = new MutationObserver(() => {
      const t = performance.now();
      if (d.hasAttribute("data-mostra")) { if (!entra) entra = t; } else if (entra && !sai) sai = t;
    });
    obs.observe(d, { attributes: true, attributeFilter: ["data-mostra"] });
    const m = structuredClone(mundoAtual); m.vidaMax = 20; m.vida = 3; atualizarCena(m, "");
    await new Promise((r) => setTimeout(r, 250));
    const durante = { texto: d.textContent, cor: getComputedStyle(d).color, op: Number(getComputedStyle(d).opacity), vis: d.checkVisibility() };
    const t0 = performance.now();
    while (!sai && performance.now() - t0 < 3000) await new Promise((r) => setTimeout(r, 25));
    obs.disconnect();
    return { ...durante, some: entra && sai ? Math.round(sai - entra) : -1 };
  });
  ok(dano.texto === "−17 PV" && dano.cor === "rgb(224, 122, 127)" && dano.op > 0.5 && dano.some >= 300 && dano.some <= 1000, `${tag} HUD-12: «${dano.texto}» junto da barra, some em ${dano.some} ms`);
  // HUD-09: 3/20 é crítico — coração fissurado e número em #E07A7F, no máximo 2 pulsos.
  await p.screenshot({ path: `${out}/solo-critico-${tag}.png`, clip: { x: 0, y: 0, width: v.w, height: 90 } });
  const crit = await p.evaluate(() => { const l = document.querySelector(".hud-linha-pv"); const icone = l.querySelector(".hud-icone svg"); const an = getComputedStyle(icone);
    return { marcado: l.dataset.critico != null, fissura: Number(getComputedStyle(l.querySelector(".hud-fissura")).opacity), cor: getComputedStyle(l.querySelector(".hud-num")).color,
      texto: l.querySelector(".hud-num").textContent + getComputedStyle(l.querySelector(".hud-num"), "::after").content, iter: an.animationIterationCount, nome: an.animationName }; });
  ok(crit.marcado && crit.fissura === 1 && crit.cor === "rgb(224, 122, 127)" && /crítico/.test(crit.texto) && (crit.nome === "none" || Number(crit.iter) <= 2),
    `${tag} HUD-09: crítico com fissura, número #E07A7F e «crítico» (pulsos: ${crit.nome === "none" ? 0 : crit.iter})`);
  await p.waitForTimeout(1700);
  const parou = await p.evaluate(() => getComputedStyle(document.querySelector(".hud-linha-pv .hud-icone svg")).animationName);
  ok(parou === "none", `${tag} HUD-09: o pulso para depois dos 2 (sem pulsação infinita)`);
  const cura = await p.evaluate(async () => { const m = structuredClone(mundoAtual); m.vidaMax = 20; m.vida = 15; atualizarCena(m, "");
    await new Promise((r) => setTimeout(r, 250)); const d = document.querySelector(".hud-linha-pv .hud-delta"); return { texto: d.textContent, cor: getComputedStyle(d).color }; });
  ok(cura.texto === "+12 PV" && cura.cor === "rgb(169, 215, 154)", `${tag} HUD-13: cura «${cura.texto}» em #A9D79A`);
  const ganhoXp = await p.evaluate(async () => { fichaAtual.detalhamento.progresso = { ...fichaAtual.detalhamento.progresso, xp: 12540 }; hudSolo();
    await new Promise((r) => setTimeout(r, 250)); const d = document.querySelector(".hud-linha-xp .hud-delta"); return { texto: d.textContent, cor: getComputedStyle(d).color }; });
  ok(ganhoXp.texto === "+40 XP" && ganhoXp.cor === "rgb(207, 169, 74)", `${tag} HUD-13: XP ganho «${ganhoXp.texto}» em ouro`);
  await p.waitForTimeout(950);

  // HUD-14: faixa de combate, separada do HUD.
  await p.evaluate(() => { const m = structuredClone(mundoAtual); m.vida = 15;
    m.inimigos = [{ nome: "Lobo das Dunas", vida: 7, vidaMax: 12, ca: 12, ativo: true }, { nome: "Corvo de Cinza", vida: 5, vidaMax: 5, ativo: true }];
    // Pedido do Erick (27/12): Chamado do Poço ativo (botão "Poço") e Ação/Bônus/Reação da rodada (linha do PE).
    m.chamado = { feitos: 1, total: 3, carga: true, podeRestaurar: true, sugerirRestaurar: false };
    m.turno = { acao: { nome: "Ação", usada: true, em: "ataque" }, bonus: { nome: "Ação bônus", usada: false, em: "" }, reacao: { nome: "Reação", usada: false, em: "" } };
    m.pe = 3; m.peMax = 4;
    m.iniciativa = { ativa: true, rodada: 2, vez: "heroi", ordem: [{ chave: "lobo", nome: "Lobo das Dunas", valor: 18, d20: 15, mod: 3 }, { chave: "heroi", nome: "Aurelianna", heroi: true, valor: 14, d20: 12, mod: 2 },
      { chave: "corvo", nome: "Corvo de Cinza", valor: 9, d20: 8, mod: 1 }, { chave: "rato", nome: "Rato", valor: 4, d20: 3, mod: 1 }] };
    atualizarCena(m, ""); });
  await p.waitForTimeout(300);
  const comb = await p.evaluate(() => { const f = document.querySelector("#hud-contexto"); const h = document.querySelector("#hud-missao");
    const itens = [...f.querySelectorAll(".hud-ini-lista li")].map((li) => li.textContent + (li.getAttribute("aria-current") ? "*" : ""));
    return { vis: f.checkVisibility(), fora: !h.contains(f), abaixo: f.getBoundingClientRect().top >= h.getBoundingClientRect().bottom - 1, alvo: f.querySelector(".hud-alvo-nome")?.textContent,
      barra: !!f.querySelector(".hud-alvo-trilho[role=meter]"), itens, rodada: f.querySelector(".hud-rodada")?.textContent, ordem: !!f.querySelector(".hud-ordem"),
      repetida: [...document.querySelectorAll("#cena-combate .cena-iniciativa")].some((x) => x.checkVisibility()) }; });
  await p.screenshot({ path: `${out}/solo-combate-${tag}.png` });
  ok(comb.vis && comb.fora && comb.abaixo && comb.alvo === "Lobo das Dunas" && comb.barra && comb.itens.join("|") === "Você*|Corvo de Cinza|Rato" && comb.rodada === "Rodada 2" && comb.ordem && !comb.repetida,
    `${tag} HUD-14: faixa de combate separada (alvo ${comb.alvo}, barra, ${comb.itens.join(" › ")}, ${comb.rodada}, botão Ordem)`);
  // Cartão 285 + pedido do Erick (27/12): no celular a fileira é [Poço] · Missão · Mochila · Árvore · Diário (sem Mapa) e
  // fica presa logo abaixo do PV/XP; o alvo desce para baixo dela e também fica preso (celular e tablet, abaixo de
  // 960 px), mesmo com a coluna levada até o fim da narração. Nada de duas listras de vida empilhadas no topo.
  const faixaPresa = () => { const c = document.querySelector("#jogo .coluna-log"); c.scrollTop = c.scrollHeight;
    const f = document.querySelector("#jogo .jogo-folhas"); const h = document.querySelector("#hud-missao"); const ctx = document.querySelector("#hud-contexto");
    const ctxVis = !!ctx && ctx.checkVisibility();
    return { vis: !!f && f.checkVisibility(), rotulos: f ? [...f.querySelectorAll("button")].filter((b) => b.checkVisibility()).map((b) => b.textContent.trim()).join("|") : "",
      topo: f && Math.round(f.getBoundingClientRect().top), base: Math.round(h.getBoundingClientRect().bottom), sob: "hud-missao",
      fBase: f && Math.round(f.getBoundingClientRect().bottom), ctxTopo: ctxVis ? Math.round(ctx.getBoundingClientRect().top) : null, ctxNaColuna: ctxVis && ctx.parentElement === c }; };
  if (v.w < 960) {
    const fc = await p.evaluate(faixaPresa);
    await p.screenshot({ path: `${out}/285-combate-rolado-${tag}.png` });
    ok(fc.vis && fc.rotulos === "Poço 1/3|Missão|Mochila|Árvore|Diário" && fc.topo >= fc.base && fc.topo - fc.base <= 12,
      `${tag} 27/12: em combate a fileira (${fc.rotulos}) fica presa sob o PV/XP (fileira y=${fc.topo}, HUD até y=${fc.base})`);
    ok(fc.ctxNaColuna && fc.ctxTopo >= fc.fBase - 1 && fc.ctxTopo - fc.fBase <= 4,
      `${tag} 27/12: o alvo fica preso logo abaixo da fileira (alvo y=${fc.ctxTopo}, fileira até y=${fc.fBase})`);
  }
  // Pedido do Erick (27/12): botão "Poço" pequeno no começo da fileira (só com chamado), Ação/Bônus/Reação na linha do PE.
  const arranjo = await p.evaluate(() => {
    const poco = document.querySelector("#jogo .jogo-folha-poco");
    const outros = [...document.querySelectorAll("#jogo .jogo-folhas > .jogo-folha-botao:not(.jogo-folha-poco)")].filter((b) => b.checkVisibility());
    const pe = document.querySelector("#acao .hud-pe"); const itens = [...document.querySelectorAll("#acao .hud-pe-linha .hud-turno > li")];
    const ref = pe && pe.getBoundingClientRect();
    const h = document.querySelector("#hud-missao").getBoundingClientRect();
    const ctx = document.querySelector("#hud-contexto").getBoundingClientRect();
    // Cartão 340: no computador a fileira some e o Poço mora no painel, logo antes das abas e na mesma linha delas.
    const abas = document.querySelector("#coluna-painel > [role=tablist]");
    const naLateral = !!poco && poco.parentElement.id === "coluna-painel" && poco.nextElementSibling === abas && !!abas
      && Math.abs(poco.getBoundingClientRect().top - abas.getBoundingClientRect().top) <= 2 && abas.scrollWidth <= abas.clientWidth + 1
      && !document.querySelector("#jogo .jogo-folhas").checkVisibility();
    return { poco: poco && poco.checkVisibility(), naLateral, primeiro: !!poco && poco.parentElement.firstElementChild === poco, texto: poco && poco.textContent,
      cabe: !!poco && poco.scrollWidth <= poco.clientWidth + 1, menor: !!poco && outros.every((b) => poco.getBoundingClientRect().width <= b.getBoundingClientRect().width + 8),
      chips: itens.map((i) => i.textContent), mesmaLinha: !!ref && itens.length === 3 && itens.every((i) => Math.abs(i.getBoundingClientRect().top + i.getBoundingClientRect().height / 2 - (ref.top + ref.height / 2)) <= 4),
      semBorda: itens.every((i) => getComputedStyle(i).borderTopWidth === "0px") && getComputedStyle(document.querySelector("#acao .hud-pe-linha")).borderTopWidth === "0px",
      naCaixa: [...document.querySelectorAll("#cena-combate .turno-recurso")].filter((e) => e.checkVisibility()).length,
      caixa: document.querySelector("#cena-combate").checkVisibility(), linhaChamado: !!document.querySelector("#cena-estado .hud-chamado"),
      alvoAbaixoDosBotoes: !poco || !poco.checkVisibility() || ctx.top >= poco.getBoundingClientRect().bottom - 1, hudBase: h.bottom };
  });
  ok(arranjo.poco && /^Poço/.test(arranjo.texto) && arranjo.cabe && (v.w >= 960 ? arranjo.naLateral : arranjo.primeiro && arranjo.menor) && !arranjo.linhaChamado,
    `${tag} 27/12: botão «${arranjo.texto}» ${v.w >= 960 ? "no painel, na linha das abas (cartão 340)" : "no começo da fileira, sem crescer"}; a linha "Chamado do Poço" saiu`);
  if (v.w < 960) ok(arranjo.alvoAbaixoDosBotoes, `${tag} 27/12: o alvo fica embaixo da fileira de botões`);
  ok(arranjo.mesmaLinha && arranjo.semBorda && arranjo.naCaixa === 0 && arranjo.chips.join("|") === "Açãousada|Bônuslivre|Reaçãolivre",
    `${tag} 27/12: Ação/Bônus/Reação na linha do PE, sem caixa (${arranjo.chips.join(" · ")}; na caixa do combate: ${arranjo.naCaixa})`);
  await p.click("#jogo .jogo-folha-poco");
  await p.waitForFunction(() => document.querySelector("dialog.folha-baixo[open] .tec-chamado"), null, { timeout: PRAZO });
  const folhaPoco = await p.evaluate(() => { const d = document.querySelector("dialog.folha-baixo[open]");
    return { titulo: d.querySelector("h2").textContent, itens: d.querySelectorAll(".tec-chamado li").length, carga: !!d.querySelector(".tec-chamado-carga") }; });
  await p.screenshot({ path: `${out}/poco-${tag}.png` });
  ok(folhaPoco.titulo === "Chamado do Poço" && folhaPoco.itens >= 1 && folhaPoco.carga, `${tag} 27/12: o Poço abre o card do Chamado (${folhaPoco.itens} objetivos)`);
  await p.evaluate(() => window.rpgFolha.fechar());
  await p.click("#hud-contexto .hud-ordem");
  await p.waitForFunction(() => document.querySelector("dialog.folha-baixo[open]"));
  const ordemToda = await p.evaluate(() => document.querySelectorAll("dialog.folha-baixo[open] .hud-ordem-completa li").length);
  ok(ordemToda === 4, `${tag} HUD-14: "Ordem" abre a ordem completa (${ordemToda} na lista)`);
  await p.evaluate(() => window.rpgFolha.fechar());
  const alvosFaixa = await p.evaluate(alvosPequenos, ["#hud-contexto"]);
  ok(alvosFaixa.length === 0, `${tag} HUD-24: toque ≥ 44 px na faixa (${alvosFaixa.join(", ") || "todos"})`);
  const coresFaixa = await p.evaluate(medirCores, ["#hud-contexto"]);

  // HUD-16: faixa de diálogo com o NPC citado pela última ação.
  await p.evaluate(() => { const m = structuredClone(mundoAtual); m.inimigos = []; m.iniciativa = null;
    m.npcs = [{ nome: "Maíra", papel: "faroleira do cais", presente: true }]; ultimaAcaoSolo = "Pergunto à Maíra sobre a caixa lacrada."; atualizarCena(m, ""); });
  await p.waitForTimeout(300);
  const dia = await p.evaluate(() => { const f = document.querySelector("#hud-contexto"); const r = f.querySelector(".hud-npc-retrato")?.getBoundingClientRect();
    return { vis: f.checkVisibility(), tipo: f.dataset.tipo, nome: f.querySelector(".hud-npc-nome")?.textContent, ocup: f.querySelector(".hud-npc-ocupacao")?.textContent, w: r && Math.round(r.width), h: r && Math.round(r.height) }; });
  await p.screenshot({ path: `${out}/solo-dialogo-${tag}.png` });
  const ladoRetrato = v.celular ? 36 : 44;
  ok(dia.vis && dia.tipo === "dialogo" && dia.nome === "Maíra" && dia.ocup === "faroleira do cais" && dia.w === ladoRetrato && dia.h === ladoRetrato,
    `${tag} HUD-16: faixa de diálogo (retrato ${dia.w}px, ${dia.nome}, ${dia.ocup})`);
  const coresDialogo = await p.evaluate(medirCores, ["#hud-contexto"]);
  if (v.w < 960) {
    // Sem inimigo e sem chamado, a fileira continua presa no alto da coluna, sob o PV/XP, e o Poço some.
    await p.evaluate(() => { const m = structuredClone(mundoAtual); m.inimigos = []; m.iniciativa = null; m.npcs = []; m.chamado = null; ultimaAcaoSolo = ""; atualizarCena(m, ""); });
    await p.waitForTimeout(300);
    const ff = await p.evaluate(faixaPresa);
    await p.screenshot({ path: `${out}/285-sem-inimigo-rolado-${tag}.png` });
    ok(ff.vis && ff.sob === "hud-missao" && ff.rotulos === "Missão|Mochila|Árvore|Diário" && ff.topo >= ff.base && ff.topo - ff.base <= 12,
      `${tag} 285: sem inimigo a faixa fica presa sob o PV/XP (faixa y=${ff.topo}, HUD até y=${ff.base})`);
  }

  // HUD-17/19: menu ⋯.
  await p.click("#hud-missao .hud-missao-mais");
  await p.waitForFunction(() => document.querySelector("#hud-menu[open]"));
  await p.waitForTimeout(250);
  const menu = await p.evaluate(() => { const m = document.querySelector("#hud-menu"); const r = m.getBoundingClientRect();
    const secoes = [...m.querySelectorAll(".hud-menu-secao")].map((s) => s.querySelector("h3").textContent + ":" + [...s.querySelectorAll(".hud-menu-item")].map((x) => x.textContent.split(":")[0]).join(","));
    const ab = m.querySelector(".hud-menu-abandonar");
    return { secoes, abandonar: ab && { texto: ab.textContent, cor: getComputedStyle(ab).color, separado: !!ab.closest(".hud-menu-perigo") && !ab.closest(".hud-menu-secao") },
      r: { t: r.top, b: r.bottom, l: r.left, rr: r.right, h: r.height, w: r.width }, expandido: document.querySelector(".hud-missao-mais").getAttribute("aria-expanded") }; });
  await p.screenshot({ path: `${out}/solo-menu-${tag}.png` });
  // Cartão 285 (Erick, 26/12): na missão solo o ⋯ não repete a faixa Missão · Mochila · Árvore · Diário (sem seção
  // Aventura); fica só o Sistema e o Abandonar.
  ok(menu.secoes.length === 1 && /^Sistema:Preferências,Voz do narrador,Sons,Rolagem,Ajuda,Voltar à Guilda$/.test(menu.secoes[0]),
    `${tag} HUD-17/285: ${menu.secoes.join(" | ")}`);
  ok(menu.abandonar && menu.abandonar.separado && menu.abandonar.texto === "Abandonar missão" && (([r, g, bb]) => r > g * 1.4 && r > bb * 1.4)(menu.abandonar.cor.match(/\d+/g).map(Number)) && menu.expandido === "true",
    `${tag} HUD-17: «${menu.abandonar && menu.abandonar.texto}» separado, em ${menu.abandonar && menu.abandonar.cor}; ⋯ aria-expanded=true`);
  if (v.celular) ok(Math.round(menu.r.b) === v.h && menu.r.w >= v.w - 1 && menu.r.h <= v.h * v.menuMax + 1, `${tag} HUD-19: painel inferior com ${Math.round(menu.r.h)}px (≤ ${Math.round(v.menuMax * 100)}% de ${v.h})`);
  else ok(Math.round(menu.r.rr) === v.w && Math.round(menu.r.t) === 0 && Math.round(menu.r.h) === v.h && menu.r.w < v.w / 2, `${tag} HUD-19: painel lateral à direita (${Math.round(menu.r.w)}×${Math.round(menu.r.h)})`);
  const alvosMenu = await p.evaluate(alvosPequenos, ["#hud-menu"]);
  ok(alvosMenu.length === 0, `${tag} HUD-24: toque ≥ 44 px no menu (${alvosMenu.join(", ") || "todos"})`);
  const coresMenu = await p.evaluate(medirCores, ["#hud-menu"]);
  // Abandonar pede confirmação; cancelar mantém a missão.
  await p.click("#hud-menu .hud-menu-abandonar");
  await p.waitForFunction(() => document.querySelector("dialog.confirmar[open]"));
  const conf = await p.evaluate(() => document.querySelector("dialog.confirmar[open] h2")?.textContent || "");
  await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="nao"]').click());
  await p.waitForTimeout(400);
  ok(/^Abandonar/.test(conf) && (await p.evaluate(() => !document.querySelector("#jogo").hidden)), `${tag} HUD-17: Abandonar pede confirmação («${conf}») e cancelar fica na missão`);
  // Cartão 285: a Ficha saiu do ⋯ e mora na aba Missão; abre a ficha de sempre (no celular, pela faixa).
  if (v.w < 960) await p.click('#jogo .jogo-folhas [data-folha-aba="tab-missao"]');
  else await p.click("#tab-missao");
  await p.click("#missao-ficha");
  const fichaAberta = await p.waitForFunction(() => document.querySelector("#ficha-aventura[open]"), null, { timeout: 5000 }).then(() => true, () => false);
  ok(fichaAberta, `${tag} HUD-17/285: "Ficha do herói" da aba Missão abre a ficha do herói`);
  await p.click("#ficha-abrir-inventario");
  ok(await p.evaluate(() => document.querySelector("#painel-inventario").checkVisibility()), `${tag} a ficha abre a Mochila solo`);
  await p.evaluate(() => window.rpgFolhaJogo.fechar());

  // HUD-25: contraste e violeta no HUD, na faixa e no menu.
  const coresHud = await p.evaluate(medirCores, ["#hud-missao"]);
  const piores = [...coresHud.piores, ...coresFaixa.piores, ...coresDialogo.piores, ...coresMenu.piores];
  const roxos = coresHud.roxos + coresFaixa.roxos + coresDialogo.roxos + coresMenu.roxos;
  ok(piores.length === 0, `${tag} HUD-25: contraste ≥ 4,5:1 em ${coresHud.total + coresFaixa.total + coresDialogo.total + coresMenu.total} textos (${piores.join("; ") || "todos"})`);
  ok(roxos === 0, `${tag} HUD-25: nada de violeta no HUD, na faixa e no menu (${roxos})`);
  const alvosHud = await p.evaluate(alvosPequenos, ["#hud-missao"]);
  ok(alvosHud.length === 0, `${tag} HUD-24: toque ≥ 44 px no HUD (${alvosHud.join(", ") || "todos"})`);

  // HUD-20: aviso do último turno, uma vez só.
  const aviso = await p.evaluate(async () => {
    Object.keys(localStorage).filter((k) => k.startsWith("hudUltimoTurno:")).forEach((k) => localStorage.removeItem(k));
    mostrarCota({ ...cotaAtual, usados: 39, limite: 40, turnosIa: null, turnosIaLimite: null });
    const a = document.querySelector(".hud-aviso");
    const primeira = a.checkVisibility() ? a.textContent : "";
    a.hidden = true;
    mostrarCota({ ...cotaAtual, usados: 39, limite: 40, turnosIa: null, turnosIaLimite: null });
    return { primeira, segunda: a.checkVisibility(), topoSemContador: !document.querySelector("#meta-jogo").checkVisibility() && !document.querySelector("#hud-turnos").checkVisibility() };
  });
  ok(/Último turno/.test(aviso.primeira) && !aviso.segunda && aviso.topoSemContador, `${tag} HUD-20: «${aviso.primeira}» uma vez só; nenhum contador no topo`);

  // HUD-21: sem turno, o painel; "Ver opções de turnos" vai à Guilda e abre a Loja SEM abandonar.
  await p.evaluate(() => semTurnosSolo());
  await p.waitForFunction(() => document.querySelector("#hud-sem-turnos[open]"));
  await p.waitForTimeout(250);
  const painel = await p.evaluate(() => { const d = document.querySelector("#hud-sem-turnos"); const r = d.getBoundingClientRect();
    return { titulo: d.querySelector("h2").textContent, botoes: [...d.querySelectorAll("button")].map((x) => x.textContent), baixo: Math.round(r.bottom), alvos: [...d.querySelectorAll("button")].every((x) => x.getBoundingClientRect().height >= 44) }; });
  await p.screenshot({ path: `${out}/solo-sem-turnos-${tag}.png` });
  ok(painel.titulo === "Seus turnos acabaram" && painel.botoes.join("|") === "Ver opções de turnos|Voltar à aventura" && painel.baixo === v.h && painel.alvos,
    `${tag} HUD-21: painel inferior «${painel.titulo}» com ${painel.botoes.join(" e ")}`);
  await p.click("#hud-sem-turnos .hud-sem-turnos-voltar");
  ok(await p.evaluate(() => !document.querySelector("#hud-sem-turnos").open && !document.querySelector("#jogo").hidden), `${tag} HUD-21: "Voltar à aventura" fecha e fica na missão`);
  await p.evaluate(() => semTurnosSolo());
  await p.waitForFunction(() => document.querySelector("#hud-sem-turnos[open]"));
  await p.click("#hud-sem-turnos .hud-sem-turnos-ver");
  await p.waitForFunction(() => !document.querySelector("#lobby").hidden && document.querySelector("#loja[open], dialog.loja[open], #loja-dialog[open]") || (!document.querySelector("#lobby").hidden && [...document.querySelectorAll("dialog[open]")].some((d) => d.querySelector("#loja-tab-diamantes"))), null, { timeout: PRAZO }).catch(() => {});
  const guilda = await p.evaluate(() => ({ lobby: !document.querySelector("#lobby").hidden, loja: [...document.querySelectorAll("dialog[open]")].some((d) => d.querySelector("#loja-tab-diamantes")),
    aba: document.querySelector("#loja-tab-diamantes")?.getAttribute("aria-selected"), hud: !!document.querySelector("#hud-missao")?.checkVisibility() }));
  const sagaDepois = await api(`/api/sagas/${saga.id}`, null, herois.token);
  ok(guilda.lobby && guilda.loja && guilda.aba === "true" && !guilda.hud && (sagaDepois.mundo || {}).objetivoStatus === "ativa",
    `${tag} HUD-21: "Ver opções de turnos" abre a Guilda na Loja › Diamantes e a missão segue retomável (${(sagaDepois.mundo || {}).objetivoStatus})`);
  await p.screenshot({ path: `${out}/solo-opcoes-turnos-${tag}.png` });
  await ctx.close();

  // ---------------------------------------------------------------- mesa em grupo (espelho único)
  const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: herois.ficha.id, convidados: [] }, herois.token);
  // Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
  await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: herois.ficha.id }, herois.token);
  const m = await pagina(v, herois.token);
  await m.p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id);
  await m.p.waitForFunction(() => !document.querySelector("#grupo-mesa").hidden && !document.querySelector("#grupo-preparo").hidden);
  const saguao = await m.p.evaluate(() => ({ hud: !!document.querySelector("#hud-missao")?.checkVisibility(), saldo: document.querySelector("#abrir-loja")?.checkVisibility() }));
  ok(!saguao.hud && saguao.saldo, `${tag} HUD-23: a sala de espera não é missão — topo de fora (saldo do #424) e nada de HUD`);
  const { link } = await api(`/api/grupos/${sala.id}`, null, herois.token);
  await api("/api/salas/entrar", { token: link }, amigo.token);
  await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: amigo.ficha.id }, amigo.token);
  await api(`/api/grupos/${sala.id}/iniciar`, {}, herois.token);
  await m.p.waitForFunction(() => document.querySelector("#grupo-mesa[data-em-jogo]") && document.querySelector("#grupo-acao").checkVisibility(), null, { timeout: PRAZO });
  await esperarHud(m.p);
  await m.p.waitForTimeout(500);
  const tm = await m.p.evaluate(medirTopo);
  await m.p.screenshot({ path: `${out}/mesa-${tag}.png` });
  ok(tm.visivel && tm.topo === 0 && tm.altura === v.altura && tm.fora.length === 0 && /^PV.*XP/.test(tm.textosDoHud),
    `${tag} HUD-22: a mesa em jogo usa o mesmo HUD (${tm.altura}px, «${tm.textosDoHud}», fora do topo: ${tm.fora.join(", ") || "tudo"})`);
  ok(tm.pv.cheio === t.pv.cheio && tm.xp.cheio === t.xp.cheio && tm.voltar.w === t.voltar.w && tm.mais.w === t.mais.w && tm.conteudoLargura === t.conteudoLargura,
    `${tag} HUD-22: mesmas medidas e cores do solo (conteúdo ${tm.conteudoLargura}px)`);
  ok(tm.licenca === false && tm.vaza <= 0, `${tag} HUD-23/24: na mesa a Licença some e nada vaza (${tm.vaza})`);
  // Cartão 105 (C-16): na mesa o PE também só aparece com custo ou em combate; quando existe, mora no painel da ação.
  const peMesa = await m.p.evaluate(() => { const e = document.querySelector(".hud-pe"); const comCusto = document.querySelector("#grupo-atalhos .atalho[data-custa-pe]");
    return { fora: !e || !!e.closest("#grupo-acao > .hud-pe-linha"), vis: !!e && e.checkVisibility(), deveVer: !!comCusto || !!document.querySelector("#grupo-acao .hud-turno") }; });
  ok(peMesa.fora && (!peMesa.vis || peMesa.deveVer), `${tag} HUD-15/C-16: na mesa o PE mora no painel da ação e só aparece com custo ou em combate (${peMesa.vis ? "à vista" : "fora"})`);
  // Cartão 277: a ficha é compartilhada, mas a Mochila deve abrir na própria mesa.
  await m.p.evaluate(() => document.querySelector("#grupo-ficha").click());
  await m.p.click("#ficha-aventura[open] #ficha-abrir-inventario");
  ok(await m.p.evaluate(() => document.querySelector("#grupo-painel-mochila").checkVisibility()
    && document.querySelector("#grupo-tab-mochila").getAttribute("aria-selected") === "true"
    && !document.querySelector("#jogo").dataset.folha), `${tag} a ficha abre a Mochila do grupo sem abrir a folha solo`);
  await m.p.evaluate(() => window.rpgFolhaJogo.fechar(document.querySelector("#grupo-mesa")));
  await m.p.click("#hud-missao .hud-missao-mais");
  await m.p.waitForFunction(() => document.querySelector("#hud-menu[open]"));
  await m.p.waitForTimeout(250);
  const menuMesa = await m.p.evaluate(() => ({ secoes: [...document.querySelectorAll("#hud-menu .hud-menu-secao")].map((s) => s.querySelector("h3").textContent + ":" + [...s.querySelectorAll(".hud-menu-item")].map((x) => x.textContent.split(":")[0]).join(",")),
    sair: document.querySelector("#hud-menu .hud-menu-abandonar")?.textContent, sobre: document.querySelector("#hud-menu .hud-menu-sobre")?.textContent }));
  await m.p.screenshot({ path: `${out}/mesa-menu-${tag}.png` });
  ok(menuMesa.secoes.some((s) => s === "Mesa:Participantes,Iniciativa completa") && menuMesa.sobre === "Mesa em grupo" && menuMesa.sair === "Sair da mesa",
    `${tag} HUD-18: na mesa o ⋯ ganha a seção Mesa (${menuMesa.secoes.join(" | ")}; ${menuMesa.sair})`);
  // O "Silenciar os sons" que o #403 pôs no ⋯ antigo da mesa mora agora no ⋯ do HUD, e liga e desliga de verdade.
  const mudo = () => m.p.evaluate(() => document.querySelector("#grupo-som-alternar").getAttribute("aria-pressed"));
  const mudoAntes = await mudo();
  await m.p.click("#hud-menu .hud-menu-item >> text=Sons:");
  const trocou = await m.p.waitForFunction((a) => document.querySelector("#grupo-som-alternar").getAttribute("aria-pressed") !== a, mudoAntes, { timeout: PRAZO }).then(() => true, () => false);
  ok(trocou, `${tag} HUD-17: "Sons" no ⋯ da mesa liga e desliga (mudo ${mudoAntes} → ${await mudo()})`);
  await m.p.click("#hud-missao .hud-missao-mais");
  await m.p.waitForFunction(() => document.querySelector("#hud-menu[open]"));
  await m.p.click("#hud-menu .hud-menu-item >> text=Participantes");
  await m.p.waitForFunction(() => document.querySelector("dialog.folha-baixo[open] .hud-participantes"));
  const part = await m.p.evaluate(() => document.querySelectorAll("dialog.folha-baixo[open] .hud-participantes li").length);
  ok(part === 2, `${tag} HUD-18: "Participantes" lista os ${part} heróis da mesa`);
  await m.p.evaluate(() => window.rpgFolha.fechar());
  // Voltar no HUD da mesa vai à Guilda sem sair da mesa.
  await m.p.click("#hud-missao .hud-missao-voltar");
  await m.p.waitForFunction(() => !document.querySelector("#lobby").hidden);
  const mesaDepois = await api(`/api/grupos/${sala.id}`, null, herois.token);
  ok((mesaDepois.jogadores || []).some((j) => j.voce && j.estado === "aceito") && mesaDepois.estado === "ativo", `${tag} HUD-21/22: voltar da mesa não é sair dela (ainda sentado, mesa ${mesaDepois.estado})`);
  await api(`/api/grupos/${sala.id}/sair`, {}, amigo.token);
  await api(`/api/grupos/${sala.id}/sair`, {}, herois.token);
  await m.ctx.close();
}

await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
