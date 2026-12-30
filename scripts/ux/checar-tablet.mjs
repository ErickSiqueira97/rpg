// O jogo no tablet (item 20 do testador Samuel; docs/fases/fase-tablet.md). Percorre lobby, ficha do herói, Árvore,
// missão (HUD, painéis, menu e mapa), Loja, duelos, treino, perfil e rankings e, em cada tela, mede:
//   - vazamento: a página não rola para o lado e nenhum elemento sai da janela (fora de trilho que rola de lado);
//   - corte: nenhum rótulo de botão, aba ou título cortado pela própria caixa;
//   - toque: nenhum controle à vista com menos de 44×44 px (a régua do jogo, --toque);
//   - cobertura: nenhum botão à vista coberto por outro elemento.
// Roda no tablet (768×1024 em pé, 1024×768 deitado, com toque) e nas vistas de sempre (360×640, 412×892, 1366×768),
// que são a prova de que nada regrediu; no computador (mouse) o toque não é cobrado.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-tablet.mjs [pasta-de-capturas] [vista,vista]     ex.: 768x1024,1024x768
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/tablet";
const PRAZO = 45000;
const TODAS = [[768, 1024, true], [1024, 768, true], [360, 640, true], [412, 892, true], [1366, 768, false]];
const pedidas = process.argv[3] ? process.argv[3].split(",") : null;
const VISTAS = TODAS.filter(([w, h]) => !pedidas || pedidas.includes(`${w}x${h}`));
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}

