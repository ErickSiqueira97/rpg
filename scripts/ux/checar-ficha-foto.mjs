// Ficha do herói (22/12/2026): imagem única, lápis "Editar foto", carta de tarô e corpo segmentado.
// Em 360×640, 412×892 e 1366×768, com um herói estelar/masculino sem foto (a gravura da raça na lista):
//   (a) "Editar foto" na Ficha → foto de mais de 2 MB → a lista de heróis, o cabeçalho da Ficha (a carta) e o
//       botão "Usar a gravura da raça" mudam SEM recarregar a página;
//   (b) o cabeçalho da Ficha mostra a carta inteira: moldura, numeral romano do nível e placa com o nome,
//       sem estourar o cabeçalho nem a largura da tela;
//   (c) a seção "Retrato e corpo" não tem as duas miniaturas nem o texto de instrução, só "Editar foto";
//   (d) o corpo do boneco é uma pílula segmentada só (opções sem borda própria) e a troca chega ao servidor;
//   (e) QA de 22/12: o bloco "Retrato e corpo" fica ao centro da folha (título, "Editar foto", "Usar a gravura da
//       raça", rótulo do corpo e a pílula), sem o ◆ no título nem ícone no botão; Atributos segue à esquerda.
//   DATABASE_PATH=/tmp/rpg-ficha-foto.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
//   npm i playwright-core  (numa pasta fora do repositório)  e  CHROME=/caminho/do/chrome
//   node scripts/ux/checar-ficha-foto.mjs [pasta-de-capturas]
import { chromium } from "playwright-core";
import fs from "node:fs";
const BASE = process.env.BASE || "http://127.0.0.1:8765";
const out = process.argv[2] || "/tmp/ficha-foto";
const TAMANHOS = [[360, 640], [412, 892], [1366, 768]];
fs.mkdirSync(out, { recursive: true });
let falhas = 0;
const ok = (c, m) => { if (!c) falhas++; console.log((c ? "OK   " : "FALHA") + " " + m); };
async function api(caminho, corpo, token) {
  const r = await fetch(BASE + caminho, { method: corpo ? "POST" : "GET", body: corpo ? JSON.stringify(corpo) : undefined,
    headers: { "content-type": "application/json", ...(token ? { authorization: "Bearer " + token } : {}) } });
  const texto = await r.text();
  try { return JSON.parse(texto); } catch { return {}; }
}
const usuario = "fichafoto" + Date.now().toString(36);
const { token } = await api("/api/cadastro", { usuario, senha: "senha-de-teste-123", termo: true });
const heroi = await api("/api/personagens", { nome: "Ravi", raca: "estelar", corpo: "masculino", origem: "Porto de Véspera",
  arquetipo: "Errante", conceito: "procura o farol",
  atributos: Object.fromEntries(["forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia"].map((n) => [n, 6])) }, token);
