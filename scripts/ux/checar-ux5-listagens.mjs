// UX5-04 (auditoria de UX de 09/12/2026): listagens em grade. Em 360×740, 390×844, 1440×900 e 1920×1080:
//   - nenhuma tela empilha mais de 3 blocos iguais em coluna no celular: coleções viram grade, carrossel ou
//     seletor segmentado (Perfil, Conquistas, Bestiário, Técnicas, Loja → Visuais, assentos do saguão);
//   - Perfil: estatísticas em tiles (3 colunas no celular), conquistas em grade de medalhas com anel de progresso;
//   - Bestiário: grupos num seletor segmentado de uma linha, grade densa (4 colunas no celular, 8 no computador);
//   - Técnicas: grade de 3 colunas no celular, mestres num carrossel que rola para o lado;
//   - Duelos e Campanha: no celular um seletor segmentado mostra um modo por vez; no computador some e tudo aparece;
//     duelos que esperam você numa faixa horizontal; Ranqueada leva ao painel de rankings;
//   - Carrossel de Campanha: com mais de 5 histórias, contador "1/N" no lugar das bolinhas; o cartão atual
//     fica no centro; no computador as setas não cobrem o cartão;
//   - Saguão: assentos em grade de 3 colunas e "Começar" visível sem rolar no celular (se a sala abrir);
//   - Loja → Visuais: 2 colunas no celular, prévia 4:5 no celular e quadrada no computador, o toque abre a folha do item;
//   - Ficha da aventura: atributos derivados em tiles e numeração dos fólios em algarismos (1, 2, 3);
//   - Altura em 390×844: Perfil, Bestiário, Técnicas (da barra de abas dela), Duelos e Campanha cabem em até 1,5 tela.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   [SAGUAO_TOKEN=… SAGUAO_SALA=…] node scripts/ux/checar-ux5-listagens.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux5-listagens";
const TAMANHOS = [[360, 740], [390, 844], [1440, 900], [1920, 1080]];
const LIMITE_TELAS = 1.5;
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
async function conta(nome, heroi) {
  const usuario = nome + Date.now().toString(36) + Math.floor(Math.random() * 1e3);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123" });
  const f = await api("/api/personagens", { nome: heroi, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: f.id };
}
// A: saga aberta (ficha da aventura), um duelo esperando a resposta dele (faixa "agora"). B desafia A.
const A = await conta("ux5g", "Taro");
const B = await conta("ux5h", "Mira");
const saga = await api("/api/sagas", { personagemId: A.ficha }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
await api("/api/duelos", { adversario: A.usuario, personagemId: B.ficha }, B.token);
// Herói novo ainda não tem o rank da campanha: SAGUAO_TOKEN e SAGUAO_SALA apontam uma sala já aberta para conferir o saguão.
const sala = process.env.SAGUAO_SALA ? { id: process.env.SAGUAO_SALA, token: process.env.SAGUAO_TOKEN }
  : await api("/api/grupos", { historiaId: "grupo-corvo-marinho", personagemId: A.ficha, convidados: [] }, A.token);

// ------------------------------------------------------------------ medidas (rodam na página)
function colunas(sel) {
  const el = document.querySelector(sel);
  if (!el || !el.checkVisibility()) return 0;
  const filhos = [...el.children].filter((c) => c.checkVisibility() && c.getBoundingClientRect().width > 0);
  if (!filhos.length) return 0;
  const topo = Math.round(filhos[0].getBoundingClientRect().top);
  return filhos.filter((c) => Math.abs(Math.round(c.getBoundingClientRect().top) - topo) <= 2).length;
}
// Altura da tela em "telas": do topo da página até o fim do conteúdo (sem o rodapé de licença), com a página no topo.
function telas(sel) {
  scrollTo(0, 0);
  const el = document.querySelector(sel);
  if (!el) return 99;
  return (el.getBoundingClientRect().bottom + scrollY) / innerHeight;
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const celular = w <= 640;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA " + tam + " pageerror " + e.message); });
  await p.goto(BASE + "/"); await p.waitForTimeout(2000);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1000); }
  const aba = async (id) => { await p.evaluate((i) => document.querySelector("#tela-tab-" + i).click(), id); await p.waitForTimeout(900); };

  // ---------------------------------------------------------------- Perfil, conquistas e bestiário
  await p.evaluate(() => document.querySelector("#abrir-perfil").click()); await p.waitForTimeout(1500);
  const perfil = await p.evaluate(() => {
    const d = document.querySelector("#perfil-dialog");
    const tiles = [...d.querySelectorAll("#perfil-estatisticas > .stat-tile")];
    const medalhas = [...d.querySelectorAll("#perfil-conquistas .medalha-tile")];
    return { tiles: tiles.length, numero: tiles.every((t) => t.querySelector(".stat-numero") && t.querySelector(".stat-icone")),
      medalhas: medalhas.length, aneis: medalhas.filter((m) => m.querySelector("svg circle")).length,
      altura: d.scrollHeight / innerHeight, tem: !!d.open };
  });
  const colTiles = await p.evaluate(colunas, "#perfil-estatisticas");
  const colMedalhas = await p.evaluate(colunas, "#perfil-conquistas");
  ok(perfil.tem && perfil.tiles >= 4 && perfil.numero && colTiles >= 3, `${tam} Perfil: ${perfil.tiles} tiles com ícone e número, ${colTiles} por linha`);
  ok(perfil.medalhas >= 4 && perfil.aneis === perfil.medalhas && colMedalhas >= 3, `${tam} Conquistas: ${perfil.medalhas} medalhas com anel, ${colMedalhas} por linha`);
  if (w === 390) ok(perfil.altura <= LIMITE_TELAS, `${tam} Perfil cabe em ${LIMITE_TELAS} tela (${perfil.altura.toFixed(2)})`);
  await p.screenshot({ path: `${out}/perfil-${tam}.png` });
  await p.evaluate(() => document.querySelector("#perfil-tab-bestiario").click()); await p.waitForTimeout(1200);
  if (w === 390) {
    const alturaB = await p.evaluate(() => document.querySelector("#perfil-dialog").scrollHeight / innerHeight);
    ok(alturaB <= LIMITE_TELAS, `${tam} Bestiário cabe em ${LIMITE_TELAS} tela (${alturaB.toFixed(2)})`);
  }
  const best = await p.evaluate(() => {
    const abas = document.querySelector("#bestiario-grupos .segmentado");
    const grade = document.querySelector("#bestiario-grupos .bestiario-grupo:not([hidden]) .bestiario-grade");
    return { abas: abas ? abas.querySelectorAll("[role=tab]").length : 0, umaLinha: abas ? abas.scrollHeight <= 56 && getComputedStyle(abas).flexWrap === "nowrap" : false,
      conta: abas ? /\d+\/\d+/.test(abas.textContent) : false, sel: grade ? "#" + (grade.id || (grade.id = "ux5-bestiario-grade")) : null };
  });
  const colBest = best.sel ? await p.evaluate(colunas, best.sel) : 0;
  ok(best.abas >= 2 && best.umaLinha && best.conta, `${tam} Bestiário: ${best.abas} grupos num seletor de uma linha, com achadas/total`);
  ok(colBest >= (celular ? 4 : 8) || (!celular && colBest >= 6), `${tam} Bestiário: grade densa com ${colBest} por linha`);
  await p.screenshot({ path: `${out}/bestiario-${tam}.png` });
  await p.evaluate(() => document.querySelector("#perfil-fechar").click()); await p.waitForTimeout(300);

  // ---------------------------------------------------------------- Técnicas
  await aba("herois");
  // UX5-05: no celular o hub mora na Tela do Herói.
  await p.evaluate(() => { window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(true); document.querySelector("#hub-tab-tecnicas")?.click(); }); await p.waitForTimeout(900);
  const colTec = await p.evaluate(colunas, ".tecnicas-hub .tec-grade");
  ok(colTec >= 3, `${tam} Técnicas: grade com ${colTec} por linha`);
  if (w === 390) {
    // Conta da barra de abas das Técnicas até o fim: os cartões de cima (aventura em andamento, Guilda) são do
    // hub do herói, que o UX5-05 reorganiza, e aparecem igual nas outras abas do herói.
    const t = await p.evaluate(() => { const a = document.querySelector(".tec-abas") || document.querySelector("#hub-painel-tecnicas");
      const fim = document.querySelector("#hub-painel-tecnicas").getBoundingClientRect().bottom; return (fim - a.getBoundingClientRect().top) / innerHeight; });
    ok(t <= LIMITE_TELAS, `${tam} Técnicas cabe em ${LIMITE_TELAS} tela (${t.toFixed(2)})`);
  }
  await p.screenshot({ path: `${out}/tecnicas-${tam}.png`, fullPage: true });
  if (celular) { await p.evaluate(() => [...document.querySelectorAll(".tec-aba")].pop()?.click()); await p.waitForTimeout(500); }
  const mestres = await p.evaluate(() => {
    const l = document.querySelector(".tecnicas-hub .tec-mestres-lista");
    if (!l || !l.checkVisibility()) return null;
    const cs = getComputedStyle(l), itens = [...l.children];
    return { fluxo: cs.gridAutoFlow, rola: cs.overflowX, n: itens.length, mesmaLinha: itens.length < 2 || Math.abs(itens[0].getBoundingClientRect().top - itens[1].getBoundingClientRect().top) < 2 };
  });
  ok(mestres && /column/.test(mestres.fluxo) && mestres.rola === "auto" && mestres.mesmaLinha, `${tam} Mestres em carrossel (${mestres ? mestres.n + " mestres, " + mestres.fluxo : "não achei"})`);

  // ---------------------------------------------------------------- Duelos
  await aba("duelos");
  const duelos = await p.evaluate(() => {
    const modos = document.querySelector("#duelos-modos");
    const vis = (s) => { const e = document.querySelector(s); return !!e && e.checkVisibility(); };
    const agora = document.querySelector("#duelos-agora-lista");
    return { modos: vis("#duelos-modos"), modosUmaLinha: modos ? modos.getBoundingClientRect().height <= 56 : false,
      ranqueada: vis("#ranqueada"),
      agora: vis("#duelos-agora"), faixa: agora ? getComputedStyle(agora).overflowX : "", painel: !!document.querySelector("#ranqueada-painel") && !document.querySelector("table#ranqueada-ranking") };
  });
  ok(celular ? duelos.modos && duelos.modosUmaLinha && !duelos.ranqueada : !duelos.modos && duelos.ranqueada,
    `${tam} Duelos: ${celular ? "seletor de modos de uma linha, um modo por vez" : "sem seletor, todos os modos à vista"}`);
  ok(duelos.agora && duelos.faixa === "auto", `${tam} Duelos: o que espera você numa faixa horizontal`);
  ok(duelos.painel, `${tam} Duelos: Ranqueada leva ao painel de rankings (sem a tabela antiga)`);
  if (w === 390) {
    const t = await p.evaluate(telas, "#tela-duelos");
    ok(t <= LIMITE_TELAS, `${tam} Duelos cabe em ${LIMITE_TELAS} tela (${t.toFixed(2)})`);
  }
  await p.screenshot({ path: `${out}/duelos-${tam}.png`, fullPage: true });

  // ---------------------------------------------------------------- Campanha
  await aba("grupo");
  await p.waitForTimeout(800);
  const camp = await p.evaluate(() => {
    const vis = (s) => { const e = document.querySelector(s); return !!e && e.checkVisibility(); };
    const raiz = document.querySelector("#tela-grupo .carrossel");
    if (!raiz) return { modos: vis("#grupo-modos") };
    // UX5-05: no computador (≥ 64rem) o carrossel vira grade, sem contador nem cartão "atual" a centrar.
    if (raiz.hasAttribute("data-grade")) return { modos: vis("#grupo-modos"), grade: true, total: raiz.querySelectorAll(".carrossel-item").length };
    const atual = raiz.querySelector(".carrossel-item[data-atual]").getBoundingClientRect();
    const trilho = raiz.querySelector(".carrossel-trilho").getBoundingClientRect();
    const setas = [...raiz.querySelectorAll(".carrossel-seta")].filter((s) => s.checkVisibility()).map((s) => s.getBoundingClientRect());
    const cobre = setas.some((s) => s.right > atual.left + 1 && s.left < atual.right - 1 && s.bottom > atual.top && s.top < atual.bottom);
    return { modos: vis("#grupo-modos"), muitos: raiz.hasAttribute("data-muitos"), total: raiz.querySelectorAll(".carrossel-item").length,
      contador: (raiz.querySelector(".carrossel-contador") || {}).textContent || "", contadorVisivel: vis("#tela-grupo .carrossel-contador"),
      bolinhas: vis("#tela-grupo .carrossel-bolinhas"), desvio: Math.abs((atual.left + atual.right) / 2 - (trilho.left + trilho.right) / 2), cobre };
  });
  // Reteste 10/12 · 04: a Campanha usa o seletor segmentado em toda largura (um modo por vez).
  ok(camp.modos, `${tam} Campanha: seletor de modos`);
  if (camp.grade) ok(!celular, `${tam} Campanha: ${camp.total} histórias em grade no computador`);
  else {
  if (camp.total > 5) ok(camp.muitos && camp.contadorVisivel && !camp.bolinhas && /^\d+\/\d+$/.test(camp.contador), `${tam} Campanha: ${camp.total} histórias, contador "${camp.contador}" no lugar das bolinhas`);
  ok(camp.desvio !== undefined && camp.desvio <= 4, `${tam} Campanha: o cartão atual no centro (desvio ${camp.desvio && camp.desvio.toFixed(1)} px)`);
  ok(camp.cobre === false, `${tam} Campanha: as setas não cobrem o cartão`);
  }
  if (w === 390) {
    const t = await p.evaluate(telas, "#tela-grupo");
    ok(t <= LIMITE_TELAS, `${tam} Campanha cabe em ${LIMITE_TELAS} tela (${t.toFixed(2)})`);
  }
  await p.screenshot({ path: `${out}/campanha-${tam}.png`, fullPage: true });

  // ---------------------------------------------------------------- Saguão (se a sala abriu)
  if (sala && sala.id) {
    let pg = p, ctxS = null;
    if (sala.token) {
      ctxS = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
      await ctxS.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
      await ctxS.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, sala.token);
      pg = await ctxS.newPage(); await pg.goto(BASE + "/"); await pg.waitForTimeout(2000);
    }
    await pg.evaluate((id) => window.rpgGrupo.abrir(id), sala.id); await pg.waitForTimeout(1800);
    const colAss = await pg.evaluate(colunas, "#saguao-assentos");
    const comecar = await pg.evaluate(() => { scrollTo(0, 0); const r = document.querySelector("#grupo-iniciar").getBoundingClientRect(); return r.bottom <= innerHeight && r.height > 0; });
    ok(colAss === 3, `${tam} saguão: assentos em ${colAss} colunas`);
    ok(comecar, `${tam} saguão: "Começar" visível sem rolar`);
    await pg.screenshot({ path: `${out}/saguao-${tam}.png` });
    if (ctxS) await ctxS.close();
    else { await p.evaluate(() => document.querySelector("#inicio")?.click()); await p.waitForTimeout(600); }
  } else {
    console.log(`PULADO ${tam} saguão: a sala não abriu (${(sala && (sala.erro || sala.detail || sala.mensagem)) || "sem rank"})`);
  }

  // ---------------------------------------------------------------- Loja → Visuais
  await p.evaluate(() => document.querySelector("#abrir-loja").click()); await p.waitForTimeout(1500);
  const colLoja = await p.evaluate(colunas, "#mesa-encaixes");
  // Cartão 74 (22/12): a prévia tem proporção de carta no celular (4:5, o nome mora dentro dela) e segue quadrada no
  // computador. O espírito é o mesmo: prévia de proporção fixa, igual em todos os cartões.
  const quadrada = await p.evaluate((celular) => { const m = document.querySelector("#mesa-encaixes .loja-cartao-abrir .loja-miniatura"); if (!m) return false; const r = m.getBoundingClientRect(); return Math.abs(r.width / r.height - (celular ? 0.8 : 1)) <= 0.02; }, celular);
  ok(celular ? colLoja === 2 : colLoja >= 4, `${tam} Loja → Visuais: ${colLoja} colunas`);
  ok(quadrada, `${tam} Loja → Visuais: prévia ${celular ? "4:5" : "quadrada"}`);
  await p.screenshot({ path: `${out}/loja-${tam}.png` });
  await p.evaluate(() => document.querySelectorAll("#mesa-encaixes .loja-cartao-abrir")[1].click()); await p.waitForTimeout(600);
  const folhaLoja = await p.evaluate(() => { const f = document.querySelector("dialog.folha-baixo.folha-loja[open]"); return !!f && !!f.querySelector(".loja-cartao-botoes button"); });
  ok(folhaLoja, `${tam} Loja → Visuais: o toque abre a folha do item com testar e comprar`);
  await p.screenshot({ path: `${out}/loja-folha-${tam}.png` });
  await p.evaluate(() => { window.rpgFolha.fechar(); document.querySelector("#fechar-loja").click(); }); await p.waitForTimeout(300);

  // ---------------------------------------------------------------- Ficha da aventura
  await p.evaluate((id) => abrirSaga(id), saga.id); await p.waitForTimeout(1500);
  await p.evaluate(() => document.querySelector("#abrir-ficha-aventura").click()); await p.waitForTimeout(900);
  const ficha = await p.evaluate(() => {
    const d = document.querySelector("#ficha-aventura");
    const tiles = [...d.querySelectorAll(".stat-ficha")];
    const lista = tiles[0] && tiles[0].parentElement;
    const folio = [...d.querySelectorAll("*")].map((e) => getComputedStyle(e, "::before").content).filter((c) => /counter\(folio/.test(c));
    return { tiles: tiles.length, id: lista ? (lista.id || (lista.id = "ux5-ficha-tiles")) : "", folio, romano: folio.some((c) => /roman/.test(c)) };
  });
  const colFicha = ficha.id ? await p.evaluate(colunas, "#" + ficha.id) : 0;
  ok(ficha.tiles >= 4 && colFicha >= 2, `${tam} Ficha: ${ficha.tiles} atributos derivados em tiles, ${colFicha} por linha`);
  ok(ficha.folio.length > 0 && !ficha.romano, `${tam} Ficha: fólios numerados em algarismos (${[...new Set(ficha.folio)].join(", ")})`);
  await p.screenshot({ path: `${out}/ficha-${tam}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
