// Reteste do ajuste de 10/12/2026, prompt 02: Prova da Guilda com um aviso só, CTA fixo e "Preparar e iniciar".
//   1. Herói sem rank: um botão da Prova por tela. Na tela do herói é o "Fazer a Prova" da faixa da Guilda; a aba
//      Missão só remete a ele (aviso sem botão) e, no computador, o "Próximo passo" da coluna dos heróis sai;
//   2. celular: o "Detalhes" do cartão da missão fica inteiro acima do "Preparar e iniciar" fixo, sem rolar;
//   3. Saga no celular: "Continuar aventura" dentro do "Enquanto isso" com qualquer título (7 do reteste, até 36
//      letras e um maior), e o título numa linha pequena com reticências;
//   4. com uma aventura da mesma missão em andamento (mesmo só com a abertura), o CTA vira "Continuar missão";
//      outra missão continua com "Preparar e iniciar";
//   5. (reteste do staging e53992b · 04) sem aventura da missão, "Preparar e iniciar" confirma que gasta 1 turno com IA;
//      "Continuar missão" não pergunta.
// Repin (22/12, frente checadores-familia). O mundo mudou e cada item mora hoje em outro lugar; nenhuma asserção saiu:
//   - a faixa da Guilda saiu da tela do herói e o próximo passo foi para Aventuras (#368); a Prova virou o cartão de missão
//     do rank E, sem botão "Fazer a Prova" em lugar nenhum (#379, decisão do Erick 21/12 22:04). "Um botão da Prova por
//     tela" vira: nenhum botão/aviso da Prova em Heróis nem na tela do herói, e a Prova uma vez só em Aventuras (o cartão);
//   - a aba Missão do herói (carrossel + "Preparar e iniciar" fixo) virou a janela do detalhe em Aventuras, com as ações no
//     rodapé preso (#357, #306/#322): o CTA é o #prep-iniciar do rodapé ("Continuar" / "Iniciar") e o "Detalhes acima do
//     CTA fixo" vira "o corpo da janela termina acima do rodapé e o CTA está à vista sem rolar";
//   - o "Enquanto isso" da Saga virou o cartão em Aventuras › Em andamento (#306/#322): os 7 títulos entram no cartão, que
//     segura título, herói e botões dentro dele; o título agora quebra linha inteiro (tituloSemQuebra do cartão comum) em vez
//     de uma linha com reticências: a asserção passa a ser "o título não é cortado";
//   - entrada pelo caminho do jogador novo: termo aceito no cadastro, Farol, conclusão do Farol (padrão de
//     checar-aventuras.mjs) e só então a Prova; cada passo conferido contra o servidor.
// Servidor local, modo falso e banco temporário (o mesmo DATABASE_PATH nos dois lados: a conclusão do Farol entra nele):
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm install --no-save --prefix /tmp/pw playwright  (fora do repositório, como no CI)
//   DATABASE_PATH=/tmp/rpg-ci.sqlite NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-prova-aviso.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const BANCO = process.env.DATABASE_PATH || "/tmp/rpg-ci.sqlite";
const out = process.argv[2] || "/tmp/prova-aviso";
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text(); // os turnos respondem em fluxo (SSE): aí só importa o status.
  let dados;
  try { dados = JSON.parse(texto); } catch { return { status: r.status }; }
  // Lista (ex.: GET /api/sagas) continua lista: espalhada num objeto, a contagem daria sempre zero.
  if (Array.isArray(dados)) return Object.assign(dados, { status: r.status });
  return { status: r.status, ...dados };
}
// Semente que não chega aonde deve é falha e para aqui: medir uma tela sem o que ela deveria mostrar seria passe livre.
const semente = (c, m, r) => { ok(c, `semente: ${m}` + (c ? "" : ` (${r ? r.status + " " + (r.codigo || "") + " " + (r.mensagem || r.detail || "") : "sem resposta"})`));
  if (!c) { console.log(`${falhas} falha(s)`); process.exit(1); } };
