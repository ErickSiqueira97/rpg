// Sala por link (direção do Erick, 21/12), de ponta a ponta, em 360×640, 412×892 e 1366×768:
//   - o anfitrião abre a mesa pela porta da missão, entra pelo próprio convite e o saguão mostra Copiar link, WhatsApp e
//     Discord (sem código), mais "Gerar novo link" (cartão 147: o link é de quem está pronto; o convite aberto não tem);
//   - "Copiar link" copia /?sala=<token> e o WhatsApp leva só esse link;
//   - uma segunda conta, SEM login, abre o link, entra pela tela de login e cai direto na sala, sentada com o herói,
//     e já tem o próprio link para chamar mais gente (sem "Gerar novo link", que é do anfitrião);
//   - o caminho do amigo: o anfitrião toca "Convidar" na lista, o amigo vê o aviso, aceita e cai na sala;
//   - link de sala que começou e de sala que fechou: aviso claro, sem entrar (o vencido é conferido no pytest);
//   - a grade de assentos não fabrica buraco: a mesa de 4 numa fileira, e de 2 a 8 células com fileiras cheias ou centradas;
//     a mesa de 8 com o anfitrião sozinho mostra 3 assentos e "+5 vagas" (cartão 384, R51);
//   - nenhuma tela pede código nem nome para entrar ou convidar; nada vaza para o lado; nenhum erro de JavaScript.
//   A mesa de 4 (o caso do print, "A Caverna dos Cogumelos Cantores") pede rank que herói novo não tem: a tela é conferida
//   com a resposta do servidor da sala trocada para maxJogadores 4 (o número do servidor é conferido em tests/test_saguao.py).
//   DATABASE_PATH=/tmp/rpg-link.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=50 python -m app.main
//   NODE_PATH=<pasta com playwright>/node_modules node scripts/ux/checar-saguao-link.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/telas-ci/saguao-link";
fs.mkdirSync(out, { recursive: true });
const MISSAO = "farol-de-vespera";  // aberta a herói novo, mesa de 8

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const sufixo = Date.now().toString(36).slice(-5);
const SENHA = "senha-de-teste-123";
async function conta(prefixo, nome) {
  const usuario = prefixo + sufixo;
  const { token } = await api("/api/cadastro", { usuario, senha: SENHA, termo: true });
  const ficha = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "testa o link",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
  return { usuario, nome, token, ficha: ficha.id };
}
async function amizade(a, b) {
  await api("/api/amigos/pedidos", { usuario: b.usuario }, a.token);
  const { recebidos } = await api("/api/amigos", null, b.token);
  await api(`/api/amigos/pedidos/${recebidos[0].id}/aceitar`, {}, b.token);
}

// Espera pela condição, nunca por relógio (22/12): sob carga o tempo fixo lia a tela antes da resposta do servidor
// (o aviso do link some em 4 s e era lido a 800 ms com texto vazio). Espera até a condição valer ou o prazo estourar;
// estourado, segue e a asserção de sempre reprova. Nenhuma asserção muda: a espera só decide QUANDO ler.
const PRAZO = 45000;  // generoso: só pesa quando algo está errado (sob carga pesada o servidor passou de 20 s)
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
const NA_SALA = () => document.querySelector("#grupo-preparo")?.checkVisibility() === true;
// (As condições rodam dentro da página: cada uma se basta, sem chamar as outras.)
const SENTADO = (u) => document.querySelector("#grupo-preparo")?.checkVisibility() === true
  && /pronto/.test([...document.querySelectorAll("#saguao-assentos .saguao-assento")].find((li) => li.textContent.includes(u))?.className || "");
// O aviso do link (a caixa do rpgAviso) com o texto pedido, ou a sala aberta (aí a asserção reprova sem esperar o prazo).
const AVISO_OU_SALA = (re) => document.querySelector("#grupo-preparo")?.checkVisibility() === true
  || [...document.querySelectorAll("[popover], .aviso, .rpg-aviso")].some((e) => e.checkVisibility() && new RegExp(re).test(e.textContent));

