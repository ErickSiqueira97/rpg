// Cartão 350 (achado do Erick, 30/12): "dois botões Copiar link". O "Copiar link" do jogo é um só, o do link da
// sala (static/grupo.js, #saguao-copiar-link). O cartão de convite do lobby (static/retorno.js) copia OUTRA coisa,
// o link de convite de amigo, e por isso diz "Copiar convite". Roda o retorno.js real com DOM e API de mentira.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const fonte = readFileSync(new URL("../../static/retorno.js", import.meta.url), "utf8");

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

async function montar({ disponivel }) {
  const copiados = [];
  const ctx = {
    document: { createElement: no, body: no("body") },
    location: { origin: "https://rpg.exemplo" },
    navigator: { clipboard: { writeText: async (t) => { copiados.push(t); } } },
    say() {}, URL,
  };
  ctx.window = ctx;
  vm.runInNewContext(fonte, ctx);
  const caixa = no("section");
  const api = async (caminho) => caminho === "/api/retorno"
    ? { disponivel, diaDaSequencia: 1, cosmeticoNoDia: 7 }
    : { link: "/?convite=abc123", recompensa: "Conjunto do Companheiro", concluidos: 0 };
  await ctx.rpgRetorno.montar(caixa, { api, personagemId: () => "h1" });
  return { caixa, copiados };
}

test("o cartão de convite não tem um segundo 'Copiar link': diz 'Copiar convite'", async () => {
  for (const disponivel of [true, false]) {
    const { caixa } = await montar({ disponivel });
    const rotulos = todos(caixa).filter((el) => el.tag === "button").map((el) => el.textContent);
    assert.ok(!rotulos.includes("Copiar link"), `retorno com 'Copiar link' (${rotulos.join(", ")})`);
    assert.ok(rotulos.includes("Copiar convite"), `sem 'Copiar convite' (${rotulos.join(", ")})`);
  }
});

test("'Copiar convite' copia o link de convite de amigo, não o da sala", async () => {
  const { caixa, copiados } = await montar({ disponivel: false });
  const botao = todos(caixa).find((el) => el.tag === "button" && el.textContent === "Copiar convite");
  await botao.ouvintes.click();
  assert.deepEqual(copiados, ["https://rpg.exemplo/?convite=abc123"]);
  assert.equal(botao.textContent, "Copiado");
});

test("o texto 'Copiar link' só existe no botão da sala", () => {
  const html = readFileSync(new URL("../../static/index.html", import.meta.url), "utf8");
  const grupo = readFileSync(new URL("../../static/grupo.js", import.meta.url), "utf8");
  assert.ok(!/no\("button"[^)]*"Copiar link"/.test(fonte));
  assert.equal(html.match(/>Copiar link</g)?.length, 1);
  assert.match(html, /id="saguao-copiar-link"[^>]*>.*<span>Copiar link<\/span><\/button>/);
  assert.ok(grupo.includes('cheia ? "Sala cheia" : "Copiar link"'));
});

test("a sala e o lobby são telas irmãs: um esconde o outro", () => {
  const html = readFileSync(new URL("../../static/index.html", import.meta.url), "utf8");
  const app = readFileSync(new URL("../../static/app.js", import.meta.url), "utf8");
  const grupo = readFileSync(new URL("../../static/grupo.js", import.meta.url), "utf8");
  const lobby = html.slice(html.indexOf('<section id="lobby"'), html.indexOf("</section>\n", html.indexOf('id="tela-rankings"')));
  const mesa = html.slice(html.indexOf('<section id="grupo-mesa"'));
  assert.ok(lobby.includes('id="retorno-diario"') && !lobby.includes('id="saguao-copiar-link"'));
  assert.ok(mesa.includes('id="saguao-copiar-link"') && !mesa.includes('id="retorno-diario"'));
  const mostrarLobby = /^function mostrarLobby\(\) \{[\s\S]*?^\}$/m.exec(app)[0];
  assert.ok(mostrarLobby.includes('document.querySelector("#grupo-mesa").hidden = true;'));
  const abrir = /async function abrir\(id\) \{[\s\S]*?\$\("#grupo-mesa"\)\.hidden = false;/.exec(grupo)[0];
  assert.ok(abrir.includes('$("#lobby").hidden = true;'));
});
