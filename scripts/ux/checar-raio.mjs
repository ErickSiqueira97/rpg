// Raio único das bordas (sugestão nº 21 do Samuel): carta, painel, botão, aba, campo e select usam --raio (8px);
// redondo total só no que é redondo de verdade. Em 360×640, 412×892 e 1366×768, abre entrada e cadastro, saguão (Heróis,
// criação, Mochila, Técnicas, Aventuras), Loja, Duelos, mesa do Treino, sala de espera, missão, a Ficha do herói,
// Rankings (painel, lista, perfil e vitrine), pós-partida ranqueada, painel admin e o protótipo da mesa, e falha se:
//   - um botão, campo, select ou caixa com moldura à vista tiver raio fora do padrão e não estiver nas exceções abaixo;
//   - a tela rolar na horizontal ou não abrir.
// O admin precisa de uma conta já criada antes de o servidor subir com ADMIN_USUARIOS (o cadastro recusa o nome): sem
// ADMIN_TOKEN, a parte do admin é pulada com aviso. A pós-partida precisa da liga ligada (RPG_LIGA_INICIO).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 RPG_LIGA_INICIO=2026-12-01 CADASTRO_MAX_POR_IP=100 python -m app.main
//   NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-raio.mjs [pasta-de-capturas]   (BASE=, CHROME= e ADMIN_TOKEN= opcionais; SO=rankings,admin roda só essas partes)
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/raio";
fs.mkdirSync(out, { recursive: true });
const PRAZO = 45000;
// Redondo de verdade (selo, moeda, avatar, dado, ícone em círculo). Só vale com raio total; quadrado nunca passa por aqui.
const REDONDOS = [".avatar-conta", ".opcao-monograma", ".retrato", ".avatar-rosto", ".avatar-status", ".regra-curta-icone", ".inv-medalha", ".inv-naipe", ".inv-selo",
  ".saguao-mais", ".mp-legenda-marca", ".mp-bussola", ".retorno-diario li", ".contador", ".numeral",
  ".rk-assento-botao", ".rk-vd-bola", ".rk-foto-opcao", ".rk-avatar"];
// Sem raio próprio de propósito: faixa de ponta a ponta, item dentro de uma moldura que já recorta, folha colada no pé da tela.
// O losango dos Fragmentos em Duelos (.gema) é um desenho de 14 px: com 8px viraria bolinha.
const RETOS = [".mp-legenda-marca", ".gema"];

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  try { return JSON.parse(await r.text()); } catch { return {}; }
}

// Roda na página: cada elemento à vista com moldura (ou controle) cujo raio não é o do padrão.
function medir([redondos, retos]) {
  const padrao = getComputedStyle(document.documentElement).getPropertyValue("--raio").trim();
  const fora = {};
  const assinatura = (e) => {
    const um = (x) => x.id ? "#" + x.id : x.localName + [...x.classList].slice(0, 3).map((c) => "." + c).join("");
    const pai = e.parentElement?.closest("[id],[class]");
    return (e.id || !pai ? "" : um(pai) + " > ") + um(e);
  };
  for (const e of document.querySelectorAll("body *")) {
    if (e.closest("svg") && e.localName !== "svg") continue;
    if (!e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const c = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (c.width < 12 || c.height < 12) continue;
    const lados = ["Top", "Right", "Bottom", "Left"].filter((l) => parseFloat(s[`border${l}Width`]) > 0 && s[`border${l}Style`] !== "none"
      && !/, 0\)$|\/ 0\)$/.test(s[`border${l}Color`])).length;
    const fundo = !/, 0\)$|\/ 0\)$/.test(s.backgroundColor) || s.backgroundImage !== "none";
    const controle = e.matches("button, select, textarea, summary, input:not([type=checkbox]):not([type=radio]):not([type=range]), [role=tab]");
    const r = s.borderRadius;
    // Linha de um lado só (aba sublinhada, separador) não entorta nas pontas.
    if (lados === 1 && !fundo && parseFloat(s.borderBottomWidth) > 0 && parseFloat(s.borderBottomLeftRadius) > 0) fora["linha torta: " + assinatura(e)] ||= r;
    if (!(lados === 4 || (controle && fundo))) continue;
    if (r === `${padrao} ${padrao} 0px 0px`) continue;  // colado embaixo: aba com sublinhado, folha no pé da tela
    if (r === padrao) continue;
    const n = parseFloat(r) || 0;
    const total = r.includes("%") ? n >= 50 : n >= Math.min(c.width, c.height) / 2 - 1;
    if (total && n && redondos.some((x) => e.matches(x))) continue;
    if (retos.some((x) => e.matches(x))) continue;
    (fora[assinatura(e)] ||= r);
  }
  return { padrao, fora, vaza: document.documentElement.scrollWidth > innerWidth + 1 };
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
const atributos = { forca: 15, agilidade: 13, vigor: 14, percepcao: 12, intelecto: 8, essencia: 10 };
const geral = {};
// A fila ranqueada é uma só: um tamanho de tela por vez, senão os três se enfrentam entre si.
let vez = Promise.resolve();
const naFila = (f) => (vez = vez.catch(() => {}).then(f));

