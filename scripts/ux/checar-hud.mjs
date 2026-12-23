// Reteste de 10/12/2026: os chips do HUD (Diamantes, Runas, Turnos) se sobrepunham no celular (regressão do UX5-05).
// Em 320, 360, 390 e 412 px de largura (e 1366 e 1440 no computador), com um herói de nome de 40 letras e valores grandes
// (9999 ◆, 99999 Runas, 40/40 turnos), no lobby, no saguão da Campanha e na aventura:
//   - nenhum elemento da barra de cima (avatar, herói, chips, turnos, sino) se sobrepõe a outro;
//   - tudo cabe na largura da tela e a página não rola de lado;
//   - o nome completo cabe no botão, em linha própria no celular;
//   - moedas, turnos e sino ficam encostados à direita, o avatar à esquerda, na mesma linha (centro a ±2 px);
//   - abaixo de 336 px os turnos saem da barra e ficam no menu do avatar;
//   - as moedas (Diamantes e Runas) aparecem em toda largura, do celular ao computador, e com o tamanho de 21/12
//     (chip de 30 px no celular e 42 px do tablet em diante, com ícone de 24 px), dentro de um toque de 44 px;
//   - (23/12, Missão 13) na aventura o topo de fora sai: quem fica é o HUD enxuto (checar-hud-missao.mjs);
//   - (22/12) o saldo do topo e o da Loja são o MESMO componente (.moeda-saldo): mesma gema facetada e mesma moeda de
//     runa (static/art/moeda-*.svg), mesma pílula; no lobby a Loja abre e os dois lados são comparados e fotografados.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-hud.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/hud";
const LARGURAS = [320, 360, 390, 412, 1366, 1440];
const NOME = "Aurelianna Valquíria de Montenegro Silva"; // 40 letras, o máximo do formulário
const VALORES = { "#hud-diamantes": "9999", "#hud-runas": "99999", "#hud-turnos-valor": "40/40" };
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}

// Conta com herói que já fez a Prova (rank E ou mais), para poder abrir a sala do Corvo-Marinho (rank E).
const { token } = await api("/api/cadastro", { usuario: "hud" + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: NOME, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
ok(!!ficha.id, `herói de ${NOME.length} letras criado${ficha.id ? "" : " (" + (ficha.mensagem || "") + ")"}`);
// A mesa do Farol (a primeira missão, aberta para todo herói) leva ao saguão, como em checar-sala-espera.mjs.
const grupo = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: ficha.id, convidados: [] }, token);
ok(!!grupo.id, `sala aberta para o saguão (${grupo.id ? "ok" : grupo.mensagem})`);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);

