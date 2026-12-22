// Reteste do ajuste de 10/12/2026, prompt 02: Prova da Guilda com um aviso só, CTA fixo e "Preparar e iniciar".
//   1. Herói sem rank: um botão da Prova por tela. Na tela do herói é o "Fazer a Prova" da faixa da Guilda; a aba
//      Missão só remete a ele (aviso sem botão) e, no computador, o "Próximo passo" da coluna dos heróis sai;
//   2. celular: o "Detalhes" do cartão da missão fica inteiro acima do "Preparar e iniciar" fixo, sem rolar;
//   3. Saga no celular: "Continuar aventura" dentro do "Enquanto isso" com qualquer título (7 do reteste, até 36
//      letras e um maior), e o título numa linha pequena com reticências;
//   4. com uma aventura da mesma missão em andamento (mesmo só com a abertura), o CTA vira "Continuar missão";
//      outra missão continua com "Preparar e iniciar";
//   5. (reteste do staging e53992b · 04) sem aventura da missão, "Preparar e iniciar" confirma que gasta 1 turno com IA;
//      "Continuar missão" não pergunta.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-prova-aviso.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/prova-aviso";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
async function heroi(prefixo) {
  const { token } = await api("/api/cadastro", { usuario: prefixo + Date.now().toString(36), senha: "senha-de-teste-123" });
  const f = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
  return { token, id: (f.personagem || f).id || f.id };
}
// A: a Prova começou e só tem a abertura (o caso do reteste: cada "Preparar e iniciar" criava outra).
const A = await heroi("pva");
const provaA = await api("/api/sagas", { personagemId: A.id, roteiroId: "prova-da-guilda" }, A.token);
await api(`/api/sagas/${provaA.id}/turnos`, { abertura: true }, A.token);
// B: a Prova já foi jogada (um turno): a Saga oferece "Continuar aventura".
const B = await heroi("pvb");
const provaB = await api("/api/sagas", { personagemId: B.id, roteiroId: "prova-da-guilda" }, B.token);
await api(`/api/sagas/${provaB.id}/turnos`, { abertura: true }, B.token);
await api(`/api/sagas/${provaB.id}/turnos`, { texto: "Cumprimento Quitéria e olho o quadro de contratos." }, B.token);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
async function pagina(w, h, token) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  return { ctx, p };
}
const botoesProva = (p) => p.evaluate(() => [...document.querySelectorAll("#tela-herois button, #tela-herois a")]
  .filter((x) => x.checkVisibility() && /Prova/.test(x.textContent)).map((x) => x.id || x.className));

for (const [w, h] of [[360, 740], [390, 844], [1440, 900]]) {
  const tam = `${w}x${h}`;
  const celular = w < 1024;
  const { ctx, p } = await pagina(w, h, A.token);
  if (!celular) {
    const antes = await botoesProva(p);
    ok(antes.length === 1 && antes[0] === "guilda-ir", `${tam} Heróis (Mochila): um botão da Prova só, o da faixa da Guilda (${antes.join(", ")})`);
  }
  if (celular) {
    ok((await botoesProva(p)).length === 1, `${tam} lista de heróis: um botão da Prova (Próximo passo)`);
    await p.evaluate(() => document.querySelector("#tela-herois .card-personagem .ficha-nome").click()); await p.waitForTimeout(600);
  }
  await p.evaluate(() => document.querySelector("#hub-tab-missao").click()); await p.waitForTimeout(1500);
  await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(400);
  const m = await p.evaluate(() => {
    const caixa = (e) => { if (!e || !e.checkVisibility()) return null; const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom }; };
    const aviso = document.querySelector('.aviso-prova[data-de="prep-catalogo"]');
    const atual = document.querySelector("#prep-catalogo .carrossel-item[data-atual]") || document.querySelector("#prep-catalogo .carrossel-item");
    const det = atual && atual.querySelector(".carta-detalhes");
    return { aviso: aviso && aviso.checkVisibility() ? aviso.textContent : "", avisoBotao: !!(aviso && aviso.querySelector("button")),
      passo: Boolean(document.querySelector("#proximo-passo")?.checkVisibility()), iniciar: document.querySelector("#prep-iniciar").textContent,
      det: caixa(det), cta: caixa(document.querySelector("#prep-iniciar")), ih: innerHeight, sel: document.querySelector("#prep-missao").value };
  });
  const provas = await botoesProva(p);
  ok(provas.length === 1 && provas[0] === "guilda-ir", `${tam} tela do herói (Missão): um botão da Prova só, o da faixa da Guilda (${provas.join(", ")})`);
  ok(/cadeado/.test(m.aviso) && !m.avisoBotao, `${tam} aba Missão: o aviso remete à faixa, sem segundo botão ("${m.aviso}")`);
  if (!celular) ok(!m.passo, `${tam} "Próximo passo" fora da coluna dos heróis enquanto a faixa da Guilda diz o mesmo`);
  ok(m.sel === "prova-da-guilda" && m.iniciar === "Continuar missão", `${tam} Prova já começada (só a abertura): o CTA diz "${m.iniciar}"`);
  if (celular) {
    ok(m.det && m.cta && m.det.bottom <= m.cta.top && m.det.top >= 0,
      `${tam} "Detalhes" (y=${m.det ? Math.round(m.det.top) + "–" + Math.round(m.det.bottom) : "?"}) inteiro acima do CTA fixo (y=${m.cta ? Math.round(m.cta.top) : "?"}) sem rolar`);
  }
  await p.screenshot({ path: `${out}/missao-${tam}.png` });
  // Outra missão (não começada): volta a "Preparar e iniciar".
  const outra = await p.evaluate(() => {
    const sel = document.querySelector("#prep-missao");
    const op = [...sel.options].find((o) => o.value && o.value !== "prova-da-guilda" && !o.disabled);
    if (!op) return "";
    sel.value = op.value; sel.dispatchEvent(new Event("change"));
    return document.querySelector("#prep-iniciar").textContent;
  });
  ok(outra === "Preparar e iniciar", `${tam} outra missão, sem aventura: "${outra}"`);
  await ctx.close();
}