const navegador = await chromium.launch({ executablePath: process.env.CHROME || undefined });
// `pronto`: a condição que diz que a página está pronta para ser lida (padrão: o jogo montado). Para o link de sala
// começada ou fechada é o próprio aviso, esperado desde o carregamento: ele vive só 4 s (aviso.js) e chega logo que o
// lobby monta, então esperar primeiro o lobby podia deixar a janela dele passar.
async function abrir(quem, [w, h], url = "/", pronto = null) {
  const ctx = await navegador.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.grantPermissions(["clipboard-read", "clipboard-write"], { origin: BASE });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  if (quem) await ctx.addInitScript(([t]) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, [quem.token]);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  // Sem esperar o "load" (todas as artes): sob carga ele passava dos 10 s. A prontidão é a condição logo abaixo.
  await p.goto(BASE + url, { waitUntil: "domcontentloaded", timeout: PRAZO });
  // O jogo montado: logado, o lobby à mostra; sem login, o formulário de entrar.
  if (pronto) await esperar(p, ...pronto);
  else await esperar(p, () => document.querySelector("#lobby")?.hidden === false || document.querySelector("#auth-form")?.checkVisibility() === true);
  return { ctx, p, erros };
}
const semVazar = (p) => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
const naSala = (p) => p.evaluate(() => document.querySelector("#grupo-preparo")?.checkVisibility() === true);
const assento = (p, usuario) => p.evaluate((u) => [...document.querySelectorAll("#saguao-assentos .saguao-assento")]
  .find((li) => li.textContent.includes(u))?.className || "", usuario);
const aviso = (p) => p.evaluate(() => [document.querySelector("#status")?.textContent || "",
  ...[...document.querySelectorAll("[popover], .aviso, .rpg-aviso")].filter((e) => e.checkVisibility()).map((e) => e.textContent)].join(" | "));
const pedeCodigoOuNome = (p) => p.evaluate(() => {
  const campos = [...document.querySelectorAll("input")].filter((e) => e.checkVisibility());
  const rotulo = (e) => [e.placeholder, e.getAttribute("aria-label"), ...[...(e.labels || [])].map((l) => l.textContent)].join(" ");
  return campos.filter((e) => /código|convidar pelo nome/i.test(rotulo(e))).map(rotulo)
    .concat(/Código da sala|Gerar código/.test(document.body.innerText) ? ["texto de código"] : []);
});
// A grade: cada fileira cheia ou centrada (o vão da esquerda igual ao da direita), todos do mesmo tamanho.
const grade = (p, total) => p.evaluate((n) => {
  const ol = document.querySelector("#saguao-assentos");
  const guardado = [...ol.children], antes = ol.dataset.lugares;
  if (n) {
    const modelo = guardado.find((li) => li.classList.contains("vazio")) || guardado[guardado.length - 1];
    ol.replaceChildren(...Array.from({ length: n }, (_, i) => guardado[i] || modelo.cloneNode(true)));
    ol.dataset.lugares = String(n);
  }
  const caixa = ol.getBoundingClientRect();
  const lis = [...ol.children].map((li) => li.getBoundingClientRect());
  const fileiras = {};
  lis.forEach((r) => { (fileiras[Math.round(r.top)] ||= []).push(r); });
  const linhas = Object.values(fileiras).map((rs) => ({ n: rs.length, esq: Math.min(...rs.map((r) => r.left)) - caixa.left,
    dir: caixa.right - Math.max(...rs.map((r) => r.right)) }));
  const larguras = lis.map((r) => r.width);
  const res = { total: lis.length, fileiras: linhas.map((l) => l.n), centradas: linhas.every((l) => Math.abs(l.esq - l.dir) <= 2),
    cheia: linhas[0].esq <= 1 && linhas[0].dir <= 1, iguais: Math.max(...larguras) - Math.min(...larguras) <= 1 };
  if (n) { ol.replaceChildren(...guardado); ol.dataset.lugares = antes; }
  return res;
}, total);
const ESPERADO = { 2: [2], 3: [3], 4: [4], 5: [3, 2], 6: [3, 3], 7: [4, 3], 8: [4, 4] };

