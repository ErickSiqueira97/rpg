// Cartão 378 (Auditoria 108, frente F3): a Cena da missão no 360, conferida contra o Componente Master
// (static/missao-tela.js, cartões 375/#775 e #786). Em 360×640, 412×892 e 1366×768, na missão solo e na mesa em grupo:
//   - abertura: a fileira sem caixa (só os botões têm borda), o objetivo em 1 linha e a narração sem moldura nem
//     separador com borda entre as falas; mede o vazio entre a fileira e o primeiro texto;
//   - o toque no objetivo abre a aba Missão (C-12 do cartão 105), nos dois modos, venha o HUD antes ou depois do
//     componente;
//   - escolha consequente aberta: a Cena mostra um botão que leva às opções (as opções moram no painel Missão, 318);
//   - combate: golpes acima do campo, nada vaza, narração com altura;
//   - mapa: "Abrir mapa" ocupa a tela inteira e fecha.
// Capturas de cada estado nas 3 telas.
//   DATABASE_PATH=<…sqlite> RPG_LLM_FAKE=1 CADASTRO_MAX_POR_IP=100 PORT=8765 python -m app.main
//   BASE=http://127.0.0.1:8765 NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-378-cena.mjs [capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "telas-378";
fs.mkdirSync(out, { recursive: true });
const TELAS = [[360, 640, "360x640"], [412, 892, "412x892"], [1366, 768, "1366x768"]];
const PRAZO = 45000;
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
const medida = (m, v) => console.log("MEDE  " + m + " " + JSON.stringify(v));
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const sufixo = Date.now().toString(36);
async function conta(prefixo) {
  const usuario = prefixo + sufixo;
  const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
  return { usuario, token };
}
async function heroi(dono, nome) {
  const f = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "checador do cartão 378",
    atributos: ATRIBUTOS, racaId: "humano", corpo: "masculino" }, dono.token);
  ok(Boolean(f.id), `semente: herói ${nome}${f.id ? "" : " (" + (f.mensagem || "") + ")"}`);
  return f;
}

// ------------------------------------------------------------------ medidas (rodam na página)
function medirCena([raiz, prefixo]) {
  const r = document.querySelector(raiz);
  const vis = (e) => !!e && e.checkVisibility() && e.getBoundingClientRect().height > 0;
  const caixa = (e) => { if (!vis(e)) return null; const b = e.getBoundingClientRect(); return { y: Math.round(b.top), base: Math.round(b.bottom), x: Math.round(b.left), w: Math.round(b.width), h: Math.round(b.height) }; };
  const borda = (e) => { const c = getComputedStyle(e); return ["Top", "Right", "Bottom", "Left"].filter((l) => parseFloat(c["border" + l + "Width"]) > 0 && c["border" + l + "Style"] !== "none").length; };
  const moldura = (e) => { if (!e) return null; const c = getComputedStyle(e); return { borda: borda(e), sombra: c.boxShadow, fundo: c.backgroundColor, imagem: c.backgroundImage.slice(0, 40), contorno: c.outlineStyle }; };
  const folhas = r.querySelector(".jogo-folhas");
  const objetivo = r.querySelector("#" + prefixo + "cena-objetivo");
  const log = r.querySelector("#" + prefixo + "log");
  const primeiro = log && [...log.children].find(vis);
  const acao = r.querySelector("#" + prefixo + "acao");
  const coluna = r.querySelector(".coluna-log");
  const hud = document.querySelector("#hud-missao");
  // Separadores entre as falas da narração: borda em cima/embaixo de cada fala, ou <hr>.
  const falas = log ? [...log.children].filter(vis) : [];
  const separadores = falas.map((f) => { const c = getComputedStyle(f); return [c.borderTopWidth !== "0px" && c.borderTopStyle !== "none" ? "cima" : "", c.borderBottomWidth !== "0px" && c.borderBottomStyle !== "none" ? "baixo" : "", f.tagName === "HR" ? "hr" : ""].filter(Boolean).join("+"); })
    .map((s, i) => s && (falas[i].className || falas[i].tagName) + ":" + s).filter(Boolean);
  // Botões à vista na coluna da Cena (fora da fileira e do formulário): o que o jogador alcança sem abrir o painel.
  const naCena = [...(coluna ? coluna.querySelectorAll("button, [role=button]") : [])]
    .filter((b) => vis(b) && !b.closest(".jogo-folhas, form, #hud-contexto") && b !== objetivo)
    .map((b) => b.textContent.replace(/\s+/g, " ").trim().slice(0, 40));
  const golpes = r.querySelector("#" + prefixo + "golpes");
  return {
    hudBase: hud && vis(hud) ? Math.round(hud.getBoundingClientRect().bottom) : null,
    folhas: caixa(folhas), folhasMoldura: folhas && moldura(folhas),
    folhasRotulos: folhas ? [...folhas.querySelectorAll("button")].filter(vis).map((b) => b.textContent.trim()) : [],
    folhasCaixas: folhas ? [...folhas.querySelectorAll("button")].filter(vis).filter((b) => { const c = getComputedStyle(b);
      return borda(b) >= 3 && c.borderTopColor !== "rgba(0, 0, 0, 0)" && c.borderTopColor !== "transparent"; }).map((b) => b.textContent.trim()) : [],
    objetivo: caixa(objetivo), objetivoTexto: objetivo && objetivo.textContent.slice(0, 60),
    moldura: caixa(r.querySelector(".log-moldura")), molduraEstilo: moldura(r.querySelector(".log-moldura")), logEstilo: moldura(log),
    primeiroTexto: caixa(primeiro), acao: caixa(acao), golpes: caixa(golpes),
    vazio: primeiro && (vis(objetivo) || vis(folhas)) ? Math.round(primeiro.getBoundingClientRect().top - (vis(objetivo) ? objetivo.getBoundingClientRect().bottom : folhas.getBoundingClientRect().bottom)) : null,
    narracaoVisivel: log && acao ? Math.round(Math.min(acao.getBoundingClientRect().top, innerHeight) - Math.max(log.getBoundingClientRect().top, (vis(folhas) ? folhas.getBoundingClientRect().bottom : 0))) : null,
    separadores, naCena, vaza: document.documentElement.scrollWidth - innerWidth,
  };
}
async function abriuMissao(p, raiz, prefixo) {
  return p.evaluate(([raiz, prefixo]) => {
    const tela = document.querySelector(raiz);
    const tab = document.querySelector("#" + prefixo + "tab-missao");
    const largo = innerWidth >= 960;
    return { folha: tela.dataset.folha || "", selecionada: tab && tab.getAttribute("aria-selected"), largo };
  }, [raiz, prefixo]);
}
async function fechar(p, raiz) {
  await p.evaluate((raiz) => { if (window.rpgFolhaJogo) window.rpgFolhaJogo.fechar(document.querySelector(raiz)); }, raiz);
  await p.waitForTimeout(300);
}