// ------------------------------------------------------------------ medida (roda na página)
function medir(valores) {
  for (const [sel, v] of Object.entries(valores)) { const el = document.querySelector(sel); if (el) { el.textContent = v; el.dataset.valor = v; } }
  const runas = document.querySelector("#hud-runas-chip");
  if (runas) runas.hidden = false;
  const barra = document.querySelector("body > .barra-superior");
  const pecas = ["#menu-conta > summary", "#hud-heroi", '#abrir-loja [data-moeda="diamantes"]', "#hud-runas-chip", "#hud-turnos", "#avisos > summary"]
    .map((sel) => ({ sel, el: document.querySelector(sel) }))
    .filter(({ el }) => el && el.checkVisibility() && el.getBoundingClientRect().width > 0)
    .map(({ sel, el }) => { const r = el.getBoundingClientRect(); return { sel, l: r.left, r: r.right, t: r.top, b: r.bottom, meio: (r.top + r.bottom) / 2 }; });
  const moedas = [...document.querySelectorAll("#abrir-loja .moeda-saldo")].map((c) => ({ moeda: c.dataset.moeda, visivel: c.checkVisibility(),
    altura: c.getBoundingClientRect().height, icone: parseFloat(getComputedStyle(c, "::before").width) || 0,
    arte: getComputedStyle(c, "::before").backgroundImage, glifo: !!c.querySelector("svg") }));
  const loja = document.querySelector("#abrir-loja");
  const nome = document.querySelector("#hud-heroi-nome");
  const heroi = document.querySelector("#hud-heroi");
  return {
    pecas, moedas, loja: { visivel: loja.checkVisibility(), altura: loja.getBoundingClientRect().height }, vw: innerWidth, sw: document.documentElement.scrollWidth,
    barra: barra.getBoundingClientRect().right,
    heroiLargura: heroi && heroi.checkVisibility() ? heroi.getBoundingClientRect().width : 0,
    nome: nome.textContent,
    cabe: nome.checkVisibility() && nome.scrollWidth <= nome.clientWidth && nome.scrollHeight <= nome.clientHeight
      && heroi.scrollWidth <= heroi.clientWidth && heroi.scrollHeight <= heroi.clientHeight,
    turnosNoMenu: (document.querySelector("#menu-conta-plano").textContent || "").length > 0,
  };
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const w of LARGURAS) {
  const celular = w < 768;
  for (const tela of ["lobby", "saguao", "jogo"]) {
    const ctx = await b.newContext({ viewport: { width: w, height: ({ 360: 640, 412: 892 })[w] ?? (celular ? 740 : 900) }, isMobile: celular, hasTouch: celular });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    if (tela === "saguao" && grupo.id) await p.evaluate((id) => window.rpgGrupo.abrir(id), grupo.id);
    if (tela === "jogo") await p.evaluate((id) => abrirSaga(id), saga.id);
    await p.waitForTimeout(1200);
    const nome = `${w}px ${tela}:`;
    if (tela === "jogo") {
      // Missão 13 do Astra (23/12): dentro da missão o topo é o HUD enxuto (só PV e XP); saldo, turnos, sino e avatar
      // saem dele. O desenho inteiro é provado em scripts/ux/checar-hud-missao.mjs; aqui só a troca de topo.
      await p.waitForFunction(() => document.querySelector("#hud-missao")?.checkVisibility(), null, { timeout: 45000 }).catch(() => {});
      const troca = await p.evaluate(() => ({ hud: !!document.querySelector("#hud-missao")?.checkVisibility(),
        fora: ["#menu-conta > summary", "#hud-heroi", "#abrir-loja", "#hud-turnos", "#avisos > summary"].filter((s) => document.querySelector(s)?.checkVisibility()),
        sw: document.documentElement.scrollWidth, vw: innerWidth }));
      ok(troca.hud && troca.fora.length === 0 && troca.sw <= troca.vw, `${nome} o HUD da missão substitui o topo (à vista no topo de fora: ${troca.fora.join(", ") || "nada"})`);
      await p.screenshot({ path: `${out}/hud-${tela}-${w}.png`, clip: { x: 0, y: 0, width: w, height: 90 } });
      await ctx.close();
      continue;
    }
    const m = await p.evaluate(medir, VALORES);
    const sobre = [];
    for (let i = 0; i < m.pecas.length; i++) for (let j = i + 1; j < m.pecas.length; j++) {
      const a = m.pecas[i], c = m.pecas[j];
      if (Math.min(a.r, c.r) - Math.max(a.l, c.l) > 0.5 && Math.min(a.b, c.b) - Math.max(a.t, c.t) > 0.5) sobre.push(`${a.sel} × ${c.sel}`);
    }
    const chipMin = w <= 480 ? 30 : 42;
    const iconeMin = w <= 480 ? 16 : 22;
    ok(m.moedas.every((c) => !c.glifo && c.arte.includes(c.moeda === "runas" ? "moeda-runa.svg" : "moeda-diamante.svg")),
      `${nome} topo com a arte da Loja (gema facetada e moeda de runa), sem glifo de traço`);
    ok(m.loja.visivel && m.loja.altura >= 44 && m.moedas.length === 2 && m.moedas.every((c) => c.visivel && c.altura >= chipMin - 0.5 && c.icone >= iconeMin),
      `${nome} Diamantes e Runas à vista, chip ≥ ${chipMin} px num toque de 44 px (${m.moedas.map((c) => c.moeda + " " + Math.round(c.altura) + " px").join(", ")})`);
    ok(sobre.length === 0, `${nome} nenhum elemento do HUD sobre outro${sobre.length ? " (" + sobre.join(", ") + ")" : ""}`);
    ok(m.pecas.every((x) => x.l >= 0 && x.r <= m.vw) && m.sw <= m.vw, `${nome} tudo dentro da tela (${m.sw} ≤ ${m.vw})`);
    const meios = m.pecas.filter((x) => !celular || x.sel !== "#hud-heroi").map((x) => x.meio);
    ok(Math.max(...meios) - Math.min(...meios) <= 2, `${nome} controles na mesma linha (centros ${Math.round(Math.min(...meios))}–${Math.round(Math.max(...meios))})`);
    const direita = m.pecas.filter((x) => x.sel !== "#menu-conta > summary" && x.sel !== "#hud-heroi");
    const ultimo = Math.max(...direita.map((x) => x.r));
    ok(m.barra - ultimo <= 8, `${nome} moedas e sino encostados à direita (${Math.round(m.barra - ultimo)} px da borda)`);
    const avatar = m.pecas.find((x) => x.sel === "#menu-conta > summary");
    ok(avatar && direita.every((x) => x.l > avatar.r), `${nome} avatar à esquerda`);
    if (tela === "lobby") {
      ok(m.heroiLargura > 0, `${nome} herói no HUD (${Math.round(m.heroiLargura)} px)`);
      ok(m.nome === NOME && m.cabe, `${nome} nome completo de 40 letras visível no botão`);
      const turnos = m.pecas.some((x) => x.sel === "#hud-turnos");
      if (w < 336) ok(!turnos && m.turnosNoMenu, `${nome} turnos no menu do avatar, fora da barra`);
      else ok(turnos, `${nome} turnos na barra`);
    }
    await p.screenshot({ path: `${out}/hud-${tela}-${w}.png`, clip: { x: 0, y: 0, width: w, height: 140 } });
    if (tela === "lobby") {
      // A Loja abre pelo próprio saldo do topo (o clique de sempre) e o cabeçalho dela usa o mesmo componente.
      await p.click("#abrir-loja");
      await p.waitForSelector("#loja-dialog[open]");
      await p.waitForTimeout(900);
      const par = await p.evaluate(() => {
        const ver = (el) => { const cs = getComputedStyle(el), b = getComputedStyle(el, "::before");
          return { classe: el.className, arte: b.backgroundImage, raio: cs.borderRadius, fundo: cs.backgroundImage, borda: cs.borderTopColor }; };
        const topo = [...document.querySelectorAll("#abrir-loja .moeda-saldo")].map(ver);
        const loja = ["#loja-saldo", "#loja-saldo-runas"].map((s) => ver(document.querySelector(s)));
        return { topo, loja, ajuda: document.querySelectorAll("#loja-dialog .loja-moeda-ajuda").length };
      });
      const igual = (a, c) => a.classe === c.classe && a.arte === c.arte && a.raio === c.raio && a.fundo === c.fundo && a.borda === c.borda;
      ok(par.topo.length === 2 && igual(par.topo[0], par.loja[0]) && igual(par.topo[1], par.loja[1]),
        `${nome} topo e Loja com o mesmo componente (ícone, pílula, fundo e borda iguais)`);
      ok(par.ajuda === 2, `${nome} os dois "?" da Loja continuam lá`);
      await p.screenshot({ path: `${out}/loja-${w}.png`, clip: { x: 0, y: 0, width: w, height: celular ? 160 : 140 } });
      await p.screenshot({ path: `${out}/loja-inteira-${w}.png` });
    }
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
