// Caixa vazia (frente UX caixas vazias, 22/12): o Erick viu, no computador, "uma caixa vazia ao lado das moedas" na
// barra de cima. Este checador passa pelas telas principais e FALHA se aparecer um elemento VISÍVEL que parece caixa e
// não tem nada dentro: sem texto, sem ícone/imagem/campo, mas com borda, fundo próprio ou sombra e pelo menos 8×8 px.
// Não contam: elementos escondidos (hidden, display:none, fora da tela, opacidade 0), peças com SVG/imagem/canvas/
// campo, conteúdo de ::before/::after (ícones de CSS) e medidores/barras (role progressbar/meter ou trilho com
// preenchimento dentro). Os casos intencionais ficam na lista INTENCIONAIS, cada um com o porquê.
// Roda duas contas — a de teste (40 turnos/dia, chip "0/40") e uma Pro (sem teto, chip "∞", `pro_ate` no futuro) —
// em Heróis, Ficha, Aventuras, Duelos, Rankings, saguão da mesa e missão, nos 3 tamanhos da casa (360×640, 412×892,
// 1366×768) e nos temas claro e escuro.
// Semente (22/12, frente checadores-familia): o caminho do jogador novo — cadastro com o aceite do termo, herói, o Farol
// (abertura), a conclusão do Farol, a Prova da Guilda até o rank E e só então a sala da mesa. Cada passo é conferido
// contra o servidor; semente que não chega aonde deve é FALHA e para (antes, a sala caía no portão de rank e o saguão
// era pulado com um "aviso").
//   DATABASE_PATH=/tmp/rpg-ux-vazios.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=50 python -m app.main
//   npm install --no-save --prefix /tmp/pw playwright  (fora do repositório, como no CI)
//   DATABASE_PATH=/tmp/rpg-ux-vazios.sqlite NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-caixas-vazias.mjs [pasta-de-capturas]
// O DATABASE_PATH tem de ser o mesmo do servidor: é por ele que a conta Pro ganha `pro_ate` e o Farol fica concluído
// (python3 + sqlite3).
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const BANCO = process.env.DATABASE_PATH;
const out = process.argv[2] || "/tmp/caixas-vazias";
const TAMANHOS = [[360, 640], [412, 892], [1366, 768]];
const TEMAS = (process.env.TEMAS || "light,dark").split(",");
// Seletor → porquê. Vazio de propósito e com cara de caixa só se for desenho (não um slot que espera conteúdo).
const INTENCIONAIS = {
  // Amostra de cor da legenda do mapa: a cor é o conteúdo e o rótulo vem logo ao lado, no mesmo item.
  ".mp-legenda-marca": "amostra da legenda do mapa",
  // Bolinha de status no canto do avatar (retrato.js, data-status online/ocupado/offline): a cor é o conteúdo e o texto do
  // status fica ao lado do nome. Apareceu quando o saguão voltou a ser medido (22/12, frente checadores-familia).
  ".avatar-status": "bolinha de status do avatar",
};
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) },
    signal: AbortSignal.timeout(20000) });
  const texto = await r.text(); // os turnos respondem em fluxo (SSE): aí só importa o status.
  try { return { status: r.status, ...JSON.parse(texto) }; } catch { return { status: r.status }; }
}
// Semente que não chega aonde deve é falha e para aqui: medir uma tela sem o que ela deveria mostrar seria passe livre.
const semente = (c, m, r) => { ok(c, `semente: ${m}` + (c ? "" : ` (${r ? r.status + " " + (r.codigo || "") + " " + (r.mensagem || r.detail || "") : "sem resposta"})`));
  if (!c) { console.log(`${falhas} falha(s)`); process.exit(1); } };
