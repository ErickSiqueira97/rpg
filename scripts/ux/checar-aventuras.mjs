// Aventuras por rank (20/12): o painel no CI. Em 360×640, 412×892 e 1366×768 confere:
//   - as quatro visões e, logo abaixo, os 6 ranks (E a S), inteiros na primeira tela sem rolar;
//   - cada rank abre UMA lista com tudo o que o servidor tem naquele rank, sem seção por tipo, sem rótulo de tipo no cartão
//     e sem repetir conteúdo, nas quatro visões; o Livro dos Achados abre em cada rank, no rank certo;
//   - o rank trancado pelo servidor (campo "ranks" de /api/aventuras, simulado aqui) aparece com cadeado e não abre; o E
//     abre sempre; sem o campo, nenhum cadeado;
//   - o detalhe abre embaixo do cartão, na ordem objetivo, mapa, objetivos e botão, sem dificuldade; a campanha mostra o
//     mapa de cada noite;
//   - a busca por nome acha em qualquer rank;
//   - o portão do jogador novo (20/12), com a resposta real do servidor: antes da primeira missão, só o Farol abre e a Prova
//     não aparece; depois dela, a Prova vem primeiro no rank E e é a única aberta;
//   - "Iniciar" cria a aventura (a Prova, com o herói que já concluiu o Farol); "Abrir mesa" leva ao saguão de 8 assentos, quem entrou com o código joga a rodada e a
//     mesa aparece em Em andamento;
//   - nenhuma caixa dentro de caixa no painel (regra 10): nenhum elemento com borda nos quatro lados dentro de outro
//     com borda nos quatro lados, fora o miolo do cartão (componente comum) e os controles (botão, campo, seletor), que
//     são folhas e não contêineres;
//   - a arte enche a capa do cartão em todos os ranks, sem faixa vazia (a Cripta de Khorval, 936×410, é o caso de prova);
//   - os botões dos cartões e "Entrar na sala" têm cor da paleta (nunca cinza) e contraste de leitura, no claro e no escuro;
//   - "Abandonar" no cartão em andamento pergunta antes, descarta a corrida e devolve a aventura para Para jogar;
//   - com a rede lenta, a abertura (a frio, a quente e na volta da partida) mostra a espera e depois a lista final: nenhum
//     cartão ou contagem provisória, e nunca a gravura antiga no lugar da pintura;
//   - Histórico com concluídas no mesmo desenho de Em andamento, e o Livro dos Achados (aberto do rank) rolando até o
//     último item;
//   - nada vaza para o lado e não há erro de JavaScript. Guarda as capturas na pasta pedida.
// Servidor local, modo falso (nenhum turno de IA real) e banco temporário:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   node scripts/ux/checar-aventuras.mjs [pasta-de-capturas]
// Com o banco em outro lugar, passe o mesmo DATABASE_PATH aqui: o Farol concluído é gravado direto nele.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/aventuras";
fs.mkdirSync(out, { recursive: true });

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const contarSagas = async (t) => { const l = await api("/api/sagas", null, t); return Array.isArray(l) ? l.length : (l.sagas || []).length; };

