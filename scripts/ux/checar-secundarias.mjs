// UX-4: conferência das telas secundárias num Chrome de verdade, em 1920×1000, 768×1024, 412×892 e 360×640.
// Login (botão cheio, contador, "Esqueci a senha", Discord/VIP sem cobrir a senha), Aparência (amostras,
// chips e o painel sem cobrir Perfil/Sair), Feedback (chips), Loja (abas e filtros numa linha, "Comprar"),
// Perfil (medalhas e aba Editar), Ficha (trilha com 2 níveis) e Changelog (linha do tempo).
//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-secundarias.mjs
// Cria uma conta nova com um herói e uma missão aberta. Sai com código 1 se alguma conferência falhar.
import { chromium } from "playwright-core";
const BASE = "http://127.0.0.1:8765";
const TAMANHOS = [[1920, 1000], [768, 1024], [412, 892], [360, 640]];
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };

async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: "POST", body: JSON.stringify(corpo),
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text(); // os turnos respondem em fluxo (SSE): aí só importa ter terminado.
  try { return JSON.parse(texto); } catch { return {}; }
}
const { token } = await api("/api/cadastro", { usuario: "secund" + Date.now().toString(36), senha: "senha-de-teste-123" });
const ficha = await api("/api/personagens", { nome: "Taro", origem: "Porto de Véspera", arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
const saga = await api("/api/sagas", { personagemId: ficha.id }, token);
await api(`/api/sagas/${saga.id}/turnos`, { abertura: true }, token);

const b = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", args: ["--no-sandbox"] });
const cruza = (a, c) => a && c && a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom;

for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const celular = w < 768;
  const abrir = async (logado, caminho = "/") => {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
    await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
    if (logado) await ctx.addInitScript((t) => { localStorage.setItem("token", t); }, token);
    const p = await ctx.newPage(); p.setDefaultTimeout(6000);
    p.on("pageerror", (e) => { falhas++; console.log("FALHA pageerror", e.message); });
    await p.goto(BASE + caminho); await p.waitForTimeout(1800);
    return { ctx, p };
  };
  const semRolagem = async (p, nome) => {
    const sw = await p.evaluate(() => document.documentElement.scrollWidth);
    ok(sw <= w, `${tam} ${nome} sem rolagem horizontal (${sw} ≤ ${w})`);
  };

  // ---------------------------------------------------------------- Login
  {
    const { ctx, p } = await abrir(false);
    await semRolagem(p, "login");
    const l = await p.evaluate(() => {
      const r = (s) => { const el = document.querySelector(s); if (!el) return null; const x = el.getBoundingClientRect(); return { left: x.left, right: x.right, top: x.top + scrollY, bottom: x.bottom + scrollY, width: x.width, height: x.height }; };
      return { enviar: r("#auth-enviar"), form: r("#auth-form"), senha: r("#senha"), usuario: r("#usuario"),
        discord: r(".auth-grupo-discord"), vip: r('.auth-grupo-flutuante:not(.auth-grupo-discord)'),
        esqueci: document.querySelector("#auth-esqueci").checkVisibility(), srd: r(".credito-srd-dobra > summary") };
    });
    ok(l.enviar.width >= l.usuario.width - 2 && l.enviar.height >= 44, `${tam} login: "Entrar" na largura do campo (${Math.round(l.enviar.width)}px) e ≥ 44px`);
    ok(l.esqueci, `${tam} login: "Esqueci a senha" à vista no modo Entrar`);
    if (celular) ok(!cruza(l.discord, l.senha) && !cruza(l.vip, l.senha) && !cruza(l.discord, l.enviar) && !cruza(l.vip, l.enviar), `${tam} login: Discord e Grupo VIP não cobrem senha nem "Entrar"`);
    ok(l.srd && l.srd.height >= 44, `${tam} rodapé SRD vira o link "Licença SRD" (${l.srd ? Math.round(l.srd.height) : 0}px)`);
    await p.evaluate(() => document.querySelector("#auth-tab-criar").click());
    await p.fill("#usuario", "ab"); await p.waitForTimeout(100);
    const c = await p.evaluate(() => ({ esqueci: document.querySelector("#auth-esqueci").checkVisibility(), contador: document.querySelector("#usuario-contador").textContent,
      erro: document.querySelector("#usuario-contador").dataset.erro, ajuda: document.querySelector("#auth-ajuda-linha").checkVisibility() }));
    ok(!c.esqueci && c.ajuda && c.contador === "2/24" && c.erro === "true", `${tam} criar conta: contador ${c.contador} em alerta e sem "Esqueci a senha"`);
    await ctx.close();
  }

  // ---------------------------------------------------------------- Aparência, Feedback, Loja, Perfil
  {
    const { ctx, p } = await abrir(true);
    // UX5-02: a Aparência abre pelo menu da conta (avatar).
    await p.evaluate(() => { document.querySelector("#menu-conta").open = true; document.querySelector("#menu-aparencia").click(); }); await p.waitForTimeout(400);
    await semRolagem(p, "aparência aberta");
    const a = await p.evaluate(() => {
      const r = (s) => { const el = document.querySelector(s); if (!el || !el.checkVisibility()) return null; const x = el.getBoundingClientRect(); return { left: x.left, right: x.right, top: x.top, bottom: x.bottom }; };
      return { painel: r(".aparencia-painel"), avatar: r("#menu-conta > summary"), loja: r("#abrir-loja"),
        amostras: document.querySelectorAll(".aparencia-painel .amostra-cor").length,
        qualidade: document.querySelectorAll("#mesa-qualidade + .chips-escolha .chip-escolha").length };
    });
    ok(a.amostras === 4 && a.qualidade === 5, `${tam} aparência: ${a.amostras} amostras de tinta e ${a.qualidade} chips de dados`);
    ok(a.painel && a.avatar && a.loja && !cruza(a.painel, a.avatar) && !cruza(a.painel, a.loja), `${tam} aparência: abre pelo menu da conta e não cobre o avatar nem a Loja`);
    const t = await p.evaluate(() => { document.querySelector('.amostra-cor[data-tinta="violeta"]').click(); const v = document.documentElement.dataset.tinta;
      document.querySelector('.amostra-cor[data-tinta="sepia"]').click(); return v; });
    ok(t === "violeta", `${tam} aparência: tocar a amostra troca a tinta (${t})`);
    await p.evaluate(() => { document.querySelector("details.aparencia").open = false; }); await p.waitForTimeout(200);

    await p.evaluate(() => document.querySelector("#abrir-feedback").click()); await p.waitForTimeout(500);
    const f = await p.evaluate(() => { const chips = [...document.querySelectorAll("#feedback-tipo + .chips-escolha .chip-escolha")];
      chips[2].click(); return { n: chips.length, nomes: chips.map((c) => c.textContent).join("/"), valor: document.querySelector("#feedback-tipo").value,
        dw: Math.round(document.querySelector("#feedback-dialog").getBoundingClientRect().width) }; });
    ok(f.n === 3 && f.valor === "ideia" && f.dw <= w, `${tam} feedback: chips ${f.nomes}, o toque troca o tipo (${f.valor})`);
    await p.evaluate(() => document.querySelector("#feedback-dialog").close());

    await p.evaluate(() => window.abrirLoja()); await p.waitForTimeout(1500);
    await semRolagem(p, "loja");
    const lj = await p.evaluate(() => {
      const topos = (s) => new Set([...document.querySelectorAll(s)].filter((el) => el.checkVisibility()).map((el) => Math.round(el.getBoundingClientRect().top))).size;
      const cartoes = [...document.querySelectorAll("#mesa-encaixes .loja-cartao")];
      const pagos = cartoes.filter((c) => c.dataset.emUso !== "true" && !/Grátis|Na coleção/.test(c.querySelector(".loja-cartao-selo").textContent));
      const caixa = document.querySelector("#loja-dialog").getBoundingClientRect();
      const cortados = [...document.querySelectorAll("#loja-dialog .loja-abas [role=tab], #mesa-filtros > .loja-filtro")]
        .filter((el) => el.checkVisibility() && el.getBoundingClientRect().right > caixa.right + 1).length;
      return { abas: topos("#loja-dialog .loja-abas [role=tab]"), filtros: topos("#mesa-filtros > .loja-filtro"), cortados,
        dw: Math.round(document.querySelector("#loja-dialog").getBoundingClientRect().width),
        comprar: pagos.every((c) => { const bs = c.querySelectorAll(".loja-cartao-comprar"); const t = bs[0] && bs[0].textContent;
          return bs.length === 1 && (t.startsWith("Comprar") || (/^Faltam \d+ ◆$/.test(t) && bs[0].disabled)); }),
        pagos: pagos.length, faltam: document.querySelectorAll("#mesa-encaixes .loja-faltam").length };
    });
    // UX5-06: nada cortado. No celular as 6 abas ficam em 2 linhas de 3 (ícone em cima do rótulo) e os filtros
    // quebram linha; no computador as abas ficam numa linha só.
    ok(lj.cortados === 0 && lj.abas <= (lj.dw < 641 ? 2 : 1), `${tam} loja: abas e filtros à vista, sem corte (${lj.abas} linha(s) de abas, ${lj.filtros} de filtros, ${lj.cortados} cortado(s))`);
    ok(lj.dw <= w, `${tam} loja: janela cabe (${lj.dw} ≤ ${w})`);
    ok(lj.pagos > 0 && lj.comprar, `${tam} loja: ${lj.pagos} cartões pagos, cada um com um "Comprar" (ou "Faltam N ◆" desligado, UX5-01)`);
    await p.evaluate(() => document.querySelector("#loja-tab-equipamentos").click()); await p.waitForTimeout(800);
    const eq = await p.evaluate(() => {
      const linha = document.querySelector(".loja-filtros-runas > .loja-linha");
      const r = linha && linha.getBoundingClientRect();
      return { mais: !!document.querySelector(".loja-mais-filtros > summary"), alto: r ? Math.round(r.height) : 0,
        tipos: new Set([...document.querySelectorAll(".loja-runas .inv-filtros > .inv-filtro")].map((el) => Math.round(el.getBoundingClientRect().top))).size };
    });
    ok(eq.mais && eq.tipos <= 1 && eq.alto <= (celular ? 110 : 60), `${tam} loja Equipamentos: busca e "Mais filtros" numa linha (${eq.alto}px), tipos numa faixa`);
    await p.evaluate(() => document.querySelector("#fechar-loja").click()); await p.waitForTimeout(300);

    await p.evaluate(() => document.querySelector("#abrir-perfil").click()); await p.waitForTimeout(1200);
    // UX5-04: a medalha virou um tile com anel de progresso; cada uma que falta mostra o anel.
    const pf = await p.evaluate(() => ({ medalhas: document.querySelectorAll("#perfil-conquistas .medalha-tile").length,
      barras: document.querySelectorAll("#perfil-conquistas .medalha-tile svg circle").length ? document.querySelectorAll("#perfil-conquistas .medalha-tile").length : 0,
      bloqueadas: document.querySelectorAll("#perfil-conquistas .medalha-tile").length,
      formVisivel: document.querySelector("#perfil-editar").checkVisibility(), dw: Math.round(document.querySelector("#perfil-dialog").getBoundingClientRect().width) }));
    ok(pf.medalhas > 0 && pf.barras === pf.bloqueadas && !pf.formVisivel && pf.dw <= w, `${tam} perfil: ${pf.medalhas} medalhas, anel de progresso em cada uma, edição fora da aba Perfil`);
    await p.evaluate(() => document.querySelector("#perfil-tab-editar").click()); await p.waitForTimeout(200);
    const ed = await p.evaluate(() => ({ form: document.querySelector("#perfil-editar").checkVisibility(), ver: document.querySelector("#perfil-painel-ver").checkVisibility(),
      topo: Math.round(document.querySelector("#perfil-campo-titulo").getBoundingClientRect().top) }));
    ok(ed.form && !ed.ver && ed.topo < h, `${tam} perfil: aba "Editar perfil" mostra o formulário acima da dobra (${ed.topo}px)`);
    await ctx.close();
  }

  // ---------------------------------------------------------------- Ficha da aventura
  {
    const { ctx, p } = await abrir(true);
    // Redesenho de Heróis (19/12): a aventura em andamento continua por Aventuras › Em andamento.
    await p.evaluate(() => { document.querySelector("#tela-tab-aventuras").click(); document.querySelector("#aventuras-vista-andamento").click(); }); await p.waitForTimeout(1200);
    await p.evaluate(() => document.querySelector("#aventuras-lista .carta-acao").click()); await p.waitForTimeout(2500);
    await p.evaluate(() => document.querySelector("#abrir-ficha-aventura").click()); await p.waitForTimeout(1200);
    await semRolagem(p, "ficha");
    const fi = await p.evaluate(() => {
      const d = document.querySelector("#ficha-aventura");
      return { itens: [...document.querySelectorAll("#ficha-aventura-trilha > li")].map((li) => li.dataset.posicao).join(","),
        dw: Math.round(d.getBoundingClientRect().width), colunas: getComputedStyle(d).gridTemplateColumns.split(" ").length,
        contas: [...d.querySelectorAll(".atributo-celula > small")].filter((s) => s.checkVisibility()).length };
    });
    ok(fi.itens === "atual,proximo", `${tam} ficha: trilha só com o nível atual e o próximo (${fi.itens})`);
    ok(fi.dw <= w && fi.contas === 0, `${tam} ficha: cabe (${fi.dw} ≤ ${w}) e sem a conta repetida em cada atributo`);
    if (w >= 1024) ok(fi.colunas === 2, `${tam} ficha: duas colunas no desktop`);
    await ctx.close();
  }

  // ---------------------------------------------------------------- Changelog
  {
    const { ctx, p } = await abrir(false, "/changelog");
    await semRolagem(p, "changelog");
    const ch = await p.evaluate(() => ({ cartoes: document.querySelectorAll(".changelog-linha > .changelog-versao .versao-cartao").length,
      links: document.querySelectorAll(".changelog-sumario a").length,
      alvos: [...document.querySelectorAll(".changelog-sumario a")].every((a) => document.querySelector(a.getAttribute("href"))),
      menorAlvo: Math.min(...[...document.querySelectorAll(".changelog-sumario a")].map((a) => a.getBoundingClientRect().height)) }));
    ok(ch.cartoes >= 10 && ch.links === ch.cartoes && ch.alvos && ch.menorAlvo >= 44, `${tam} changelog: ${ch.cartoes} versões em cartões e sumário com ${ch.links} links de ${Math.round(ch.menorAlvo)}px`);
    await ctx.close();
  }
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "tudo certo");
process.exit(falhas ? 1 : 0);