// Conclusão do Farol (padrão de checar-aventuras.mjs): o narrador falso não fecha missão, então o contador que o motor grava
// ao concluir (conclusoesXp, lido por app/guilda.descobriu_guilda) entra direto no banco do servidor local.
const concluirFarol = (fichaId) => execFileSync("python3", ["-c", `import json, os, sqlite3, sys
if not os.path.exists(sys.argv[1]): sys.exit("banco do servidor não encontrado: " + sys.argv[1] + " (use o mesmo DATABASE_PATH do servidor)")
c = sqlite3.connect(sys.argv[1], timeout=20)
ficha = json.loads(c.execute("SELECT sheet_json FROM characters WHERE id = ?", (sys.argv[2],)).fetchone()[0])
ficha["conclusoesXp"] = {"farol-de-vespera": 1}
c.execute("UPDATE characters SET sheet_json = ? WHERE id = ?", (json.dumps(ficha, ensure_ascii=False), sys.argv[2]))
c.commit()`, BANCO, fichaId], { stdio: "inherit" });

// ------------------------------------------------------------------ semente
async function semear(rotulo, pro) {
  const usuario = "cx" + rotulo + Date.now().toString(36) + Math.floor(Math.random() * 1e4);
  const cadastro = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const { token } = cadastro;
  semente(Boolean(token), `${rotulo}: conta nova com o termo de conduta aceito no cadastro`, cadastro);
  if (!BANCO) { semente(false, "conta Pro e Farol concluído precisam de DATABASE_PATH (o mesmo do servidor)"); }
  if (pro) {
    execFileSync("python3", ["-c", "import sqlite3,sys;c=sqlite3.connect(sys.argv[1]);"
      + "c.execute('UPDATE users SET pro_ate=2000000000 WHERE username=?',(sys.argv[2],));c.commit()", BANCO, usuario]);
  }
  // O aceite pela rota do termo (o caminho da conta antiga) continua valendo e não atrapalha a conta nova.
  const termo = await api("/api/termo");
  const aceite = await api("/api/eu/termo", { versao: termo.versao }, token);
  semente(aceite.status === 200, `${rotulo}: termo ${termo.versao} aceito`, aceite);
  const eu = await api("/api/eu", null, token);
  const j = eu.jogador || eu;
  ok(pro ? j.turnosLimite == null : j.turnosLimite > 0, `${rotulo}: plano ${j.plano}, turnos ${j.turnosUsados}/${j.turnosLimite ?? "sem teto"}`);
  const ficha = await api("/api/personagens", { nome: "Ilsa Brandão", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  semente(Boolean(ficha.id), `${rotulo}: herói criado`, ficha);
  // O Farol: a primeira missão do herói novo, com a abertura narrada.
  const farol = await api("/api/sagas", { personagemId: ficha.id }, token);
  semente(farol.status === 200 && farol.roteiroId === "farol-de-vespera", `${rotulo}: o Farol abre para o herói novo`, farol);
  const abertura = await api(`/api/sagas/${farol.id}/turnos`, { abertura: true }, token);
  semente(abertura.status === 200, `${rotulo}: a abertura do Farol é narrada (termo aceito)`, abertura);
  // O portão é do servidor: sem a primeira missão concluída, a Prova não abre.
  const cedo = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "prova-da-guilda" }, token);
  semente(cedo.status === 409 && cedo.codigo === "rank_insuficiente", `${rotulo}: antes de concluir o Farol, a Prova fica no portão de rank`, cedo);
  concluirFarol(ficha.id);
  // A Prova da Guilda (rank E) abre a sala da mesa; a missão seguinte fica aberta para a tela do jogo.
  const prova = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "prova-da-guilda" }, token);
  semente(prova.status === 200 && Boolean(prova.id), `${rotulo}: com o Farol concluído, a Prova da Guilda abre`, prova);
  const agir = (texto) => api(`/api/sagas/${prova.id}/turnos`, texto ? { texto } : { abertura: true }, token);
  for (const texto of [null, "Cumprimento Quitéria e olho o quadro de contratos.", "Faço a tentativa com cuidado."]) {
    const r = await agir(texto);
    semente(r.status === 200, `${rotulo}: turno da Prova narrado: ${texto || "abertura"}`, r);
  }
  // Os turnos chegam em fluxo (SSE): o fim do combate não vem num JSON; seis ataques bastam no narrador falso.
  for (let i = 0; i < 6; i++) await agir("Ataco o Boneco de Aferição com a espada.");
  await agir("Levanto a viga e protejo o recruta primeiro.");
  const guilda = await api(`/api/personagens/${ficha.id}/guilda`, null, token);
  semente(guilda.rank === "E", `${rotulo}: a Prova fecha com rank E (rank ${guilda.rank})`, guilda);
  const grupo = await api("/api/grupos", { historiaId: "grupo-corvo-marinho", personagemId: ficha.id, convidados: [] }, token);
  semente(Boolean(grupo.id), `${rotulo}: sala da mesa aberta no Corvo-Marinho (rank E)`, grupo);
  const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
  semente(saga.status === 200 && Boolean(saga.id), `${rotulo}: uma missão aberta para a tela do jogo (${saga.roteiroId})`, saga);
  const aberturaSaga = await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
  semente(aberturaSaga.status === 200, `${rotulo}: a abertura da missão é narrada`, aberturaSaga);
  ok(!!ficha.id && !!saga.id, `${rotulo}: herói e missão semeados`);
  return { rotulo, token, saga: saga.id, grupo: grupo.id };
}