for (const tam of [[360, 640], [412, 892], [1366, 768]]) {
  const tag = tam.join("x");
  const t = String(tam[0]);  // contas novas a cada tamanho de tela
  const A = await conta("anf" + t, "Taro"), B = await conta("lnk" + t, "Rin"), C = await conta("ami" + t, "Kael"), D = await conta("tar" + t, "Iza");
  await amizade(A, C);
  // 1) O anfitrião abre a mesa pela porta da missão: o saguão já nasce com o link à mão.
  const a = await abrir(A, tam);
  await a.p.evaluate((m) => irParaAventuras(m), MISSAO);
  await a.p.waitForSelector("#prep-mesa", { state: "attached", timeout: PRAZO });
  await esperar(a.p, () => document.querySelector("#prep-mesa")?.checkVisibility() === true);
  await a.p.evaluate(() => document.querySelector("#prep-mesa").click());
  await esperar(a.p, () => Boolean(document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')) || document.querySelector("#grupo-preparo")?.checkVisibility() === true);
  await a.p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click());
  await esperar(a.p, NA_SALA);
  // Cartão 147: o anfitrião vê o próprio convite no bloco da sala, sem link ainda, e entra pelo mesmo botão dos convidados.
  await esperar(a.p, () => [...document.querySelectorAll("#saguao-meu button")].some((x) => x.textContent === "Entrar com este herói"));
  const convite = await a.p.evaluate(() => [...document.querySelectorAll("#saguao-meu button")].map((x) => x.textContent));
  // Cartão 384 (R52): o anfitrião não recusa a própria sala (fechar é o "Fechar a sala" de sempre).
  ok(convite.includes("Entrar com este herói") && !convite.includes("Recusar"), `${tag}: o anfitrião vê o próprio convite no bloco da sala, sem "Recusar" (${convite.join(", ")})`);
  // Cartão 332 (print do Erick): com o próprio convite aberto, o anfitrião já copia o link, e o aviso confirma.
  await esperar(a.p, () => Boolean(document.querySelector("#saguao-copiar-link")?.dataset.link));
  await a.p.evaluate(() => navigator.clipboard.writeText(""));
  await a.p.evaluate(() => document.querySelector("#saguao-copiar-link").click());
  await esperar(a.p, async () => (await navigator.clipboard.readText()) !== "");
  const antesDeSentar = await a.p.evaluate(async () => ({ copiado: await navigator.clipboard.readText(),
    aviso: [...document.querySelectorAll("[role=status], [aria-live]")].some((e) => e.checkVisibility() && /Link da sala copiado/.test(e.textContent)) }));
  ok(antesDeSentar.copiado.startsWith(BASE + "/?sala=") && antesDeSentar.aviso,
    `${tag}: com o próprio convite aberto, "Copiar link" já copia e avisa (${JSON.stringify({ ...antesDeSentar, copiado: antesDeSentar.copiado.replace(/sala=.*/, "sala=<token>") })})`);
  await a.p.screenshot({ path: `${out}/anfitriao-antes-de-sentar-${tag}.png` });
  await a.p.evaluate(() => [...document.querySelectorAll("#saguao-meu button")].find((x) => x.textContent === "Entrar com este herói").click());
  ok(await esperar(a.p, SENTADO, A.nome), `${tag}: o anfitrião aceita o próprio convite e senta como os convidados`);
  // O saguão desenhado com a resposta da sala: os assentos contados e o bloco do link à mostra.
  await esperar(a.p, () => Boolean(document.querySelector("#saguao-assentos")?.dataset.lugares)
    && ["#saguao-copiar-link", "#saguao-whatsapp", "#saguao-discord"].every((q) => document.querySelector(q)?.checkVisibility()));
  ok(await naSala(a.p), `${tag}: abrir a mesa leva o anfitrião à sala de espera`);
  const { mesas } = await api("/api/grupos", null, A.token);
  const sala = mesas.find((m) => m.estado === "lobby");
  const { link: token, maxJogadores } = await api(`/api/grupos/${sala.id}`, null, A.token);
  const esperado = BASE + "/?sala=" + encodeURIComponent(token);
  const bloco = await a.p.evaluate(() => {
    const r = (q) => { const e = document.querySelector(q); if (!e || !e.checkVisibility()) return null; const c = e.getBoundingClientRect(); return { y: Math.round(c.top), h: Math.round(c.height), w: Math.round(c.width), fim: Math.round(c.bottom) }; };
    return { copiar: r("#saguao-copiar-link"), whats: r("#saguao-whatsapp"), discord: r("#saguao-discord"), alto: innerHeight,
      href: document.querySelector("#saguao-whatsapp").href };
  });
  const linha = [bloco.copiar, bloco.whats, bloco.discord];
  ok(linha.every(Boolean) && new Set(linha.map((x) => x.y)).size === 1 && new Set(linha.map((x) => x.w)).size <= 2 && linha.every((x) => x.h >= 44),
    `${tag}: Copiar link, WhatsApp e Discord numa linha, iguais (${JSON.stringify(linha)})`);
  ok(bloco.copiar && bloco.copiar.y >= 0 && bloco.copiar.fim <= bloco.alto, `${tag}: o link está à vista assim que a sala abre, sem rolar (${bloco.copiar && bloco.copiar.y}–${bloco.copiar && bloco.copiar.fim} de ${bloco.alto})`);
  ok(bloco.href === "https://wa.me/?text=" + encodeURIComponent(esperado), `${tag}: o WhatsApp leva só o link (${bloco.href.slice(0, 60)}…)`);
  await a.p.evaluate(() => document.querySelector("#saguao-copiar-link").click());
  await esperar(a.p, async () => (await navigator.clipboard.readText()) !== "");
  const copiado = await a.p.evaluate(() => navigator.clipboard.readText());
  ok(copiado === esperado && token.length >= 24, `${tag}: "Copiar link" copia o link da sala (${copiado.replace(token, "<token>")})`);
  ok((await pedeCodigoOuNome(a.p)).length === 0, `${tag}: a sala não pede código nem nome (${JSON.stringify(await pedeCodigoOuNome(a.p))})`);
  const convites = a.p.locator("#saguao-assentos .vazio button");
  const totalConvites = await convites.count();
  ok(totalConvites === 1, `${tag}: uma única ação de convidar nas vagas (encontradas: ${totalConvites})`);
  // Cartão 384 (R51): o anfitrião sozinho numa mesa de 8 (mínimo 2) vê o assento dele, as vagas até o mínimo + 1 e
  // "+5 vagas" numa célula só: 4 células numa fileira cheia. Toda vaga tem a moldura do assento ocupado.
  const real = await grade(a.p, 0);
  ok(maxJogadores === 8 && real.total === 4 && real.fileiras.join() === "4" && real.cheia && real.iguais,
    `${tag}: a mesa de 8 com o anfitrião sozinho mostra 3 assentos e "+5 vagas" numa fileira (${JSON.stringify(real)})`);
  const molduras = await a.p.evaluate(() => [...document.querySelectorAll("#saguao-assentos .saguao-assento-botao")].map((e) => {
    const c = getComputedStyle(e); return { borda: c.borderTopStyle + " " + c.borderTopWidth, texto: e.textContent.trim() }; }));
  const resto = molduras[molduras.length - 1];
  ok(molduras.slice(1).every((m) => m.borda === "solid 1px") && /^\+5\s*vagas$/.test(resto.texto),
    `${tag}: vaga com moldura cheia e "+5 vagas" no fim (${JSON.stringify(molduras)})`);
  for (const n of [2, 3, 4, 5, 6, 7, 8]) {
    const g = await grade(a.p, n);
    ok(g.fileiras.join() === ESPERADO[n].join() && g.centradas && g.iguais, `${tag}: grade de ${n} lugares sem buraco (${g.fileiras.join(" + ")})`);
  }
  ok(await semVazar(a.p), `${tag}: o saguão não vaza para o lado`);
  const novoLink = await a.p.evaluate(() => { const e = document.querySelector("#saguao-novo-link"); const c = e.getBoundingClientRect();
    return { visivel: e.checkVisibility(), texto: e.textContent, h: Math.round(c.height) }; });
  ok(novoLink.visivel && novoLink.texto === "Gerar novo link" && novoLink.h >= 44, `${tag}: o anfitrião tem "Gerar novo link" (${JSON.stringify(novoLink)})`);
  await a.p.screenshot({ path: `${out}/saguao-${tag}.png` });
  await convites.first().click();
  ok(await a.p.locator("#saguao-convidar").evaluate(e => e.contains(document.activeElement) || document.activeElement.id === "saguao-copiar-link"),
    `${tag}: o convite da vaga leva o foco ao amigo ou ao link`);

  // 2) Segunda conta, sem login, abre o link: entra pela tela de login e cai direto na sala.
  const b = await abrir(null, tam, "/?sala=" + encodeURIComponent(token));
  ok(await b.p.evaluate(() => document.querySelector("#auth-form")?.checkVisibility() === true), `${tag}: sem login, o link pede para entrar primeiro`);
  await b.p.fill("#usuario", B.usuario); await b.p.fill("#senha", SENHA);
  await b.p.evaluate(() => document.querySelector("#auth-enviar").click());
  await esperar(b.p, SENTADO, B.nome);
  await esperar(b.p, () => !new URLSearchParams(location.search).has("sala"));
  ok(await naSala(b.p), `${tag}: depois do login, o link leva direto à sala de espera`);
  ok(/pronto/.test(await assento(b.p, B.nome)), `${tag}: quem entrou pelo link já está sentado com o herói (${await assento(b.p, B.nome)})`);
  ok(await b.p.evaluate(() => !new URLSearchParams(location.search).has("sala")), `${tag}: o token sai da barra de endereço depois de entrar`);
  ok(await semVazar(b.p), `${tag}: a sala de quem entrou pelo link não vaza`);
  // Cartão 147: quem entrou pronto já tem o próprio link (outro token, a mesma sala); "Gerar novo link" é só do anfitrião.
  await esperar(b.p, () => document.querySelector("#saguao-copiar-link")?.checkVisibility() === true);
  const linkB = await b.p.evaluate(() => ({ link: document.querySelector("#saguao-copiar-link").dataset.link || "",
    whats: document.querySelector("#saguao-whatsapp").checkVisibility(), novo: document.querySelector("#saguao-novo-link").checkVisibility() }));
  ok(linkB.link.startsWith(BASE + "/?sala=") && linkB.link !== esperado && linkB.whats && !linkB.novo,
    `${tag}: quem entrou pelo link tem o próprio link, sem "Gerar novo link" (${JSON.stringify({ ...linkB, link: linkB.link.replace(/sala=.*/, "sala=<token>") })})`);
  await b.p.screenshot({ path: `${out}/entrou-pelo-link-${tag}.png` });

  // 3) O caminho do amigo: "Convidar" na lista → aviso → Aceitar → sala.
  const c = await abrir(C, tam);
  // A lista "Chamar o grupo" do anfitrião se atualiza sozinha: espera o amigo aparecer com o botão.
  await esperar(a.p, (u) => [...document.querySelectorAll("#saguao-amigos li")].some((x) => x.textContent.includes(u)
    && [...x.querySelectorAll("button")].some((b) => b.textContent === "Convidar")), C.usuario);
  const convidou = await a.p.evaluate((u) => { const li = [...document.querySelectorAll("#saguao-amigos li")].find((x) => x.textContent.includes(u));
    const bt = li && [...li.querySelectorAll("button")].find((x) => x.textContent === "Convidar"); if (bt) bt.click(); return Boolean(bt); }, C.usuario);
  ok(convidou, `${tag}: o amigo aparece em "Chamar o grupo" com "Convidar"`);
  // O convite chega pelo aviso do amigo: toca "Aceitar" assim que ele aparece (uma vez só: achou, clicou, parou).
  const aceitou = await esperar(c.p, () => { const bt = [...document.querySelectorAll("button")].find((x) => x.textContent === "Aceitar" && x.checkVisibility());
    if (bt) bt.click(); return Boolean(bt); });
  await esperar(c.p, SENTADO, C.nome);
  ok(aceitou && await naSala(c.p), `${tag}: o amigo recebe o convite, aceita e cai na sala`);
  ok(/pronto/.test(await assento(c.p, C.nome)), `${tag}: o amigo aparece no assento`);
  await c.p.screenshot({ path: `${out}/amigo-aceitou-${tag}.png` });

  // 3b) A mesa de 4 (o caso do print): com o servidor dizendo 4 lugares, os 4 assentos numa fileira, sem buraco.
  const g4 = await abrir(A, tam);
  await g4.p.route(new RegExp(`/api/grupos/${sala.id}$`), async (rota) => {
    // O app consulta a sala sozinho: uma consulta pode estar no meio quando a página fecha (sob carga, aconteceu).
    try {
      const r = await rota.fetch(); const d = await r.json();
      await rota.fulfill({ response: r, json: { ...d, maxJogadores: 4, jogadores: d.jogadores.slice(0, 3) } });
    } catch { /* página fechada no meio da consulta: nada a trocar */ }
  });
  await g4.p.evaluate((id) => window.rpgGrupo.abrir(id), sala.id);
  // A sala redesenhada com a resposta trocada (4 lugares) — antes disso a grade ainda é a de 8.
  await esperar(g4.p, () => document.querySelector("#grupo-preparo")?.checkVisibility() === true
    && document.querySelector("#saguao-assentos")?.dataset.lugares === "4");
  const r4 = await grade(g4.p, 0);
  ok(r4.total === 4 && r4.fileiras.join() === "4" && r4.cheia && r4.iguais, `${tag}: a mesa de 4 mostra os 4 assentos numa fileira, sem buraco (${JSON.stringify(r4)})`);
  ok(await semVazar(g4.p), `${tag}: a sala de 4 não vaza para o lado`);
  await g4.p.screenshot({ path: `${out}/mesa-de-4-${tag}.png` });
  ok(!g4.erros.length, `${tag} mesa de 4: sem erro de JavaScript${g4.erros.length ? " (" + g4.erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await g4.p.unrouteAll({ behavior: "ignoreErrors" });
  await g4.ctx.close();

  // 4) Sala começada e sala fechada: aviso claro, sem entrar.
  await api(`/api/grupos/${sala.id}/iniciar`, {}, A.token);
  const d1 = await abrir(D, tam, "/?sala=" + encodeURIComponent(token), [AVISO_OU_SALA, "já começou"]);
  const comecou = await aviso(d1.p);
  ok(/já começou/.test(comecou) && !(await naSala(d1.p)), `${tag}: link de sala que começou avisa e não entra ("${comecou.trim().slice(0, 80)}")`);
  await d1.p.screenshot({ path: `${out}/link-comecou-${tag}.png` });
  await d1.ctx.close();
  for (const q of [B, C, A]) await api(`/api/grupos/${sala.id}/sair`, {}, q.token);
  const criada = await api("/api/grupos", { historiaId: MISSAO, personagemId: A.ficha, convidados: [] }, A.token);
  // Cartão 147: o link é de quem está pronto, então o anfitrião entra pelo próprio convite antes de ter o dele.
  const outra = await api(`/api/grupos/${criada.id}/aceitar`, { personagemId: A.ficha }, A.token);
  await api(`/api/grupos/${outra.id}/sair`, {}, A.token);
  // Sala fechada antes de começar: "Essa sala fechou. Peça um link novo para quem abriu a sala." (CB10 do Bambu).
  const d2 = await abrir(D, tam, "/?sala=" + encodeURIComponent(outra.link), [AVISO_OU_SALA, "sala fechou"]);
  const fechou = await aviso(d2.p);
  ok(outra.link && /sala fechou/.test(fechou) && !(await naSala(d2.p)), `${tag}: link de sala fechada avisa e não entra ("${fechou.trim().slice(0, 80)}")`);
  await d2.p.screenshot({ path: `${out}/link-fechou-${tag}.png` });

  // 5) Aventuras › Em andamento: não há mais campo de código.
  await d2.p.evaluate(() => irParaAventuras(null, "andamento"));
  // O painel baixado e desenhado na vista Em andamento (a contagem dos ranks só vem com a resposta do servidor).
  await esperar(d2.p, () => document.querySelector("#tela-aventuras")?.checkVisibility() === true
    && document.querySelector("#aventuras-vista-andamento")?.getAttribute("aria-selected") === "true"
    && /^\d/.test(document.querySelector("#aventuras-ranks .rank-conta")?.textContent || ""));
  ok((await pedeCodigoOuNome(d2.p)).length === 0 && await d2.p.evaluate(() => !document.querySelector("#amigos-codigo-form")),
    `${tag}: Aventuras não pede código para entrar em sala`);
  for (const [nome, x] of [["anfitrião", a], ["link", b], ["amigo", c], ["fechada", d2]]) {
    ok(!x.erros.length, `${tag} ${nome}: sem erro de JavaScript${x.erros.length ? " (" + x.erros.slice(0, 3).join(" | ") + ")" : ""}`);
    await x.ctx.close();
  }
}
await navegador.close();
console.log(falhas ? `\n${falhas} falha(s). Capturas em ${out}` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
