// Provas do cartão 212 (combate enxuto) nas 3 réguas: 360×640, 412×892 e 1366×768.
// O caminho é o de checar-combate-celular.mjs: conta nova, Farol, Prova da Guilda até a luta com o Boneco de Aferição,
// mais um ataque (para o alvo perder PV e a Ação ficar ✓). Confere na tela:
//   - o alvo aparece uma vez só: a faixa "Alvo" com nome, barra, PV e a defesa (o MESMO inimigo.ca do servidor);
//   - nenhum cartão do alvo, nem "Muito ferido"/estado em palavra, visível na caixa "Em combate";
//   - a caixa de combate só com os marcadores (Ação/Bônus/Reação);
//   - "Ordem" compacto, na mesma linha da rodada, sem somar altura à faixa (toque segue com 44 px).
// Adendo (Erick, 26/12 11:09): as caixinhas dizem o estado em palavra ("Ação · usada" / "Bônus · livre") e o
// toque (celular) ou hover (desktop) abre a dica do que é cada uma, sem somar altura à caixa.
// Uso (servidor falso, porta e banco próprios):
//   DATABASE_PATH=<banco> RPG_LLM_FAKE=1 PORT=8812 CADASTRO_MAX_POR_IP=100 python -m app.main
//   BASE=http://127.0.0.1:8812 DATABASE_PATH=<banco> node combate-alvo-provas/provas-combate-alvo.mjs combate-alvo-provas
// (rodar de uma pasta com node_modules/playwright, ou com NODE_PATH apontando para ela)
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8812";
const BANCO = process.env.DATABASE_PATH;
const out = process.argv[2] || "combate-alvo-provas";
const TELAS = [[360, 640], [412, 892], [1366, 768]];
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return { status: r.status, ...JSON.parse(texto) }; } catch { return { status: r.status }; }
}
const semente = (c, m, r) => { ok(c, "semente: " + m + (c ? "" : " (" + (r ? r.status + " " + (r.codigo || "") : "sem resposta") + ")"));
  if (!c) process.exit(1); };

const cadastro = await api("/api/cadastro", { usuario: "alvo" + Date.now().toString(36), senha: "senha-de-teste-123", termo: true });
const { token } = cadastro;
semente(Boolean(token), "conta nova", cadastro);
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
semente(Boolean(ficha.id), "herói criado", ficha);
await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
semente(saga.status === 200, "o Farol abre", saga);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
execFileSync("python3", ["-c", `import json, sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=20)
f = json.loads(c.execute("SELECT sheet_json FROM characters WHERE id = ?", (sys.argv[2],)).fetchone()[0])
f["conclusoesXp"] = {"farol-de-vespera": 1}
c.execute("UPDATE characters SET sheet_json = ? WHERE id = ?", (json.dumps(f, ensure_ascii=False), sys.argv[2]))
c.commit()`, BANCO, ficha.id], { stdio: "inherit" });
const prova = await api("/api/sagas", { personagemId: ficha.id, roteiroId: "prova-da-guilda" }, token);
semente(prova.status === 200, "a Prova da Guilda abre", prova);
for (const texto of [null, "Cumprimento Quitéria e olho o quadro de contratos.", "Faço a tentativa com cuidado.", "Ataco o boneco com a minha arma."]) {
  const r = await api(`/api/sagas/${prova.id}/turnos`, texto ? { texto } : { abertura: true }, token);
  semente(r.status === 200, "turno: " + (texto || "abertura"), r);
}