// Conclusão do Farol (padrão de checar-aventuras.mjs): o narrador falso não fecha missão, então o contador que o motor grava
// ao concluir (conclusoesXp, lido por app/guilda.descobriu_guilda) entra direto no banco do servidor local.
const concluirFarol = (fichaId) => execFileSync("python3", ["-c", `import json, os, sqlite3, sys
if not os.path.exists(sys.argv[1]): sys.exit("banco do servidor não encontrado: " + sys.argv[1] + " (use o mesmo DATABASE_PATH do servidor)")
c = sqlite3.connect(sys.argv[1], timeout=20)
ficha = json.loads(c.execute("SELECT sheet_json FROM characters WHERE id = ?", (sys.argv[2],)).fetchone()[0])
ficha["conclusoesXp"] = {"farol-de-vespera": 1}
c.execute("UPDATE characters SET sheet_json = ? WHERE id = ?", (json.dumps(ficha, ensure_ascii=False), sys.argv[2]))
c.commit()`, BANCO, fichaId], { stdio: "inherit" });
async function heroi(prefixo) {
  const cad = await api("/api/cadastro", { usuario: prefixo + Date.now().toString(36) + Math.floor(Math.random() * 1e4), senha: "senha-de-teste-123", termo: true });
  semente(Boolean(cad.token), `${prefixo}: conta nova com o termo de conduta aceito no cadastro`, cad);
  const f = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, cad.token);
  const id = (f.personagem || f).id || f.id;
  semente(Boolean(id), `${prefixo}: herói criado`, f);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, cad.token);
  return { token: cad.token, id };
}
// Farol aberto e narrado, Prova no portão, Farol concluído e a Prova aberta com a abertura narrada.
async function provaAberta(h, prefixo) {
  const farol = await api("/api/sagas", { personagemId: h.id }, h.token);
  semente(farol.status === 200 && farol.roteiroId === "farol-de-vespera", `${prefixo}: o Farol abre para o herói novo`, farol);
  const ab = await api(`/api/sagas/${farol.id}/turnos`, { abertura: true }, h.token);
  semente(ab.status === 200, `${prefixo}: a abertura do Farol é narrada (termo aceito)`, ab);
  const cedo = await api("/api/sagas", { personagemId: h.id, roteiroId: "prova-da-guilda" }, h.token);
  semente(cedo.status === 409 && cedo.codigo === "rank_insuficiente", `${prefixo}: antes de concluir o Farol, a Prova fica no portão de rank`, cedo);
  concluirFarol(h.id);
  const prova = await api("/api/sagas", { personagemId: h.id, roteiroId: "prova-da-guilda" }, h.token);
  semente(prova.status === 200 && Boolean(prova.id), `${prefixo}: com o Farol concluído, a Prova da Guilda abre`, prova);
  const abP = await api(`/api/sagas/${prova.id}/turnos`, { abertura: true }, h.token);
  semente(abP.status === 200, `${prefixo}: a abertura da Prova é narrada`, abP);
  return prova;
}
// A: a Prova começou e só tem a abertura (o caso do reteste: cada "Preparar e iniciar" criava outra).
const A = await heroi("pva");
await provaAberta(A, "A");
// B: a Prova já foi jogada (um turno): Em andamento oferece "Continuar".
const B = await heroi("pvb");
const provaB = await provaAberta(B, "B");
const turnoB = await api(`/api/sagas/${provaB.id}/turnos`, { texto: "Cumprimento Quitéria e olho o quadro de contratos." }, B.token);
semente(turnoB.status === 200, "B: um turno da Prova jogado", turnoB);
// C: herói novo, nada começado: a primeira missão (o Farol) oferece "Iniciar".
const C = await heroi("pvc");

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
async function pagina(w, h, token) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000); p.setDefaultNavigationTimeout(15000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await entrar(p);
  return { ctx, p };
}
// A entrada termina pousando no saguão (app.js::abrirJogo chama mostrarLobby() por último): agir antes disso deixava o saguão
// cobrir a tela logo depois (padrão de checar-termo-a1.mjs). Nenhum termo por cima: a semente aceitou no cadastro.
async function entrar(p) {
  await p.goto(BASE + "/");
  await p.locator("#lobby").waitFor({ timeout: 15000 }).catch(() => {});
  await p.waitForTimeout(1500);
  await p.evaluate(() => { const d = document.querySelector("#retomar-dialog[open]"); if (d) d.close(); });
  const termo = await p.evaluate(() => Boolean(document.querySelector("dialog.termo[open]")));
  if (termo) ok(false, "o termo de conduta cobre a tela (a semente não passou do termo?)");
}
// Todo botão, link ou aviso da Prova fora do cartão dela (os nomes antigos entram na conta: faixa, aviso e próximo passo).
const provaSolta = (p, raiz) => p.evaluate((raiz) => [...document.querySelectorAll(`${raiz} button, ${raiz} a, ${raiz} .aviso-prova, ${raiz} #guilda-faixa, ${raiz} #proximo-passo`)]
  .filter((x) => x.checkVisibility() && !x.closest('li[data-conteudo="prova-da-guilda"]') && !x.closest("dialog:not([open])")
    && (/Prova/.test(x.textContent) || x.matches(".aviso-prova, #guilda-faixa, #proximo-passo")))
  .map((x) => x.id || x.className || x.textContent.trim().slice(0, 30)), raiz);
