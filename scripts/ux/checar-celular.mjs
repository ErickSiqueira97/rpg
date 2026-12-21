// UX-5: celular de verdade. Visita cada tela e estado do checklist em 360×640 e 412×892 num Chrome de
// verdade e mede, em cada um: rolagem horizontal, modal mais largo que a tela, alvos de toque principais
// abaixo de 44 px (48 px no zoom do mapa e nos steppers), texto cortado e rótulo em caixa alta; na tela
// de jogo, "Agir" acima da dobra, também em combate (jogo-combate: a Prova da Guilda contra o Boneco). Tira uma captura de cada estado. Sai com código 1 se algo falhar.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-celular.mjs [pasta-de-capturas] [360x640,412x892] [estado,estado...]
// Cria duas contas novas (herói, missão aberta, sala de grupo e duelo entre elas).
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-celular";
const tamArg = process.argv[3] || "360x640,412x892";
const soArg = process.argv[4];
const BASE0 = "http://127.0.0.1:8765";
async function api(caminho, corpo, token, metodo = "POST") {
  const r = await fetch(BASE0 + caminho, { method: metodo, body: metodo === "GET" ? undefined : JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text(); // os turnos respondem em fluxo (SSE)
  try { return JSON.parse(texto); } catch { return {}; }
}
async function contaNova(prefixo = "cel") {
  const usuario = prefixo + Date.now().toString(36) + Math.floor(Math.random() * 1e4);
  return { usuario, token: (await api("/api/cadastro", { usuario, senha: "senha-de-teste-123" })).token };
}
async function comHeroi(prefixo) {
  const conta = await contaNova(prefixo);
  const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, conta.token);
  return { ...conta, ficha: ficha.id };
}
const A = await comHeroi("cela");
const B = await comHeroi("celb");
const saga = await api("/api/sagas", { personagemId: A.ficha }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { texto: "Olho em volta do cais." }, A.token);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, A.token);
const tok = A.token;
const T5 = B.token;
const historias = (await api("/api/grupos", null, B.token, "GET")).historias || [];
const grupo = await api("/api/grupos", { historiaId: historias[0] && historias[0].id, personagemId: B.ficha, convidados: [A.usuario] }, B.token);
const duelo = await api("/api/duelos", { adversario: A.usuario, personagemId: B.ficha }, B.token);
await api(`/api/duelos/${duelo.id}/aceitar`, { personagemId: A.ficha }, A.token);
// Combate (reteste de 10/12): outra conta na Prova da Guilda, já na luta com o Boneco de Aferição.
const C = await comHeroi("celd");
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, C.token);
const prova = await api("/api/sagas", { personagemId: C.ficha, roteiroId: "prova-da-guilda" }, C.token);
for (const corpo of [{ abertura: true }, { texto: "Cumprimento Quitéria e olho o quadro de contratos." }, { texto: "Faço a tentativa com cuidado." }])
  await api(`/api/sagas/${prova.id}/turnos`, corpo, C.token);
