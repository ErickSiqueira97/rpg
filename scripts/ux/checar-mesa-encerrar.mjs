// Fechamento da mesa em jogo (Plano de Correção do Bambu, Frente B, cartões 140/11): em 360×640, 412×892 e 1366×768,
// claro e escuro, confere que
//   - na mesa em jogo (o Farol aberto como mesa, que conta nova abre sem rank) a anfitriã vê "Encerrar para todos" ao lado de "Sair da mesa" e a convidada não vê;
//   - o botão pede confirmação e, confirmado, a mesa da anfitriã vira o fim ("A missão foi encerrada.") e a
//     convidada fica livre (o servidor responde "encerrado");
//   - quem assume a mesa porque a anfitriã saiu lê "Agora você é o anfitrião" no cartão de Aventuras, Em andamento;
//   - dentro da mesa, quem assumiu e quem só ficou leem a troca na linha de estado, à vista na tela sem rolar (cartão 140);
//   - nada vaza para o lado e não há erro de JavaScript.
//   DATABASE_PATH=/tmp/rpg-mesa-encerrar.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-mesa-encerrar.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/mesa-encerrar";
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
const sufixo = Date.now().toString(36);
let rodada = 0;
async function conta(prefixo, nome) {
  const usuario = prefixo + sufixo + rodada;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  const termo = await api("/api/termo", null, token);
  if (termo && termo.versao) await api("/api/eu/termo", { versao: termo.versao }, token);
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "testa a mesa",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: ficha.id };
}

async function emJogo(anfitria, convidados) {
  const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: anfitria.ficha, convidados: [] }, anfitria.token);
  // Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
  // Parte 2: o link é de quem está pronto, então vem na resposta do aceite.
  sala.link = (await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: anfitria.ficha }, anfitria.token)).link;
  for (const c of convidados) {
    await api("/api/salas/entrar", { token: sala.link }, c.token);
    await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: c.ficha }, c.token);
  }
  const iniciada = await api(`/api/grupos/${sala.id}/iniciar`, {}, anfitria.token);
  return { id: sala.id, estado: iniciada.estado, msg: iniciada.mensagem };
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
async function pagina(quem, [w, h], tema) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript(([t, m]) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("tema", m); }, [quem.token, tema]);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/");
  // O lobby termina de carregar depois do rpgGrupo existir; abrir a mesa antes disso volta para o lobby.
  await p.waitForFunction(() => window.rpgGrupo && document.querySelector("#lobby")?.checkVisibility()
    && !document.querySelector("#carregando")?.checkVisibility());
  await p.waitForTimeout(1500);
  return { ctx, p, erros };
}
async function abrirMesa(p, id) {
  await p.evaluate((i) => window.rpgGrupo.abrir(i), id);
  await p.waitForFunction(() => document.querySelector("#grupo-mesa")?.checkVisibility() && !document.querySelector("#grupo-sair").hidden);
}
const vis = (p, s) => p.evaluate((sel) => Boolean(document.querySelector(sel)?.checkVisibility()), s);
const cabe = (p) => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);

