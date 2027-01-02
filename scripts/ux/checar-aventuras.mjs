// Aventuras por rank (20/12): o painel no CI. Em 360×640, 412×892 e 1366×768 confere:
//   - as quatro visões e, logo abaixo, os 6 ranks (E a S), inteiros na primeira tela sem rolar;
//   - cada rank abre UMA lista com tudo o que o servidor tem naquele rank, sem seção por tipo, sem rótulo de tipo no cartão
//     e sem repetir conteúdo, nas quatro visões; o Livro dos Achados abre em cada rank, no rank certo;
//   - o rank trancado pelo servidor (campo "ranks" de /api/aventuras, simulado aqui) aparece com cadeado e não abre; o E
//     abre sempre; sem o campo, nenhum cadeado;
//   - o detalhe abre numa JANELA (dialog modal) por cima da lista, nunca no meio dela: capa, nome, rank, objetivo, mapa,
//     objetivos e, no rodapé preso, as ações, sem dificuldade; a campanha mostra o mapa de cada noite. Abrir e fechar (×,
//     fundo, Esc, voltar) não mexem na lista (mesmos nós, mesma altura do cartão, mesma rolagem) nem pedem ao servidor; o foco
//     fica preso na janela e volta ao "Detalhes" do cartão; no celular ela ocupa quase a tela, no desktop fica centrada;
//   - a busca por nome só existe dentro de um rank aberto (decisão do Erick, 21/12 22:15): na vista dos cartões
//     de rank o campo não aparece; com o rank aberto, ele filtra só a lista daquele rank;
//   - o portão do jogador novo (20/12), com a resposta real do servidor: antes da primeira missão, só o Farol abre e a Prova
//     não aparece; depois dela, a Prova vem primeiro no rank E e é a única aberta;
//   - sem o cartão dos botões no topo de Aventuras (decisão do Erick, 21/12 22:04): nada de "Fazer a Prova",
//     Recruta ou reavaliação ali — a Prova é o cartão de missão do rank E e o resto mora em Rankings;
//   - "Jogar solo" cria a aventura (a Prova, com o herói que já concluiu o Farol); "Abrir mesa" leva ao saguão (3 assentos e "+5 vagas" na mesa de 8), quem entrou com o código joga a rodada e a
//     mesa aparece em Em andamento;
//   - nenhuma caixa dentro de caixa no painel (regra 10): nenhum elemento com borda nos quatro lados dentro de outro
//     com borda nos quatro lados, fora o miolo do cartão (componente comum) e os controles (botão, campo, seletor), que
//     são folhas e não contêineres;
//   - a arte enche a capa do cartão em todos os ranks, sem faixa vazia (a Cripta de Khorval, 936×410, é o caso de prova);
//   - os botões dos cartões e "Entrar na sala" têm cor da paleta (nunca cinza) e contraste de leitura, no claro e no escuro;
//   - "Abandonar" no cartão e na janela de uma aventura em andamento pergunta antes, descarta a corrida e devolve a aventura
//     para Para jogar;
//   - com a rede lenta, a abertura (a frio, a quente e na volta da partida) mostra a espera e depois a lista final: nenhum
//     cartão ou contagem provisória, e nunca a gravura antiga no lugar da pintura;
//   - Histórico com concluídas no mesmo desenho de Em andamento, e o Livro dos Achados (aberto do rank) rolando até o
//     último item;
//   - nada vaza para o lado e não há erro de JavaScript. Guarda as capturas na pasta pedida.
// Servidor local, modo falso (nenhum turno de IA real) e banco temporário, com o teto de cadastro do CI (ci.yml): o
// roteiro cria 6 contas do mesmo IP e o teto de produção é 5 por hora, contado no banco — sem ele, a 6ª (a do
// "abandonar" em 1366) toma 429, e com banco reusado na mesma hora o corte chega antes:
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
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
// Espera pela condição, nunca por relógio (22/12): sob carga o tempo fixo lia a tela antes da resposta do servidor.
// Espera até a condição valer ou o prazo estourar; estourado, segue e a asserção de sempre reprova. Nenhuma asserção
// muda: a espera só decide QUANDO ler. (As condições rodam dentro da página: cada uma se basta.)
const PRAZO = 45000;  // generoso: só pesa quando algo está errado (sob carga pesada o servidor passou de 20 s)
const esperar = (p, condicao, arg) => p.waitForFunction(condicao, arg, { timeout: PRAZO, polling: 100 }).then(() => true, () => false);
// O jogo montado, com o lobby à mostra.
const LOBBY = () => document.querySelector("#lobby")?.hidden === false;
// A janela do detalhe aberta com o conteúdo pedido (ou qualquer um) e já sem a espera do mapa.
const JANELA = (id) => { const j = document.querySelector("#aventura-janela");
  return Boolean(j?.open) && (!id || j.dataset.conteudo === id) && !/Abrindo o mapa/.test(j.textContent); };
// Fechada E com o passo do histórico já desfeito: o history.back() do fechar é assíncrono, e sob carga o popstate dele
// chegava depois da janela seguinte abrir e a fechava (estouro de 45 s na prévia das Minas, 1366, CI do #655).
const SEM_JANELA = () => !document.querySelector("#aventura-janela")?.open && !history.state?.rpgAventura;
// Navegar sem esperar o "load" (todas as artes, que sob carga passava do prazo padrão): a prontidão é o LOBBY.
const IR = { waitUntil: "domcontentloaded", timeout: PRAZO };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
// Conta nova ou nada: o api() devolve {} no erro, e um cadastro recusado (429 muitos_cadastros, o teto por IP) viraria
// uma página deslogada e um "(undefined)" passos depois. Aqui ele para o roteiro com o motivo do servidor.
async function cadastrar(nome) {
  const r = await api("/api/cadastro", { usuario: nome, senha: "senha-de-teste-123", termo: true });
  if (!r.token) {
    console.log(`FALHA semente: o servidor recusou o cadastro de ${nome} (${JSON.stringify(r)}) — suba o servidor com CADASTRO_MAX_POR_IP=100, como o ci.yml`);
    process.exit(1);
  }
  return r;
}
const contarSagas = async (t) => { const l = await api("/api/sagas", null, t); return Array.isArray(l) ? l.length : (l.sagas || []).length; };