// ------------------------------------------------------------------ sonda (roda na página)
function caixasVazias() {
  const transparente = (c) => !c || c === "transparent" || /rgba\([^)]*,\s*0\)$/.test(c);
  const fundoDe = (el) => {
    for (let e = el; e; e = e.parentElement) {
      const c = getComputedStyle(e).backgroundColor;
      if (!transparente(c)) return c;
    }
    return "rgb(255, 255, 255)";
  };
  const pintada = (el, cs) => {
    const borda = ["Top", "Right", "Bottom", "Left"].some((l) => parseFloat(cs["border" + l + "Width"]) > 0
      && cs["border" + l + "Style"] !== "none" && !transparente(cs["border" + l + "Color"]));
    const fundo = (!transparente(cs.backgroundColor) && cs.backgroundColor !== fundoDe(el.parentElement))
      || (cs.backgroundImage && cs.backgroundImage !== "none");
    const sombra = cs.boxShadow && cs.boxShadow !== "none";
    return borda || fundo || sombra;
  };
  const pseudo = (el) => ["::before", "::after"].some((p) => {
    const c = getComputedStyle(el, p).content;
    return c && c !== "none" && c !== "normal" && c !== '""' && c !== "''";
  });
  const MIDIA = "svg, img, picture, canvas, video, iframe, input, select, textarea, progress, meter, object";
  const comConteudo = (el) => {
    if (el.matches(MIDIA) || el.querySelector(MIDIA)) return true;
    if ((el.innerText || "").trim()) return true;
    // Medidor: o trilho e o preenchimento dele são o desenho do valor (Vida, PE, XP).
    if (el.closest('[role="progressbar"], [role="meter"], .hud-medidor, .hud-xp')) return true;
    if (pseudo(el)) return true;
    // Trilho com preenchimento (barra de XP/vida): um filho pintado é o conteúdo.
    return [...el.querySelectorAll("*")].some((f) => f.checkVisibility({ opacityProperty: true, visibilityProperty: true })
      && (pintada(f, getComputedStyle(f)) || pseudo(f)));
  };
  const achados = [];
  for (const el of document.body.querySelectorAll("*")) {
    if (el.matches("script, style, template, br, dialog:not([open]), option")) continue;
    if (!el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const r = el.getBoundingClientRect();
    // Caixa: ao menos 8×8. Faixa: fina (2 px ou mais), larga, com filete em cima e embaixo (a "linha dupla").
    const cs0 = getComputedStyle(el);
    const filete = (l) => parseFloat(cs0["border" + l + "Width"]) > 0 && cs0["border" + l + "Style"] !== "none";
    const faixa = r.width >= 40 && r.height >= 2 && filete("Top") && filete("Bottom");
    if (!faixa && (r.width < 8 || r.height < 8)) continue;
    if (r.bottom <= 0 || r.right <= 0 || r.top >= innerHeight * 3 || r.left >= innerWidth) continue;
    const cs = getComputedStyle(el);
    if (!pintada(el, cs) || comConteudo(el)) continue;
    const nome = el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") + [...el.classList].map((c) => "." + c).join("");
    const caminho = [];
    for (let e = el.parentElement; e && e !== document.body && caminho.length < 3; e = e.parentElement)
      caminho.push(e.tagName.toLowerCase() + (e.id ? "#" + e.id : e.classList[0] ? "." + e.classList[0] : ""));
    achados.push({ nome, dentro: caminho.reverse().join(" > "), r: [r.left, r.top, r.width, r.height].map(Math.round),
      fundo: cs.backgroundColor, borda: cs.borderTopWidth + " " + cs.borderTopColor });
  }
  return achados;
}

