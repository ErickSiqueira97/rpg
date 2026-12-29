// Testes da mesa de dados (Node): `node --test tests/js`
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  TIPOS, LADOS, modelo, simetria, quatRotate, quatMul, direcoes, dot, norm,
  expandirPedido, valorDeJogo, valorDeCima,
} from "../../static/mesa/geometria.js";
import { simularLance, limitesDaMesa } from "../../static/mesa/fisica.js";

const N = Number(process.env.MESA_ROLAGENS || 1000);

test("cada tipo tem as faces e os valores certos", () => {
  for (const tipo of TIPOS) {
    const m = modelo(tipo);
    const esperado = tipo === "d10" ? [0, 1, 2, 3, 4, 5, 6, 7, 8, 9] : Array.from({ length: LADOS[tipo] }, (_, i) => i + 1);
    assert.deepEqual([...m.valores].sort((a, b) => a - b), esperado, tipo);
    if (tipo === "d4") {
      assert.equal(m.faces.length, 4);
      continue;
    }
    // Faces opostas somam lados + 1 (d10: 9).
    const soma = tipo === "d10" ? 9 : LADOS[tipo] + 1;
    m.faces.forEach((f, i) => {
      const j = m.faces.findIndex((g) => dot(g.normal, f.normal) < -0.999999);
      assert.equal(m.valores[i] + m.valores[j], soma, `${tipo} faces ${i}/${j}`);
    });
  }
});

test("toda correção visual é uma simetria real do dado (a forma não muda)", () => {
  for (const tipo of TIPOS) {
    const m = modelo(tipo);
    const dirs = direcoes(m);
    for (let a = 0; a < dirs.length; a++) for (let c = 0; c < dirs.length; c++) {
      const s = simetria(m, a, c);
      assert.ok(Math.abs(Math.hypot(...s) - 1) < 1e-9);
      // Leva o elemento pedido exatamente para o lugar do que caiu.
      assert.ok(dot(quatRotate(s, dirs[a]), dirs[c]) > 1 - 1e-9, `${tipo} ${a}->${c}`);
      // Cada vértice vai parar em outro vértice: o sólido coincide com ele mesmo.
      for (const v of m.verts) {
        const w = quatRotate(s, v);
        assert.ok(m.verts.some((u) => norm([u[0] - w[0], u[1] - w[1], u[2] - w[2]]) < 1e-9), `${tipo} ${a}->${c} vértice fora`);
      }
    }
  }
});

function faceDoIndice(tipo, i) {
  return tipo === "d10" ? i % 10 : 1 + (i % LADOS[tipo]);
}

for (const tipo of TIPOS) {
  test(`${N} rolagens forçadas de ${tipo} terminam no valor pedido`, () => {
    let erros = 0, foraDaMesa = 0, semParar = 0;
    for (let i = 0; i < N; i++) {
      const face = faceDoIndice(tipo, i);
      const r = simularLance([{ tipo, face }], { semente: 1000 + i });
      if (!r.confere) erros++;
      if (!r.parados) semParar++;
      const q = r.quadros[0];
      const y = q[q.length - 6], x = q[q.length - 7], z = q[q.length - 5];
      if (y < 0 || Math.abs(x) > r.limites.x || Math.abs(z) > r.limites.z) foraDaMesa++;
    }
    assert.equal(erros, 0, "valor visível diferente do pedido");
    assert.equal(foraDaMesa, 0, "dado fora da mesa");
    assert.ok(semParar <= N * 0.01, `dados sem parar: ${semParar}`);
  });
}

test(`${N} rolagens forçadas de d100 (dois d10) terminam no valor pedido`, () => {
  for (let i = 0; i < N; i++) {
    const valor = 1 + (i % 100);
    const dados = expandirPedido({ tipo: "d100", valor });
    const r = simularLance(dados, { semente: 5000 + i });
    assert.ok(r.confere, `d100=${valor}`);
    assert.equal(valorDeJogo("d100", r.visiveis), valor);
  }
});

test("vários dados de uma vez: cada um no seu valor", () => {
  const combos = [
    [["d6", 5], ["d6", 2]],
    [["d6", 1], ["d6", 6], ["d6", 3], ["d6", 4], ["d8", 7]],
    [["d20", 20], ["d20", 1]],
    [["d4", 4], ["d6", 6], ["d8", 8], ["d10", 0], ["d12", 12], ["d20", 20]],
    Array.from({ length: 10 }, (_, i) => ["d6", 1 + (i % 6)]),
  ];
  combos.forEach((combo, k) => {
    for (let s = 0; s < 40; s++) {
      const r = simularLance(combo.map(([tipo, face]) => ({ tipo, face })), { semente: 9000 + k * 100 + s });
      assert.deepEqual(r.visiveis, combo.map(([, f]) => f), `combo ${k} semente ${s}`);
    }
  });
});

