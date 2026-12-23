// Inventário (22/12, PR #439): os nove espaços da ficha contêm nomes longos de equipamento.
// Regra vigente medida aqui (cascata da main em 23/12/2026): gravura.css (.gravura .inventario
// .inv-espaco-rotulo) põe -webkit-line-clamp:2 + -webkit-box-orient:vertical + overflow:hidden + overflow-wrap:anywhere
// e o comentário do próprio CSS diz "nome do item em até duas linhas, cortado com reticências";
// ux.css (#cidade-inventario …) soma max-height:2.2em e line-height:1.1 (duas linhas exatas); celular.css
// ainda declara text-overflow:ellipsis para o rótulo. Nas telas baixas (<=40rem e <=45rem de altura, ex. 360×640)
// gravura.css esconde o rótulo escrito (sr-only de 1 px) e o nome segue no rótulo acessível e no toque.
// Então o checador mede: rótulo em até duas linhas, clamp 2 com overflow hidden (reticências quando corta),
// nada vazando do espaço, tamanho dos espaços estável entre lotes e, no painel de detalhes, o nome inteiro
// (.inv-det-nome com overflow-wrap:anywhere). Lotes: os nove nomes mais longos do motor (app/engine/equipment),
// três nomes reais repetidos nos nove espaços e um nome sem espaço nenhum, em 360×640, 412×892 e 1366×768.
// Roda offline: monta a página só com os CSS do index.html e os scripts arte-ia/arte/inventario, servidos de static/.
//   npm install --no-save --prefix /tmp/pw playwright@1.63.0  (fora do repositório, como no CI)
//   NODE_PATH=/tmp/pw/node_modules CHROME=/caminho/do/chrome node scripts/ux/checar-nomes-slots.mjs
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(path.join(process.cwd(), "noop.js"));
const { chromium } = require("playwright");

// Nove nomes mais longos de app/engine/equipment (ordenados por tamanho, sem repetição), conferidos em 23/12/2026.
const MAIS_LONGOS = [
  "a Aljava de Pontas de Têmpera Tripla", "a Pedra de Órbita da Absorção Maior", "a cota de malha de têmpera tripla",
  "o Cinturão da Força da Tempestade", "a cota de malha de têmpera dupla", "a espada longa de têmpera tripla",
  "o couro batido de têmpera tripla", "um anel de resistência ao veneno", "a Lasca da Brasa que Não Esfria",
];
const TRES_REAIS = ["o manto de vidro soprado", "a Aljava Matadora de Colossos", "o arco longo de têmpera tripla"];
const LOTES = [
  ["os nove nomes mais longos do motor", MAIS_LONGOS],
  ["três nomes reais repetidos", [...TRES_REAIS, ...TRES_REAIS, ...TRES_REAIS]],
  ["nome sem espaço nenhum", Array.from({ length: 9 }, () => "W".repeat(100))],
];

let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK    " : "FALHA ") + m); };

