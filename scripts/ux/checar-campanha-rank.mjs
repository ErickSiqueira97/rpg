// Reteste de 10/12/2026: a trava de rank da Campanha. O cartão lê a Guilda resumida que o servidor manda em cada
// herói de GET /api/personagens (`guilda`: rank, semRank, criadoNaGuilda, heroiAntigo), a mesma conta de
// app/guilda.acesso. Em 360×740 e 1440×900:
//   1. herói criado na Guilda, sem rank: todos os cartões de campanha "Bloqueada", com cadeado e "Rank X exigido", nenhum
//      "Abrir mesa", e nenhum segundo aviso da Prova;
//   2. o mesmo herói com a ficha no formato do staging (sem o bloco "guilda" dentro de `ficha`): continua travado;
//   3. herói antigo (sem criadoNaGuilda): a régua é a mesma do herói novo (ver o repin abaixo);
//   4. herói com rank E (fez a Prova): as campanhas de rank E liberadas, com "Abrir mesa"; as de rank D para cima travadas,
//      sem aviso de Prova;
//   5. o servidor continua juiz: abrir sala sem rank dá 409 "rank_insuficiente" com "Esta campanha pede rank …".
// Repin de 22/12 (frente checadores-familia), o mundo que mudou:
//   - a aba Campanha (#tela-tab-grupo, #grupo-catalogo) virou parte de Aventuras (#306, #322): os cartões de campanha
//     moram na lista de cada rank, ao lado das missões; aqui se leem os de campanha (ids de /api/aventuras) em todos os
//     ranks da visão Todas. "Abrir sala" virou "Abrir mesa", na janela do detalhe (#prep-mesa);
//   - o catálogo saiu de GET /api/grupos (`historias`) para /api/aventuras (`campanhas`); eram 12, hoje são as que o
//     servidor tiver (a contagem vem dele, não de um número fixo). Cada cartão confere com o `liberada` e o `rankMinimo`
//     que o servidor manda para aquele herói (evento no ar abre a mesa dele a todos: o cartão segue o servidor);
//   - o aviso único "Faça a Prova da Guilda para liberar 12 campanhas" saiu por decisão (emenda de 20/12 19:04, #322/#328:
//     "o cadeado e a sequência do portão mostram o caminho"; #368 tirou a faixa da Guilda): a asserção vira "nenhum aviso
//     da Prova repetido (no máximo um em Aventuras), nenhum botão de Prova no cartão" e "o caminho aparece na trava"
//     (o que falta, vindo do servidor, na janela do detalhe);
//   - herói antigo: a régua única (decisão do Erick, 20/12 19:04, #328; app/guilda.acesso: "sem exceção de herói antigo")
//     inverteu o caso 3. Antes ele era simulado no navegador; agora é um herói antigo DE VERDADE no servidor (sem a marca
//     criadoNaGuilda no banco), e a asserção é que ele fica sob a mesma trava do herói novo.
// Repin de 01/01/2027 (cartão 379 · R17, depois do cartão 365):
//   - o cadeado diz o motivo verdadeiro do servidor (365): "Rank X exigido" saiu; a carta mostra o primeiro motivo de
//     `faltam` (ou "… liberada no rank X" quando o rank é a trava), e a asserção confere contra o `faltam` do servidor;
//   - as campanhas travadas pelo mesmo motivo de outras aventuras moram no bloco das trancadas ("Abrem quando você …"),
//     com os ids em data-conteudos: cada uma conta uma vez, travada, e o bloco diz o caminho inteiro do servidor;
//   - a carta travada não abre a janela do detalhe desde o cartão 131 (sem "Detalhes"): o "caminho na janela" vira
//     "tocar a travada não abre nada e o caminho está na trava". O checador morria aqui (TypeError) na main 9caad8c5.
// Entrada pelo caminho do jogador novo: cadastro com o aceite do termo, herói, o Farol (abertura), a conclusão do Farol e
// a Prova até o rank E. Cada passo é conferido contra o servidor; semente que falha para o roteiro.
// Servidor local, modo falso e banco temporário (o mesmo DATABASE_PATH nos dois lados):
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm install --no-save --prefix /tmp/pw playwright  (fora do repositório, como no CI)
//   DATABASE_PATH=/tmp/rpg-ci.sqlite NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-campanha-rank.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const BANCO = process.env.DATABASE_PATH || "/tmp/rpg-ci.sqlite";
const out = process.argv[2] || "/tmp/campanha-rank";
const TAMANHOS = [[360, 740], [1440, 900]];
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  let dados = {};
  try { dados = JSON.parse(texto); } catch { /* turno em fluxo */ }
  return { status: r.status, ...dados };
}
// Semente que não chega aonde deve é falha e para aqui: conferir trava de uma conta que nem chegou lá seria passe livre.
const semente = (c, m, r) => { ok(c, `semente: ${m}` + (c ? "" : ` (${r ? r.status + " " + (r.codigo || "") + " " + (r.mensagem || r.detail || "") : "sem resposta"})`));
  if (!c) { console.log(`${falhas} falha(s)`); process.exit(1); } };
