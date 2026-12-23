// UX5-06 (auditoria de UX de 09/12/2026): botões e visual de jogo. Em 360×740, 390×844, 1440×900 e 1920×1080:
//   - botões: lista os botões visíveis de cada tela (login, Heróis, Tela do Herói com Mochila/Técnicas/Missão, Saga,
//     Aventuras, Duelos com os 3 modos, Campanha com os 3 modos, Amigos, Loja com as 6 abas, Perfil e saguão) e falha
//     se algum não for .botao-selo, .botao-contorno ou .botao-icone (ou .botao-marca, a variante de marca do
//     secundário). Ficam de fora os componentes que não são botões de ação: abas, chips de filtro, cartões e tiles
//     clicáveis, o HUD e os itens do menu da conta (ver EXCECOES);
//   - primário: carmim com relevo (gradiente), raio do sistema, um só por tela fora dos cartões; desabilitado com o
//     motivo escrito (aria-describedby); foco em ouro;
//   - marca: Discord, WhatsApp e Grupo VIP com a mesma altura e o mesmo raio do primário;
//   - cartões: moldura na cor do rank, selo em losango e nenhum selo "Disponível";
//   - abas internas (hub, Loja, Perfil): pílula com ícone; na Loja nenhuma aba nem filtro cortado;
//   - movimento: troca de aba desliza e o contador do HUD sobe com brilho; com prefers-reduced-motion nada anima;
//   - tipografia: versalete (IM Fell SC) só em títulos e botões; no máximo 2 tamanhos de texto de apoio por cartão.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   SAGUAO_TOKEN e SAGUAO_SALA (opcionais): uma conta com rank e a sala aberta por ela, para medir o saguão.
//   node scripts/ux/checar-ux5-visual.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux5-visual";
const TAMANHOS = [[360, 740], [390, 844], [1440, 900], [1920, 1080]]
  .filter(([w, h]) => !process.env.SO || process.env.SO.split(",").includes(w + "x" + h));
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
const A = await conta("ux5v", "Taro");
const B = await conta("ux5w", "Iara");
// Um duelo esperando o A (Aceitar/Recusar) e um pedido de amizade para o A (Aceitar/Recusar).
await api("/api/duelos", { adversario: A.usuario, personagemId: B.ficha }, B.token);
await api("/api/amigos/pedidos", { usuario: A.usuario }, B.token);
// Um duelo em andamento para a tela do duelo (Render-se).
const duelo = await api("/api/duelos", { adversario: B.usuario, personagemId: A.ficha }, A.token);
await api(`/api/duelos/${duelo.id}/aceitar`, { personagemId: B.ficha }, B.token);

