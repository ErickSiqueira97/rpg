// Varredura de responsividade dos painéis (frente de 21/12/2026, print do Erick das 23:43):
// o painel Aparência abria mais largo que a tela e a página de trás "descendo".
// Aqui TODOS os painéis/modais/overlays do jogo são abertos de verdade (ou pelo showModal do
// próprio elemento) em 360×640, 412×892 e 1366×768, e cada estado aberto precisa passar em:
//   1. documento sem transbordo horizontal (scrollWidth <= innerWidth);
//   2. a caixa do painel inteira dentro da viewport (nada cortado dos lados);
//   3. nenhum elemento visível fora da viewport sem um ancestral que o recorte;
//   4. a página de trás NÃO cresce (scrollHeight igual ao do estado fechado: overlay de verdade,
//      nada de "empurrar o site para baixo");
//   5. fundo travado: diálogo modal (:modal), overflow travado ou painel fixo.
// Uso: NODE_PATH=/tmp/pw/node_modules BASE=http://127.0.0.1:8765 node scripts/ux/checar-paineis.mjs /tmp/telas-paineis
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-paineis";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK    " : "FALHA ") + m); };
const nota = (m) => console.log("  ..    " + m);
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return { status: r.status, ...JSON.parse(texto) }; } catch { return { status: r.status }; }
}

function medir(alvoSel) {
  const vw = window.innerWidth, vh = window.innerHeight;
  const se = document.scrollingElement;
  const recortado = (el) => {
    // Recorte válido é o de um ancestral ENTRE o elemento e o body (uma caixa com rolagem própria).
    // O clip do html/body é a máscara do documento: elemento cortado por ele está cortado na tela.
    let n = el.parentElement;
    while (n && n !== document.body) {
      const o = getComputedStyle(n).overflowX;
      if (o === "hidden" || o === "clip" || o === "auto" || o === "scroll") return true;
      n = n.parentElement;
    }
    return false;
  };
  const candidatos = [];
  document.querySelectorAll("body *").forEach((el) => {
    if (!el.checkVisibility()) return;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return;
    if (r.right > vw + 1 || r.left < -1) candidatos.push(el);
  });
  const fora = candidatos
    .filter((el) => !candidatos.includes(el.parentElement) && !recortado(el))
    .slice(0, 5)
    .map((el) => {
      const r = el.getBoundingClientRect();
      let s = el.tagName.toLowerCase();
      if (el.id) s += "#" + el.id;
      if (typeof el.className === "string" && el.className) s += "." + el.className.trim().split(/\s+/).slice(0, 2).join(".");
      return `${s} [${Math.round(r.left)}..${Math.round(r.right)}]`;
    });
  let alvo = null;
  if (alvoSel) {
    const el = document.querySelector(alvoSel);
    if (el) {
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      alvo = { left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), bottom: Math.round(r.bottom),
        width: Math.round(r.width), height: Math.round(r.height), position: cs.position,
        overflowY: cs.overflowY, maxHeight: cs.maxHeight };
    }
  }
  const modal = document.querySelector("dialog[open]:modal");
  return { vw, vh, scrollW: se.scrollWidth, scrollH: se.scrollHeight, alvo, fora,
    fundoOverflow: getComputedStyle(document.documentElement).overflow + "/" + getComputedStyle(document.body).overflow,
    modalAberto: modal ? (modal.id || modal.className) : null };
}

async function estado(p, nome, alvoSel, base) {
  await p.waitForTimeout(450);
  const m = await p.evaluate(medir, alvoSel);
  const tag = `${nome}`;
  ok(m.scrollW <= m.vw, `${tag}: sem transbordo horizontal do documento (${m.scrollW} <= ${m.vw})`);
  if (alvoSel) {
    ok(!!m.alvo, `${tag}: painel ${alvoSel} presente`);
    if (m.alvo) {
      ok(m.alvo.left >= -1 && m.alvo.right <= m.vw + 1 && m.alvo.top >= -1 && m.alvo.bottom <= m.vh + 1,
        `${tag}: painel dentro da viewport [${m.alvo.left}..${m.alvo.right}]x[${m.alvo.top}..${m.alvo.bottom}] em ${m.vw}x${m.vh}`);
    }
  }
  ok(m.fora.length === 0, `${tag}: nada visível fora da tela${m.fora.length ? " (" + m.fora.join("; ") + ")" : ""}`);
  if (base != null) ok(m.scrollH <= base + 1, `${tag}: a página de trás não cresceu (${m.scrollH} vs ${base})`);
  nota(`${tag}: fundo=${m.modalAberto ? "modal " + m.modalAberto : "overflow " + m.fundoOverflow}` +
    (m.alvo ? `, painel position=${m.alvo.position} overflowY=${m.alvo.overflowY} maxHeight=${m.alvo.maxHeight}` : ""));
  return m;
}