// Muda a ficha no banco do servidor local (o narrador falso não fecha missão; o herói antigo é de antes da Prova).
const mexerNaFicha = (fichaId, codigo) => execFileSync("python3", ["-c", `import json, os, sqlite3, sys
if not os.path.exists(sys.argv[1]): sys.exit("banco do servidor não encontrado: " + sys.argv[1] + " (use o mesmo DATABASE_PATH do servidor)")
c = sqlite3.connect(sys.argv[1], timeout=20)
ficha = json.loads(c.execute("SELECT sheet_json FROM characters WHERE id = ?", (sys.argv[2],)).fetchone()[0])
${codigo}
c.execute("UPDATE characters SET sheet_json = ? WHERE id = ?", (json.dumps(ficha, ensure_ascii=False), sys.argv[2]))
c.commit()`, BANCO, fichaId], { stdio: "inherit" });
async function conta(prefixo) {
  const cad = await api("/api/cadastro", { usuario: prefixo + Date.now().toString(36) + Math.floor(Math.random() * 1e4), senha: "senha-de-teste-123", termo: true });
  semente(Boolean(cad.token), `${prefixo}: conta nova com o termo de conduta aceito no cadastro`, cad);
  const f = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, cad.token);
  semente(Boolean(f.id), `${prefixo}: herói criado`, f);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, cad.token);
  // O Farol: a primeira missão do herói novo, com a abertura narrada.
  const farol = await api("/api/sagas", { personagemId: f.id }, cad.token);
  semente(farol.status === 200 && farol.roteiroId === "farol-de-vespera", `${prefixo}: o Farol abre para o herói novo`, farol);
  const abertura = await api(`/api/sagas/${farol.id}/turnos`, { abertura: true }, cad.token);
  semente(abertura.status === 200, `${prefixo}: a abertura do Farol é narrada (termo aceito)`, abertura);
  return { token: cad.token, ficha: f.id };
}

// 5. O servidor é o juiz.
const semRank = await conta("crk");
const lista = await api("/api/personagens", null, semRank.token);
const card = lista[0] || {}; // a lista chega como { status, 0: herói, ... }
ok(card.guilda && card.guilda.semRank === true && card.guilda.criadoNaGuilda === true && card.guilda.heroiAntigo === false,
  `GET /api/personagens traz a Guilda resumida: ${JSON.stringify(card.guilda)}`);
const catalogo = async (c) => (await api(`/api/aventuras?personagemId=${c.ficha}`, null, c.token)).campanhas || [];
const historias = await catalogo(semRank);
semente(historias.length > 0 && historias.every((h) => "EDCBAS".includes(h.rankMinimo)), `/api/aventuras traz ${historias.length} campanhas, cada uma com o rank mínimo`);
const corvo = historias.find((h) => h.rankMinimo === "E");
semente(Boolean(corvo), `há campanha de rank E (${corvo?.id})`);
const recusa = await api("/api/grupos", { historiaId: corvo.id, personagemId: semRank.ficha, convidados: [] }, semRank.token);
ok(recusa.status === 409 && recusa.codigo === "rank_insuficiente" && /^Esta campanha pede rank E da Guilda do Arremate/.test(recusa.mensagem || ""),
  `servidor recusa a sala sem rank: ${recusa.status} ${recusa.codigo} "${recusa.mensagem}"`);

// 3. Herói antigo DE VERDADE: sem a marca criadoNaGuilda no banco (como os criados antes da Prova, ex.: 04/12).
const antigo = await conta("cra");
mexerNaFicha(antigo.ficha, `g = ficha.get("guilda") or {}
g.pop("criadoNaGuilda", None)
ficha["guilda"] = g`);
const cardAntigo = (await api("/api/personagens", null, antigo.token))[0] || {};
semente(cardAntigo.guilda && cardAntigo.guilda.heroiAntigo === true && cardAntigo.guilda.semRank === true,
  `o servidor vê o herói antigo sem rank: ${JSON.stringify(cardAntigo.guilda)}`);