// Reteste do staging e53992b · 04, item 3: sem aventura da missão, "Preparar e iniciar" sempre confirma ("Começar agora?
// Isso gasta 1 turno com IA"), também na segunda missão; "Agora não" não cria aventura; "Continuar missão" nunca
// pergunta.
{
  const C = await heroi("pvc");
  const sagas = async (t) => { const l = await api("/api/sagas", null, t); return Array.isArray(l) ? l.length : (l.sagas || []).length; };
  const confirmacao = (p) => p.evaluate(() => { const d = document.querySelector("#confirmar-titulo")?.closest("dialog[open]");
    return d ? { titulo: d.querySelector("#confirmar-titulo").textContent, texto: d.querySelector("#confirmar-texto").textContent } : null; });
  const jogarMesmoAssim = (p) => p.evaluate(() => { const d = document.querySelector("#jogar-aviso-deck[open]"); if (d) d.querySelector("[data-jogar-assim]").click(); });
  const missaoLivre = (p) => p.evaluate(() => {
    const sel = document.querySelector("#prep-missao");
    const op = [...sel.options].find((o) => o.value && o.value !== "prova-da-guilda" && !o.disabled);
    sel.value = op ? op.value : sel.value; sel.dispatchEvent(new Event("change"));
    return document.querySelector("#prep-iniciar").textContent;
  });
  const clicar = async (p) => { await p.evaluate(() => document.querySelector("#prep-iniciar").click()); await p.waitForTimeout(500); await jogarMesmoAssim(p); await p.waitForTimeout(500); };
  let { ctx, p } = await pagina(1440, 900, C.token);
  await p.evaluate(() => document.querySelector("#hub-tab-missao").click()); await p.waitForTimeout(1500);
  const rotulo = await missaoLivre(p);
  const antes = await sagas(C.token);
  await clicar(p);
  const c1 = await confirmacao(p);
  ok(rotulo === "Preparar e iniciar" && c1 && c1.titulo === "Começar agora?" && /1 turno com IA/.test(c1.texto),
    `1440x900 "Preparar e iniciar" confirma ("${c1 ? c1.titulo + " " + c1.texto : "sem confirmação"}")`);
  // Polimento (reteste 14c5fb7): com limite de turnos, a confirmação diz quantos restam hoje, como o HUD.
  // Os turnos do dia moram no menu da conta desde 22/12 (o chip ⌛ saiu do topo): o "N/M" vem da linha do plano.
  const hud = await p.evaluate(() => (document.querySelector("#menu-conta-plano")?.textContent || "").match(/(\d+)\/(\d+)/)?.[0] || "");
  const [usadosHud, limiteHud] = hud.split("/").map(Number);
  const resta = limiteHud ? limiteHud - usadosHud : null;
  const esperado = !limiteHud ? "" : resta === 0 ? `Não restam turnos hoje (0 de ${limiteHud})`
    : resta === 1 ? `Resta 1 de ${limiteHud} turno hoje` : `Restam ${resta} de ${limiteHud} turnos hoje`;
  ok(c1 && (esperado ? c1.texto.includes(esperado) : !/Resta/.test(c1.texto)), `1440x900 a confirmação diz quantos turnos restam (HUD ${hud}): "${c1 ? c1.texto : "?"}"`);
  await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="nao"]')?.click()); await p.waitForTimeout(600);
  ok((await sagas(C.token)) === antes, `1440x900 "Agora não" não cria aventura`);
  await clicar(p);
  await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click()); await p.waitForTimeout(2500);
  ok((await sagas(C.token)) === antes + 1, `1440x900 "Começar a missão" cria a aventura`);
  // Outra missão, no mesmo aparelho: pergunta de novo.
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  // A volta oferece retomar a aventura recém-criada: fecha e fica no saguão.
  await p.evaluate(() => { const d = document.querySelector("#retomar-dialog[open]"); if (d) d.close(); });
  await p.evaluate(() => document.querySelector("#hub-tab-missao").click()); await p.waitForTimeout(1500);
  const antes2 = await sagas(C.token);
  const sel2 = await p.evaluate(() => [...document.querySelector("#prep-missao").options].filter((o) => o.value && !o.disabled).map((o) => o.value));
  let pergunta = null;
  for (const v of sel2) {
    const r = await p.evaluate((v) => { const sel = document.querySelector("#prep-missao"); sel.value = v; sel.dispatchEvent(new Event("change")); return document.querySelector("#prep-iniciar").textContent; }, v);
    if (r !== "Preparar e iniciar") continue;
    await clicar(p);
    pergunta = !!(await confirmacao(p));
    await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click()); await p.waitForTimeout(2000);
    pergunta = pergunta && (await sagas(C.token)) === antes2 + 1;
    break;
  }
  ok(pergunta === true, `1440x900 outra missão: "Preparar e iniciar" pergunta de novo e, confirmado, cria a aventura`);
  await ctx.close();
  // "Continuar missão" (aparelho novo, nunca confirmou): não pergunta.
  ({ ctx, p } = await pagina(1440, 900, A.token));
  await p.evaluate(() => document.querySelector("#hub-tab-missao").click()); await p.waitForTimeout(1500);
  const cont = await p.evaluate(() => { const sel = document.querySelector("#prep-missao"); sel.value = "prova-da-guilda"; sel.dispatchEvent(new Event("change")); return document.querySelector("#prep-iniciar").textContent; });
  await p.evaluate(() => document.querySelector("#prep-iniciar").click()); await p.waitForTimeout(800);
  ok(cont === "Continuar missão" && !(await confirmacao(p)), `1440x900 "${cont}" não pede confirmação`);
  await ctx.close();
}

