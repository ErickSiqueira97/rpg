// Redesenho de Heróis e Técnicas (19/12) no CI. Em 360×640, 412×892 e 1366×768 confere:
//   - Heróis no computador é mestre-detalhe: a coluna dos heróis à esquerda, o herói escolhido à direita na largura que
//     sobra, os dois começando na mesma altura (o bloco "Convide um amigo" abria um vão gigante e empurrava o herói);
//   - no celular, um cartão de herói por vez, inteiro na tela, com classe, nível, vida e XP (nada some);
//   - o convite fica no fim da coluna, logo depois do bloco anterior, com o link e "Copiar link" na mesma linha;
//   - nenhum botão de missão em Heróis (Jogar, Continuar, Preparar…: a missão começa em Aventuras), nem o cartão de
//     retomada, nem o "Próximo passo", e nenhum botão repetido com o mesmo rótulo;
//   - Técnicas (desde a virada da Árvore, PR6: a teia, não a lista-deck): a teia cobre a janela, sem filtro de Via, de
//     galho nem busca (decisão do Erick, 22/12: o jogador navega arrastando e aproximando); a carta do nó (o detalhe)
//     não corta o próprio botão; no celular há uma seta de voltar só ("‹ Heróis") e a barra Mochila, Árvore, Casa e Ficha;
//   - nenhuma caixa dentro de caixa (regra 10) na lista, na Mochila e nas Técnicas. Caixa é um contêiner com borda
//     nos quatro lados. Não contam: os controles (botão, campo, seletor, resumo de detalhes), que são folhas; peças
//     redondas (medalhas, marcas e selos com raio de pelo menos 40% do lado menor); e traços finos de menos de 16 px
//     (barras de vida e de XP);
//   - Limpeza do herói (21/12): o painel não repete nome e classe; a faixa da Guilda sem título mantém status e
//     botões; a barra do herói tem exatamente Mochila, Árvore, Casa e Ficha (Casa do Herói, cartão 120), com a
//     mesma largura e na mesma linha, 360 inclusive (Casa e Ficha são ações, fora do tablist; a Ficha abre a ficha); nada no canto de cima do painel (sem Ficha nem ⋯ lá); cada cartão
//     tem uma lixeira que pede confirmação ("Manter" não apaga nem abre o herói); sem filete vertical entre a lista e
//     o painel no computador, com o respiro mantido;
//   - nada vaza para o lado e não há erro de JavaScript. Guarda as capturas na pasta pedida.
// Servidor local, modo falso (nenhum turno de IA real) e banco temporário:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   node scripts/ux/checar-herois-tecnicas.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/herois-tecnicas";
fs.mkdirSync(out, { recursive: true });

// Espera pela condição, não pelo relógio (fase checadores-espera): prazo generoso que só pesa quando algo está errado;
// estourado, o roteiro segue e a asserção de sempre decide.
const PRAZO = 45000;
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}

// Uma aventura começada: antes ela punha o cartão "Continuar" no topo de Heróis, que abria a missão direto.
const usuario = "herois" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
ok(Boolean(token && ficha.id && saga.id), "semente: conta, herói e uma aventura começada");