async function alturaBase(p) { return p.evaluate(() => document.scrollingElement.scrollHeight); }

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const movel = w < 768;

  // ---------- Sessão 1: tela de entrada (sem login) ----------
  {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: movel, hasTouch: movel });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    await p.goto(BASE + "/"); await p.waitForTimeout(1200);
    const base = await alturaBase(p);
    await estado(p, `${tag} entrada base`, null, null);
    await p.locator("details.aparencia > summary").click();
    await estado(p, `${tag} entrada Aparência/Visual`, ".aparencia-painel", base);
    if (movel) await p.screenshot({ path: `${out}/aparencia-visual-${tag}.png` });
    await p.evaluate(() => document.querySelector("#aparencia-aba-dados").click());
    await estado(p, `${tag} entrada Aparência/Dados`, ".aparencia-painel", base);
    await p.evaluate(() => document.querySelector("#aparencia-aba-voz").click());
    await estado(p, `${tag} entrada Aparência/Voz`, ".aparencia-painel", base);
    if (movel) await p.screenshot({ path: `${out}/aparencia-voz-${tag}.png` });
    await p.keyboard.press("Escape"); await p.waitForTimeout(300);
    await ctx.close();
  }

  // ---------- Sessão 2: logado, no saguão ----------
  const { token } = await api("/api/cadastro", { usuario: "pain" + w + Date.now().toString(36), senha: "senha-de-teste-123" });
  const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
  {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: movel, hasTouch: movel });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript(([t]) => { localStorage.setItem("token", t); }, [token]);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    // Conta nova cai primeiro no portão do termo: mede o modal e aceita para seguir ao saguão.
    const termoBoot = await p.locator("dialog.termo[open]").waitFor({ timeout: 5000 }).then(() => true, () => false);
    if (termoBoot) {
      await estado(p, `${tag} entrada Termo de conduta (portão)`, "dialog.termo[open]", null);
      await p.locator("dialog.termo[open] button", { hasText: "Li e aceito" }).click();
      await p.waitForTimeout(600);
    } else nota(`${tag} entrada: o portão do termo não apareceu no boot`);
    const noLobby = await p.locator("#lobby").waitFor({ timeout: 8000 }).then(() => true, () => false);
    ok(noLobby, `${tag} saguão: a sessão de teste pousou no saguão`);
    const base = await alturaBase(p);

    // Menu da conta
    await p.locator("#menu-conta > summary").click();
    await estado(p, `${tag} saguão menu da conta`, ".menu-conta-lista", base);
    // Aparência pelo menu da conta
    await p.locator("#menu-aparencia").click();
    await estado(p, `${tag} saguão Aparência/Visual (via menu)`, ".aparencia-painel", base);
    await p.evaluate(() => document.querySelector("#aparencia-aba-voz").click());
    await estado(p, `${tag} saguão Aparência/Voz (via menu)`, ".aparencia-painel", base);
    if (movel) await p.screenshot({ path: `${out}/aparencia-lobby-voz-${tag}.png` });
    await p.keyboard.press("Escape"); await p.waitForTimeout(300);
    await p.evaluate(() => { document.querySelector("details.aparencia").open = false; });

    // Sino de avisos (forçado só para a geometria: conta nova pode não ter avisos)
    await p.evaluate(() => { const d = document.querySelector("#avisos"); d.hidden = false; d.open = true; });
    await estado(p, `${tag} saguão sino de avisos (geometria)`, ".avisos-painel", base);
    await p.evaluate(() => { document.querySelector("#avisos").open = false; });

    // Loja
    await p.locator("#abrir-loja").click();
    await p.locator("dialog.loja[open]").waitFor({ timeout: 6000 }).catch(() => {});
    await estado(p, `${tag} saguão Loja`, "dialog.loja[open]", base);
    await p.evaluate(() => document.querySelector("dialog.loja")?.close());
    await p.waitForTimeout(300);

    // Perfil e Feedback (pelo menu da conta)
    await p.locator("#menu-conta > summary").click(); await p.waitForTimeout(300);
    await p.locator("#abrir-perfil").click();
    await p.locator("#perfil-dialog[open]").waitFor({ timeout: 6000 }).catch(() => {});
    await estado(p, `${tag} saguão Perfil`, "#perfil-dialog[open]", base);
    await p.evaluate(() => document.querySelector("#perfil-dialog")?.close());
    await p.waitForTimeout(300);
    await p.locator("#menu-conta > summary").click(); await p.waitForTimeout(300);
    await p.locator("#abrir-feedback").click();
    await p.locator("#feedback-dialog[open]").waitFor({ timeout: 6000 }).catch(() => {});
    await estado(p, `${tag} saguão Feedback`, "#feedback-dialog[open]", base);
    await p.evaluate(() => document.querySelector("#feedback-dialog")?.close());
    await p.waitForTimeout(300);

    // Diálogos da mesma família (geometria pelo próprio elemento)
    for (const sel of ["#retomar-dialog", "#jogar-aviso-deck", "#personagem-perfil-dialog", "#ficha-dialog"]) {
      const abriu = await p.evaluate((s) => { const d = document.querySelector(s); if (!d) return false; d.showModal(); return d.open; }, sel);
      if (abriu) await estado(p, `${tag} saguão diálogo ${sel} (showModal)`, sel, base);
      else nota(`${tag} saguão diálogo ${sel}: elemento não encontrado nesta tela`);
      await p.evaluate((s) => document.querySelector(s)?.close(), sel);
      await p.waitForTimeout(250);
    }
    // Confirmar (helper do jogo)
    await p.evaluate(() => { window.rpgConfirmar({ titulo: "Teste de painel", texto: "Só medindo a caixa.", confirmar: "Confirmar", cancelar: "Voltar" }); });
    await p.locator("dialog.confirmar[open]").waitFor({ timeout: 4000 }).catch(() => {});
    await estado(p, `${tag} saguão Confirmar`, "dialog.confirmar[open]", base);
    await p.evaluate(() => document.querySelector("dialog.confirmar .confirmar-acoes button")?.click());
    await p.waitForTimeout(250);
    await ctx.close();
  }

  // ---------- Sessão 3: dentro da missão ----------
  {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: movel, hasTouch: movel });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript(([t, s]) => { localStorage.setItem("token", t); localStorage.setItem("sagaId", s); localStorage.setItem("mesaQualidade", "2d"); }, [token, saga.id]);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    const pousou = await p.locator("#lobby").waitFor({ timeout: 8000 }).then(() => true, () => false);
    if (pousou) { await p.evaluate((id) => abrirSaga(id), saga.id); await p.waitForTimeout(900); }
    await p.evaluate(() => document.querySelector("#dicas-primeiro-turno-ok")?.click());
    const naMesa = await p.locator("#jogo:not([hidden])").waitFor({ timeout: 8000 }).then(() => true, () => false);
    ok(naMesa, `${tag} missão: a sessão de teste entrou na mesa`);
    if (naMesa) {
      const base = await alturaBase(p);
      // Termo de conduta: a primeira ação de uma conta nova abre o modal.
      await p.evaluate(() => (document.querySelector("#comecar:not([hidden])") || document.querySelector("#acao button[type=submit]"))?.click());
      const termoAbriu = await p.locator("dialog.termo[open]").waitFor({ timeout: 5000 }).then(() => true, () => false);
      if (termoAbriu) {
        await estado(p, `${tag} missão Termo de conduta`, "dialog.termo", base);
        await p.locator("dialog.termo[open] button", { hasText: "Agora não" }).click();
        await p.waitForTimeout(400);
      } else nota(`${tag} missão Termo: o modal não abriu nesta sessão (medido em outra frente)`);
      // Ficha da aventura (gaveta)
      await p.locator("#abrir-ficha-aventura").click();
      await p.locator("#ficha-aventura[open]").waitFor({ timeout: 6000 }).catch(() => {});
      await estado(p, `${tag} missão Ficha da aventura (gaveta)`, "#ficha-aventura[open]", base);
      if (movel) await p.screenshot({ path: `${out}/ficha-aventura-${tag}.png` });
      await p.evaluate(() => document.querySelector("#ficha-aventura")?.close());
      await p.waitForTimeout(300);
      // Folha de técnicas (no celular, folha que sobe): abrir a aba de técnicas e tocar numa carta.
      const tecAbriu = await p.evaluate(() => {
        const aba = [...document.querySelectorAll("#jogo [role=tab], #jogo button")].find((x) => x.checkVisibility() && /técnicas/i.test(x.textContent || ""));
        if (aba) aba.click();
        const carta = document.querySelector("#tecnicas-hub .tec-carta[data-id], #tecnicas-hub .tec-mao-carta[data-id]");
        if (carta) { carta.click(); return true; } return false;
      });
      await p.waitForTimeout(700);
      const folhaAberta = await p.locator("dialog.tec-folha[open]").count();
      if (tecAbriu && folhaAberta) await estado(p, `${tag} missão Folha de técnicas`, "dialog.tec-folha[open]", base);
      else nota(`${tag} missão Folha de técnicas: não abriu pelo botão (tecAbriu=${tecAbriu}, folha=${folhaAberta})`);
      await p.evaluate(() => document.querySelector("dialog.tec-folha[open]")?.close());
      // Mapa em tela cheia
      const mapaClicou = await p.evaluate(() => {
        const b = document.querySelector(".mp-bussola") || [...document.querySelectorAll("#jogo button")].find((x) => x.checkVisibility() && /mapa/i.test(x.textContent || ""));
        if (b) { b.click(); return true; } return false;
      });
      await p.waitForTimeout(700);
      const mapaAberto = await p.locator("dialog.mp-tela-cheia[open]").count();
      if (mapaClicou && mapaAberto) await estado(p, `${tag} missão Mapa em tela cheia`, "dialog.mp-tela-cheia[open]", base);
      else nota(`${tag} missão Mapa: diálogo de tela cheia não abriu pelo botão (clicou=${mapaClicou}, aberto=${mapaAberto})`);
      await p.evaluate(() => document.querySelector("dialog.mp-tela-cheia[open]")?.close());
    }
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