const usuario = "aventuras" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
const segundo = await api("/api/cadastro", { usuario: usuario + "b", senha: "senha-de-teste-123", termo: true });
const amigo = { token: segundo.token, ficha: (await api("/api/personagens", { nome: "Rin", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "segue o Taro",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, segundo.token)).id };
ok(Boolean(token && ficha.id && saga.id), "semente: conta, herói e uma aventura começada");

// Um terceiro herói, que já concluiu o Farol: o narrador falso não fecha missão, então a conclusão (o contador que o motor
// grava, app/guilda.descobriu_guilda) entra direto no banco do servidor local. Daí em diante quem decide é o servidor.
const terceiro = await api("/api/cadastro", { usuario: usuario + "c", senha: "senha-de-teste-123", termo: true });
const veterano = { token: terceiro.token, ficha: (await api("/api/personagens", { nome: "Lia", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "já viu o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, terceiro.token)).id };
execFileSync("python3", ["-c", `import json, os, sqlite3, sys
if not os.path.exists(sys.argv[1]): sys.exit("banco do servidor não encontrado: " + sys.argv[1])
c = sqlite3.connect(sys.argv[1], timeout=20)
ficha = json.loads(c.execute("SELECT sheet_json FROM characters WHERE id = ?", (sys.argv[2],)).fetchone()[0])
ficha["conclusoesXp"] = {"farol-de-vespera": 1}
c.execute("UPDATE characters SET sheet_json = ? WHERE id = ?", (json.dumps(ficha, ensure_ascii=False), sys.argv[2]))
c.commit()`, process.env.DATABASE_PATH || "/tmp/rpg-ci.sqlite", veterano.ficha], { stdio: "inherit" });

// O que o servidor tem, para comparar com a tela: os ids de cada rank (as rotinas mudam todo dia, então só entram se vierem).
const TIPO = /\b(miss(ão|ões)|contratos?|sagas?|campanhas?|em grupo|rotinas?)\b/i;
const indice = (await api("/api/aventuras", null, token)).itens;
const PROVA = "prova-da-guilda", FAROL = "farol-de-vespera";
const doRank = (r) => indice.filter((x) => x.rank === r && x.tipo !== "rotina").map((x) => x.id);
// A saga de referência é a de menor rank presente (a de entrada pela regra de exibição); o rank dela não é asserção.
const sagaRef = indice.filter((x) => x.tipo === "saga").sort((a, b) => "EDCBAS".indexOf(a.rank) - "EDCBAS".indexOf(b.rank))[0];
ok(Boolean(sagaRef), `semente: o índice tem uma saga de referência${sagaRef ? " (" + sagaRef.id + ", rank " + sagaRef.rank + ")" : ""}`);
const ids = { saga: sagaRef?.id, campanha: indice.find((x) => x.tipo === "campanha").id };
ok(indice.every((x) => "EDCBAS".includes(x.rank)), "semente: o servidor diz o rank de cada aventura");

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);

  const antigas = await p.evaluate(() => ["#tela-tab-saga", "#tela-saga", "#hub-tab-missao", "#hub-painel-missao", "#tela-tab-grupo", "#tela-grupo"].filter((s) => document.querySelector(s)));
  ok(!antigas.length, `${tag}: aba Saga, aba Campanha e aba Missão do herói fora${antigas.length ? " (" + antigas.join(", ") + ")" : ""}`);

  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent) > 0, null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(800);
  const abrirRank = async (r) => { await p.evaluate((x) => document.querySelector(`#aventuras-ranks [data-rank="${x}"]`).click(), r); await p.waitForTimeout(150); };
  const abrirVista = async (v) => { await p.evaluate((x) => document.querySelector("#aventuras-vista-" + x).click(), v); await p.waitForTimeout(250); };
  const lista = () => p.evaluate(() => [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].map((e) => ({ id: e.dataset.conteudo, titulo: e.querySelector(".carta-titulo").textContent,
    rank: e.querySelector(".carta-rank").textContent, antes: e.querySelector(".carta-antes")?.textContent || "", selo: e.querySelector(".carta-status")?.textContent || "", trancada: Boolean(e.querySelector(".carta-cadeado")) })));

  // O topo: as visões e os 6 ranks, inteiros, sem rolar e sem nada por cima (a barra de baixo incluída).
  const topo = await p.evaluate(() => { const vistas = document.querySelector("#aventuras-vistas").getBoundingClientRect();
    const ranks = [...document.querySelectorAll("#aventuras-ranks > button")].map((e) => { const r = e.getBoundingClientRect();
      const livre = [[r.x + 6, r.y + 6], [r.x + r.width / 2, r.bottom - 6]].every(([x, y]) => { const t = document.elementFromPoint(x, y); return t === e || e.contains(t); });
      return { letra: e.querySelector(".rank-letra").textContent, livre, y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), fim: Math.round(r.bottom), x: Math.round(r.x) }; });
    return { rolou: scrollY, vistas: [...document.querySelectorAll("#aventuras-vistas > [role=tab]")].map((t) => t.firstChild.textContent.trim()), fimVistas: vistas.bottom, ranks,
      srd: document.querySelector("footer .credito-srd-dobra").checkVisibility(), avisos: [...document.querySelectorAll("#tela-aventuras .aviso-prova")].filter((e) => e.checkVisibility()).length }; });
  ok(topo.vistas.join() === "Para jogar,Em andamento,Histórico,Todas", `${tag}: as quatro visões (${topo.vistas.join(", ")})`);
  ok(topo.rolou === 0 && topo.ranks.map((r) => r.letra).join("") === "EDCBAS" && topo.ranks.every((r) => r.livre && r.y >= topo.fimVistas && r.fim <= h),
    `${tag}: os 6 ranks inteiros na primeira tela, sem rolar (terminam em ${Math.max(...topo.ranks.map((r) => r.fim))} de ${h})`);
  const larguras = topo.ranks.map((r) => r.w), colunas = new Set(topo.ranks.map((r) => r.x)).size;
  ok(Math.max(...larguras) - Math.min(...larguras) <= 1 && 6 % colunas === 0 && Math.min(...topo.ranks.map((r) => r.h)) >= 88, `${tag}: ranks grandes e iguais, em linhas cheias (${colunas} por linha, ${larguras[0]}×${topo.ranks[0].h})`);
  ok(topo.avisos <= 1 && !topo.srd, `${tag}: no máximo um aviso da Prova e sem "Licença SRD" na tela de jogar`);
  ok(!(await p.evaluate(() => document.querySelector("#aventuras-ranks [data-bloqueado], #aventuras-ranks [aria-disabled]"))), `${tag}: sem o campo do servidor, nenhum rank com cadeado`);
  await p.screenshot({ path: `${out}/ranks-${tag}.png` });

  // Cada rank: uma lista só, com tudo o que o servidor tem naquele rank, sem repetir. Para jogar e Todas.
  for (const vista of ["jogar", "todas"]) {
    await abrirVista(vista);
    const vistos = [];
    for (const r of "EDCBAS") {
      await abrirRank(r);
      const itens = await lista();
      // O Taro ainda não concluiu a primeira missão: a Prova é a única que o servidor não mostra a ele (conferido abaixo).
      const faltam = doRank(r).filter((id) => id !== PROVA && !itens.some((x) => x.id === id));
      const conta = await p.evaluate((x) => [parseInt(document.querySelector("#aventuras-rank-titulo small").textContent, 10), parseInt(document.querySelector(`#aventuras-ranks [data-rank="${x}"] .rank-conta`).textContent, 10)], r);
      const livro = await p.evaluate(() => { const l = document.querySelector("#aventuras-livro"); return l.checkVisibility() && l.getBoundingClientRect().height; });
      ok(itens.length > 0 && !faltam.length && itens.every((x) => x.rank === r) && conta.every((n) => n === itens.length) && livro >= 44,
        `${tag} ${vista}: rank ${r} com ${itens.length} aventuras numa lista só, com o Livro dos Achados${faltam.length ? " (faltam " + faltam.slice(0, 4).join(", ") + ")" : ""}`);
      vistos.push(...itens);
      if (vista === "jogar" && r === "S") await p.screenshot({ path: `${out}/rank-s-${tag}.png` });
    }
    ok(new Set(vistos.map((x) => x.id)).size === vistos.length && new Set(vistos.map((x) => x.titulo)).size === vistos.length, `${tag} ${vista}: ${vistos.length} aventuras, nenhuma repetida`);
    const abertas = vistos.filter((x) => !x.trancada).map((x) => x.id);
    ok(abertas.join() === FAROL && !vistos.some((x) => x.id === PROVA), `${tag} ${vista}: antes da primeira missão só o Farol abre e a Prova não aparece (abertas: ${abertas.join(", ")})`);
    const rotulos = vistos.filter((x) => TIPO.test(x.antes) || TIPO.test(x.selo) || /^(rotina|contrato|saga|campanha|missão)\b.*:/i.test(x.titulo));
    ok(!rotulos.length, `${tag} ${vista}: nenhum cartão com rótulo de tipo${rotulos.length ? " (" + rotulos.slice(0, 3).map((x) => x.titulo + " / " + x.antes).join("; ") + ")" : ""}`);
    const secoes = await p.evaluate(() => [...document.querySelectorAll("#tela-aventuras :is(h2, h3, h4)")].filter((e) => e.checkVisibility() && !e.closest(".carta-carrossel")).map((e) => e.textContent.trim()));
    ok(secoes.filter((x) => TIPO.test(x)).length === 0 && secoes.some((x) => /^Rank S/.test(x)), `${tag} ${vista}: nenhuma seção por tipo (títulos: ${secoes.join(" | ")})`);
  }

  // A arte em cover, cartão por cartão: ocupa a capa inteira e não estica.
  {
    await abrirVista("todas");
    const ruins = []; let total = 0, cripta = null;
    for (const r of "EDCBAS") {
      await abrirRank(r);
      // Os primeiros de cada rank e a Cripta: a arte só baixa perto da tela.
      const capas = await p.evaluate(async () => { const saida = [];
        const lis = [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].filter((li, i) => i < 4 || li.dataset.conteudo === "cripta-de-khorval");
        for (const li of lis) { li.scrollIntoView({ block: "center" });
          const img = li.querySelector(".carta-capa > img");
          for (let i = 0; img && i < 40 && !img.naturalWidth; i++) await new Promise((f) => setTimeout(f, 50));
          const arte = li.querySelector(".carta-capa > :is(img, svg)"), capa = li.querySelector(".carta-capa"), a = arte.getBoundingClientRect();
          const c = { w: capa.clientWidth, h: capa.clientHeight }, e = getComputedStyle(arte);
          saida.push({ id: li.dataset.conteudo, cheia: Math.abs(a.width - c.w) <= 1 && Math.abs(a.height - c.h) <= 1,
            cover: arte.tagName === "IMG" ? e.objectFit === "cover" && arte.naturalWidth > 0 : arte.getAttribute("preserveAspectRatio") === "xMidYMid slice",
            versao: arte.tagName !== "IMG" || /\?v=[0-9a-f]{10}$/.test(arte.src), natural: arte.naturalWidth + "×" + arte.naturalHeight, caixa: c.w + "×" + c.h }); }
        return saida; });
      total += capas.length; ruins.push(...capas.filter((x) => !x.cheia || !x.cover || !x.versao));
      cripta = capas.find((x) => x.id === "cripta-de-khorval") || cripta;
    }
    ok(total >= 12 && !ruins.length, `${tag}: a arte enche a capa em ${total} cartões, sem faixa vazia e com a versão na URL${ruins.length ? " (" + JSON.stringify(ruins[0]) + ")" : ""}`);
    ok(cripta && cripta.cheia && cripta.cover && cripta.natural === "936×410", `${tag}: a Cripta de Khorval em cover (arte ${cripta?.natural} numa capa ${cripta?.caixa})`);
    await p.evaluate(() => irParaAventuras("cripta-de-khorval", "todas")); await p.waitForTimeout(900);
    await p.evaluate(() => document.querySelector("#aventuras-lista > li[data-aberto]").scrollIntoView()); await p.waitForTimeout(300);
    await p.screenshot({ path: `${out}/cripta-${tag}.png` });
  }

  // O livro, dentro do rank.
  await abrirVista("jogar"); await abrirRank("B");
  await p.evaluate(() => document.querySelector("#aventuras-livro").click()); await p.waitForTimeout(900);
  const livro = await p.evaluate(() => ({ titulo: document.querySelector("#achados-titulo")?.textContent, grupos: document.querySelectorAll("#achados-dialog[open] .achados-grupo").length }));
  ok(/Livro dos Achados.*Rank B/.test(livro.titulo || "") && livro.grupos === 1, `${tag}: o Livro dos Achados abre no rank tocado (${livro.titulo}, ${livro.grupos} grupo)`);
  await p.screenshot({ path: `${out}/livro-${tag}.png` });
  await p.evaluate(() => document.querySelector("#achados-dialog").close());

  // O detalhe, de uma missão, de uma saga e de uma campanha: o mesmo bloco, com o botão por último.
  for (const [nome, id] of [["missão", "farol-de-vespera"], ["saga", ids.saga], ["campanha", ids.campanha]]) {
    await p.evaluate((x) => irParaAventuras(x), id); await p.waitForTimeout(1500);
    const d = await p.evaluate(() => { const b = document.querySelector("#aventura-bloco"); if (!b) return null;
      const y = (q) => { const e = b.querySelector(q); return e ? e.getBoundingClientRect() : null; };
      const cartao = document.querySelector("#aventuras-lista > li[data-aberto]").getBoundingClientRect(), bloco = b.getBoundingClientRect();
      const mapas = [...b.querySelectorAll(".prep-mapa")].map((e) => e.getBoundingClientRect()), acao = y(".prep-acao");
      const dentro = [...b.querySelectorAll(".aventura-etapas > li")];
      return { vao: Math.round(bloco.top - cartao.bottom), mapas: mapas.length, mapa: mapas[0] && Math.round(mapas[0].width) + "×" + Math.round(mapas[0].height), etapas: dentro.length, cortada: dentro.some((e) => e.scrollWidth > e.clientWidth + 1),
        abaixo: !acao || (mapas.every((m) => acao.top >= m.bottom) && acao.top >= (y(".aventura-objetivos")?.bottom || 0) - 1), botoes: [...b.querySelectorAll(".prep-acao button")].map((e) => e.textContent), texto: b.textContent }; });
    ok(d && d.vao >= 0 && d.vao <= 24 && d.mapas > 0 && d.etapas > 0 && !d.cortada, `${tag} ${nome}: o detalhe abre colado no cartão, com ${d?.mapas} mapa(s) (${d?.mapa}) e ${d?.etapas} objetivos (vão ${d?.vao}px)`);
    ok(d && d.abaixo && !/dificuldade|implacável/i.test(d.texto), `${tag} ${nome}: o botão fica embaixo do mapa e dos objetivos, sem dificuldade (${d?.botoes.join(", ") || "bloqueada para este herói"})`);
    await p.evaluate(() => document.querySelector("#aventuras-lista > li[data-aberto]").scrollIntoView()); await p.waitForTimeout(200);
    await p.screenshot({ path: `${out}/detalhe-${nome.replace("ã", "a")}-${tag}.png`, fullPage: false });
    if (nome === "missão") await p.screenshot({ path: `${out}/detalhe-inteiro-${tag}.png`, fullPage: true });
  }

  // Busca: sem acento, em qualquer rank.
  const campo = "#aventuras-achar input";
  await p.fill(campo, "TORNEIO da taca"); await p.waitForTimeout(600);
  const t = await lista();
  ok(t.length === 1 && t[0].titulo === "O torneio da taça rachada", `${tag}: a busca acha pelo nome, sem acento e em qualquer rank (${t.map((x) => x.titulo).join(", ")})`);
  await p.screenshot({ path: `${out}/busca-${tag}.png` });
  await p.fill(campo, ""); await p.waitForTimeout(500);

  // Regra 10: nenhuma caixa (borda nos quatro lados) dentro de outra caixa no painel.
  const aninhadas = await p.evaluate(() => {
    const painel = document.querySelector("#tela-aventuras");
    const caixa = (e) => {
      if (!e.checkVisibility()) return false;
      const c = getComputedStyle(e);
      return ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(c["border" + l + "Width"]) > 0 && c["border" + l + "Style"] !== "none");
    };
    const achados = [];
    painel.querySelectorAll("*").forEach((e) => {
      if (!caixa(e) || e.closest(".carta-carrossel") || e.matches("button, input, select, textarea, label.chip-escolha")) return;
      for (let pai = e.parentElement; pai && pai !== painel; pai = pai.parentElement) {
        if (caixa(pai)) { achados.push((pai.id || pai.className) + " > " + (e.id || e.className)); break; }
      }
    });
    return achados;
  });
  ok(!aninhadas.length, `${tag}: nenhuma caixa dentro de caixa no painel${aninhadas.length ? " (" + aninhadas.slice(0, 4).join("; ") + ")" : ""}`);

  await p.evaluate(() => document.querySelector("#aventuras-vista-andamento").click()); await p.waitForTimeout(600);
  ok(await p.evaluate(() => Boolean(document.querySelector("#aventuras-lista .carta-carrossel")?.checkVisibility())
    && [...document.querySelectorAll("#aventuras-lista .carta-acao")].some((e) => e.textContent === "Continuar") && parseInt(document.querySelector("#aventuras-andamento-conta").textContent, 10) >= 1), `${tag}: Em andamento mostra a aventura começada, com a contagem`);
  await p.screenshot({ path: `${out}/em-andamento-${tag}.png` });
  for (const tema of ["light", "dark"]) {
    await p.evaluate((t) => document.documentElement.setAttribute("data-theme", t), tema); await p.waitForTimeout(250);
    const botoes = await p.evaluate(() => {
      const tela = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
      const rgb = (cor) => { tela.clearRect(0, 0, 1, 1); tela.fillStyle = cor; tela.fillRect(0, 0, 1, 1); return [...tela.getImageData(0, 0, 1, 1).data]; };
      const luz = (c) => { const [r, g, b] = c.map((x) => { const v = x / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      return [...document.querySelectorAll("#aventuras-lista .carta-acoes > button, #aventuras-mesas .mesa-codigo button")].filter((b) => b.checkVisibility()).map((b) => {
        const e = getComputedStyle(b), f = rgb(e.backgroundColor), t = rgb(e.color), [x, y] = [luz(f), luz(t)].sort((m, n) => n - m);
        return { texto: b.textContent, cor: Math.max(...f.slice(0, 3)) - Math.min(...f.slice(0, 3)), opaco: f[3], contraste: (x + 0.05) / (y + 0.05) }; });
    });
    const cinzas = botoes.filter((x) => x.cor < 20 || x.opaco < 250 || x.contraste < 4.5);
    ok(["Detalhes", "Abandonar", "Entrar na sala"].every((t) => botoes.some((x) => x.texto === t)) && !cinzas.length,
      `${tag} ${tema}: botões dos cartões e "Entrar na sala" com cor da paleta, nenhum cinza (menor contraste ${Math.min(...botoes.map((x) => x.contraste)).toFixed(1)}:1)${cinzas.length ? " (" + JSON.stringify(cinzas[0]) + ")" : ""}`);
    await p.screenshot({ path: `${out}/botoes-${tema}-${tag}.png` });
  }
  await p.evaluate(() => document.documentElement.setAttribute("data-theme", "light"));
  await p.evaluate(() => document.querySelector("#aventuras-vista-historico").click()); await p.waitForTimeout(500);
  ok(await p.evaluate(() => document.querySelector("#historico-vazio").checkVisibility() && document.querySelectorAll("#aventuras-ranks > button").length === 6), `${tag}: Histórico sem concluídas diz o que vai aparecer ali`);
  await p.screenshot({ path: `${out}/historico-${tag}.png` });

  // Relato do Wendel: com 1 ou 3 concluídas, o Histórico tem o mesmo desenho de Em andamento. No painel único as duas
  // visões desenham a mesma lista (#aventuras-lista); o estado "concluida" é só desenhado aqui (nada muda no servidor), com
  // aventuras de missões diferentes do mesmo rank para dar cartões distintos. carregarSagas() devolve a tela ao que o
  // servidor diz.
  for (const n of [1, 3]) {
    const m = await p.evaluate((n) => {
      const base = sagasLista.find((s) => !s.vazia) || sagasLista[0];
      const rank = missoesCatalogo[0].rank, roteiros = missoesCatalogo.filter((x) => x.rank === rank).slice(0, n).map((x) => x.id);
      const lista = (estado) => roteiros.map((r, i) => ({ ...base, id: base.id + "-" + i, roteiroId: r, objetivoStatus: estado, vazia: false }));
      const medir = () => {
        const cs = [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].filter((e) => e.checkVisibility());
        const c = cs[0].querySelector(".carta-carrossel").getBoundingClientRect();
        return { n: cs.length, carta: c.width, esq: c.left, dir: document.documentElement.clientWidth - c.right };
      };
      sagasLista = lista("ativa");
      document.querySelector("#aventuras-vista-andamento").click();
      const andamento = medir();
      sagasLista = lista("concluida");
      document.querySelector("#aventuras-vista-historico").click();
      return { andamento, historico: medir() };
    }, n);
    ok(m.historico.n >= n && Math.abs(m.historico.carta - m.andamento.carta) <= 1 && Math.abs(m.historico.esq - m.andamento.esq) <= 1,
      `${tag}: Histórico com ${n}: ${m.historico.n} cartão(ões) da largura e no lugar do de Em andamento (${Math.round(m.historico.carta)} e ${Math.round(m.andamento.carta)})`);
    if (n === 1) ok(Math.abs(m.historico.esq - m.historico.dir) <= 2, `${tag}: Histórico com 1 fica centrado (${Math.round(m.historico.esq)} e ${Math.round(m.historico.dir)})`);
    await p.waitForTimeout(300);
    await p.screenshot({ path: `${out}/historico-${n}-concluidas-${tag}.png` });
  }
  await p.evaluate(() => carregarSagas()); await p.waitForTimeout(400);

  // Relato do Wendel: o Livro dos Achados rola até o último item, com o cabeçalho preso e o detalhe à vista. O Livro abre
  // de dentro do rank; o S é o que mostra mais (épicos e lendários).
  await abrirVista("jogar"); await abrirRank("S");
  await p.evaluate(() => document.querySelector("#aventuras-livro").click());
  await p.waitForSelector("#achados-dialog[open] .inv-celula"); await p.waitForTimeout(300);
  await p.mouse.move(w / 2, h / 2);
  for (let i = 0; i < 30; i++) await p.mouse.wheel(0, 600);
  await p.waitForTimeout(400);
  const fim = await p.evaluate(() => {
    const d = document.querySelector("#achados-dialog"), corpo = d.querySelector(".achados-corpo");
    const r = (e) => e.getBoundingClientRect(), itens = [...d.querySelectorAll(".inv-celula")], x = r(d.querySelector(".fechar-x"));
    const conta = /de (\d+) achados/.exec(d.querySelector(".achados-conta").textContent);
    return { total: itens.length, esperado: conta ? Number(conta[1]) : -1, rolou: corpo.scrollTop, ultimo: r(itens.at(-1)).bottom, fundo: r(d).bottom,
      preso: x.top >= r(d).top && x.bottom <= r(corpo).top + 1, lado: corpo.scrollWidth - corpo.clientWidth };
  });
  ok(fim.total > 0 && fim.total === fim.esperado && fim.rolou > 0 && fim.ultimo <= fim.fundo && fim.preso && fim.lado <= 0,
    `${tag}: Livro dos Achados do rank S rola até o último dos ${fim.total} (${Math.round(fim.ultimo)} ≤ ${Math.round(fim.fundo)}), com o "×" preso em cima`);
  await p.screenshot({ path: `${out}/livro-fim-${tag}.png` });
  await p.evaluate(() => { const c = document.querySelectorAll("#achados-dialog .inv-celula"); c[Math.floor(c.length / 2)].click(); }); await p.waitForTimeout(300);
  ok(await p.evaluate(() => {
    const a = document.querySelector("#achados-dialog .achados-detalhe").getBoundingClientRect(), d = document.querySelector("#achados-dialog").getBoundingClientRect();
    return a.height > 0 && a.top >= d.top && a.bottom <= d.bottom + 1;
  }), `${tag}: o detalhe de um achado aparece inteiro na janela`);
  await p.click("#achados-dialog .loja-cabecalho .fechar-x");
  ok(await p.evaluate(() => !document.querySelector("#achados-dialog").open), `${tag}: o "×" fecha o Livro`);

  const largura = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
  ok(largura[0] <= largura[1] + 1, `${tag}: nada vaza para o lado (${largura[0]} ≤ ${largura[1]})`);

  // Fase 4.2+4.4: a mesa de uma missão, da porta ao saguão e à primeira rodada.
  {
    await p.evaluate(() => mostrarLobby()); await p.waitForTimeout(600);
    await p.evaluate(() => irParaAventuras("farol-de-vespera")); await p.waitForTimeout(1500);
    const acao = await p.evaluate(() => { const r = (q) => document.querySelector(q).getBoundingClientRect();
      const a = r("#prep-iniciar"), b = r("#prep-mesa"); return { vis: document.querySelector("#prep-mesa").checkVisibility(), dif: Math.abs(a.height - b.height) + Math.abs(a.top - b.top), alvo: b.height }; });
    ok(acao.vis && acao.alvo >= 36 && acao.dif <= 2, `${tag}: "Abrir mesa" ao lado do botão principal, da mesma altura (${acao.alvo}px)`);
    await p.evaluate(() => document.querySelector("#prep-mesa").click()); await p.waitForTimeout(500);
    await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click()); await p.waitForTimeout(1500);
    const linhas = await p.evaluate(() => { const y = {}; document.querySelectorAll("#saguao-assentos > li").forEach((e) => { const t = Math.round(e.getBoundingClientRect().top); y[t] = (y[t] || 0) + 1; }); return Object.values(y); });
    ok(linhas.reduce((x, y) => x + y, 0) === 8 && new Set(linhas).size === 1, `${tag}: saguão com 8 assentos em linhas cheias (${linhas.join(" + ")})`);
    const vaza = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    ok(vaza[0] <= vaza[1] + 1, `${tag} saguão: nada vaza para o lado`);
    await p.screenshot({ path: `${out}/saguao-${tag}.png` });
    const { mesas } = await api("/api/grupos", null, token);
    const sala = mesas.find((m) => m.estado === "lobby");
    const { codigo } = await api(`/api/grupos/${sala.id}/codigo`, {}, token);
    await api("/api/grupos/entrar-codigo", { codigo }, amigo.token);
    await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: amigo.ficha }, amigo.token);
    await api(`/api/grupos/${sala.id}/iniciar`, {}, token);
    await p.waitForTimeout(3800);
    ok(await p.evaluate(() => document.querySelector("#grupo-acao").checkVisibility() && document.querySelectorAll("#grupo-jogadores .grupo-heroi").length === 2), `${tag}: a missão começa na mesa com 2 heróis`);
    const vazaMesa = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    ok(vazaMesa[0] <= vazaMesa[1] + 1, `${tag} mesa: nada vaza para o lado`);
    await p.screenshot({ path: `${out}/mesa-${tag}.png` });
    // A votação da mesa: o atalho leva até ela, e nenhum botão de voto fica coberto pelo painel da ação.
    await p.evaluate(() => [...document.querySelectorAll("#grupo-atalhos button")].find((b) => /Votar/.test(b.textContent)).click()); await p.waitForTimeout(900);
    const votos = await p.evaluate(() => [...document.querySelectorAll(".grupo-voto")].map((b) => { const r = b.getBoundingClientRect();
      const t = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return { livre: t === b || b.contains(t), altura: r.height }; }));
    ok(votos.length >= 2 && votos.every((v) => v.livre && v.altura >= 44), `${tag}: os ${votos.length} votos ficam à vista e com 44 px`);
    await p.screenshot({ path: `${out}/votacao-${tag}.png` });
    await p.evaluate(() => document.querySelector(".grupo-voto").click()); await p.waitForTimeout(700);
    ok(await p.evaluate(() => document.querySelector(".grupo-voto").getAttribute("aria-pressed") === "true"), `${tag}: o voto fica marcado`);
    await p.evaluate(() => document.querySelector("#grupo-voltar").click()); await p.waitForTimeout(1500);
    const volta = await p.evaluate(() => ({ andamento: document.querySelector("#aventuras-vista-andamento").getAttribute("aria-selected"),
      linhas: [...document.querySelectorAll("#aventuras-lista .carta-acao")].filter((e) => /mesa|Sua ação|sala/.test(e.textContent)).length, codigo: document.querySelector("#amigos-codigo-form").checkVisibility() }));
    ok(volta.andamento === "true" && volta.linhas >= 1 && volta.codigo, `${tag}: voltar da mesa cai em Em andamento, com a mesa e o código (${volta.linhas})`);
    await p.evaluate(() => document.querySelector("#aventuras-mesas").scrollIntoView()); await p.waitForTimeout(300);
    await p.screenshot({ path: `${out}/mesas-${tag}.png` });
    await api(`/api/grupos/${sala.id}/sair`, {}, amigo.token);
    await api(`/api/grupos/${sala.id}/sair`, {}, token);
  }
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
// Depois da primeira missão: a Prova entra no rank E, em primeiro e como única aberta, e o caminho da Guilda leva até ela.
// "Iniciar" a partir de Aventuras (só numa largura, porque cria uma aventura).
for (const [w, h] of [[360, 640], [1366, 768], [412, 892]]) {
  const tag = `${w}x${h} depois do Farol`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, veterano.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent) > 0, null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(500);
  const vistos = {};
  for (const r of "EDCBAS") {
    await p.evaluate((x) => document.querySelector(`#aventuras-ranks [data-rank="${x}"]`).click(), r); await p.waitForTimeout(150);
    vistos[r] = await p.evaluate(() => [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].map((e) => ({ id: e.dataset.conteudo, trancada: Boolean(e.querySelector(".carta-cadeado")) })));
  }
  const faltam = [..."EDCBAS"].flatMap((r) => doRank(r).filter((id) => !vistos[r].some((x) => x.id === id)));
  const abertas = Object.values(vistos).flat().filter((x) => !x.trancada).map((x) => x.id);
  ok(!faltam.length && vistos.E[0]?.id === PROVA && abertas.join() === PROVA, `${tag}: os 6 ranks com tudo, a Prova em primeiro no rank E e só ela aberta (abertas: ${abertas.join(", ")}${faltam.length ? "; faltam " + faltam.slice(0, 4).join(", ") : ""})`);
  await p.evaluate(() => irAGuilda()); await p.waitForTimeout(900);
  const alvo = await p.evaluate(() => [document.querySelector("#aventuras-lista > li[data-aberto]")?.dataset.conteudo, document.querySelector("#prep-iniciar")?.textContent]);
  ok(alvo[0] === PROVA && alvo[1] === "Iniciar", `${tag}: o caminho da Guilda abre a Prova, pronta para iniciar (${alvo.join(", ")})`);
  await p.screenshot({ path: `${out}/prova-${w}x${h}.png` });
  if (w === 412) {
    const antes = await contarSagas(veterano.token);
    await p.evaluate(() => document.querySelector("#prep-iniciar").click()); await p.waitForTimeout(600);
    await p.evaluate(() => { const d = document.querySelector("#jogar-aviso-deck[open]"); if (d) d.querySelector("[data-jogar-assim]").click(); });
    await p.waitForTimeout(400);
    await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click());
    await p.waitForFunction(() => document.querySelector("#jogo")?.checkVisibility(), null, { timeout: 15000 }).catch(() => {}); // máquina lenta: espera a mesa, não um tempo fixo
    const lista = await api("/api/sagas", null, veterano.token), sagas = Array.isArray(lista) ? lista : lista.sagas || [];
    ok(sagas.length === antes + 1 && sagas.some((x) => x.roteiroId === PROVA) && await p.evaluate(() => document.querySelector("#jogo")?.checkVisibility()),
      `${tag}: "Iniciar" em Aventuras cria a aventura (${antes} → ${sagas.length}) e abre a mesa`);
  }
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros[0] + ")" : ""}`);
  await ctx.close();
}
// Rank trancado: o servidor de hoje ainda não manda "ranks"; aqui a resposta dele ganha o campo.
for (const [w, h] of [[360, 640], [1366, 768]]) {
  const tag = `${w}x${h} cadeado`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  await ctx.route(/\/api\/aventuras(\?|$)/, async (rota) => { const r = await rota.fetch(); const d = await r.json();
    d.ranks = { E: { liberado: false }, D: { liberado: true }, C: { liberado: false, motivo: "Conclua mais 3 aventuras do rank D para abrir o rank C." }, B: { liberado: false }, A: { liberado: false }, S: { liberado: false } };
    await rota.fulfill({ response: r, json: d }); });
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => document.querySelector("#aventuras-ranks [data-bloqueado]"), null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(500);
  const trancas = await p.evaluate(() => [...document.querySelectorAll("#aventuras-ranks > button")].map((e) => e.dataset.rank + (e.querySelector(".carta-cadeado")?.checkVisibility() && /Bloqueado/.test(e.textContent) && e.getAttribute("aria-disabled") === "true" ? "x" : "")).join(" "));
  ok(trancas === "E D Cx Bx Ax Sx", `${tag}: C a S à vista com cadeado e "Bloqueado"; E e D livres (${trancas})`);
  await p.evaluate(() => document.querySelector('#aventuras-ranks [data-rank="C"]').click()); await p.waitForTimeout(300);
  const c = await p.evaluate(() => ({ cartoes: document.querySelectorAll("#aventuras-lista > li").length, aberto: document.querySelector("#aventuras-rank").checkVisibility(), aviso: document.querySelector("#aventuras-aviso").textContent }));
  ok(!c.cartoes && !c.aberto && /rank D para abrir/.test(c.aviso), `${tag}: tocar no rank trancado não abre nada e diz o motivo (${c.aviso})`);
  await p.screenshot({ path: `${out}/cadeado-${w}x${h}.png` });
  await p.evaluate(() => document.querySelector('#aventuras-ranks [data-rank="E"]').click()); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.querySelectorAll("#aventuras-lista > li").length > 0), `${tag}: o rank E abre sempre`);
  await p.fill("#aventuras-achar input", "a"); await p.waitForTimeout(500);
  ok(await p.evaluate(() => [...document.querySelectorAll("#aventuras-lista .carta-rank")].every((e) => /[ED]/.test(e.textContent))), `${tag}: a busca não fura o cadeado`);
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros[0] + ")" : ""}`);
  await ctx.close();
}
// Abandonar, numa conta só para isto: a aventura some de Em andamento e volta para Para jogar do começo, sem marca no herói.
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = `${w}x${h} abandonar`;
  const conta = await api("/api/cadastro", { usuario: usuario + "d" + w, senha: "senha-de-teste-123", termo: true });
  const nilo = await api("/api/personagens", { nome: "Nilo", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "desiste fácil",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, conta.token);
  const corrida = await api("/api/sagas", { personagemId: nilo.id }, conta.token);
  await api(`/api/sagas/${corrida.id}/turnos`, { abertura: true }, conta.token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, conta.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/"); await p.waitForTimeout(1500);
  const cartao = '#aventuras-lista > li[data-conteudo="farol-de-vespera"]';
  const abrir = async (vista) => { await p.evaluate((v) => irParaAventuras(null, v), vista); await p.waitForTimeout(900);
    await p.waitForFunction((s) => document.querySelector(s), cartao, { timeout: 15000 }).catch(() => {}); }; // máquina lenta: espera o cartão chegar
  const responder = async (r) => { await p.evaluate((x) => document.querySelector(`dialog.confirmar[open] [data-resposta="${x}"]`).click(), r); await p.waitForTimeout(1600); };
  const ver = () => p.evaluate((s) => { const li = document.querySelector(s); return li && { botoes: [...li.querySelectorAll(".carta-acoes button")].map((x) => x.textContent), numeros: li.querySelector(".carta-numeros").textContent, selo: li.querySelector(".carta-status")?.textContent || "",
    alvo: li.querySelector(".carta-abandonar")?.getBoundingClientRect().height }; }, cartao);
  const pedir = async () => { await p.evaluate((s) => document.querySelector(s + " .carta-abandonar").click(), cartao); await p.waitForTimeout(400); return p.evaluate(() => document.querySelector("dialog.confirmar[open]")?.textContent || ""); };
  await abrir("andamento");
  const antes = await ver();
  ok(antes?.botoes.join() === "Continuar,Detalhes,Abandonar" && antes.alvo >= 44, `${tag}: o cartão em andamento tem Abandonar à vista (${antes?.botoes.join(", ")}; ${antes?.alvo}px)`);
  const pergunta = await pedir();
  await p.screenshot({ path: `${out}/abandonar-${w}x${h}.png` });
  await responder("nao");
  ok(/^Abandonar .*\?/.test(pergunta) && /volta para Para jogar/.test(pergunta) && await ver(), `${tag}: pergunta antes, e "Voltar" não muda nada`);
  await pedir(); await responder("sim");
  const naLista = (await api("/api/sagas", null, conta.token)).length, some = !(await ver());
  await p.evaluate(() => irParaAventuras("farol-de-vespera", "jogar")); await p.waitForTimeout(1200);
  const volta = await ver(), iniciar = await p.evaluate(() => document.querySelector("#prep-iniciar")?.textContent);
  ok(some && naLista === 0 && /Etapas 0\//.test(volta?.numeros) && !volta.selo && iniciar === "Iniciar", `${tag}: sai de Em andamento e volta para Para jogar do começo (${volta?.numeros}, ${iniciar})`);
  // A sala de espera aberta por engano: o mesmo botão fecha a sala.
  await api("/api/grupos", { historiaId: "farol-de-vespera", personagemId: nilo.id, convidados: [] }, conta.token);
  await p.evaluate(() => rpgGrupo.carregar()); await abrir("andamento");
  const sala = await ver(); const fecha = await pedir(); await responder("sim");
  const mesas = (await api("/api/grupos", null, conta.token)).mesas.filter((m) => m.estado === "lobby").length;
  ok(sala?.botoes.includes("Abandonar") && /A sala fecha/.test(fecha) && !(await ver()) && mesas === 0, `${tag}: a sala de espera também sai da lista pelo Abandonar`);
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros[0] + ")" : ""}`);
  await ctx.close();
}
// Rede lenta: o que o jogador vê, quadro a quadro, do toque em Aventuras até assentar. Cada resposta da API e cada arte
// chegam em tempos diferentes; a tela só pode ir da espera para a lista final.
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  let n = 0;
  await ctx.route(/\/api\/|\/static\/art\/banners\//, async (rota) => { const url = rota.request().url();
    await new Promise((f) => setTimeout(f, /banners/.test(url) ? 900 : 120 + (n++ % 5) * 130)); await rota.continue().catch(() => {}); });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); localStorage.setItem("lobbyTela", "aventuras"); localStorage.removeItem("sagaId");
    window.filmar = () => { window.filme = []; const quadro = () => { const tela = document.querySelector("#tela-aventuras");
      if (tela && tela.checkVisibility()) { const contas = [...document.querySelectorAll("#aventuras-ranks .rank-conta")].map((e) => e.firstChild?.textContent || "").join(" ");
        const cartoes = [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].filter((li) => li.checkVisibility()).map((li) => li.innerText.replace(/\s+/g, " "));
        const foto = JSON.stringify({ contas, cartoes });
        const gravura = [...document.querySelectorAll("#aventuras-lista .carta-capa > svg.banner-svg")].length;
        const ult = window.filme[window.filme.length - 1];
        if (!ult || ult.foto !== foto || ult.gravura !== gravura) window.filme.push({ foto, gravura, contas, n: cartoes.length }); }
      window.filmando = requestAnimationFrame(quadro); }; quadro(); };
    window.filmar(); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(15000);
  const assentar = async () => { await p.waitForFunction(() => /^\d/.test(document.querySelector("#aventuras-ranks .rank-conta")?.textContent || ""), null, { timeout: 15000 }).catch(() => {}); await p.waitForTimeout(3500); };
  const conferir = async (momento) => {
    const filme = await p.evaluate(() => window.filme);
    const listas = filme.filter((q) => !/^[… ]*$/.test(q.contas) || q.n), passos = new Set(listas.map((q) => q.foto)).size;
    ok(listas.length > 0 && passos === 1 && !filme.some((q) => q.gravura),
      `${w}x${h} rede lenta, ${momento}: da espera direto para a lista final, sem banner antigo (${passos} lista(s), ${filme.filter((q) => q.gravura).length} quadro(s) com gravura; contas: ${[...new Set(filme.map((q) => q.contas))].slice(0, 5).join(" → ")})`);
  };
  // A frio, com o rank já aberto: a vista Em andamento abre no rank da aventura mais recente.
  await p.goto(BASE + "/"); await assentar(); await conferir("a frio, Para jogar");
  for (const vez of ["a frio", "a quente"]) {
    await p.evaluate(() => { irParaTela("herois"); window.filme = []; irParaAventuras(null, "andamento"); }); await p.waitForTimeout(3000);
    await conferir(vez + ", Em andamento");
  }
  await p.evaluate(() => { document.querySelector("#aventuras-vista-jogar").click(); document.querySelector('#aventuras-ranks [data-rank="E"]').click(); }); await p.waitForTimeout(1800);
  ok(await p.evaluate(() => window.filme.every((q) => !q.gravura) && document.querySelectorAll("#aventuras-lista img.banner-pintura").length > 0), `${w}x${h} rede lenta: abrir um rank não passa pela gravura antiga`);
  await p.reload(); await assentar(); await conferir("a quente, recarregando");
  // Na volta da partida: a lista de antes não aparece para trocar depois.
  await p.evaluate(() => { document.querySelector("#aventuras-vista-andamento").click(); window.filme = []; document.querySelector("#inicio").click(); }); await p.waitForTimeout(4000);
  await conferir("na volta da partida");
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s).` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