// ------------------------------------------------------------------ telas
// Cada tela: [como abrir, prova de que ela está à vista]. A prova roda antes de medir: sem ela, a sonda podia
// fotografar a tela anterior (foi o que aconteceu nos primeiros prints, todos presos no termo).
const visivel = (sel) => `(() => { const e = document.querySelector(${JSON.stringify(sel)}); return !!e && e.checkVisibility(); })()`;
const clicar = (sel) => (p) => p.evaluate((s) => document.querySelector(s).click(), sel);
// Loja e Rankings desenham as abas depois de baixar o módulo e pedir ao servidor: o clique na aba espera ela estar à vista
// (antes: 1,2–1,5 s fixos, e sob carga o clique caía no vazio e a tela "não abria" — rankings-poder na 2ª corrida de 22/12).
const abaAVista = (p, sel) => p.waitForFunction((s) => document.querySelector(s)?.checkVisibility(), sel, { timeout: 10000 }).catch(() => {});
const loja = (aba) => [async (p) => { await p.evaluate(() => document.querySelector("#abrir-loja").click()); await abaAVista(p, "#" + aba);
  await p.evaluate((a) => document.querySelector("#" + a)?.click(), aba); },
`document.querySelector("#loja-dialog").open && document.querySelector("#${aba}").getAttribute("aria-selected") === "true"`];
const rk = (id) => [async (p) => { await p.evaluate(() => document.querySelector("#tela-tab-rankings").click()); await abaAVista(p, "#rk-aba-" + id);
  await p.evaluate((i) => document.querySelector("#rk-aba-" + i)?.click(), id); },
`!!document.querySelector("#rk-aba-${id}[aria-selected=true]") && ${visivel("#tela-rankings")}`];
const TELAS = {
  herois: [async () => {}, visivel("#tela-herois")],
  ficha: [async (p) => { await p.evaluate(() => document.querySelector("#hub-perfil")?.click()); },
    `document.querySelector("#ficha-aventura").open`],
  aventuras: [clicar("#tela-tab-aventuras"), visivel("#tela-aventuras")],
  duelos: [clicar("#tela-tab-duelos"), visivel("#tela-duelos")],
  amigos: [clicar("#tela-tab-amigos"), visivel("#tela-amigos")],
  "rankings-liga": rk("liga"), "rankings-nivel": rk("nivel"), "rankings-poder": rk("poder"),
  "rankings-conquistas": rk("conquistas"), "rankings-bestiario": rk("bestiario"), "rankings-duelos": rk("duelos"),
  saguao: [async (p, conta) => p.evaluate((id) => window.rpgGrupo.abrir(id), conta.grupo), visivel("#grupo-mesa")],
  missao: [async (p, conta) => p.evaluate((id) => abrirSaga(id), conta.saga), visivel("#jogo")],
  "loja-visuais": loja("loja-tab-mesa"), "loja-equipamentos": loja("loja-tab-equipamentos"),
  "loja-alquimia": loja("loja-tab-pocoes"), "loja-pergaminhos": loja("loja-tab-pergaminhos"),
  "loja-aventura": loja("loja-tab-aventura"), "loja-servicos": loja("loja-tab-servicos"),
  "loja-diamantes": loja("loja-tab-diamantes"),
};
// Filtros para rodar um pedaço: SO=rankings,loja (prefixo do nome da tela), CONTAS=pro, TAMANHOS=412x892.
const SO = process.env.SO ? process.env.SO.split(",") : null;
const QUAIS = process.env.CONTAS ? process.env.CONTAS.split(",") : ["teste", "pro"];
const TAMS = process.env.TAMANHOS ? process.env.TAMANHOS.split(",").map((t) => t.split("x").map(Number)) : TAMANHOS;