const A = await conta("c378a");
const taro = await heroi(A, "Taro");
const B = await conta("c378b");
const rin = await heroi(B, "Rin");
const sala = await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: taro.id, convidados: [] }, A.token);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: taro.id }, A.token);
const { link } = await api(`/api/grupos/${sala.id}`, null, A.token);
await api("/api/salas/entrar", { token: link }, B.token);
await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: rin.id }, B.token);
const iniciada = await api(`/api/grupos/${sala.id}/iniciar`, {}, A.token);
ok(iniciada.estado === "ativo", `semente: mesa com 2 heróis rolando (${iniciada.estado || iniciada.mensagem})`);

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h, tag] of TELAS) {
  const celular = w < 960;
  // Uma missão nova por tela: a abertura é medida como o jogador a vê.
  const saga = await api("/api/sagas", { personagemId: taro.id }, A.token);
  await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, A.token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, A.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded" });
  await p.waitForFunction(() => typeof window.rpgGrupo === "object" && typeof window.abrirSaga === "function" && document.querySelector("#lobby")?.hidden === false);
  await p.waitForTimeout(1000);

  // ---------------------------------------------------------------- solo: abertura
  await p.evaluate((id) => abrirSaga(id), saga.id);
  await p.waitForFunction(() => !document.querySelector("#jogo").hidden && document.querySelector("#cena-local")?.textContent.trim()
    && document.querySelector("#hud-missao")?.checkVisibility());
  await p.waitForTimeout(1500);
  const abertura = await p.evaluate(medirCena, ["#jogo", ""]);
  await p.screenshot({ path: `${out}/solo-abertura-${tag}.png` });
  medida(`${tag} solo abertura`, abertura);
  if (celular) ok(abertura.folhasMoldura && abertura.folhasMoldura.borda === 0 && abertura.folhasMoldura.sombra === "none" && !abertura.folhasCaixas.length,
    `${tag} R34: a fileira não tem caixa (borda ${abertura.folhasMoldura && abertura.folhasMoldura.borda}, sombra ${abertura.folhasMoldura && abertura.folhasMoldura.sombra}, botões em caixa: ${abertura.folhasCaixas.join(", ") || "nenhum"})`);
  ok(abertura.molduraEstilo.borda === 0 && abertura.molduraEstilo.sombra === "none" && abertura.logEstilo.borda === 0,
    `${tag} R35: narração plana (moldura ${JSON.stringify(abertura.molduraEstilo)}, log ${abertura.logEstilo.borda})`);
  ok(!abertura.separadores.length, `${tag} R35: nenhum separador com borda entre as falas (${abertura.separadores.join(", ") || "nenhum"})`);
  ok(abertura.vaza <= 0, `${tag}: nada vaza para o lado na abertura (${abertura.vaza})`);

  // C-12: o toque no objetivo abre a aba Missão.
  if (abertura.objetivo) {
    // A coluna abre rolada até o fim (a última narração junto do campo); o objetivo é a 1ª linha dela, então o
    // jogador sobe a coluna para tocar nele. Sobe aqui também, e confere que nada o cobre no ponto do toque.
    const alvo = await p.evaluate(() => { const c = document.querySelector("#jogo .coluna-log"); c.scrollTop = 0;
      const o = document.querySelector("#cena-objetivo").getBoundingClientRect(); const e = document.elementFromPoint(o.left + o.width / 2, o.top + o.height / 2);
      return { y: Math.round(o.top), toca: e ? (e.id || e.className || e.tagName) : null, livre: !!e && (e.id === "cena-objetivo" || !!e.closest("#cena-objetivo")) }; });
    medida(`${tag} solo objetivo`, alvo);
    ok(alvo.livre, `${tag} C-12: nada cobre o objetivo com a coluna no alto (${JSON.stringify(alvo)})`);
    // Registro do que acontece com a folha depois do toque (aberta e fechada de novo, ou nunca aberta).
    await p.evaluate(() => { window.__folha378 = []; const t = document.querySelector("#jogo");
      t.__obs378 = new MutationObserver(() => window.__folha378.push((t.dataset.folha || "-") + "@" + Math.round(performance.now())));
      t.__obs378.observe(t, { attributes: true, attributeFilter: ["data-folha"] });
      window.__evento378 = typeof document.querySelector("#jogo").eventosDaTela?.abrirMissao;
      const c = document.querySelector("#jogo .coluna-log");
      ["pointerdown", "pointerup", "click"].forEach((tipo) => document.addEventListener(tipo, (e) => window.__folha378.push(tipo + ":" + (e.target.id || e.target.className || e.target.tagName) + ":" + Math.round(c.scrollTop)), { capture: true, once: true })); });
    await p.click("#cena-objetivo");
    await p.waitForTimeout(500);
    medida(`${tag} solo objetivo depois do toque`, await p.evaluate(() => ({ folha: window.__folha378, evento: window.__evento378,
      ativo: document.activeElement && (document.activeElement.id || document.activeElement.className), dialogo: [...document.querySelectorAll("dialog[open]")].map((d) => d.id || d.className) })));
    const ab = await abriuMissao(p, "#jogo", "");
    await p.screenshot({ path: `${out}/solo-objetivo-${tag}.png` });
    ok(ab.selecionada === "true" && (ab.largo || ab.folha === "aberta"), `${tag} C-12: o toque no objetivo abre a aba Missão no solo (${JSON.stringify(ab)})`);
    await fechar(p, "#jogo");
  } else ok(false, `${tag} C-12: o objetivo não está à vista na abertura do solo`);

  // ---------------------------------------------------------------- solo: escolha consequente aberta
  await p.evaluate(() => { const m = structuredClone(mundoAtual);
    m.escolhaAberta = { id: "c378", pergunta: "Entregar a caixa ao guarda ou guardá-la?", opcoes: [
      { id: "entregar", rotulo: "Entregar a caixa", texto: "Entrego a caixa ao guarda." },
      { id: "guardar", rotulo: "Guardar a caixa", texto: "Guardo a caixa comigo." }] };
    atualizarCena(m, ""); });
  await p.waitForTimeout(500);
  const escolha = await p.evaluate(medirCena, ["#jogo", ""]);
  await p.screenshot({ path: `${out}/solo-escolha-${tag}.png` });
  medida(`${tag} solo escolha`, escolha);
  const naCenaEscolha = await p.evaluate(() => {
    const golpes = document.querySelector("#golpes"); const log = document.querySelector("#jogo .log-moldura");
    const noPainel = [...document.querySelectorAll("#atalhos .atalho")].map((b) => b.textContent.trim());
    const botoes = golpes && golpes.checkVisibility() ? [...golpes.querySelectorAll(".atalho")].filter((b) => b.checkVisibility()) : [];
    return { rotulos: botoes.map((b) => b.textContent.trim()), noPainel, legenda: botoes.some((b) => b.querySelector("small")),
      balanca: botoes.every((b) => b.querySelector(".atalho-balanca")?.checkVisibility()),
      abaixoDaNarracao: botoes.length > 0 && log && botoes[0].getBoundingClientRect().top >= log.getBoundingClientRect().bottom - 1,
      aVista: botoes.every((b) => b.getBoundingClientRect().bottom <= innerHeight + 1 && b.getBoundingClientRect().height >= 43.5) };
  });
  medida(`${tag} solo escolha nos botões`, naCenaEscolha);
  ok(naCenaEscolha.rotulos.join("|") === "⚖︎Entregar a caixa|⚖︎Guardar a caixa" && !naCenaEscolha.noPainel.some((t) => /caixa/.test(t)) && naCenaEscolha.abaixoDaNarracao && naCenaEscolha.aVista,
    `${tag} R24: as saídas da escolha são botões na Cena, logo abaixo da narração, à vista, e saem da folha Missão (${naCenaEscolha.rotulos.join(" | ")})`);
  ok(naCenaEscolha.balanca && !naCenaEscolha.legenda, `${tag} R36: a balança no lugar da legenda "escolha · tem consequência"`);

  // ---------------------------------------------------------------- solo: combate
  await p.evaluate(() => { const m = structuredClone(mundoAtual); m.escolhaAberta = null;
    m.inimigos = [{ nome: "Lobo das Dunas", vida: 7, vidaMax: 12, ca: 12, ativo: true }];
    m.opcoesCombate = [{ id: "atacar", rotulo: "Atacar" }, { id: "tecnica", rotulo: "Técnica", texto: "Uso uma técnica." }, { id: "pocao", rotulo: "Beber poção" }, { id: "fugir", rotulo: "Fugir" }];
    m.turno = { acao: { nome: "Ação", usada: false }, bonus: { nome: "Ação bônus", usada: false }, reacao: { nome: "Reação", usada: false } };
    m.pe = 3; m.peMax = 4;
    atualizarCena(m, ""); });
  await p.waitForTimeout(600);
  const combate = await p.evaluate(medirCena, ["#jogo", ""]);
  await p.screenshot({ path: `${out}/solo-combate-${tag}.png` });
  medida(`${tag} solo combate`, combate);
  ok(combate.golpes && combate.acao && combate.golpes.base <= h + 1, `${tag} R30: os golpes ficam à vista acima do campo (${JSON.stringify(combate.golpes)})`);
  ok(combate.vaza <= 0, `${tag} R30: nada vaza para o lado no combate (${combate.vaza})`);

  // ---------------------------------------------------------------- solo: menu ⋯ (R33) e folha Missão (R36)
  await p.evaluate(() => { const m = structuredClone(mundoAtual); m.inimigos = []; m.opcoesCombate = []; atualizarCena(m, ""); });
  await p.waitForTimeout(400);
  await p.click("#hud-missao .hud-missao-mais");
  await p.waitForTimeout(500);
  const menu = await p.evaluate(() => { const d = document.querySelector("#hud-menu");
    const fechar = d.querySelector(".hud-menu-fechar"); const titulos = [...d.querySelectorAll(".hud-menu-secao-titulo")];
    return { itens: [...d.querySelectorAll(".hud-menu-item")].filter((b) => b.checkVisibility()).map((b) => b.textContent.trim()),
      fechar: fechar && { texto: fechar.textContent.trim(), aria: fechar.getAttribute("aria-label"), x: fechar.classList.contains("fechar-x") },
      caixaAlta: titulos.some((t) => getComputedStyle(t).textTransform === "uppercase"), versalete: titulos.every((t) => getComputedStyle(t).fontVariantCaps === "small-caps"),
      temMapa: Boolean(mapaMissaoAtual) };
  });
  await p.screenshot({ path: `${out}/solo-menu-${tag}.png` });
  medida(`${tag} solo menu`, menu);
  ok(menu.fechar && menu.fechar.x && menu.fechar.aria === "Fechar o menu" && !menu.itens.includes("Fechar"), `${tag} R33: o menu fecha pelo ×, sem o botão "Fechar"`);
  ok(!menu.caixaAlta && menu.versalete, `${tag} R33: rótulo de seção em versalete, sem caixa alta`);
  ok(!menu.temMapa || menu.itens.includes("Mapa"), `${tag} R33: "Mapa" no ⋯ quando a missão tem mapa (${menu.itens.join(" | ")})`);
  await p.evaluate(() => window.rpgHudMissao.fecharMenu());
  await p.waitForTimeout(300);
  if (celular) {
    await p.click('#jogo .jogo-folhas [data-folha-aba="tab-missao"]');
    await p.waitForTimeout(800);
    const folhaMissao = await p.evaluate(() => { const painel = document.querySelector("#painel-missao"); const q = document.querySelector("#missao-mapa .mp-quadro, #missao-mapa");
      const pr = painel.getBoundingClientRect(); const qr = q && q.checkVisibility() ? q.getBoundingClientRect() : null;
      return { painel: Math.round(pr.width), mapa: qr && Math.round(qr.width), legendas: [...painel.querySelectorAll(".atalho small")].map((x) => x.textContent) }; });
    await p.screenshot({ path: `${out}/solo-folha-missao-${tag}.png` });
    medida(`${tag} solo folha Missão`, folhaMissao);
    ok(!folhaMissao.mapa || folhaMissao.mapa >= folhaMissao.painel - 2, `${tag} R36: a miniatura do mapa ocupa a largura da folha (${folhaMissao.mapa} de ${folhaMissao.painel})`);
    await fechar(p, "#jogo");
  }

  // ---------------------------------------------------------------- solo: mapa em tela cheia
  const temMapa = await p.evaluate(() => Boolean(mapaMissaoAtual));
  if (temMapa) {
    await p.evaluate(() => abrirMapaMissao());
    await p.waitForTimeout(900);
    const mapa = await p.evaluate(() => { const d = [...document.querySelectorAll("dialog[open], .mapa-tela-cheia, [data-mapa-tela-cheia]")].find((e) => e.checkVisibility());
      if (!d) return null; const b = d.getBoundingClientRect(); const fechar = d.querySelector("button[aria-label*=echar], .fechar-x, [data-fechar]");
      return { classe: d.className, x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height), fechar: Boolean(fechar && fechar.checkVisibility()), vw: innerWidth, vh: innerHeight }; });
    await p.screenshot({ path: `${out}/solo-mapa-${tag}.png` });
    medida(`${tag} solo mapa`, mapa);
    ok(mapa && mapa.w >= mapa.vw - 1 && mapa.h >= mapa.vh - 1 && mapa.fechar, `${tag} R33: o mapa abre em tela cheia, com fechar (${JSON.stringify(mapa)})`);
    await p.keyboard.press("Escape");
    await p.waitForTimeout(400);
  } else medida(`${tag} solo mapa`, "a missão não tem mapa");

  // ---------------------------------------------------------------- mesa
  await p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id);
  await p.waitForFunction(() => !document.querySelector("#grupo-mesa").hidden && document.querySelector("#grupo-partida .mesa")
    && !document.querySelector("#grupo-partida").hidden && document.querySelector("#grupo-cena-local")?.textContent.trim());
  await p.waitForTimeout(2000);
  const mesa = await p.evaluate(medirCena, ["#grupo-partida", "grupo-"]);
  await p.screenshot({ path: `${out}/mesa-abertura-${tag}.png` });
  medida(`${tag} mesa abertura`, mesa);
  if (celular) ok(mesa.folhasMoldura && mesa.folhasMoldura.borda === 0 && mesa.folhasMoldura.sombra === "none" && !mesa.folhasCaixas.length, `${tag} R34: a fileira da mesa não tem caixa (${mesa.folhasCaixas.join(", ") || "nenhum botão em caixa"})`);
  ok(mesa.molduraEstilo.borda === 0 && mesa.molduraEstilo.sombra === "none" && mesa.logEstilo.borda === 0, `${tag} R35: narração plana na mesa`);
  ok(!mesa.separadores.length, `${tag} R35: nenhum separador com borda entre as falas da mesa (${mesa.separadores.join(", ") || "nenhum"})`);
  if (mesa.objetivo) {
    await p.click("#grupo-cena-objetivo");
    await p.waitForTimeout(500);
    const ab = await abriuMissao(p, "#grupo-partida", "grupo-");
    ok(ab.selecionada === "true" && (ab.largo || ab.folha === "aberta"), `${tag} C-12: o toque no objetivo abre a aba Missão na mesa (${JSON.stringify(ab)})`);
    await fechar(p, "#grupo-partida");
  }
  ok(!erros.length, `${tag}: sem erro de JS${erros.length ? " (" + erros.join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