// Cartão 295: celular em pé no palco, a bandeja fica estreita e comprida (o dado grande, sem vazio em volta).
test("bandeja em pé (palco do celular): cada dado no seu valor, dentro da mesa e parado", () => {
  const combos = [[["d20", 20]], [["d20", 1], ["d20", 13]], [["d6", 5], ["d6", 2], ["d8", 7]],
    [["d4", 4], ["d6", 6], ["d8", 8], ["d10", 0], ["d12", 12], ["d20", 20]], Array.from({ length: 10 }, (_, i) => ["d6", 1 + (i % 6)])];
  for (const aspecto of [344 / 446, 396 / 698]) {
    combos.forEach((combo, k) => {
      const lim = limitesDaMesa(combo.length, aspecto);
      assert.ok(lim.z > lim.x, "em pé: a bandeja é mais comprida que larga");
      let semParar = 0;
      for (let s = 0; s < 40; s++) {
        const r = simularLance(combo.map(([tipo, face]) => ({ tipo, face })), { semente: 7000 + k * 100 + s, aspecto });
        assert.deepEqual(r.limites, lim);
        assert.deepEqual(r.visiveis, combo.map(([, f]) => f), `aspecto ${aspecto} combo ${k} semente ${s}`);
        if (!r.parados) semParar++;
        r.quadros.forEach((q) => {
          const x = q[q.length - 7], y = q[q.length - 6], z = q[q.length - 5];
          assert.ok(y >= 0 && Math.abs(x) <= lim.x && Math.abs(z) <= lim.z, `dado fora da mesa: combo ${k} semente ${s}`);
        });
      }
      assert.ok(semParar <= 1, `combo ${k}: ${semParar} sem parar`);
    });
  }
  // Tela deitada (desktop, cartão da narração): a bandeja de sempre.
  assert.deepEqual(limitesDaMesa(1, 1366 / 564), limitesDaMesa(1));
  assert.ok(limitesDaMesa(1, 396 / 698).x < limitesDaMesa(1).x, "em pé: mais estreita, o dado aparece maior");
});

test("d100: convenção 00 + 0 = 100 e ida e volta de 1 a 100", () => {
  for (let v = 1; v <= 100; v++) {
    const faces = expandirPedido({ tipo: "d100", valor: v }).map((d) => d.face);
    assert.equal(valorDeJogo("d100", faces), v);
  }
  assert.deepEqual(expandirPedido({ tipo: "d100", valor: 100 }).map((d) => d.face), [0, 0]);
  assert.deepEqual(expandirPedido({ tipo: "d100", valor: 7 }).map((d) => d.face), [0, 7]);
  assert.deepEqual(expandirPedido({ tipo: "d100", valor: 70 }).map((d) => d.face), [7, 0]);
  assert.equal(valorDeJogo("d10", expandirPedido({ tipo: "d10", valor: 10 }).map((d) => d.face)), 10);
});

test("pedido inválido é recusado em vez de virar outro número", () => {
  for (const p of [{ tipo: "d20", valor: 0 }, { tipo: "d20", valor: 21 }, { tipo: "d6", valor: 2.5 }, { tipo: "d7", valor: 1 }, { tipo: "d100", valor: 101 }, { tipo: "d4", valor: "3" + "x" }]) {
    assert.throws(() => expandirPedido(p), JSON.stringify(p));
  }
});

test("a mesma semente reproduz a mesma trajetória", () => {
  const a = simularLance([{ tipo: "d20", face: 13 }], { semente: 42 });
  const b = simularLance([{ tipo: "d20", face: 13 }], { semente: 42 });
  assert.deepEqual(a.quadros, b.quadros);
  assert.deepEqual(a.simetrias, b.simetrias);
  // Valores diferentes mudam só a simetria visual, nunca a trajetória.
  const c = simularLance([{ tipo: "d20", face: 2 }], { semente: 42 });
  assert.deepEqual(a.quadros, c.quadros);
  assert.equal(valorDeCima(modelo("d20"), quatMul(c.finais[0], c.simetrias[0])), 2);
});