const usuario = "aventuras" + Date.now().toString(36);
const { token } = await cadastrar(usuario);
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);
const segundo = await cadastrar(usuario + "b");
const amigo = { token: segundo.token, ficha: (await api("/api/personagens", { nome: "Rin", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "segue o Taro",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, segundo.token)).id };
ok(Boolean(token && ficha.id && saga.id), "semente: conta, herói e uma aventura começada");

// Um terceiro herói, que já concluiu o Farol: o narrador falso não fecha missão, então a conclusão (o contador que o motor
// grava, app/guilda.descobriu_guilda) entra direto no banco do servidor local. Daí em diante quem decide é o servidor.
const terceiro = await cadastrar(usuario + "c");
const veterano = { token: terceiro.token, ficha: (await api("/api/personagens", { nome: "Lia", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "já viu o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, terceiro.token)).id };
// Semente endurecida (22/12): sob concorrência a escrita direta falhava sem dizer o porquê. Agora: a ficha tem de existir;
// a leitura e a escrita vão numa transação só (BEGIN IMMEDIATE: pega a trava de escrita antes de ler, espera a vez em vez
// de perder a corrida com o servidor e não grava por cima de uma ficha velha), com novas tentativas se o banco estiver
// ocupado; e o roteiro só segue quando o SERVIDOR confirma o efeito (a Prova liberada para esse herói em /api/missoes).
const BANCO = process.env.DATABASE_PATH || "/tmp/rpg-ci.sqlite";
const pararSemente = (motivo) => { console.log("FALHA semente: " + motivo); process.exit(1); };
if (!veterano.ficha) pararSemente(`o servidor recusou o herói do veterano (${usuario}c)`);
try {
  execFileSync("python3", ["-c", `import json, os, sqlite3, sys, time
banco, ficha_id = sys.argv[1], sys.argv[2]
if not os.path.exists(banco): sys.exit("banco do servidor não encontrado: " + banco)
for tentativa in range(6):
    c = sqlite3.connect(banco, timeout=20, isolation_level=None)
    try:
        c.execute("BEGIN IMMEDIATE")
        linha = c.execute("SELECT sheet_json FROM characters WHERE id = ?", (ficha_id,)).fetchone()
        if linha is None:
            c.execute("ROLLBACK")
            sys.exit("a ficha %s não está em %s: o servidor em uso grava em outro banco (passe o mesmo DATABASE_PATH)" % (ficha_id, banco))
        ficha = json.loads(linha[0])
        ficha["conclusoesXp"] = {"farol-de-vespera": 1}
        c.execute("UPDATE characters SET sheet_json = ? WHERE id = ?", (json.dumps(ficha, ensure_ascii=False), ficha_id))
        c.execute("COMMIT")
        break
    except sqlite3.OperationalError as erro:
        if "locked" not in str(erro) and "busy" not in str(erro): raise
        print("banco ocupado (%s), tentativa %d" % (erro, tentativa + 1), file=sys.stderr)
        time.sleep(1 + tentativa)
    finally:
        c.close()
else:
    sys.exit("banco ocupado em todas as tentativas: " + banco)`, BANCO, veterano.ficha], { stdio: "inherit" });
} catch (erro) { pararSemente(`a gravação do Farol concluído no banco ${BANCO} falhou (status ${erro.status})`); }
const provaLiberada = async () => {
  const d = await api("/api/missoes?personagemId=" + encodeURIComponent(veterano.ficha), null, veterano.token);
  const l = Array.isArray(d) ? d : d.missoes || d.itens || [];
  return Array.isArray(l) && l.some((x) => x.id === "prova-da-guilda" && x.liberada === true);
};
let confirmou = false;
for (const fim = Date.now() + 20000; !confirmou && Date.now() < fim;) confirmou = await provaLiberada() || (await new Promise((f) => setTimeout(f, 200)), false);
if (!confirmou) pararSemente(`o servidor em ${BASE} não vê o Farol concluído do veterano gravado em ${BANCO} (é o mesmo banco?)`);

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
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = [];
  p.on("pageerror", (e) => erros.push(e.message));
  p.on("console", (m) => { if (m.type() === "error" && !/ERR_FAILED|net::|Failed to load resource/.test(m.text())) erros.push(m.text()); });
  await p.goto(BASE + "/", IR); await esperar(p, LOBBY);

  const antigas = await p.evaluate(() => ["#tela-tab-saga", "#tela-saga", "#hub-tab-missao", "#hub-painel-missao", "#tela-tab-grupo", "#tela-grupo"].filter((s) => document.querySelector(s)));
  ok(!antigas.length, `${tag}: aba Saga, aba Campanha e aba Missão do herói fora${antigas.length ? " (" + antigas.join(", ") + ")" : ""}`);
  const cartaoBotoes = await p.evaluate(() => ["#aventuras-proximo", "#aventuras-prova", "#aventuras-liga", "#aventuras-reavaliar"].filter((s) => document.querySelector(s)));
  ok(!cartaoBotoes.length, `${tag}: Aventuras sem o cartão dos botões no topo — abre direto nas vistas e nos ranks${cartaoBotoes.length ? " (" + cartaoBotoes.join(", ") + ")" : ""}`);

  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent) > 0, null, { timeout: PRAZO }).catch(() => {});
  await p.waitForTimeout(800);
  const abrirRank = async (r) => { await p.evaluate((x) => document.querySelector(`#aventuras-ranks [data-rank="${x}"]`).click(), r); await p.waitForTimeout(150); };
  const abrirVista = async (v) => { await p.evaluate((x) => document.querySelector("#aventuras-vista-" + x).click(), v); await p.waitForTimeout(250); };
  const lista = () => p.evaluate(() => [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].map((e) => ({ id: e.dataset.conteudo, titulo: e.querySelector(".carta-titulo")?.textContent || "",
    // O rank do cartão é o data-rank do losango, não o texto dele: missão de evento mostra a sigla (ES) no losango,
    // com a cor e o data-rank do rank de verdade (decisão do Erick, 21/12). Conferir pelo texto reprovaria o desenho.
    rank: e.querySelector(".carta-rank").dataset.rank || e.querySelector(".carta-rank").textContent, antes: e.querySelector(".carta-antes")?.textContent || "", selo: e.querySelector(".carta-status")?.textContent || "", trancada: Boolean(e.querySelector(".carta-cadeado")) }))
    // Cartão 379 (R17): as trancadas pelo mesmo motivo moram num bloco só; cada uma conta como aventura trancada, sem título.
    .concat([...document.querySelectorAll("#aventuras-lista > li.aventuras-trancadas")].flatMap((e) => e.dataset.conteudos.split(" ").map((id) => ({
      id, titulo: "", rank: e.dataset.rank, antes: "", selo: "", trancada: Boolean(e.querySelector(".carta-cadeado")) })))));

  const janelaAberta = () => p.evaluate(() => Boolean(document.querySelector("#aventura-janela")?.open));
  const fecharJanela = async () => { await p.keyboard.press("Escape"); await esperar(p, SEM_JANELA); };
  let pedidos = [];
  p.on("request", (r) => { if (/\/api\//.test(r.url())) pedidos.push(r.url().replace(BASE, "")); });

  // O topo: as visões e os 6 ranks, inteiros, sem rolar e sem nada por cima (a barra de baixo incluída).
  const topo = await p.evaluate(() => { const vistas = document.querySelector("#aventuras-vistas").getBoundingClientRect();
    const ranks = [...document.querySelectorAll("#aventuras-ranks > button")].map((e) => { const r = e.getBoundingClientRect();
      const livre = [[r.x + 6, r.y + 6], [r.x + r.width / 2, r.bottom - 6]].every(([x, y]) => { const t = document.elementFromPoint(x, y); return t === e || e.contains(t); });
      return { letra: e.querySelector(".rank-letra").textContent, livre, y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), fim: Math.round(r.bottom), x: Math.round(r.x) }; });
    return { rolou: scrollY, vistas: [...document.querySelectorAll("#aventuras-vistas > [role=tab]")].map((t) => t.firstChild.textContent.trim()), fimVistas: vistas.bottom, ranks,
      srd: (() => { const d = document.querySelector("footer .credito-srd-dobra"); return d ? d.checkVisibility() : false; })(), avisos: [...document.querySelectorAll("#tela-aventuras .aviso-prova")].filter((e) => e.checkVisibility()).length }; });
  ok(topo.vistas.join() === "Para jogar,Em andamento,Histórico,Salas", `${tag}: as quatro visões (${topo.vistas.join(", ")})`);
  // Cartão 379 (R19): as 4 abas com a mesma largura, alvo ≥ 44 px e dentro da tela; um número só em "Em andamento".
  const abas = await p.evaluate(() => [...document.querySelectorAll("#aventuras-vistas > [role=tab]")].map((t) => { const r = t.getBoundingClientRect();
    return { w: Math.round(r.width), h: Math.round(r.height), fim: Math.round(r.right), numeros: [...t.querySelectorAll("small, .contador")].filter((e) => e.checkVisibility()).length }; }));
  ok(Math.max(...abas.map((a) => a.w)) - Math.min(...abas.map((a) => a.w)) <= 1 && abas.every((a) => a.h >= 44 && a.fim <= w && a.numeros <= 1),
    `${tag}: as 4 visões com a mesma largura, 44 px e no máximo um número cada (${JSON.stringify(abas)})`);
  ok(topo.rolou === 0 && topo.ranks.map((r) => r.letra).join("") === "EDCBAS" && topo.ranks.every((r) => r.livre && r.y >= topo.fimVistas && r.fim <= h),
    `${tag}: os 6 ranks inteiros na primeira tela, sem rolar (terminam em ${Math.max(...topo.ranks.map((r) => r.fim))} de ${h})`);
  const larguras = topo.ranks.map((r) => r.w), colunas = new Set(topo.ranks.map((r) => r.x)).size;
  ok(Math.max(...larguras) - Math.min(...larguras) <= 1 && 6 % colunas === 0 && Math.min(...topo.ranks.map((r) => r.h)) >= 88, `${tag}: ranks grandes e iguais, em linhas cheias (${colunas} por linha, ${larguras[0]}×${topo.ranks[0].h})`);
  ok(topo.avisos <= 1 && !topo.srd, `${tag}: no máximo um aviso da Prova e sem "Licença SRD" na tela de jogar`);
  ok(!(await p.evaluate(() => document.querySelector("#aventuras-ranks [data-bloqueado], #aventuras-ranks [aria-disabled]"))), `${tag}: sem o campo do servidor, nenhum rank com cadeado`);
  ok(!(await p.evaluate(() => document.querySelector("#aventuras-achar").checkVisibility())),
    `${tag}: na vista dos cartões de rank, o "Buscar pelo nome" não aparece — ele só existe dentro de um rank aberto`);
  await p.screenshot({ path: `${out}/ranks-${tag}.png` });

  // Cada rank: uma lista só, com tudo o que o servidor tem naquele rank, sem repetir. Para jogar (a visão Todas saiu no cartão 351).
  for (const vista of ["jogar"]) {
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
      if (vista === "jogar" && r === "E") ok(await p.evaluate(() => document.querySelector("#aventuras-achar").checkVisibility()),
        `${tag} ${vista}: com o rank E aberto, o campo de busca aparece`);
      vistos.push(...itens);
      if (vista === "jogar" && r === "S") await p.screenshot({ path: `${out}/rank-s-${tag}.png` });
    }
    ok(new Set(vistos.map((x) => x.id)).size === vistos.length && vistos.every((x) => x.trancada ? !x.titulo : x.titulo), `${tag} ${vista}: ${vistos.length} aventuras, nenhuma repetida`);
    const abertas = vistos.filter((x) => !x.trancada).map((x) => x.id);
    ok(abertas.join() === FAROL && !vistos.some((x) => x.id === PROVA), `${tag} ${vista}: antes da primeira missão só o Farol abre e a Prova não aparece (abertas: ${abertas.join(", ")})`);
    const rotulos = vistos.filter((x) => TIPO.test(x.antes) || TIPO.test(x.selo) || /^(rotina|contrato|saga|campanha|missão)\b.*:/i.test(x.titulo));
    ok(!rotulos.length, `${tag} ${vista}: nenhum cartão com rótulo de tipo${rotulos.length ? " (" + rotulos.slice(0, 3).map((x) => x.titulo + " / " + x.antes).join("; ") + ")" : ""}`);
    const secoes = await p.evaluate(() => [...document.querySelectorAll("#tela-aventuras :is(h2, h3, h4)")].filter((e) => e.checkVisibility() && !e.closest(".carta-carrossel")).map((e) => e.textContent.trim()));
    ok(secoes.filter((x) => TIPO.test(x)).length === 0 && secoes.some((x) => /^Rank S/.test(x)), `${tag} ${vista}: nenhuma seção por tipo (títulos: ${secoes.join(" | ")})`);
  }

  // Com o herói inicial, nem a capa nem o atalho podem abrir uma aventura bloqueada.
  await abrirVista("jogar");
  await abrirRank(indice.find((x) => x.id === ids.campanha).rank);
  const protegida = await p.evaluate(async (id) => {
    // Cartão 379 (R17): trancada junto de outras pelo mesmo motivo, ela está no bloco: cadeado e motivo, sem título,
    // sem arte, sem botão; tocar o bloco ou o atalho não abre nada.
    const bloco = [...document.querySelectorAll("#aventuras-lista > li.aventuras-trancadas")].find((x) => x.dataset.conteudos.split(" ").includes(id));
    if (bloco) {
      if (!bloco.querySelector(".carta-cadeado") || !bloco.querySelector(".aventuras-trancadas-motivo")?.textContent.trim()) return false;
      // O motivo se lê abaixo do título, dentro do bloco (o li da lista é flex em linha: sem o empilhar, viravam 2 colunas).
      const titulo = bloco.querySelector(".aventuras-trancadas-titulo").getBoundingClientRect();
      const motivo = bloco.querySelector(".aventuras-trancadas-motivo").getBoundingClientRect();
      const caixa = bloco.getBoundingClientRect();
      if (motivo.top < titulo.bottom - 0.5 || motivo.right > caixa.right + 0.5 || titulo.right > caixa.right + 0.5) return false;
      bloco.click();
      await irParaAventuras(id, "jogar");
      return !bloco.querySelector(".carta-titulo, img, button, svg.banner-svg") && !document.querySelector("#aventura-janela[open]");
    }
    const li = [...document.querySelectorAll("#aventuras-lista > li")].find((x) => x.dataset.conteudo === id);
    if (!li?.querySelector(".carta-cadeado") || !li.querySelector(".carta-trava")?.textContent.trim()) return false;
    const arte = li.querySelector(".carta-capa .banner-svg");
    if (!arte || !getComputedStyle(arte).filter.includes("blur(") || !arte.getAttribute("aria-label").includes("Sob a névoa")) return false;
    li.querySelector(".carta-capa").click();
    await irParaAventuras(id, "jogar");
    return !li.querySelector(".carta-titulo, .carta-antes, .carta-detalhes, img") &&
      li.querySelector(".carta-status")?.textContent === "Sob a névoa" && !document.querySelector("#aventura-janela[open]");
  }, ids.campanha);
  ok(protegida, `${tag}: bloqueada sem título nem detalhe, com névoa, cadeado e motivo`);

  // Para medir as janelas abertas, simular acesso só no navegador, depois de provar as travas reais.
  const acesso = /\/api\/(missoes|campanhas|aventuras)\?/;
  await p.route(acesso, async (route) => {
    const response = await route.fetch(), json = await response.json();
    for (const item of [...(json.missoes || []), ...(json.sagas || []), ...(json.campanhas || [])]) {
      item.liberada = true;
      if (Array.isArray(item.atos)) for (const ato of item.atos) ato.liberada = true;
    }
    await route.fulfill({ response, json });
  });
  await p.reload(IR); await esperar(p, LOBBY);
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent) > 0);
  // A arte em cover, cartão por cartão: ocupa a capa inteira e não estica.
  {
    await abrirVista("jogar");
    const ruins = []; let total = 0, cripta = null;
    for (const r of "EDCBAS") {
      await abrirRank(r);
      // Os primeiros de cada rank e a Cripta: a arte só baixa perto da tela.
      const capas = await p.evaluate(async () => { const saida = [];
        const lis = [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].filter((li, i) => i < 4 || li.dataset.conteudo === "cripta-de-khorval");
        for (const li of lis) { li.scrollIntoView({ block: "center" });
          const img = li.querySelector(".carta-capa > img");
          // Espera a arte decodificar (antes: 2 s fixos, que sob carga acabavam com a Cripta em 0×0). Para cedo se a imagem
          // quebrou (baixou e não decodificou): aí a asserção reprova como sempre.
          for (let i = 0; img && i < 450 && !img.naturalWidth && !(img.complete && img.currentSrc); i++) await new Promise((f) => setTimeout(f, 100));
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
    await p.evaluate(() => irParaAventuras("cripta-de-khorval", "jogar")); await esperar(p, JANELA, "cripta-de-khorval");
    const capa = await p.evaluate(() => { const c = document.querySelector("#aventura-janela[open] .carta-capa"), a = c?.querySelector(":is(img, svg)");
      return c && a && { cheia: Math.abs(a.getBoundingClientRect().width - c.clientWidth) <= 1 && Math.abs(a.getBoundingClientRect().height - c.clientHeight) <= 1, cover: getComputedStyle(a).objectFit }; });
    ok(capa && capa.cheia && capa.cover === "cover", `${tag}: a janela da Cripta abre com a capa em cover`);
    await p.screenshot({ path: `${out}/cripta-${tag}.png` });
    await fecharJanela();
    // A prévia do mapa (21/12): nasce sob a névoa, como o começo da missão, e o fundo vem com a versão do conteúdo
    // do arquivo (o ?v=1 do JSON preso no cache de um ano deixava a faixa bege na Cripta).
    for (const id of ["cripta-de-khorval", "minas-do-rei-sem-sombra"]) {
      await p.evaluate((x) => irParaAventuras(x, "jogar"), id); await esperar(p, JANELA, id);
      const m = await p.evaluate(() => { const alvo = document.querySelector("#aventura-janela[open] .prep-mapa"); if (!alvo) return null;
        const veu = alvo.querySelector(".mp-veu"), mascara = veu && alvo.querySelector(veu.getAttribute("mask").slice(4, -1));
        const fundo = alvo.querySelector(".mp-camada-fundo image");
        return { veu: Boolean(veu && mascara) && getComputedStyle(veu).display !== "none" && Number(getComputedStyle(veu).opacity) > 0.5,
          cobertos: alvo.querySelectorAll(".mp-bruma").length, fundo: fundo?.getAttribute("href") || fundo?.dataset?.href || "" }; });
      ok(m && m.veu && m.cobertos >= 3 && /\.svg\?v=[0-9a-f]{10}$/.test(m.fundo),
        `${tag}: a prévia de ${id} nasce sob a névoa (${m?.cobertos} pontos cobertos) e o fundo tem a versão do arquivo (${m?.fundo})`);
      await p.locator("#aventura-janela[open] .prep-mapa").screenshot({ path: `${out}/previa-${id}-${tag}.png` }).catch(() => {});
      await fecharJanela();
    }
  }

  // O livro, dentro do rank.
  await abrirVista("jogar"); await abrirRank("B");
  await p.evaluate(() => document.querySelector("#aventuras-livro").click());
  await esperar(p, () => document.querySelectorAll("#achados-dialog[open] .achados-grupo").length > 0);
  const livro = await p.evaluate(() => ({ titulo: document.querySelector("#achados-titulo")?.textContent, grupos: document.querySelectorAll("#achados-dialog[open] .achados-grupo").length }));
  ok(/Livro dos Achados.*Rank B/.test(livro.titulo || "") && livro.grupos === 1, `${tag}: o Livro dos Achados abre no rank tocado (${livro.titulo}, ${livro.grupos} grupo)`);
  await p.screenshot({ path: `${out}/livro-${tag}.png` });
  await p.evaluate(() => document.querySelector("#achados-dialog").close());

  // O detalhe, de uma missão, de uma saga e de uma campanha: a mesma janela, por cima da lista. Cada uma fecha de um jeito.
  for (const [nome, id, fechar] of [["missão", "farol-de-vespera", "×"], ["saga", ids.saga, "fundo"], ["campanha", ids.campanha, "voltar"]]) {
    await p.evaluate((x) => irParaAventuras(x), id); await esperar(p, JANELA, id);
    const d = await p.evaluate(({ w, h }) => { const j = document.querySelector("#aventura-janela"); if (!j || !j.open) return null;
      const r = (e) => e.getBoundingClientRect(), caixa = r(j), corpo = j.querySelector(".aventura-janela-corpo"), rodape = j.querySelector(".aventura-janela-rodape");
      const mapas = [...j.querySelectorAll(".prep-mapa")].map(r), dentro = [...j.querySelectorAll(".aventura-etapas > li")];
      const titulo = document.getElementById(j.getAttribute("aria-labelledby"));
      return { modal: j.matches(":modal"), aria: j.getAttribute("aria-modal"), titulo: titulo && titulo.textContent, rank: j.querySelector(".aventura-janela-topo small").textContent,
        capa: Boolean(j.querySelector(".aventura-janela-corpo > .carta-capa :is(img, svg)")),
        fora: caixa.left < 0 || caixa.top < 0 || caixa.right > w + 0.5 || caixa.bottom > h + 0.5, larg: Math.round(caixa.width), alt: Math.round(caixa.height),
        centro: Math.abs(caixa.left - (w - caixa.right)) <= 2 && Math.abs(caixa.top - (h - caixa.bottom)) <= 2,
        mapas: mapas.length, mapa: mapas[0] && Math.round(mapas[0].width) + "×" + Math.round(mapas[0].height), etapas: dentro.length, cortada: dentro.some((e) => e.scrollWidth > e.clientWidth + 1),
        rola: getComputedStyle(corpo).overflowY, ladoCorpo: corpo.scrollWidth - corpo.clientWidth,
        rodape: !rodape.hidden && r(rodape).bottom <= caixa.bottom + 0.5 && r(rodape).top >= r(corpo).bottom - 0.5,
        botoes: [...rodape.querySelectorAll("button")].map((e) => e.textContent), texto: j.textContent,
        noMeio: document.querySelectorAll("#aventuras-lista > li:not([data-conteudo]), #aventuras-lista .aventura-bloco, #aventura-bloco, #aventuras-lista .prep-mapa").length }; }, { w, h });
    ok(d && d.modal && d.aria === "true" && d.titulo && d.rank.startsWith("Rank ") && d.capa && !d.noMeio,
      `${tag} ${nome}: o detalhe abre numa janela modal (aria-modal, título "${d?.titulo}", ${d?.rank}, capa), nada entre os cartões`);
    ok(d && d.mapas > 0 && d.etapas > 0 && !d.cortada && d.rola === "auto" && d.ladoCorpo <= 0,
      `${tag} ${nome}: a janela tem ${d?.mapas} mapa(s) (${d?.mapa}) e ${d?.etapas} objetivos, e rola por dentro`);
    ok(d && !/dificuldade|implacável/i.test(d.texto) && (!d.botoes.length || d.rodape),
      `${tag} ${nome}: ações no rodapé preso da janela, à vista, sem dificuldade (${d?.botoes.join(", ") || "bloqueada para este herói"})`);
    ok(d && !d.fora && (w < 640 ? d.larg >= w - 20 && d.alt >= h - 20 : d.larg <= 800 && d.larg >= 560 && d.centro),
      `${tag} ${nome}: ${w < 640 ? "quase a tela toda" : "centrada, largura de leitura"} (${d?.larg}×${d?.alt})`);
    // Foco preso: o Tab dá a volta dentro da janela, para frente e para trás.
    const preso = [];
    for (let i = 0; i < 14; i++) { await p.keyboard.press(i < 7 ? "Tab" : "Shift+Tab"); preso.push(await p.evaluate(() => document.querySelector("#aventura-janela").contains(document.activeElement))); }
    ok(preso.every(Boolean), `${tag} ${nome}: o foco fica preso na janela (${preso.filter(Boolean).length}/14 Tabs dentro)`);
    await p.screenshot({ path: `${out}/detalhe-${nome.replace("ã", "a")}-${tag}.png` });
    await fecharJanela();

    // Pelo cartão: a lista atrás não muda (mesmos nós, mesma altura, mesma rolagem) e nada vai ao servidor; fechar devolve
    // tudo como estava, com o foco no "Detalhes" do cartão.
    const foto = () => p.evaluate((x) => { const lis = [...document.querySelectorAll("#aventuras-lista > li")], li = lis.find((e) => e.dataset.conteudo === x);
      return { y: Math.round(scrollY), n: lis.length, marcados: lis.filter((e) => e.__marca === "antes").length, alturas: lis.map((e) => Math.round(e.getBoundingClientRect().height)).join(),
        topo: li && Math.round(li.getBoundingClientRect().top + scrollY) }; }, id);
    await p.evaluate((x) => { const li = [...document.querySelectorAll("#aventuras-lista > li")].find((e) => e.dataset.conteudo === x);
      document.querySelectorAll("#aventuras-lista > li").forEach((e) => { e.__marca = "antes"; });
      li.scrollIntoView({ block: "center" }); }, id);
    await p.waitForTimeout(300);
    const antes = await foto();
    pedidos = [];
    await p.evaluate(([x, alvo]) => [...document.querySelectorAll("#aventuras-lista > li")].find((e) => e.dataset.conteudo === x).querySelector(alvo).click(), [id, nome === "missão" ? ".carta-capa" : ".carta-detalhes"]);
    await esperar(p, JANELA, id);
    const aberta = await foto(), abriu = await janelaAberta();
    if (fechar === "×") await p.click("#aventura-janela .aventura-janela-topo .fechar-x");
    else if (fechar === "fundo") await p.mouse.click(3, Math.round(h / 2));
    else await p.goBack().catch(() => {});
    await esperar(p, SEM_JANELA);
    const depois = await foto();
    // As cargas que desenham a lista. Fora delas: o mapa da campanha (baixa na 1ª vez que ela abre) e o aviso de convite
    // novo, que o app consulta sozinho a cada tanto.
    const extra = pedidos.filter((u) => /^\/api\/(aventuras|sagas|missoes|missoes\/progresso|campanhas|grupos|personagens)(\?|$)/.test(u));
    const foco = await p.evaluate((x) => { const a = document.activeElement; return a && a.classList.contains("carta-detalhes") && a.closest("li")?.dataset.conteudo === x; }, id);
    const igual = (f) => f.y === antes.y && f.n === antes.n && f.marcados === antes.n && f.alturas === antes.alturas && f.topo === antes.topo;
    ok(abriu && igual(aberta), `${tag} ${nome}: tocar no cartão abre a janela e a lista atrás fica intacta (${antes.n} cartões, rolagem ${antes.y} → ${aberta.y})`);
    ok(!(await janelaAberta()) && igual(depois) && foco && !extra.length && p.url().startsWith(BASE),
      `${tag} ${nome}: fechar pelo ${fechar} volta à lista igual, na mesma rolagem (${depois.y}), foco no cartão${extra.length ? " (pedidos: " + extra.join(", ") + ")" : ""}`);
  }

  // A janela nasce animada e completa (adendo do Erick, 20/12): com o movimento ligado, a janela e o fundo entram com a
  // animação da casa; o que importa (capa, mapa, objetivos, recompensa ou requisitos, a ação) já está visível ao abrir, sem
  // nada recolhido nem "ver mais"; e o foco, o Esc e a volta do foco seguem valendo no meio da animação. Com a redução de
  // movimento pedida, nenhuma animação.
  {
    await p.emulateMedia({ reducedMotion: "no-preference" });
    const estados = [];
    for (const [nome, id] of [["missão", "farol-de-vespera"], ["saga", ids.saga], ["campanha", ids.campanha]]) {
      await p.evaluate(() => irParaAventuras(null, "jogar")).catch(() => {}); await p.waitForTimeout(300);
      // Logo ao abrir (sem esperar a animação acabar): o estado animado e o conteúdo inteiro.
      const a = await p.evaluate(async (x) => {
        const quando = performance.now();
        await irParaAventuras(x, "jogar");
        for (let i = 0; i < 60 && !document.querySelector("#aventura-janela")?.open; i++) await new Promise((f) => setTimeout(f, 50));
        const j = document.querySelector("#aventura-janela"); if (!j || !j.open) return null;
        const e = getComputedStyle(j), f = getComputedStyle(j, "::backdrop"), corpo = j.querySelector(".aventura-janela-corpo");
        const visivel = (s) => [...j.querySelectorAll(s)].filter((n) => n.checkVisibility());
        const acao = j.querySelector(".aventura-janela-rodape button"), r = acao && acao.getBoundingClientRect(), caixa = j.getBoundingClientRect();
        return { ms: Math.round(performance.now() - quando), animacao: e.animationName, duracao: e.animationDuration, fundo: f.animationName,
          rodando: j.getAnimations().map((n) => n.animationName).join(), status: j.dataset.status,
          capa: visivel(".aventura-janela-corpo > .carta-capa").length, mapas: visivel(".prep-mapa").length, esperaMapa: /Abrindo o mapa/.test(j.textContent),
          etapas: j.querySelectorAll(".aventura-etapas > li").length, etapasVisiveis: visivel(".aventura-etapas > li").length,
          recompensa: visivel(".aventura-recompensa").length,
          // A recompensa que o cartão anuncia também está na janela (uma aventura sem recompensa não tem o que mostrar).
          temRecompensa: /Recompensa:|Você ganhou:/.test([...document.querySelectorAll("#aventuras-lista > li")].find((li) => li.dataset.conteudo === x)?.textContent || ""), trava: visivel(".aventura-trava").length,
          acao: acao && acao.checkVisibility() ? acao.textContent : "", acaoNaTela: Boolean(r && r.top >= caixa.top && r.bottom <= caixa.bottom + 0.5),
          recolhido: j.querySelectorAll("details:not([open]), [aria-expanded=false]").length + [...j.querySelectorAll("button, a")].filter((b) => /ver mais|mostrar mais|ver tudo/i.test(b.textContent)).length,
          topo: corpo.scrollTop, rolaInteiro: corpo.scrollHeight <= corpo.clientHeight || getComputedStyle(corpo).overflowY === "auto",
          foco: document.activeElement && document.activeElement.classList.contains("fechar-x") };
      }, id);
      if (a) estados.push(a.status);
      const conteudo = a && a.capa && a.mapas > 0 && !a.esperaMapa && a.etapas > 0 && a.etapasVisiveis === a.etapas && (a.status !== "bloqueada" || a.trava) && a.recompensa >= Number(a.temRecompensa) && !a.recolhido && a.rolaInteiro && a.topo === 0;
      ok(a && a.animacao === "aventura-janela-entra" && a.fundo === "aventura-fundo-entra" && /aventura-janela-entra/.test(a.rodando) && a.duracao === "0.22s",
        `${tag} animada ${nome}: a janela nasce animada, com o fundo escurecendo junto (${a?.animacao} ${a?.duracao}, fundo ${a?.fundo}, rodando: ${a?.rodando || "nada"})`);
      ok(conteudo && (a.status === "bloqueada" || (a.acao && a.acaoNaTela)),
        `${tag} animada ${nome}: tudo visível ao abrir, sem clique dentro (capa, ${a?.mapas} mapa(s), ${a?.etapasVisiveis}/${a?.etapas} objetivos, ${a?.status === "bloqueada" ? "requisitos" : a?.acao || "sem ação"}; corpo no topo: ${a?.topo === 0 ? "sim" : a?.topo + " px"}; ${a?.recolhido} recolhido(s); ação ${a?.acaoNaTela ? "na tela" : "FORA da tela"}; trava ${a?.trava}, recompensa ${a?.recompensa} (cartão: ${a?.temRecompensa ? "tem" : "não tem"}); abriu em ${a?.ms} ms)`);
      if (nome === "missão") await p.screenshot({ path: `${out}/janela-animando-${tag}.png` });
      // No meio da animação: o foco está no ×, o Esc fecha e o foco volta para o cartão da lista.
      await p.keyboard.press("Escape"); await p.waitForTimeout(250);
      const fechou = await p.evaluate((x) => ({ aberta: document.querySelector("#aventura-janela").open,
        foco: document.activeElement?.closest("#aventuras-lista > li")?.dataset.conteudo === x }), id);
      ok(a && a.foco && !fechou.aberta && fechou.foco, `${tag} animada ${nome}: foco no × ao abrir, o Esc fecha e o foco volta ao cartão`);
    }

    ok(estados.length === 3 && estados.every((x) => x !== "bloqueada"), `${tag} animada: janelas liberadas conferidas (${estados.join(", ")})`);
    await p.emulateMedia({ reducedMotion: "reduce" });
    await p.evaluate(() => irParaAventuras("farol-de-vespera", "jogar")); await esperar(p, JANELA, "farol-de-vespera");
    const parado = await p.evaluate(() => { const j = document.querySelector("#aventura-janela");
      return j.open && { janela: getComputedStyle(j).animationName, fundo: getComputedStyle(j, "::backdrop").animationName, rodando: j.getAnimations().length }; });
    ok(parado && parado.janela === "none" && parado.fundo === "none" && !parado.rodando, `${tag}: com a redução de movimento, a janela abre sem animação (${JSON.stringify(parado)})`);
    await fecharJanela();
  }

  // Busca: só dentro do rank aberto, filtrando a lista dele; sem acento. O torneio mora num rank só:
  // acha o rank dele abrindo um por um, e a busca roda lá dentro.
  const campo = "#aventuras-achar input";
  await abrirVista("jogar");
  let rankDoTorneio = null;
  for (const r of "EDCBAS") { await abrirRank(r); if ((await lista()).some((x) => x.titulo === "O torneio da taça rachada")) { rankDoTorneio = r; break; } }
  ok(Boolean(rankDoTorneio), `${tag}: o torneio da taça rachada está na lista do rank ${rankDoTorneio}`);
  await p.fill(campo, "TORNEIO da taca"); await p.waitForTimeout(600);
  const t = await lista();
  ok(t.length === 1 && t[0].titulo === "O torneio da taça rachada", `${tag}: dentro do rank ${rankDoTorneio}, a busca acha pelo nome, sem acento (${t.map((x) => x.titulo).join(", ")})`);
  await p.screenshot({ path: `${out}/busca-${tag}.png` });
  await p.fill(campo, ""); await p.waitForTimeout(500);
  await p.unroute(acesso);
  // De volta à vista dos cartões de rank (página recarregada, nenhum rank escolhido): o campo some de novo.
  await p.reload(IR); await esperar(p, LOBBY);
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent) > 0, null, { timeout: PRAZO }).catch(() => {});
  await p.waitForTimeout(500);
  ok(!(await p.evaluate(() => document.querySelector("#aventuras-achar").checkVisibility())),
    `${tag}: de volta aos cartões de rank, o campo de busca some de novo`);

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
  // A janela é a moldura; dentro dela, a mesma regra.
  await p.evaluate(() => irParaAventuras("farol-de-vespera")); await esperar(p, JANELA, "farol-de-vespera");
  const naJanela = await p.evaluate(() => {
    const j = document.querySelector("#aventura-janela");
    const caixa = (e) => { if (!e.checkVisibility()) return false; const c = getComputedStyle(e);
      return ["Top", "Right", "Bottom", "Left"].every((l) => parseFloat(c["border" + l + "Width"]) > 0 && c["border" + l + "Style"] !== "none"); };
    const achados = [];
    j.querySelectorAll("*").forEach((e) => {
      if (!caixa(e) || e.matches("button, input, select, textarea")) return;
      for (let pai = e.parentElement; pai && pai !== j; pai = pai.parentElement) if (caixa(pai)) { achados.push((pai.id || pai.className) + " > " + (e.id || e.className)); break; }
    });
    return j.open ? achados : ["janela fechada"];
  });
  ok(!naJanela.length, `${tag}: nenhuma caixa dentro de caixa na janela do detalhe${naJanela.length ? " (" + naJanela.slice(0, 4).join("; ") + ")" : ""}`);
  await fecharJanela();

  await p.evaluate(() => document.querySelector("#aventuras-vista-andamento").click());
  await esperar(p, () => document.querySelector("#aventuras-vista-andamento")?.getAttribute("aria-selected") === "true"
    && /^\d/.test(document.querySelector("#aventuras-andamento-conta")?.textContent || "") && Boolean(document.querySelector("#aventuras-lista .carta-carrossel")));
  ok(await p.evaluate(() => Boolean(document.querySelector("#aventuras-lista .carta-carrossel")?.checkVisibility())
    && [...document.querySelectorAll("#aventuras-lista .carta-acao")].some((e) => e.textContent === "Continuar") && parseInt(document.querySelector("#aventuras-andamento-conta").textContent, 10) >= 1), `${tag}: Em andamento mostra a aventura começada, com a contagem`);
  await p.screenshot({ path: `${out}/em-andamento-${tag}.png` });
  for (const tema of ["light", "dark"]) {
    await p.evaluate((t) => document.documentElement.setAttribute("data-theme", t), tema); await p.waitForTimeout(250);
    const botoes = await p.evaluate(() => {
      const tela = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
      const rgb = (cor) => { tela.clearRect(0, 0, 1, 1); tela.fillStyle = cor; tela.fillRect(0, 0, 1, 1); return [...tela.getImageData(0, 0, 1, 1).data]; };
      const luz = (c) => { const [r, g, b] = c.map((x) => { const v = x / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
      return [...document.querySelectorAll("#aventuras-lista .carta-acoes > button")].filter((b) => b.checkVisibility()).map((b) => {
        const e = getComputedStyle(b), f = rgb(e.backgroundColor), t = rgb(e.color), [x, y] = [luz(f), luz(t)].sort((m, n) => n - m);
        return { texto: b.textContent, cor: Math.max(...f.slice(0, 3)) - Math.min(...f.slice(0, 3)), opaco: f[3], contraste: (x + 0.05) / (y + 0.05) }; });
    });
    const cinzas = botoes.filter((x) => x.cor < 20 || x.opaco < 250 || x.contraste < 4.5);
    ok(["Detalhes", "Abandonar"].every((t) => botoes.some((x) => x.texto === t)) && !cinzas.length,
      `${tag} ${tema}: botões dos cartões com cor da paleta, nenhum cinza (menor contraste ${Math.min(...botoes.map((x) => x.contraste)).toFixed(1)}:1)${cinzas.length ? " (" + JSON.stringify(cinzas[0]) + ")" : ""}`);
    await p.screenshot({ path: `${out}/botoes-${tema}-${tag}.png` });
  }
  await p.evaluate(() => document.documentElement.setAttribute("data-theme", "light"));
  await p.evaluate(() => document.querySelector("#aventuras-vista-historico").click()); await p.waitForTimeout(500);
  // Cartão 379 (R18): a grade de ranks é só de Para jogar; o Histórico vazio diz o que vai aparecer ali, sem a grade.
  ok(await p.evaluate(() => document.querySelector("#historico-vazio").checkVisibility() && !document.querySelector("#aventuras-ranks").checkVisibility()), `${tag}: Histórico sem concluídas diz o que vai aparecer ali, sem a grade de ranks`);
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

  // O botão principal da janela a partir de Aventuras (só numa largura, porque mexe na aventura da semente).
  // Com o portão do #328, o caminho da Guilda abre o Farol — e a semente já começou o Farol, então o botão da janela
  // é "Continuar": ele abre o diálogo de retomar e, confirmado, entra na mesa e fecha a janela, sem criar aventura
  // nova. (Criar do zero pela janela é o que a seção "depois do Farol" confere, com a Prova do herói veterano.)
  // Antes do portão, este bloco clicava "Iniciar" e contava +1 saga; a premissa expirou com o #328, não com o modal.
  if (w === 412) {
    const antes = await contarSagas(token);
    await p.evaluate(() => document.querySelector("#aventuras-vista-jogar").click());
    await p.evaluate(() => irAGuilda());
    await esperar(p, () => document.querySelector("#aventura-janela")?.open && document.querySelector("#prep-iniciar")?.checkVisibility());
    await p.evaluate(() => document.querySelector("#prep-iniciar").click());
    await esperar(p, () => Boolean(document.querySelector('#retomar-dialog[open] [data-retomar="continuar"]')) || document.querySelector("#jogo")?.checkVisibility());
    await p.evaluate(() => document.querySelector('#retomar-dialog[open] [data-retomar="continuar"]')?.click());
    await esperar(p, () => document.querySelector("#jogo")?.checkVisibility() && !document.querySelector("#aventura-janela")?.open);
    const depois = await contarSagas(token);
    ok(depois === antes && await p.evaluate(() => document.querySelector("#jogo")?.checkVisibility()) && !(await janelaAberta()),
      `${tag}: "Continuar" na janela retoma a aventura (${antes} → ${depois}), fecha a janela e abre a mesa`);
  }
  // Fase 4.2+4.4: a mesa de uma missão, da porta ao saguão e à primeira rodada.
  {
    await p.evaluate(() => mostrarLobby()); await esperar(p, LOBBY);
    await p.evaluate(() => irParaAventuras("farol-de-vespera"));
    await esperar(p, () => document.querySelector("#aventura-janela")?.open && document.querySelector("#aventura-janela").dataset.conteudo === "farol-de-vespera"
      && document.querySelector("#prep-mesa")?.checkVisibility());
    const acao = await p.evaluate(() => { const r = (q) => document.querySelector(q).getBoundingClientRect();
      const a = r("#prep-iniciar"), b = r("#prep-mesa"); return { vis: document.querySelector("#prep-mesa").checkVisibility(), dif: Math.abs(a.height - b.height) + Math.abs(a.top - b.top), alvo: b.height }; });
    ok(acao.vis && acao.alvo >= 36 && acao.dif <= 2, `${tag}: "Abrir mesa" ao lado do botão principal, da mesma altura (${acao.alvo}px)`);
    ok(await p.evaluate(() => ["#prep-iniciar", "#prep-mesa"].every((s) => document.querySelector(s)?.closest("#aventura-janela[open] .aventura-janela-rodape"))), `${tag}: "Jogar solo" e "Abrir mesa" moram no rodapé da janela`);
    await p.evaluate(() => document.querySelector("#prep-mesa").click());
    await esperar(p, () => Boolean(document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')) || document.querySelector("#grupo-preparo")?.checkVisibility());
    await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click());
    // O saguão desenhado com a resposta da sala (os assentos contados).
    await esperar(p, () => document.querySelector("#grupo-preparo")?.checkVisibility() && Boolean(document.querySelector("#saguao-assentos")?.dataset.lugares)
      && document.querySelectorAll("#saguao-assentos > li").length > 0);
    ok(!(await janelaAberta()), `${tag}: abrir a mesa fecha a janela antes do saguão`);
    const linhas = await p.evaluate(() => { const y = {}; document.querySelectorAll("#saguao-assentos > li").forEach((e) => { const t = Math.round(e.getBoundingClientRect().top); y[t] = (y[t] || 0) + 1; }); return Object.values(y); });
    // Cartão 384 (R51): o anfitrião sozinho na mesa de 8 vê o assento dele, 2 vagas (até o mínimo + 1) e "+5 vagas".
    ok(linhas.reduce((x, y) => x + y, 0) === 4 && new Set(linhas).size === 1, `${tag}: saguão com 3 assentos e "+5 vagas" em linha cheia (${linhas.join(" + ")})`);
    const vaza = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    ok(vaza[0] <= vaza[1] + 1, `${tag} saguão: nada vaza para o lado`);
    await p.screenshot({ path: `${out}/saguao-${tag}.png` });
    const { mesas } = await api("/api/grupos", null, token);
    const sala = mesas.find((m) => m.estado === "lobby");
    // 21/12: o amigo entra pelo link da sala (o código de 6 letras saiu).
    const { jogadores } = await api(`/api/grupos/${sala.id}`, null, token);
    // Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados; o link é de quem está pronto
    // (parte 2), então vem na resposta do aceite.
    const { link } = await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: jogadores.find((j) => j.voce).personagemId }, token);
    await api("/api/salas/entrar", { token: link }, amigo.token);
    await api(`/api/grupos/${sala.id}/aceitar`, { personagemId: amigo.ficha }, amigo.token);
    await api(`/api/grupos/${sala.id}/iniciar`, {}, token);
    // A tela do anfitrião descobre sozinha que a mesa começou (consulta o servidor de tempos em tempos).
    // Cartão 375: a mesa monta o componente único em #grupo-partida; a presença (um .grupo-heroi por herói) fica logo
    // abaixo da Cena e a ação (#grupo-acao) segue à vista: a folha da votação e a bandeja do cartão 105 saíram.
    const emJogo = () => document.querySelector("#grupo-mesa[data-em-jogo]") && document.querySelector("#grupo-acao")?.checkVisibility()
      && document.querySelectorAll("#grupo-partida .mt-presenca .grupo-heroi").length === 2;
    await esperar(p, emJogo);
    ok(await p.evaluate(emJogo), `${tag}: a missão começa na mesa com 2 heróis`);
    const vazaMesa = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    ok(vazaMesa[0] <= vazaMesa[1] + 1, `${tag} mesa: nada vaza para o lado`);
    await p.screenshot({ path: `${out}/mesa-${tag}.png` });
    // Cartão 375: o voto é a escolha de "O que fazer agora" no painel Missão (no celular, a folha Missão), com a pergunta
    // junto; nenhum botão de voto coberto, sem atalho "Votar na decisão" e um "Faltam" só na tela (o da presença).
    await p.evaluate(() => { const f = document.querySelector('#grupo-partida .jogo-folhas [data-folha-aba="grupo-tab-missao"]'); if (f?.checkVisibility()) f.click(); });
    const VOTO = '#grupo-partida .atalho[data-tipo="voto"]';
    await esperar(p, (s) => { const v = [...document.querySelectorAll(s)]; return v.length >= 2 && v.every((b) => { const r = b.getBoundingClientRect();
      const t = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return t === b || b.contains(t); }); }, VOTO);
    const votos = await p.evaluate((s) => [...document.querySelectorAll(s)].map((b) => { const r = b.getBoundingClientRect();
      const t = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return { livre: t === b || b.contains(t), altura: r.height, rotulo: b.textContent.trim() }; }), VOTO);
    ok(votos.length >= 2 && votos.every((v) => v.livre && v.altura >= 44), `${tag}: os ${votos.length} votos ficam à vista e com 44 px${votos.every((v) => v.livre && v.altura >= 44) ? "" : " " + JSON.stringify(votos)}`);
    const folhaVoto = await p.evaluate(() => ({
      atalho: [...document.querySelectorAll("button")].filter((b) => b.checkVisibility() && /Votar na decis/.test(b.textContent)).length,
      faltam: [...document.querySelectorAll("#grupo-mesa *")].filter((e) => e.checkVisibility() && !e.children.length && /Faltam/.test(e.textContent)).length }));
    ok(folhaVoto.atalho === 0 && folhaVoto.faltam === 1, `${tag}: com o voto aberto, sem "Votar na decisão" e com um "Faltam" só (${folhaVoto.faltam})`);
    // C-09/C-23: a pergunta da votação se lê inteira junto das opções (o componente não corta a pergunta).
    const pergunta = await p.evaluate(() => { const q = document.querySelector("#grupo-partida .mt-pergunta");
      return q ? { vis: q.checkVisibility(), inteira: q.scrollHeight <= q.clientHeight + 1 && q.textContent.trim().length > 0 } : { vis: false, inteira: false }; });
    ok(pergunta.vis && pergunta.inteira, `${tag}: a pergunta da votação à vista e inteira, junto dos votos`);
    await p.screenshot({ path: `${out}/votacao-${tag}.png` });
    await p.evaluate((s) => document.querySelector(s).click(), VOTO);
    await esperar(p, (s) => Boolean(document.querySelector(s + '[aria-pressed="true"]')), VOTO);
    ok(await p.evaluate((s) => Boolean(document.querySelector(s + '[aria-pressed="true"]')), VOTO), `${tag}: o voto fica marcado`);
    await p.evaluate(() => document.querySelector("#grupo-partida .coluna-painel .folha-fechar")?.checkVisibility() && document.querySelector("#grupo-partida .coluna-painel .folha-fechar").click());
    await p.evaluate(() => document.querySelector("#grupo-voltar").click());
    await esperar(p, () => document.querySelector("#aventuras-vista-andamento")?.getAttribute("aria-selected") === "true"
      && [...document.querySelectorAll("#aventuras-lista .carta-acao")].some((e) => /mesa|Sua ação|sala/.test(e.textContent)));
    const volta = await p.evaluate(() => ({ andamento: document.querySelector("#aventuras-vista-andamento").getAttribute("aria-selected"),
      linhas: [...document.querySelectorAll("#aventuras-lista .carta-acao")].filter((e) => /mesa|Sua ação|sala/.test(e.textContent)).length, semCodigo: !document.querySelector("#amigos-codigo-form, #amigos-codigo") }));
    ok(volta.andamento === "true" && volta.linhas >= 1 && volta.semCodigo, `${tag}: voltar da mesa cai em Em andamento, com a mesa e sem campo de código (${volta.linhas})`);
    await p.evaluate(() => document.querySelector("#aventuras-lista").scrollIntoView()); await p.waitForTimeout(300);
    await p.screenshot({ path: `${out}/mesas-${tag}.png` });
    await api(`/api/grupos/${sala.id}/sair`, {}, amigo.token);
    await api(`/api/grupos/${sala.id}/sair`, {}, token);
  }
  ok(!erros.length, `${tag}: sem erro de JavaScript${erros.length ? " (" + erros.slice(0, 3).join(" | ") + ")" : ""}`);
  await ctx.close();
}
// Depois da primeira missão: a Prova entra no rank E, em primeiro e como única aberta, e o caminho da Guilda leva até ela.
// "Jogar solo" a partir de Aventuras (só numa largura, porque cria uma aventura).
for (const [w, h] of [[360, 640], [1366, 768], [412, 892]]) {
  const tag = `${w}x${h} depois do Farol`;
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, veterano.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/", IR); await esperar(p, LOBBY);
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent) > 0, null, { timeout: PRAZO }).catch(() => {});
  await p.waitForTimeout(500);
  const vistos = {};
  for (const r of "EDCBAS") {
    await p.evaluate((x) => document.querySelector(`#aventuras-ranks [data-rank="${x}"]`).click(), r); await p.waitForTimeout(150);
    // Cartão 379 (R17): as trancadas pelo mesmo motivo contam pelo bloco (data-conteudos), depois das cartas.
    vistos[r] = await p.evaluate(() => [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].map((e) => ({ id: e.dataset.conteudo, trancada: Boolean(e.querySelector(".carta-cadeado")) }))
      .concat([...document.querySelectorAll("#aventuras-lista > li.aventuras-trancadas")].flatMap((e) => e.dataset.conteudos.split(" ").map((id) => ({ id, trancada: true })))));
  }
  const faltam = [..."EDCBAS"].flatMap((r) => doRank(r).filter((id) => !vistos[r].some((x) => x.id === id)));
  const abertas = Object.values(vistos).flat().filter((x) => !x.trancada).map((x) => x.id);
  ok(!faltam.length && vistos.E[0]?.id === PROVA && abertas.join() === PROVA, `${tag}: os 6 ranks com tudo, a Prova em primeiro no rank E e só ela aberta (abertas: ${abertas.join(", ")}${faltam.length ? "; faltam " + faltam.slice(0, 4).join(", ") : ""})`);
  await p.evaluate(() => irAGuilda());
  await esperar(p, () => document.querySelector("#aventura-janela")?.open && document.querySelector("#prep-iniciar")?.checkVisibility());
  // Com o detalhe em janela (#327), quem guarda o conteúdo aberto é a própria janela (dataset.conteudo do dialog),
  // não um data-aberto no cartão da lista: a prova lê a janela, com a mesma força de antes.
  const alvo = await p.evaluate(() => [document.querySelector("#aventura-janela[open]")?.dataset.conteudo, document.querySelector("#prep-iniciar")?.textContent]);
  ok(alvo[0] === PROVA && alvo[1] === "Jogar solo", `${tag}: o caminho da Guilda abre a Prova, pronta para iniciar (${alvo.join(", ")})`);
  await p.screenshot({ path: `${out}/prova-${w}x${h}.png` });
  if (w === 412) {
    const antes = await contarSagas(veterano.token);
    await p.evaluate(() => document.querySelector("#prep-iniciar").click());
    await esperar(p, () => Boolean(document.querySelector("#jogar-aviso-deck[open], dialog.confirmar[open]")) || document.querySelector("#jogo")?.checkVisibility());
    await p.evaluate(() => { const d = document.querySelector("#jogar-aviso-deck[open]"); if (d) d.querySelector("[data-jogar-assim]").click(); });
    await esperar(p, () => Boolean(document.querySelector("dialog.confirmar[open]")) || document.querySelector("#jogo")?.checkVisibility());
    await p.evaluate(() => document.querySelector('dialog.confirmar[open] [data-resposta="sim"]')?.click());
    await p.waitForFunction(() => document.querySelector("#jogo")?.checkVisibility(), null, { timeout: PRAZO }).catch(() => {}); // máquina lenta: espera a mesa, não um tempo fixo
    const lista = await api("/api/sagas", null, veterano.token), sagas = Array.isArray(lista) ? lista : lista.sagas || [];
    ok(sagas.length === antes + 1 && sagas.some((x) => x.roteiroId === PROVA) && await p.evaluate(() => document.querySelector("#jogo")?.checkVisibility()),
      `${tag}: "Jogar solo" em Aventuras cria a aventura (${antes} → ${sagas.length}) e abre a mesa`);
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
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/", IR); await esperar(p, LOBBY);
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => document.querySelector("#aventuras-ranks [data-bloqueado]"), null, { timeout: PRAZO }).catch(() => {});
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
  const conta = await cadastrar(usuario + "d" + w);
  const nilo = await api("/api/personagens", { nome: "Nilo", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "desiste fácil",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, conta.token);
  const corrida = await api("/api/sagas", { personagemId: nilo.id }, conta.token);
  await api(`/api/sagas/${corrida.id}/turnos`, { abertura: true }, conta.token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: "reduce", isMobile: w < 768, hasTouch: w < 768 });
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, conta.token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const erros = []; p.on("pageerror", (e) => erros.push(e.message));
  await p.goto(BASE + "/", IR); await esperar(p, LOBBY);
  const cartao = '#aventuras-lista > li[data-conteudo="farol-de-vespera"]';
  const abrir = async (vista) => { await p.evaluate((v) => irParaAventuras(null, v), vista);
    // Fora de Para jogar não há grade de ranks (cartão 379, R18): a lista assentou quando o painel deixa de estar ocupado.
    await esperar(p, (v) => document.querySelector("#aventuras-vista-" + v)?.getAttribute("aria-selected") === "true"
      && !document.querySelector("#aventuras-painel").hasAttribute("aria-busy"), vista);
    await p.waitForFunction((s) => document.querySelector(s), cartao, { timeout: PRAZO }).catch(() => {}); }; // máquina lenta: espera o cartão chegar
  // Responder espera a pergunta fechar e, no "sim", o servidor confirmar: o cartão some de Em andamento (ou a janela fecha).
  const responder = async (r) => { await p.evaluate((x) => document.querySelector(`dialog.confirmar[open] [data-resposta="${x}"]`).click(), r);
    await esperar(p, () => !document.querySelector("dialog.confirmar[open]"));
    if (r === "sim") await esperar(p, (s) => !document.querySelector(s) && !document.querySelector("#aventura-janela")?.open, cartao); };
  const ver = () => p.evaluate((s) => { const li = document.querySelector(s); return li && { botoes: [...li.querySelectorAll(".carta-acoes button")].map((x) => x.textContent), numeros: li.querySelector(".carta-numeros").textContent, selo: li.querySelector(".carta-status")?.textContent || "",
    alvo: li.querySelector(".carta-abandonar")?.getBoundingClientRect().height }; }, cartao);
  const pedir = async () => { await p.evaluate((s) => document.querySelector(s + " .carta-abandonar").click(), cartao);
    await esperar(p, () => Boolean(document.querySelector("dialog.confirmar[open]"))); return p.evaluate(() => document.querySelector("dialog.confirmar[open]")?.textContent || ""); };
  await abrir("andamento");
  const antes = await ver();
  ok(antes?.botoes.join() === "Continuar,Detalhes,Abandonar" && antes.alvo >= 44, `${tag}: o cartão em andamento tem Abandonar à vista (${antes?.botoes.join(", ")}; ${antes?.alvo}px)`);
  const pergunta = await pedir();
  await p.screenshot({ path: `${out}/abandonar-${w}x${h}.png` });
  await responder("nao");
  ok(/^Abandonar .*\?/.test(pergunta) && /volta para Para jogar/.test(pergunta) && await ver(), `${tag}: pergunta antes, e "Voltar" não muda nada`);
  // O Abandonar de dentro da janela: pergunta, fecha a janela quando a aventura sai de Em andamento.
  await p.evaluate((s) => document.querySelector(s + " .carta-detalhes").click(), cartao); await esperar(p, JANELA, "farol-de-vespera");
  const naJanela = await p.evaluate(() => { const j = document.querySelector("#aventura-janela"); return { aberta: j.open, botoes: [...j.querySelectorAll(".aventura-janela-rodape button")].map((b) => b.textContent) }; });
  await p.evaluate(() => document.querySelector("#prep-abandonar").click()); await esperar(p, () => Boolean(document.querySelector("dialog.confirmar[open]")));
  const perguntaJanela = await p.evaluate(() => document.querySelector("dialog.confirmar[open]")?.textContent || "");
  await p.screenshot({ path: `${out}/abandonar-janela-${w}x${h}.png` });
  await responder("sim");
  const fechou = await p.evaluate(() => !document.querySelector("#aventura-janela").open);
  ok(naJanela.aberta && naJanela.botoes.join() === "Continuar,Abandonar" && /^Abandonar .*\?/.test(perguntaJanela) && fechou,
    `${tag}: Abandonar dentro da janela (${naJanela.botoes.join(", ")}) pergunta e, feito, fecha a janela`);
  const naLista = (await api("/api/sagas", null, conta.token)).length, some = !(await ver());
  await p.evaluate(() => irParaAventuras("farol-de-vespera", "jogar"));
  await esperar(p, (s) => document.querySelector("#aventura-janela")?.open && document.querySelector("#aventura-janela").dataset.conteudo === "farol-de-vespera"
    && Boolean(document.querySelector(s)), cartao);
  const volta = await ver(), iniciar = await p.evaluate(() => document.querySelector("#aventura-janela[open] #prep-iniciar")?.textContent);
  await p.keyboard.press("Escape"); await esperar(p, SEM_JANELA);
  ok(some && naLista === 0 && !/Etapas/.test(volta?.numeros) && !volta.selo && iniciar === "Jogar solo", `${tag}: sai de Em andamento e volta para Para jogar do começo (${volta?.numeros}, ${iniciar})`);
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
        const gravura = [...document.querySelectorAll("#aventuras-lista .carta-carrossel:not([data-status=bloqueada]) .carta-capa > svg.banner-svg")].length;
        const ult = window.filme[window.filme.length - 1];
        if (!ult || ult.foto !== foto || ult.gravura !== gravura) window.filme.push({ foto, gravura, contas, n: cartoes.length }); }
      window.filmando = requestAnimationFrame(quadro); }; quadro(); };
    window.filmar(); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(PRAZO);
  const assentar = async () => { await p.waitForFunction(() => /^\d/.test(document.querySelector("#aventuras-ranks .rank-conta")?.textContent || ""), null, { timeout: PRAZO }).catch(() => {}); await p.waitForTimeout(3500); };
  // Aqui o tempo fixo é de propósito: é a janela em que o filme procura uma piscada. O que muda (22/12) é que ela só
  // começa quando a lista já chegou ao filme; sob carga, 3 s contados do toque acabavam antes de a lista aparecer.
  const LISTA_NO_FILME = () => (window.filme || []).some((q) => !/^[… ]*$/.test(q.contas) || q.n);
  const conferir = async (momento) => {
    const filme = await p.evaluate(() => window.filme);
    const listas = filme.filter((q) => !/^[… ]*$/.test(q.contas) || q.n), passos = new Set(listas.map((q) => q.foto)).size;
    ok(listas.length > 0 && passos === 1 && !filme.some((q) => q.gravura),
      `${w}x${h} rede lenta, ${momento}: da espera direto para a lista final, sem banner antigo (${passos} lista(s), ${filme.filter((q) => q.gravura).length} quadro(s) com gravura; contas: ${[...new Set(filme.map((q) => q.contas))].slice(0, 5).join(" → ")})`);
  };
  // A frio, com o rank já aberto: a vista Em andamento abre no rank da aventura mais recente.
  await p.goto(BASE + "/"); await assentar(); await conferir("a frio, Para jogar");
  for (const vez of ["a frio", "a quente"]) {
    await p.evaluate(() => { irParaTela("herois"); window.filme = []; irParaAventuras(null, "andamento"); });
    await esperar(p, LISTA_NO_FILME); await p.waitForTimeout(3000);
    await conferir(vez + ", Em andamento");
  }
  await p.evaluate(() => { document.querySelector("#aventuras-vista-jogar").click(); document.querySelector('#aventuras-ranks [data-rank="E"]').click(); }); await p.waitForTimeout(1800);
  ok(await p.evaluate(() => window.filme.every((q) => !q.gravura) && document.querySelectorAll("#aventuras-lista img.banner-pintura, #aventuras-lista [data-status=bloqueada] .banner-nevoa").length > 0), `${w}x${h} rede lenta: abrir um rank não passa pela gravura antiga`);
  await p.reload(); await assentar(); await conferir("a quente, recarregando");
  // Na volta da partida: a lista de antes não aparece para trocar depois.
  await p.evaluate(() => { document.querySelector("#aventuras-vista-andamento").click(); window.filme = []; document.querySelector("#inicio").click(); }); await p.waitForTimeout(4000);
  await conferir("na volta da partida");
  await ctx.close();
}
await b.close();
console.log(falhas ? `\n${falhas} falha(s).` : `\nTudo certo. Capturas em ${out}`);
process.exit(falhas ? 1 : 0);