const css = [...fs.readFileSync("static/index.html", "utf8").matchAll(/href="(\/static\/[^"]+\.css[^"]*)"/g)].map((m) => m[1]);
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of [[360, 640], [412, 892], [1366, 768]]) {
  const tam = `${w}×${h}`;
  const page = await b.newPage({ viewport: { width: w, height: h }, hasTouch: w < 600 });
  page.on("pageerror", (e) => { falhas++; console.log(`FALHA ${tam} pageerror ${e.message}`); });
  await page.route("**/*", (rota) => {
    const arquivo = path.join("static", decodeURIComponent(new URL(rota.request().url()).pathname.replace(/^\/static\//, "")));
    if (fs.existsSync(arquivo)) rota.fulfill({ path: arquivo }).catch(() => rota.abort());
    else rota.abort();
  });
  await page.setContent(
    '<base href="http://localhost/">' + css.map((s) => `<link rel="stylesheet" href="${s}">`).join("")
      + '<section id="lobby" class="gravura"><section id="hub"><div id="hub-painel-mochila">'
      + '<section id="cidade-inventario" class="inventario"></section></div></section></section>',
  );
  for (const script of ["arte-ia", "arte", "inventario"]) await page.addScriptTag({ path: `static/${script}.js` });
  await page.evaluate(() => document.fonts.ready);
  let medidas = null;
  for (const [nomeDoLote, lote] of LOTES) {
    await page.evaluate((nomes) => {
      const rotulos = { cabeca: "Cabeça", manto: "Manto", armadura: "Peito", maos: "Mãos", pes: "Pés",
        acessorio: "Acessório", arma: "Arma", escudo: "Escudo", distancia: "Distância" };
      const espacos = rpgInventario.ESPACOS.map(({ slot }, i) => ({ slot, nome: rotulos[slot] || slot,
        item: { slot, nome: nomes[i], raridade: "comum", raridadeNome: "Comum", tipoArmadura: "leve", quantidade: 1 } }));
      rpgInventario.renderizar(document.querySelector("#cidade-inventario"), { inventario: { espacos, mochila: [] }, acoes: {} });
    }, lote);
    await page.waitForTimeout(150);
    const slots = page.locator('.inv-palco[data-boneco="pe"] .inv-espaco');
    ok((await slots.count()) === 9, `${tam} boneco de pé com os nove espaços (${nomeDoLote})`);
    const problemas = await slots.evaluateAll((bs) => bs.flatMap((espaco) => {
      const rotulo = espaco.querySelector(".inv-espaco-rotulo"), s = getComputedStyle(rotulo);
      const a = espaco.getBoundingClientRect(), r = rotulo.getBoundingClientRect();
      const linha = parseFloat(s.lineHeight) || 0;
      const escrito = !(s.position === "absolute" && parseFloat(s.width) <= 2);
      const achados = [];
      if (espaco.scrollWidth > espaco.clientWidth || espaco.scrollHeight > espaco.clientHeight) achados.push("o espaço transborda");
      if (!escrito) {
        // Tela baixa (gravura.css): rótulo fora da vista, mas o nome segue no rótulo acessível do espaço.
        const aria = espaco.getAttribute("aria-label") || "";
        if (!aria.includes(rotulo.textContent.trim())) achados.push("nome fora do rótulo acessível");
      } else {
        if (s.webkitLineClamp !== "2") achados.push("line-clamp=" + s.webkitLineClamp);
        if (s.overflow !== "hidden") achados.push("overflow=" + s.overflow);
        if (linha && r.height > 2 * linha + 1) achados.push("rótulo alto demais (" + Math.round(r.height) + "px)");
        if (r.left < a.left - 0.5 || r.right > a.right + 0.5 || r.top < a.top - 0.5 || r.bottom > a.bottom + 0.5) achados.push("rótulo fora do espaço");
      }
      return achados.length ? [espaco.dataset.slot + ": " + achados.join("; ")] : [];
    }));
    ok(!problemas.length, `${tam} rótulo em até duas linhas (clamp 2), dentro do espaço e com nome acessível (${nomeDoLote})${problemas.length ? " — " + problemas.join(" | ") : ""}`);
    const atual = await slots.evaluateAll((bs) => bs.map((espaco) => [espaco.offsetWidth, espaco.offsetHeight]));
    ok(medidas === null || JSON.stringify(atual) === JSON.stringify(medidas), `${tam} os nove espaços mudam só o rótulo, nunca o tamanho (${nomeDoLote})`);
    if (medidas === null) medidas = atual;
    ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${tam} sem rolagem horizontal (${nomeDoLote})`);
    const detalhesComFalha = [];
    for (let i = 0; i < lote.length; i++) {
      const escolhido = slots.nth(i);
      if (w < 600) await escolhido.tap(); else await escolhido.click();
      const nome = lote[i], curto = nome.length > 40 ? nome.slice(0, 40) + "…" : nome;
      const med = await page.locator(".inv-detalhes .inv-det-nome").evaluate((e, n) => ({
        visivel: e.offsetParent !== null || e.getClientRects().length > 0,
        texto: e.textContent, rotulo: rpgInventario.pecas.rotulo(n),
        transborda: e.scrollWidth > e.clientWidth || e.scrollHeight > e.clientHeight }), nome);
      if (!med.visivel) detalhesComFalha.push(`${curto}: painel de detalhes não visível`);
      else if (med.texto !== med.rotulo) detalhesComFalha.push(`${curto}: detalhe "${med.texto}" != rótulo "${med.rotulo}"`);
      else if (med.transborda) detalhesComFalha.push(`${curto}: detalhe transborda`);
    }
    ok(!detalhesComFalha.length, `${tam} os nove detalhes trazem o nome inteiro, sem transbordar (${nomeDoLote})${detalhesComFalha.length ? " — " + detalhesComFalha.join(" | ") : ""}`);
  }
  console.log(`${tam}: ${LOTES.length * 9} espaços e detalhes medidos`);
  await page.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "Tudo certo");
process.exit(falhas ? 1 : 0);
