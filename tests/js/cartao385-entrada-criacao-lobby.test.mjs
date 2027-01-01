// Cartão 385 (Auditoria 108, F11): entrada, criação e lobby. R01, R06, R08, R09, R11, R13, R14, R15 e R16.
// Roda o retorno.js real com DOM de mentira e as funções novas do app.js; o resto confere marcação e CSS.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const ler = (arquivo) => readFileSync(new URL("../../static/" + arquivo, import.meta.url), "utf8");
const HTML = ler("index.html");
const APP = ler("app.js");
const UX = ler("ux.css");
const RETORNO = ler("retorno.js");
const BLOCO = UX.slice(UX.indexOf("Cartão 385 (Auditoria 108, F11)"));
const trecho = (nome) => APP.slice(APP.indexOf("function " + nome), APP.indexOf("\n}\n", APP.indexOf("function " + nome)) + 2);

function no(tag) {
  const el = {
    tag, className: "", textContent: "", type: "", hidden: false, disabled: false, dataset: {}, filhos: [], ouvintes: {},
    append(...f) { el.filhos.push(...f); }, replaceChildren(...f) { el.filhos = f; },
    setAttribute() {}, remove() {}, select() {}, style: {},
    addEventListener(tipo, fn) { el.ouvintes[tipo] = fn; },
  };
  return el;
}
const todos = (el) => [el, ...(el.filhos || []).flatMap(todos)];

async function montarRetorno(estado) {
  const ctx = { document: { createElement: no, body: no("body") }, location: { origin: "https://rpg.exemplo" },
    navigator: {}, say() {}, URL };
  ctx.window = ctx;
  vm.runInNewContext(RETORNO, ctx);
  const caixa = no("div");
  const api = async (caminho) => caminho === "/api/retorno"
    ? { disponivel: true, diaDaSequencia: 1, cosmeticoNoDia: 7, ...estado }
    : { link: "/?convite=abc", recompensa: "Conjunto do Companheiro", concluidos: 0 };
  await ctx.rpgRetorno.montar(caixa, { api, personagemId: () => "h1" });
  return caixa;
}
const titulos = (caixa) => todos(caixa).filter((el) => el.tag === "h3").map((el) => el.textContent);

test("R14: no primeiro dia da conta a Recompensa de retorno não aparece; o convite continua", async () => {
  const caixa = await montarRetorno({ primeiroDia: true });
  assert.deepEqual(titulos(caixa), ["Convide um amigo"]);
  assert.equal(caixa.hidden, false);
  assert.ok(!todos(caixa).some((el) => el.textContent === "Pegar as Runas de hoje"));
});

test("R14: do segundo dia em diante a Recompensa de retorno volta", async () => {
  const caixa = await montarRetorno({ primeiroDia: false });
  assert.deepEqual(titulos(caixa), ["Recompensa de retorno", "Convide um amigo"]);
});

