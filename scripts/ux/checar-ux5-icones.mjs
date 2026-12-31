// UX5-03 (auditoria de UX de 09/12/2026): ícones e barra de baixo. Em 360×740, 390×844, 1440×900 e 1920×1080:
//   - contadores: todos redondos (raio ≥ metade da altura), mesmo tamanho; cheio em carmim quando é ação sua
//     (duelos 1, campanha 12), um ponto quando é só informativo (aventuras);
//   - barra de baixo (celular): a aba ativa tem a pílula de ~56×32 com raio 16 atrás do ícone, rótulo em carmim,
//     toque ≥ 48 px, e a pílula não encosta na borda nem em "Amigos";
//   - ícones: grade de 24 px, traço 1.75, pontas redondas, cabeças em <circle> (nada de arco "a3 3 0 1 0 0.01 0");
//   - avatares de 40 px redondos com bolinha de status em Amigos, no "Chamar o grupo" e no placar do duelo;
//   - fechar: em todo diálogo e folha, o mesmo × redondo de 44 px, com aria-label, no canto de cima à direita,
//     e nenhum "Fechar", "Fechar loja" ou "Fechar mapa" escrito;
//   - tira print da barra com contadores 1 e 12.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-ux5-icones.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux5-icones";
const TAMANHOS = [[360, 740], [390, 844], [1440, 900], [1920, 1080]];
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
async function conta(nome, heroi) {
  const usuario = nome + Date.now().toString(36) + Math.floor(Math.random() * 1e3);
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123" });
  if (!heroi) return { usuario, token };
  const f = await api("/api/personagens", { nome: heroi, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, token, ficha: f.id };
}
// A: missão aberta, duelo aceito com B e dois amigos (B e C). D: conta sem herói, para a criação.
const A = await conta("ux5i", "Taro");
const B = await conta("ux5j", "Mira");
const C = await conta("ux5k", "Lume");
const D = await conta("ux5l", null);
const saga = await api("/api/sagas", { personagemId: A.ficha }, A.token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
const duelo = await api("/api/duelos", { adversario: A.usuario, personagemId: B.ficha }, B.token);
await api(`/api/duelos/${duelo.id}/aceitar`, { personagemId: A.ficha }, A.token);
for (const x of [B, C]) await api("/api/amigos/pedidos", { usuario: A.usuario }, x.token);
for (const pd of (await api("/api/amigos", null, A.token)).recebidos || []) await api(`/api/amigos/pedidos/${pd.id}/aceitar`, {}, A.token);
// Sala de grupo para o "Chamar o grupo": herói novo pode ainda não ter o rank; aí o item é pulado (e dito).
const sala = await api("/api/grupos", { historiaId: "grupo-corvo-marinho", personagemId: A.ficha, convidados: [] }, A.token);

// ------------------------------------------------------------------ medidas (rodam na página)
function medirFechar(seletorDialogo) {
  const dlg = document.querySelector(seletorDialogo);
  if (!dlg) return { erro: "sem " + seletorDialogo };
  const vis = (el) => el.checkVisibility({ checkVisibilityCSS: true }) && el.getBoundingClientRect().width > 0;
  const xs = [...dlg.querySelectorAll(".fechar-x")].filter(vis);
  const escritos = [...dlg.querySelectorAll("button, a")].filter(vis).map((b) => b.textContent.replace(/\s+/g, " ").trim())
    .filter((t) => /^(×\s*)?Fechar( loja| mapa)?$/i.test(t));
  if (!xs.length) return { erro: "nenhum .fechar-x visível", escritos };
  const x = xs[0];
  const r = x.getBoundingClientRect();
  const cs = getComputedStyle(x);
  // Canto de cima à direita: do diálogo, ou da tela quando o diálogo ocupa a tela toda (mapa e folhas).
  const d = dlg.getBoundingClientRect();
  const cima = Math.max(0, d.top), direita = Math.min(innerWidth, d.right);
  return {
    w: Math.round(r.width), h: Math.round(r.height), raio: parseFloat(cs.borderTopLeftRadius), rotulo: x.getAttribute("aria-label") || "",
    canto: r.right >= direita - 28 && r.top <= cima + 28, escritos, assinatura: [cs.borderTopWidth, cs.borderTopStyle, cs.backgroundColor].join(" "),
  };
}
function medirContadores() {
  return [...document.querySelectorAll("#lobby .lobby-abas .contador")].filter((c) => !c.hidden).map((c) => {
    const r = c.getBoundingClientRect(), cs = getComputedStyle(c);
    const tab = c.closest("[role=tab]").getBoundingClientRect();
    return { nome: c.dataset.contador, urgente: c.dataset.urgente === "true", w: r.width, h: r.height, raio: parseFloat(cs.borderTopLeftRadius),
      fundo: cs.backgroundColor, fonte: parseFloat(cs.fontSize), centro: cs.placeItems || cs.justifyContent, dentro: r.right <= tab.right + 1 && r.left >= tab.left - 1 };
  });
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
const assinaturas = new Set();
for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const celular = w <= 640;
  const novo = async (token) => {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA " + tam + " pageerror " + e.message); });
    await p.goto(BASE + "/"); await p.waitForTimeout(2000);
    return { ctx, p };
  };
  const { ctx, p } = await novo(A.token);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(1000); }
  const fechar = async (nome, seletor) => {
    const m = await p.evaluate(medirFechar, seletor);
    if (m.erro) { ok(false, `${tam} ${nome}: ${m.erro}`); return; }
    assinaturas.add(m.assinatura);
    ok(m.w === 44 && m.h === 44 && m.raio >= 22 && m.rotulo && m.canto && !m.escritos.length,
      `${tam} ${nome}: × redondo ${m.w}×${m.h}, raio ${m.raio}, "${m.rotulo}", canto de cima à direita: ${m.canto}${m.escritos.length ? ", ainda escrito: " + m.escritos.join("/") : ""}`);
    await p.screenshot({ path: `${out}/fechar-${nome}-${tam}.png` });
  };

  // ---------------------------------------------------------------- I1, I2, I3: barra, contadores, ícones
  await p.evaluate(() => {
    document.querySelector("#tela-tab-amigos").click();
    for (const [n, v, u] of [["duelos", 1, "true"], ["grupo", 12, "true"], ["aventuras", 3, "false"]]) {
      const s = document.querySelector(`[data-contador="${n}"]`); s.hidden = false; s.textContent = String(v); s.dataset.urgente = u;
    }
  });
  await p.waitForTimeout(400);
  const cont = await p.evaluate(medirContadores);
  const cheios = cont.filter((c) => c.urgente), pontos = cont.filter((c) => !c.urgente);
  ok(cont.length === 3 && cont.every((c) => c.raio >= c.h / 2 - 0.5 && c.dentro), `${tam} contadores redondos (raio ≥ metade da altura) e dentro da aba: ${cont.map((c) => c.nome + " " + Math.round(c.w) + "×" + Math.round(c.h) + " r" + c.raio).join(", ")}`);
  ok(cheios.length === 2 && new Set(cheios.map((c) => Math.round(c.h))).size === 1 && cheios.every((c) => c.fundo === cheios[0].fundo && c.fonte > 0 && /center/.test(c.centro)),
    `${tam} contadores de ação: mesmo tamanho, cheios em carmim, número no meio (${cheios.map((c) => c.fundo).join(" / ")})`);
  ok(pontos.length === 1 && Math.abs(pontos[0].w - pontos[0].h) < 0.5 && pontos[0].w <= 12 && pontos[0].fonte === 0, `${tam} contador informativo vira ponto (${pontos.map((c) => Math.round(c.w) + "px").join("")})`);
  const icones = await p.evaluate(() => [...document.querySelectorAll("#lobby .lobby-abas [role=tab]")].map((t) => {
    const s = t.querySelector(".lobby-aba-icone"), cs = getComputedStyle(s);
    return { id: t.id, vb: s.getAttribute("viewBox"), traco: parseFloat(cs.strokeWidth), ponta: cs.strokeLinecap, junta: cs.strokeLinejoin,
      ativo: t.getAttribute("aria-selected") === "true", circulos: s.querySelectorAll("circle").length, arco: /a[\d.]+ [\d.]+ 0 1 0 0\.01 0/.test(s.innerHTML) };
  }));
  ok(icones.length === 6 && icones.every((i) => i.vb === "0 0 24 24" && i.ponta === "round" && i.junta === "round" && !i.arco && (i.ativo || i.traco === 1.75)),
    `${tam} 6 ícones na grade de 24 px, traço 1.75, pontas redondas, sem cabeça em arco`);
  const cabecas = Object.fromEntries(icones.map((i) => [i.id.replace("tela-tab-", ""), i.circulos]));
  ok(cabecas.herois === 1 && cabecas.amigos === 1 && cabecas.grupo === 3, `${tam} cabeças em <circle>: Heróis 1, Amigos 1, Campanha 3`);
  const tresRaios = await p.evaluate(() => new Set([...document.querySelectorAll("#tela-tab-grupo circle")].map((c) => c.getAttribute("r"))).size);
  ok(tresRaios === 1, `${tam} Campanha: as 3 cabeças do mesmo tamanho`);
  if (celular) {
    const ativa = await p.evaluate(() => {
      const t = document.querySelector("#tela-tab-amigos"), s = t.querySelector(".lobby-aba-icone");
      const r = s.getBoundingClientRect(), cs = getComputedStyle(s), tr = t.getBoundingClientRect();
      return { w: r.width, h: r.height, raio: parseFloat(cs.borderTopLeftRadius), fundo: cs.backgroundColor, toque: tr.height, larguraToque: tr.width,
        folgaDireita: innerWidth - r.right, rotulo: getComputedStyle(t.querySelector(".lobby-aba-rotulo")).color, carmim: getComputedStyle(document.body).getPropertyValue("--carmim").trim(),
        bordaTopo: parseFloat(getComputedStyle(t).borderTopWidth) };
    });
    ok(Math.abs(ativa.w - 56) <= 2 && Math.abs(ativa.h - 32) <= 2 && ativa.raio === 16 && !/rgba\(0, 0, 0, 0\)|transparent/.test(ativa.fundo),
      `${tam} aba ativa: pílula ${Math.round(ativa.w)}×${Math.round(ativa.h)}, raio ${ativa.raio}, fundo ${ativa.fundo}`);
    ok(ativa.toque >= 48 && ativa.folgaDireita >= 2 && ativa.bordaTopo === 0, `${tam} aba ativa: toque ${Math.round(ativa.toque)} px, ${Math.round(ativa.folgaDireita)} px da borda direita, sem filete em cima`);
  } else {
    const desk = await p.evaluate(() => [...document.querySelectorAll("#lobby .lobby-abas .lobby-aba-icone")].every((s) => s.getBoundingClientRect().width > 0));
    ok(desk, `${tam} abas do desktop com os mesmos ícones`);
  }
  const barra = await p.evaluate(() => { const r = document.querySelector("#lobby .lobby-nav").getBoundingClientRect(); return { x: 0, y: Math.max(0, r.top - 4), width: innerWidth, height: Math.min(r.height + 8, innerHeight) }; });
  await p.screenshot({ path: `${out}/barra-${tam}.png`, clip: barra });

  // ---------------------------------------------------------------- I4: avatares
  await p.evaluate(() => window.rpgAmigos && rpgAmigos.carregar()); await p.waitForTimeout(800);
  const avs = await p.evaluate(() => [...document.querySelectorAll("#amigos-lista .amigo-cartao")].map((li) => {
    const a = li.querySelector(".avatar"); if (!a) return null;
    const r = a.querySelector(".avatar-rosto").getBoundingClientRect();
    return { w: Math.round(r.width), h: Math.round(r.height), raio: getComputedStyle(a.querySelector(".avatar-rosto")).borderTopLeftRadius, status: (a.querySelector(".avatar-status") || {}).dataset?.status };
  }));
  ok(avs.length === 2 && avs.every((a) => a && a.w === 40 && a.h === 40 && a.raio === "50%" && a.status), `${tam} Amigos: avatar redondo de 40 px com status (${avs.map((a) => a && a.status).join(", ")})`);
  await p.screenshot({ path: `${out}/amigos-${tam}.png` });

  // ---------------------------------------------------------------- I5: fechar, em todo diálogo
  await p.evaluate(() => document.querySelector("#abrir-loja").click()); await p.waitForTimeout(900);
  await fechar("loja", "#loja-dialog");
  await p.evaluate(() => document.querySelector("#fechar-loja").click()); await p.waitForTimeout(300);
  await p.evaluate(() => document.querySelector("#abrir-perfil").click()); await p.waitForTimeout(900);
  await fechar("perfil", "#perfil-dialog");
  await p.evaluate(() => document.querySelector("#perfil-fechar").click()); await p.waitForTimeout(300);
  await p.evaluate(() => document.querySelector("#abrir-feedback").click()); await p.waitForTimeout(500);
  await fechar("feedback", "#feedback-dialog");
  await p.evaluate(() => document.querySelector("[data-feedback-fechar]").click()); await p.waitForTimeout(300);
  await p.evaluate((u) => window.rpgDuelos.perfilPersonagem && window.rpgDuelos.perfilPersonagem(u), B.usuario).catch(() => {});
  await p.waitForTimeout(800);
  if (await p.evaluate(() => document.querySelector("#personagem-perfil-dialog").open)) {
    await fechar("perfil-heroi", "#personagem-perfil-dialog");
    await p.evaluate(() => document.querySelector("#pp-fechar").click());
  } else {
    // Sem o atalho, confere o botão no HTML: o mesmo × com aria-label.
    const pp = await p.evaluate(() => { const x = document.querySelector("#pp-fechar"); return x.classList.contains("fechar-x") && !!x.getAttribute("aria-label") && x.textContent.trim() === "×"; });
    ok(pp, `${tam} perfil do herói: o fechar é o × padrão (conferido no HTML)`);
  }
  await p.evaluate(() => { document.querySelector("#jogar-aviso-deck").showModal(); }); await p.waitForTimeout(300);
  await fechar("aviso-deck", "#jogar-aviso-deck");
  await p.evaluate(() => document.querySelector("[data-jogar-fechar]").click()); await p.waitForTimeout(300);

  await p.evaluate((id) => abrirSaga(id), saga.id); await p.waitForTimeout(1500);
  await p.evaluate(() => document.querySelector("#abrir-ficha-aventura").click()); await p.waitForTimeout(800);
  await fechar("ficha", "#ficha-aventura");
  await p.evaluate(() => document.querySelector("#fechar-ficha-aventura").click()); await p.waitForTimeout(300);
  if (w < 960) {
    await p.evaluate(() => document.querySelector('[data-folha-aba="tab-inventario"]').click()); await p.waitForTimeout(700);
    await fechar("folha", "#coluna-painel");
    await p.evaluate(() => document.querySelector(".folha-fechar").click()); await p.waitForTimeout(400);
  }
  await p.evaluate(() => document.querySelector("#missao-mapa-tela, [data-abrir-mapa]")?.click()); await p.waitForTimeout(1000);
  if (await p.evaluate(() => !!document.querySelector("dialog.mp-tela-cheia[open]"))) {
    await fechar("mapa", "dialog.mp-tela-cheia[open]");
    await p.evaluate(() => document.querySelector("dialog.mp-tela-cheia[open] .mp-tela-fechar").click()); await p.waitForTimeout(300);
  }
  await p.evaluate(() => document.querySelector("#inicio").click()); await p.waitForTimeout(800);

  // Duelo: o placar mostra os dois rostos em círculos de 40 px.
  await p.evaluate((id) => window.rpgDuelos.abrir(id), duelo.id); await p.waitForTimeout(1200);
  const placar = await p.evaluate(() => [...document.querySelectorAll("#duelo-placar .placar-retrato")].map((x) => { const r = x.getBoundingClientRect(); const f = x.querySelector(".retrato").getBoundingClientRect(); return [Math.round(f.width), Math.round(f.height), getComputedStyle(x.querySelector(".retrato")).borderTopLeftRadius, Math.round(r.width)]; }));
  ok(placar.length === 2 && placar.every(([a, c, r, t]) => a === 40 && c === 40 && r === "50%" && t >= 44), `${tam} duelo: 2 rostos redondos de 40 px com toque de 44 (${placar.map((x) => x.join("/")).join(", ")})`);
  await p.screenshot({ path: `${out}/duelo-${tam}.png` });

  // Chamar o grupo: só com a sala aberta (o herói novo pode não ter o rank da história).
  if (sala && sala.id) {
    await p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id); await p.waitForTimeout(1800);
    const chamar = await p.evaluate(() => ({ amigos: [...document.querySelectorAll("#saguao-amigos .amigo-cartao")].map((li) => !!li.querySelector(".avatar .avatar-status")),
      assentos: [...document.querySelectorAll("#saguao-assentos .saguao-assento:not(.vazio)")].map((li) => !!li.querySelector(".avatar .avatar-status")) }));
    ok(chamar.amigos.length >= 1 && chamar.amigos.every(Boolean) && chamar.assentos.every(Boolean), `${tam} saguão: avatar com status nos assentos (${chamar.assentos.length}) e no "Chamar o grupo" (${chamar.amigos.length})`);
    await p.screenshot({ path: `${out}/saguao-${tam}.png`, fullPage: true });
  } else {
    console.log(`PULADO ${tam} saguão: a sala não abriu (${(sala && (sala.erro || sala.detail || sala.mensagem)) || "sem rank"}); os avatares do saguão usam o mesmo rpgRetrato.avatar de Amigos`);
  }
  await ctx.close();

  // Criação de personagem (conta sem herói): o × no canto, em todas as larguras.
  const sem = await novo(D.token);
  await sem.p.evaluate(() => document.querySelector("#abrir-ficha").click()); await sem.p.waitForTimeout(900);
  const m = await sem.p.evaluate(medirFechar, "#ficha-dialog");
  if (m.erro) ok(false, `${tam} criação: ${m.erro}`);
  else {
    assinaturas.add(m.assinatura);
    ok(m.w === 44 && m.h === 44 && m.raio >= 22 && m.rotulo && m.canto, `${tam} criação: × redondo ${m.w}×${m.h}, "${m.rotulo}", canto: ${m.canto}`);
  }
  await sem.p.screenshot({ path: `${out}/fechar-criacao-${tam}.png` });
  await sem.ctx.close();
}
ok(assinaturas.size === 1, `o × é o mesmo em todos os diálogos (borda e fundo): ${[...assinaturas].join(" | ")}`);
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
