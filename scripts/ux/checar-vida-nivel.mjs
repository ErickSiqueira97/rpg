// Subida de nível com rolagem de vida (pedido do Erick, 23/12). Confere, como jogador:
//   - missão: herói ferido sobe de nível; depois do turno abre "Você subiu para o nível N — rode o dado", o clique
//     rola o d10 do servidor, a conta aparece e o PV ATUAL da missão sobe junto (HUD e banco), sem travar o turno;
//   - saguão: herói com duas subidas pendentes rola em sequência, uma por nível, e nada sobra pendente;
//   - fechar no meio: Esc fecha sem rolar, a pendência continua na ficha e o momento volta ao recarregar;
//   - a rolagem é a MESA DE DADOS do jogo (QA de 23/12 16:05): durante o lance a mesa toca no palco (print "durante"),
//     o número só aparece quando o dado assenta, o Rápido do perfil encurta e a mesa em grupo (rpgMomentoDaVida) também;
//   - telas 360×640, 412×892 e 1366×768, sem erro de JavaScript.
// Servidor local, modo falso e banco temporário (a semente mexe na ficha e no mundo direto no banco):
//   DATABASE_PATH=/tmp/rpg-vida-nivel.sqlite RPG_LLM_FAKE=1 CADASTRO_MAX_POR_IP=100 PORT=8793 python -m app.main
//   VIDA_DB=/tmp/rpg-vida-nivel.sqlite BASE=http://127.0.0.1:8793 node scripts/ux/checar-vida-nivel.mjs [pasta]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8793";
const DB = process.env.VIDA_DB || "/tmp/rpg-vida-nivel.sqlite";
const out = process.argv[2] || "/tmp/telas-ci/vida-nivel";
const PRAZO = 45000;
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
function sql(script, ...args) {
  return execFileSync("python3", ["-c", `
import json, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
${script}
db.commit()
`, DB, ...args]).toString().trim();
}
const mexerFicha = (id, campos) => sql(`
row = db.execute("SELECT sheet_json FROM characters WHERE id=?", (sys.argv[2],)).fetchone()
sheet = json.loads(row[0]); sheet.update(json.loads(sys.argv[3]))
db.execute("UPDATE characters SET sheet_json=? WHERE id=?", (json.dumps(sheet), sys.argv[2]))`, id, JSON.stringify(campos));
const lerFicha = (id) => JSON.parse(sql(`print(db.execute("SELECT sheet_json FROM characters WHERE id=?", (sys.argv[2],)).fetchone()[0])`, id));
const mexerMundo = (sagaId, campos) => sql(`
row = db.execute("SELECT world_json FROM sagas WHERE id=?", (sys.argv[2],)).fetchone()
w = json.loads(row[0]); w.update(json.loads(sys.argv[3]))
db.execute("UPDATE sagas SET world_json=? WHERE id=?", (json.dumps(w), sys.argv[2]))`, sagaId, JSON.stringify(campos));
const lerMundo = (sagaId) => JSON.parse(sql(`print(db.execute("SELECT world_json FROM sagas WHERE id=?", (sys.argv[2],)).fetchone()[0])`, sagaId));

const CORPO = { origem: "Órfão de Guerra", origemId: "orfao_de_guerra", arquetipo: "Espadachim", classe: "espadachim",
  raca: "humano", atributos: { forca: 15, agilidade: 14, vigor: 13, percepcao: 12, intelecto: 10, essencia: 8 },
  bonusOrigem: { agilidade: 2, vigor: 1 } };
async function novaConta(nome) {
  const usuario = nome + Date.now().toString(36) + Math.floor(Math.random() * 1e4);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  return token;
}