// Componentes que não são botões de ação (sistema-de-design.md, "Botões e visual de jogo").
const EXCECOES = [
  "[role=tab]", "[role=tablist] *", ".segmentado *",                       // abas e seletor segmentado
  ".chip-escolha", ".tec-filtro", ".loja-filtro", ".inv-filtro", ".loja-mais-filtros *", // chips de filtro
  ".hud-heroi", ".hud-moedas", ".avisos > summary", "#menu-conta > summary", ".menu-conta-lista *", // HUD e menu da conta
  ".carrossel-bolinha", ".carrossel-seta",                                   // navegação do carrossel (setas e bolinhas)
  ".ficha-nome", ".inv-espaco", ".inv-celula", ".inv-ampliar", ".tec-carta", ".tec-mao-carta", ".medalha-tile",
  ".loja-cartao-abrir", ".saguao-assento-botao", ".bestiario-grade *", ".stat-tile", ".amigo-cartao .avatar",
  ".desafio-recentes-lista *", ".regra-curta > summary", ".duelo-oponente *", // cartões, tiles, dicas "?" e o nome no título do duelo
  ".ficha-apagar", ".hub-barra-acao",                                         // lixeira do cartão (ícone) e Ficha (peso de aba)
  ".fechar-x",                                                               // o × padrão (UX5-03), terciário de ícone
  ".placar-retrato", ".atalho",                                              // retrato do placar e cartões de jogada do duelo
];
function botoesFora(excecoes) {
  const sistema = ".botao-selo, .botao-contorno, .botao-icone, .botao-marca";
  return [...document.querySelectorAll("button, a[class*=botao], summary[class*=botao]")]
    .filter((e) => e.checkVisibility() && e.getBoundingClientRect().width > 2 && !e.closest("dialog:not([open]), [inert]"))
    .filter((e) => !e.matches(sistema) && !excecoes.some((x) => e.matches(x)))
    .map((e) => (e.id ? "#" + e.id : e.tagName.toLowerCase()) + (e.classList.length ? "." + [...e.classList].join(".") : "")
      + " «" + (e.getAttribute("aria-label") || e.textContent).trim().replace(/\s+/g, " ").slice(0, 24) + "»");
}
function primarios() {
  const raiz = document.querySelector("dialog[open]") || document;
  const raio = getComputedStyle(document.documentElement).getPropertyValue("--botao-raio").trim();
  const vis = [...raiz.querySelectorAll(".botao-selo")].filter((e) => e.checkVisibility() && e.getBoundingClientRect().width > 2);
  const fora = vis.filter((e) => !e.closest(".carta-carrossel, .card-personagem, li, .duelos-lista, .pendencia"));
  const ruins = vis.filter((e) => {
    const cs = getComputedStyle(e);
    if (e.disabled) {
      const motivo = (e.getAttribute("aria-describedby") || "").split(/\s+/).map((id) => document.getElementById(id)).filter(Boolean);
      return !motivo.some((m) => m.textContent.trim()) && !e.title;
    }
    return !/gradient/.test(cs.backgroundImage) || Math.abs(parseFloat(cs.borderTopLeftRadius) - parseFloat(raio) * 16) > 1;
  }).map((e) => (e.id || e.textContent.trim().slice(0, 18)));
  return { fora: fora.map((e) => e.textContent.trim().replace(/\s+/g, " ").slice(0, 22)), ruins };
}
function cartoes() {
  const cartas = [...document.querySelectorAll(".carta-carrossel")].filter((c) => c.checkVisibility());
  const cores = { E: "--rank-e", D: "--rank-d", C: "--rank-c", B: "--rank-b", A: "--rank-a", S: "--rank-s" };
  const raiz = getComputedStyle(document.documentElement);
  const rgb = (v) => { const d = document.createElement("i"); d.style.color = v; document.body.append(d); const c = getComputedStyle(d).color; d.remove(); return c; };
  const ruins = [];
  let tamanhos = 0;
  for (const c of cartas) {
    const r = c.dataset.rank;
    if (r && cores[r] && getComputedStyle(c).borderTopColor !== rgb(raiz.getPropertyValue(cores[r]).trim())) ruins.push("moldura " + r);
    const selo = c.querySelector(".carta-rank");
    if (selo && !/polygon/.test(getComputedStyle(selo, "::after").clipPath)) ruins.push("selo quadrado " + r);
    const disp = [...c.querySelectorAll(".carta-status")].filter((s) => /Dispon/.test(s.textContent));
    if (disp.length) ruins.push("selo Disponível");
    // Texto de apoio (sem o título e os botões): no máximo 2 tamanhos.
    const t = new Set([...c.querySelectorAll(".carta-corpo :is(p, span, li, strong):not(.carta-titulo, .carta-titulo *)")]
      .filter((e) => e.checkVisibility() && e.textContent.trim() && !e.closest("button")).map((e) => getComputedStyle(e).fontSize));
    tamanhos = Math.max(tamanhos, t.size);
  }
  return { n: cartas.length, ruins: [...new Set(ruins)], tamanhos };
}
function versaleteFora() {
  const raiz = document.querySelector("dialog[open]") || document.body;
  return [...raiz.querySelectorAll("p, span, label, small, li, dd, dt, strong, em, a")]
    .filter((e) => e.checkVisibility() && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()))
    // Títulos de cartão em <p> também são títulos: o oponente do duelo, o pacote de Diamantes, o mestre, a aula e o
    // placar do duelo (nomes, PV e "VS", que funcionam como título da tela).
    .filter((e) => !e.closest("h1, h2, h3, h4, h5, legend, button, summary, [role=tab], .botao-marca, .carta-titulo, .duelo-oponente, .dia-titulo, .dia-nome, .tec-mestre-nome, .tec-aula-nome, .tec-poder-nome, .placar, .visually-hidden, .hud-heroi, svg"))
    .filter((e) => { const cs = getComputedStyle(e); return /IM Fell English SC/.test(cs.fontFamily.split(",")[0]) || cs.fontVariantCaps === "small-caps"; })
    .map((e) => e.tagName.toLowerCase() + (e.className && typeof e.className === "string" ? "." + e.className.split(" ")[0] : "") + " «" + e.textContent.trim().slice(0, 20) + "»");
}
function abasPilula(sel) {
  const lista = document.querySelector(sel);
  if (!lista || !lista.checkVisibility()) return null;
  const caixa = lista.getBoundingClientRect();
  const abas = [...lista.querySelectorAll("[role=tab]")].filter((a) => a.checkVisibility());
  const cortadas = abas.filter((a) => { const r = a.getBoundingClientRect(); const rot = a.querySelector(".aba-rotulo");
    return r.left < caixa.left - 1 || r.right > caixa.right + 1 || r.right > innerWidth + 1 || (rot && rot.scrollWidth > rot.clientWidth + 1); })
    .map((a) => a.textContent.trim());
  return { pilula: parseFloat(getComputedStyle(lista).borderTopLeftRadius) >= 12, icones: abas.every((a) => a.querySelector("svg.aba-icone")), cortadas, n: abas.length };
}

