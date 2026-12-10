// Reteste de 10/12/2026, prompt 04: Missão no computador e as sobras.
//   1. Hub → Missão em 1440×900: no máximo 2 telas; chips de rank; as bloqueadas num grupo só, recolhido; uma linha
//      da grade + "Ver mais N". No celular, o carrossel com todos os cartões e sem filtro;
//   2. Preparar missão sem repetir o herói, e um aviso só da Prova (o botão é o da faixa da Guilda);
//   3. Treino contra bot: rótulos que dizem a diferença ("com XP" / "sem XP");
//   4. Campanha no computador: seletor Abrir sala | Entrar com código | Minhas mesas, uma linha de cartões + "Ver todas";
//   5. Saga no celular: nenhuma faixa vazia maior que 20% da tela (o "Enquanto isso" ocupa o espaço);
//   6. tocar no NOME do herói (celular) abre a tela do herói;
//   7. Técnicas no celular: o voltar leva o nome do herói, sem seta solta;
//   8. mão de técnicas no celular: uma linha só (rola para o lado).
// Reteste do staging e53992b (complemento do 01): os 7 títulos do "Continuar aventura" em 360/390, oculto em 1440;
//   polimento (14c5fb7): o nome do herói continua à vista na linha pequena com título longo.
// Reteste do staging e53992b (prompt 04): no celular, do "Fazer a Prova" ao aviso da Missão, 16–24 px; em 1440, o CTA
//   fixo não cobre "Detalhes" nenhum (no foco e no fim da rolagem).
// Reteste do ajuste de 10/12 (prompt 01): Técnicas no computador com a coluna dos heróis ao lado, cartão inteiro,
//   menos de 2 telas com 15 técnicas; no celular uma seta de voltar só. Nome de 40 letras.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-sobras.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/sobras";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const { token } = await api("/api/cadastro", { usuario: "sob" + Date.now().toString(36), senha: "senha-de-teste-123" });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);

// Maior faixa vertical vazia entre o topo e o fim do conteúdo (a mesma medida do checar-ux5-layout).
function faixaVazia() {
  scrollTo(0, 0);
  const visivel = (el) => { const cs = getComputedStyle(el); return cs.visibility !== "hidden" && cs.display !== "none" && el.checkVisibility({ opacityProperty: true }); };
  const folhas = [...document.body.querySelectorAll("img, svg, canvas, button, input, select, textarea, a, h1, h2, h3, h4, p, li, label, summary, dt, dd, span, strong, small, figure")]
    .filter((el) => el.closest("dialog:not([open])") == null && visivel(el))
    .map((el) => el.getBoundingClientRect()).filter((r) => r.width > 2 && r.height > 2)
    .map((r) => [r.top + scrollY, r.bottom + scrollY]).sort((a, b) => a[0] - b[0]);
  const doc = Math.max(document.documentElement.scrollHeight, innerHeight);
  let fim = 0, maior = 0;
  for (const [t, b] of folhas) { if (t - fim > maior) maior = t - fim; fim = Math.max(fim, b); }
  // A barra de abas do celular é fixa embaixo: o fim útil da tela é o topo dela.
  const abas = document.querySelector(".lobby-abas, [role=tablist].abas-lobby, #lobby > [role=tablist]");
  const limite = abas && getComputedStyle(abas).position === "fixed" ? abas.getBoundingClientRect().top : innerHeight;
  const ateOFim = Math.min(doc, limite) - fim;
  if (ateOFim > maior) maior = ateOFim;
  return maior / innerHeight;
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
async function pagina(w, h) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  return { ctx, p };
}
const tela = (p, t) => p.evaluate((x) => document.querySelector("#tela-tab-" + x).click(), t).then(() => p.waitForTimeout(900));
// Reteste do staging e53992b · 04, item 2: quanto o CTA fixo ("Preparar e iniciar") cobre de cada "Detalhes"/"Ver
// mais"/"Ver N bloqueadas" da lista, (a) depois de rolar só o necessário para trazê-lo à tela (Tab, scrollIntoView) e (b) no fim da rolagem.
async function coberturaDoCta(p) {
  return p.evaluate(async () => {
    const espera = (ms) => new Promise((r) => setTimeout(r, ms));
    const cta = document.querySelector("#hub-painel-missao .acao-fixa.prep-acao");
    const alvos = [...document.querySelectorAll("#prep-catalogo button")].filter((x) => /Detalhes|Ver mais|bloqueada/.test(x.textContent) && x.checkVisibility());
    const cobre = (d) => { const r = d.getBoundingClientRect(), c = cta.getBoundingClientRect();
      if (r.bottom <= 0 || r.top >= innerHeight || Math.min(r.right, c.right) <= Math.max(r.left, c.left)) return 0;
      return Math.max(0, Math.min(r.bottom, c.bottom) - Math.max(r.top, c.top)); };
    let foco = 0;
    // Rola só o necessário para trazer o botão de baixo para a tela (o que o Tab e o scrollIntoView fazem).
    for (const d of alvos) { scrollTo(0, 0); await espera(40); d.scrollIntoView({ block: "nearest" }); await espera(200); foco = Math.max(foco, cobre(d)); }
    document.activeElement && document.activeElement.blur();
    scrollTo(0, document.documentElement.scrollHeight); await espera(250);
    const fim = Math.max(0, ...alvos.map(cobre));
    scrollTo(0, 0);
    return { n: alvos.length, foco: Math.round(foco), fim: Math.round(fim) };
  });
}

