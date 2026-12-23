// Fase D2 (design): mede o lobby, o hub, a Mochila e a criação em 360×640 e 412×892 e falha se achar
// dois botões do mesmo grupo com alturas diferentes, texto cortado com reticências ou que sai da tela,
// ou margens laterais desiguais.
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-d2.mjs [pasta-de-capturas] [360x640,412x892]
import { chromium } from "playwright-core";
import fs from "node:fs";
const out = process.argv[2] || "/tmp/ux-d2";
const tamanhos = (process.argv[3] || "360x640,412x892").split(",").map((t) => t.split("x").map(Number));
const BASE = process.env.BASE || "http://127.0.0.1:8765";
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  return r.json().catch(() => ({}));
}
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
let falhas = 0;
const falha = (onde, texto) => { falhas++; console.log("FALHA " + onde + ": " + texto); };

// Medidas que valem para qualquer tela, rodadas dentro da página.
function medir({ grupos, raiz }) {
  const r = (el) => el.getBoundingClientRect();
  const visivel = (el) => el && el.checkVisibility() && r(el).width > 0;
  const achados = [];
  for (const [nome, seletores] of Object.entries(grupos)) {
    const els = seletores.map((s) => document.querySelector(s)).filter(visivel);
    if (els.length !== seletores.length) { achados.push(`${nome}: ${seletores.length - els.length} elemento(s) não aparecem`); continue; }
    const alturas = els.map((e) => Math.round(r(e).height));
    if (Math.max(...alturas) - Math.min(...alturas) > 1) achados.push(`${nome}: alturas diferentes (${alturas.join(", ")})`);
    const fontes = new Set(els.map((e) => getComputedStyle(e).fontFamily));
    if (fontes.size > 1) achados.push(`${nome}: fontes diferentes`);
  }
  // Texto cortado: reticências, ou um texto que não cabe na própria caixa e está escondido.
  document.querySelectorAll(raiz + " *").forEach((el) => {
    if (!visivel(el) || !el.textContent.trim() || el.closest(".visually-hidden, [aria-hidden=true]")) return;
    const cs = getComputedStyle(el);
    if (cs.position === "absolute" && r(el).width <= 2) return; // rótulo só para leitor de tela
    const corta = cs.overflow !== "visible" || cs.overflowX !== "visible";
    if (cs.textOverflow === "ellipsis" && el.scrollWidth > el.clientWidth + 1) achados.push("reticências: " + el.textContent.trim().slice(0, 40));
    else if (corta && el.children.length === 0 && (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 2)
      && !/(auto|scroll)/.test(cs.overflowX + cs.overflowY)) achados.push("texto cortado: " + el.textContent.trim().slice(0, 40));
  });
  // Nada sai pela borda da tela (fora das fileiras que rolam de lado, que esmaecem a borda).
  const largura = document.documentElement.clientWidth;
  document.querySelectorAll(raiz + " button, " + raiz + " a, " + raiz + " h1, " + raiz + " h2, " + raiz + " h3").forEach((el) => {
    if (!visivel(el) || el.closest(".arquetipos-rapidos, .classe-rapida, .carrossel, .lobby-nav, .inv-palco")) return;
    const q = r(el);
    if (q.right > largura + 0.5 || q.left < -0.5) achados.push(`sai da tela: "${el.textContent.trim().slice(0, 30)}" (${Math.round(q.left)}..${Math.round(q.right)} de ${largura})`);
  });
  return achados;
}

