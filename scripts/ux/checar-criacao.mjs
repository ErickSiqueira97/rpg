// UX-2: conferência da criação de personagem num Chrome de verdade, em 1920×1000, 768×1024, 412×892
// e 360×640. Prova o que o pytest não alcança: as 5 etapas sem rolagem horizontal, rodapé à vista,
// cartões com alvo de toque, stepper de 48 px, "Ver contas" fechado e o caminho rápido (nome com
// "Gerar", arquétipo, classe e "Criar herói") criando a ficha de verdade. Não roda no pytest.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-criacao.mjs [pasta-de-capturas]
// Cria uma conta nova por tamanho. Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ux-criacao"; fs.mkdirSync(out, { recursive: true });
const TAMANHOS = [[1920, 1000], [768, 1024], [412, 892], [360, 640]];
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

async function conta() {
  const r = await fetch(BASE + "/api/cadastro", { method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ usuario: "criar" + Date.now().toString(36) + Math.floor(Math.random() * 1e4), senha: "senha-de-teste-123" }) });
  return (await r.json()).token;
}

for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, await conta());
  const p = await ctx.newPage(); p.setDefaultTimeout(6000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1200);
  await p.evaluate(() => document.querySelector("#abrir-ficha").click()); await p.waitForTimeout(1500);

  const medir = () => p.evaluate(() => {
    const vis = (sel) => { const el = document.querySelector(sel); if (!el || el.hidden) return false;
      const r = el.getBoundingClientRect(); return r.width > 0 && r.top >= 0 && r.bottom <= innerHeight + 1; };
    return { sw: document.documentElement.scrollWidth, vw: innerWidth,
      dlg: Math.round(document.querySelector("#ficha-dialog").getBoundingClientRect().width),
      continuar: vis("#confirmar-ficha"), rapido: vis("#criar-rapido") };
  });

  // Etapa I: três decisões e "Criar herói" à vista.
  let m = await medir();
  ok(m.sw <= m.vw, `${tam} etapa I sem rolagem horizontal (${m.sw} ≤ ${m.vw})`);
  ok(m.rapido && m.continuar, `${tam} etapa I com "Criar herói" e "Detalhar" no rodapé à vista`);
  const n = await p.evaluate(() => ({
    arquetipos: document.querySelectorAll("#arquetipos-rapidos .arquetipo-cartao").length,
    classes: document.querySelectorAll("#classe-rapida .classe-cartao").length,
    personalizarFechado: !document.querySelector("details.personalizar").open,
    menorCartao: Math.min(...[...document.querySelectorAll(".arquetipo-cartao, .classe-cartao")].map((el) => el.getBoundingClientRect().height)),
  }));
  ok(n.arquetipos >= 8 && n.classes === 15, `${tam} ${n.arquetipos} arquétipos e ${n.classes} classes em cartões`);
  ok(n.personalizarFechado, `${tam} "Personalizar" começa fechado`);
  ok(n.menorCartao >= 44, `${tam} cartões da etapa I com ≥ 44 px de altura (${Math.round(n.menorCartao)})`);
  await p.screenshot({ path: `${out}/etapa1-${tam}.png` });

  for (const etapa of [2, 3, 4, 5]) {
    await p.evaluate((e) => irPara(e, false), etapa); await p.waitForTimeout(1000);
    m = await medir();
    ok(m.sw <= m.vw && m.continuar, `${tam} etapa ${etapa}: sem rolagem horizontal e "${etapa === 5 ? "Criar herói" : "Continuar"}" à vista`);
    if (etapa === 2) {
      const c = await p.evaluate(() => {
        const cartoes = [...document.querySelectorAll('[data-picker-for="raca"] .catalog-option')];
        return { n: cartoes.length, menor: Math.min(...cartoes.map((el) => el.getBoundingClientRect().height)),
          atual: document.querySelectorAll('[data-picker-for="raca"] .catalog-option-atual').length };
      });
      ok(c.n >= 19 && c.atual === 1 && c.menor >= 44, `${tam} raças em ${c.n} cartões (1 escolhido, ≥ 44 px)`);
      // Tocar no meio do cartão escolhe (o botão cobre o cartão).
      // (no celular a fileira rola de lado: traz o cartão para a vista antes, como o dedo faria; o toque
      // no título cai no botão que cobre o cartão, por isso o force)
      const cartao = p.locator('[data-picker-for="raca"] .catalog-option[data-value="rochoso"] h4');
      await cartao.scrollIntoViewIfNeeded(); await cartao.click({ force: true }); await p.waitForTimeout(300);
      ok(await p.inputValue("#raca") === "rochoso", `${tam} tocar no cartão escolhe a raça`);
    }
    if (etapa === 3) {
      const d = await p.evaluate(() => [...document.querySelectorAll('[data-picker-for="classe"] .catalog-option p')].filter((el) => el.textContent.trim()).length);
      ok(d === 15, `${tam} as 15 classes trazem descrição no cartão`);
    }
    if (etapa === 4) {
      const s = await p.evaluate(() => ({
        menor: Math.min(...[...document.querySelectorAll("#ficha [data-step]")].map((el) => Math.min(el.getBoundingClientRect().width, el.getBoundingClientRect().height))),
        tabela: !!document.querySelector("#atributos-resultado table"),
        totais: [...document.querySelectorAll(".atributo-total strong")].filter((el) => el.textContent).length,
        combate: document.querySelectorAll("#atributos-resultado .resultado-combate li").length,
      }));
      ok(s.menor >= 47.5, `${tam} stepper de atributos com 48 px (${Math.round(s.menor)})`);
      ok(!s.tabela && s.totais === 6 && s.combate === 3, `${tam} sem tabela repetida: 6 totais na linha e PV/CA/iniciativa ao vivo`);
    }
    if (etapa === 5) {
      const r = await p.evaluate(() => ({ aberto: document.querySelector("#quero-revisao").open,
        chips: document.querySelectorAll("#revisao-ficha .revisao-chips li").length,
        grade: document.querySelectorAll("#revisao-ficha .grade-atributos li").length,
        lateral: getComputedStyle(document.querySelector(".criacao-resumo")).display }));
      ok(!r.aberto, `${tam} "Ver contas" (Números e suas fontes) fechado na revisão`);
      ok(r.chips === 3 && r.grade === 6, `${tam} revisão em um cartão: 3 chips e 6 atributos`);
      ok(r.lateral === "none", `${tam} resumo lateral não repete a revisão`);
      const k = await p.evaluate(() => [...document.querySelectorAll("#revisao-ficha .kit-pecas:not(.arma-inicial) select")]
        .map((el) => el.getBoundingClientRect().height));
      ok(k.length === 3 && Math.min(...k) >= 44, `${tam} revisão com fonte, habilidade e técnica editáveis (≥ 44 px)`);
      const arma = await p.evaluate(() => { const el = document.querySelector("#arma-inicial");
        return el ? { h: el.getBoundingClientRect().height, n: el.options.length } : null; });
      ok(arma && arma.h >= 44 && arma.n >= 2, `${tam} revisão com a arma inicial escolhível (≥ 44 px)`);
    }
    await p.screenshot({ path: `${out}/etapa${etapa}-${tam}.png` });
  }

  // Caminho rápido: nome (Gerar), arquétipo, classe e "Criar herói" a partir da etapa I.
  await p.evaluate(() => irPara(1, false)); await p.waitForTimeout(300);
  await p.click("#criar-rapido"); await p.waitForTimeout(300);
  ok(await p.isVisible("#nome-erro"), `${tam} "Criar herói" sem nome mostra o aviso e não cria`);
  // "Gerar" nunca apaga nome digitado: mostra a sugestão ao lado e só troca no toque.
  await p.fill("#nome", "Mateus");
  await p.click("#gerar-nome"); await p.waitForTimeout(150);
  ok(await p.inputValue("#nome") === "Mateus" && await p.isVisible("#nome-sugestao"), `${tam} "Gerar" não troca nome digitado`);
  await p.click("#nome-sugestao-usar"); await p.waitForTimeout(150);
  const nome = await p.inputValue("#nome");
  ok(nome !== "Mateus" && !(await p.isVisible("#nome-sugestao")), `${tam} tocar na sugestão troca o nome`);
  // Idade obrigatória antes de criar.
  await p.fill("#idade", "");
  await p.click("#criar-rapido"); await p.waitForTimeout(300);
  ok(await p.isVisible("#idade-erro"), `${tam} "Criar herói" sem idade mostra o aviso e não cria`);
  await p.fill("#idade", "19");
  await p.click('#arquetipos-rapidos [data-arquetipo="arqueiro"]'); await p.waitForTimeout(1200);
  ok(await p.inputValue("#classe") === "cacador", `${tam} o cartão "Arqueiro" escolhe a classe Caçador`);
  await p.click('#classe-rapida [data-classe="sombra"]'); await p.waitForTimeout(400);
  const attrs = await p.evaluate(() => atributos());
  ok(Math.max(...Object.values(attrs)) === attrs.agilidade, `${tam} trocar para Sombra leva o maior valor para Agilidade`);
  await p.click("#criar-rapido"); await p.waitForTimeout(2500);
  const criado = await p.evaluate(async (nome) => {
    const lista = await api("/api/personagens");
    const fichas = Array.isArray(lista) ? lista : (lista.personagens || []);
    return { fechado: !document.querySelector("#ficha-dialog").open, achou: fichas.some((f) => f.nome === nome) };
  }, nome);
  ok(criado.fechado && criado.achou, `${tam} "Criar herói" em 3 decisões criou "${nome}"`);
  await p.screenshot({ path: `${out}/criado-${tam}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "Tudo certo.");
process.exit(falhas ? 1 : 0);