// ------------------------------------------------------------------ computador
{
  const { ctx, p } = await pagina(1440, 900);
  await p.evaluate(() => document.querySelector("#hub-tab-missao").click()); await p.waitForTimeout(1500);
  const m = await p.evaluate(() => {
    const itens = [...document.querySelectorAll("#prep-catalogo .carrossel-item")];
    const vis = itens.filter((f) => f.checkVisibility());
    const chips = [...document.querySelectorAll("#prep-catalogo > .missao-filtro button")].filter((x) => x.checkVisibility()).map((x) => x.firstChild.textContent);
    const blq = document.querySelector("#prep-catalogo .missao-ver-bloqueadas");
    const mais = document.querySelector("#prep-catalogo .missao-mais");
    return { total: itens.length, vis: vis.length, visBloqueadas: vis.filter((f) => f.dataset.bloqueada != null).length, chips,
      blq: blq && blq.checkVisibility() ? blq.textContent : "", mais: mais && mais.checkVisibility() ? mais.textContent : "",
      telas: document.documentElement.scrollHeight / innerHeight,
      prepRepete: ["#prep-resumo", "#prep-atributos", "#prep-xp"].some((s) => { const e = document.querySelector(s); return e && e.checkVisibility() && e.textContent.trim(); }),
      faixaGuilda: document.querySelector("#guilda-faixa").checkVisibility(),
      irAProva: [...document.querySelectorAll("#tela-herois button")].filter((x) => x.checkVisibility() && /Prova/.test(x.textContent)).length };
  });
  ok(m.telas <= 2, `1440x900 Missão em ${m.telas.toFixed(2)} telas (meta ≤ 2; eram 7,1 com ${m.total} cartões)`);
  ok(m.chips[0] === "Todas" && m.chips.includes("Rank E"), `1440x900 chips de rank: ${m.chips.join(", ")}`);
  ok(m.visBloqueadas === 0 && /^Ver \d+ bloqueadas?/.test(m.blq), `1440x900 bloqueadas recolhidas num grupo só ("${m.blq}")`);
  ok(m.vis >= 1 && m.vis <= 4, `1440x900 uma linha de cartões (${m.vis} à vista)${m.mais ? ' + "' + m.mais + '"' : ""}`);
  ok(!m.prepRepete, "1440x900 Preparar missão não repete nome, nível, classe, raça e XP do herói");
  // Reteste do ajuste de 10/12: o aviso único é a faixa da Guilda (com o botão); a lista só remete a ela.
  ok(m.faixaGuilda && m.irAProva === 1, `1440x900 um aviso só da Prova (faixa da Guilda ${m.faixaGuilda ? "à vista" : "fora"}, ${m.irAProva} botão de Prova)`);
  await p.screenshot({ path: `${out}/missao-1440.png`, fullPage: true });
  const cob = await coberturaDoCta(p);
  ok(cob.n > 0 && cob.foco === 0 && cob.fim === 0, `1440x900 o CTA fixo não cobre nenhum dos ${cob.n} "Detalhes"/"Ver mais" (ao rolar até ele: ${cob.foco}px; no fim: ${cob.fim}px)`);
  // Ver as bloqueadas e filtrar por "Todas".
  await p.evaluate(() => document.querySelector("#prep-catalogo .missao-ver-bloqueadas").click()); await p.waitForTimeout(300);
  await p.evaluate(() => document.querySelector("#prep-catalogo .missao-mais").click()); await p.waitForTimeout(300);
  await p.evaluate(() => document.querySelector('#prep-catalogo > .missao-filtro button[data-rank=""]').click()); await p.waitForTimeout(300);
  await p.evaluate(() => { const b = document.querySelector("#prep-catalogo .missao-mais"); if (b && !b.hidden && b.getAttribute("aria-expanded") !== "true") b.click(); }); await p.waitForTimeout(300);
  const todas = await p.evaluate(() => [...document.querySelectorAll("#prep-catalogo .carrossel-item")].filter((f) => f.checkVisibility()).length);
  ok(todas === m.total, `1440x900 "Todas" + "Ver mais" + bloqueadas mostram os ${todas}/${m.total} cartões`);
  const cobTodas = await coberturaDoCta(p);
  ok(cobTodas.foco === 0 && cobTodas.fim === 0, `1440x900 com a lista inteira, o CTA fixo não cobre nenhum "Detalhes" (ao rolar até ele: ${cobTodas.foco}px; no fim: ${cobTodas.fim}px)`);

  // 3. Treino.
  await tela(p, "duelos");
  // Reteste do staging e53992b · 02: a diferença é uma linha curta com "?"; o texto inteiro fica dentro dele.
  const treino = await p.evaluate(() => [document.querySelector("#treinar").textContent, document.querySelector("#arena").textContent, document.querySelector("#treino-diferenca").textContent,
    document.querySelector("#treino .treino-regra > summary")?.textContent || ""]);
  ok(treino[0] === "Treinar (com XP)" && treino[1] === "Arena (sem XP)" && /XP/.test(treino[2]) && /^\s*Arena não dá XP/.test(treino[3]), `treino: "${treino[0]}" e "${treino[1]}", diferença "Arena não dá XP" com "?"`);

  // 4. Campanha.
  await tela(p, "grupo");
  await p.waitForSelector("#grupo-catalogo .carta-carrossel"); await p.waitForTimeout(500);
  const c = await p.evaluate(() => {
    const modos = document.querySelector("#grupo-modos");
    const vis = [...document.querySelectorAll("#grupo-catalogo .carrossel-item")].filter((f) => f.checkVisibility());
    const topos = new Set(vis.map((f) => Math.round(f.getBoundingClientRect().top)));
    const ver = document.querySelector("#grupo-catalogo .carrossel-ver-todas");
    return { modos: modos.checkVisibility(), linhas: topos.size, vis: vis.length, ver: ver && ver.checkVisibility() ? ver.textContent : "",
      codigo: document.querySelector("#amigos-codigo-form").checkVisibility(), telas: document.documentElement.scrollHeight / innerHeight };
  });
  ok(c.modos && !c.codigo, "1440x900 Campanha com o seletor Abrir sala | Entrar com código | Minhas mesas, um modo por vez");
  ok(c.linhas === 1 && /^Ver todas \(\d+\)$/.test(c.ver), `1440x900 Campanha: 1 linha (${c.vis} cartões) + "${c.ver}" · ${c.telas.toFixed(2)} telas`);
  await p.screenshot({ path: `${out}/campanha-1440.png`, fullPage: true });
  await p.evaluate(() => document.querySelector("#grupo-modo-codigo").click()); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.querySelector("#amigos-codigo-form").checkVisibility() && !document.querySelector("#grupo-form").checkVisibility()),
    "1440x900 \"Entrar com código\" mostra só o código");
  await ctx.close();
}