for (const tam of [[360, 640], [412, 892], [1366, 768]]) for (const tema of ["light", "dark"]) {
  const tag = `${tam.join("x")}-${tema}`;
  rodada++;  // contas novas a cada rodada (o login não se repete)
  const A = await conta("luna", "Luna"), B = await conta("rita", "Rita"), C = await conta("nina", "Nina");

  // 1) Encerrar para todos.
  const m1 = await emJogo(A, [B]);
  ok(m1.estado === "ativo", `${tag}: semente, mesa em jogo (${m1.estado || m1.msg})`);
  const g = await pagina(B, tam, tema);
  await abrirMesa(g.p, m1.id);
  ok(!(await vis(g.p, "#grupo-encerrar")), `${tag} convidada: sem "Encerrar para todos"`);
  await g.ctx.close();

  const a = await pagina(A, tam, tema);
  await abrirMesa(a.p, m1.id);
  await a.p.waitForFunction(() => document.querySelector("#grupo-encerrar")?.checkVisibility());
  await a.p.locator("#grupo-encerrar").scrollIntoViewIfNeeded();
  await a.p.screenshot({ path: `${out}/anfitria-em-jogo-${tag}.png` });
  ok(await vis(a.p, "#grupo-sair") && await vis(a.p, "#grupo-encerrar"), `${tag} anfitriã: "Sair da mesa" e "Encerrar para todos" à vista`);
  await a.p.click("#grupo-encerrar");
  await a.p.waitForFunction(() => document.querySelector("#confirmar-titulo")?.checkVisibility());
  const titulo = await a.p.textContent("#confirmar-titulo");
  await a.p.screenshot({ path: `${out}/anfitria-confirma-${tag}.png` });
  ok(titulo === "Encerrar a missão para todos?", `${tag} anfitriã: confirmação "${titulo}"`);
  await a.p.locator(".confirmar-acoes .botao-selo:visible").click();
  await a.p.waitForFunction(() => document.querySelector("#grupo-fim")?.checkVisibility());
  const fim = (await a.p.textContent("#grupo-fim-texto")).trim();
  await a.p.screenshot({ path: `${out}/anfitria-encerrou-${tag}.png` });
  ok(fim.startsWith("A missão foi encerrada."), `${tag} anfitriã: fim "${fim}"`);
  ok(!(await vis(a.p, "#grupo-encerrar")) && !(await vis(a.p, "#grupo-sair")), `${tag} anfitriã: sem botões de saída no fim`);
  ok(await cabe(a.p), `${tag} anfitriã: nada vaza para o lado`);
  ok(!a.erros.length, `${tag} anfitriã: sem erro de JavaScript${a.erros.length ? " (" + a.erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await a.ctx.close();
  const visto = await api(`/api/grupos/${m1.id}`, null, B.token);
  ok(visto.estado === "encerrado" && visto.resultado === "encerrada", `${tag} convidada: mesa ${visto.estado}/${visto.resultado}`);

  // 2) A anfitriã sai no meio: quem assume lê o aviso em Aventuras.
  const m2 = await emJogo(A, [B, C]);
  await api(`/api/grupos/${m2.id}/sair`, {}, A.token);
  const r = await pagina(B, tam, tema);
  await r.p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await r.p.evaluate(() => document.querySelector("#aventuras-vista-andamento")?.click());
  const achou = await r.p.waitForFunction(() => [...document.querySelectorAll("#lobby *")]
    .some((e) => e.checkVisibility() && e.children.length === 0 && /Agora você é o anfitrião/.test(e.textContent)), null, { timeout: PRAZO })
    .then(() => true, () => false);
  await r.p.screenshot({ path: `${out}/assumiu-aventuras-${tag}.png` });
  ok(achou, `${tag} quem assumiu: "Agora você é o anfitrião" em Aventuras`);
  ok(await cabe(r.p), `${tag} quem assumiu: nada vaza para o lado`);
  ok(!r.erros.length, `${tag} quem assumiu: sem erro de JavaScript${r.erros.length ? " (" + r.erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await r.ctx.close();
  // 3) Dentro da mesa (cartão 140): a troca na linha de estado, à vista sem rolar, para quem assumiu e para quem ficou.
  for (const [quem, rotulo, esperado] of [[B, "quem assumiu", "Luna saiu da mesa. Agora você é o anfitrião."],
    [C, "quem ficou", "Luna saiu da mesa. Agora Rita é o anfitrião."]]) {
    const f = await pagina(quem, tam, tema);
    await abrirMesa(f.p, m2.id);
    const linha = await f.p.waitForFunction((t) => {
      const e = document.querySelector("#grupo-status"); const r = e?.getBoundingClientRect();
      return e?.checkVisibility() && e.textContent.startsWith(t) && r.top >= 0 && r.bottom <= innerHeight ? e.textContent : null;
    }, esperado, { timeout: PRAZO }).then((h) => h.jsonValue(), () => f.p.evaluate(() => document.querySelector("#grupo-status")?.textContent));
    await f.p.screenshot({ path: `${out}/troca-${rotulo.replace(" ", "-")}-${tag}.png` });
    ok(String(linha).startsWith(esperado), `${tag} ${rotulo}: aviso da troca à vista na mesa ("${linha}")`);
    ok(await cabe(f.p), `${tag} ${rotulo} na mesa: nada vaza para o lado`);
    ok(!f.erros.length, `${tag} ${rotulo} na mesa: sem erro de JavaScript${f.erros.length ? " (" + f.erros.slice(0, 3).join(" | ") + ")" : ""}`);
    await f.ctx.close();
  }
  await api(`/api/grupos/${m2.id}/encerrar`, {}, B.token);  // libera as contas para a próxima rodada
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