// Roda na página. `raiz`: a janela da frente (dialog, Árvore) ou nada, para a página inteira.
function medir({ raiz, toque }) {
  const base = (raiz && [...document.querySelectorAll(raiz)].find((e) => e.checkVisibility())) || document.body;
  const nome = (e) => (e.id ? "#" + e.id : e.tagName.toLowerCase() + "." + String(e.className.baseVal ?? e.className).trim().split(/\s+/).slice(0, 2).join("."))
    + " «" + (e.getAttribute("aria-label") || e.textContent || "").trim().replace(/\s+/g, " ").slice(0, 28) + "»";
  const vis = (e) => { if (!e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) || e.closest(".visually-hidden")) return false;
    const r = e.getBoundingClientRect(); return r.width > 2 && r.height > 2; };
  // Quem rola ou recorta de lado de propósito (trilho do carrossel, mapa, teia) não vaza a página.
  const preso = (e) => { for (let n = e.parentElement; n && n !== document.documentElement; n = n.parentElement) {
    if (n === document.body) return false; if (/auto|scroll|hidden|clip/.test(getComputedStyle(n).overflowX)) return true; } return false; };
  const todos = [...base.querySelectorAll("*")].filter((e) => !e.closest("svg") || e.tagName === "svg").filter(vis);
  const vaza = todos.filter((e) => { const r = e.getBoundingClientRect(); return (r.right > innerWidth + 1 || r.left < -1) && !preso(e); }).map(nome);
  const rotulos = "button, a[href], summary, [role=tab], h1, h2, h3, h4, label, .botao-selo, .botao-contorno";
  // Só o texto conta (a arte do cartão sangra de propósito). O Range mede o texto inteiro, mesmo com reticências, e
  // pega também a aba centrada que vaza dos dois lados sem mexer no scrollWidth. Nome de jogador no ranking fica fora:
  // tem tamanho livre e as reticências são de propósito.
  const cortado = todos.filter((e) => e.matches(rotulos) && e.textContent.trim() && !e.closest(".mp-svg, .rk-podio-botao, .rk-linha-botao")).filter((e) => {
    const r = e.getBoundingClientRect(), g = document.createRange(), w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (!n.textContent.trim() || !vis(n.parentElement) || getComputedStyle(n.parentElement).position === "absolute" || parseFloat(getComputedStyle(n.parentElement).fontSize) === 0) continue;
      const c = getComputedStyle(n.parentElement).overflowX === "visible" ? r : n.parentElement.getBoundingClientRect();
      g.selectNodeContents(n); const q = g.getBoundingClientRect();
      if (q.width && (q.left < c.left - 1.5 || q.right > c.right + 1.5)) return true;
    }
    return false; }).map(nome);
  const controles = todos.filter((e) => e.matches("button, a[href], summary, select, textarea, input, [role=button], [role=tab]") && !e.disabled);
  // Caixa de marcar conta o rótulo em volta; link no meio de texto corrido fica fora (WCAG 2.5.8, exceção "inline").
  const area = (e) => (e.matches("input[type=checkbox], input[type=radio], input[type=file]") && e.closest("label") || e).getBoundingClientRect();
  const pequeno = !toque ? [] : controles.filter((e) => !(e.tagName === "A" && getComputedStyle(e).display === "inline")).filter((e) => {
    const r = area(e); return r.width < 43.5 || r.height < 43.5; }).map((e) => { const r = area(e); return `${nome(e)} ${Math.round(r.width)}×${Math.round(r.height)}`; });
  const coberto = controles.filter((e) => { const r = e.getBoundingClientRect(); const x = r.x + r.width / 2, y = r.y + r.height / 2;
    if (x < 0 || y < 0 || x > innerWidth || y > innerHeight || e.matches("input")) return false;
    if (e.closest("[inert], [aria-hidden=true]")) return false;
    // Rolado para fora da própria coluna, ou por baixo da barra de navegação presa no pé: basta rolar, não é cobertura.
    for (let n = e.parentElement; n && n !== document.body; n = n.parentElement) { const q = n.getBoundingClientRect();
      if (/auto|scroll/.test(getComputedStyle(n).overflowY) && (y < q.top || y > q.bottom)) return false; }
    const t = document.elementFromPoint(x, y); if (t && t.closest(".lobby-nav") && getComputedStyle(t.closest(".lobby-nav")).position === "fixed") return false;
    if (t && getComputedStyle(t.closest("#acao, .topo, .hud-missao") || document.body).position === "sticky") return false;
    return t && t !== e && !e.contains(t) && !t.contains(e); })
    .map((e) => { const r = e.getBoundingClientRect(); return nome(e) + " por " + nome(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); });
  const minusculo = todos.filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) 
    && parseFloat(getComputedStyle(e).fontSize) > 0 && parseFloat(getComputedStyle(e).fontSize) < 12)  // 0 = rótulo só de leitor de tela atrás do ícone
    .map((e) => `${nome(e)} ${getComputedStyle(e).fontSize}`);
  const uni = (l) => [...new Set(l)];
  return { pagina: document.documentElement.scrollWidth - innerWidth, achou: base !== document.body || !raiz,
    vaza: uni(vaza), cortado: uni(cortado), pequeno: uni(pequeno), coberto: uni(coberto), minusculo: uni(minusculo) };
}

// Uma linha só: quantas alturas diferentes têm os itens à vista.
const linhas = (sel) => new Set([...document.querySelectorAll(sel)].filter((e) => e.checkVisibility()).map((e) => Math.round(e.getBoundingClientRect().top))).size;

