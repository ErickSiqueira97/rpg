// Reteste de 10/12/2026, prompt 04: Missão no computador e as sobras.
//   1. Hub → Missão em 1440×900: no máximo 2 telas; chips de rank; as bloqueadas num grupo só, recolhido; uma linha
//      da grade + "Ver mais N". No celular, o carrossel com todos os cartões e sem filtro;
//   2. Preparar missão sem repetir o herói, e um aviso só da Prova (o botão é o da faixa da Guilda);
//   3. Treino contra bot: rótulos que dizem a diferença ("com XP" / "sem XP");
//   4. Campanha no computador: seletor Abrir sala | Entrar com código | Minhas mesas, uma linha de cartões + "Ver todas";
//   5. Saga no celular: nenhuma faixa vazia maior que 20% da tela (o "Enquanto isso" ocupa o espaço);
//   6. tocar no NOME do herói (celular) abre a tela do herói;
//   7. Técnicas no celular: o voltar leva o nome do herói, sem seta solta;
//   8. mão de técnicas no celular: uma linha só (rola para o lado).
// Reteste do staging e53992b (complemento do 01): os 7 títulos do "Continuar aventura" em 360/390, oculto em 1440;
//   polimento (14c5fb7): o nome do herói continua à vista na linha pequena com título longo.
// Reteste do staging e53992b (prompt 04): no celular, do "Fazer a Prova" ao aviso da Missão, 16–24 px; em 1440, o CTA
//   fixo não cobre "Detalhes" nenhum (no foco e no fim da rolagem).
// Reteste do ajuste de 10/12 (prompt 01): Técnicas no computador com a coluna dos heróis ao lado, cartão inteiro,
//   menos de 2 telas com 15 técnicas; no celular uma seta de voltar só. Nome de 40 letras.
// Repin (22/12, frente checadores-familia). Missão, Saga e Campanha viraram Aventuras; nenhuma asserção saiu, cada uma
// foi para onde a mesma coisa mora hoje ou para a decisão que a substituiu:
//   - Missão do herói, Saga e Campanha → Aventuras por rank (#306/#322, #357): visões (Para jogar, Em andamento, Histórico,
//     Todas) + ranks E–S; o rank abre UMA lista com tudo o que ele tem, sem "Ver mais" (decisão do Erick, 20/12). "≤ 2 telas"
//     vale para a entrada de Aventuras; "chips de rank" são as visões e os 6 ranks; "bloqueadas num grupo só, recolhido"
//     vira "bloqueadas juntas no fim da lista, com cadeado"; "Todas + Ver mais mostram N/N" vira "a lista do rank tem tantos
//     cartões quanto o rank conta";
//   - "Preparar missão" virou a janela do detalhe (#357): ela não repete o herói (a linha "Jogando com" saiu, #375);
//   - faixa da Guilda e aviso da Prova saíram (#368); a Prova é o cartão do rank E e não há botão "Fazer a Prova" (#379):
//     "um aviso só da Prova" vira "nenhum botão/aviso da Prova fora do cartão dela", e o vão de 16–24 px entre os dois
//     vira "nenhum dos dois existe" (o aviso repetido acabou de vez);
//   - o CTA fixo da aba Missão saiu (a ação mora no rodapé da janela): o que fica fixo na tela hoje (a barra de navegação)
//     não pode cobrir "Detalhes" nenhum, ao rolar até ele e no fim da rolagem;
//   - Treino e Arena só simulam a luta e nenhum dá XP (c81a3a2, Fase 0): os rótulos são "Treinar"/"Arena" e a diferença
//     diz quem escolhe nível e oponente e que nenhum dá XP;
//   - Campanha: o seletor de modos virou as visões de Aventuras (um modo por vez), a sala se abre pelo "Abrir mesa" da
//     janela, "Minhas mesas" é Em andamento e o convite é o link do saguão (sem o formulário de código); a campanha é um
//     cartão na lista do rank dela;
//   - "Enquanto isso" da Saga → o cartão em Aventuras › Em andamento: os 7 títulos entram no cartão, que segura título,
//     herói e botões; o título agora quebra linha inteiro (cartão comum, tituloSemQuebra): a asserção é "sem corte";
//   - entrada pelo caminho do jogador novo: termo aceito no cadastro, Farol e, onde o roteiro pede uma aventura em
//     andamento, a conclusão do Farol (padrão de checar-aventuras.mjs) e a Prova; cada passo conferido contra o servidor.
// Repin (01/01/2027, cartão 379 · R17): as trancadas pelo mesmo motivo viram um bloco só. A lista conta carta + ids do
//   bloco contra o número do rank; o bloco fecha (≥ 2, "N aventuras do rank X", data-trancadas = ids) e nenhuma carta
//   trancada repete o motivo de outra. A campanha do Corvo-Marinho: liberada, cartão com "Detalhes"; travada, na lista
//   do rank com o caminho do servidor (`faltam`) na trava (carta travada não tem "Detalhes" desde o cartão 131).
// Servidor local, modo falso e banco temporário (o mesmo DATABASE_PATH nos dois lados: a conclusão do Farol entra nele):
//   DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm install --no-save --prefix /tmp/pw playwright  (fora do repositório, como no CI)
//   DATABASE_PATH=/tmp/rpg-ci.sqlite NODE_PATH=/tmp/pw/node_modules node scripts/ux/checar-sobras.mjs [pasta-de-capturas]
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const BANCO = process.env.DATABASE_PATH || "/tmp/rpg-ci.sqlite";
const out = process.argv[2] || "/tmp/sobras";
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
async function heroi(prefixo, nome = "Taro") {
  const cad = await api("/api/cadastro", { usuario: prefixo + Date.now().toString(36) + Math.floor(Math.random() * 1e4), senha: "senha-de-teste-123", termo: true });
  semente(Boolean(cad.token), `${prefixo}: conta nova com o termo de conduta aceito no cadastro`, cad);
  const f = await api("/api/personagens", { nome, origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
    atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, cad.token);
  const id = (f.personagem || f).id || f.id;
  semente(Boolean(id), `${prefixo}: herói criado`, f);
  await api("/api/eu/preferencias", { dicasPuladas: true, dicasPrimeiroTurnoVistas: true }, cad.token);
  return { token: cad.token, id };
}
async function farol(h, prefixo) {
  const s = await api("/api/sagas", { personagemId: h.id }, h.token);
  semente(s.status === 200 && s.roteiroId === "farol-de-vespera", `${prefixo}: o Farol abre para o herói novo`, s);
  const ab = await api(`/api/sagas/${s.id}/turnos`, { abertura: true }, h.token);
  semente(ab.status === 200, `${prefixo}: a abertura do Farol é narrada (termo aceito)`, ab);
  return s;
}
// A conta principal: herói novo que já abriu o Farol (a primeira missão, a que o jogo oferece primeiro).
const P = await heroi("sob");
await farol(P, "sob");
const token = P.token;

// Maior faixa vertical vazia entre o topo e o fim do conteúdo (a mesma medida do checar-ux5-layout).
function faixaVazia() {
  scrollTo(0, 0);
  const visivel = (el) => { const cs = getComputedStyle(el); return cs.visibility !== "hidden" && cs.display !== "none" && el.checkVisibility({ opacityProperty: true }); };
  const folhas = [...document.body.querySelectorAll("img, svg, canvas, button, input, select, textarea, a, h1, h2, h3, h4, p, li, label, summary, dt, dd, span, strong, small, figure")]
    .filter((el) => el.closest("dialog:not([open])") == null && visivel(el))
    .map((el) => el.getBoundingClientRect()).filter((r) => r.width > 2 && r.height > 2)
    .map((r) => [r.top + scrollY, r.bottom + scrollY]).sort((a, b) => a[0] - b[0]);
  const doc = Math.max(document.documentElement.scrollHeight, innerHeight);
  let fim = 0, maior = 0;
  for (const [t, b] of folhas) { if (t - fim > maior) maior = t - fim; fim = Math.max(fim, b); }
  // A barra de abas do celular é fixa embaixo: o fim útil da tela é o topo dela.
  const abas = document.querySelector("#lobby-nav, .lobby-abas, [role=tablist].abas-lobby, #lobby > [role=tablist]");
  const limite = abas && getComputedStyle(abas).position === "fixed" && abas.getBoundingClientRect().top > innerHeight / 2 ? abas.getBoundingClientRect().top : innerHeight;
  const ateOFim = Math.min(doc, limite) - fim;
  if (ateOFim > maior) maior = ateOFim;
  return maior / innerHeight;
}

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
async function pagina(w, h, tk = token) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: w < 768, hasTouch: w < 768 });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, tk);
  const p = await ctx.newPage(); p.setDefaultTimeout(8000); p.setDefaultNavigationTimeout(15000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
  await p.goto(BASE + "/");
  // A entrada termina pousando no saguão (app.js::abrirJogo chama mostrarLobby() por último): agir antes disso deixava o
  // saguão cobrir a tela logo depois (padrão de checar-termo-a1.mjs). Nenhum termo por cima: a semente aceitou no cadastro.
  await p.locator("#lobby").waitFor({ timeout: 15000 }).catch(() => {});
  await p.waitForTimeout(1500);
  await p.evaluate(() => { const d = document.querySelector("#retomar-dialog[open]"); if (d) d.close(); });
  if (await p.evaluate(() => Boolean(document.querySelector("dialog.termo[open]")))) ok(false, `${w}x${h} o termo de conduta cobre a tela (a semente não passou do termo?)`);
  return { ctx, p };
}
const tela = (p, t) => p.evaluate((x) => document.querySelector("#tela-tab-" + x).click(), t).then(() => p.waitForTimeout(900));
// Aventuras aberta, com os ranks contados (o mesmo caminho de checar-aventuras.mjs); com vista e rank, abre a lista.
async function aventuras(p, vista, rank) {
  await p.evaluate(() => document.querySelector("#tela-tab-aventuras").click());
  await p.waitForFunction(() => document.querySelector("#aventuras-ranks")?.checkVisibility()
    && !Number.isNaN(Number(document.querySelector('#aventuras-ranks [data-rank="S"] .rank-conta')?.firstChild?.textContent)), null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(300);
  if (!vista) return;
  await p.evaluate((v) => document.querySelector("#aventuras-vista-" + v).click(), vista); await p.waitForTimeout(250);
  await p.evaluate((r) => document.querySelector(`#aventuras-ranks [data-rank="${r}"]`).click(), rank);
  await p.waitForFunction(() => document.querySelector("#aventuras-lista > li[data-conteudo]")?.checkVisibility(), null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(400);
}
// Todo botão, link ou aviso da Prova fora do cartão dela (os nomes antigos entram na conta: faixa, aviso e "Fazer a Prova").
const provaSolta = (p) => p.evaluate(() => [...document.querySelectorAll("#tela-herois :is(button, a), #tela-aventuras :is(button, a), .aviso-prova, #guilda-faixa, #guilda-ir")]
  .filter((x) => x.checkVisibility() && !x.closest('li[data-conteudo="prova-da-guilda"]') && !x.closest("dialog:not([open])")
    && (/Prova/.test(x.textContent) || x.matches(".aviso-prova, #guilda-faixa, #guilda-ir")))
  .map((x) => x.id || x.className || x.textContent.trim().slice(0, 30)));
// Reteste do staging e53992b · 04, item 2: quanto o que fica fixo na tela cobre de cada "Detalhes" da lista, (a) depois de
// rolar só o necessário para trazê-lo à tela (Tab, scrollIntoView) e (b) no fim da rolagem. Antes era o CTA fixo da aba
// Missão; hoje é tudo o que tem position fixed/sticky e está à vista (a barra de navegação).
async function coberturaDoFixo(p) {
  return p.evaluate(async () => {
    const espera = (ms) => new Promise((r) => setTimeout(r, ms));
    const fixos = () => [...document.querySelectorAll("body *")].filter((e) => ["fixed", "sticky"].includes(getComputedStyle(e).position)
      && e.checkVisibility() && !e.closest("dialog") && !e.closest("#aventuras-lista"));
    const alvos = [...document.querySelectorAll("#aventuras-lista button")].filter((x) => /Detalhes/.test(x.textContent) && x.checkVisibility());
    const cobre = (d) => { const r = d.getBoundingClientRect(); let maior = 0;
      for (const f of fixos()) { const c = f.getBoundingClientRect();
        if (r.bottom <= 0 || r.top >= innerHeight || Math.min(r.right, c.right) <= Math.max(r.left, c.left)) continue;
        maior = Math.max(maior, Math.min(r.bottom, c.bottom) - Math.max(r.top, c.top)); }
      return maior; };
    let foco = 0;
    for (const d of alvos) { scrollTo(0, 0); await espera(40); d.scrollIntoView({ block: "nearest" }); await espera(200); foco = Math.max(foco, cobre(d)); }
    document.activeElement && document.activeElement.blur();
    scrollTo(0, document.documentElement.scrollHeight); await espera(250);
    const fim = Math.max(0, ...alvos.map(cobre));
    scrollTo(0, 0);
    return { n: alvos.length, foco: Math.round(foco), fim: Math.round(fim), fixos: fixos().map((e) => e.id || e.className).join(", ") };
  });
}
// A lista do rank aberto: quantos cartões, quantos o rank conta, e onde ficam os bloqueados.
// Cartão 379 (R17): as trancadas pelo MESMO motivo moram num bloco só (li.aventuras-trancadas, com os ids em
// data-conteudos); cada id do bloco conta como uma aventura do rank. A trancada sozinha no motivo segue como carta.
const lista = (p) => p.evaluate(() => {
  const nos = [...document.querySelectorAll("#aventuras-lista > li")].filter((x) => x.checkVisibility() && (x.dataset.conteudo || x.matches(".aventuras-trancadas")));
  const lis = nos.filter((li) => li.dataset.conteudo);
  const blocos = nos.filter((li) => li.matches(".aventuras-trancadas"));
  const idsDoBloco = (li) => (li.dataset.conteudos || "").split(" ").filter(Boolean);
  // A ordem na tela: o status de cada carta; o bloco conta como trancado.
  const st = nos.map((li) => (li.dataset.conteudo ? li.querySelector(".carta-carrossel")?.dataset.status : "bloqueada"));
  const primeiro = st.indexOf("bloqueada");
  const aberto = document.querySelector('#aventuras-ranks > button[aria-pressed="true"]');
  const travaDaCarta = (li) => li.querySelector(".carta-trava")?.textContent.trim() || "";
  const cartasTrancadas = lis.filter((li) => li.querySelector(".carta-carrossel")?.dataset.status === "bloqueada");
  const motivos = cartasTrancadas.map(travaDaCarta);
  return { n: lis.length + blocos.reduce((s, li) => s + idsDoBloco(li).length, 0), conta: Number(aberto?.querySelector(".rank-conta")?.firstChild?.textContent),
    bloqueadas: cartasTrancadas.length + blocos.reduce((s, li) => s + idsDoBloco(li).length, 0), blocos: blocos.length,
    juntas: primeiro < 0 || st.slice(primeiro).every((s) => s === "bloqueada"),
    cadeado: cartasTrancadas.every((li) => li.querySelector(".carta-trava")?.checkVisibility())
      && blocos.every((li) => li.querySelector(".carta-cadeado")?.checkVisibility() && li.querySelector(".aventuras-trancadas-motivo")?.checkVisibility()
        && li.querySelector(".aventuras-trancadas-motivo").textContent.trim().length > 0),
    // O bloco diz quantas guarda e guarda de verdade 2 ou mais; nenhuma carta trancada repete o motivo de outra.
    blocoFecha: blocos.every((li) => idsDoBloco(li).length >= 2 && Number(li.dataset.trancadas) === idsDoBloco(li).length
      && new RegExp("\\b" + idsDoBloco(li).length + " aventuras do rank " + li.dataset.rank + "\\b").test(li.querySelector(".aventuras-trancadas-titulo")?.textContent || "")),
    motivoRepetido: motivos.filter((m, i) => motivos.indexOf(m) !== i),
    verMais: [...document.querySelectorAll("#tela-aventuras button")].filter((x) => x.checkVisibility() && /^Ver (mais|todas)/.test(x.textContent.trim())).length,
    filtrados: document.querySelectorAll("#aventuras-lista > li[data-filtrado], #aventuras-lista > li[hidden]").length,
    colunas: new Set(nos.map((li) => Math.round(li.getBoundingClientRect().left))).size,
    ids: [...lis.map((li) => li.dataset.conteudo), ...blocos.flatMap(idsDoBloco)],
    // Onde mora cada id: "carta" (com Detalhes ou não) ou "bloco" (o motivo do bloco junto).
    onde: Object.fromEntries([...lis.map((li) => [li.dataset.conteudo, { em: "carta", detalhes: Boolean(li.querySelector(".carta-detalhes")?.checkVisibility()), trava: travaDaCarta(li) }]),
      ...blocos.flatMap((li) => idsDoBloco(li).map((id) => [id, { em: "bloco", detalhes: false, trava: li.querySelector(".aventuras-trancadas-motivo")?.textContent.trim() || "" }]))]) };
});

// ------------------------------------------------------------------ computador
{
  const { ctx, p } = await pagina(1440, 900);
  // 1. A entrada de Aventuras (o que era a aba Missão).
  await aventuras(p);
  const m = await p.evaluate(() => {
    const vistas = [...document.querySelectorAll("#aventuras-vistas > [role=tab]")].filter((x) => x.checkVisibility());
    const ranks = [...document.querySelectorAll("#aventuras-ranks > button")].filter((x) => x.checkVisibility());
    const dentro = (e) => { const r = e.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; };
    return { telas: document.documentElement.scrollHeight / innerHeight, vistas: vistas.map((x) => x.firstChild.textContent.trim()),
      ranks: ranks.map((x) => x.dataset.rank), primeira: [...vistas, ...ranks].every(dentro),
      selecionadas: vistas.filter((x) => x.getAttribute("aria-selected") === "true").length };
  });
  ok(m.telas <= 2, `1440x900 Aventuras (a antiga Missão) em ${m.telas.toFixed(2)} telas (meta ≤ 2; eram 7,1)`);
  ok(m.vistas.includes("Salas") && m.ranks.join("") === "EDCBAS" && m.primeira, `1440x900 visões e ranks na primeira tela: ${m.vistas.join(", ")} · ${m.ranks.join(" ")}`);
  // 2. Um aviso só da Prova: nenhum, fora do cartão dela (#368/#379).
  const soltas = await provaSolta(p);
  ok(soltas.length === 0, `1440x900 nenhum botão nem aviso da Prova fora do cartão dela (faixa da Guilda saiu, #368/#379) (${soltas.join(", ") || "nenhum"})`);
  // Rank E aberto em Para jogar: a lista inteira do rank, bloqueadas juntas no fim e com cadeado, sem "Ver mais".
  await aventuras(p, "jogar", "E");
  const l = await lista(p);
  ok(l.n > 0 && l.juntas && l.cadeado, `1440x900 bloqueadas (${l.bloqueadas}) juntas no fim da lista, cada uma com o cadeado (carta ou bloco)`);
  // Cartão 379 (R17): as trancadas pelo mesmo motivo num bloco que conta o que guarda, e nenhuma carta trancada com o
  // motivo de outra (as iguais seriam o bloco).
  ok(l.blocoFecha && l.motivoRepetido.length === 0, `1440x900 trancadas pelo mesmo motivo num bloco só (${l.blocos} bloco(s); carta com motivo repetido: ${l.motivoRepetido.join(" | ") || "nenhuma"})`);
  ok(l.n === l.conta && l.verMais === 0, `1440x900 o rank abre a lista inteira: ${l.n} cartões para ${l.conta} contados, sem "Ver mais" (decisão de 20/12)`);
  // A janela do detalhe (o antigo "Preparar missão") não repete o herói.
  await p.evaluate(() => document.querySelector('#aventuras-lista > li[data-conteudo="farol-de-vespera"] .carta-detalhes')?.click());
  await p.waitForFunction(() => document.querySelector("#aventura-janela")?.open, null, { timeout: 8000 }).catch(() => {});
  await p.waitForTimeout(400);
  const janela = await p.evaluate(() => { const d = document.querySelector("#aventura-janela[open]");
    return d ? { taro: /\bTaro\b/.test(d.textContent), prep: ["#prep-resumo", "#prep-atributos", "#prep-xp"].some((s) => { const e = d.querySelector(s); return e && e.checkVisibility() && e.textContent.trim(); }) } : null; });
  ok(janela && !janela.taro && !janela.prep, `1440x900 a janela da missão (o antigo Preparar missão) não repete nome, nível, classe, raça e XP do herói${janela ? "" : " (a janela não abriu)"}`);
  await p.evaluate(() => document.querySelector("#aventura-janela[open] .fechar-x")?.click()); await p.waitForTimeout(300);
  await p.screenshot({ path: `${out}/aventuras-1440.png`, fullPage: true });
  const cob = await coberturaDoFixo(p);
  ok(cob.n > 0 && cob.foco === 0 && cob.fim === 0, `1440x900 o que fica fixo (${cob.fixos || "nada"}) não cobre nenhum dos ${cob.n} "Detalhes" (ao rolar até ele: ${cob.foco}px; no fim: ${cob.fim}px)`);
  // "Para jogar": a lista inteira do rank, também sem nada escondido (a visão Todas saiu no cartão 351).
  await aventuras(p, "jogar", "E");
  const t = await lista(p);
  ok(t.n === t.conta && t.filtrados === 0 && t.verMais === 0, `1440x900 "Para jogar" mostra os ${t.n}/${t.conta} cartões do rank`);
  const cobTodas = await coberturaDoFixo(p);
  ok(cobTodas.foco === 0 && cobTodas.fim === 0, `1440x900 com a lista inteira, o que fica fixo não cobre nenhum "Detalhes" (ao rolar até ele: ${cobTodas.foco}px; no fim: ${cobTodas.fim}px)`);

  // 3. Treino. Repin (c81a3a2): Treino e Arena só simulam a luta; nenhum dá XP.
  await tela(p, "duelos");
  const treino = await p.evaluate(() => [document.querySelector("#treinar").textContent, document.querySelector("#arena").textContent, document.querySelector("#treino-diferenca").textContent,
    document.querySelector("#treino .treino-regra > summary")?.textContent || ""]);
  ok(treino[0] === "Treinar" && treino[1] === "Arena" && /Treino[^.]*turno a turno/.test(treino[2]) && /Arena[^.]*5, 11 e 17/.test(treino[2]) && /Nenhum dá XP/.test(treino[2])
    && /^\s*Nenhum dá XP/.test(treino[3]) && /\?/.test(treino[3]), `treino: "${treino[0]}" e "${treino[1]}", a diferença dita (Treino jogável turno a turno, Arena 5/11/17) e "Nenhum dá XP" com "?"`);

  // 4. Campanha → Aventuras: as visões são o seletor de modos (um por vez), sem o formulário de código, e a campanha é um
  // cartão na lista do rank dela.
  await aventuras(p, "jogar", "E");
  const c = await p.evaluate(() => {
    const vistas = [...document.querySelectorAll("#aventuras-vistas > [role=tab]")].filter((x) => x.checkVisibility());
    return { modos: vistas.length === 4 && vistas.filter((x) => x.getAttribute("aria-selected") === "true").length === 1,
      codigo: Boolean(document.querySelector("#amigos-codigo-form")), telas: document.documentElement.scrollHeight / innerHeight };
  });
  ok(c.modos && !c.codigo, "1440x900 Campanha (em Aventuras): Para jogar | Em andamento | Histórico | Salas, um modo por vez, sem o formulário de código (convite pelo link do saguão)");
  // A campanha mora na lista do rank dela, como o servidor diz: liberada, um cartão com "Detalhes"; travada (a carta
  // travada não tem "Detalhes" desde o cartão 131), no bloco das trancadas do rank (cartão 379, R17) ou numa carta, com o
  // caminho que o servidor manda (`faltam`) escrito na trava.
  const corvoServidor = ((await api(`/api/aventuras?personagemId=${P.id}`, null, token)).campanhas || []).find((x) => x.id === "grupo-corvo-marinho");
  semente(Boolean(corvoServidor), "o servidor lista a campanha do Corvo-Marinho para o herói");
  const corvo = (await lista(p)).onde["grupo-corvo-marinho"];
  const caminho = (corvoServidor.faltam || []).filter(Boolean);
  const corvoOk = corvoServidor.liberada ? corvo?.em === "carta" && corvo.detalhes
    : Boolean(corvo) && !corvo.detalhes && caminho.length > 0 && caminho.every((f) => corvo.trava.toLowerCase().includes(f.toLowerCase()));
  ok(corvoOk, `1440x900 Campanha: o Corvo-Marinho está na lista do rank E (${corvoServidor.liberada ? "liberado: cartão com \"Detalhes\"" : "travado: " + (corvo?.em || "ausente") + " com o caminho do servidor \"" + caminho.join("; ") + "\""}${corvo ? " — \"" + corvo.trava + "\"" : ""}) · ${c.telas.toFixed(2)} telas`);
  await p.screenshot({ path: `${out}/campanha-1440.png`, fullPage: true });
  await ctx.close();
}

// ------------------------------------------------------------------ celular
for (const [w, h] of [[360, 740], [390, 844]]) {
  const tam = `${w}x${h}`;
  const { ctx, p } = await pagina(w, h);
  // 6. Tocar no nome do herói abre a tela dele.
  await p.evaluate(() => document.querySelector("#tela-herois .card-personagem .ficha-nome").click()); await p.waitForTimeout(700);
  ok(await p.evaluate(() => document.querySelector("#tela-herois").dataset.vista === "heroi"), `${tam} tocar no nome do herói abre a tela dele`);
  // Do "Fazer a Prova" ao aviso da Missão, 16–24 px: os dois saíram (#368/#379), nenhum dos dois pode voltar.
  const vao = await p.evaluate(() => [document.querySelector("#guilda-ir"), document.querySelector(".aviso-prova")].filter((e) => e && e.checkVisibility()).length);
  ok(vao === 0, `${tam} nem "Fazer a Prova" nem aviso da Prova na tela do herói (o aviso repetido saiu, #368/#379)`);
  // 7 e 8. Técnicas.
  await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click()); await p.waitForTimeout(1200);
  const t = await p.evaluate(() => {
    // Mão cheia (4 cartas), como a de um herói com técnicas: completa com cópias da primeira para medir a linha.
    const fila = document.querySelector(".tec-mao-fila");
    if (fila && fila.children.length) while (fila.children.length < 4) fila.append(fila.children[0].cloneNode(true));
    // O voltar à vista: o das Técnicas (".tec-topo .tec-voltar", com o nome do herói) ou, hoje, o do hub ("‹ Heróis"). O
    // original aceitava nenhum (null); agora é um só, e sempre com rótulo ao lado da seta (nunca a seta solta).
    const vs = [...document.querySelectorAll(".tec-topo .tec-voltar, #hub .hub-voltar")].filter((x) => x.checkVisibility());
    const v = vs[0];
    const cartas = [...document.querySelectorAll(".tec-mao-fila > *")].filter((x) => x.checkVisibility());
    return { voltar: v ? v.textContent.trim() : null, deTecnicas: Boolean(v && v.matches(".tec-voltar")), voltas: vs.length,
      linhas: new Set(cartas.map((x) => Math.round(x.getBoundingClientRect().top))).size, cartas: cartas.length, sw: document.documentElement.scrollWidth };
  });
  ok(t.voltas === 1 && Boolean(t.voltar) && (!t.deTecnicas || t.voltar === "Taro"),
    `${tam} Técnicas: um voltar só, com rótulo e não a seta solta (${t.deTecnicas ? "o das Técnicas, com o nome do herói" : "o do hub"}: "${t.voltar}")`);
  ok(t.cartas === 0 || t.linhas === 1, `${tam} mão de técnicas numa linha (${t.cartas} cartas, ${t.linhas} linha(s))`);
  ok(t.sw <= w, `${tam} Técnicas sem rolagem horizontal da página`);
  await p.screenshot({ path: `${out}/tecnicas-${tam}.png` });
  // 1. Aventuras no celular: a lista inteira do rank, numa coluna, sem filtro escondendo cartões (busca só dentro do rank,
  // decisão do Erick de 21/12 22:15).
  await aventuras(p, "jogar", "E");
  const mm = await lista(p);
  ok(mm.n === mm.conta && mm.filtrados === 0 && mm.colunas === 1, `${tam} Aventuras no celular: os ${mm.n}/${mm.conta} cartões do rank numa coluna, sem filtro`);
  ok(mm.juntas && mm.cadeado && mm.blocoFecha && mm.motivoRepetido.length === 0,
    `${tam} Aventuras no celular: trancadas no fim, com cadeado, as do mesmo motivo num bloco só (${mm.blocos} bloco(s), ${mm.bloqueadas} trancadas)`);
  // 5. A entrada de Aventuras (o que era a Saga): nenhuma faixa vazia maior que 20% da tela.
  await p.evaluate(() => document.querySelector("#tela-tab-herois").click()); await p.waitForTimeout(400);
  await aventuras(p);
  const faixa = await p.evaluate(faixaVazia);
  const vistas = await p.evaluate(() => document.querySelector("#aventuras-vistas")?.checkVisibility() && document.querySelector("#aventuras-ranks")?.checkVisibility());
  ok(vistas && faixa <= 0.2, `${tam} Aventuras: visões e ranks à vista, maior faixa vazia ${(faixa * 100).toFixed(0)}% (meta ≤ 20%)`);
  await p.screenshot({ path: `${out}/aventuras-${tam}.png` });
  await ctx.close();
}
// ------------------------------------------------------------------ Técnicas (reteste do ajuste de 10/12, prompt 01)
// Herói com nome de 40 letras sem espaço e 15 técnicas na grade (a grade é completada com cópias para medir).
{
  const longo = "Aurelianomaximilianodasilvapereirasant";
  const conta = await heroi("sobt", longo + "os");
  for (const [w, h] of [[1440, 900], [1920, 1080], [390, 844], [360, 740]]) {
    const tam = `${w}x${h}`;
    const { ctx, p } = await pagina(w, h, conta.token);
    if (w < 768) { await p.evaluate(() => document.querySelector("#tela-herois .card-personagem .ficha-nome").click()); await p.waitForTimeout(600); }
    await p.evaluate(() => document.querySelector("#hub-tab-tecnicas").click()); await p.waitForTimeout(1500);
    const t = await p.evaluate(() => {
      // Exatamente 15 técnicas na grade, como diz a meta: completa com cópias se faltar e, desde que o catálogo passou de 15
      // (hoje 29), tira as de sobra; a contagem real vai na mensagem.
      const g = document.querySelector(".tec-grade");
      const reais = g ? g.children.length : 0;
      if (g && g.children.length) { while (g.children.length < 15) g.append(g.children[0].cloneNode(true)); while (g.children.length > 15) g.lastElementChild.remove(); }
      const vis = (e) => !!e && e.checkVisibility();
      const card = document.querySelector("#tela-herois .card-personagem");
      const rc = card.getBoundingClientRect();
      const dentro = vis(card) ? [...card.querySelectorAll("*")].filter((e) => e instanceof HTMLElement && vis(e)).map((e) => e.getBoundingClientRect())
        .filter((r) => r.width > 0).every((r) => r.left >= rc.left - 0.5 && r.right <= rc.right + 0.5) : true;
      const fora = vis(card) ? [...card.querySelectorAll("*")].filter((e) => e instanceof HTMLElement && vis(e)).filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.left < rc.left - 0.5 || r.right > rc.right + 0.5); })
        .map((e) => (e.parentElement.getAttribute("class") || "") + ">" + e.tagName + "@" + Math.round(e.getBoundingClientRect().right - rc.right)).slice(0, 3).join(", ") : "";
      const lista = document.querySelector("#tela-herois .herois-fila").getBoundingClientRect();
      const hub = document.querySelector("#hub").getBoundingClientRect();
      const voltas = [...document.querySelectorAll("#hub .hub-voltar, .tec-topo .tec-voltar")].filter(vis).length;
      return { reais, n: g ? g.children.length : 0, telas: document.documentElement.scrollHeight / innerHeight, sw: document.documentElement.scrollWidth,
        card: vis(card) ? Math.round(rc.width) : 0, dentro, fora, lado: vis(card) && lista.right <= hub.left + 1, voltas };
    });
    if (w >= 1024) {
      ok(t.lado && t.card >= 250, `${tam} Técnicas: a coluna dos heróis fica ao lado, como nas outras abas (cartão de ${t.card}px)`);
      ok(t.dentro, `${tam} Técnicas: nada do cartão do herói passa da borda (nome de 40 letras, barra de Vida)${t.fora ? ": " + t.fora : ""}`);
      ok(t.n === 15 && t.telas < 2, `${tam} Técnicas em ${t.telas.toFixed(2)} telas com ${t.n} técnicas (meta < 2 com 15; eram ~3,3; o catálogo de hoje tem ${t.reais})`);
    } else {
      ok(t.voltas === 1, `${tam} Técnicas com uma seta de voltar só (${t.voltas})`);
    }
    ok(t.sw <= w, `${tam} Técnicas sem rolagem horizontal da página`);
    await p.screenshot({ path: `${out}/tecnicas-longo-${tam}.png`, fullPage: w >= 1024 });
    await ctx.close();
  }
}

