// Ajuste 2 (20/12): o visualizador de mapa no celular. Com um mapa real de vários marcos ("A muralha de Brumal",
// aberta pela tela da missão) em 360×640, 412×892 e 1366×768, falha se:
//   (a) ao abrir, algum marco fica fora da área do mapa ou da janela, a vista não é a carta inteira (±2%) ou a área do
//       mapa não tem a proporção da carta (faixa morta em cima/embaixo ou dos lados);
//   (b) com zoom (médio e máximo) e deslizando até o extremo em cada direção, algum rótulo visível sai da área do mapa;
//   (c) os botões + / − / Enquadrar não estão dentro do retângulo do mapa, ou sobrepõem a legenda ou o painel do
//       ponto (com o corpo rolado para cima e para baixo);
//   (d) a abertura não é animada (ou é animada com movimento reduzido), ou a vista do 1º quadro não é a carta inteira.
// No computador confere também o mapa embutido da aba Missão, e em todas as telas o "Abrir mapa" do detalhe de
// Aventuras (a mesma tela cheia, aberta de outro contêiner).
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=50 python -m app.main
//   NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-mapa.mjs [pasta-de-capturas]
// A semente (scripts/ux/semear_mapa.py) escreve no banco de teste: o DATABASE_PATH tem de ser o do servidor.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const repo = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..", "..");
const out = process.argv[2] || "/tmp/ux-mapa";
fs.mkdirSync(out, { recursive: true });
const semear = (nome) => JSON.parse(execFileSync(process.env.PYTHON || "python", [path.join(repo, "scripts/ux/semear_mapa.py"), BASE, nome],
  { env: { ...process.env, DATABASE_PATH: process.env.DATABASE_PATH || "/tmp/rpg-ci.sqlite" } }).toString());
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const TELAS = [[360, 640], [412, 892], [768, 1024], [1024, 768], [1366, 768]];

// Medidas dentro da página, para um mapa (raiz = o contêiner .mp).
function medir(raiz) {
  const mp = document.querySelector(raiz);
  if (!mp) return null;
  const svg = mp.querySelector(".mp-svg"), q = (e) => e && e.getBoundingClientRect();
  const area = q(svg);
  const [vx, vy, vw, vh] = svg.getAttribute("viewBox").split(" ").map(Number);
  const papel = svg.querySelector(".mp-papel");
  const W = Number(papel.getAttribute("width")), H = Number(papel.getAttribute("height"));
  const dentro = (r, a, folga = 1) => r.left >= a.left - folga && r.right <= a.right + folga && r.top >= a.top - folga && r.bottom <= a.bottom + folga;
  const corta = (a, b) => a && b && a.width > 0 && b.width > 0 && a.left < b.right - 1 && a.right > b.left + 1 && a.top < b.bottom - 1 && a.bottom > b.top + 1;
  const janela = { left: 0, top: 0, right: innerWidth, bottom: innerHeight };
  const marcos = [...svg.querySelectorAll(".mp-no[data-id] .mp-marca")].map((m) => ({ id: m.closest(".mp-no").dataset.id, r: q(m) }));
  const marcosFora = marcos.filter((m) => !dentro(m.r, area, 2) || !dentro(m.r, janela, 2)).map((m) => m.id);
  const rotulos = [...svg.querySelectorAll(".mp-no .mp-rotulo")].filter((r) => getComputedStyle(r).display !== "none" && q(r).width > 0);
  const rotulosFora = rotulos.filter((r) => !dentro(q(r), area, 1)).map((r) => r.textContent.trim().slice(0, 28));
  const zoom = q(mp.querySelector(".mp-zoom"));
  const vizinhos = [".mp-legenda", ".mp-painel"].map((s) => [s, q(mp.querySelector(s))]);
  return {
    W, H, vista: [vx, vy, vw, vh], area: [area.width, area.height].map(Math.round),
    vistaInteira: Math.abs(vx) <= W * 0.02 && Math.abs(vy) <= H * 0.02 && Math.abs(vw - W) <= W * 0.02 && Math.abs(vh - H) <= H * 0.02,
    proporcao: Math.abs(area.width / area.height - W / H) <= (W / H) * 0.02,
    areaNaJanela: dentro(area, janela, 1), marcosFora, rotulos: rotulos.length, rotulosFora,
    zoomDentro: zoom ? dentro(zoom, area, 0.5) : null,
    zoomSobre: zoom ? vizinhos.filter(([, r]) => corta(zoom, r)).map(([s]) => s) : [],
    enquadrarCortado: (() => { const e = mp.querySelector(".mp-enquadrar"); return Boolean(e && e.scrollWidth > e.clientWidth + 1); })(),
  };
}