if (!heroi.id) { console.log("FALHA não criou o herói: " + JSON.stringify(heroi)); process.exit(1); }

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
for (const [w, h] of TAMANHOS) {
  const tam = w + "x" + h;
  const celular = w < 768;
  // Cada tamanho começa do zero: sem foto (a gravura da raça) e corpo masculino.
  await api(`/api/personagens/${heroi.id}/retrato`, { galeria: "raca:estelar" }, token);
  await api(`/api/personagens/${heroi.id}/corpo`, { corpo: "masculino" }, token);
  const ctx = await b.newContext({ viewport: { width: w, height: h }, isMobile: celular, hasTouch: celular });
  await ctx.route(/^(?!http:\/\/127\.0\.0\.1).*/, (r) => r.abort());
  await ctx.addInitScript((t) => { localStorage.setItem("token", t); localStorage.setItem("mesaQualidade", "2d"); }, token);
  const p = await ctx.newPage(); p.setDefaultTimeout(10000);
  p.on("pageerror", (e) => { falhas++; console.log("FALHA " + tam + " pageerror " + e.message); });
  await p.goto(BASE + "/"); await p.waitForTimeout(1800);
  if (await p.evaluate(() => !document.querySelector("#jogo").hidden)) { await p.click("#inicio"); await p.waitForTimeout(800); }
  const cartaoLista = `#personagens .card-personagem[data-id="${heroi.id}"] figure.retrato`;
  // A gravura da raça baixa só perto da tela (rpgArte.adiarImagem): até lá a URL fica em data-href.
  const hrefs = (sel) => p.evaluate((s) => [...document.querySelectorAll(s + " image")].map((i) => i.getAttribute("href") || i.dataset.href || ""), sel);
  ok((await hrefs(cartaoLista)).some((u) => /estelar-masculino-192\.webp/.test(u)), `${tam} lista começa com a gravura estelar-masculino`);
  // Marca a página: se houver reload, a marca some.
  await p.evaluate(() => { window.__semReload = true; });

  // Abre a Ficha pelo hub (no celular a tela do herói precisa estar à vista).
  await p.evaluate(() => document.querySelector("#hub-perfil").click());
  await p.waitForSelector("#ficha-aventura[open]");
  await p.waitForTimeout(500);
  await p.click("#ficha-aventura details.retrato-trocar > summary");
  await p.waitForTimeout(300);

  // (b) carta completa no cabeçalho.
  const carta = await p.evaluate(() => {
    const fig = document.querySelector("#ficha-aventura-retrato");
    const svg = fig.querySelector("svg");
    const cab = document.querySelector("#ficha-aventura .sheet-drawer-header");
    const r = fig.getBoundingClientRect();
    return {
      carta: Boolean(svg && svg.classList.contains("retrato-carta")) && fig.classList.contains("retrato-em-carta"),
      compacto: fig.classList.contains("retrato-pequeno") || Boolean(fig.querySelector(".retrato-compacto")),
      textos: [...fig.querySelectorAll("text")].map((t) => t.textContent),
      moldura: fig.querySelectorAll("svg > rect").length >= 2,
      largura: r.width, altura: r.height, direita: r.right, esquerda: r.left,
      cabOk: cab.scrollWidth <= cab.clientWidth + 1,
      vw: document.documentElement.clientWidth,
    };
  });
  ok(carta.carta && !carta.compacto, `${tam} (b) o cabeçalho da Ficha é a carta de tarô completa`);
  ok(carta.moldura, `${tam} (b) a carta tem moldura`);
  ok(carta.textos.includes("I") && carta.textos.includes("Ravi"), `${tam} (b) numeral do nível e placa do nome (${carta.textos.join(" | ")})`);
  ok(carta.largura >= 96 && carta.largura <= 128 && Math.abs(carta.altura / carta.largura - 1.6) < 0.05,
    `${tam} (b) tamanho de carta legível 5/8 (${Math.round(carta.largura)}×${Math.round(carta.altura)})`);
  ok(carta.esquerda >= 0 && carta.direita <= carta.vw && carta.cabOk, `${tam} (b) a carta não estoura o cabeçalho nem a tela`);

  const arte = p.locator("#ficha-aventura-retrato image");
  ok(await arte.getAttribute("preserveAspectRatio") === "xMidYMid meet", tam + " gravura inteira na carta");

  // (c) seção sem as miniaturas nem o texto verboso, com o lápis.
  const secao = await p.evaluate(() => {
    const d = document.querySelector("#ficha-aventura details.retrato-trocar");
    const vis = (el) => el && el.checkVisibility({ checkVisibilityCSS: true });
    const editar = d.querySelector("button.retrato-editar");
    return {
      miniaturas: d.querySelectorAll(".retrato-opcao, .retrato-galeria, svg").length,
      texto: d.textContent.replace(/\s+/g, " "),
      editar: vis(editar) ? editar.textContent.trim() : "",
      voltar: vis(d.querySelector(".retrato-voltar")),
    };
  });
  ok(secao.miniaturas === 0, `${tam} (c) sem as miniaturas "Gravura da raça (padrão)" × "Sua imagem"`);
  ok(!/Quem você quiser ser|Trocar a imagem do seu herói|Enviar a imagem do seu herói|\(padrão\)|em uso/.test(secao.texto), `${tam} (c) sem o texto de instrução`);
  ok(secao.editar === "Editar foto", `${tam} (c) botão "Editar foto", só o texto (${secao.editar})`);
  ok(!secao.voltar, `${tam} (c) sem foto, nada de "Usar a gravura da raça"`);
  await p.screenshot({ path: `${out}/ficha-antes-${tam}.png` });

  // (a) foto de mais de 2 MB pelo lápis.
  const b64 = await p.evaluate(() => new Promise((resolve) => {
    const c = document.createElement("canvas"); c.width = 2400; c.height = 3200;
    const g = c.getContext("2d"); const img = g.createImageData(c.width, c.height);
    for (let i = 0; i < img.data.length; i += 4) { img.data[i] = Math.random() * 255; img.data[i + 1] = Math.random() * 255; img.data[i + 2] = Math.random() * 255; img.data[i + 3] = 255; }
    g.putImageData(img, 0, 0);
    c.toBlob((bl) => { const fr = new FileReader(); fr.onload = () => resolve(fr.result.split(",")[1]); fr.readAsDataURL(bl); }, "image/jpeg", 0.95);
  }));
  const foto = Buffer.from(b64, "base64");
  ok(foto.length > 2 * 1024 * 1024, `${tam} (a) foto de teste com ${(foto.length / 1048576).toFixed(2)} MB`);
  const [escolha] = await Promise.all([p.waitForEvent("filechooser"), p.click("#ficha-aventura .retrato-editar")]);
  const envio = p.waitForResponse((r) => r.url().endsWith(`/api/personagens/${heroi.id}/retrato`) && r.request().method() === "POST");
  await escolha.setFiles({ name: "camera.jpg", mimeType: "image/jpeg", buffer: foto });
  const resp = await envio;
  ok(resp.status() === 200, `${tam} (a) POST do retrato ${resp.status()}`);
  await p.waitForFunction(() => document.querySelector("#ficha-aventura-retrato-aviso").textContent === "Retrato atualizado.");
  const fotoUrl = ((await resp.json()).ficha || {}).retrato?.url || "";
  ok(/^\/api\/retratos\//.test(fotoUrl), `${tam} (a) o servidor gravou a foto (${fotoUrl})`);
  ok((await hrefs("#ficha-aventura-retrato")).includes(fotoUrl), `${tam} (a) a carta do cabeçalho mostra a foto`);
  ok((await hrefs(cartaoLista)).includes(fotoUrl), `${tam} (a) o cartão do herói na lista mostra a foto sem reload`);
  ok(await p.evaluate(() => window.__semReload === true), `${tam} (a) a página não recarregou`);
  const depois = await p.evaluate(() => {
    const v = document.querySelector("#ficha-aventura .retrato-voltar");
    return { voltar: v && v.checkVisibility() ? v.textContent : "", carta: Boolean(document.querySelector("#ficha-aventura-retrato svg.retrato-carta")) };
  });
  ok(depois.carta, `${tam} (a) depois da troca o cabeçalho continua carta completa`);
  ok(depois.voltar === "Usar a gravura da raça", `${tam} (a) com a foto em uso aparece "Usar a gravura da raça"`);
  await p.screenshot({ path: `${out}/ficha-com-foto-${tam}.png` });

  // (e) bloco centrado e sem ícones genéricos (com a foto em uso, para medir também "Usar a gravura da raça").
  const centro = await p.evaluate(() => {
    const d = document.querySelector("#ficha-aventura details.retrato-trocar");
    const sum = d.querySelector(":scope > summary");
    const dr = d.getBoundingClientRect();
    const meio = dr.left + dr.width / 2;
    // Centro da caixa de tinta de cada peça (o texto do título por Range, não a faixa inteira do summary).
    const desvio = (r) => Math.round(Math.abs(r.left + r.width / 2 - meio));
    const rTexto = (el) => { const g = document.createRange(); g.selectNodeContents(el); return g.getBoundingClientRect(); };
    const linhaSeletor = [...d.querySelectorAll("#ficha-aventura-retrato-seletor > button")].filter((b) => b.checkVisibility())
      .map((b) => b.getBoundingClientRect());
    const uniao = (rs) => { const l = Math.min(...rs.map((r) => r.left)), rr = Math.max(...rs.map((r) => r.right)); return { left: l, width: rr - l }; };
    // Rótulo e pílula do corpo: numa linha só (desktop), o par é que fica ao centro; quebrando (celular), cada um.
    const corpoPecas = () => {
      const rr = d.querySelector(".corpo-segmentado-rotulo").getBoundingClientRect();
      const pr = d.querySelector(".pilula-segmentada").getBoundingClientRect();
      if (rr.bottom > pr.top + 2) return { corpo: desvio(uniao([rr, pr])) };
      return { rotulo: desvio(rr), pilula: desvio(pr) };
    };
    const mesmaLinha = linhaSeletor.length < 2 || Math.abs(linhaSeletor[0].top - linhaSeletor[1].top) < 2;
    const pecas = {
      titulo: desvio(rTexto(sum)),
      editar: mesmaLinha ? desvio(uniao(linhaSeletor)) : desvio(linhaSeletor[0]),
      voltar: mesmaLinha ? 0 : desvio(linhaSeletor[1]),
      ...corpoPecas(),
    };
    const atr = [...document.querySelectorAll("#ficha-aventura section > h3")].find((h) => h.textContent === "Atributos");
    const sec = atr.closest("section").getBoundingClientRect();
    return {
      pecas, folha: Math.round(dr.width),
      marcador: getComputedStyle(sum, "::before").content,
      icones: d.querySelectorAll("button span, button svg, button img").length,
      textoEditar: d.querySelector(".retrato-editar").textContent,
      atributosEsquerda: Math.round(atr.getBoundingClientRect().left - sec.left) <= 2 && getComputedStyle(atr).textAlign !== "center",
      vw: document.documentElement.clientWidth, direita: dr.right,
    };
  });
  const pior = Math.max(...Object.values(centro.pecas));
  ok(pior <= 2, `${tam} (e) bloco ao centro da folha de ${centro.folha}px (desvio em px ${JSON.stringify(centro.pecas)})`);
  ok(centro.marcador === "none" || centro.marcador === "normal", `${tam} (e) sem o ◆ antes de "Retrato e corpo" (${centro.marcador})`);
  ok(centro.icones === 0 && centro.textoEditar === "Editar foto", `${tam} (e) "Editar foto" sem canetinha`);
  ok(centro.atributosEsquerda, `${tam} (e) Atributos segue como estava (alinhado à esquerda)`);
  ok(centro.direita <= centro.vw, `${tam} (e) o bloco não estoura a tela`);

  // (d) corpo como pílula segmentada única.
  const pilula = await p.evaluate(() => {
    const host = document.querySelector("#ficha-aventura-corpo");
    const pil = host.querySelectorAll(".pilula-segmentada");
    const labels = [...host.querySelectorAll(".pilula-segmentada label")];
    const radios = [...host.querySelectorAll('input[type="radio"][name="corpo-aventura"]')];
    const cs = (el) => getComputedStyle(el);
    return {
      pilulas: pil.length,
      fieldset: Boolean(document.querySelector("#ficha-aventura details fieldset")),
      bordasNasOpcoes: labels.filter((l) => parseFloat(cs(l).borderTopWidth) > 0).length,
      rotulos: labels.map((l) => l.textContent.trim()),
      radios: radios.length,
      marcado: (radios.find((r) => r.checked) || {}).value,
      mesmaLinha: labels.length === 2 && Math.abs(labels[0].getBoundingClientRect().top - labels[1].getBoundingClientRect().top) < 2,
    };
  });
  ok(pilula.pilulas === 1 && !pilula.fieldset, `${tam} (d) uma pílula só, sem fieldset`);
  ok(pilula.bordasNasOpcoes === 0, `${tam} (d) opções sem borda própria`);
  ok(pilula.rotulos.join("|") === "Masculino|Feminino" && pilula.radios === 2 && pilula.mesmaLinha, `${tam} (d) Masculino | Feminino lado a lado, com rádios de verdade`);
  ok(pilula.marcado === "masculino", `${tam} (d) começa em Masculino`);
  const troca = p.waitForResponse((r) => r.url().endsWith(`/api/personagens/${heroi.id}/corpo`) && r.request().method() === "POST");
  await p.click('#ficha-aventura-corpo label:has(input[value="feminino"])');
  const rc = await troca;
  ok(rc.status() === 200 && (await rc.json()).corpo === "feminino", `${tam} (d) a troca chega ao servidor (${rc.status()})`);
  await p.waitForTimeout(300);
  const aceso = await p.evaluate(() => {
    const fem = document.querySelector('#ficha-aventura-corpo input[value="feminino"]');
    const lf = fem.closest("label"), lm = document.querySelector('#ficha-aventura-corpo input[value="masculino"]').closest("label");
    return { marcado: fem.checked, cores: getComputedStyle(lf).backgroundColor !== getComputedStyle(lm).backgroundColor };
  });
  ok(aceso.marcado && aceso.cores, `${tam} (d) Feminino marcado e aceso depois da troca`);
  ok((await hrefs("#ficha-aventura-retrato")).includes(fotoUrl), `${tam} (d) trocar o corpo não perde a foto`);
  await p.screenshot({ path: `${out}/ficha-corpo-${tam}.png` });
  ok(await arte.getAttribute("preserveAspectRatio") === "xMidYMid meet", tam + " foto inteira na carta");

  // A arte de corpo inteiro fica no inventário do herói. Ampliar deve aumentar
  // o desenho sem empurrá-lo para baixo dos equipamentos ou atrás da navegação.
  await p.evaluate(() => {
    document.querySelector("#ficha-aventura").close();
    window.rpgAbrirTelaHeroi(true);
    document.querySelector("#hub-tab-mochila").click();
  });
  const corpo = p.locator("#cidade-inventario .inv-boneco");
  await corpo.waitFor();
  const antes = await corpo.boundingBox();
  await p.click("#cidade-inventario .inv-ampliar");
  const depoisCorpo = await corpo.boundingBox();
  const razao = antes.width / antes.height;
  ok(depoisCorpo.width > antes.width && Math.abs(depoisCorpo.width / depoisCorpo.height - razao) < 0.01,
    tam + " corpo ampliado proporcionalmente: " + Math.round(depoisCorpo.width) + "×" + Math.round(depoisCorpo.height));
  if (celular) {
    const nav = await p.locator(".lobby-nav").boundingBox();
    ok(depoisCorpo.y >= 0 && depoisCorpo.y + depoisCorpo.height <= nav.y, tam + " corpo inteiro acima da navegação");
  }
  await p.screenshot({ path: `${out}/corpo-ampliado-${tam}.png` });
  await ctx.close();
}
await b.close();
console.log(falhas ? `${falhas} falha(s)` : "Tudo certo");
process.exit(falhas ? 1 : 0);