const MESAS = { grupo: grupo.id, duelo: duelo.id, combate: prova.id };
let falhas = 0;
const naoVerificados = [];
const SO = soArg ? soArg.split(",") : null;
const BASE = "http://127.0.0.1:8765";
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
const medir = () => {
  const vis = (el) => el.checkVisibility({ visibilityProperty: true, opacityProperty: true });
  const dlg = document.querySelector("dialog[open]");
  const raiz = dlg || document;
  const alvos = [];
  raiz.querySelectorAll("button, a[href], summary, input:not([type=hidden]), select, textarea, [role=tab], label.chip-escolha").forEach((el) => {
    if (!vis(el)) return;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return; // visualmente oculto
    if (el.matches("input[type=radio], input[type=checkbox]") && el.closest("label")) return;
    const st = getComputedStyle(el);
    if (st.opacity === "0") return;
    const min = el.matches(".stepper button, .atributo-stepper button, [class*=zoom] button, .mp-zoom button") ? 48 : 44;
    if (r.height < min - 0.5 || (r.width < min - 0.5 && !el.matches("input, select, textarea"))) {
      const t = (el.getAttribute("aria-label") || el.textContent || el.value || el.id || el.className || "").trim().replace(/\s+/g, " ").slice(0, 30);
      alvos.push(`${el.tagName.toLowerCase()}${el.id ? "#" + el.id : ""}${el.classList.length ? "." + [...el.classList].slice(0, 2).join(".") : ""} "${t}" ${Math.round(r.width)}x${Math.round(r.height)}`);
    }
  });
  const cortados = [];
  raiz.querySelectorAll("p, li, span, strong, h2, h3, h4, small, label, dd, dt, summary, button").forEach((el) => {
    if (!vis(el) || !el.textContent.trim()) return;
    // De propósito: texto só para leitor de tela, nome da etapa (o numeral fica) e nome do espaço do boneco em 2 linhas.
    if (el.closest(".visually-hidden, .mp-resumo") || el.matches(".etapa-nome, .inv-espaco-rotulo") || el.clientWidth <= 2) return;
    const st = getComputedStyle(el);
    if ((st.overflow === "hidden" || st.overflowX === "hidden" || st.textOverflow === "ellipsis") && el.scrollWidth > el.clientWidth + 1 && el.children.length === 0)
      cortados.push(`${el.tagName.toLowerCase()}.${[...el.classList].slice(0, 2).join(".")} "${el.textContent.trim().slice(0, 30)}"`);
  });
  const caixaAlta = [];
  raiz.querySelectorAll("*").forEach((el) => {
    if (el.children.length || !el.textContent.trim() || !vis(el)) return;
    if (getComputedStyle(el).textTransform === "uppercase") caixaAlta.push(el.textContent.trim().slice(0, 24));
  });
  const largos = [...document.querySelectorAll("body *")].filter((el) => { const r = el.getBoundingClientRect(); return r.width && r.right > innerWidth + 1 && getComputedStyle(el).position !== "fixed" && vis(el); }).slice(0, 4)
    .map((el) => el.tagName.toLowerCase() + "." + [...el.classList].slice(0, 2).join(".") + "#" + el.id + " r=" + Math.round(el.getBoundingClientRect().right));
  const d = dlg ? dlg.getBoundingClientRect() : null;
  return { sw: document.documentElement.scrollWidth, vw: innerWidth, dialogoLargo: d ? d.left < -1 || d.right > innerWidth + 1 : false, dialogo: d ? `${dlg.id || dlg.className} ${Math.round(d.left)}..${Math.round(d.right)} h${Math.round(d.height)}` : "",
    alvos, cortados: cortados.slice(0, 8), caixaAlta: [...new Set(caixaAlta)].slice(0, 12), largos };
};
async function nova(w, h, logado = true, token = tok) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: true, hasTouch: true });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  if (logado) await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(6000);
  p.on("pageerror", (e) => console.log("  pageerror", e.message));
  return { ctx, p };
}
const ESTADOS = {
  login: { logado: false, f: async (p) => {} },
  "criar-conta": { logado: false, f: async (p) => { await p.click("#auth-tab-criar"); } },
  herois: { f: async (p) => {} },
  saga: { f: async (p) => p.evaluate(() => document.querySelector("#tela-tab-saga").click()) },
  aventuras: { f: async (p) => p.evaluate(() => document.querySelector("#tela-tab-aventuras").click()) },
  duelos: { f: async (p) => p.evaluate(() => document.querySelector("#tela-tab-duelos").click()) },
  grupo: { f: async (p) => p.evaluate(() => document.querySelector("#tela-tab-grupo").click()) },
  amigos: { f: async (p) => p.evaluate(() => document.querySelector("#tela-tab-amigos").click()) },
  mochila: { f: async (p) => p.evaluate(() => document.querySelector("#hub-tab-mochila").click()) },
  tecnicas: { f: async (p) => p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click()) },
  missao: { f: async (p) => p.evaluate(() => document.querySelector("#hub-tab-missao").click()) },
  treino: { f: async (p) => p.evaluate(() => document.querySelector("#tela-tab-duelos").click()) },
  loja: { f: async (p) => p.evaluate(() => window.abrirLoja()) },
  perfil: { f: async (p) => p.evaluate(() => document.querySelector("#abrir-perfil").click()) },
  "perfil-editar": { f: async (p) => { await p.evaluate(() => document.querySelector("#abrir-perfil").click()); await p.waitForTimeout(1000); await p.evaluate(() => document.querySelector("#perfil-tab-editar").click()); } },
  feedback: { f: async (p) => p.evaluate(() => document.querySelector("#abrir-feedback").click()) },
  aparencia: { f: async (p) => p.evaluate(() => document.querySelector("details.aparencia > summary").click()) },
  changelog: { logado: false, caminho: "/changelog", f: async (p) => {} },
  jogo: { jogo: true, f: async (p) => {} },
  "jogo-diario": { jogo: true, f: async (p) => p.evaluate(() => document.querySelector('.jogo-folha-botao[data-folha-aba="tab-diario"]').click()) },
  "jogo-missao": { jogo: true, f: async (p) => p.evaluate(() => document.querySelector('.jogo-folha-botao[data-folha-aba="tab-missao"]').click()) },
  "jogo-mapa": { jogo: true, f: async (p) => p.evaluate(() => document.querySelector("#jogo-abrir-mapa").click()) },
  "jogo-ficha": { jogo: true, f: async (p) => p.evaluate(() => document.querySelector("#abrir-ficha-aventura").click()) },
  "jogo-inventario": { jogo: true, f: async (p) => p.evaluate(() => { const b = document.querySelector('.jogo-folha-botao[data-folha-aba="tab-inventario"], #abrir-inventario-aventura, [data-folha-aba*=invent]'); b && b.click(); }) },
  "jogo-abandonar": { jogo: true, f: async (p) => { await p.evaluate(() => document.querySelector("#jogo .jogo-menu > summary").click()); await p.waitForTimeout(200); await p.evaluate(() => { const a = document.querySelector("#abandonar"); a && a.click(); }); } },
  "grupo-mesa": { tok: () => T5, f: async (p) => { await p.evaluate((id) => window.rpgGrupo.abrir(id), MESAS.grupo); } },
  duelo: { tok: () => T5, f: async (p) => { await p.evaluate((id) => window.rpgDuelos.abrir(id), MESAS.duelo); } },
  "criacao-1": { tok: async () => (await contaNova("celc")).token, f: async (p) => p.evaluate(() => document.querySelector("#abrir-ficha").click()) },
  "criacao-2": { tok: async () => (await contaNova("celc")).token, f: async (p) => passos(p, 1) },
  "criacao-3": { tok: async () => (await contaNova("celc")).token, f: async (p) => passos(p, 2) },
  "criacao-4": { tok: async () => (await contaNova("celc")).token, f: async (p) => passos(p, 3) },
  "criacao-5": { tok: async () => (await contaNova("celc")).token, f: async (p) => passos(p, 4) },
  // Mesa de dados: uma ação com teste (Furtividade, no narrador falso) abre a bandeja compacta.
  "jogo-dados": { jogo: true, f: async (p, tam) => {
    await p.fill("#texto", tam.startsWith("360") ? "Me escondo furtivo entre as redes do cais, longe dos olhos." : "Tento persuadir o pescador a me contar do farol.");
    await p.click("#acao button[type=submit]"); await p.waitForTimeout(600);
  } },
  "jogo-menu": { jogo: true, f: async (p) => p.evaluate(() => document.querySelector("#jogo .jogo-menu > summary").click()) },
  "jogo-combate": { tok: () => C.token, f: async (p) => { await p.evaluate((id) => abrirSaga(id), MESAS.combate); await p.waitForTimeout(1500); } },
};
async function passos(p, n) {
  await p.evaluate(() => document.querySelector("#abrir-ficha").click()); await p.waitForTimeout(1200);
  await p.fill("#nome", "Teste");
  await p.fill("#idade", "19");
  for (let i = 0; i < n; i++) { await p.evaluate(() => document.querySelector("#confirmar-ficha").click()); await p.waitForTimeout(700); }
}
for (const tam of tamArg.split(",")) {
  const [w, h] = tam.split("x").map(Number);
  for (const [nome, e] of Object.entries(ESTADOS)) {
    if (SO && !SO.includes(nome)) continue;
    const { ctx, p } = await nova(w, h, e.logado !== false, e.tok ? await e.tok() : tok);
    try {
      await p.goto(BASE + (e.caminho || "/")); await p.waitForTimeout(1600);
      if (e.jogo) {
        // Redesenho de Heróis (19/12): a aventura em andamento continua por Aventuras › Em andamento.
        await p.evaluate(() => { document.querySelector("#tela-tab-aventuras").click(); document.querySelector("#aventuras-vista-andamento").click(); }); await p.waitForTimeout(1200);
        await p.evaluate(() => { const c = document.querySelector("#aventuras-lista .carta-acao"); c && c.click(); }); await p.waitForTimeout(2200);
        const d = await p.$("#retomar-dialog[open] [data-retomar=continuar]"); if (d) { await d.click(); await p.waitForTimeout(800); }
        const dic = await p.$("#tutorial-dica:not([hidden]) #tutorial-dica-pular"); if (dic) { await dic.click(); await p.waitForTimeout(300); }
      }
      await e.f(p, tam); await p.waitForTimeout(nome === "jogo-dados" ? 300 : 1200);
      const m = await p.evaluate(medir);
      const erros = [];
      if (m.sw > w) erros.push("rola de lado (" + m.sw + " px): " + m.largos.join(" | "));
      if (m.dialogoLargo) erros.push("modal mais largo que a tela: " + m.dialogo);
      if (m.alvos.length) erros.push("alvos abaixo de 44/48 px: " + m.alvos.join(" | "));
      if (m.cortados.length) erros.push("texto cortado: " + m.cortados.join(" | "));
      if (m.caixaAlta.length) erros.push("caixa alta: " + m.caixaAlta.join(" | "));
      if (nome === "jogo-combate") {
        const c = await p.evaluate(() => { const q = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return { t: r.top, b: r.bottom }; };
          return { combate: !!document.querySelector("#cena-combate:not([hidden])"), texto: q("#texto"), agir: q("#acao button[type=submit]"), acao: q("#acao"), ih: innerHeight }; });
        if (!c.combate) erros.push("não entrou em combate (Prova da Guilda)");
        for (const k of ["acao", "texto", "agir"]) if (c[k].t < 0 || c[k].b > c.ih + 0.5) erros.push(`${k} fora da tela em combate (${Math.round(c[k].t)}–${Math.round(c[k].b)} de ${c.ih})`);
      }
      if (nome === "jogo") {
        const agir = await p.evaluate(() => { const r = document.querySelector("#acao button[type=submit]").getBoundingClientRect(); return { b: r.bottom, h: r.height }; });
        if (agir.b > h || agir.h < 44) erros.push(`"Agir" fora da dobra ou pequeno (${Math.round(agir.b)} > ${h}?)`);
      }
      if (nome === "jogo-dados") {
        const mesa = await p.evaluate(() => {
          const d = document.querySelector("#jogo .mesa-dados"); const r = d && d.checkVisibility() ? d.getBoundingClientRect() : null;
          const lancar = [...document.querySelectorAll("#jogo button")].find((x) => x.checkVisibility() && /Lançar/.test(x.textContent));
          const l = lancar ? lancar.getBoundingClientRect() : null;
          return { alto: r ? Math.round(r.height) : 0, lancar: l ? Math.round(l.bottom) : 0, lancarAlto: l ? Math.round(l.height) : 0 };
        });
        if (!mesa.alto || mesa.alto > 240) erros.push(`bandeja de dados ausente ou alta demais (${mesa.alto} px)`);
        if (mesa.lancar && (mesa.lancar > h || mesa.lancarAlto < 44)) erros.push(`"Lançar o d20" fora da dobra ou pequeno (${mesa.lancar})`);
        console.log(`      bandeja ${mesa.alto} px · "Lançar o d20" até ${mesa.lancar} px (rola sozinho quando não aparece)`);
      }
      if (erros.length) falhas++;
      console.log((erros.length ? "FALHA" : "OK   ") + ` ${tam} ${nome}${m.dialogo ? " · " + m.dialogo : ""}`);
      erros.forEach((x) => console.log("      " + x));
      await p.screenshot({ path: `${out}/${nome}-${tam}.png` });
    } catch (err) { falhas++; console.log(`FALHA ${tam} ${nome}: não abriu (${err.message.split("\n")[0]})`); }
    await ctx.close();
  }
}
await b.close();
// Do checklist do prompt, o que este roteiro não alcança no modo falso, com o motivo.
console.log("\nNão verificado aqui (com o motivo):");
console.log("  - loja do mercador dentro da missão: não aparece na primeira cena da missão de teste;");
console.log("  - mesa de dados 3D: o Chrome sem GPU daqui roda a mesa em 2D; o 3D precisa de aparelho de verdade.");
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