// Aventuras: uma visão e um rank abertos (o mesmo caminho de checar-aventuras.mjs).
async function abrirRank(p, vista, rank) {
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent) >= 0
    && document.querySelector("#aventuras-ranks")?.checkVisibility(), null, { timeout: 8000 }).catch(() => {});
  await p.evaluate((v) => document.querySelector("#aventuras-vista-" + v).click(), vista); await p.waitForTimeout(250);
  await p.evaluate((r) => document.querySelector(`#aventuras-ranks [data-rank="${r}"]`).click(), rank);
  await p.waitForFunction(() => document.querySelector("#aventuras-lista > li[data-conteudo]")?.checkVisibility(), null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(300);
}
// A janela do detalhe de uma aventura, aberta pelo "Detalhes" do cartão dela.
async function detalheDe(p, id) {
  await p.evaluate((x) => document.querySelector(`#aventuras-lista > li[data-conteudo="${x}"] .carta-detalhes`)?.click(), id);
  await p.waitForFunction(() => document.querySelector("#aventura-janela")?.open, null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(400);
}
const fecharDetalhe = (p) => p.evaluate(() => document.querySelector("#aventura-janela[open] .fechar-x")?.click()).then(() => p.waitForTimeout(300));
const textoCta = (p) => p.evaluate(() => { const b = document.querySelector("#aventura-janela[open] #prep-iniciar"); return b && b.checkVisibility() ? b.textContent.trim() : ""; });

for (const [w, h] of [[360, 740], [390, 844], [1440, 900]]) {
  const tam = `${w}x${h}`;
  const celular = w < 1024;
  const { ctx, p } = await pagina(w, h, A.token);
  if (!celular) {
    const antes = await provaSolta(p, "#tela-herois");
    ok(antes.length === 0, `${tam} Heróis: nenhum botão nem aviso da Prova fora do cartão dela (#368/#379) (${antes.join(", ") || "nenhum"})`);
  }
  if (celular) {
    const lista = await provaSolta(p, "#tela-herois");
    ok(lista.length === 0, `${tam} lista de heróis: nenhum botão nem aviso da Prova (#368/#379) (${lista.join(", ") || "nenhum"})`);
    await p.evaluate(() => document.querySelector("#tela-herois .card-personagem .ficha-nome").click()); await p.waitForTimeout(600);
  }
  const doHeroi = await provaSolta(p, "#tela-herois");
  ok(doHeroi.length === 0, `${tam} tela do herói: nenhum botão nem aviso da Prova, e sem a faixa da Guilda (#368) (${doHeroi.join(", ") || "nenhum"})`);
  if (!celular) {
    const passo = await p.evaluate(() => [...document.querySelectorAll("#tela-herois *")].some((e) => e.children.length === 0 && e.checkVisibility() && /Próximo passo/i.test(e.textContent)));
    ok(!passo, `${tam} "Próximo passo" fora da coluna dos heróis (mora em Aventuras, #368)`);
  }
  // A Prova uma vez só em Aventuras: o cartão dela no rank E, e nenhum outro botão/aviso da Prova na tela.
  await abrirRank(p, "jogar", "E");
  const m = await p.evaluate(() => ({ cartoes: document.querySelectorAll('#aventuras-lista > li[data-conteudo="prova-da-guilda"]').length,
    acoes: [...document.querySelectorAll('#aventuras-lista > li[data-conteudo="prova-da-guilda"] .carta-acoes button')].map((x) => x.textContent.trim()) }));
  const soltas = await provaSolta(p, "#tela-aventuras");
  ok(m.cartoes === 1 && soltas.length === 0, `${tam} Aventuras › Para jogar › E: a Prova num cartão só e nenhum botão da Prova fora dele (#379) (${m.cartoes} cartão; fora: ${soltas.join(", ") || "nenhum"})`);
  // Prova já começada (só a abertura): o CTA do cartão e o da janela dizem continuar.
  await detalheDe(p, "prova-da-guilda");
  const cta = await textoCta(p);
  ok(m.acoes[0] === "Continuar" && cta === "Continuar", `${tam} Prova já começada (só a abertura): o CTA diz "${cta}" na janela e "${m.acoes[0]}" no cartão (era "Continuar missão")`);
  const j = await p.evaluate(() => {
    const d = document.querySelector("#aventura-janela[open]");
    const caixa = (e) => { if (!e || !e.checkVisibility()) return null; const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, left: r.left, right: r.right }; };
    return { corpo: caixa(d && d.querySelector(".aventura-janela-corpo")), rodape: caixa(d && d.querySelector(".aventura-janela-rodape")),
      cta: caixa(d && d.querySelector("#prep-iniciar")), ih: innerHeight, iw: innerWidth };
  });
  if (celular) {
    ok(j.corpo && j.rodape && j.cta && j.corpo.bottom <= j.rodape.top + 0.5 && j.cta.top >= 0 && j.cta.bottom <= j.ih + 0.5 && j.cta.left >= 0 && j.cta.right <= j.iw + 0.5,
      `${tam} janela da Prova: o corpo termina (y=${j.corpo ? Math.round(j.corpo.bottom) : "?"}) acima do rodapé preso (y=${j.rodape ? Math.round(j.rodape.top) : "?"}) e o CTA está inteiro à vista sem rolar (y=${j.cta ? Math.round(j.cta.top) + "–" + Math.round(j.cta.bottom) : "?"} de ${j.ih})`);
  }
  await p.screenshot({ path: `${out}/missao-${tam}.png` });
  await fecharDetalhe(p);
  await ctx.close();
  // Outra missão (não começada): "Iniciar" (era "Preparar e iniciar"). Para o herói novo, é a primeira missão, o Farol.
  const novo = await pagina(w, h, C.token);
  await abrirRank(novo.p, "jogar", "E");
  await detalheDe(novo.p, "farol-de-vespera");
  const outra = await textoCta(novo.p);
  ok(outra === "Iniciar", `${tam} outra missão, sem aventura: "${outra}"`);
  await novo.ctx.close();
}