const contas = [];
for (const q of QUAIS) contas.push(await semear(q, q === "pro"));
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const conta of contas.filter(Boolean)) for (const [w, h] of TAMS) for (const tema of TEMAS) for (const [tela, [abrir, prova]] of Object.entries(TELAS)) {
  if (SO && !SO.some((s) => tela.startsWith(s))) continue;
  const celular = w < 768;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular, serviceWorkers: "block" });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript(([t, tm]) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d");
    localStorage.setItem("rpg-tema", tm); }, [conta.token, tema]);
  const p = await ctx.newPage(); p.setDefaultTimeout(10000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/");
  // A entrada termina pousando no saguão (app.js::abrirJogo chama mostrarLobby() por último, depois de várias chamadas à
  // API): abrir a tela antes disso deixava o saguão cobri-la logo depois (padrão de checar-termo-a1.mjs).
  await p.locator("#lobby").waitFor({ timeout: 15000 }).catch(() => {});
  await p.waitForTimeout(800);
  const nome = `${conta.rotulo} ${w}×${h} ${tema} ${tela}:`;
  const termo = await p.evaluate(() => [...document.querySelectorAll("dialog[open]")].map((d) => d.id || d.className).join(","));
  if (termo) { ok(false, `${nome} diálogo aberto antes da tela (${termo}): a semente não passou do termo?`); await ctx.close(); continue; }
  await abrir(p, conta);
  // A prova de que a tela está à vista, com folga para o servidor sob carga (antes: 1,5 s fixos e "não abriu").
  await p.waitForFunction(prova, null, { timeout: 10000 }).catch(() => {});
  await p.waitForTimeout(700);
  if (!(await p.evaluate(prova))) { ok(false, `${nome} a tela não abriu (${prova})`); await ctx.close(); continue; }
  // Todo chip visível da barra de cima mostra um valor (turnos "12/40" ou "∞", Diamantes, Runas).
  const chips = await p.evaluate(() => [...document.querySelectorAll(".barra-superior .hud-chip")]
    .filter((c) => c.checkVisibility()).map((c) => [c.dataset.moeda || c.id, (c.querySelector(".hud-valor")?.textContent || "").trim()]));
  for (const [qual, valor] of chips) ok(valor.length > 0, `${nome} chip ${qual} com valor ("${valor}")`);
  const achados = (await p.evaluate(caixasVazias)).filter((a) => !Object.keys(INTENCIONAIS).some((s) => a.nome.includes(s)));
  ok(achados.length === 0, `${nome} nenhuma caixa vazia${achados.length ? ":\n      " + achados.map((a) =>
    `${a.nome} (em ${a.dentro}) ${a.r.join(",")} fundo ${a.fundo} borda ${a.borda}`).join("\n      ") : ""}`);
  await p.screenshot({ path: `${out}/${conta.rotulo}-${tela}-${tema}-${w}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
