// Árvore do herói SEM VIA (feedback de jogador, 23/12: "eu não posso fazer nada ali"). O Espadachim (e o Furioso) nasce
// sem reserva de energia; sem Via escolhida na criação ele não usa técnicas, antes ou depois da Prova da Guilda, e a teia
// é só leitura. É trava por desenho; aqui se confere que a TELA diz isso. Em 360×640, 412×892, 640×360 e 1366×768:
//   - o aviso está à vista assim que a Árvore abre, sem rolar, inteiro dentro da tela e por cima da teia;
//   - ele não rouba o toque: arrastar e tocar por baixo dele seguem valendo;
//   - a carta de um nó travado diz o motivo e não oferece botão que não faz nada ("Acender o caminho", "Aprender");
//   - na missão (modo uso), o aviso continua depois que o cabeçalho é refeito a cada turno;
//   - traço Nulo: o aviso fala do traço, não da Via;
//   - controle: o Espadachim COM Via não vê aviso, tem nó "Pronta para aprender" e o Aprender acende o nó.
// Cria as próprias contas. Servidor local, modo falso, banco temporário:
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-arvore-sem-via.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
let chromium;
try { ({ chromium } = require("playwright")); } catch { ({ chromium } = require("playwright-core")); }
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/arvore-sem-via";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", accept: "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const dados = await r.json();
  if (!r.ok) throw new Error(`${caminho}: ${r.status} ${JSON.stringify(dados)}`);
  return dados;
}
let conta = 0;
async function heroi(extra) {
  const { token } = await api("/api/cadastro", { usuario: "sv" + Date.now().toString(36) + conta++, senha: "segredo123", termo: true });
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
  // A ficha do herói pronto "Bram Ventofundo" do "Jogar agora": Espadachim, sem Via.
  const f = await api("/api/personagens", { nome: "Bram Ventofundo", origem: "Cadete da Muralha", origemId: "cadete_da_muralha",
    arquetipo: "Espadachim", classe: "Espadachim", corpo: "masculino",
    atributos: { forca: 15, agilidade: 12, vigor: 14, percepcao: 13, intelecto: 8, essencia: 10 }, ...extra }, token);
  const arvore = await api(`/api/personagens/${f.id}/arvore`, null, token);
  return { token, id: f.id, arvore };
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function abrir(h, w, alt) {
  const celular = w < 1024;
  const ctx = await b.newContext({ viewport: { width: w, height: alt }, reducedMotion: "reduce", isMobile: celular, hasTouch: celular, deviceScaleFactor: 2 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, h.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  p.on("pageerror", (e) => ok(false, "erro de JavaScript: " + e.message));
  await p.goto(BASE + "/");
  // Cartão 209: o cartão do herói existe antes de o lobby aparecer; Técnicas tocada com o lobby escondido abre a teia
  // embutida (sem a tela cheia), e a tela do herói rola para o topo depois: o aviso caía atrás da barra de baixo.
  await p.waitForFunction(() => document.querySelector("#personagens .card-personagem") && !document.querySelector("#lobby").hidden, null, { timeout: 10000 });
  await p.waitForTimeout(800);
  return { ctx, p, celular };
}
async function abrirNoHeroi(p, celular) {
  if (celular) await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
  await p.waitForTimeout(400);
  await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click());
  await p.waitForFunction(() => document.querySelectorAll("#tecnicas-hub .arv-no[data-no]").length > 0);
  await p.waitForTimeout(500);
}
// À vista = a faixa inteira dentro da tela, nada por cima do meio dela e o × fora do texto.
const lerAviso = (p, raiz) => p.evaluate((sel) => {
  const a = document.querySelector(`${sel} .arv-aviso`);
  if (!a) return { ha: false };
  const r = a.getBoundingClientRect();
  a.style.pointerEvents = "auto"; // só para a medida: o elementFromPoint ignora quem não recebe toque
  const topo = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
  a.style.pointerEvents = "";
  // Linha a linha: o texto (não a faixa) não pode ficar debaixo do × de fechar.
  const faixa = document.createRange();
  faixa.selectNodeContents(a);
  const x = document.querySelector(`${sel} .arv-fechar`).getBoundingClientRect();
  const livreDoX = [...faixa.getClientRects()].every((l) => l.right <= x.left || l.left >= x.right || l.bottom <= x.top || l.top >= x.bottom);
  return { ha: true, texto: a.textContent, inteiro: r.width > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1,
    descoberto: topo === a, livreDoX, fonte: parseFloat(getComputedStyle(a).fontSize), toque: getComputedStyle(a).pointerEvents };
}, raiz);
const abrirNo = async (p, raiz, id) => {
  await p.evaluate(([sel, no]) => document.querySelector(`${sel} .arv-no[data-no="${no}"]`).dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })), [raiz, id]);
  await p.waitForTimeout(200);
  return p.evaluate((sel) => { const c = document.querySelector(`${sel} .arv-carta`); return { texto: c.innerText, acoes: [...c.querySelectorAll(".arv-carta-acoes button")].map((x) => x.textContent) }; }, raiz);
};