const recusaAntigo = await api("/api/grupos", { historiaId: corvo.id, personagemId: antigo.ficha, convidados: [] }, antigo.token);
ok(recusaAntigo.status === 409 && recusaAntigo.codigo === "rank_insuficiente",
  `régua única: o servidor recusa a sala ao herói antigo sem rank também (${recusaAntigo.status} ${recusaAntigo.codigo})`);

// 4. Herói que fez a Prova (rank E ou mais): Farol concluído, depois a Prova até o fim.
const comRank = await conta("crr");
const cedo = await api("/api/sagas", { personagemId: comRank.ficha, roteiroId: "prova-da-guilda" }, comRank.token);
semente(cedo.status === 409 && cedo.codigo === "rank_insuficiente", "antes de concluir o Farol, a Prova fica no portão de rank", cedo);
mexerNaFicha(comRank.ficha, `ficha["conclusoesXp"] = {"farol-de-vespera": 1}`);
const prova = await api("/api/sagas", { personagemId: comRank.ficha, roteiroId: "prova-da-guilda" }, comRank.token);
semente(prova.status === 200 && Boolean(prova.id), "com o Farol concluído, a Prova da Guilda abre", prova);
const turno = (texto) => api(`/api/sagas/${prova.id}/turnos`, texto ? { texto } : { abertura: true }, comRank.token);
for (const texto of [null, "Cumprimento Quitéria e olho o quadro de contratos.", "Faço a tentativa com cuidado."]) {
  const r = await turno(texto);
  semente(r.status === 200, `turno da Prova narrado: ${texto || "abertura"}`, r);
}
// Os turnos chegam em fluxo (SSE): o fim do combate não vem num JSON; seis ataques bastam no narrador falso.
for (let i = 0; i < 6; i++) await turno("Ataco o Boneco de Aferição com a espada.");
await turno("Levanto a viga e protejo o recruta primeiro.");
const g = await api(`/api/personagens/${comRank.ficha}/guilda`, null, comRank.token);
const rankDepois = g.rank;
semente("EDCBAS".includes(rankDepois || "-"), `a Prova fecha com rank (rank ${rankDepois})`, g);

