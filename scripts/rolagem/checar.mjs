// Checagem de rolagem horizontal: abre cada tela em 360, 390 e 768 px e lista os elementos que passam
// da largura da tela (início, aventuras, campanha, amigos, mesa solo, saguão, mesa em grupo, painel).
// Não roda no pytest (precisa de navegador). Como usar, com o servidor local em modo falso:
//   DATABASE_PATH=/tmp/rpg-rolagem/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 ADMIN_USUARIOS=novato_solo11 python -m app.main
//   python scripts/rolagem/semear.py http://127.0.0.1:8765 /tmp/rpg-rolagem/rpg.sqlite > /tmp/semente.json
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/rolagem/checar.mjs /tmp/semente.json [pasta-de-prints]
// Sai com código 1 se alguma tela estourar.
import { chromium } from "playwright-core";
import fs from "node:fs";

const seed = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const shots = process.argv[3] || "";
const BASE = "http://127.0.0.1:8765";
const LARGURAS = [360, 390, 412, 768];

const telas = {
  inicio: async (p) => { await p.evaluate(() => window.irParaTela && irParaTela("herois")); },
  aventuras: async (p) => { await p.evaluate(() => window.irParaTela && irParaTela("aventuras")); },
  campanha: async (p) => { await p.evaluate(() => { irParaTela("grupo"); return window.rpgGrupo && rpgGrupo.carregar(); }); },
  amigos: async (p) => { await p.evaluate(() => { irParaTela("amigos"); document.querySelector("#tela-tab-amigos").click(); }); },
  mesaSolo: async (p, s) => { await p.evaluate((id) => abrirSaga(id), s.saga); },
  saguao: async (p, s) => { await p.evaluate((id) => rpgGrupo.abrir(id), s.sala); },
  mesaGrupo: async (p, s) => { await p.evaluate((id) => rpgGrupo.abrir(id), s.mesa); },
};

const medir = () => {
  const vw = document.documentElement.clientWidth;
  const fora = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && (r.right > vw + 1 || r.left < -1); };
  const caminho = (el) => { const partes = []; let n = el; while (n && n !== document.body && partes.length < 5) {
    partes.unshift(n.tagName.toLowerCase() + (n.id ? "#" + n.id : "") + (typeof n.className === "string" && n.className ? "." + n.className.trim().split(/\s+/).join(".") : "")); n = n.parentElement; }
    return partes.join(" > "); };
  const culpados = [];
  for (const el of document.querySelectorAll("body *")) {
    if (!fora(el)) continue;
    if (el.closest("svg") && el.tagName.toLowerCase() !== "svg") continue;
    if (getComputedStyle(el).position === "fixed" || el.closest("[hidden]")) continue;
    // Dentro de uma faixa que rola na horizontal de propósito (chips de ideias e de viagem, abas da
    // loja): o elemento passa da borda da faixa, mas a página não rola. Conta só se a faixa estourar.
    let rolavel = el.parentElement;
    while (rolavel && rolavel !== document.body && !["auto", "scroll"].includes(getComputedStyle(rolavel).overflowX)) rolavel = rolavel.parentElement;
    if (rolavel && rolavel !== document.body && !fora(rolavel)) continue;
    // folha: nenhum filho também estoura
    if (Array.from(el.children).some(fora)) continue;
    const r = el.getBoundingClientRect();
    culpados.push({ el: caminho(el), w: Math.round(r.width), right: Math.round(r.right) });
  }
  return { vw, scroll: document.documentElement.scrollWidth, culpados: culpados.slice(0, 14), n: culpados.length };
};

const browser = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox", "--disable-gpu"] });
let falhas = 0;
for (const w of LARGURAS) {
  const ctx = await browser.newContext({ viewport: { width: w, height: 800 }, deviceScaleFactor: 1, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.removeItem("sagaId"); localStorage.setItem("mesaQualidade", "2d"); }, seed.token);
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  let p = null;
  for (const [nome, abrir] of Object.entries(telas)) {
    if (p) await p.close().catch(() => {});
    p = await ctx.newPage();
    p.on("dialog", (d) => d.dismiss());
    p.on("crash", () => console.log("    (página travou)"));
    await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: 20000 });
    await p.waitForTimeout(600);
    try { await abrir(p, seed); } catch (e) { console.log(w, nome, "erro ao abrir:", e.message.split("\n")[0]); }
    await p.waitForTimeout(1200);
    let m; try { m = await p.evaluate(medir); } catch (e) { console.log(w, nome, "falhou medir", e.message.split("\n")[0]); falhas++; continue; }
    const ruim = m.scroll > m.vw || m.n > 0;
    if (ruim) falhas++;
    console.log(`${w}px ${nome}: scrollWidth=${m.scroll} vw=${m.vw} ${ruim ? "ESTOURA" : "ok"}`);
    if (ruim) m.culpados.forEach((c) => console.log("    ", JSON.stringify(c)));
    if (shots) await p.screenshot({ path: `${shots}/${nome}-${w}.png`, fullPage: false });
  }
  // painel
  await p.close().catch(() => {});
  p = await ctx.newPage();
  await p.goto(BASE + "/admin", { waitUntil: "domcontentloaded", timeout: 20000 });
  await p.waitForTimeout(1000);
  const m = await p.evaluate(medir);
  const ruim = m.scroll > m.vw || m.n > 0;
  if (ruim) falhas++;
  console.log(`${w}px painel: scrollWidth=${m.scroll} vw=${m.vw} ${ruim ? "ESTOURA" : "ok"}`);
  if (ruim) m.culpados.forEach((c) => console.log("    ", JSON.stringify(c)));
  if (shots) await p.screenshot({ path: `${shots}/painel-${w}.png` });
  await ctx.close();
}
await browser.close();
console.log(falhas ? `FALHAS: ${falhas}` : "SEM ROLAGEM HORIZONTAL");
process.exit(falhas ? 1 : 0);
