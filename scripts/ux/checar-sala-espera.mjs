// Sala de espera da mesa (walkthrough do Erick, 20/12): em 360×640, 412×892 e 1366×768, claro e escuro, confere que
//   - Copiar link, WhatsApp e Discord ficam na mesma linha, do mesmo tamanho (21/12: no lugar do código), e há um
//     Discord só na sala;
//   - "Começar" é o maior botão e aparece sem rolar no celular;
//   - a conversa tem o balão de fala;
//   - o toque num herói abre a ficha (retrato, nome, classe, nível e registro), para o anfitrião e para o convidado;
//   - o convidado pronto tem o próprio link na mesma linha, sem "Começar" nem "Gerar novo link" (cartão 147, parte 2);
//   - nada vaza para o lado e não há erro de JavaScript.
//   DATABASE_PATH=/tmp/rpg-sala.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=50 DISCORD_URL=https://discord.gg/exemplo python -m app.main
//   NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-sala-espera.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/sala-espera";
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
async function conta(prefixo, nome, conceito) {
  const usuario = prefixo + sufixo;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito,
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: ficha.id };
}
const A = await conta("anfitriao", "Taro", "procura o farol");
const B = await conta("convidado", "Rin", "segue o Taro");
const C = await conta("pendente", "Kael", "ainda não chegou");
// Missão de rank E: herói novo, sem rank, pode abrir a mesa.
const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: A.ficha, convidados: [] }, A.token);
// Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
// Parte 2: o link é de quem está pronto, então vem na resposta do aceite.
sala.link = (await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: A.ficha }, A.token)).link;
ok(Boolean(sala.id), `semente: sala aberta (${sala.id ? sala.titulo : sala.mensagem})`);
await api(`/api/grupos/${sala.id}/chat`, { texto: "Bora? Estou pronto." }, A.token);
// B só entra depois das medidas: a sala começa com um herói pronto e o "Começar" ainda desligado.
// Cartão 147 (parte 2): quem saiu não volta pelo link, então do segundo tamanho em diante o anfitrião chama B pelo nome.
let bSaiu = false;
const entrarB = async () => {
  if (bSaiu) await api(`/api/grupos/${sala.id}/convidar`, { usuario: B.usuario }, A.token);
  else await api("/api/salas/entrar", { token: sala.link }, B.token);
  await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: B.ficha }, B.token);
};
await api(`/api/grupos/${sala.id}/convidar`, { usuario: C.usuario }, A.token);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function abrir(quem, [w, h], tema) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript(([t, m]) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("tema", m); }, [quem.token, tema]);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  await p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id); await p.waitForTimeout(1800);
  return { ctx, p, erros };
}
const semVazar = (p) => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
const medir = (p) => p.evaluate(() => {
  const r = (e) => { if (!e || !e.checkVisibility()) return null; const c = e.getBoundingClientRect(); return { x: c.x, y: c.y, w: c.width, h: c.height, fim: c.bottom + scrollY, fonte: parseFloat(getComputedStyle(e).fontSize) }; };
  const discords = [...document.querySelectorAll("#grupo-mesa a")].filter((e) => /Discord/.test(e.textContent) && e.checkVisibility());
  return { copiar: r(document.querySelector("#saguao-copiar-link")), whats: r(document.querySelector("#saguao-whatsapp")), discord: r(discords[0]), quantos: discords.length, texto: discords[0]?.textContent.trim(),
    novo: r(document.querySelector("#saguao-novo-link")),
    comecar: r(document.querySelector("#grupo-iniciar")), balao: r(document.querySelector("#saguao-chat > summary svg")), alto: innerHeight };
});
async function fichaDe(p, nome, usuario, tag) {
  await p.evaluate((u) => [...document.querySelectorAll("#saguao-assentos .saguao-assento-botao")].find((e) => e.textContent.includes(u))?.click(), usuario);
  await p.waitForTimeout(1200);
  const f = await p.evaluate(() => { const d = document.querySelector("dialog.folha-heroi[open]");
    return d && { titulo: d.querySelector("h2").textContent, sub: d.querySelector(".folha-baixo-sub").textContent, retrato: Boolean(d.querySelector(".retrato svg")),
      tiles: d.querySelectorAll(".stat-tile").length, cabe: d.scrollWidth <= d.clientWidth + 1, acoes: [...d.querySelectorAll(".saguao-botoes button")].map((x) => x.textContent) }; });
  ok(Boolean(f && f.titulo === nome && /nível \d/.test(f.sub) && f.retrato && f.tiles === 4 && f.cabe), `${tag}: o toque em ${nome} abre a ficha (${JSON.stringify(f)})`);
  return f;
}