// Na página: os cartões de campanha em Aventuras (visão Todas, rank por rank) e os avisos da Prova.
// Cartão 379 (R17): a campanha travada pelo mesmo motivo de outras mora no bloco das trancadas (li.aventuras-trancadas,
// ids em data-conteudos), sem título, arte nem botão; a que fica sozinha no motivo segue como carta.
function lerCampanhas(ids) {
  const cartas = [...document.querySelectorAll("#aventuras-lista > li[data-conteudo]")].filter((li) => ids.includes(li.dataset.conteudo)).map((li) => {
    const c = li.querySelector(".carta-carrossel");
    return { id: li.dataset.conteudo, em: "carta", titulo: c.querySelector(".carta-titulo")?.textContent || "", status: c.dataset.status,
      botoes: [...c.querySelectorAll(".carta-acoes button, .carta-detalhes")].map((x) => x.textContent.trim()),
      trava: (c.querySelector(".carta-trava-titulo") || {}).textContent || "", cadeado: Boolean(c.querySelector(".carta-cadeado")) };
  });
  const noBloco = [...document.querySelectorAll("#aventuras-lista > li.aventuras-trancadas")].flatMap((li) => (li.dataset.conteudos || "").split(" ")
    .filter((id) => ids.includes(id)).map((id) => ({ id, em: "bloco", titulo: id, status: "bloqueada", rank: li.dataset.rank,
      botoes: [...li.querySelectorAll("button")].map((x) => x.textContent.trim()),
      trava: li.querySelector(".aventuras-trancadas-motivo")?.textContent.trim() || "", cadeado: Boolean(li.querySelector(".carta-cadeado")),
      enfeite: Boolean(li.querySelector(".carta-titulo, img, svg.banner-svg")) })));
  const avisos = [...document.querySelectorAll("#tela-aventuras .aviso-prova")].filter((e) => e.checkVisibility()).length;
  return { cartas: [...cartas, ...noBloco], avisos };
}
// O motivo que a trava tem de dizer, a partir do que o SERVIDOR manda (`faltam`, app/guilda.acesso):
//   - na carta (cartão 365): com "chegar ao rank X", o título é o rank ("… liberada no rank X"); sem ele, o título é o
//     primeiro motivo do servidor, com maiúscula;
//   - no bloco (cartão 379, R17): a frase inteira, "Abrem quando você <faltam, juntos>.".
const juntar = (xs) => (xs.length > 1 ? xs.slice(0, -1).join(", ") + " e " + xs[xs.length - 1] : xs[0] || "");
function travaDiz(lido, doServidor) {
  const faltam = (doServidor.faltam || []).filter(Boolean);
  if (!faltam.length) return false;
  if (lido.em === "bloco") return lido.trava === `Abrem quando você ${juntar(faltam)}.` && lido.rank === doServidor.rank && !lido.enfeite;
  if (faltam.some((f) => /^chegar ao rank /.test(f))) return new RegExp(`liberada no rank ${doServidor.rankMinimo}$`, "i").test(lido.trava);
  return lido.trava === faltam[0].charAt(0).toUpperCase() + faltam[0].slice(1);
}
const ORDEM = ["E", "D", "C", "B", "A", "S"];
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = `${w}x${h}`;
  const casos = [
    { nome: "sem rank (criado na Guilda)", conta: semRank },
    // Formato do staging: a ficha sem o bloco "guilda"; o resumo do servidor basta.
    { nome: "sem rank, ficha sem o bloco guilda", conta: semRank, mudar: (l) => l.map((f) => { const ficha = { ...f.ficha }; delete ficha.guilda; return { ...f, ficha }; }) },
    { nome: "herói antigo", conta: antigo },
    { nome: `com rank ${rankDepois}`, conta: comRank },
  ];
  for (const caso of casos) {
    const servidor = await catalogo(caso.conta);
    const ids = servidor.map((x) => x.id);
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    if (caso.mudar) await ctx.route(/\/api\/personagens$/, async (r) => {
      if (r.request().method() !== "GET") return r.continue();
      const resp = await r.fetch(); const corpo = await resp.json();
      await r.fulfill({ response: resp, json: Array.isArray(corpo) ? caso.mudar(corpo) : corpo });
    });
    await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, caso.conta.token);
    const p = await ctx.newPage(); p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + "/");
    // A entrada termina pousando no saguão (app.js::abrirJogo chama mostrarLobby() por último): só então se navega.
    await p.locator("#lobby").waitFor({ timeout: 15000 }).catch(() => {});
    await p.waitForTimeout(600);
    await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
    await p.waitForFunction(() => Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent) > 0, null, { timeout: 8000 }).catch(() => {});
    await p.evaluate(() => document.querySelector("#aventuras-vista-jogar").click()); await p.waitForTimeout(250);
    const m = { cartas: [], avisos: 0 };
    for (const r of ORDEM) {
      await p.evaluate((x) => document.querySelector(`#aventuras-ranks [data-rank="${x}"]`).click(), r); await p.waitForTimeout(250);
      const lido = await p.evaluate(lerCampanhas, ids);
      m.cartas.push(...lido.cartas); m.avisos = Math.max(m.avisos, lido.avisos);
    }
    const nome = `${tam} ${caso.nome}:`;
    const bloqueadas = m.cartas.filter((c) => c.status === "bloqueada");
    const doServidor = (c) => servidor.find((x) => x.id === c.id) || {};
    // Toda campanha do servidor aparece uma vez, e o cartão diz o mesmo que o juiz (liberada × bloqueada, rank exigido).
    ok(m.cartas.length === servidor.length && new Set(m.cartas.map((c) => c.id)).size === servidor.length,
      `${nome} ${m.cartas.length}/${servidor.length} cartões de campanha em Aventuras, nenhum repetido`);
    const divergem = m.cartas.filter((c) => (doServidor(c).liberada === false) !== (c.status === "bloqueada"));
    ok(!divergem.length, `${nome} cada cartão segue o servidor (liberada × bloqueada)${divergem.length ? " (divergem: " + divergem.map((c) => c.titulo).join(", ") + ")" : ""}`);
    // A régua do cadeado: o motivo verdadeiro do servidor (cartão 365), na carta ou no bloco (cartão 379, R17); a travada
    // não oferece "Abrir mesa", botão de Prova nem "Detalhes" (a carta travada não abre a janela desde o cartão 131).
    const travaErrada = bloqueadas.filter((c) => !(c.cadeado && travaDiz(c, doServidor(c)) && !c.botoes.some((x) => /Abrir mesa|Prova|Detalhes/.test(x))));
    ok(bloqueadas.length > 0 && !travaErrada.length,
      `${nome} ${bloqueadas.length} campanhas travadas (${bloqueadas.filter((c) => c.em === "bloco").length} no bloco), cada uma com cadeado e o motivo do servidor, sem "Abrir mesa", Prova nem "Detalhes"${travaErrada.length ? " (erradas: " + travaErrada.map((c) => `${c.id} ${c.em} "${c.trava}" ≠ ${JSON.stringify(doServidor(c).faltam)}`).join("; ") + ")" : ""}`);
    // O que a régua manda, por caso (as de evento no ar seguem o servidor, conferidas acima).
    const foraDoEvento = m.cartas.filter((c) => !doServidor(c).sigla);
    if (caso.nome.startsWith("sem rank") || caso.nome === "herói antigo") {
      ok(foraDoEvento.length > 0 && foraDoEvento.every((c) => c.status === "bloqueada"),
        `${nome} ${foraDoEvento.filter((c) => c.status === "bloqueada").length}/${foraDoEvento.length} campanhas (fora de evento) bloqueadas${caso.nome === "herói antigo" ? " — régua única, sem exceção de herói antigo (#328)" : ""}`);
      ok(m.avisos <= 1, `${nome} nenhum aviso da Prova repetido (${m.avisos} à vista; o caminho é o cadeado, #322/#328)`);
    } else {
      const i = ORDEM.indexOf(rankDepois);
      ok(i >= 0, `${nome} rank depois da Prova: ${rankDepois}`);
      const erradas = foraDoEvento.filter((c) => {
        const liberada = ORDEM.indexOf(doServidor(c).rankMinimo) <= i;
        return liberada ? c.status === "bloqueada" : c.status !== "bloqueada" || c.botoes.includes("Abrir mesa");
      });
      ok(erradas.length === 0, `${nome} até o rank ${rankDepois} liberado, acima travado${erradas.length ? " (erradas: " + erradas.map((c) => c.titulo).join(", ") + ")" : ""}`);
      ok(m.avisos === 0, `${nome} sem aviso de Prova (o que falta é subir de rank)`);
    }
    // A janela do detalhe: na liberada, "Abrir mesa". A travada não abre janela (cartão 131): tocar a carta ou o bloco
    // dela não abre nada, e o caminho que o servidor diz está na trava da lista (conferido acima, aqui de novo para ela).
    const alvo = caso.nome.startsWith("com rank") ? historias.find((x) => x.rankMinimo === rankDepois) : corvo;
    const rankDoCartao = servidor.find((x) => x.id === alvo.id).rank;
    await p.evaluate((x) => document.querySelector(`#aventuras-ranks [data-rank="${x}"]`).click(), rankDoCartao); await p.waitForTimeout(250);
    const lidoAlvo = (await p.evaluate(lerCampanhas, [alvo.id])).cartas[0];
    await p.evaluate((x) => { const li = [...document.querySelectorAll("#aventuras-lista > li")].find((e) => e.dataset.conteudo === x || (e.dataset.conteudos || "").split(" ").includes(x));
      (li?.querySelector(".carta-detalhes") || li)?.click(); }, alvo.id);
    if (caso.nome.startsWith("com rank")) {
      await p.waitForFunction(() => document.querySelector("#aventura-janela")?.open, null, { timeout: 8000 }).catch(() => {});
      await p.waitForTimeout(300);
      const j = await p.evaluate(() => { const d = document.querySelector("#aventura-janela[open]"); if (!d) return null;
        return { mesa: Boolean(d.querySelector("#prep-mesa")?.checkVisibility()), trava: d.querySelector(".aventura-trava strong")?.textContent || "" }; });
      ok(j && j.mesa && !j.trava, `${nome} janela de "${alvo.titulo}" (rank ${alvo.rankMinimo}) com "Abrir mesa" e sem trava`);
    } else {
      await p.waitForTimeout(600);
      const aberta = await p.evaluate(() => Boolean(document.querySelector("#aventura-janela[open]")));
      const doAlvo = servidor.find((x) => x.id === alvo.id);
      ok(lidoAlvo && !aberta && lidoAlvo.cadeado && travaDiz(lidoAlvo, doAlvo),
        `${nome} "${alvo.titulo}" travada (${lidoAlvo?.em || "ausente"}): tocar não abre a janela nem "Abrir mesa", e a trava diz o caminho do servidor ("${lidoAlvo?.trava}" · ${(doAlvo.faltam || []).join("; ")})`);
    }
    await p.screenshot({ path: `${out}/campanha-${caso.nome.replace(/[^a-z0-9]+/gi, "-")}-${tam}.png` });
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
