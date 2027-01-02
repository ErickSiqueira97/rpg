// Fase 1d+1e, Frente A: "Chegar à Ponte" aparecia desmarcado no meio da luta. Nenhum código apaga marco; a causa era
// a resposta do polling (pedida antes da sua ação) chegando depois da resposta da ação e desenhando o estado velho.
// static/grupo.js: o polling só desenha se nada foi desenhado enquanto ele viajava.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const fonte = readFileSync(new URL("../../static/grupo.js", import.meta.url), "utf8");

function corpo(inicio, fim) {
  const a = fonte.indexOf(inicio);
  assert.ok(a >= 0, "sem " + inicio);
  return fonte.slice(a, fonte.indexOf(fim, a));
}

test("cada desenho conta, e o polling descarta a resposta que ficou para trás", () => {
  assert.match(corpo("function renderizar(d) {", "\n  }\n"), /^function renderizar\(d\) \{\n\s+desenhos \+= 1;/);
  // Cartão 447: o corpo do polling saiu do agendar para o consultar (que conta as falhas de desenho).
  const agendar = corpo("async function consultar() {", "\n  // Aba ou app");
  const antes = agendar.indexOf("const desenhadaAntes = desenhos;");
  const pedido = agendar.indexOf('await api("/api/grupos/" + pedida,');
  const guarda = agendar.indexOf("desenhos === desenhadaAntes) {");
  const aplica = agendar.indexOf("aplicar(d);");
  assert.ok(antes >= 0 && antes < pedido && pedido < guarda && guarda < aplica, "a guarda precisa vir entre o pedido e o desenho");
});

test("simulação: ação desenhada no meio do polling vence a resposta velha", async () => {
  // Mesma lógica, isolada: o estado só avança.
  let desenhos = 0;
  let mostrado = null;
  const renderizar = (d) => { desenhos += 1; mostrado = d; };
  let soltarPolling;
  const polling = (async () => {
    const desenhadaAntes = desenhos;
    const d = await new Promise((r) => { soltarPolling = r; });
    if (desenhos !== desenhadaAntes) return "descartada";
    renderizar(d);
    return "desenhada";
  })();
  renderizar({ marcos: { pontePerto: true } });  // a resposta da ação chega primeiro
  soltarPolling({ marcos: { pontePerto: false } });  // a consulta velha chega depois
  assert.equal(await polling, "descartada");
  assert.deepEqual(mostrado, { marcos: { pontePerto: true } });
});

test("Jogaram com você: a conta do parceiro em destaque e o herói rotulado (herói de nome igual ao seu)", () => {
  const fim = corpo("function fimAmigos(d) {", "\n  function post(");
  assert.match(fim, /!j\.voce/);
  assert.match(fim, /textContent: j\.usuario/);
  assert.match(fim, /"herói: " \+ j\.nome/);
});

test("397/405: a consulta libera a rodada nova e o POST atrasado não reverte cena e PV", () => {
  const aplicar = corpo("function aplicar(d) {", "async function recarregar");
  const telas = [];
  const atualizar = new Function("renderizar", `
    let mesaAtual = { id: "sinos", rodadaGeral: 3 };
    let envioPendente = { mesaId: "sinos", rodadaAntes: 3 }, enviandoAcao = true;
    const travarAcao = () => {};
    ${aplicar}
    return d => { aplicar(d); return enviandoAcao; };
  `)((d) => telas.push(d));
  const nova = { id: "sinos", rodadaGeral: 4, lugar: "Ponte", meuTopo: { vida: 6 } };
  assert.equal(atualizar(nova), false);
  atualizar({ id: "sinos", rodadaGeral: 3, lugar: "Cais", meuTopo: { vida: 10 } });
  assert.deepEqual(telas, [nova]);
});