async function tamanho([w, h]) {
  const celular = w < 768, tam = `${w}×${h}`;
  const { token } = await api("/api/cadastro", { usuario: "raio" + w + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
  const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol", atributos }, token);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true, pularAnimacao: true, ritmoMesa: "rapido" }, token);
  const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
  await api(`/api/sagas/${saga.id}/turnos`, { texto: "Olho em volta do cais." }, token);

  const abrir = async (tok) => {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: "light", reducedMotion: "reduce", isMobile: celular, hasTouch: celular });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { if (t) localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, tok || "");
    const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
    p.on("pageerror", (e) => ok(false, `${tam} erro de página: ${e.message}`));
    await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
    await p.waitForFunction(() => document.querySelector("#lobby")?.hidden === false || document.querySelector("#auth-form")?.checkVisibility(), null, { polling: 100 });
    return { ctx, p };
  };
  const tocar = (p, sel) => p.evaluate((s) => document.querySelector(s)?.click(), sel);
  const tela = async (p, nome, seletor) => {
    const abriu = await p.waitForFunction((s) => document.querySelector(s)?.checkVisibility(), seletor, { polling: 100, timeout: 15000 }).then(() => true, () => false);
    ok(abriu, `${tam} ${nome}: abre (${seletor})`);
    await p.waitForTimeout(500);
    const m = await p.evaluate(medir, [REDONDOS, RETOS]);
    const fora = Object.entries(m.fora);
    for (const [k, r] of fora) (geral[`${k} [${r}]`] ||= new Set()).add(`${nome}@${w}`);
    ok(m.padrao && !fora.length, `${tam} ${nome}: tudo no raio ${m.padrao || "(sem --raio)"}` + (fora.length ? ` — ${fora.length} fora` : ""));
    ok(!m.vaza, `${tam} ${nome}: sem rolagem horizontal`);
    await p.screenshot({ path: `${out}/${nome.replace(/\W+/g, "-")}-${w}.png` });
  };

  const entrada = async () => {
    const { ctx, p } = await abrir(null);
    await tela(p, "entrar", "#auth-form");
    await tocar(p, "#auth-tab-criar"); await tela(p, "cadastro", "#auth-form");
    await ctx.close();
  };
  const saguao = async () => {
    const { ctx, p } = await abrir(token);
    await tocar(p, "#tela-tab-herois"); await tela(p, "herois", "#tela-herois");
    await p.evaluate(() => window.rpgAbrirTelaHeroi?.(true));
    await tocar(p, "#hub-tab-mochila"); await tela(p, "mochila", "#cidade-inventario");
    await tocar(p, "#hub-tab-tecnicas"); await tela(p, "tecnicas", "#tecnicas-hub .arvore");
    await tocar(p, "#hub-tab-mochila"); await p.evaluate(() => window.rpgAbrirTelaHeroi?.(false));
    await tocar(p, "#tela-tab-aventuras");
    for (const v of ["jogar", "andamento", "historico"]) { await tocar(p, "#aventuras-vista-" + v); await tela(p, "aventuras-" + v, "#aventuras-painel"); }
    await tocar(p, "#tela-tab-amigos"); await tela(p, "amigos", "#amigos");
    await ctx.close();
  };
  const criacao = async () => {  // conta nova: com um herói, a vaga de criação já está ocupada
    const nova = await api("/api/cadastro", { usuario: "cria" + w + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
    const { ctx, p } = await abrir(nova.token);
    await p.waitForFunction(() => { const d = document.querySelector("#ficha-dialog"); if (!d.open) document.querySelector("#abrir-ficha").click(); return d.open; }, null, { polling: 500 });
    for (let n = 1; n <= 5; n++) {
      await p.evaluate((k) => irPara(k, false), n);
      await tela(p, "criacao-" + n, `#ficha .etapa[data-etapa="${n}"]`);
    }
    await ctx.close();
  };
  const loja = async () => {
    const { ctx, p } = await abrir(token);
    await tocar(p, "#tela-tab-loja");
    for (const a of ["mesa", "equipamentos", "pocoes", "pergaminhos", "aventura", "servicos", "diamantes"]) {
      await tocar(p, "#loja-tab-" + a); await tela(p, "loja-" + a, "#loja-dialog");
    }
    await tocar(p, "#loja-tab-equipamentos"); await p.waitForTimeout(400);
    await tocar(p, "#loja-runas .loja-celula"); await tela(p, "loja-detalhe", "#loja-runas .loja-detalhe");
    await ctx.close();
  };
  const duelos = async () => {
    const { ctx, p } = await abrir(token);
    await tocar(p, "#tela-tab-duelos");
    for (const m of ["amistoso", "ranqueada", "treino"]) { await tocar(p, "#duelos-modo-" + m); await tela(p, "duelos-" + m, "#duelos"); }
    await p.waitForFunction(() => !document.querySelector("#treinar").disabled);
    await tocar(p, "#treinar");
    await tela(p, "treino-mesa", "#duelo-atalhos .atalho");
    await ctx.close();
  };
  const missao = async () => {
    const { ctx, p } = await abrir(token);
    await tocar(p, "#tela-tab-aventuras"); await tocar(p, "#aventuras-vista-andamento");
    const continuar = () => [...document.querySelectorAll("#aventuras-painel button")].find((e) => /Continuar/.test(e.textContent) && e.checkVisibility());
    await p.waitForFunction(continuar, null, { polling: 100 });
    await p.evaluate(() => [...document.querySelectorAll("#aventuras-painel button")].find((e) => /Continuar/.test(e.textContent) && e.checkVisibility()).click());
    await tela(p, "retomar", "#retomar-dialog");
    await tocar(p, "#retomar-dialog [data-retomar=continuar]");
    await tela(p, "missao", "#jogo");
    for (const a of ["missao", "inventario", "tecnicas", "diario"]) {
      await tocar(p, celular ? `#jogo [data-folha-aba="tab-${a}"]` : "#tab-" + a); await tela(p, "missao-" + a, "#painel-" + a);
    }
    await tocar(p, "#abrir-ficha-aventura"); await tela(p, "ficha", "#ficha-aventura");
    await ctx.close();
  };
  const sala = async () => {
    const outro = await api("/api/cadastro", { usuario: "sala" + w + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
    const f = await api("/api/personagens", { nome: "Lia", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "abre a sala", atributos }, outro.token);
    await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: f.id, convidados: [] }, outro.token);
    const { ctx, p } = await abrir(outro.token);
    await tocar(p, "#tela-tab-aventuras"); await tocar(p, "#aventuras-vista-andamento");
    const ir = () => { const b = [...document.querySelectorAll("#aventuras-painel button")].find((e) => /Ir para a sala/.test(e.textContent) && e.checkVisibility()); b?.click(); return Boolean(b); };
    await p.waitForFunction(ir, null, { polling: 200 });
    await tela(p, "sala-de-espera", "#grupo-mesa");
    await ctx.close();
  };
  const rankings = async () => {
    const { ctx, p } = await abrir(token);
    await tocar(p, "#tela-tab-rankings"); await tela(p, "rankings", "#tela-rankings .rk-minha");
    await tocar(p, "#rk-aba-nivel"); await tela(p, "rankings-nivel", "#tela-rankings .rk-podio");
    await tocar(p, "#tela-rankings .rk-podio-botao"); await tela(p, "rankings-perfil", "dialog.rk-perfil[open] .rk-placa");
    await p.evaluate(() => window.rpgFolha.fechar());
    await p.evaluate(() => window.rpgRankings.abrirVitrine());
    await p.waitForSelector("dialog.rk-vitrine[open] .rk-vitrine-previa");
    await p.evaluate(() => document.querySelectorAll("dialog.rk-vitrine details").forEach((d) => { d.open = true; }));
    await tela(p, "rankings-vitrine", "dialog.rk-vitrine[open] .rk-foto-enviar");
    await ctx.close();
  };
  // Dois duelos ranqueados vencidos: o 1º cartão mostra os marcadores; o 2º, o selo de subida.
  const posPartida = async () => {
    const contas = [];
    for (const papel of ["v", "a", "b"]) {
      const c = await api("/api/cadastro", { usuario: "pp" + papel + w + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
      const f = await api("/api/personagens", { nome: "Heroi " + papel, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "anda", atributos }, c.token);
      contas.push({ token: c.token, ficha: f.id });
    }
    const [v, ...outros] = contas;
    await naFila(async () => {
      for (const o of outros) {
        await api("/api/ranqueada/fila", { personagemId: v.ficha }, v.token);
        const r = await api("/api/ranqueada/fila", { personagemId: o.ficha }, o.token);
        await api(`/api/duelos/${r.duelo}/render`, {}, o.token);
      }
    });
    const { ctx, p } = await abrir(v.token);
    // Insiste: posPartida() ignora pedidos a menos de 5 s do anterior, e a própria página já pede um ao abrir.
    await p.waitForFunction(() => { window.rpgRankings?.posPartida(); return document.querySelector("dialog.pp[open]"); }, null, { polling: 500, timeout: 15000 });
    await tela(p, "pos-partida", "dialog.pp[open] .pp-pip");
    await tocar(p, "dialog.pp .pp-seguir"); await tela(p, "pos-partida-selo", "dialog.pp[open] .pp-selo");
    // Marcador e selo não são controle nem painel para a medida geral: confere o raio deles à parte.
    const r = await p.evaluate(() => [".pp-pip", ".pp-selo"].map((s) => getComputedStyle(document.querySelector(s)).borderRadius));
    ok(r.every((x) => x === "8px"), `${tam} pos-partida: marcador e selo no raio (${r.join(", ")})`);
    await ctx.close();
  };
  const admin = async () => {
    if (!process.env.ADMIN_TOKEN) return console.log(`PULA  ${tam} admin: sem ADMIN_TOKEN`);
    const { ctx, p } = await abrir(process.env.ADMIN_TOKEN);
    await p.goto(BASE + "/admin", { waitUntil: "domcontentloaded" });
    await p.waitForFunction(() => document.querySelector("#contas button.ver-ficha"), null, { polling: 100 });
    for (const a of ["contas", "herois", "balanceamento", "online", "relatos", "narrador", "pagamentos"]) {
      await tocar(p, "#aba-" + a); await tela(p, "admin-" + a, `#${a}-painel`);
    }
    await tocar(p, "#aba-contas"); await tocar(p, "#contas button.ver-ficha"); await tela(p, "admin-ficha", "#fichas-dialog .ficha-adm");
    await p.evaluate(() => { document.querySelector("#fichas-dialog").close(); document.querySelector("#confirmar-reset").showModal(); });
    await tela(p, "admin-confirmar", "#confirmar-reset");
    await ctx.close();
  };
  const prototipo = async () => {
    const { ctx, p } = await abrir(null);
    await p.goto(BASE + "/static/mesa-prototipo.html", { waitUntil: "domcontentloaded" });
    await tela(p, "prototipo", "#mesa");
    await ctx.close();
  };
  const so = (process.env.SO || "").split(",").filter(Boolean);
  return [duelos, saguao, loja, missao, sala, criacao, entrada, rankings, posPartida, admin, prototipo].filter((f) => !so.length || so.includes(f.name)).map((f) => () => f().catch((e) => ok(false, `${tam} ${f.name}: ${e.message}`)));
}

// Nove páginas por vez: os três tamanhos juntos cabem em cerca de um minuto sem afogar a máquina.
const fila = (await Promise.all([[360, 640], [412, 892], [1366, 768]].map(tamanho))).flat();
await Promise.all(Array.from({ length: 9 }, async () => { while (fila.length) await fila.shift()(); }));
await b.close();
for (const [k, telas] of Object.entries(geral)) console.log(`  fora do padrão: ${k} em ${[...telas].join(", ")}`);
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo no padrão");
process.exit(falhas ? 1 : 0);