const browser = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function novaPagina(token, viewport) {
  const ctx = await browser.newContext({ viewport });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  return { ctx, p, erros };
}
const esperar = (p, fn, arg) => p.waitForFunction(fn, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
// Aberto e assentado: no celular a folha sobe de baixo em 180 ms (ux-folha-sobe); mede-se depois da animação.
const momentoAberto = (p) => esperar(p, () => {
  const d = document.querySelector("dialog.vida-nivel[open]");
  return Boolean(d) && d.getAnimations().every((a) => a.playState !== "running");
});
const momento = (p) => p.evaluate(() => {
  const d = document.querySelector("dialog.vida-nivel");
  if (!d) return null;
  const t = (s) => (d.querySelector(s) || { textContent: "" }).textContent;
  return { aberto: d.open, titulo: t(".vida-nivel-titulo"), texto: t(".vida-nivel-texto"), dado: t(".vida-dado-valor"),
    conta: t(".vida-nivel-conta"), pv: t(".vida-nivel-pv"), botao: t(".vida-nivel-rolar"),
    cabe: d.getBoundingClientRect().right <= innerWidth + 0.5 && d.getBoundingClientRect().bottom <= innerHeight + 0.5,
    larguraBotao: d.querySelector(".vida-nivel-rolar").getBoundingClientRect().height };
});
// Rolar (QA do Erick, 23/12 16:05): o toque abre a MESA DE DADOS do jogo no palco do momento e ela encena a face do
// servidor; o número só aparece quando o dado assenta. print: caminho do print tirado DURANTE a animação da mesa.
async function rolar(p, print) {
  await p.click("dialog.vida-nivel .vida-nivel-rolar");
  const naMesa = await esperar(p, () => {
    const palco = document.querySelector(".vida-nivel-palco");
    const botao = document.querySelector(".vida-nivel-rolar");
    return palco && palco.dataset.estado === "mesa" && palco.dataset.modo && palco.querySelector(".mesa-dados canvas, .mesa-dados .mesa-2d")
      && botao.textContent === "Pular";
  });
  const t0 = Date.now();
  const durante = await p.evaluate(() => {
    const palco = document.querySelector(".vida-nivel-palco");
    const r = palco.getBoundingClientRect();
    return { modo: palco.dataset.modo, conta: document.querySelector(".vida-nivel-conta").textContent,
      icone: getComputedStyle(palco.querySelector(".vida-dado")).display, qualidade: (palco.querySelector(".mesa-dados") || {}).dataset?.qualidade,
      largura: Math.round(r.width), altura: Math.round(r.height) };
  });
  if (print) await p.waitForTimeout(250).then(() => p.screenshot({ path: print }));
  const assentou = await esperar(p, () => /PV máximo/.test((document.querySelector(".vida-nivel-pv") || {}).textContent || "")
    && document.querySelector(".vida-nivel-palco").dataset.estado === "assentou");
  const ms = Date.now() - t0;
  const face = await p.evaluate(() => document.querySelector(".vida-nivel-face").textContent);
  ok(naMesa && durante.icone === "none" && durante.conta === "" && durante.altura >= 120,
    `rolar: a mesa de dados (${durante.modo}, qualidade ${durante.qualidade}) toca no palco ${durante.largura}×${durante.altura}, sem o ícone e sem o número antes da hora`);
  ok(assentou && /^\d+$/.test(face) && ms < 7000, `rolar: o dado assentou em ${ms} ms e o número ${face} apareceu`);
  return assentou ? { ms, modo: durante.modo } : null;
}

// ------------------------------------------------------------------ missão: sobe no meio, PV atual acompanha
for (const viewport of [{ width: 360, height: 640 }, { width: 412, height: 892 }]) {
  const nome = `${viewport.width}x${viewport.height}`;
  const token = await novaConta("Vida" + viewport.width);
  const heroi = await api("/api/personagens", { nome: "Ferida " + viewport.width, ...CORPO }, token);
  const saga = await api("/api/sagas", { personagemId: heroi.id, roteiroId: "farol-de-vespera" }, token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
  const vidaMax0 = Number(lerFicha(heroi.id).vidaMax);
  const { ctx, p, erros } = await novaPagina(token, viewport);
  await p.evaluate((id) => { localStorage.setItem("sagaId", id); }, saga.id);
  // Entra na missão pela lista de Aventuras (o caminho do jogador).
  await esperar(p, () => document.querySelector("#tela-tab-aventuras"));
  await p.evaluate(() => { document.querySelector("#tela-tab-aventuras").click(); document.querySelector("#aventuras-vista-andamento").click(); });
  await esperar(p, () => document.querySelector("#aventuras-lista .carta-acao"));
  await p.evaluate(() => { const el = document.querySelector("#aventuras-lista .carta-acao"); el.scrollIntoView(); el.click(); });
  await esperar(p, () => [...document.querySelectorAll("dialog[open] button")].some((b) => /continuar/i.test(b.textContent)) || document.querySelector("#jogo").checkVisibility());
  await p.evaluate(() => { const b = [...document.querySelectorAll("dialog[open] button")].find((x) => /continuar/i.test(x.textContent)); if (b) b.click(); });
  ok(await esperar(p, () => document.querySelector("#jogo").checkVisibility()), `${nome} missão: entrou na missão`);
  // No meio da cena: ferido (3 PV) e o nível 2 chega (XP já ganho, a vida espera o dado).
  mexerMundo(saga.id, { vida: 3 });
  mexerFicha(heroi.id, { nivel: 2, xp: 300, vidaPendente: [2] });
  await p.fill("#texto", "Falo com Maíra: o que há na caixa?");
  await p.click("#acao button[type=submit]");
  ok(await momentoAberto(p), `${nome} missão: depois do turno abre o momento da rolagem`);
  let m = await momento(p);
  ok(m && m.titulo === "Você subiu para o nível 2" && /rode o dado/i.test(m.texto) && m.dado === "d10" && m.botao === "Rolar o d10",
    `${nome} missão: título, convite e o d10 da classe ("${m && m.titulo}" · "${m && m.botao}")`);
  ok(m.cabe && m.larguraBotao >= 44, `${nome} missão: o momento cabe na tela e o botão tem alvo de toque ≥ 44 px`);
  await p.screenshot({ path: path.join(out, `vida-missao-antes-${nome}.png`) });
  ok(await rolar(p, path.join(out, `vida-missao-durante-${nome}.png`)), `${nome} missão: o clique rola e a conta aparece`);
  m = await momento(p);
  const ficha = lerFicha(heroi.id);
  const mundo = lerMundo(saga.id);
  const ganho = Number(ficha.vidaMax) - vidaMax0;
  ok(ganho >= 1 && m.conta.includes("= +" + ganho + " PV") && /Tirou \d+ no d10 · Vigor \+\d/.test(m.conta),
    `${nome} missão: a conta da tela é a do servidor ("${m.conta}")`);
  ok(mundo.vida === 3 + ganho && mundo.vidaMax === vidaMax0 + ganho && !ficha.vidaPendente,
    `${nome} missão: PV atual ${3} → ${mundo.vida} e máximo ${vidaMax0} → ${mundo.vidaMax} no banco; nada pendente`);
  ok(m.pv.includes(`PV máximo ${vidaMax0} → ${vidaMax0 + ganho}`) && m.pv.includes(`PV agora 3 → ${3 + ganho}`),
    `${nome} missão: a tela mostra os dois PVs ("${m.pv}")`);
  await p.screenshot({ path: path.join(out, `vida-missao-depois-${nome}.png`) });
  await p.click("dialog.vida-nivel .vida-nivel-rolar");  // Continuar
  ok(await esperar(p, () => !document.querySelector("dialog.vida-nivel[open]")), `${nome} missão: "Continuar" fecha o momento`);
  const hud = await p.evaluate(() => ({ vida: mundoAtual.vida, vidaMax: mundoAtual.vidaMax }));
  ok(hud.vida === 3 + ganho && hud.vidaMax === vidaMax0 + ganho, `${nome} missão: o HUD da missão já mostra ${hud.vida}/${hud.vidaMax}`);
  // O jogo segue: outro turno joga normal e não corta a vida ganha.
  await p.fill("#texto", "Olho em volta do cais.");
  await p.click("#acao button[type=submit]");
  ok(await esperar(p, () => !document.querySelector("#acao button[type=submit]").disabled && document.querySelectorAll("#log .narrador").length >= 3),
    `${nome} missão: o turno seguinte joga normalmente`);
  ok(lerMundo(saga.id).vidaMax === vidaMax0 + ganho, `${nome} missão: o turno seguinte mantém o máximo novo`);
  await p.screenshot({ path: path.join(out, `vida-missao-segue-${nome}.png`) });
  ok(erros.length === 0, `${nome} missão: nenhum erro de JavaScript` + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

// ------------------------------------------------------------------ saguão: duas subidas em sequência
const ritmoDoSaguao = (viewport) => (viewport.width >= 1000 ? "rapido" : "normal");
const duracoes = {};
for (const viewport of [{ width: 412, height: 892 }, { width: 1366, height: 768 }]) {
  const nome = `${viewport.width}x${viewport.height}`;
  const token = await novaConta("Saguao" + viewport.width);
  const heroi = await api("/api/personagens", { nome: "Dupla " + viewport.width, ...CORPO }, token);
  const vidaMax0 = Number(lerFicha(heroi.id).vidaMax);
  // O ritmo do perfil vale para o momento como vale para a mesa da missão: um tamanho em Normal, o outro em Rápido.
  await api("/api/eu/preferencias", { ritmoMesa: ritmoDoSaguao(viewport) }, token);
  mexerFicha(heroi.id, { nivel: 3, xp: 900, vidaPendente: [2, 3] });
  const { ctx, p, erros } = await novaPagina(token, viewport);
  ok(await momentoAberto(p), `${nome} saguão: o momento abre sozinho no saguão`);
  let m = await momento(p);
  ok(m.titulo === "Você subiu para o nível 2", `${nome} saguão: começa pelo nível 2 ("${m.titulo}")`);
  await p.screenshot({ path: path.join(out, `vida-saguao-antes-${nome}.png`) });
  const n2 = await rolar(p, path.join(out, `vida-saguao-durante-${nome}.png`));
  ok(n2, `${nome} saguão: rolou o nível 2`);
  m = await momento(p);
  ok(m.botao === "Rolar a vida do nível 3" && /missões em andamento|^PV máximo/.test(m.pv),
    `${nome} saguão: oferece o próximo nível ("${m.botao}")`);
  await p.screenshot({ path: path.join(out, `vida-saguao-nivel2-${nome}.png`) });
  await p.click("dialog.vida-nivel .vida-nivel-rolar");
  m = await momento(p);
  ok(m.titulo === "Você subiu para o nível 3" && m.botao === "Rolar o d10", `${nome} saguão: passa para o nível 3`);
  const n3 = await rolar(p);
  ok(n3, `${nome} saguão: rolou o nível 3`);
  if (n2 && n3) duracoes[ritmoDoSaguao(viewport)] = [n2.ms, n3.ms];
  m = await momento(p);
  const ficha = lerFicha(heroi.id);
  ok(m.botao === "Continuar" && !ficha.vidaPendente && Object.keys(ficha.vidaRolada || {}).sort().join() === "2,3"
    && Number(ficha.vidaMax) > vidaMax0, `${nome} saguão: as duas rolagens entraram (${vidaMax0} → ${ficha.vidaMax}) e nada sobrou`);
  await p.screenshot({ path: path.join(out, `vida-saguao-fim-${nome}.png`) });
  await p.click("dialog.vida-nivel .vida-nivel-rolar");
  ok(await esperar(p, () => !document.querySelector("dialog.vida-nivel[open]")), `${nome} saguão: "Continuar" fecha`);
  await p.waitForTimeout(1500);
  ok(!(await p.evaluate(() => Boolean(document.querySelector("dialog.vida-nivel[open]")))), `${nome} saguão: não reabre sem pendência`);
  ok(erros.length === 0, `${nome} saguão: nenhum erro de JavaScript` + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

if (duracoes.normal && duracoes.rapido) {
  console.log(`info  ritmo: Normal ${duracoes.normal.join(" e ")} ms · Rápido ${duracoes.rapido.join(" e ")} ms`);
  ok(Math.max(...duracoes.rapido) < Math.min(...duracoes.normal), "ritmo: no Rápido a mesa do momento encurta");
}

// ------------------------------------------------------------------ mesa em grupo: window.rpgMomentoDaVida abre o mesmo momento
{
  const token = await novaConta("Grupo");
  const heroi = await api("/api/personagens", { nome: "Da Mesa", ...CORPO }, token);
  const { ctx, p, erros } = await novaPagina(token, { width: 1366, height: 768 });
  await esperar(p, () => typeof window.rpgMomentoDaVida === "function" && document.querySelector("#tela-tab-aventuras"));
  // O topo da mesa em grupo avisa a pendência e chama window.rpgMomentoDaVida(personagemId) (static/grupo.js).
  mexerFicha(heroi.id, { nivel: 2, xp: 300, vidaPendente: [2] });
  await p.evaluate((id) => window.rpgMomentoDaVida(id), heroi.id);
  ok(await momentoAberto(p), "mesa em grupo: rpgMomentoDaVida abre o momento");
  ok(await rolar(p, path.join(out, "vida-grupo-durante-1366x768.png")), "mesa em grupo: a rolagem passa pela mesma mesa de dados");
  ok(!lerFicha(heroi.id).vidaPendente, "mesa em grupo: nada pendente depois da rolagem");
  ok(erros.length === 0, "mesa em grupo: nenhum erro de JavaScript" + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

// ------------------------------------------------------------------ fechou no meio: a pendência espera e volta
{
  const token = await novaConta("Fechou");
  const heroi = await api("/api/personagens", { nome: "Fechou a Tela", ...CORPO }, token);
  mexerFicha(heroi.id, { nivel: 2, xp: 300, vidaPendente: [2] });
  const { ctx, p, erros } = await novaPagina(token, { width: 360, height: 640 });
  ok(await momentoAberto(p), "fechar: o momento abre");
  await p.keyboard.press("Escape");
  ok(await esperar(p, () => !document.querySelector("dialog.vida-nivel[open]")), "fechar: Esc fecha sem rolar");
  ok(JSON.stringify(lerFicha(heroi.id).vidaPendente) === "[2]", "fechar: a pendência continua na ficha");
  await p.reload({ waitUntil: "domcontentloaded" });
  ok(await momentoAberto(p), "fechar: recarregou e o momento voltou");
  ok(await rolar(p, path.join(out, "vida-fechar-durante-360x640.png")), "fechar: rolou depois de voltar");
  ok(!lerFicha(heroi.id).vidaPendente, "fechar: nada pendente depois da rolagem");
  ok(erros.length === 0, "fechar: nenhum erro de JavaScript" + (erros.length ? " — " + erros.join(" ;; ") : ""));
  await ctx.close();
}

await browser.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
