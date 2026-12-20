// Fase 4.1 (Unificação): o painel Aventuras no CI. Em 360×640, 412×892 e 1366×768 confere:
//   - as três vistas (Para jogar, Em andamento, Histórico) e que Em andamento mostra a aventura começada;
//   - as portas: a contagem de Missões e de Guilda bate com os cartões do catálogo filtrado; Sagas esconde a
//     preparação e mostra as sagas e as campanhas em grupo (com o selo "Campanha"); "Tudo ×" volta;
//   - "Preparar e iniciar" a partir de Aventuras cria a aventura e abre a mesa;
//   - a aba Saga, a aba Missão do herói e a aba Campanha (Fase 4.2+4.4) não existem mais;
//   - "Abrir mesa" numa missão leva ao saguão de 8 assentos, em linhas cheias; a mesa aparece em Em andamento, e
//     quem entrou com o código joga a rodada;
//   - nenhuma caixa dentro de caixa no painel (regra 10): nenhum elemento com borda nos quatro lados dentro de outro
//     com borda nos quatro lados, fora o miolo do cartão do carrossel (componente comum, fora desta fase) e os
//     controles (botão, campo, seletor), que são folhas e não contêineres;
//   - Histórico com concluídas no mesmo desenho de Em andamento, e o Livro dos Achados rolando até o último item;
//   - nada vaza para o lado e não há erro de JavaScript. Guarda as capturas na pasta pedida.
// Servidor local, modo falso (nenhum turno de IA real) e banco temporário:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
//   node scripts/ux/checar-aventuras.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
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
  await p.waitForFunction(() => /\d/.test(document.querySelector('[data-conta="missoes"]')?.textContent || ""), null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(800);
  const vistas = await p.evaluate(() => ["jogar", "andamento", "historico"].map((v) => Boolean(document.querySelector("#aventuras-vista-" + v))));
  ok(vistas.every(Boolean), `${tag}: as três vistas (Para jogar, Em andamento, Histórico)`);
  ok(await p.evaluate(() => document.querySelector("#aventuras-portas").checkVisibility() && document.querySelector("#aventuras-heroi").checkVisibility()),
    `${tag}: Para jogar mostra a linha do herói e as portas`);
  await p.screenshot({ path: `${out}/para-jogar-${tag}.png` });

  // Portas Missões e Guilda: a contagem da porta é o número de cartões do catálogo filtrado.
  for (const porta of ["missoes", "guilda"]) {
    await p.evaluate((porta) => document.querySelector(`.aventura-porta[data-porta="${porta}"]`).click(), porta); await p.waitForTimeout(600);
    const r = await p.evaluate((porta) => ({
      conta: parseInt(document.querySelector(`[data-conta="${porta}"]`).textContent, 10),
      cartoes: document.querySelectorAll("#prep-catalogo .carrossel-item").length,
      prep: document.querySelector("#aventuras-preparar").checkVisibility(),
      sagas: document.querySelector("#aventuras-sagas").checkVisibility(),
      chip: document.querySelector("#aventuras-filtro").checkVisibility(),
    }), porta);
    ok(r.conta > 0 && r.conta === r.cartoes && r.prep && !r.sagas && r.chip,
      `${tag} porta ${porta}: ${r.cartoes} cartões = contagem ${r.conta}, só a preparação à vista, com o chip do filtro`);
    await p.screenshot({ path: `${out}/porta-${porta}-${tag}.png` });
  }
  await p.evaluate(() => document.querySelector('.aventura-porta[data-porta="sagas"]').click()); await p.waitForTimeout(900);
  const s = await p.evaluate(() => ({
    prep: document.querySelector("#aventuras-preparar").checkVisibility(),
    sagas: document.querySelectorAll("#saga-lista .carrossel-item").length,
    campanhas: document.querySelectorAll("#aventuras-campanhas .carta-campanha").length,
    selo: [...document.querySelectorAll("#aventuras-campanhas .carta-campanha")].every((c) => /^Campanha/.test(c.querySelector(".carta-antes")?.textContent || "")),
  }));
  const caminhos = await p.evaluate(() => [...document.querySelectorAll("#aventuras-campanhas .carta-campanha")].every((c) => c.querySelector(".carta-detalhes")));
  ok(caminhos, `${tag} porta Sagas: toda campanha tem Detalhes`);
  await p.evaluate(() => document.querySelector("#aventuras-campanhas .carta-detalhes").click()); await p.waitForTimeout(300);
  ok(await p.evaluate(() => document.querySelectorAll("#campanha-detalhe .saga-ato").length > 0), `${tag} porta Sagas: Detalhes mostra as noites da campanha`);
  ok(!s.prep && s.sagas > 0 && s.campanhas > 0 && s.selo, `${tag} porta Sagas: ${s.sagas} sagas e ${s.campanhas} campanhas com o selo, sem a preparação`);
  await p.screenshot({ path: `${out}/porta-sagas-${tag}.png` });
  await p.evaluate(() => document.querySelector("#aventuras-filtro-limpar").click()); await p.waitForTimeout(600);
  ok(await p.evaluate(() => document.querySelector("#aventuras-painel-jogar").dataset.porta === "tudo"
    && document.querySelector("#aventuras-preparar").checkVisibility() && document.querySelector("#aventuras-sagas").checkVisibility()),
  `${tag}: "Tudo ×" volta a mostrar missões e sagas`);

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
  ok(await p.evaluate(() => Boolean(document.querySelector("#aventuras .carta-carrossel")?.checkVisibility())
    && parseInt(document.querySelector("#aventuras-andamento-conta").textContent, 10) >= 1), `${tag}: Em andamento mostra a aventura começada, com a contagem`);
  await p.screenshot({ path: `${out}/em-andamento-${tag}.png` });
  await p.evaluate(() => document.querySelector("#aventuras-vista-historico").click()); await p.waitForTimeout(500);
  ok(await p.evaluate(() => document.querySelector("#historico-vazio").checkVisibility()), `${tag}: Histórico sem concluídas diz o que vai aparecer ali`);
  await p.screenshot({ path: `${out}/historico-${tag}.png` });

  // Relato do Wendel: com 1 ou 3 concluídas, o Histórico tem o mesmo desenho de Em andamento. O estado "concluida" é
  // só desenhado aqui (nada muda no servidor); carregarSagas() devolve a tela ao que o servidor diz.
  for (const n of [1, 3]) {
    const m = await p.evaluate((n) => {
      const base = sagasLista.find((s) => !s.vazia);
      const lista = (estado) => Array.from({ length: n }, (_, i) => ({ ...base, id: base.id + "-" + i, objetivoStatus: estado }));
      const medir = (id) => {
        const c = document.querySelector(id + " .carrossel-item[data-atual] .carta-carrossel").getBoundingClientRect();
        return { carta: c.width, esq: c.left, dir: document.documentElement.clientWidth - c.right };
      };
      renderizarAventuras(lista("ativa"));
      document.querySelector("#aventuras-vista-andamento").click();
      const andamento = medir("#aventuras");
      renderizarAventuras(lista("concluida"));
      document.querySelector("#aventuras-vista-historico").click();
      return { andamento, historico: medir("#aventuras-historico") };
    }, n);
    ok(Math.abs(m.historico.carta - m.andamento.carta) <= 1,
      `${tag}: Histórico com ${n}: cartão da largura do de Em andamento (${Math.round(m.historico.carta)} e ${Math.round(m.andamento.carta)})`);
    if (n === 1) ok(Math.abs(m.historico.esq - m.historico.dir) <= 2, `${tag}: Histórico com 1 fica centrado (${Math.round(m.historico.esq)} e ${Math.round(m.historico.dir)})`);
    await p.waitForTimeout(300);
    await p.screenshot({ path: `${out}/historico-${n}-concluidas-${tag}.png` });
  }
  await p.evaluate(() => carregarSagas()); await p.waitForTimeout(400);

  // Relato do Wendel: o Livro dos Achados rola até o último item, com o cabeçalho preso e o detalhe à vista.
  await p.evaluate(() => document.querySelector("#hub-achados").click());
  await p.waitForSelector("#achados-dialog[open] .inv-celula"); await p.waitForTimeout(300);
  await p.mouse.move(w / 2, h / 2);
  for (let i = 0; i < 30; i++) await p.mouse.wheel(0, 600);
  await p.waitForTimeout(400);
  const livro = await p.evaluate(() => {
    const d = document.querySelector("#achados-dialog"), corpo = d.querySelector(".achados-corpo");
    const r = (e) => e.getBoundingClientRect(), itens = [...d.querySelectorAll(".inv-celula")], x = r(d.querySelector(".fechar-x"));
    return { total: itens.length, ultimo: r(itens.at(-1)).bottom, fundo: r(d).bottom,
      preso: x.top >= r(d).top && x.bottom <= r(corpo).top + 1, lado: corpo.scrollWidth - corpo.clientWidth };
  });
  ok(livro.total === 105 && livro.ultimo <= livro.fundo && livro.preso && livro.lado <= 0,
    `${tag}: Livro dos Achados rola até o último dos ${livro.total} (${Math.round(livro.ultimo)} ≤ ${Math.round(livro.fundo)}), com o "×" preso em cima`);
  await p.screenshot({ path: `${out}/livro-fim-${tag}.png` });
  await p.evaluate(() => document.querySelectorAll("#achados-dialog .inv-celula")[40].click()); await p.waitForTimeout(300);
  ok(await p.evaluate(() => {
    const a = document.querySelector("#achados-dialog .achados-detalhe").getBoundingClientRect(), d = document.querySelector("#achados-dialog").getBoundingClientRect();
    return a.height > 0 && a.top >= d.top && a.bottom <= d.bottom + 1;
  }), `${tag}: o detalhe de um achado aparece inteiro na janela`);
  await p.click("#achados-dialog .loja-cabecalho .fechar-x");
  ok(await p.evaluate(() => !document.querySelector("#achados-dialog").open), `${tag}: o "×" fecha o Livro`);

  const largura = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
  ok(largura[0] <= largura[1] + 1, `${tag}: nada vaza para o lado (${largura[0]} ≤ ${largura[1]})`);

  // "Preparar e iniciar" a partir de Aventuras (só numa largura, porque cria uma aventura).
  if (w === 412) {
    const antes = await contarSagas(token);
    await p.evaluate(() => document.querySelector("#aventuras-vista-jogar").click());
    await p.evaluate(() => document.querySelector('.aventura-porta[data-porta="guilda"]').click()); await p.waitForTimeout(600);
    await p.evaluate(() => document.querySelector("#prep-iniciar").click()); await p.waitForTimeout(600);
    await p.evaluate(() => { const d = document.querySelector("#jogar-aviso-deck[open]"); if (d) d.querySelector("[data-jogar-assim]").click(); });
    await p.waitForTimeout(400);
    await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click()); await p.waitForTimeout(2500);
    const depois = await contarSagas(token);
    ok(depois === antes + 1 && await p.evaluate(() => document.querySelector("#jogo")?.checkVisibility()),
      `${tag}: "Preparar e iniciar" em Aventuras cria a aventura (${antes} → ${depois}) e abre a mesa`);
  }
  // Fase 4.2+4.4: a mesa de uma missão, da porta ao saguão e à primeira rodada.
  {
    await p.evaluate(() => mostrarLobby()); await p.waitForTimeout(600);
    await p.evaluate(() => irParaAventuras("missoes")); await p.waitForTimeout(1200);
    const acao = await p.evaluate(() => { const r = (q) => document.querySelector(q).getBoundingClientRect();
      const a = r("#prep-iniciar"), b = r("#prep-mesa"); return { vis: document.querySelector("#prep-mesa").checkVisibility(), dif: Math.abs(a.height - b.height) + Math.abs(a.top - b.top), alvo: b.height }; });
    ok(acao.vis && acao.alvo >= 36 && acao.dif <= 2, `${tag}: "Abrir mesa" ao lado de "Preparar e iniciar", da mesma altura (${acao.alvo}px)`);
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
      linhas: document.querySelectorAll("#grupo-lista .mesa-linha").length, codigo: document.querySelector("#amigos-codigo-form").checkVisibility() }));
    ok(volta.andamento === "true" && volta.linhas >= 1 && volta.codigo, `${tag}: voltar da mesa cai em Em andamento, com a mesa e o código (${volta.linhas})`);
    await p.evaluate(() => document.querySelector("#aventuras-mesas").scrollIntoView()); await p.waitForTimeout(300);
    await p.screenshot({ path: `${out}/mesas-${tag}.png` });
    await api(`/api/grupos/${sala.id}/sair`, {}, amigo.token);
    await api(`/api/grupos/${sala.id}/sair`, {}, token);
  }
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s).` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