for (const tam of [[360, 640], [412, 892], [1366, 768]]) for (const tema of ["light", "dark"]) {
  const tag = `${tam.join("x")}-${tema}`;
  const { ctx, p, erros } = await abrir(A, tam, tema);
  await p.screenshot({ path: `${out}/sala-${tag}.png` });
  await p.screenshot({ path: `${out}/sala-inteira-${tag}.png`, fullPage: true });
  const m = await medir(p);
  ok(m.quantos === 1 && m.texto === "Discord", `${tag}: um Discord só na sala (${m.quantos}, "${m.texto}")`);
  const iguais = (x, y) => x && y && Math.abs(x.y - y.y) <= 1 && Math.abs(x.w - y.w) <= 1 && Math.abs(x.h - y.h) <= 1;
  ok(iguais(m.copiar, m.whats) && iguais(m.whats, m.discord) && m.copiar.x < m.whats.x && m.whats.x < m.discord.x && m.discord.h >= 44,
    `${tag}: Copiar link, WhatsApp e Discord lado a lado, do mesmo tamanho (${JSON.stringify([m.copiar, m.whats, m.discord])})`);
  ok(m.comecar && m.comecar.w > m.discord?.w && m.comecar.h > m.discord.h && m.comecar.fonte > m.discord.fonte, `${tag}: "Começar" é o maior botão (${JSON.stringify(m.comecar)})`);
  ok(m.comecar.fim <= m.alto, `${tag}: "Começar" aparece sem rolar (${Math.round(m.comecar.fim)} ≤ ${m.alto})`);
  ok(Boolean(m.balao), `${tag}: a conversa tem o balão`);
  ok(await semVazar(p), `${tag}: nada vaza para o lado`);
  ok(await p.evaluate(() => document.querySelector("#grupo-iniciar").disabled && document.querySelector("#grupo-iniciar-aviso").checkVisibility()), `${tag}: com um só pronto, "Começar" fica desligado e diz o motivo`);
  await entrarB(); await p.waitForTimeout(3500);
  await p.screenshot({ path: `${out}/sala-pronta-${tag}.png` });
  ok(await p.evaluate(() => !document.querySelector("#grupo-iniciar").disabled), `${tag}: com dois prontos, "Começar" liga`);
  const deB = await fichaDe(p, "Rin", B.usuario, `${tag} anfitrião`);
  ok(Boolean(deB && deB.acoes.includes("Remover") && deB.acoes.includes("Passar anfitrião")), `${tag}: as ações do anfitrião seguem na ficha`);
  await p.screenshot({ path: `${out}/ficha-${tag}.png` });
  await p.keyboard.press("Escape"); await p.waitForTimeout(300);
  await fichaDe(p, "Taro", A.usuario, `${tag} o próprio herói`);
  await p.keyboard.press("Escape");
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();

  const g = await abrir(B, tam, tema);
  const mg = await medir(g.p);
  ok(mg.quantos === 1 && iguais(mg.copiar, m.copiar) && iguais(mg.whats, m.whats) && iguais(mg.discord, m.discord) && !mg.comecar && !mg.novo,
    `${tag} convidado pronto: o próprio link na mesma linha, sem "Começar" nem "Gerar novo link" (${JSON.stringify([mg.copiar, mg.whats, mg.discord, mg.novo])})`);
  ok(await semVazar(g.p), `${tag} convidado: nada vaza para o lado`);
  await g.p.screenshot({ path: `${out}/convidado-${tag}.png` });
  const deA = await fichaDe(g.p, "Taro", A.usuario, `${tag} convidado`);
  ok(!deA || !deA.acoes.some((x) => /Remover|Passar/.test(x)), `${tag} convidado: sem ações de anfitrião`);
  ok(!g.erros.length, `${tag} convidado: sem erro de JavaScript${g.erros.length ? " (" + g.erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await g.ctx.close();
  await api(`/api/grupos/${sala.id}/sair`, {}, B.token);  // volta a "um pronto só" para o próximo tamanho
  bSaiu = true;
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