// ------------------------------------------------------------------ celular
for (const [w, h] of [[360, 740], [390, 844]]) {
  const tam = `${w}x${h}`;
  const { ctx, p } = await pagina(w, h);
  // 1. Missão no celular: carrossel com todos os cartões, sem filtro.
  await p.evaluate(() => document.querySelector("#tela-herois .card-personagem .ficha-nome").click()); await p.waitForTimeout(700);
  ok(await p.evaluate(() => document.querySelector("#tela-herois").dataset.vista === "heroi"), `${tam} tocar no nome do herói abre a tela dele`);
  await p.evaluate(() => document.querySelector("#hub-tab-missao").click()); await p.waitForTimeout(1200);
  const mm = await p.evaluate(() => ({ filtro: !!document.querySelector("#prep-catalogo > .missao-filtro") && document.querySelector("#prep-catalogo > .missao-filtro").checkVisibility(),
    filtrados: document.querySelectorAll("#prep-catalogo .carrossel-item[data-filtrado]").length && !!document.querySelector("#prep-catalogo .carrossel[data-grade]") }));
  ok(!mm.filtro && !mm.filtrados, `${tam} Missão no celular: carrossel sem filtro`);
  // Reteste do staging e53992b · 04, item 1: do "Fazer a Prova" da faixa da Guilda ao aviso da aba Missão, 16–24 px.
  const vao = await p.evaluate(() => { const ir = document.querySelector("#guilda-ir"), av = document.querySelector("#hub-painel-missao .aviso-prova");
    if (!ir || !av || !ir.checkVisibility() || !av.checkVisibility()) return null;
    return Math.round(av.getBoundingClientRect().top - ir.getBoundingClientRect().bottom); });
  ok(vao !== null && vao >= 16 && vao <= 24, `${tam} do "Fazer a Prova" ao aviso da Missão: ${vao}px (meta 16–24; eram ~59)`);
  // 7 e 8. Técnicas.
  await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click()); await p.waitForTimeout(1200);
  const t = await p.evaluate(() => {
    // Mão cheia (4 cartas), como a de um herói com técnicas: completa com cópias da primeira para medir a linha.
    const fila = document.querySelector(".tec-mao-fila");
    if (fila && fila.children.length) while (fila.children.length < 4) fila.append(fila.children[0].cloneNode(true));
    const v = document.querySelector(".tec-topo .tec-voltar");
    const cartas = [...document.querySelectorAll(".tec-mao-fila > *")].filter((x) => x.checkVisibility());
    return { voltar: v && v.checkVisibility() ? v.textContent.trim() : null, linhas: new Set(cartas.map((x) => Math.round(x.getBoundingClientRect().top))).size, cartas: cartas.length,
      sw: document.documentElement.scrollWidth };
  });
  ok(t.voltar === null || t.voltar === "Taro", `${tam} Técnicas: voltar com o nome do herói ("${t.voltar}")`);
  ok(t.cartas === 0 || t.linhas === 1, `${tam} mão de técnicas numa linha (${t.cartas} cartas, ${t.linhas} linha(s))`);
  ok(t.sw <= w, `${tam} Técnicas sem rolagem horizontal da página`);
  await p.screenshot({ path: `${out}/tecnicas-${tam}.png` });
  // 5. Saga.
  await tela(p, "saga"); await p.waitForTimeout(600);
  const faixa = await p.evaluate(faixaVazia);
  const mais = await p.evaluate(() => document.querySelector("#saga-mais").checkVisibility());
  ok(mais && faixa <= 0.2, `${tam} Saga: "Enquanto isso" à vista, maior faixa vazia ${(faixa * 100).toFixed(0)}% (meta ≤ 20%)`);
  await p.screenshot({ path: `${out}/saga-${tam}.png` });
  await ctx.close();
}
// ------------------------------------------------------------------ Técnicas (reteste do ajuste de 10/12, prompt 01)
// Herói com nome de 40 letras sem espaço e 15 técnicas na grade (a grade é completada com cópias para medir).
{
  const longo = "Aurelianomaximilianodasilvapereirasant";
  const conta = await api("/api/cadastro", { usuario: "sobt" + Date.now().toString(36), senha: "senha-de-teste-123" });
  await api("/api/personagens", { nome: longo + "os", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, conta.token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, conta.token);
  for (const [w, h] of [[1440, 900], [1920, 1080], [390, 844], [360, 740]]) {
    const tam = `${w}x${h}`;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, conta.token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    if (w < 768) { await p.evaluate(() => document.querySelector("#tela-herois .card-personagem .ficha-nome").click()); await p.waitForTimeout(600); }
    await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click()); await p.waitForTimeout(1500);
    const t = await p.evaluate(() => {
      const g = document.querySelector(".tec-grade");
      if (g && g.children.length) while (g.children.length < 15) g.append(g.children[0].cloneNode(true));
      const vis = (e) => !!e && e.checkVisibility();
      const card = document.querySelector("#tela-herois .card-personagem");
      const rc = card.getBoundingClientRect();
      const dentro = vis(card) ? [...card.querySelectorAll("*")].filter((e) => e instanceof HTMLElement && vis(e)).map((e) => e.getBoundingClientRect())
        .filter((r) => r.width > 0).every((r) => r.left >= rc.left - 0.5 && r.right <= rc.right + 0.5) : true;
      const fora = vis(card) ? [...card.querySelectorAll("*")].filter((e) => e instanceof HTMLElement && vis(e)).filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.left < rc.left - 0.5 || r.right > rc.right + 0.5); })
        .map((e) => (e.parentElement.getAttribute("class") || "") + ">" + e.tagName + "@" + Math.round(e.getBoundingClientRect().right - rc.right)).slice(0, 3).join(", ") : "";
      const lista = document.querySelector("#tela-herois .herois-fila").getBoundingClientRect();
      const hub = document.querySelector("#hub").getBoundingClientRect();
      const voltas = [...document.querySelectorAll("#hub .hub-voltar, .tec-topo .tec-voltar")].filter(vis).length;
      return { telas: document.documentElement.scrollHeight / innerHeight, sw: document.documentElement.scrollWidth,
        card: vis(card) ? Math.round(rc.width) : 0, dentro, fora, lado: vis(card) && lista.right <= hub.left + 1, voltas };
    });
    if (w >= 1024) {
      ok(t.lado && t.card >= 250, `${tam} Técnicas: a coluna dos heróis fica ao lado, como nas outras abas (cartão de ${t.card}px)`);
      ok(t.dentro, `${tam} Técnicas: nada do cartão do herói passa da borda (nome de 40 letras, barra de Vida)${t.fora ? ": " + t.fora : ""}`);
      ok(t.telas < 2, `${tam} Técnicas em ${t.telas.toFixed(2)} telas com 15 técnicas (meta < 2; eram ~3,3)`);
    } else {
      ok(t.voltas === 1, `${tam} Técnicas com uma seta de voltar só (${t.voltas})`);
    }
    ok(t.sw <= w, `${tam} Técnicas sem rolagem horizontal da página`);
    await p.screenshot({ path: `${out}/tecnicas-longo-${tam}.png`, fullPage: w >= 1024 });
    await ctx.close();
  }
}

