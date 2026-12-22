// Topo sem moedas (22/12/2026, QA do Erick no computador): o #383 tinha virado os saldos em placas-botão
// no canto superior direito e ele mandou REMOVER. Em 320, 360, 390 e 412 px de largura (e 1366 e 1440 no
// computador), com um herói de nome de 40 letras, no lobby, no saguão da Campanha e na aventura:
//   - NÃO existe botão de moedas nem chip de turnos no documento (#abrir-loja, #hud-diamantes, #hud-runas,
//     #hud-turnos fora da página) — os saldos moram no título da Loja;
//   - nenhum elemento da barra de cima (avatar, herói, sino) se sobrepõe a outro;
//   - tudo cabe na largura da tela e a página não rola de lado;
//   - o nome do herói corta com reticências e ocupa no máximo 35% da largura no celular;
//   - o sino fica encostado à direita, o avatar à esquerda, todos na mesma linha (centro a ±2 px);
//   - os turnos do dia aparecem no menu do avatar (#menu-conta-plano) em qualquer largura.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-hud.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/hud";
const LARGURAS = [320, 360, 390, 412, 1366, 1440];
const NOME = "Aurelianna Valquíria de Montenegro Silva"; // 40 letras, o máximo do formulário
const AUSENTES = ["#abrir-loja", "#hud-diamantes", "#hud-runas", "#hud-runas-chip", "#hud-turnos", "#hud-turnos-valor"];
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
function medir(ausentes) {
  const barra = document.querySelector("body > .barra-superior");
  const pecas = ["#menu-conta > summary", "#hud-heroi", "#avisos > summary"]
    .map((sel) => ({ sel, el: document.querySelector(sel) }))
    .filter(({ el }) => el && el.checkVisibility() && el.getBoundingClientRect().width > 0)
    .map(({ sel, el }) => { const r = el.getBoundingClientRect(); return { sel, l: r.left, r: r.right, t: r.top, b: r.bottom, meio: (r.top + r.bottom) / 2 }; });
  const nome = document.querySelector("#hud-heroi-nome");
  const heroi = document.querySelector("#hud-heroi");
  return {
    pecas,
    presentes: ausentes.filter((sel) => document.querySelector(sel)),
    vw: innerWidth, sw: document.documentElement.scrollWidth,
    barra: barra.getBoundingClientRect().right,
    heroiLargura: heroi && heroi.checkVisibility() ? heroi.getBoundingClientRect().width : 0,
    nomeCorta: nome ? getComputedStyle(nome).textOverflow === "ellipsis" && nome.scrollWidth > nome.clientWidth : null,
    turnosNoMenu: (document.querySelector("#menu-conta-plano").textContent || "").length > 0,
  };
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const w of LARGURAS) {
  const celular = w < 768;
  for (const tela of ["lobby", "saguao", "jogo"]) {
    const ctx = await b.newContext({ viewport: { width: w, height: celular ? 740 : 900 }, isMobile: celular, hasTouch: celular });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    if (tela === "saguao" && grupo.id) await p.evaluate((id) => window.rpgGrupo.abrir(id), grupo.id);
    if (tela === "jogo") await p.evaluate((id) => abrirSaga(id), saga.id);
    await p.waitForTimeout(1200);
    const m = await p.evaluate(medir, AUSENTES);
    const nome = `${w}px ${tela}:`;
    const sobre = [];
    for (let i = 0; i < m.pecas.length; i++) for (let j = i + 1; j < m.pecas.length; j++) {
      const a = m.pecas[i], c = m.pecas[j];
      if (Math.min(a.r, c.r) - Math.max(a.l, c.l) > 0.5 && Math.min(a.b, c.b) - Math.max(a.t, c.t) > 0.5) sobre.push(`${a.sel} × ${c.sel}`);
    }
    ok(m.presentes.length === 0, `${nome} sem moedas e sem chip de turnos no topo${m.presentes.length ? " (achou: " + m.presentes.join(", ") + ")" : ""}`);
    ok(sobre.length === 0, `${nome} nenhum elemento do HUD sobre outro${sobre.length ? " (" + sobre.join(", ") + ")" : ""}`);
    ok(m.pecas.every((x) => x.l >= 0 && x.r <= m.vw) && m.sw <= m.vw, `${nome} tudo dentro da tela (${m.sw} ≤ ${m.vw})`);
    const meios = m.pecas.map((x) => x.meio);
    ok(Math.max(...meios) - Math.min(...meios) <= 2, `${nome} uma linha só (centros ${Math.round(Math.min(...meios))}–${Math.round(Math.max(...meios))})`);
    const avatar = m.pecas.find((x) => x.sel === "#menu-conta > summary");
    const sino = m.pecas.find((x) => x.sel === "#avisos > summary");
    ok(avatar && m.pecas.every((x) => x === avatar || x.l > avatar.r - 0.5), `${nome} avatar à esquerda`);
    if (tela === "lobby") {
      ok(sino && m.barra - sino.r <= 8, `${nome} sino encostado à direita (${sino ? Math.round(m.barra - sino.r) : "?"} px da borda)`);
      ok(m.heroiLargura > 0, `${nome} herói no HUD (${Math.round(m.heroiLargura)} px)`);
      if (celular) ok(m.heroiLargura <= w * 0.35 + 1, `${nome} herói ≤ 35% da largura (${Math.round(m.heroiLargura / w * 100)}%)`);
      ok(m.nomeCorta === true, `${nome} nome de 40 letras corta com reticências`);
      ok(m.turnosNoMenu, `${nome} turnos do dia no menu do avatar`);
    }
    await p.screenshot({ path: `${out}/hud-${tela}-${w}.png`, clip: { x: 0, y: 0, width: w, height: 90 } });
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