// A fonte da verdade para nome e defesa é o servidor (GET da missão), não a tela.
const estadoServidor = await api(`/api/sagas/${prova.id}`, null, token);
const inimigoServidor = ((estadoServidor.mundo || {}).inimigos || []).find((i) => Number(i.vida) > 0) || {};
semente(inimigoServidor.ca != null, "o servidor diz a defesa do alvo (" + inimigoServidor.nome + ", ca " + inimigoServidor.ca + ")", estadoServidor);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TELAS) {
  const celular = w < 768;
  const nome = `${w}x${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(20000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/");
  await p.locator("#lobby").waitFor({ timeout: 20000 }).catch(() => {});
  await p.evaluate((id) => abrirSaga(id), prova.id);
  await p.waitForFunction(() => document.querySelector("#hud-contexto[data-tipo=combate]:not([hidden])"), null, { timeout: 20000 }).catch(() => {});
  await p.waitForTimeout(1500);
  const m = await p.evaluate((inimigo) => {
    const vis = (e) => Boolean(e && e.checkVisibility());
    const faixa = document.querySelector("#hud-contexto");
    const caixa = document.querySelector("#cena-combate");
    const alto = (e) => (vis(e) ? Math.round(e.getBoundingClientRect().height) : 0);
    const ordem = faixa && faixa.querySelector(".hud-ordem");
    const rodada = faixa && faixa.querySelector(".hud-rodada");
    return {
      faixaVisivel: vis(faixa) && faixa.dataset.tipo === "combate",
      alvoNome: faixa && faixa.querySelector(".hud-alvo-nome")?.textContent,
      alvoNum: faixa && faixa.querySelector(".hud-alvo-num")?.textContent,
      alvoDefesa: faixa && faixa.querySelector(".hud-alvo-defesa")?.textContent,
      barra: vis(faixa && faixa.querySelector(".hud-alvo-trilho[role=meter]")),
      caServidor: inimigo ? inimigo.ca : undefined,
      nomeServidor: inimigo ? inimigo.nome : undefined,
      cartoesAlvoVisiveis: [...document.querySelectorAll("#cena-combate .cena-inimigo")].filter(vis).length,
      tituloVisivel: vis(document.querySelector("#cena-combate .cena-combate-titulo")),
      estadoEmPalavra: /Muito ferido|Ferido|Ileso|À beira/.test(vis(caixa) ? caixa.innerText : ""),
      nomeNaCaixa: Boolean(inimigo) && vis(caixa) && caixa.innerText.includes(inimigo.nome),
      marcadores: [...document.querySelectorAll("#cena-combate .turno-recurso")].filter(vis).map((x) => x.textContent),
      caixaTexto: vis(caixa) ? caixa.innerText.replace(/\s+/g, " ").trim() : "(caixa escondida)",
      ordemAlto: alto(ordem), linhaRodadaAlto: alto(faixa && faixa.querySelector(".hud-iniciativa")), ordemNaLinhaDaRodada: Boolean(ordem && rodada) && Math.abs(ordem.getBoundingClientRect().top + ordem.getBoundingClientRect().height / 2
        - (rodada.getBoundingClientRect().top + rodada.getBoundingClientRect().height / 2)) < 6,
      faixaAlto: alto(faixa), caixaAlto: alto(caixa),
    };
  }, inimigoServidor);
  console.log("INFO  " + nome + " " + JSON.stringify(m));
  ok(m.faixaVisivel && m.barra, `${nome} faixa "Alvo" à vista com a barra`);
  ok(m.alvoNome === m.nomeServidor, `${nome} faixa com o nome do alvo (${m.alvoNome})`);
  ok(/^\d+\/\d+ PV$/.test(m.alvoNum || ""), `${nome} faixa com o PV (${m.alvoNum})`);
  ok(m.caServidor != null && m.alvoDefesa === "Def " + m.caServidor, `${nome} faixa com a defesa do servidor (${m.alvoDefesa}; ca=${m.caServidor})`);
  ok(m.cartoesAlvoVisiveis === 0 && !m.nomeNaCaixa, `${nome} o alvo não se repete na caixa "Em combate"`);
  ok(!m.estadoEmPalavra, `${nome} sem estado em palavra ("Muito ferido") na tela de combate`);
  ok(!m.tituloVisivel, `${nome} sem o título repetido "Em combate" (a faixa já diz)`);
  ok(m.marcadores.length === 3, `${nome} caixa de combate só com os marcadores: ${m.caixaTexto}`);
  ok(m.marcadores.every((t) => /^(Ação|Bônus|Reação) · (usada|livre)$/.test(t)) && m.marcadores.includes("Ação · usada")
    && m.marcadores.includes("Bônus · livre"), `${nome} caixinhas com o estado em palavra (${m.marcadores.join(" / ")})`);
  // "Ordem" tem caixa de toque de 44 px (HUD-24), mas a linha da rodada fica da altura do texto (margem negativa).
  ok(m.ordemAlto >= 44 && m.linhaRodadaAlto > 0 && m.linhaRodadaAlto < 30 && m.ordemNaLinhaDaRodada,
    `${nome} "Ordem" compacto na linha da rodada (linha com ${m.linhaRodadaAlto} px; toque de ${m.ordemAlto} px)`);
  await p.screenshot({ path: `${out}/combate-${nome}.png` });
  // No celular a coluna rola até a última narração: um segundo print com a caixa de combate (os marcadores) à vista.
  if (celular) {
    await p.evaluate(() => document.querySelector("#cena-combate").scrollIntoView({ block: "center" }));
    await p.waitForTimeout(400);
    await p.screenshot({ path: `${out}/combate-${nome}-caixa.png` });
  }
  // Dica de cada caixinha: toque no celular (foco), hover no desktop. O balão é absoluto: a caixa não cresce.
  for (const [i, rotulo] of [[0, "acao"], [1, "bonus"], [2, "reacao"]]) {
    const chip = p.locator("#cena-combate .turno-recurso").nth(i);
    await chip.evaluate((el) => el.scrollIntoView({ block: "center" }));
    await p.waitForTimeout(200);
    const antes = await p.evaluate(() => Math.round(document.querySelector("#cena-combate").getBoundingClientRect().height));
    const yAntes = await chip.evaluate((el) => Math.round(el.getBoundingClientRect().top));
    if (celular) await chip.tap(); else await chip.hover();
    await p.waitForTimeout(250);
    const d = await chip.evaluate((el) => {
      const s = getComputedStyle(el, "::after"); const r = el.getBoundingClientRect();
      const caixa = document.querySelector("#cena-combate").getBoundingClientRect();
      return { aberta: s.display !== "none", texto: s.content.replace(/^"|"$/g, ""), larg: parseFloat(s.width), x: r.left,
        y: Math.round(r.top), foco: document.activeElement === el, alto: Math.round(caixa.height), vw: innerWidth };
    });
    ok(d.aberta && d.texto.length > 20 && d.alto === antes, `${nome} dica de ${rotulo} abre sem somar altura (caixa ${antes}→${d.alto} px): ${d.texto}`);
    ok(d.y === yAntes, `${nome} tocar em ${rotulo} não rola a coluna (chip em ${yAntes}→${d.y} px)`);
    console.log("INFO  " + nome + " dica " + rotulo + " " + JSON.stringify({ ...d, yAntes }));
    await p.screenshot({ path: `${out}/combate-${nome}-dica-${rotulo}.png` });
  }
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