// ------------------------------------------------------------------ Saga: "Continuar aventura" com título longo
// Reteste do staging e53992b · 01 (complemento): o botão vazava do "Enquanto isso" a partir de ~24 letras em 360 e ~28
// em 390. Com cada um dos 7 títulos do reteste, o botão, "Ver missões" e "Campanha" ficam dentro do bloco (descontado
// o padding), o título numa linha com reticências, sem rolagem horizontal; em 1440 o bloco não aparece.
{
  const TITULOS = ["A Prova da Guilda II", "As Seis Eras de Véspera", "A Cicatriz do Multiverso", "O Herdeiro da Areia Lenta",
    "O naufrágio do Corvo-Marinho", "Os coelhos-de-tinta do Horto Borrado", "A Prova da Guilda do Arremate e o relicário perdido nas engrenagens do Metrônomo"];
  const conta = await api("/api/cadastro", { usuario: "sobs" + Date.now().toString(36), senha: "senha-de-teste-123" });
  const f = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, conta.token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, conta.token);
  const saga = await api("/api/sagas", { personagemId: (f.personagem || f).id || f.id, roteiroId: "prova-da-guilda" }, conta.token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, conta.token);
  await api(`/api/sagas/${saga.id}/turnos`, { texto: "Cumprimento Quitéria e olho o quadro de contratos." }, conta.token);
  for (const [w, h] of [[360, 740], [390, 844], [1440, 900]]) {
    const tam = `${w}x${h}`;
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, conta.token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    await p.goto(BASE + "/"); await p.waitForTimeout(1500);
    await p.evaluate(() => { const d = document.querySelector("#retomar-dialog[open]"); if (d) d.close(); });
    await tela(p, "saga"); await p.waitForTimeout(600);
    if (w >= 1024) {
      ok(!(await p.evaluate(() => document.querySelector("#saga-mais").checkVisibility())), `${tam} Saga: sem o "Enquanto isso" (o botão de continuar não aparece)`);
      await ctx.close();
      continue;
    }
    for (const titulo of TITULOS) {
      const s = await p.evaluate((t) => {
        const bt = document.querySelector("#saga-mais-continuar");
        if (!bt || !bt.checkVisibility()) return null;
        // Troca o título mantendo o formato que o jogo usa ("Taro · título" ou o antigo "título · Taro").
        const q0 = bt.querySelector("#saga-mais-qual");
        if (q0) q0.textContent = q0.textContent.startsWith("Taro · ") ? "Taro · " + t : t + " · Taro";
        else bt.textContent = "Continuar: " + t;
        const bloco = document.querySelector("#saga-mais");
        const rb = bloco.getBoundingClientRect(), cs = getComputedStyle(bloco);
        const dentro = { left: rb.left + parseFloat(cs.paddingLeft) - 0.5, right: rb.right - parseFloat(cs.paddingRight) + 0.5 };
        const cabe = (e) => { const r = e.getBoundingClientRect(); return r.left >= dentro.left && r.right <= dentro.right; };
        const outros = [...bloco.querySelectorAll(".aventuras-mais-acoes > button:not([hidden])")].filter((x) => x !== bt);
        const qual = bt.querySelector("#saga-mais-qual") || bt;
        const r = document.createRange(); r.selectNodeContents(qual);
        // O nome do herói aparece (não fica atrás das reticências): o trecho "Taro" termina antes da borda da linha.
        const no = qual.firstChild, i = no && no.textContent ? no.textContent.indexOf("Taro") : -1;
        let heroi = false;
        if (i >= 0) { const rh = document.createRange(); rh.setStart(no, i); rh.setEnd(no, i + 4);
          heroi = rh.getBoundingClientRect().right <= qual.getBoundingClientRect().right - 12; }
        return { heroi, botao: cabe(bt), outros: outros.length > 0 && outros.every(cabe), nomes: outros.map((x) => x.textContent.trim()),
          sw: document.documentElement.scrollWidth, linhas: new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size,
          reticencias: getComputedStyle(qual).textOverflow === "ellipsis" };
      }, titulo);
      ok(s && s.botao && s.outros && s.sw <= w && s.linhas === 1 && s.reticencias,
        `${tam} Saga, "${titulo.slice(0, 28)}" (${titulo.length} letras): continuar e ${s ? s.nomes.join("/") : "?"} dentro do bloco, título numa linha`);
      ok(s && s.heroi, `${tam} Saga, "${titulo.slice(0, 28)}": o nome do herói fica à vista na linha pequena (não some nas reticências)`);
    }
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