// Reteste do staging e53992b · 04, item 3: sem aventura da missão, "Iniciar" sempre confirma ("Começar agora? Isso gasta 1
// turno com IA"), também na segunda missão; "Agora não" não cria aventura; "Continuar" nunca pergunta.
{
  // A contagem só vale com a lista de verdade: resposta que não é lista é falha e para (senão "não cria" passaria por acaso).
  const sagas = async (t) => { const l = await api("/api/sagas", null, t);
    if (!Array.isArray(l) && !Array.isArray(l.sagas)) semente(false, "GET /api/sagas devolve a lista de aventuras", l);
    return Array.isArray(l) ? l.length : l.sagas.length; };
  const confirmacao = (p) => p.evaluate(() => { const d = document.querySelector("#confirmar-titulo")?.closest("dialog[open]");
    return d ? { titulo: d.querySelector("#confirmar-titulo").textContent, texto: d.querySelector("#confirmar-texto").textContent } : null; });
  const jogarMesmoAssim = (p) => p.evaluate(() => { const d = document.querySelector("#jogar-aviso-deck[open]"); if (d) d.querySelector("[data-jogar-assim]").click(); });
  const clicar = async (p) => { await p.evaluate(() => document.querySelector("#aventura-janela[open] #prep-iniciar").click()); await p.waitForTimeout(500); await jogarMesmoAssim(p); await p.waitForTimeout(500); };
  let { ctx, p } = await pagina(1440, 900, C.token);
  await abrirRank(p, "jogar", "E");
  await detalheDe(p, "farol-de-vespera");
  const rotulo = await textoCta(p);
  const antes = await sagas(C.token);
  await clicar(p);
  const c1 = await confirmacao(p);
  ok(rotulo === "Iniciar" && c1 && c1.titulo === "Começar agora?" && /1 turno com IA/.test(c1.texto),
    `1440x900 "${rotulo}" confirma ("${c1 ? c1.titulo + " " + c1.texto : "sem confirmação"}")`);
  // Polimento (reteste 14c5fb7): com limite de turnos, a confirmação diz quantos restam hoje, como o HUD.
  const hud = await p.evaluate(() => document.querySelector("#hud-turnos-valor")?.textContent || "");
  const [usadosHud, limiteHud] = hud.split("/").map(Number);
  const resta = limiteHud ? limiteHud - usadosHud : null;
  const esperado = !limiteHud ? "" : resta === 0 ? `Não restam turnos hoje (0 de ${limiteHud})`
    : resta === 1 ? `Resta 1 de ${limiteHud} turno hoje` : `Restam ${resta} de ${limiteHud} turnos hoje`;
  ok(c1 && (esperado ? c1.texto.includes(esperado) : !/Resta/.test(c1.texto)), `1440x900 a confirmação diz quantos turnos restam (HUD ${hud}): "${c1 ? c1.texto : "?"}"`);
  await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="nao"]')?.click()); await p.waitForTimeout(600);
  ok((await sagas(C.token)) === antes, `1440x900 "Agora não" não cria aventura`);
  await clicar(p);
  await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click()); await p.waitForTimeout(2500);
  ok((await sagas(C.token)) === antes + 1, `1440x900 "Começar a aventura" cria a aventura`);
  // Outra missão, no mesmo aparelho: pergunta de novo. Com o Farol concluído, a seguinte é a Prova (portão do jogador novo).
  concluirFarol(C.id);
  await entrar(p);
  await abrirRank(p, "jogar", "E");
  await detalheDe(p, "prova-da-guilda");
  const antes2 = await sagas(C.token);
  const r2 = await textoCta(p);
  let pergunta = null;
  if (r2 === "Iniciar") {
    await clicar(p);
    pergunta = Boolean(await confirmacao(p));
    await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click()); await p.waitForTimeout(2500);
    pergunta = pergunta && (await sagas(C.token)) === antes2 + 1;
  }
  ok(pergunta === true, `1440x900 outra missão ("${r2}" na Prova): "Iniciar" pergunta de novo e, confirmado, cria a aventura`);
  await ctx.close();
  // "Continuar" (aparelho novo, nunca confirmou): não pergunta.
  ({ ctx, p } = await pagina(1440, 900, A.token));
  await abrirRank(p, "jogar", "E");
  await detalheDe(p, "prova-da-guilda");
  const cont = await textoCta(p);
  await p.evaluate(() => document.querySelector("#aventura-janela[open] #prep-iniciar")?.click()); await p.waitForTimeout(800);
  ok(cont === "Continuar" && !(await confirmacao(p)), `1440x900 "${cont}" não pede confirmação`);
  await ctx.close();
}