// ------------------------------------------------------------------ Em andamento: "Continuar" com título longo
// Reteste do staging e53992b · 01 (complemento): o botão vazava do "Enquanto isso" a partir de ~24 letras em 360 e ~28
// em 390. Repin: o cartão da Prova em Aventuras › Em andamento. Com cada um dos 7 títulos do reteste, "Continuar",
// "Detalhes" e "Abandonar" ficam dentro do cartão (descontado o padding), o título inteiro sem corte, sem rolagem
// horizontal; em 1440 o "Enquanto isso" não existe e a Prova é um cartão da grade.
{
  const TITULOS = ["A Prova da Guilda II", "As Seis Eras de Véspera", "A Cicatriz do Multiverso", "O Herdeiro da Areia Lenta",
    "O naufrágio do Corvo-Marinho", "Os coelhos-de-tinta do Horto Borrado", "A Prova da Guilda do Arremate e o relicário perdido nas engrenagens do Metrônomo"];
  const conta = await heroi("sobs");
  await farol(conta, "sobs");
  const cedo = await api("/api/sagas", { personagemId: conta.id, roteiroId: "prova-da-guilda" }, conta.token);
  semente(cedo.status === 409 && cedo.codigo === "rank_insuficiente", "sobs: antes de concluir o Farol, a Prova fica no portão de rank", cedo);
  concluirFarol(conta.id);
  const saga = await api("/api/sagas", { personagemId: conta.id, roteiroId: "prova-da-guilda" }, conta.token);
  semente(saga.status === 200 && Boolean(saga.id), "sobs: com o Farol concluído, a Prova da Guilda abre", saga);
  for (const corpo of [{ abertura: true }, { texto: "Cumprimento Quitéria e olho o quadro de contratos." }]) {
    const r = await api(`/api/sagas/${saga.id}/turnos`, corpo, conta.token);
    semente(r.status === 200, `sobs: turno da Prova narrado: ${corpo.texto || "abertura"}`, r);
  }
  for (const [w, h] of [[360, 740], [390, 844], [1440, 900]]) {
    const tam = `${w}x${h}`;
    const { ctx, p } = await pagina(w, h, conta.token);
    await aventuras(p, "andamento", "E");
    if (w >= 1024) {
      const g = await p.evaluate(() => { const li = document.querySelector('#aventuras-lista > li[data-conteudo="prova-da-guilda"]');
        return { saga: Boolean(document.querySelector("#saga-mais")?.checkVisibility()), cartao: Boolean(li?.checkVisibility()),
          acao: li ? [...li.querySelectorAll(".carta-acoes button")].map((x) => x.textContent.trim())[0] : "" }; });
      ok(!g.saga && g.cartao && g.acao === "Continuar", `${tam} Em andamento: sem o "Enquanto isso" (a Prova é um cartão da grade, com "${g.acao}")`);
      await ctx.close();
      continue;
    }
    for (const titulo of TITULOS) {
      const s = await p.evaluate((t) => {
        const carta = document.querySelector('#aventuras-lista > li[data-conteudo="prova-da-guilda"] .carta-carrossel');
        const bt = carta && carta.querySelector(".carta-acoes .carta-acao");
        if (!bt || !bt.checkVisibility()) return null;
        const h3 = carta.querySelector(".carta-titulo");
        h3.textContent = t;
        const corpo = carta.querySelector(".carta-corpo");
        const rb = corpo.getBoundingClientRect(), cs = getComputedStyle(corpo);
        const dentro = { left: rb.left + parseFloat(cs.paddingLeft) - 0.5, right: rb.right - parseFloat(cs.paddingRight) + 0.5 };
        const cabe = (r) => r.left >= dentro.left && r.right <= dentro.right;
        const outros = [...carta.querySelectorAll(".carta-acoes > button")].filter((x) => x !== bt && x.checkVisibility());
        // O nome do herói aparece (não fica atrás de corte nenhum): o trecho "Taro" da linha de cima cabe no cartão.
        const antes = carta.querySelector(".carta-antes");
        const no = antes && antes.firstChild, i = no && no.textContent ? no.textContent.indexOf("Taro") : -1;
        let heroi = false;
        if (i >= 0) { const rh = document.createRange(); rh.setStart(no, i); rh.setEnd(no, i + 4); const r = rh.getBoundingClientRect(); heroi = r.width > 0 && cabe(r); }
        return { heroi, botao: cabe(bt.getBoundingClientRect()), outros: outros.length > 0 && outros.every((x) => cabe(x.getBoundingClientRect())),
          nomes: outros.map((x) => x.textContent.trim()), sw: document.documentElement.scrollWidth,
          titulo: cabe(h3.getBoundingClientRect()) && h3.scrollWidth <= h3.clientWidth + 1 && !(getComputedStyle(h3).textOverflow === "ellipsis" && h3.scrollWidth > h3.clientWidth + 1) };
      }, titulo);
      ok(s && s.botao && s.outros && s.sw <= w && s.titulo,
        `${tam} Em andamento, "${titulo.slice(0, 28)}" (${titulo.length} letras): continuar e ${s ? s.nomes.join("/") : "?"} dentro do cartão, título inteiro`);
      ok(s && s.heroi, `${tam} Em andamento, "${titulo.slice(0, 28)}": o nome do herói fica à vista no cartão (não some)`);
    }
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