const ATRIB = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
// Toques pequenos (e o rótulo de dois espaços do boneco em 360) que o celular já tinha antes desta frente (fora do escopo do tablet, listados para a mesa em
// docs/fases/fase-tablet.md): só avisam, e só no celular. No tablet são falha.
const DIVIDA_CELULAR = /\.arv-chip|\.inv-filtro|\.carrossel-bolinha/;
const CORTE_CELULAR = /\.inv-espaco/;
const relatorio = {};
async function vista(b, [w, h, toque]) {
  const tag = `${w}x${h}`;
  const { token } = await api("/api/cadastro", { usuario: "tab" + w + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
  const ficha = await api("/api/personagens", { nome: "Aurelianna", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol", atributos: ATRIB }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true, pularAnimacao: true, ritmoMesa: "rapido" }, token);
  const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
  ok(Boolean(token && ficha.id && saga.id), `${tag} semente: conta, heróis e saga`);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: toque, hasTouch: toque, reducedMotion: "reduce" });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const nova = async () => {
    const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
    p.on("pageerror", (e) => ok(false, `${tag} erro de página: ${e.message}`));
    await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
    await p.waitForFunction(() => typeof abrirSaga === "function" && document.querySelector("#lobby")?.hidden === false);
    await p.waitForTimeout(1200);
    return p;
  };
  const clicar = (p, sel) => p.evaluate((s) => { const e = [...document.querySelectorAll(s)].find((x) => x.checkVisibility()) || document.querySelector(s); if (e) e.click(); return Boolean(e); }, sel);
  const fechar = (p) => p.evaluate(() => document.querySelectorAll("dialog[open]").forEach((d) => d.close()));
  const tela = async (p, nome, { espera, raiz, cheia = false } = {}) => {
    if (espera) await p.waitForFunction((s) => [...document.querySelectorAll(s)].some((e) => e.checkVisibility()), espera, { timeout: 15000 }).catch(() => ok(false, `${tag} ${nome}: ${espera} aparece`));
    await p.waitForTimeout(500);
    const m = await p.evaluate(medir, { raiz, toque });
    (relatorio[nome] ||= {})[tag] = m;
    if (raiz) ok(m.achou, `${tag} ${nome}: ${raiz} aberta`);
    const diz = (l) => (l.length ? ` — ${l.slice(0, 8).join("; ")}${l.length > 8 ? ` e mais ${l.length - 8}` : ""}` : "");
    ok(m.pagina <= 1 && !m.vaza.length, `${tag} ${nome}: nada vaza para o lado (${m.pagina})${diz(m.vaza)}`);
    const cortes = w <= 640 ? m.cortado.filter((x) => CORTE_CELULAR.test(x)) : [];
    m.cortado = m.cortado.filter((x) => !cortes.includes(x));
    if (cortes.length) console.log(`AVISO ${tag} ${nome}: rótulo cortado que já existia no celular${diz(cortes)}`);
    ok(!m.cortado.length, `${tag} ${nome}: nenhum rótulo cortado${diz(m.cortado)}`);
    const antigos = w <= 640 ? m.pequeno.filter((x) => DIVIDA_CELULAR.test(x)) : [];
    m.pequeno = m.pequeno.filter((x) => !antigos.includes(x));
    if (antigos.length) console.log(`AVISO ${tag} ${nome}: toque < 44 px que já existia no celular${diz(antigos)}`);
    if (toque) ok(!m.pequeno.length, `${tag} ${nome}: toque ≥ 44 px${diz(m.pequeno)}`);
    ok(!m.coberto.length, `${tag} ${nome}: nenhum botão coberto${diz(m.coberto)}`);
    ok(!m.minusculo.length, `${tag} ${nome}: nenhum texto abaixo de 12 px${diz(m.minusculo)}`);
    await p.screenshot({ path: `${out}/${nome.replace(/\W+/g, "-")}-${tag}.png`, fullPage: cheia });
  };
  const cidade = async () => {
    const p = await nova();
    await tela(p, "lobby", { espera: "#tela-herois", cheia: true });
    ok(await p.evaluate(linhas, "#lobby .lobby-abas [role=tab]") === 1, `${tag} lobby: a navegação cabe numa linha`);
    await p.evaluate(() => window.rpgAbrirTelaHeroi?.(true));
    await clicar(p, "#hub-tab-mochila");
    await tela(p, "heroi-mochila", { espera: "#hub", cheia: true });
    await clicar(p, "#hub-perfil");
    await tela(p, "heroi-perfil", { espera: "dialog[open]", raiz: "dialog[open]" });
    await fechar(p);
    await clicar(p, "#hub-tab-tecnicas");
    await tela(p, "arvore", { espera: "#tecnicas-hub .arv-no[data-no]", raiz: "[data-arvore-cheia]" });
    // O nó mais perto do meio do palco, tocado de verdade (a teia escuta o ponteiro, não o click solto).
    const no = await p.evaluate(() => { const c = document.querySelector("#tecnicas-hub .arv-palco").getBoundingClientRect(); const mx = c.x + c.width / 2, my = c.y + c.height / 2;
      return [...document.querySelectorAll("#tecnicas-hub .arv-no[data-no]")].map((e) => { const r = e.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + Math.min(r.height, r.width) / 2 }; })
        .sort((a, b) => Math.hypot(a.x - mx, a.y - my) - Math.hypot(b.x - mx, b.y - my))[0]; });
    if (toque) await p.touchscreen.tap(no.x, no.y); else await p.mouse.click(no.x, no.y);
    await tela(p, "arvore-carta", { espera: "#tecnicas-hub .arv-carta:not([data-vazia])", raiz: "[data-arvore-cheia]" });
    await clicar(p, "#hub-painel-tecnicas .arv-fechar");
    await p.evaluate(() => window.rpgAbrirTelaHeroi?.(false));
    for (const v of ["jogar", "andamento", "salas"]) {
      await clicar(p, "#tela-tab-aventuras"); await clicar(p, "#aventuras-vista-" + v);
      await tela(p, "aventuras-" + v, { espera: "#tela-aventuras", cheia: true });
    }
    for (const a of ["mesa", "equipamentos", "pocoes", "pergaminhos", "aventura", "servicos", "diamantes"]) {
      if (a === "mesa") await clicar(p, "#tela-tab-loja");
      await clicar(p, "#loja-tab-" + a);
      await tela(p, "loja-" + a, { espera: "#loja-dialog", cheia: true });
      if (a === "mesa" && w > 640) ok(await p.evaluate(linhas, "#loja-dialog .loja-abas [role=tab]") === 1, `${tag} loja: as 7 abas numa linha`);
    }
    await clicar(p, "#tela-tab-rankings");
    await tela(p, "rankings", { espera: "#tela-rankings .rk-abas", cheia: true });
    await clicar(p, "#rk-aba-nivel");
    await tela(p, "rankings-nivel", { espera: "#tela-rankings .rk-lista-cabeca, #tela-rankings .rk-podio", cheia: true });
    await clicar(p, ".rk-podio-voce .rk-podio-botao, .rk-linha-voce .rk-linha-botao");
    await tela(p, "rankings-perfil", { espera: "dialog.rk-perfil[open]", raiz: "dialog.rk-perfil[open]" });
    await fechar(p); await p.close();
  };
  const outros = async () => {
    const p = await nova();
    await p.evaluate(() => document.querySelector("#abrir-perfil").click());
    await tela(p, "perfil", { espera: "#perfil-dialog[open]", raiz: "#perfil-dialog" });
    for (const a of ["bestiario", "editar"]) { await clicar(p, "#perfil-tab-" + a); await tela(p, "perfil-" + a, { raiz: "#perfil-dialog" }); }
    await fechar(p);
    await clicar(p, "#tela-tab-duelos");
    await tela(p, "duelos", { espera: "#tela-duelos", cheia: true });
    await clicar(p, "#duelos-modo-treino");
    await p.waitForFunction(() => !document.querySelector("#treinar").disabled);
    await tela(p, "treino-escolha", { espera: "#treinar", cheia: true });
    for (let i = 0; i < 4; i++) {  // logo depois da carga o clique pode se perder
      await clicar(p, "#treinar");
      if (await p.waitForFunction(() => !document.querySelector("#duelo").hidden, null, { timeout: 8000 }).then(() => true, () => false)) break;
    }
    // O instrutor pode ganhar a iniciativa e o dado do herói pede "Lançar": toca nele enquanto espera as cartas.
    await p.waitForFunction(() => { [...document.querySelectorAll("#duelo-log .mesa-jogo-lancar")].find((x) => x.checkVisibility())?.click();
      return document.querySelector("#duelo-atalhos .atalho:not([disabled])")?.checkVisibility(); }, null, { polling: 300 }).catch(() => ok(false, `${tag} treino: as cartas do herói aparecem`));
    await tela(p, "treino", { espera: "#duelo" });
    await p.close();
  };
  const missao = async () => {
    const p = await nova();
    await p.evaluate((id) => abrirSaga(id), saga.id);
    await p.waitForFunction(() => document.querySelector("#hud-missao")?.checkVisibility());
    await p.waitForTimeout(1200);
    await tela(p, "missao", { espera: "#jogo" });
    await p.evaluate(() => { const m = structuredClone(mundoAtual);
      m.inimigos = [{ nome: "Lobo das Dunas", vida: 7, vidaMax: 12, ca: 12, ativo: true }, { nome: "Corvo de Cinza", vida: 5, vidaMax: 5, ativo: true }];
      m.iniciativa = { ativa: true, rodada: 2, vez: "heroi", ordem: [{ chave: "lobo", nome: "Lobo das Dunas", valor: 18, d20: 15, mod: 3 }, { chave: "heroi", nome: "Aurelianna", heroi: true, valor: 14, d20: 12, mod: 2 }, { chave: "corvo", nome: "Corvo de Cinza", valor: 9, d20: 8, mod: 1 }] };
      atualizarCena(m, ""); });
    await tela(p, "missao-combate", { espera: "#hud-contexto" });
    if (w > 640 && w < 960) ok(await p.evaluate(() => { const c = document.querySelector("#jogo .coluna-log"); return c.scrollHeight <= c.clientHeight + 1; }),
      `${tag} missao-combate: a cena cabe sem rolar, com o objetivo e as abas à vista`);
    if (w >= 960) ok(await p.evaluate(linhas, "#jogo .coluna-painel [role=tab]") === 1, `${tag} missao-combate: as 4 abas do painel numa linha`);
    await p.evaluate(() => { const m = structuredClone(mundoAtual); m.inimigos = []; m.iniciativa = null; atualizarCena(m, ""); });
    await clicar(p, "#hud-missao .hud-missao-mais");
    await tela(p, "missao-menu", { espera: "#hud-menu[open]", raiz: "#hud-menu" });
    await fechar(p);
    // Abaixo de 960 px o painel da missão mora numa folha; acima, na coluna ao lado.
    for (const a of ["inventario", "diario"]) {
      await p.evaluate((x) => { const f = document.querySelector(`#jogo .jogo-folha-botao[data-folha-aba="tab-${x}"]`); (f && f.checkVisibility() ? f : document.querySelector("#tab-" + x)).click(); }, a);
      await tela(p, "missao-" + a, { espera: "#jogo .coluna-painel", raiz: w < 960 ? "#jogo .coluna-painel" : undefined });
    }
    await p.evaluate(() => { const f = document.querySelector("#jogo .folha-fechar"); if (f && f.checkVisibility()) f.click(); document.querySelector("#tab-missao").click(); });
    await p.evaluate(() => (innerWidth < 960 ? document.querySelector("#missao-mapa-tela") : document.querySelector("#missao-mapa .mp-expandir"))?.click());
    await tela(p, "missao-mapa", { espera: "dialog.mp-tela-cheia[open]", raiz: "dialog.mp-tela-cheia" });
    const carta = await p.evaluate(() => document.querySelector("dialog.mp-tela-cheia .mp-quadro").getBoundingClientRect().width / innerWidth);
    ok(carta >= (w > h ? 0.55 : 0.9), `${tag} missao-mapa: a carta usa a largura da tela (${Math.round(carta * 100)}%)`);
    await fechar(p);
    // Fora da cidade a Loja é janela modal, mais estreita que a tela.
    await p.evaluate(() => abrirLoja());
    await tela(p, "missao-loja", { espera: "#loja-dialog[open]", raiz: "#loja-dialog" });
    await p.close();
  };
  const r = await Promise.allSettled([cidade(), outros(), missao()]);
  r.forEach((x) => { if (x.status === "rejected") ok(false, `${tag} roteiro parou: ${x.reason.message.split("\n")[0]}`); });
  await ctx.close();
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const v of VISTAS) await vista(b, v);
await b.close();
fs.writeFileSync(`${out}/tablet-${VISTAS.map((v) => v[0]).join("-")}.json`, JSON.stringify(relatorio, null, 1) + "\n");
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