// Roda na página: caixas (borda nos quatro lados) dentro de outras caixas, a partir de cada raiz.
function caixasAninhadas(raizes) {
  const caixa = (e) => {
    if (!e.checkVisibility || !e.checkVisibility()) return false;
    const s = getComputedStyle(e);
    const lados = ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(s["border" + l + "Width"]) > 0
      && s["border" + l + "Style"] !== "none" && s["border" + l + "Color"] !== "rgba(0, 0, 0, 0)");
    if (!lados) return false;
    const r = e.getBoundingClientRect();
    if (r.height < 16) return false;
    const raio = parseFloat(s.borderTopLeftRadius) || 0;
    return raio < 0.4 * Math.min(r.width, r.height);
  };
  const folha = (e) => e.matches("button, input, select, textarea, summary, label.chip-escolha");
  const achados = [];
  for (const sel of raizes) {
    const raiz = document.querySelector(sel);
    if (!raiz) continue;
    raiz.querySelectorAll("*").forEach((e) => {
      if (!caixa(e) || folha(e)) return;
      for (let pai = e.parentElement; pai && pai !== raiz.parentElement; pai = pai.parentElement) {
        if (caixa(pai)) { achados.push((pai.id || pai.className) + " > " + (e.id || e.className)); break; }
      }
    });
  }
  return [...new Set(achados)];
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
for (const [w, h] of [[360, 640], [412, 892], [768, 1024], [1024, 768], [1366, 768]]) {
  const tag = `${w}x${h}`;
  const celular = w < 1024;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  // Sem esperar o "load" (todas as artes). Pronto: o lobby à mostra com o cartão do herói desenhado (o cartão já existia
  // no DOM com o lobby ainda escondido, e a leitura saía vazia).
  await p.goto(BASE + "/", { waitUntil: "domcontentloaded", timeout: PRAZO });
  await esperar(p, () => document.querySelector("#lobby")?.hidden === false && document.querySelector("#personagens .card-personagem")?.checkVisibility());
  await esperar(p, () => document.querySelector("#retorno-diario")?.hidden === false);
  await p.waitForTimeout(800);
  await p.screenshot({ path: `${out}/herois-${tag}.png`, fullPage: true });

  // Nenhum botão de missão em Heróis e nenhum botão repetido.
  const botoes = await p.evaluate(() => {
    const vis = (sel) => [...document.querySelectorAll(sel)].filter((e) => e.checkVisibility());
    const rotulo = (e) => (e.getAttribute("aria-label") || e.textContent).replace(/\s+/g, " ").trim();
    const todos = vis("#tela-herois button, #pendencias button").filter((e) => !e.closest(".tecnicas-hub, #cidade-inventario"));
    const missao = todos.filter((e) => /^(jogar|continuar|preparar|iniciar|recomeçar)\b/i.test(rotulo(e))).map(rotulo);
    const contagem = {};
    todos.forEach((e) => { const r = rotulo(e); contagem[r] = (contagem[r] || 0) + 1; });
    return {
      missao,
      repetidos: Object.entries(contagem).filter(([, n]) => n > 1).map(([r]) => r),
      retomada: vis(".pendencia-continuar").length,
      proximo: Boolean(document.querySelector("#proximo-passo")),
    };
  });
  ok(!botoes.missao.length && !botoes.retomada && !botoes.proximo,
    `${tag}: Heróis sem botão de missão, sem o cartão "Continuar" e sem "Próximo passo"${botoes.missao.length ? " (" + botoes.missao.join(", ") + ")" : ""}`);
  ok(!botoes.repetidos.length, `${tag}: nenhum botão repetido em Heróis${botoes.repetidos.length ? " (" + botoes.repetidos.join(", ") + ")" : ""}`);

  // Lixeira no cartão: visível, com o nome do herói, pede confirmação e "Manter" não apaga nem abre o herói.
  const lixeira = await p.evaluate(() => {
    const b = document.querySelector("#personagens .card-personagem .ficha-apagar");
    if (!b || !b.checkVisibility()) return null;
    const r = b.getBoundingClientRect();
    const card = b.closest(".card-personagem").getBoundingClientRect();
    const noTopo = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { rotulo: b.getAttribute("aria-label"), alvo: Math.min(r.width, r.height), dentro: r.left >= card.left && r.right <= card.right + 0.5,
      clicavel: Boolean(noTopo && noTopo.closest(".ficha-apagar") === b), vista: document.querySelector("#tela-herois").dataset.vista || "" };
  });
  ok(lixeira && lixeira.rotulo === "Apagar Taro" && lixeira.alvo >= 43 && lixeira.dentro && lixeira.clicavel,
    `${tag}: lixeira no cartão ("${lixeira && lixeira.rotulo}"), alvo de ${lixeira ? Math.round(lixeira.alvo) : 0} px, clicável`);
  if (lixeira) {
    await p.click("#personagens .card-personagem .ficha-apagar");
    await esperar(p, () => document.querySelector("dialog.confirmar[open]"));
    const pede = await p.evaluate(() => {
      const d = document.querySelector("dialog.confirmar[open]");
      return d ? d.querySelector("#confirmar-titulo").textContent : "";
    });
    await p.screenshot({ path: `${out}/lixeira-${tag}.png` });
    await p.evaluate(() => document.querySelector("dialog.confirmar[open] .botao-secundario")?.click());
    await p.waitForTimeout(500);
    const depois = await p.evaluate(() => ({ cartoes: document.querySelectorAll("#personagens .card-personagem").length,
      aberto: Boolean(document.querySelector("dialog.confirmar[open]")), vista: document.querySelector("#tela-herois").dataset.vista || "" }));
    ok(pede === "Apagar Taro?" && depois.cartoes === 1 && !depois.aberto && depois.vista === lixeira.vista,
      `${tag}: a lixeira pede confirmação ("${pede}") e "Manter" mantém o herói sem abrir o painel (vista ${depois.vista || "-"})`);
  }

  // Convite no fim da coluna, logo depois do bloco anterior, com a frase do link e "Copiar link" lado a lado. Cartão 188: a URL
  // crua (com o código do convite) não aparece na tela — o botão copia.
  const convite = await p.evaluate(() => {
    const ret = document.querySelector("#retorno-diario");
    if (!ret || ret.hidden) return null;
    let ant = ret.previousElementSibling;
    while (ant && !ant.checkVisibility()) ant = ant.previousElementSibling;
    const campo = ret.querySelector(".convite-amigo > span");
    const copiar = ret.querySelector(".convite-amigo button");
    return {
      naColuna: Boolean(ret.closest(".herois-fila")),
      vao: ant ? Math.round(ret.getBoundingClientRect().top - ant.getBoundingClientRect().bottom) : 0,
      linha: campo && copiar ? Math.abs(campo.getBoundingClientRect().top + campo.offsetHeight / 2 - copiar.getBoundingClientRect().top - copiar.offsetHeight / 2) : 99,
      dentro: ret.getBoundingClientRect().right <= innerWidth + 0.5,
      semUrl: !/https?:\/\/|\?convite=|127\.0\.0\.1/.test(ret.innerText) && !ret.querySelector(".convite-amigo input"),
    };
  });
  ok(convite && convite.naColuna && convite.vao <= 24 && convite.linha <= 8 && convite.dentro && convite.semUrl,
    `${tag}: convite no fim da coluna dos heróis, vão de ${convite ? convite.vao : "?"} px, frase do link e "Copiar link" na mesma linha, sem URL crua`);

  if (celular) {
    const cartao = await p.evaluate(() => {
      const c = document.querySelector("#personagens .card-personagem");
      const r = c.getBoundingClientRect();
      const vis = (sel) => Boolean(c.querySelector(sel) && c.querySelector(sel).checkVisibility());
      return { dentro: r.left >= -0.5 && r.right <= innerWidth + 0.5, classe: vis(".ficha-classe"), vida: vis(".ficha-vida .barra-vida"), xp: vis(".ficha-xp .barra-xp"),
        nivel: /nível \d/.test(c.textContent) };
    });
    ok(Object.values(cartao).every(Boolean), `${tag}: cartão do herói inteiro na tela, com classe, nível, vida e XP (${JSON.stringify(cartao)})`);
    await p.evaluate(() => document.querySelector("#personagens .card-personagem").click());
    await esperar(p, () => document.querySelector("#hub > .hub-barra")?.checkVisibility());
    await p.waitForTimeout(900);
  } else {
    const md = await p.evaluate(() => {
      const fila = document.querySelector("#tela-herois .herois-fila").getBoundingClientRect();
      const hub = document.querySelector("#hub").getBoundingClientRect();
      const tela = document.querySelector("#tela-herois").getBoundingClientRect();
      const card = document.querySelector("#personagens .card-personagem").getBoundingClientRect();
      return { lado: fila.right <= hub.left, largura: hub.width / tela.width, topo: Math.abs(hub.top - fila.top), card: card.width };
    });
    ok(md.lado && md.largura >= 0.6 && md.topo <= 48 && md.card <= 24 * 16,
      `${tag}: mestre-detalhe, heróis à esquerda e o herói à direita com ${Math.round(md.largura * 100)}% da largura, topos a ${Math.round(md.topo)} px, cartão de ${Math.round(md.card)} px`);
  }
  await p.screenshot({ path: `${out}/mochila-${tag}.png`, fullPage: true });

  // Painel do herói limpo: sem nome/classe repetidos, sem a faixa da Guilda (saiu de vez em 21/12: as funções moram no
  // próximo passo de Aventuras) e sem vão no lugar dela, barra com 4 botões iguais (Casa entrou no cartão 120).
  const painel = await p.evaluate(() => {
    const hub = document.querySelector("#hub");
    const vis = (e) => Boolean(e && e.checkVisibility());
    const barra = hub.querySelector(":scope > .hub-barra");
    const itens = barra ? [...barra.querySelectorAll("button")].filter(vis) : [];
    const caixas = itens.map((e) => e.getBoundingClientRect());
    const rb = barra ? barra.getBoundingClientRect() : null;
    const larguras = caixas.map((r) => r.width);
    const topoBarra = rb ? rb.top : 0;
    const topoConteudo = barra && vis(barra) ? barra.getBoundingClientRect().top : 0;
    // Vão entre o começo do painel (ou o "‹ Heróis" do celular) e a barra: a faixa não deixa buraco ao sair.
    const voltar = hub.querySelector(".hub-voltar");
    const inicio = vis(voltar) ? voltar.getBoundingClientRect().bottom : hub.getBoundingClientRect().top + parseFloat(getComputedStyle(hub).paddingTop);
    // O herói escolhido: só a borda marca (o losango ao lado do nome saiu em 21/12; a borda é carmim desde a F4e).
    const escolhido = document.querySelector("#personagens .card-personagem.selecionado");
    const nome = escolhido && escolhido.querySelector(".ficha-nome, h3");
    const outro = document.querySelector("#personagens .card-personagem:not(.selecionado)");
    const acima = [...hub.querySelectorAll("button, summary, a")].filter((e) => vis(e) && !e.closest(".hub-voltar")
      && e.getBoundingClientRect().bottom <= topoConteudo + 1).map((e) => e.id || e.className);
    return {
      repetido: [...hub.querySelectorAll("h2, #hub-nome, #hub-classe, .hub-cabecalho, .hub-menu")].filter(vis).length,
      faixa: Boolean(document.querySelector("#guilda-faixa, #hub-rank, #guilda-ir, #hub-liga, #hub-achados, #hub-reavaliar")),
      guildaNoHeroi: [...hub.querySelectorAll("button, p")].filter((e) => vis(e) && /Prova|Livro dos Achados|reavaliação|Recruta/.test(e.textContent)).map((e) => e.id || e.textContent.trim()),
      vao: Math.round(topoConteudo - inicio),
      losango: nome ? ["::after", "::before"].map((x) => getComputedStyle(nome, x).content).filter((c) => c && c !== "none" && c !== "normal") : ["sem cartão escolhido"],
      borda: escolhido ? getComputedStyle(escolhido).borderTopColor !== (outro ? getComputedStyle(outro).borderTopColor : "") || !outro : false,
      rotulos: itens.map((e) => e.textContent.replace(/\s+/g, " ").trim()),
      abas: barra ? [...barra.querySelectorAll("[role=tab]")].map((e) => e.id) : [],
      fichaForaDoTablist: ["#hub-casa", "#hub-perfil"].every((s) => { const b = barra && barra.querySelector(s); return Boolean(b && !b.closest("[role=tablist]")); }),
      mesmaLargura: larguras.length ? Math.max(...larguras) - Math.min(...larguras) : 99,
      mesmaLinha: caixas.length ? Math.max(...caixas.map((r) => r.top)) - Math.min(...caixas.map((r) => r.top)) : 99,
      dentro: rb ? caixas.every((r) => r.left >= rb.left - 0.5 && r.right <= rb.right + 0.5 && r.top >= topoBarra - 0.5) : false,
      inteiros: itens.every((e) => { const r = e.querySelector(".aba-rotulo"); return r && r.scrollWidth <= r.clientWidth + 1; }),
      acima,
      filete: getComputedStyle(hub).borderLeftWidth, respiro: parseFloat(getComputedStyle(hub).paddingLeft),
    };
  });
  ok(!painel.repetido && !painel.faixa && !painel.guildaNoHeroi.length,
    `${tag}: painel sem nome/classe repetidos e sem a faixa da Guilda (${JSON.stringify({ r: painel.repetido, f: painel.faixa, g: painel.guildaNoHeroi })})`);
  ok(painel.vao >= 0 && painel.vao <= 24, `${tag}: sem vão no lugar da faixa (${painel.vao} px até a barra)`);
  ok(!painel.losango.length && painel.borda,
    `${tag}: herói escolhido sem losango ao lado do nome, marcado pela borda (${JSON.stringify({ l: painel.losango, b: painel.borda })})`);
  ok(painel.rotulos.join("|") === "Mochila|Árvore|Casa|Ficha" && painel.abas.join("|") === "hub-tab-mochila|hub-tab-tecnicas" && painel.fichaForaDoTablist
    && painel.mesmaLargura <= 1.5 && painel.mesmaLinha <= 1 && painel.dentro && painel.inteiros,
    `${tag}: barra com ${painel.rotulos.join(", ")}, mesma largura (±${painel.mesmaLargura.toFixed(1)} px) e mesma linha, Casa e Ficha fora do tablist`);
  ok(!painel.acima.length, `${tag}: canto de cima do painel limpo (nada antes da barra${painel.acima.length ? ": " + painel.acima.join(", ") : ""})`);
  if (!celular) ok(painel.filete === "0px" && painel.respiro >= 16,
    `${tag}: sem linha vertical entre a lista e o painel (borda ${painel.filete}), respiro de ${painel.respiro} px`);
  await p.click("#hub-perfil");
  await esperar(p, () => [...document.querySelectorAll("dialog[open]")].some((d) => d.checkVisibility()));
  const fichaAbriu = await p.evaluate(() => [...document.querySelectorAll("dialog[open]")].some((d) => d.checkVisibility()));
  await p.screenshot({ path: `${out}/ficha-${tag}.png` });
  ok(fichaAbriu, `${tag}: Ficha na barra abre a ficha do herói`);
  await p.click("#ficha-abrir-inventario");
  ok(await p.evaluate(() => document.querySelector("#hub-painel-mochila").checkVisibility()
    && document.activeElement.id === "hub-tab-mochila" && !document.querySelector("#jogo").dataset.folha),
    `${tag}: a ficha volta à Mochila do herói sem abrir a folha da missão`);
  const vazaMochila = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  const aninhadasLista = await p.evaluate(caixasAninhadas, ["#tela-herois .herois-fila", "#hub"]);
  ok(!aninhadasLista.length, `${tag}: nenhuma caixa dentro de caixa na lista e na Mochila${aninhadasLista.length ? " (" + aninhadasLista.slice(0, 4).join("; ") + ")" : ""}`);

  // Técnicas. Árvore A1, PR6 (a virada): a Árvore nasce ligada, então a aba abre a TEIA (static/arvore.js), não a
  // lista-deck. A régua é a mesma do redesenho: barra do herói à vista, uma seta de voltar só no celular, o detalhe (a
  // carta do nó) sem corte, nenhuma caixa dentro de caixa, nada vazando. Desde o QA de 22/12: a teia cobre a janela e
  // não há filtro nem busca (antes, no computador, conferia os filtros inteiros).
  // Cartão 198: abrir a Árvore por código ainda na lista de heróis não pode deixar a tela vazia.
  if (w < 1024) await p.evaluate(() => window.rpgAbrirTelaHeroi(false));
  await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click());
  await esperar(p, () => document.querySelectorAll("#tecnicas-hub .arv-no[data-no]").length > 0);
  await p.waitForTimeout(800);
  await p.screenshot({ path: `${out}/tecnicas-${tag}.png`, fullPage: true });
  const tec = await p.evaluate(() => {
    const vis = (sel) => [...document.querySelectorAll(sel)].filter((e) => e.checkVisibility());
    const painel = document.querySelector("#hub-painel-tecnicas").getBoundingClientRect();
    return {
      nos: vis("#tecnicas-hub .arv-no[data-no]").length,
      deck: document.querySelectorAll("#tecnicas-hub .tec-carta, #tecnicas-hub .tec-mao").length,
      setas: vis("#hub .hub-voltar, #tecnicas-hub .tec-voltar").length,
      abasHeroi: Boolean(document.querySelector("#hub > .hub-barra [role='tablist']")?.checkVisibility()),
      filete: getComputedStyle(document.querySelector("#hub")).borderLeftWidth,
      filtros: document.querySelectorAll("#tecnicas-hub :is(.arv-chip, .arv-busca, .arv-troncos, .arv-galhos, .arv-ferramentas, .arv-resultados, input)").length,
      cobre: Math.abs(painel.left) < 1 && Math.abs(painel.top) < 1 && Math.abs(painel.width - innerWidth) < 1 && Math.abs(painel.height - innerHeight) < 1,
    };
  });
  ok(tec.nos > 0 && !tec.deck && tec.abasHeroi, `${tag}: a Árvore abre (${tec.nos} nós, deck ${tec.deck}) com a barra Mochila, Árvore, Casa e Ficha à vista`);
  if (!celular) ok(tec.filete === "0px", `${tag}: Técnicas também sem linha vertical entre a lista e o painel (borda ${tec.filete})`);
  if (celular) ok(tec.setas === 1, `${tag}: uma seta de voltar só nas Técnicas (${tec.setas})`);
  ok(!tec.filtros && tec.cobre, `${tag}: a teia cobre a janela, sem filtro de Via, de galho nem busca (${tec.filtros})`);
  const aninhadasTec = await p.evaluate(caixasAninhadas, ["#hub-painel-tecnicas"]);
  ok(!aninhadasTec.length, `${tag}: nenhuma caixa dentro de caixa nas Técnicas${aninhadasTec.length ? " (" + aninhadasTec.slice(0, 4).join("; ") + ")" : ""}`);
  // O detalhe: a carta de um nó pronto para aprender (com o botão), inteira, sem caixa dentro de caixa e sem vazar.
  const abriu = await p.evaluate(() => {
    const g = document.querySelector('#tecnicas-hub .arv-no[data-estado="disponivel"]') || document.querySelector("#tecnicas-hub .arv-no[data-no]");
    g?.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    return g ? g.dataset.estado : null;
  });
  await esperar(p, () => document.querySelector("#tecnicas-hub .arv-carta:not([data-vazia]) .arv-carta-acoes"));
  await p.waitForTimeout(400);
  await p.screenshot({ path: `${out}/tecnicas-carta-${tag}.png`, fullPage: true });
  const carta = await p.evaluate(() => {
    const c = document.querySelector("#tecnicas-hub .arv-carta:not([data-vazia])");
    if (!c || !c.checkVisibility()) return null;
    const r = c.getBoundingClientRect();
    const botoes = [...c.querySelectorAll(".arv-carta-acoes button")].filter((b) => b.checkVisibility());
    return {
      botoes: botoes.length,
      semCorte: c.scrollHeight <= c.clientHeight + 1 && botoes.every((b) => { const x = b.getBoundingClientRect(); return x.top >= r.top - 0.5 && x.bottom <= r.bottom + 0.5; }),
      naTela: r.left >= -1 && r.right <= innerWidth + 1,
    };
  });
  const anCarta = await p.evaluate(caixasAninhadas, ["#hub-painel-tecnicas"]);
  const vazaCarta = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  ok(carta && carta.botoes > 0 && carta.semCorte && carta.naTela && vazaCarta <= 0,
    `${tag}: a carta da técnica (nó ${abriu}) abre inteira, com o botão, sem corte e sem vazar (${JSON.stringify(carta)}, vaza ${vazaCarta})`);
  ok(!anCarta.length, `${tag}: carta da técnica sem caixa dentro de caixa${anCarta.length ? " (" + anCarta.slice(0, 4).join("; ") + ")" : ""}`);
  await p.evaluate(() => document.querySelector("#tecnicas-hub .arv-carta-fechar")?.click());
  const vazaTec = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  ok(vazaMochila <= 0 && vazaTec <= 0, `${tag}: nada vaza para o lado (Mochila ${vazaMochila}, Técnicas ${vazaTec})`);
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s)` : "\nTudo certo.");
process.exit(falhas ? 1 : 0);