test("R15: retorno e convite são duas seções irmãs, cada uma com o seu título", async () => {
  const caixa = await montarRetorno({ primeiroDia: false });
  assert.deepEqual(caixa.filhos.map((el) => [el.tag, el.className]), [["section", "retorno-bloco"], ["section", "convite-amigo"]]);
  for (const secao of caixa.filhos) assert.equal(secao.filhos[0].tag, "h3");
  assert.match(HTML, /<div id="retorno-diario" class="retorno-diario" hidden><\/div>/);
  assert.match(BLOCO, /#lobby \.herois-fila > \.retorno-diario \{ padding: 0; border: 0; background: none; \}/);
  assert.match(BLOCO, /#lobby \.retorno-diario > section \{[^}]*border-top: 1px solid var\(--filete\);/);
  assert.ok(APP.includes('carregarTardio("/static/retorno.js?v=2")'));
});

test("R11: plano grátis sem vaga mostra o segundo assento apagado no lugar do botão", () => {
  const assentoDoPro = new Function(trecho("assentoDoPro") + "; return assentoDoPro;")();
  assert.equal(assentoDoPro({ podeCriar: false, assinante: false, assinatura: 3 }), "O Pro libera 3 heróis");
  assert.equal(assentoDoPro({ podeCriar: true, assinante: false, assinatura: 3 }), null);
  assert.equal(assentoDoPro({ podeCriar: false, assinante: true, assinatura: 3 }), null);
  assert.equal(assentoDoPro(null), null);
  const atualizar = trecho("atualizarAssentoNovo");
  assert.ok(atualizar.includes("botao.hidden = Boolean(texto);") && atualizar.includes("assento.hidden = !texto;"));
  assert.ok(trecho("carregarFichas").includes("atualizarAssentoNovo().catch(() => {});"));
  assert.match(HTML, /id="assento-pro" class="assento-pro" hidden><span class="assento-pro-titulo">Segundo herói<\/span>/);
  assert.ok(!/<button[^>]*id="assento-pro"/.test(HTML), "o assento apagado não é botão");
  assert.ok(BLOCO.includes("#lobby .herois-fila > p:has(#abrir-ficha[hidden]) { display: none; }"));
});

test("R13: a ampulheta tem legenda e o nome do topo some quando o cartão do herói está na tela", () => {
  assert.match(HTML, /<span class="hud-turnos-legenda" aria-hidden="true">Turnos<span class="hud-turnos-legenda-resto"> de hoje<\/span><\/span><span id="hud-turnos-valor"/);
  assert.ok(trecho("atualizarHudHeroi").includes("vigiarCartaoDoHeroi();"));
  const vigia = trecho("vigiarCartaoDoHeroi");
  assert.ok(vigia.includes("IntersectionObserver") && vigia.includes('botao.dataset.repetido = "true"'));
  assert.ok(BLOCO.includes('body > .barra-superior .hud-heroi[data-repetido="true"] { display: none; }'));
});

test("R13: o vigia acende e apaga o nome do topo pelo cartão escolhido", () => {
  const botao = { dataset: {} };
  const cartoes = [{ dataset: { id: "a" } }, { dataset: { id: "b" } }];
  let chamada = null;
  class Vigia { constructor(fn) { chamada = fn; } observe(alvo) { this.alvo = alvo; } disconnect() {} }
  const document = { querySelector: () => botao, querySelectorAll: () => cartoes };
  const vigiar = new Function("document", "IntersectionObserver", "cidadePersonagemId",
    "let vigiaCartaoHeroi = null;\n" + trecho("vigiarCartaoDoHeroi") + "; return vigiarCartaoDoHeroi;")(document, Vigia, "b");
  vigiar();
  chamada([{ isIntersecting: true }]);
  assert.equal(botao.dataset.repetido, "true");
  chamada([{ isIntersecting: false }]);
  assert.equal(botao.dataset.repetido, undefined);
});

test("R06: cada etapa abre com uma frase de mundo; a regra mora no detalhe de cada cartão", () => {
  const intros = [...HTML.matchAll(/<p class="etapa-intro">([^<]+)<\/p>/g)].map((m) => m[1]);
  assert.equal(intros.length, 5);
  assert.ok(intros.includes("Que ofício te mantém vivo?"));
  for (const frase of intros) {
    assert.ok(!frase.includes(";"), `regra encadeada por ponto e vírgula: ${frase}`);
    assert.ok(frase.length <= 60, `intro longa demais: ${frase}`);
  }
  for (const dica of ["Traz dons e uma fraqueza.", "Define perícias, um talento e onde caem os bônus de atributo.",
    "Uma marca do destino, com benefício e custo.", "Define vida, resistências, perícias e as habilidades de nível 1.",
    "A subclasse dá o foco.", "Concede Pontos de Energia e técnicas.", "Cada valor vai de 8 a 15, e os mais altos custam mais pontos."]) {
    assert.ok(HTML.includes(`<p class="folio-dica">${dica}</p>`), `faltou a regra no cartão: ${dica}`);
  }
});

test("R01: a entrada não abre pela Aparência e o formulário é plano", () => {
  assert.ok(BLOCO.includes("body:has(#auth:not([hidden])) > .barra-superior > .aparencia { display: none; }"));
  const form = /#auth #auth-form \{([^}]*)\}/.exec(BLOCO)[1];
  assert.ok(form.includes("outline: 0") && form.includes("box-shadow: none") && form.includes("padding: 0"));
});

// Cartão 393 (print do Erick, 31/12 18:24): a faixa de 6:1 era rasa demais e a barra vazia de cima, espaço morto.
// As medidas de verdade (formulário inteiro sem rolar em 360×640 e 412×892) ficam no relatório do cartão.
test("393: banner do login com altura de capa, sem a barra vazia em cima", () => {
  assert.ok(!/aspect-ratio: 6 \/ 1/.test(BLOCO), "a faixa rasa de 6:1 voltou");
  assert.ok(BLOCO.includes("body:has(#auth:not([hidden])) > .barra-superior { min-height: 0; margin: 0; }"));
  assert.match(BLOCO, /@media \(max-width: 30rem\) \{\n(?:  [^\n]*\n)*?  #auth \.auth-gravura img \{ aspect-ratio: 5 \/ 2;/);
  const baixo = /@media \(max-width: 30rem\) and \(max-height: 44rem\) \{([\s\S]*?)\n\}/.exec(BLOCO)[1];
  assert.ok(baixo.includes("#auth .auth-gravura img { aspect-ratio: 7 / 2; }"));
  assert.ok(baixo.includes("#auth .frontispicio .vinheta { display: none; }"));
  assert.ok(!baixo.includes("#auth-form"), "no celular baixo o formulário não encolhe");
});

test("R08: a fileira de raças tem o mesmo respiro dos dois lados", () => {
  const regra = /\[data-picker-for="traco"\]\) \.catalog-options \{\s*grid-auto-columns: calc\(\(100% - var\(--espaco-grupo\)\) \/ 2\);\s*margin-right: 0; padding-inline: var\(--espaco-minimo\);/;
  assert.match(BLOCO, regra);
});

test("R09: o secundário do rodapé da criação não tem moldura dupla", () => {
  const regra = /#ficha \.colofao > :is\(#criar-rapido, #confirmar-ficha, #etapa-voltar\)\.botao-secundario \{([^}]*)\}/.exec(BLOCO)[1];
  assert.ok(!regra.includes("inset"), "ainda tem a linha de dentro");
});

test("R16: Vida e XP usam o mesmo desenho de barra; só a cor muda", () => {
  const linha = /#lobby \.card-personagem \.ficha-info :is\(\.ficha-vida, \.ficha-xp\) \{([^}]*)\}/.exec(BLOCO)[1];
  assert.ok(linha.includes("grid-template-columns: minmax(0, 1fr)") && linha.includes("font-size: var(--fs-sm)"));
  const barra = /#lobby \.card-personagem \.ficha-info :is\(\.ficha-vida, \.ficha-xp\) > \.barra-vida \{([^}]*)\}/.exec(BLOCO)[1];
  assert.ok(barra.includes("height: 0.5rem") && barra.includes("display: block"));
  assert.ok(!/barra-xp[^{]*\{[^}]*height/.test(BLOCO), "a barra de XP não ganha altura própria");
});

test("433: resposta antiga de vagas não esconde a criação do primeiro herói", async () => {
  const botao = { hidden: true }, assento = { hidden: false };
  let resolver;
  const ctx = vm.createContext({
    fichasAtuais: [{ id: "anterior" }],
    document: { querySelector: (id) => id === "#abrir-ficha" ? botao : assento },
    api: () => new Promise((resolve) => { resolver = resolve; }),
  });
  vm.runInContext(trecho("assentoDoPro") + "\nasync " + trecho("atualizarAssentoNovo"), ctx);
  const antigo = ctx.atualizarAssentoNovo();
  ctx.fichasAtuais = [];
  await ctx.atualizarAssentoNovo();
  resolver({ podeCriar: false, assinante: false, assinatura: 3 });
  await antigo;
  assert.equal(botao.hidden, false);
  assert.equal(assento.hidden, true);
  assert.match(HTML, /data-vazio-acao="herois">Criar meu primeiro herói grátis/);
});
