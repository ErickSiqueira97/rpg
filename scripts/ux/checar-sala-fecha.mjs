// Sala fecha pra todos (relato do Erick, 21/12): em 360×640, 412×892 e 1366×768, claro e escuro, confere que
//   - o convidado está com a sala aberta, o anfitrião fecha e a tela do convidado vira sozinha (polling) para o fim;
//   - na sala fechada a lista de jogadores some (ninguém "Na mesa") e só o painel do fim aparece, com
//     "O anfitrião encerrou a mesa." e o botão "Voltar ao início";
//   - o anfitrião que reabre a sala lê "Você fechou a sala.";
//   - o painel do fim não é caixa dentro de caixa (regra 10), nada vaza para o lado e não há erro de JavaScript.
//   DATABASE_PATH=/tmp/rpg-sala-fecha.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=50 python -m app.main
//   NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-sala-fecha.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/sala-fecha";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const sufixo = Date.now().toString(36);
async function conta(prefixo, nome) {
  const usuario = prefixo + sufixo;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "testa a sala",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: ficha.id };
}
const A = await conta("anfitriao", "Taro");
const B = await conta("convidado", "Rin");

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function abrir(quem, sala, [w, h], tema) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript(([t, m]) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("tema", m); }, [quem.token, tema]);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  await p.evaluate((id) => window.rpgGrupo.abrir(id), sala); await p.waitForTimeout(1800);
  return { ctx, p, erros };
}
const estado = (p) => p.evaluate(() => {
  const vis = (s) => Boolean(document.querySelector(s)?.checkVisibility());
  const fim = document.querySelector("#grupo-fim");
  // Regra 10: borda só no elemento folha. Conta caixas com borda dentro do painel do fim que têm outra caixa com borda dentro.
  const temBorda = (e) => { const s = getComputedStyle(e); return parseFloat(s.borderTopWidth) > 0 && s.borderTopStyle !== "none" && parseFloat(s.borderLeftWidth) > 0; };
  const caixas = fim ? [fim, ...fim.querySelectorAll("*")].filter((e) => e.checkVisibility() && temBorda(e) && e.tagName !== "BUTTON") : [];
  const aninhadas = caixas.filter((e) => [...e.querySelectorAll("*")].some((f) => f.checkVisibility() && temBorda(f))).length;
  return { fim: vis("#grupo-fim"), jogadores: vis("#grupo-jogadores"), naMesa: [...document.querySelectorAll("#grupo-mesa .grupo-selo")].filter((e) => e.checkVisibility()).length,
    texto: document.querySelector("#grupo-fim-texto")?.textContent.trim(), voltar: vis("#grupo-fim-voltar"), sair: vis("#grupo-sair"),
    saguao: vis("#grupo-preparo"), aninhadas, cabe: document.documentElement.scrollWidth <= innerWidth + 1 };
});

for (const tam of [[360, 640], [412, 892], [1366, 768]]) for (const tema of ["light", "dark"]) {
  const tag = `${tam.join("x")}-${tema}`;
  const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: A.ficha, convidados: [] }, A.token);
  // Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
  // Parte 2: o link é de quem está pronto, então vem na resposta do aceite.
  sala.link = (await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: A.ficha }, A.token)).link;
  ok(Boolean(sala.id), `${tag}: semente, sala aberta (${sala.id ? sala.titulo : sala.mensagem})`);
  await api("/api/salas/entrar", { token: sala.link }, B.token);
  await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: B.ficha }, B.token);

  // O convidado está na sala, olhando; o anfitrião fecha. O polling (3 s) leva a tela dele ao fim sozinho.
  const g = await abrir(B, sala.id, tam, tema);
  const antes = await estado(g.p);
  ok(antes.saguao && !antes.fim, `${tag} convidado: antes de fechar, está no saguão`);
  await api(`/api/grupos/${sala.id}/sair`, {}, A.token);
  await g.p.waitForTimeout(4500);
  const e = await estado(g.p);
  await g.p.screenshot({ path: `${out}/convidado-fechou-${tag}.png` });
  ok(e.fim && e.voltar && !e.saguao && !e.sair, `${tag} convidado: só o painel do fim, com "Voltar ao início" (${JSON.stringify(e)})`);
  ok(!e.jogadores && e.naMesa === 0, `${tag} convidado: ninguém listado "Na mesa" (lista ${e.jogadores ? "visível" : "escondida"}, selos ${e.naMesa})`);
  ok(e.texto === "O anfitrião encerrou a mesa.", `${tag} convidado: aviso "${e.texto}"`);
  ok(e.aninhadas === 0, `${tag} convidado: sem caixa dentro de caixa no fim (${e.aninhadas})`);
  ok(e.cabe, `${tag} convidado: nada vaza para o lado`);
  ok(!g.erros.length, `${tag} convidado: sem erro de JavaScript${g.erros.length ? " (" + g.erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await g.ctx.close();

  const h = await abrir(A, sala.id, tam, tema);
  const eh = await estado(h.p);
  await h.p.screenshot({ path: `${out}/anfitriao-fechou-${tag}.png` });
  ok(eh.fim && !eh.jogadores && eh.naMesa === 0 && eh.texto === "Você fechou a sala.", `${tag} anfitrião: "${eh.texto}", lista escondida`);
  ok(eh.cabe && !h.erros.length, `${tag} anfitrião: nada vaza e sem erro de JavaScript${h.erros.length ? " (" + h.erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await h.ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