// Reteste do staging (e53992b): o botão "Continuar" vazava do "Enquanto isso" a partir de ~24 letras em 360 px.
// Os 7 títulos medidos no reteste, do menor ao maior do catálogo (36 letras).
const TITULOS = ["A Prova da Guilda II", "As Seis Eras de Véspera", "A Cicatriz do Multiverso", "O Herdeiro da Areia Lenta",
  "O naufrágio do Corvo-Marinho", "Os coelhos-de-tinta do Horto Borrado", "A Prova da Guilda do Arremate e o relicário perdido nas engrenagens do Metrônomo"];
for (const [w, h] of [[360, 740], [390, 844], [1440, 900]]) {
  const tam = `${w}x${h}`;
  const { ctx, p } = await pagina(w, h, B.token);
  await p.evaluate(() => document.querySelector("#tela-tab-saga").click()); await p.waitForTimeout(1200);
  if (w >= 1024) {
    ok(!(await p.evaluate(() => document.querySelector("#saga-mais").checkVisibility())), `${tam} Saga: sem o "Enquanto isso" (a grade ocupa a tela)`);
    await ctx.close();
    continue;
  }
  for (const titulo of TITULOS) {
    const s = await p.evaluate((t) => {
      const bt = document.querySelector("#saga-mais-continuar");
      if (!bt || !bt.checkVisibility()) return null;
      // Na versão antiga (main até e53992b) o título ia no próprio botão: "Continuar: <título>".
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
      return { botao: cabe(bt), outros: outros.length && outros.every(cabe), textos: [...bloco.querySelectorAll("h3, p")].every(cabe),
        bloco: bloco.scrollWidth <= bloco.clientWidth, sw: document.documentElement.scrollWidth,
        rotulo: (bt.querySelector(".saga-mais-rotulo") || bt).textContent, linhas: new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size,
        reticencias: getComputedStyle(qual).textOverflow === "ellipsis", alvo: Math.round(bt.getBoundingClientRect().height),
        nome: bt.getAttribute("aria-label") || "" };
    }, titulo);
    ok(s && s.botao && s.outros && s.textos && s.bloco && s.sw <= w,
      `${tam} Saga, "${titulo}" (${titulo.length} letras): "${s ? s.rotulo : "?"}" e "Ver missões"/"Campanha" dentro do bloco, sem rolagem`);
    ok(s && s.linhas === 1 && s.reticencias && s.alvo >= 44, `${tam} Saga, "${titulo.slice(0, 20)}…": o título numa linha só, com reticências (botão de ${s ? s.alvo : "?"}px)`);
  }
  await p.evaluate(() => document.querySelector("#saga-mais").scrollIntoView({ block: "center" })); await p.waitForTimeout(300);
  await p.screenshot({ path: `${out}/saga-${tam}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