const SAGUAO_TOKEN = process.env.SAGUAO_TOKEN, SAGUAO_SALA = process.env.SAGUAO_SALA;
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const celular = w < 1024;
  const novo = async (token, movimento = "no-preference") => {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768, reducedMotion: movimento });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { if (t) localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token || "");
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    await p.goto(BASE + "/"); await p.waitForTimeout(1800);
    return { ctx, p };
  };
  const medirTela = async (p, nome, { primario = true } = {}) => {
    await p.waitForTimeout(700);
    const fora = await p.evaluate(botoesFora, EXCECOES);
    ok(!fora.length, `${tam} ${nome}: todo botão é primário, secundário ou terciário${fora.length ? " (fora: " + fora.join(" | ") + ")" : ""}`);
    const pr = await p.evaluate(primarios);
    ok(!pr.ruins.length, `${tam} ${nome}: primário com relevo e raio do sistema; desabilitado com motivo${pr.ruins.length ? " (" + pr.ruins.join(", ") + ")" : ""}`);
    if (primario) ok(pr.fora.length <= 1, `${tam} ${nome}: no máximo 1 CTA principal fora dos cartões (${pr.fora.join(", ") || "nenhum"})`);
    const vs = await p.evaluate(versaleteFora);
    ok(!vs.length, `${tam} ${nome}: versalete só em títulos e botões${vs.length ? " (" + vs.slice(0, 6).join(" | ") + ")" : ""}`);
  };

  // ------------------------------------------------------------------ login (marca)
  {
    const { ctx, p } = await novo(null);
    await medirTela(p, "login", { primario: false });
    const m = await p.evaluate(() => {
      const r = (e) => ({ h: Math.round(e.getBoundingClientRect().height), raio: getComputedStyle(e).borderTopLeftRadius });
      return { marcas: [...document.querySelectorAll("#auth .botao-marca")].filter((e) => e.checkVisibility()).map(r),
        raio: getComputedStyle(document.documentElement).getPropertyValue("--botao-raio").trim(), icones: [...document.querySelectorAll("#auth .botao-marca")].every((e) => e.querySelector("svg")) };
    });
    ok(m.marcas.length === 2 && m.icones && m.marcas.every((x) => Math.abs(parseFloat(x.raio) - parseFloat(m.raio) * 16) <= 1 && x.h >= 44),
      `${tam} login: Discord e Grupo VIP com o raio do sistema, ≥ 44 px e o ícone da marca (${JSON.stringify(m.marcas)})`);
    await p.screenshot({ path: `${out}/login-${tam}.png` });
    await ctx.close();
  }

  const { ctx, p } = await novo(A.token);
  const aba = async (t) => { await p.evaluate((t) => document.querySelector("#tela-tab-" + t).click(), t); await p.waitForTimeout(900); };

  // ------------------------------------------------------------------ Heróis e Tela do Herói
  await aba("herois");
  await medirTela(p, "Heróis");
  await p.screenshot({ path: `${out}/herois-${tam}.png` });
  await p.evaluate(() => window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(true)); await p.waitForTimeout(500);
  const hub = await p.evaluate(abasPilula, "#hub > .hub-barra");
  ok(hub && hub.pilula && hub.icones && !hub.cortadas.length, `${tam} hub: abas em pílula com ícone, nenhuma cortada (${JSON.stringify(hub)})`);
  for (const t of ["mochila", "tecnicas", "missao"]) {
    await p.evaluate((t) => document.querySelector("#hub-tab-" + t).click(), t);
    await medirTela(p, "herói/" + t);
  }
  const animaAba = await p.evaluate(() => getComputedStyle(document.querySelector("#hub-painel-missao")).animationName);
  ok(animaAba === "aba-entra", `${tam} troca de aba desliza (${animaAba})`);
  const brilho = await p.evaluate(async () => {
    const el = document.querySelector("#hud-diamantes"); const antes = Number(el.dataset.valor || el.textContent) || 0;
    window.rpgHudDiamantes(antes + 7);
    await new Promise((r) => setTimeout(r, 120));
    const meio = { brilho: el.closest(".hud-chip").hasAttribute("data-brilho"), texto: el.textContent };
    await new Promise((r) => setTimeout(r, 900));
    const fim = el.textContent;
    window.rpgHudDiamantes(antes);
    return { ...meio, fim, alvo: String(antes + 7) };
  });
  ok(brilho.brilho && brilho.fim === brilho.alvo, `${tam} HUD: o número sobe até ${brilho.alvo} com brilho (meio "${brilho.texto}", fim "${brilho.fim}")`);
  await p.evaluate(() => window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(false));

  // ------------------------------------------------------------------ Saga e Aventuras (cartões por rank)
  await aba("saga");
  await medirTela(p, "Saga");
  const c = await p.evaluate(cartoes);
  ok(c.n > 0 && !c.ruins.length, `${tam} Saga: ${c.n} cartões com moldura do rank, selo em losango e sem "Disponível"${c.ruins.length ? " (" + c.ruins.join(", ") + ")" : ""}`);
  ok(c.tamanhos <= 2, `${tam} Saga: no máximo 2 tamanhos de texto de apoio por cartão (${c.tamanhos})`);
  await p.screenshot({ path: `${out}/saga-${tam}.png` });
  await aba("aventuras");
  await medirTela(p, "Aventuras");

  // ------------------------------------------------------------------ Duelos e Campanha (cada modo)
  await aba("duelos");
  for (const modo of celular ? ["amistoso", "ranqueada", "treino"] : [null]) {
    if (modo) await p.evaluate((m) => { const b = document.querySelector(`#duelos-modos [data-modo="${m}"]`); b && b.click(); }, modo);
    await medirTela(p, "Duelos" + (modo ? "/" + modo : ""), { primario: celular });
  }
  await p.evaluate(() => { const b = document.querySelector('#duelos-modos [data-modo="amistoso"]'); b && b.click(); });
  await p.screenshot({ path: `${out}/duelos-${tam}.png` });
  await aba("grupo");
  for (const modo of celular ? ["abrir", "codigo", "mesas"] : [null]) {
    if (modo) await p.evaluate((m) => { const b = document.querySelector(`#grupo-modos [data-modo="${m}"]`); b && b.click(); }, modo);
    await medirTela(p, "Campanha" + (modo ? "/" + modo : ""), { primario: celular });
  }
  await aba("amigos");
  await medirTela(p, "Amigos");

  // ------------------------------------------------------------------ Loja (6 abas) e Perfil
  await p.evaluate(() => document.querySelector("#abrir-loja").click()); await p.waitForTimeout(900);
  const loja = await p.evaluate(abasPilula, "#loja-dialog .loja-abas");
  ok(loja && loja.pilula && loja.icones && loja.n === 6 && !loja.cortadas.length, `${tam} Loja: 6 abas em pílula com ícone, nenhuma cortada (${JSON.stringify(loja)})`);
  const filtros = await p.evaluate(() => { const f = [...document.querySelectorAll("#mesa-filtros > button")].filter((b) => b.checkVisibility());
    const caixa = document.querySelector("#loja-dialog").getBoundingClientRect();
    return { n: f.length, cortados: f.filter((b) => { const r = b.getBoundingClientRect(); return r.right > caixa.right + 1 || r.right > innerWidth + 1; }).map((b) => b.textContent.trim()) }; });
  ok(filtros.n > 0 && !filtros.cortados.length, `${tam} Loja → Visuais: ${filtros.n} filtros, nenhum cortado${filtros.cortados.length ? " (" + filtros.cortados.join(", ") + ")" : ""}`);
  await medirTela(p, "Loja/visuais", { primario: false });
  await p.screenshot({ path: `${out}/loja-${tam}.png` });
  for (const t of ["equipamentos", "pocoes", "pergaminhos", "servicos", "diamantes"]) {
    await p.evaluate((t) => document.querySelector("#loja-tab-" + t).click(), t);
    await medirTela(p, "Loja/" + t, { primario: false });
  }
  await p.evaluate(() => document.querySelector("#loja-dialog").close()); await p.waitForTimeout(300);
  await p.evaluate(() => { document.querySelector("#menu-conta").open = true; document.querySelector("#abrir-perfil").click(); }); await p.waitForTimeout(900);
  const perfil = await p.evaluate(abasPilula, "#perfil-dialog .perfil-abas");
  ok(perfil && perfil.pilula && !perfil.cortadas.length, `${tam} Perfil: abas em pílula, nenhuma cortada (${JSON.stringify(perfil)})`);
  await medirTela(p, "Perfil", { primario: false });
  await p.evaluate(() => document.querySelector("#perfil-dialog").close());

  // ------------------------------------------------------------------ duelo: Render-se é um secundário isolado
  if (duelo.id) {
    await p.evaluate((id) => window.rpgDuelos.abrir(id), duelo.id); await p.waitForTimeout(1500);
    await medirTela(p, "duelo", { primario: false });
    const r = await p.evaluate(() => { const b = document.querySelector("#duelo-render");
      return { contorno: b.matches(".botao-contorno"), sozinho: !b.parentElement.textContent.replace(b.textContent, "").trim() }; });
    ok(r.contorno && r.sozinho, `${tam} duelo: "Render-se" é botão secundário fora do parágrafo (${JSON.stringify(r)})`);
    await p.screenshot({ path: `${out}/duelo-${tam}.png` });
  }
  await ctx.close();

  // ------------------------------------------------------------------ movimento reduzido
  {
    const { ctx: c2, p: p2 } = await novo(A.token, "reduce");
    await p2.evaluate(() => document.querySelector("#tela-tab-saga").click()); await p2.waitForTimeout(500);
    const m = await p2.evaluate(() => ({ aba: getComputedStyle(document.querySelector("#tela-saga")).animationName,
      botao: getComputedStyle(document.querySelector(".botao-selo")).transitionDuration }));
    ok(m.aba === "none" && /^0s(, 0s)*$/.test(m.botao), `${tam} prefers-reduced-motion: sem deslize de aba nem transição de botão (${m.aba}, ${m.botao})`);
    await c2.close();
  }

  // ------------------------------------------------------------------ saguão (precisa de uma sala aberta)
  if (SAGUAO_TOKEN && SAGUAO_SALA) {
    const { ctx: c3, p: p3 } = await novo(SAGUAO_TOKEN);
    try {
      await p3.evaluate((id) => window.rpgGrupo.abrir(id), SAGUAO_SALA); await p3.waitForTimeout(1500);
      await medirTela(p3, "saguão");
      const marca = await p3.evaluate(() => {
        const ms = [...document.querySelectorAll("#grupo-mesa .botao-marca")].filter((e) => e.checkVisibility());
        const ref = document.querySelector("#saguao-copiar");
        const h = (e) => Math.round(e.getBoundingClientRect().height);
        return { n: ms.length, iguais: ms.every((e) => Math.abs(h(e) - h(ref)) <= 2 && getComputedStyle(e).borderTopLeftRadius === getComputedStyle(ref).borderTopLeftRadius), icones: ms.every((e) => e.querySelector("svg")) };
      });
      ok(marca.n >= 1 && marca.iguais && marca.icones, `${tam} saguão: WhatsApp e Discord com a altura e o raio dos outros botões e o ícone da marca (${JSON.stringify(marca)})`);
      await p3.screenshot({ path: `${out}/saguao-${tam}.png` });
    } catch (e) { ok(false, `${tam} saguão: não abriu (${e.message.slice(0, 80)})`); }
    await c3.close();
  } else console.log(`(pulei o saguão em ${tam}: defina SAGUAO_TOKEN e SAGUAO_SALA)`);
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
