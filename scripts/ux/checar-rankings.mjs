// Painel de Rankings (Fase 1): a aba Rankings em 360×640, 412×892 e 1280×800, claro e escuro. Falha se:
//   - algo vazar para o lado, ou um rótulo das 5 abas do lobby ficar cortado;
//   - faltar a escada das ligas (7 degraus, do Trono ao Recruta), Minha posição, as abas ou os 4 recortes;
//   - (cartão 386) a escada voltar a ser carrossel, um degrau ficar abaixo da altura de toque ou ganhar caixa
//     (borda, sombra) dentro do painel, ou as abas e os recortes quebrarem em mais de uma linha;
//   - houver <select> ou <table> no painel, ou palavra da divisão antiga (Bronze, gemas);
//   - a minha linha, fora da tela, não ficar presa no pé da lista (e não sumir quando aparece);
//   - o perfil público ou Minha vitrine não abrirem, ou a prévia da vitrine não mudar ao tocar num banner;
//   - Minha vitrine, rolada até o fim e fechada, não reabrir no topo;
//   - a casa do Recruta e da Guilda ser aqui (decisão do Erick, 21/12 22:04): Minha posição com o progresso
//     da liga (Fragmentos x/y), o bloco da Guilda com a situação do herói e o "Pedir reavaliação" funcionando
//     de ponta a ponta quando a Balança libera (e ausente quando não libera).
// Servidor local, modo falso, banco temporário e a liga ligada:
//   DATABASE_PATH=/tmp/rpg-rk.sqlite RPG_LLM_FAKE=1 PORT=8765 RPG_LIGA_INICIO=2026-12-01 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-rankings.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-rankings";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const innerWidthDe = (w) => w;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
const ATRIBUTOS = Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6]));
const sufixo = Date.now().toString(36).slice(-5);
// 14 contas com herói: a minha (a última) fica no fim do ranking de Nível, fora da tela no celular.
let meu = "";
for (let i = 0; i < 14; i++) {
  const { token } = await api("/api/cadastro", { usuario: "rk" + i + sufixo, senha: "senha-de-teste-123", termo: true });
  await api("/api/personagens", { nome: "Herói " + i, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "anda", atributos: ATRIBUTOS }, token);
  meu = token;
}
ok(Boolean(meu), "semente: 14 contas com herói");

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1280, 800]]) for (const tema of ["light", "dark"]) {
  const tag = `${w}x${h}-${tema}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, colorScheme: tema, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, meu);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelector("#tela-tab-rankings").click());
  await p.waitForSelector("#tela-rankings .rk-lista-corpo"); await p.waitForTimeout(500);

  const m = await p.evaluate(() => {
    const painel = document.querySelector("#tela-rankings");
    return {
      largura: document.documentElement.scrollWidth, janela: innerWidth,
      // Cartão 169: no celular todas as abas mostram o nome (antes, só a ativa); nenhum rótulo some nem sai cortado.
      cortados: [...document.querySelectorAll(".lobby-aba-rotulo")].filter((r) => r.clientWidth > 2 && r.scrollWidth > r.clientWidth + 1).map((r) => r.textContent),
      // Rótulo inteiro pode passar da coluna, mas nunca encostar no do vizinho.
      rotulosSobrepostos: [...document.querySelectorAll("#lobby .lobby-abas [role=tab] .lobby-aba-rotulo")].map((r) => r.getBoundingClientRect()).filter((b, i, l) => i && b.width > 2 && l[i - 1].width > 2 && b.left < l[i - 1].right).length,
      rotulosVisiveis: [...document.querySelectorAll("#lobby .lobby-abas [role=tab] .lobby-aba-rotulo")].every((r) => r.getBoundingClientRect().width > 2),
      iconeAba: Math.round(document.querySelector("#lobby .lobby-abas .lobby-aba-icone").getBoundingClientRect().height),
      abasLobby: document.querySelectorAll("#lobby .lobby-abas [role=tab]").length,
      // A aba Torre (Torre Infinita, PR-A da frente do cartão 215) é a 7ª do lobby quando está no ar.
      abasLobbyEsperadas: document.getElementById("tela-tab-torre") ? 7 : 6,
      ligas: painel.querySelectorAll(".rk-escada .rk-degrau .rk-liga-carta").length,
      // Cartão 386 (R58/R60): escada do Trono ao Recruta, degraus planos e com altura de toque, sem carrossel.
      ordem: [...painel.querySelectorAll(".rk-escada .rk-liga-carta")].map((c) => c.dataset.liga).join(","),
      carrossel: !!painel.querySelector(".rk-ligas .carrossel"),
      degrauBaixo: [...painel.querySelectorAll(".rk-escada .rk-liga-carta")].map((c) => Math.round(c.getBoundingClientRect().height)).filter((h) => h < 44),
      degrauEmCaixa: [...painel.querySelectorAll(".rk-escada .rk-liga-carta")].filter((c) => { const e = getComputedStyle(c);
        return e.boxShadow !== "none" || parseFloat(e.borderTopWidth) > 0 || parseFloat(e.borderRightWidth) > 0; }).length,
      // R59: abas e recortes numa linha só (o mesmo topo), e a escolhida inteira à vista dentro da faixa.
      linhasAbas: new Set([...painel.querySelectorAll(".rk-abas [role=tab]")].map((t) => Math.round(t.getBoundingClientRect().top))).size,
      linhasRecortes: new Set([...painel.querySelectorAll(".rk-recortes .rk-pilula")].map((t) => Math.round(t.getBoundingClientRect().top))).size,
      abaAtivaVisivel: (() => { const f = painel.querySelector(".rk-abas"), a = f && f.querySelector('[aria-selected="true"]');
        if (!a) return false; const fr = f.getBoundingClientRect(), ar = a.getBoundingClientRect(); return ar.left >= fr.left - 1 && ar.right <= fr.right + 1; })(),
      minha: !!painel.querySelector(".rk-minha"),
      abas: painel.querySelectorAll(".rk-abas [role=tab]").length,
      recortes: painel.querySelectorAll(".rk-recortes .rk-pilula").length,
      proibido: !!painel.querySelector("select, table") || /Bronze|gemas?\b/i.test(painel.textContent),
      emblemas: [...painel.querySelectorAll(".rk-liga-cabeca img.rk-emblema")].filter((i) => i.complete && i.naturalWidth > 0).length,
      assentos: painel.querySelectorAll(".rk-liga-trono .rk-assento").length,
      seloVoce: painel.querySelectorAll(".rk-liga-carta[data-atual] .rk-fita-voce").length,
      jogar: !!painel.querySelector(".rk-minha .rk-jogar"), pipsNaMinha: !!painel.querySelector(".rk-minha .rk-pips"),
      minhaSub: painel.querySelector(".rk-minha-sub")?.textContent || "",
      guilda: painel.querySelector(".rk-guilda .rk-guilda-rank")?.textContent || "",
      guildaBotao: !!painel.querySelector(".rk-guilda .rk-guilda-reavaliar"),
      vazioLiga: painel.querySelector(".rk-lista-corpo .rk-vazio") ? !!painel.querySelector(".rk-vazio .rk-vazio-emblema") &&
        /Seja o primeiro da liga/.test(painel.querySelector(".rk-vazio").textContent) && !!painel.querySelector(".rk-vazio .rk-jogar") : null,
    };
  });
  ok(m.largura <= m.janela + 1, `${tag}: nada vaza para o lado (${m.largura} ≤ ${m.janela})`);
  ok(m.abasLobby === m.abasLobbyEsperadas && !m.cortados.length, `${tag}: ${m.abasLobby} abas no lobby, rótulos inteiros${m.cortados.length ? " (cortados: " + m.cortados.join(", ") + ")" : ""}`);
  ok(!m.rotulosSobrepostos, `${tag}: nenhum rótulo das abas encosta no vizinho (${m.rotulosSobrepostos})`);
  if (w < 768) ok(m.rotulosVisiveis && m.iconeAba >= 30, `${tag}: barra de baixo com ícones maiores (${m.iconeAba} px) e o nome de todas as abas`);
  ok(m.ligas === 7 && m.minha, `${tag}: escada com as 7 ligas e Minha posição`);
  ok(m.ordem === "trono,lendas,mestre,veterano,guardiao,andarilho,recruta" && !m.carrossel, `${tag}: escada do Trono ao Recruta, sem carrossel (${m.ordem})`);
  ok(!m.degrauBaixo.length && !m.degrauEmCaixa, `${tag}: degraus planos e com altura de toque (baixos: ${m.degrauBaixo.join(", ") || "nenhum"}; em caixa: ${m.degrauEmCaixa})`);
  ok(m.linhasAbas === 1 && m.linhasRecortes === 1 && m.abaAtivaVisivel, `${tag}: abas e recortes numa linha só, a aba escolhida à vista (${m.linhasAbas}, ${m.linhasRecortes})`);
  ok(m.emblemas === 7, `${tag}: os 7 emblemas das ligas carregados (${m.emblemas})`);
  ok(m.assentos === 10, `${tag}: o Trono mostra as 10 cadeiras (${m.assentos})`);
  ok(m.seloVoce <= 1, `${tag}: no máximo uma liga marcada como a sua`);
  ok(m.jogar && !m.pipsNaMinha, `${tag}: Minha posição com "Jogar ranqueada" e sem repetir os pips da escada`);
  // Decisão do Erick (21/12, 22:04): o Recruta e a Guilda moram aqui — Minha posição mostra o progresso da
  // liga (posição · Fragmentos x/y) e o bloco da Guilda mostra a situação do herói, sem botão fora de hora.
  ok(/Recruta da Guilda III · 0\/\d+ Fragmentos/.test(m.minhaSub), `${tag}: Minha posição com o progresso da liga ("${m.minhaSub}")`);
  ok(m.guilda === "Sem rank · a Prova da Guilda abre os contratos" && !m.guildaBotao,
    `${tag}: bloco da Guilda com o herói sem rank e sem "Pedir reavaliação" (veio: "${m.guilda}")`);
  if (m.vazioLiga !== null) ok(m.vazioLiga, `${tag}: liga vazia com emblema apagado, "Seja o primeiro da liga" e "Jogar agora"`);
  ok(m.abas === 7 && m.recortes === 4, `${tag}: 7 abas de ranking (a 7ª é a Torre) e 4 recortes`);
  ok(!m.proibido, `${tag}: sem select, tabela nem divisão antiga`);
  await p.screenshot({ path: `${out}/painel-${tag}.png` });

  const paleta = await p.locator("#tela-rankings").evaluate((painel) => {
    const estilo = getComputedStyle(painel);
    const cores = ["--papel-fundo", "--papel", "--tinta", "--tinta-suave", "--ouro", "--rk-ouro-escuro", "--filete"];
    return cores.map((nome) => estilo.getPropertyValue(nome).trim().toLowerCase()).join(" ");
  });
  ok(paleta === "#1b140d #241b12 #ecdfc4 #d4bb98 #cfa94a #a8822a #7d6247", tag + ": paleta oficial " + paleta);
  await p.locator('.rk-recortes [aria-haspopup="dialog"]').first().click();
  const folha = p.locator("dialog.rk-folha[open]");
  await folha.waitFor();
  const medidas = await folha.evaluate((d) => {
    const estilo = getComputedStyle(d);
    const botoes = [...d.querySelectorAll(".rk-pilula")];
    return {
      cabe: d.scrollWidth <= d.clientWidth + 1 && d.getBoundingClientRect().bottom <= innerHeight + 1,
      raio: estilo.borderTopLeftRadius, lado: estilo.paddingLeft,
      titulo: getComputedStyle(d.querySelector("h2")).fontSize,
      botoes: botoes.length > 0 && botoes.every((b) => b.offsetHeight >= 44 && getComputedStyle(b).borderRadius === "8px"),
    };
  });
  ok(medidas.cabe && (w > 640 || (medidas.raio === "8px" && medidas.lado === "16px" &&
    medidas.titulo === "20px" && medidas.botoes)), tag + ": folha de recortes " + JSON.stringify(medidas));
  await p.screenshot({ path: `${out}/folha-${tag}.png` });
  await folha.locator(".fechar-x").click();

  // Nível: a minha linha é a última; fora da tela, fica presa no pé.
  await p.evaluate(() => document.querySelector("#rk-aba-nivel").click()); await p.waitForTimeout(700);
  await p.evaluate(() => document.querySelector(".rk-lista-cabeca").scrollIntoView()); await p.waitForTimeout(500);
  const presa = await p.evaluate(() => {
    const a = document.querySelector(".rk-ancora");
    const minha = document.querySelector(".rk-lista:not(.rk-lista-ancora) .rk-linha-voce");
    const r = minha ? minha.getBoundingClientRect() : null;
    const foraDaTela = r ? r.top > innerHeight : false;
    return { foraDaTela, ancora: !!a && !a.hidden && a.checkVisibility() && a.getBoundingClientRect().bottom <= innerHeight };
  });
  if (presa.foraDaTela) ok(presa.ancora, `${tag}: minha linha fora da tela fica presa no pé`);
  const lista = await p.evaluate(() => {
    const lugar = (l) => document.querySelector(`.rk-podio-lugar[data-lugar="${l}"] .rk-avatar`)?.getBoundingClientRect().top ?? 0;
    const pod = document.querySelector(".rk-podio")?.getBoundingClientRect();
    const a = document.querySelector(".rk-ancora");
    const ar = a && !a.hidden ? a.getBoundingClientRect() : null;
    return { lugares: document.querySelectorAll(".rk-podio-lugar").length, ouroMaisAlto: lugar("ouro") < lugar("prata") && lugar("ouro") < lugar("bronze"),
      tracinho: [...document.querySelectorAll(".rk-var")].some((v) => v.textContent.trim() === "–"),
      chipsQuebrados: [...document.querySelectorAll(".rk-lista .rk-chip, .rk-lista .rk-valor-num")].filter((c) => c.getBoundingClientRect().height > 30).length,
      ancoraNoPodio: !!(ar && pod && ar.top < pod.bottom && ar.bottom > pod.top) };
  });
  ok(lista.lugares === 3 && lista.ouroMaisAlto, `${tag}: pódio com 3 lugares e o 1º mais alto`);
  ok(!lista.tracinho && !lista.chipsQuebrados, `${tag}: sem "–" na variação e chip/valor numa linha só`);
  ok(!lista.ancoraNoPodio, `${tag}: a sua linha presa não cobre o pódio`);
  await p.screenshot({ path: `${out}/lista-${tag}.png` });
  await p.evaluate(() => document.querySelector(".rk-lista:not(.rk-lista-ancora) .rk-linha-voce").scrollIntoView({ block: "center" }));
  await p.waitForTimeout(500);
  ok(await p.evaluate(() => document.querySelector(".rk-ancora").hidden), `${tag}: com a minha linha à vista, a âncora some`);

  // Perfil público de outra pessoa e o meu, com "Minha vitrine".
  await p.evaluate(() => document.querySelector(".rk-lista:not(.rk-lista-ancora) .rk-linha:not(.rk-linha-voce) .rk-linha-botao").click());
  await p.waitForSelector("dialog.rk-perfil[open]"); await p.waitForTimeout(400);
  const perfil = await p.evaluate(() => {
    const d = document.querySelector("dialog.rk-perfil[open]");
    const caixa = d.getBoundingClientRect();
    const placas = [...d.querySelectorAll(".rk-placa")].map((x) => Math.round(x.getBoundingClientRect().top));
    const av = d.querySelector(".rk-perfil-topo .rk-avatar")?.getBoundingClientRect();
    return { amizade: d.querySelector(".rk-amizade button")?.textContent || "", placas: d.querySelectorAll(".rk-placa").length,
      colunas: placas.filter((t) => t === placas[0]).length, avatar: av ? Math.round(av.width) : 0,
      cabe: caixa.left >= -1 && caixa.right <= innerWidth + 1, ficha: /Força|Agilidade|Vigor|Mochila/.test(d.textContent) };
  });
  ok(perfil.amizade === "Adicionar aos amigos" && perfil.placas === 5 && perfil.cabe && !perfil.ficha,
    `${tag}: perfil público com "Adicionar aos amigos", 5 placas e sem a ficha`);
  ok(perfil.avatar >= 70 && perfil.colunas === (innerWidthDe(w) < 480 ? 3 : 5), `${tag}: avatar de 72 px e "Nos outros rankings" em ${perfil.colunas} colunas`);
  await p.screenshot({ path: `${out}/perfil-${tag}.png` });
  await p.evaluate(() => window.rpgFolha.fechar());
  await p.evaluate(() => window.rpgRankings.abrirVitrine());
  await p.waitForSelector("dialog.rk-vitrine[open] .rk-vitrine-previa"); await p.waitForTimeout(400);
  const vitrine = await p.evaluate(() => {
    const d = document.querySelector("dialog.rk-vitrine[open]");
    const bloqueadas = [...d.querySelectorAll(".rk-opcao-bloqueada")];
    return { blocos: d.querySelectorAll(".rk-vitrine-bloco").length, bloqueadas: bloqueadas.length,
      comCondicao: bloqueadas.every((o) => o.querySelector(".rk-opcao-selo")?.textContent.trim().length > 2 && o.title.length > 3),
      foto: d.querySelector(".rk-vitrine-bloco")?.textContent.includes("Foto de perfil") && d.querySelector(".rk-vitrine-bloco").open,
      galeria: d.querySelectorAll(".rk-foto-opcao").length,
      semPreco: !/Diamante|Runa|R\$/.test(d.textContent) };
  });
  ok(vitrine.blocos === 8 && vitrine.bloqueadas > 0 && vitrine.comCondicao && vitrine.semPreco,
    `${tag}: Minha vitrine com a foto e 7 encaixes; bloqueados com selo curto e sem preço`);
  ok(vitrine.foto && vitrine.galeria >= 10, `${tag}: "Foto de perfil" é a primeira seção, aberta, com a galeria do jogo (${vitrine.galeria})`);
  await p.screenshot({ path: `${out}/vitrine-${tag}.png` });
  // Rolada até o fim, fechada no × e reaberta, a folha começa no topo (o <dialog> é o mesmo de uma abertura para a outra).
  const noFim = await p.evaluate(() => { const d = document.querySelector("dialog.rk-vitrine[open]"); d.scrollTop = d.scrollHeight; return Math.round(d.scrollTop); });
  await p.click("dialog.rk-vitrine[open] .fechar-x"); await p.waitForFunction(() => !document.querySelector("dialog[open]"));
  await p.evaluate(() => window.rpgRankings.abrirVitrine());
  await p.waitForSelector("dialog.rk-vitrine[open] .rk-vitrine-previa"); await p.waitForTimeout(400);
  const reaberta = await p.evaluate(() => Math.round(document.querySelector("dialog.rk-vitrine[open]").scrollTop));
  ok(noFim > 0 && reaberta === 0, `${tag}: Minha vitrine reabre no topo (rolou até ${noFim}, reabriu em ${reaberta})`);
  const toques = await p.evaluate(() => {
    const d = document.querySelector("dialog.rk-vitrine[open]");
    const trava = d.querySelector(".rk-opcao-bloqueada");
    trava.click();
    const detalhe = !trava.querySelector(".rk-opcao-detalhe").hidden && trava.querySelector(".rk-opcao-detalhe").textContent.length > 3;
    d.querySelector(".rk-vitrine-previa .rk-banner").click();
    const banner = [...d.querySelectorAll("details.rk-vitrine-bloco")].find((x) => /Banner/.test(x.querySelector("summary").textContent));
    return { detalhe, banner: !!banner && banner.open };
  });
  ok(toques.detalhe && toques.banner, `${tag}: tocar na peça bloqueada mostra a condição; tocar no banner da prévia abre a seção Banner`);
  // Envia uma foto: recorta no círculo e o servidor guarda; a prévia passa a mostrar a imagem enviada.
  const PNG_8X8 = "iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAIAAABLbSncAAAAEUlEQVR4nGM4UaGBFTEMLQkAUtVaAV8W4QQAAAAASUVORK5CYII=";
  await p.setInputFiles("dialog.rk-vitrine[open] .rk-foto-enviar input", { name: "eu.png", mimeType: "image/png", buffer: Buffer.from(PNG_8X8, "base64") });
  await p.waitForSelector("dialog.rk-vitrine[open] .rk-recorte"); await p.waitForTimeout(200);
  const recorte = await p.evaluate(() => { const r = document.querySelector(".rk-recorte-palco").getBoundingClientRect(); return r.width > 150 && r.right <= innerWidth; });
  await p.evaluate(() => [...document.querySelectorAll(".rk-recorte button")].find((b) => /Usar esta foto/.test(b.textContent)).click());
  await p.waitForSelector("dialog.rk-vitrine[open] .rk-foto-atual image[href*='/api/retratos/']", { timeout: 8000 }).catch(() => null);
  const enviada = await p.evaluate(() => !!document.querySelector("dialog.rk-vitrine[open] .rk-foto-atual image[href*='/api/retratos/']"));
  ok(recorte && enviada, `${tag}: foto enviada pelo recorte em círculo e já na prévia`);
  // Aparência em abas: cada parte cabe sem virar lista comprida, o painel fica centrado no celular e
  // "Estilo dos Rankings" troca entre o ouro e café e o pergaminho clássico.
  await p.keyboard.press("Escape"); await p.evaluate(() => document.querySelectorAll("dialog[open]").forEach((d) => d.close()));
  await p.evaluate(() => { document.querySelector("#menu-conta").open = true; document.querySelector("#menu-aparencia").click(); }); await p.waitForTimeout(300);
  const ap = {};
  for (const aba of ["visual", "dados", "voz"]) {
    await p.click(`#aparencia-aba-${aba}`); await p.waitForTimeout(150);
    ap[aba] = await p.evaluate(() => { const r = document.querySelector(".aparencia-painel").getBoundingClientRect();
      return { h: Math.round(r.height), esq: Math.round(r.left), dir: Math.round(innerWidth - r.right), vazou: document.documentElement.scrollWidth > innerWidth,
        visiveis: [...document.querySelectorAll(".aparencia-secao")].filter((s) => !s.hidden).length }; });
  }
  const tetos = { visual: 420, dados: 360, voz: 680 };
  ok(Object.entries(ap).every(([k, v]) => v.h <= tetos[k] && v.visiveis === 1 && !v.vazou), `${tag}: Aparência em 3 abas, uma parte por vez (${Object.entries(ap).map(([k, v]) => k + " " + v.h).join(", ")} px)`);
  if (w < 768) ok(Math.abs(ap.visual.esq - ap.visual.dir) <= 2, `${tag}: painel da Aparência centrado (${ap.visual.esq} e ${ap.visual.dir} px)`);
  await p.click("#aparencia-aba-visual");
  const fundoDe = () => getComputedStyle(document.querySelector("#tela-rankings")).backgroundImage;
  await p.click('#rk-paleta + .chips-escolha [data-valor="classica"]'); await p.waitForTimeout(100);
  const classico = await p.evaluate(fundoDe);
  await p.click('#rk-paleta + .chips-escolha [data-valor="liga"]'); await p.waitForTimeout(100);
  const liga = await p.evaluate(fundoDe);
  ok(classico === "none" && liga.includes("gradient"), `${tag}: "Estilo dos Rankings" troca entre clássico e ouro e café`);
  await p.evaluate(() => { document.querySelector("details.aparencia").open = false; });
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
// A Guilda com a reavaliação liberada: o botão mora em Rankings e funciona de ponta a ponta — sobe o rank
// do herói e some (a Balança não libera duas seguidas). A ficha pronta entra direto no banco do servidor
// local, como o Farol concluído do checar-aventuras; daí em diante quem decide é o servidor.
{
  const fim = await api("/api/cadastro", { usuario: "rkfim" + sufixo, senha: "senha-de-teste-123", termo: true });
  const heroiFim = await api("/api/personagens", { nome: "Herói Fim", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "anda", atributos: ATRIBUTOS }, fim.token);
  ok(Boolean(fim.token && heroiFim.id), "guilda: conta e herói da reavaliação");
  execFileSync("python3", ["-c", `import json, os, sqlite3, sys
if not os.path.exists(sys.argv[1]): sys.exit("banco do servidor não encontrado: " + sys.argv[1])
c = sqlite3.connect(sys.argv[1], timeout=20)
ficha = json.loads(c.execute("SELECT sheet_json FROM characters WHERE id = ?", (sys.argv[2],)).fetchone()[0])
ficha["nivel"] = 3
ficha["guilda"] = {"rank": "E", "ultimaAvaliacao": 1, "historico": [], "feitos": [{"tipo": "missao", "id": "m" + str(i), "rank": "E", "em": 1} for i in range(3)]}
c.execute("UPDATE characters SET sheet_json = ? WHERE id = ?", (json.dumps(ficha, ensure_ascii=False), sys.argv[2]))
c.commit()`, process.env.DATABASE_PATH || "/tmp/rpg-rk.sqlite", heroiFim.id], { stdio: "inherit" });
  const ctx = await b.newContext({ viewport: { width: 412, height: 892 }, reducedMotion: "reduce", isMobile: true, hasTouch: true });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, fim.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  await p.evaluate(() => document.querySelector("#tela-tab-rankings").click());
  await p.waitForSelector(".rk-guilda .rk-guilda-reavaliar", { timeout: 8000 }).catch(() => {});
  const antes = await p.evaluate(() => document.querySelector(".rk-guilda .rk-guilda-rank")?.textContent || "");
  ok(antes === "Rank E da Guilda do Arremate", `guilda: o bloco mostra o rank E do herói (veio: "${antes}")`);
  await p.click(".rk-guilda .rk-guilda-reavaliar");
  await p.waitForFunction(() => (document.querySelector(".rk-guilda .rk-guilda-rank")?.textContent || "").includes("Rank D"), null, { timeout: 8000 }).catch(() => {});
  const depois = await p.evaluate(() => ({ rank: document.querySelector(".rk-guilda .rk-guilda-rank")?.textContent || "",
    botao: !!document.querySelector(".rk-guilda .rk-guilda-reavaliar") }));
  ok(depois.rank === "Rank D da Guilda do Arremate" && !depois.botao,
    `guilda: "Pedir reavaliação" em Rankings subiu o herói para D e o botão saiu (veio: "${depois.rank}")`);
  ok(!erros.length, `guilda: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await p.screenshot({ path: `${out}/guilda-reavaliacao.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s).` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