for (const [w, h] of tamanhos) {
  const onde = w + "x" + h;
  // 1. Lobby com herói (nome de usuário comprido), hub, Mochila.
  const { token } = await api("/api/cadastro", { usuario: "d2_" + Date.now().toString(36) + "_comprido", senha: "senha-de-teste-123" });
  await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: true, hasTouch: true });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage();
  const erros = [];
  p.on("pageerror", (e) => erros.push(String(e)));
  await p.goto(BASE + "/"); await p.waitForTimeout(2000);
  const grupos = {
    // UX5-02: Perfil, Sair, Novidades, Feedback e Aparência moram no menu da conta (avatar); a barra
    // de cima tem Loja, o sino e o avatar.
    // UX5-05: a barra virou HUD (herói, moedas, turnos, sino, avatar).
    "barra de cima (herói, moedas, sino, avatar)": ["#hud-heroi", "#abrir-loja", "#avisos > summary", "#menu-conta > summary"],
  };
  (await p.evaluate(medir, { grupos, raiz: "#lobby" })).forEach((a) => falha(onde + " lobby", a));
  // UX5-05: no celular o hub mora na Tela do Herói; abre ela para medir e volta para a lista.
  await p.evaluate(() => window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(true)); await p.waitForTimeout(300);
  // Limpeza do herói (21/12): a Ficha está na barra, com as abas Inventário e Técnicas (o ⋯ virou a lixeira do cartão).
  (await p.evaluate(medir, { grupos: { "barra do herói (Inventário, Técnicas, Ficha)": ["#hub-tab-mochila", "#hub-tab-tecnicas", "#hub-perfil"] }, raiz: "#lobby" })).forEach((a) => falha(onde + " lobby", a));
  await p.evaluate(() => window.rpgAbrirTelaHeroi && window.rpgAbrirTelaHeroi(false)); await p.waitForTimeout(300);
  const extra = await p.evaluate(() => {
    const r = (s) => document.querySelector(s).getBoundingClientRect();
    const achados = [];
    // Barra de cima (HUD, UX5-05): herói à esquerda; moedas, sino e avatar no mesmo eixo, sino e avatar
    // com o mesmo vão do grupo da direita.
    // O avatar abre a barra à esquerda, colado ao herói; nenhum item encosta no vizinho.
    const itens = ["#hud-heroi", "#abrir-loja", "#avisos > summary", "#menu-conta > summary"].map((s) => document.querySelector(s));
    const q = itens.map((e) => e.getBoundingClientRect()).sort((a, b) => a.left - b.left);
    q.slice(1).forEach((r, i) => { if (r.left < q[i].right - 0.5) achados.push("itens da barra de cima se sobrepõem"); });
    const meios = q.map((r) => Math.round(r.top + r.height / 2));
    if (Math.max(...meios) - Math.min(...meios) > 1) achados.push("barra de cima fora do eixo: " + meios.join(", "));
    // "Novo personagem" inteiro.
    if (!/Novo personagem/.test(document.querySelector("#abrir-ficha").innerText.replace(/\s+/g, " "))) achados.push("o botão não diz \"Novo personagem\" inteiro");
    // Barra de XP até a margem do texto do cartão.
    const info = r("#lobby .card-personagem .ficha-info"), xp = document.querySelector("#lobby .card-personagem .barra-xp");
    if (xp && xp.offsetParent && Math.abs(xp.getBoundingClientRect().right - info.right) > 2) achados.push("barra de XP não chega à margem do texto do cartão");
    // Nível em algarismo arábico.
    const nivel = document.querySelector("#lobby .card-personagem .ficha-arquetipo");
    if (nivel && !/nível \d/.test(nivel.textContent)) achados.push("nível fora do formato: " + nivel.textContent);
    if (nivel && getComputedStyle(nivel).fontVariantNumeric.indexOf("lining-nums") < 0) achados.push("nível sem algarismos modernos");
    // Margens laterais iguais no lobby.
    const lobby = r("#lobby"), largura = document.documentElement.clientWidth;
    if (Math.abs(lobby.left - (largura - lobby.right)) > 1) achados.push(`margens desiguais (${Math.round(lobby.left)} e ${Math.round(largura - lobby.right)})`);
    // Abas do hub: vãos iguais.
    const abas = [...document.querySelectorAll("#hub > .hub-barra :is([role=tab], .hub-barra-acao)")].map((e) => e.getBoundingClientRect());
    const vaosAbas = abas.slice(1).map((a, i) => Math.round(a.left - abas[i].right));
    if (Math.max(...vaosAbas) - Math.min(...vaosAbas) > 1) achados.push("abas do hub com vãos diferentes: " + vaosAbas.join(", "));
    return achados;
  });
  extra.forEach((a) => falha(onde + " lobby", a));
  await p.screenshot({ path: `${out}/lobby-${onde}.png` });
  // Mochila: caixas da grade e espaços do boneco com a mesma altura; folga no fim da página.
  await p.evaluate(() => document.querySelector("#hub-tab-mochila").click());
  await p.waitForTimeout(600);
  const mochila = await p.evaluate(() => {
    const achados = [];
    const alturas = (s) => [...document.querySelectorAll(s)].filter((e) => e.offsetParent).map((e) => Math.round(e.getBoundingClientRect().height));
    const grade = alturas("#cidade-inventario .inv-grade > *");
    if (grade.length && Math.max(...grade) - Math.min(...grade) > 1) achados.push("caixas da Mochila com alturas diferentes: " + [...new Set(grade)].join(", "));
    const espacos = alturas("#cidade-inventario .inv-palco .inv-espaco");
    if (espacos.length && Math.max(...espacos) - Math.min(...espacos) > 1) achados.push("espaços do boneco com alturas diferentes: " + [...new Set(espacos)].join(", "));
    const ampliar = document.querySelector("#cidade-inventario .inv-ampliar"), vitrine = document.querySelector("#cidade-inventario .inv-vitrine");
    if (ampliar && vitrine) {
      const a = ampliar.getBoundingClientRect(), v = vitrine.getBoundingClientRect();
      if (a.top < v.bottom - 1 && a.bottom > v.top + 1 && a.left < v.right - 1 && a.right > v.left + 1) achados.push("\"Ampliar\" cobre o retrato");
    }
    window.scrollTo(0, document.documentElement.scrollHeight);
    return achados;
  });
  mochila.forEach((a) => falha(onde + " Mochila", a));
  (await p.evaluate(medir, { grupos: {}, raiz: "#hub-painel-mochila" })).forEach((a) => falha(onde + " Mochila", a));
  await p.waitForTimeout(300);
  const folga = await p.evaluate(() => {
    const nav = document.querySelector("#lobby .lobby-nav").getBoundingClientRect();
    const ultimo = [...document.querySelectorAll("body > footer *, #hub-painel-mochila *")].filter((e) => e.checkVisibility() && e.textContent.trim())
      .map((e) => e.getBoundingClientRect().bottom).reduce((m, x) => Math.max(m, x), 0);
    return Math.round(nav.top - ultimo);
  });
  if (folga < 0) falha(onde + " Mochila", "o fim da página fica atrás da barra de baixo (" + folga + " px)");
  await p.screenshot({ path: `${out}/mochila-fim-${onde}.png` });
  await ctx.close();

  // 2. Conta sem herói: lobby vazio e a criação.
  const novo = await api("/api/cadastro", { usuario: "d2n_" + Date.now().toString(36), senha: "senha-de-teste-123" });
  const c2 = await b.newContext({ viewport: { width: w, height: h }, isMobile: true, hasTouch: true });
  await c2.addInitScript((t) => { localStorage.setItem("token", t); }, novo.token);
  const q = await c2.newPage();
  q.on("pageerror", (e) => erros.push(String(e)));
  await q.goto(BASE + "/"); await q.waitForTimeout(2000);
  const vazio = await q.evaluate(() => {
    const quadro = document.querySelector("#herois-vazio").getBoundingClientRect();
    const carta = document.querySelector(".herois-vazio-carta").getBoundingClientRect();
    const meio = (x) => x.top + x.height / 2;
    return Math.abs(meio(quadro) - meio(carta));
  });
  if (vazio > 2) falha(onde + " lobby vazio", "a carta \"?\" não está no meio do quadro (" + Math.round(vazio) + " px)");
  await q.screenshot({ path: `${out}/lobby-vazio-${onde}.png` });
  await q.evaluate(() => document.querySelector("#abrir-ficha").click());
  await q.waitForTimeout(1200);
  await q.evaluate(() => document.querySelector("#arquetipos-rapidos .arquetipo-cartao").click());
  await q.waitForTimeout(1200);
  (await q.evaluate(medir, { grupos: { "rodapé da criação (Detalhar, Criar herói)": ["#confirmar-ficha", "#criar-rapido"] },
  raiz: "#ficha-dialog .etapa[data-etapa='1']" }))
    .forEach((a) => falha(onde + " criação", a));
  const criacao = await q.evaluate(() => {
    const achados = [];
    const rodape = [...document.querySelectorAll("#ficha .colofao > button")].filter((e) => e.offsetParent);
    const larguras = rodape.map((e) => Math.round(e.getBoundingClientRect().width));
    if (Math.max(...larguras) - Math.min(...larguras) > 1) achados.push("botões do rodapé com larguras diferentes: " + larguras.join(", "));
    if (rodape.some((e) => e.id === "fechar-ficha")) achados.push("\"Cancelar\" repete o × do topo");
    const etapas = [...document.querySelectorAll(".etapas-progresso .numeral")].map((e) => e.textContent);
    if (etapas.join() !== "1,2,3,4,5") achados.push("etapas fora de 1–5: " + etapas.join(" "));
    const traz = document.querySelector("#arquetipo-traz");
    if (!traz || traz.hidden || !/raça .+, classe /.test(traz.textContent)) achados.push("a raça e a classe do arquétipo não aparecem");
    return achados;
  });
  criacao.forEach((a) => falha(onde + " criação", a));
  await q.screenshot({ path: `${out}/criacao-${onde}.png` });
  if (erros.length) falha(onde, "erros na página: " + erros.join(" | "));
  await c2.close();
}
await b.close();
console.log(falhas ? falhas + " falha(s)" : "tudo certo");
process.exit(falhas ? 1 : 0);