// (b): zoom e deslize até cada extremo pelo teclado da carta (as mesmas funções dos botões e do arrastar).
async function varrerRotulos(p, raiz, tag) {
  const ruins = [];
  let vistos = 0;
  for (const passos of [2, 7]) {
    for (const [nome, tecla] of [["esquerda", "ArrowLeft"], ["direita", "ArrowRight"], ["cima", "ArrowUp"], ["baixo", "ArrowDown"]]) {
      await p.evaluate((r) => { const svg = document.querySelector(r + " .mp-svg"); svg.focus(); }, raiz);
      await p.keyboard.press("0");
      for (let i = 0; i < passos; i++) await p.keyboard.press("+");
      for (let i = 0; i < 12; i++) await p.keyboard.press(tecla);
      await p.waitForTimeout(60);
      const m = await p.evaluate(medir, raiz);
      vistos += m.rotulos;
      if (m.rotulosFora.length) ruins.push(`zoom ${passos}, ${nome}: ${m.rotulosFora.join(" | ")}`);
      if (passos === 7 && nome === "esquerda") await p.screenshot({ path: `${out}/${tag}-zoom-esquerda.png` });
    }
  }
  await p.keyboard.press("0");
  return { ruins, vistos };
}

// O mapa mostra só a dica pendente. Exercita também o marcador de conclusão da
// mesma lista, sem alterar o progresso da missão ou os dados do servidor.
async function conferirMarcos(p, tag) {
  await p.evaluate(() => abrirFolha("tab-missao"));
  const lista = p.locator("#painel-marcos");
  await lista.getByText(/^Falta:/).waitFor();
  await lista.evaluate((ul) => {
    const feito = ul.firstElementChild.cloneNode();
    feito.dataset.feito = "true";
    feito.textContent = "Guardião superado";
    ul.append(feito);
    ul.scrollIntoView({ block: "center" });
  });
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: `${out}/objetivos-${tag}.png` });

  // O ::before não tem getBoundingClientRect. Mede a borda real pelo Chromium.
  const cdp = await p.context().newCDPSession(p);
  const { root } = await cdp.send("DOM.getDocument");
  const { nodeIds } = await cdp.send("DOM.querySelectorAll", { nodeId: root.nodeId, selector: "#painel-marcos li" });
  const itens = await lista.locator("li").evaluateAll((linhas) => linhas.map((li) => {
    const css = getComputedStyle(li);
    const texto = document.createRange();
    texto.selectNodeContents(li);
    const linhas = texto.getClientRects();
    return { feito: li.dataset.feito, linhas: linhas.length, x: linhas[0].left,
      y: li.getBoundingClientRect().top + parseFloat(css.paddingTop) + parseFloat(css.lineHeight) / 2 };
  }));
  const vaos = [];
  for (const [i, nodeId] of nodeIds.entries()) {
    const { node } = await cdp.send("DOM.describeNode", { nodeId, depth: 1 });
    const antes = node.pseudoElements.find((e) => e.pseudoType === "before");
    const { model } = await cdp.send("DOM.getBoxModel", { backendNodeId: antes.backendNodeId });
    const desvio = (model.border[1] + model.border[5]) / 2 - itens[i].y;
    vaos.push(itens[i].x - model.border[2]);
    ok(Math.abs(desvio) <= 1, `${tag}: feito=${itens[i].feito}, ${itens[i].linhas} linha(s), desvio ${desvio.toFixed(2)} px`);
  }
  ok(itens[0].linhas > 1 && Math.min(...vaos) >= 4 && Math.max(...vaos) - Math.min(...vaos) <= 1,
    `${tag}: objetivo com quebra e espaçamento uniforme (${vaos.map((v) => v.toFixed(1))} px)`);
  await cdp.detach();
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of TELAS) {
  const tag = w + "x" + h, celular = w < 768;
  const seed = semear("uxmapa" + Date.now().toString(36) + w);
  for (const movimento of ["no-preference", "reduce"]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: movimento, isMobile: celular, hasTouch: celular });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
    const p = await ctx.newPage();
    const erros = [];
    p.on("pageerror", (e) => erros.push(e.message));
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    const retomar = await p.$("#retomar-dialog[open] [data-retomar=continuar]");
    if (retomar) { await retomar.click(); await p.waitForTimeout(800); }
    if (await p.$("#jogo[hidden]")) { await p.evaluate((id) => abrirSaga(id), seed.saga); await p.waitForTimeout(1500); }
    await p.evaluate(() => { for (const s of ["#tutorial-dica-pular", "#dicas-primeiro-turno-ok"]) { const e = document.querySelector(s); if (e && e.checkVisibility()) e.click(); } });
    await p.waitForTimeout(300);

    // Abre pela tela da missão (aba Mapa no celular; botão de expandir dos controles do mapa no computador) e mede no 1º quadro.
    const primeiro = await p.evaluate(() => new Promise((ok) => {
      (innerWidth < 960 ? document.querySelector("#missao-mapa-tela") : document.querySelector("#missao-mapa .mp-expandir")).click();
      const d = document.querySelector("dialog.mp-tela-cheia");
      const vb = d && d.querySelector(".mp-svg").getAttribute("viewBox");
      ok({ vb, animacao: d ? getComputedStyle(d).animationName : "", carta: d ? getComputedStyle(d.querySelector(".mp-quadro")).animationName : "" });
    }));
    if (movimento === "reduce") {
      ok(primeiro.animacao === "none" && primeiro.carta === "none", `${tag} movimento reduzido: o mapa abre parado (${primeiro.animacao}, ${primeiro.carta})`);
      await p.click(".mp-tela-fechar");
      if (celular) await conferirMarcos(p, tag);
      await ctx.close();
      continue;
    }
    ok(primeiro.animacao === "mp-abre" && primeiro.carta === "mp-carta-entra", `${tag}: o mapa abre animado (${primeiro.animacao}, ${primeiro.carta})`);
    const [vx, vy, vw, vh] = (primeiro.vb || "").split(" ").map(Number);
    ok(Math.abs(vx) < 20 && Math.abs(vy) < 14 && Math.abs(vw - 1000) < 20 && Math.abs(vh - 700) < 14, `${tag}: já no 1º quadro a vista é a carta inteira (${primeiro.vb})`);
    await p.waitForTimeout(900);
    const raiz = "dialog.mp-tela-cheia .mp";
    const a = await p.evaluate(medir, raiz);
    ok(a && a.vistaInteira && a.proporcao && a.areaNaJanela, `${tag} (a): abre com a carta inteira, sem faixa morta (vista ${a?.vista.map(Math.round).join(" ")}, área ${a?.area.join("×")}, carta ${a?.W}×${a?.H})`);
    ok(a && !a.marcosFora.length, `${tag} (a): todos os marcos à vista na abertura${a?.marcosFora.length ? " (fora: " + a.marcosFora.join(", ") + ")" : ""}`);
    ok(a && !a.rotulosFora.length, `${tag} (b): nenhum rótulo fora do mapa na abertura${a?.rotulosFora.length ? " (" + a.rotulosFora.join(" | ") + ")" : ""}`);
    ok(a && a.zoomDentro && !a.zoomSobre.length && !a.enquadrarCortado, `${tag} (c): + / − / Enquadrar dentro do mapa, sem cobrir a legenda nem o painel${a?.zoomSobre.length ? " (cobre " + a.zoomSobre.join(", ") + ")" : ""}`);
    ok(!(await p.$("dialog.mp-tela-cheia .mp-detalhes")) && !(await p.$("dialog.mp-tela-cheia .mp-fechar")), `${tag}: sem "Ver como lista" e sem X no painel do ponto (um X só, o do mapa)`);
    // (c) com o corpo da tela cheia rolado até embaixo.
    await p.evaluate(() => { const c = document.querySelector(".mp-tela-corpo"); c.scrollTop = c.scrollHeight; });
    await p.waitForTimeout(150);
    const rolado = await p.evaluate(medir, raiz);
    ok(rolado && rolado.zoomDentro && !rolado.zoomSobre.length, `${tag} (c): rolado até embaixo, os controles continuam no mapa${rolado?.zoomSobre.length ? " (cobre " + rolado.zoomSobre.join(", ") + ")" : ""}`);
    await p.evaluate(() => { document.querySelector(".mp-tela-corpo").scrollTop = 0; });
    await p.screenshot({ path: `${out}/tela-cheia-${tag}.png` });
    const varre = await varrerRotulos(p, "dialog.mp-tela-cheia .mp", "tela-cheia-" + tag);
    ok(!varre.ruins.length && varre.vistos > 0, `${tag} (b): zoom 2 e máximo, deslize ao extremo nas 4 direções: nenhum rótulo fora do mapa (${varre.vistos} rótulos medidos)${varre.ruins.length ? " — " + varre.ruins.join("; ") : ""}`);
    // Um toque no "+" e depois "Enquadrar" volta à carta inteira.
    await p.click("dialog.mp-tela-cheia .mp-zoom-botao[aria-label=Aproximar]");
    await p.click("dialog.mp-tela-cheia .mp-enquadrar");
    await p.waitForTimeout(100);
    const enq = await p.evaluate(medir, raiz);
    ok(enq && enq.vistaInteira, `${tag}: "Enquadrar" volta à carta inteira (${enq?.vista.map(Math.round).join(" ")})`);
    await p.click(".mp-tela-fechar"); await p.waitForTimeout(400);

    // De 960 px para cima: o mapa embutido na aba Missão (no tablet em pé o painel mora na folha, fechada aqui).
    if (w >= 960) {
      await p.evaluate(() => document.querySelector("#missao-mapa").scrollIntoView({ block: "center" }));
      await p.waitForTimeout(300);
      const e = await p.evaluate(medir, "#missao-mapa.mp");
      ok(e && e.vistaInteira && e.proporcao && !e.marcosFora.length && !e.rotulosFora.length, `${tag} embutido: carta inteira, todos os marcos e rótulos dentro (área ${e?.area.join("×")})`);
      ok(e && e.zoomDentro && !e.zoomSobre.length, `${tag} embutido: os controles dentro do mapa${e?.zoomSobre.length ? " (cobre " + e.zoomSobre.join(", ") + ")" : ""}`);
      ok(!(await p.$("#missao-mapa .mp-detalhes")) && !!(await p.$("#missao-mapa .mp-expandir")), `${tag} embutido: sem "Ver como lista"; a tela cheia abre pelo botão de expandir do mapa`);
      const ve = await varrerRotulos(p, "#missao-mapa.mp", "embutido-" + tag);
      ok(!ve.ruins.length && ve.vistos > 0, `${tag} embutido (b): nenhum rótulo fora do mapa com zoom e deslize (${ve.vistos} medidos)${ve.ruins.length ? " — " + ve.ruins.join("; ") : ""}`);
      await p.screenshot({ path: `${out}/embutido-${tag}.png` });
    }

    // O mesmo diálogo aberto do detalhe de Aventuras (outro contêiner): carta inteira e controles no lugar.
    await p.evaluate(() => document.querySelector("#inicio")?.click()); await p.waitForTimeout(1200);
    await p.evaluate(() => { if (typeof irParaAventuras === "function") irParaAventuras("missao-muralha-de-brumal", "todas"); });
    await p.waitForFunction(() => [...document.querySelectorAll(":is(#aventura-bloco, #aventura-janela[open]) .mp-abrir")].some((x) => x.checkVisibility()), null, { timeout: 8000 }).catch(() => {});
    const abriu = await p.evaluate(() => { const x = [...document.querySelectorAll(":is(#aventura-bloco, #aventura-janela[open]) .mp-abrir")].find((y) => y.checkVisibility()); if (x) x.click(); return Boolean(x); });
    if (abriu) {
      await p.waitForTimeout(900);
      const av = await p.evaluate(medir, raiz);
      ok(av && av.vistaInteira && av.proporcao && !av.marcosFora.length && !av.rotulosFora.length && av.zoomDentro && !av.zoomSobre.length,
        `${tag} Aventuras: "Abrir mapa" abre a carta inteira, rótulos e controles dentro (área ${av?.area.join("×")})`);
      await p.screenshot({ path: `${out}/aventuras-${tag}.png` });
      await p.click(".mp-tela-fechar"); await p.waitForTimeout(300);
    } else {
      ok(false, `${tag} Aventuras: o detalhe da missão não mostrou "Abrir mapa"`);
    }
    ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.join(" | ") + ")" : ""}`);
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