// Reteste do staging (e53992b): o botão "Continuar" vazava do "Enquanto isso" a partir de ~24 letras em 360 px.
// Os 7 títulos medidos no reteste, do menor ao maior do catálogo (36 letras). Repin: o cartão da Prova em Em andamento.
const TITULOS = ["A Prova da Guilda II", "As Seis Eras de Véspera", "A Cicatriz do Multiverso", "O Herdeiro da Areia Lenta",
  "O naufrágio do Corvo-Marinho", "Os coelhos-de-tinta do Horto Borrado", "A Prova da Guilda do Arremate e o relicário perdido nas engrenagens do Metrônomo"];
for (const [w, h] of [[360, 740], [390, 844], [1440, 900]]) {
  const tam = `${w}x${h}`;
  const { ctx, p } = await pagina(w, h, B.token);
  await abrirRank(p, "andamento", "E");
  if (w >= 1024) {
    const g = await p.evaluate(() => { const li = document.querySelector('#aventuras-lista > li[data-conteudo="prova-da-guilda"]');
      return { saga: Boolean(document.querySelector("#saga-mais")?.checkVisibility()), cartao: Boolean(li?.checkVisibility()),
        acao: li ? [...li.querySelectorAll(".carta-acoes button")].map((x) => x.textContent.trim())[0] : "" }; });
    ok(!g.saga && g.cartao && g.acao === "Continuar", `${tam} Em andamento: sem o "Enquanto isso", a Prova é um cartão da grade com "${g.acao}"`);
    await ctx.close();
    continue;
  }
  for (const titulo of TITULOS) {
    const s = await p.evaluate((t) => {
      const li = document.querySelector('#aventuras-lista > li[data-conteudo="prova-da-guilda"]');
      const carta = li && li.querySelector(".carta-carrossel");
      const bt = carta && carta.querySelector(".carta-acoes .carta-acao");
      if (!bt || !bt.checkVisibility()) return null;
      const h3 = carta.querySelector(".carta-titulo");
      h3.textContent = t;
      const corpo = carta.querySelector(".carta-corpo");
      const rb = corpo.getBoundingClientRect(), cs = getComputedStyle(corpo);
      const dentro = { left: rb.left + parseFloat(cs.paddingLeft) - 0.5, right: rb.right - parseFloat(cs.paddingRight) + 0.5 };
      const cabe = (e) => { const r = e.getBoundingClientRect(); return r.left >= dentro.left && r.right <= dentro.right; };
      const outros = [...carta.querySelectorAll(".carta-acoes > button")].filter((x) => x !== bt && x.checkVisibility());
      const antes = carta.querySelector(".carta-antes");
      // O nome do herói aparece inteiro na linha de cima do título (não some atrás de corte nenhum).
      const no = antes && antes.firstChild, i = no && no.textContent ? no.textContent.indexOf("Taro") : -1;
      let heroi = false;
      if (i >= 0) { const rh = document.createRange(); rh.setStart(no, i); rh.setEnd(no, i + 4); const r = rh.getBoundingClientRect(); heroi = r.width > 0 && cabe({ getBoundingClientRect: () => r }); }
      return { botao: cabe(bt), outros: outros.length > 0 && outros.every(cabe), titulo: cabe(h3) && h3.scrollWidth <= h3.clientWidth + 1,
        textos: [...corpo.querySelectorAll("p, h3")].filter((x) => x.checkVisibility()).every(cabe), bloco: corpo.scrollWidth <= corpo.clientWidth + 1,
        sw: document.documentElement.scrollWidth, rotulo: bt.textContent.trim(), nomes: outros.map((x) => x.textContent.trim()), heroi,
        cortado: getComputedStyle(h3).textOverflow === "ellipsis" && h3.scrollWidth > h3.clientWidth + 1, alvo: Math.round(bt.getBoundingClientRect().height) };
    }, titulo);
    ok(s && s.botao && s.outros && s.textos && s.bloco && s.sw <= w,
      `${tam} Em andamento, "${titulo}" (${titulo.length} letras): "${s ? s.rotulo : "?"}" e ${s ? s.nomes.join("/") : "?"} dentro do cartão, sem rolagem`);
    ok(s && s.titulo && !s.cortado && s.heroi && s.alvo >= 44, `${tam} Em andamento, "${titulo.slice(0, 20)}…": o título inteiro, sem corte, e "Taro" à vista (botão de ${s ? s.alvo : "?"}px)`);
  }
  await p.evaluate(() => document.querySelector('#aventuras-lista > li[data-conteudo="prova-da-guilda"]').scrollIntoView({ block: "center" })); await p.waitForTimeout(300);
  await p.screenshot({ path: `${out}/andamento-${tam}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