const semVia = await heroi({});
const comVia = await heroi({ via: "aura" });
const nulo = await heroi({ traco: "nulo" });
ok(!semVia.arvore.usaTecnicas && semVia.arvore.nos.every((n) => n.estado === "travado"), "servidor: Espadachim sem Via não usa técnicas; todos os nós travados");
const travado = semVia.arvore.nos.find((n) => n.preRequisito).id; // com pré-requisito: o que oferecia "Acender o caminho"
const HUB = "#tecnicas-hub";

for (const [w, alt] of [[360, 640], [412, 892], [640, 360], [1366, 768]]) {
  const tag = `${w}x${alt}`;
  const { ctx, p, celular } = await abrir(semVia, w, alt);
  await abrirNoHeroi(p, celular);
  const a = await lerAviso(p, HUB);
  await p.screenshot({ path: `${out}/sem-via-${tag}.png` });
  ok(a.ha && a.inteiro && a.descoberto && a.livreDoX, `${tag}: o aviso está à vista ao abrir, sem rolar (${JSON.stringify(a)})`);
  ok(a.ha && /sem Via/.test(a.texto) && /criar o herói/.test(a.texto) && /Ficha/.test(a.texto), `${tag}: o aviso diz o que falta, onde se escolhe e onde está o que o herói tem`);
  ok(a.toque === "none" && a.fonte >= 12, `${tag}: o aviso não rouba o toque da teia e é legível`);
  const carta = await abrirNo(p, HUB, travado);
  await p.screenshot({ path: `${out}/sem-via-carta-${tag}.png` });
  ok(/Bloqueada/.test(carta.texto) && /sem Via/.test(carta.texto), `${tag}: a carta do nó travado diz o motivo`);
  ok(carta.acoes.length === 0, `${tag}: a carta não oferece botão sem efeito (${carta.acoes.join(", ") || "nenhum"})`);
  await ctx.close();
}

// Traço Nulo: a causa é outra, e escolher Via não resolveria.
{
  const { ctx, p, celular } = await abrir(nulo, 360, 640);
  await abrirNoHeroi(p, celular);
  const a = await lerAviso(p, HUB);
  ok(a.ha && /Nulo/.test(a.texto) && !/criar o herói/.test(a.texto), `Nulo: o aviso fala do traço (${a.texto})`);
  await ctx.close();
}

// Controle: com Via a Árvore funciona e não ganha aviso nenhum.
{
  const { ctx, p, celular } = await abrir(comVia, 412, 892);
  await abrirNoHeroi(p, celular);
  ok(!(await lerAviso(p, HUB)).ha, "com Via: nenhum aviso");
  const pronto = comVia.arvore.nos.find((n) => n.podeAprender && n.tronco === "aura").id;
  const carta = await abrirNo(p, HUB, pronto);
  await p.screenshot({ path: `${out}/com-via-412x892.png` });
  ok(carta.acoes.some((t) => /^Aprender/.test(t)), "com Via: o nó da Via oferece Aprender");
  await p.click(`${HUB} .arv-aprender`);
  await p.waitForFunction(([sel, id]) => document.querySelector(`${sel} .arv-no[data-no="${id}"]`).dataset.estado === "aceso", [HUB, pronto]).catch(() => {});
  ok(await p.evaluate(([sel, id]) => document.querySelector(`${sel} .arv-no[data-no="${id}"]`).dataset.estado === "aceso", [HUB, pronto]), "com Via: Aprender acende o nó");
  await ctx.close();
}

// Modo uso: a partida refaz o cabeçalho a cada turno (atualizarUso); o aviso não pode sumir com ele.
{
  const { ctx, p } = await abrir(semVia, 360, 640);
  const r = await p.evaluate(async (id) => {
    const host = document.createElement("div");
    host.id = "prova-uso";
    document.body.append(host);
    const m = await import(performance.getEntriesByType("resource").map((x) => x.name).find((n) => n.includes("/static/arvore.js")) || "/static/arvore.js");
    const teia = await m.montar(host, { personagemId: id, modo: "usar", pe: 0 });
    const antes = Boolean(host.querySelector(".arv-aviso"));
    teia.atualizarUso({ pe: 0, alvo: "", bloqueado: false });
    return { antes, depois: Boolean(host.querySelector(".arv-aviso")) };
  }, semVia.id);
  ok(r.antes && r.depois, `na missão: o aviso continua depois de um turno (${JSON.stringify(r)})`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "Tudo certo");
process.exit(falhas ? 1 : 0);
