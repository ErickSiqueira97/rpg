// Wendel (20/12): o aviso pós-derrota do bestiário ("Eco de Escombro no bestiário: vencida. Ver ficha") ocupava uma
// faixa larga e espremia a narração. Em 360×640, 412×892 e 1366×768, nos temas claro e escuro, confere que ele cabe
// numa linha, tem a largura do conteúdo, não move a narração, e que "Ver ficha" abre a folha da criatura.
// Cartão 328 (Quati, 29/12): a frase nunca corta com reticências. Nome comprido no celular quebra em 2 linhas e
// toma só essa linha a mais da coluna; com 1 linha, a narração continua sem descer nem encolher.
// A resposta de /api/bestiario é de mentira; o aviso sai do verificarNovas de verdade.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-bestiario-aviso.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-bestiario-aviso";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
const { token } = await api("/api/cadastro", { usuario: "aviso" + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
await api(`/api/sagas/${saga.id}/turnos`, { texto: "Olho em volta do cais." }, token);
ok(Boolean(token && ficha.id && saga.id), "semente: conta, herói e saga");

const criatura = (id, nome) => ({ id, nome, encontrada: true, etapa: 2, mundo: "o Rasgo", rank: "E", tipo: "constructo", pv: 12, ca: 12, vitorias: 1 });
// O caso do print e o pior caso: nome comprido, entrada nova e mais de uma novidade.
const CASOS = {
  vencida: { antes: { eco: 1 }, itens: [criatura("eco", "Eco de Escombro")] },
  comprido: { antes: {}, itens: [criatura("longo", "Enxame de Serpentes Venenosas"), criatura("eco", "Eco de Escombro")] },
};

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) for (const tema of ["light", "dark"]) {
  const tag = `${w}x${h}-${tema}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  let itens = [];
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.route("**/api/bestiario", (r) => r.fulfill({ json: { grupos: [{ rotulo: "Criaturas", itens }] } }));
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1200);
  await p.evaluate((id) => abrirSaga(id), saga.id); await p.waitForTimeout(1200);
  await p.evaluate(() => { document.querySelector("#retomar-dialog[open] [data-retomar=continuar]")?.click(); });
  await p.waitForTimeout(600);
  await p.addStyleTag({ content: "#jogo .dicas-primeiro-turno { display: none !important; }" });  // só para o print
  for (const [nome, caso] of Object.entries(CASOS)) {
    itens = caso.itens;
    const m = await p.evaluate(async (antes) => {
      const host = document.querySelector("#bestiario-novidade"), log = document.querySelector("#jogo .log-moldura");
      host.hidden = true;
      const semTopo = log.getBoundingClientRect().top, semAltura = log.getBoundingClientRect().height;
      localStorage.setItem("bestiarioEtapas", JSON.stringify(antes));
      await carregarTardio(BESTIARIO_JS); await rpgBestiario.verificarNovas(host);
      const aviso = host.querySelector(".bestiario-aviso"), botao = host.querySelector("button");
      const a = aviso.getBoundingClientRect(), r = botao.getBoundingClientRect(), l = log.getBoundingClientRect();
      const acima = [...document.querySelectorAll("#jogo .coluna-log > *")].filter((e) => e.checkVisibility() && e !== host && e.compareDocumentPosition(host) & Node.DOCUMENT_POSITION_FOLLOWING && e.offsetHeight);
      const sobre = Math.max(...acima.map((e) => e.getBoundingClientRect().bottom)) - a.top;
      const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
      const toca = (dy) => document.elementFromPoint(cx, cy + dy) === botao;
      let alvo = 0; for (let dy = -50; dy <= 50; dy++) if (toca(dy)) alvo++;
      return { largura: a.width, altura: a.height, coluna: log.clientWidth, desce: l.top - semTopo, perde: semAltura - l.height,
        alvo, sobre, inteira: [...aviso.querySelectorAll("span")].every((s) => s.scrollWidth <= s.clientWidth + 1 && s.scrollHeight <= s.clientHeight + 1), dentro: r.right <= a.right + 1 && r.bottom <= a.bottom + 13, janela: document.documentElement.scrollWidth, texto: aviso.textContent };
    }, caso.antes);
    console.log("     " + tag + " " + nome + " " + JSON.stringify(m));
    await p.screenshot({ path: `${out}/${nome}-${tag}.png` });
    ok(m.inteira && m.altura <= 54, `${tag} ${nome}: a frase inteira, sem reticências, em até 2 linhas (${m.altura.toFixed(0)} px)`);
    const linhaExtra = m.altura > 30 ? 24 : 0;
    ok(nome !== "vencida" || m.altura <= 30, `${tag} ${nome}: o aviso curto cabe numa linha (${m.altura.toFixed(0)} px)`);
    ok(Math.abs(m.desce) <= linhaExtra + 1 && Math.abs(m.perde) <= linhaExtra + 1, `${tag} ${nome}: a narração só perde a 2ª linha do aviso, quando há (${m.desce.toFixed(0)} / ${m.perde.toFixed(0)} px)`);
    ok(m.sobre <= 0, `${tag} ${nome}: não cobre o que está acima (${m.sobre.toFixed(0)} px)`);
    ok(nome !== "vencida" || m.largura < m.coluna * 0.95, `${tag} ${nome}: largura do conteúdo (${m.largura.toFixed(0)} de ${m.coluna})`);
    ok(m.largura <= m.coluna + 1 && m.dentro && m.janela <= w + 1, `${tag} ${nome}: nada vaza, "Ver ficha" inteiro`);
    ok(m.alvo >= 44, `${tag} ${nome}: alvo de toque de "Ver ficha" (${m.alvo} px de altura)`);
    await (w < 768 ? p.tap("#bestiario-novidade button") : p.click("#bestiario-novidade button")); await p.waitForTimeout(400);
    const folha = await p.evaluate(() => [...document.querySelectorAll("dialog[open]")].map((d) => d.textContent).join(" "));
    ok(folha.includes(caso.itens[0].nome), `${tag} ${nome}: "Ver ficha" abre a folha da criatura`);
    if (nome === "vencida") await p.screenshot({ path: `${out}/folha-${tag}.png` });
    await p.keyboard.press("Escape"); await p.waitForTimeout(300);
  }
  ok(!erros.length, `${tag}: sem erro de JavaScript ${erros.join(" | ")}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
