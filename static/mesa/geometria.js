// Geometria dos dados da mesa: vértices, faces, valores e simetrias.
// Sem dependências: roda no navegador e no Node (testes).
//
// Ideia central: a física decide qual face fica para cima; o valor vem do servidor.
// Para a face de cima mostrar o valor certo, o modelo visual é girado por uma
// SIMETRIA do próprio poliedro. A forma de colisão é idêntica, então a física não muda,
// e a face com o valor pedido passa a ocupar a posição da face que caiu para cima.

export const TIPOS = ["d4", "d6", "d8", "d10", "d12", "d20"];
export const LADOS = { d4: 4, d6: 6, d8: 8, d10: 10, d12: 12, d20: 20 };

const PHI = (1 + Math.sqrt(5)) / 2;
const EPS = 1e-6;

// ------------------------------------------------------------------ vetores
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const norm = (a) => Math.hypot(a[0], a[1], a[2]);
export const unit = (a) => mul(a, 1 / (norm(a) || 1));

// ------------------------------------------------------------- quatérnios
// Formato [x, y, z, w], igual ao three.js e ao cannon-es.
export function quatMul(a, b) {
  const [ax, ay, az, aw] = a;
  const [bx, by, bz, bw] = b;
  return [
    aw * bx + ax * bw + ay * bz - az * by,
    aw * by - ax * bz + ay * bw + az * bx,
    aw * bz + ax * by - ay * bx + az * bw,
    aw * bw - ax * bx - ay * by - az * bz,
  ];
}

export function quatRotate(q, v) {
  const [x, y, z, w] = q;
  const u = [x, y, z];
  const t = mul(cross(u, v), 2);
  return add(add(v, mul(t, w)), cross(u, t));
}

// Matriz 3x3 em colunas [c0, c1, c2] → quatérnio.
export function quatFromColumns(c0, c1, c2) {
  const m00 = c0[0], m10 = c0[1], m20 = c0[2];
  const m01 = c1[0], m11 = c1[1], m21 = c1[2];
  const m02 = c2[0], m12 = c2[1], m22 = c2[2];
  const tr = m00 + m11 + m22;
  let q;
  if (tr > 0) {
    const s = Math.sqrt(tr + 1) * 2;
    q = [(m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25 * s];
  } else if (m00 > m11 && m00 > m22) {
    const s = Math.sqrt(1 + m00 - m11 - m22) * 2;
    q = [0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s];
  } else if (m11 > m22) {
    const s = Math.sqrt(1 + m11 - m00 - m22) * 2;
    q = [(m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s];
  } else {
    const s = Math.sqrt(1 + m22 - m00 - m11) * 2;
    q = [(m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s];
  }
  const n = Math.hypot(...q);
  return q.map((c) => c / n);
}

// ------------------------------------------------------------ poliedros
function verticesDe(tipo) {
  switch (tipo) {
    case "d4":
      return [[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]];
    case "d6": {
      const v = [];
      for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) v.push([x, y, z]);
      return v;
    }
    case "d8":
      return [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
    case "d10": {
      // Trapezoedro pentagonal, eixo Y. Os quatro pontos de cada pipa são coplanares
      // quando H = d (1 + cos 36°) / (1 - cos 36°).
      const c36 = Math.cos(Math.PI / 5);
      const d = 0.1;
      const h = (d * (1 + c36)) / (1 - c36);
      const v = [[0, h, 0], [0, -h, 0]];
      for (let k = 0; k < 5; k++) {
        const a = (k * 2 * Math.PI) / 5;
        const b = a + Math.PI / 5;
        v.push([Math.cos(a), d, Math.sin(a)]);
        v.push([Math.cos(b), -d, Math.sin(b)]);
      }
      return v;
    }
    case "d12": {
      const v = [];
      for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) v.push([x, y, z]);
      const a = 1 / PHI;
      for (const s of [-1, 1]) for (const t of [-1, 1]) {
        v.push([0, s * a, t * PHI]);
        v.push([s * a, t * PHI, 0]);
        v.push([s * PHI, 0, t * a]);
      }
      return v;
    }
    case "d20": {
      const v = [];
      for (const s of [-1, 1]) for (const t of [-1, 1]) {
        v.push([0, s, t * PHI]);
        v.push([s, t * PHI, 0]);
        v.push([s * PHI, 0, t]);
      }
      return v;
    }
    default:
      throw new Error("tipo de dado desconhecido: " + tipo);
  }
}

// Faces do casco convexo: cada plano que deixa todos os vértices de um lado só.
function facesDoCasco(verts) {
  const planos = [];
  const n = verts.length;
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) for (let k = j + 1; k < n; k++) {
    let normal = cross(sub(verts[j], verts[i]), sub(verts[k], verts[i]));
    if (norm(normal) < EPS) continue;
    normal = unit(normal);
    let off = dot(normal, verts[i]);
    let acima = 0, abaixo = 0;
    for (const v of verts) {
      const s = dot(normal, v) - off;
      if (s > 1e-5) acima++;
      else if (s < -1e-5) abaixo++;
    }
    if (acima && abaixo) continue;
    if (acima) { normal = mul(normal, -1); off = -off; }
    if (planos.some((p) => dot(p.normal, normal) > 1 - 1e-6)) continue;
    const ids = verts.map((v, idx) => [v, idx]).filter(([v]) => Math.abs(dot(normal, v) - off) < 1e-5).map(([, idx]) => idx);
    planos.push({ normal, ids });
  }
  // Ordena os vértices de cada face no sentido anti-horário visto de fora (regra da mão direita).
  return planos.map(({ normal, ids }) => {
    const centro = mul(ids.reduce((acc, i) => add(acc, verts[i]), [0, 0, 0]), 1 / ids.length);
    const u = unit(sub(verts[ids[0]], centro));
    const w = cross(normal, u);
    const ordem = [...ids].sort((a, b) => {
      const pa = sub(verts[a], centro), pb = sub(verts[b], centro);
      return Math.atan2(dot(w, pa), dot(u, pa)) - Math.atan2(dot(w, pb), dot(u, pb));
    });
    return { normal, ids: ordem, centro };
  });
}

// Ordem estável das faces (independe da ordem em que o casco as encontrou).
function chave(v) {
  return v.map((c) => Math.round(c * 1000));
}
function compara(a, b) {
  const ka = chave(a), kb = chave(b);
  for (let i = 0; i < 3; i++) if (ka[i] !== kb[i]) return kb[i] - ka[i];
  return 0;
}

const CACHE = new Map();

// Modelo de um tipo: vértices normalizados (raio do circuncírculo = 1), faces com
// normal, centro, valor e um vetor de referência para montar a simetria.
export function modelo(tipo) {
  if (CACHE.has(tipo)) return CACHE.get(tipo);
  const bruto = verticesDe(tipo);
  const r = Math.max(...bruto.map(norm));
  const verts = bruto.map((v) => mul(v, 1 / r));
  const faces = facesDoCasco(verts).sort((a, b) => compara(a.normal, b.normal));
  const lados = LADOS[tipo];
  if (tipo !== "d4" && faces.length !== lados) throw new Error(`${tipo}: ${faces.length} faces`);

  if (tipo === "d4") {
    // No d4 o valor fica no vértice de cima; cada face mostra os números dos seus três vértices.
    const valores = verts.map((_, i) => i + 1);
    const m = { tipo, lados, verts, faces, elementos: "vertices", valores };
    CACHE.set(tipo, m);
    return m;
  }

  // Faces opostas somam lados + 1 (ou 9 no d10, que vai de 0 a 9).
  const usadas = new Set();
  const pares = [];
  faces.forEach((f, i) => {
    if (usadas.has(i)) return;
    const j = faces.findIndex((g, jj) => !usadas.has(jj) && jj !== i && dot(g.normal, f.normal) < -1 + 1e-6);
    if (j < 0) throw new Error(`${tipo}: face sem oposta`);
    usadas.add(i); usadas.add(j);
    pares.push([i, j]);
  });
  const valores = new Array(faces.length);
  const base = tipo === "d10" ? 0 : 1;
  const topo = tipo === "d10" ? 9 : lados;
  pares.forEach(([i, j], k) => {
    valores[i] = base + k;
    valores[j] = topo - k;
  });
  const m = { tipo, lados, verts, faces, elementos: "faces", valores };
  CACHE.set(tipo, m);
  return m;
}

// Direção (no corpo do dado) e vetor de referência de cada elemento que pode ficar "para cima".
function referencial(m, indice) {
  if (m.elementos === "vertices") {
    const n = unit(m.verts[indice]);
    const viz = m.verts[(indice + 1) % m.verts.length];
    const e = unit(sub(viz, mul(n, dot(viz, n))));
    return [n, e, cross(n, e)];
  }
  const f = m.faces[indice];
  // Vértice de referência: no d10 é o polo da pipa (|y| máximo); nas faces regulares, qualquer um.
  let ref = f.ids[0];
  if (m.tipo === "d10") ref = f.ids.reduce((best, i) => (Math.abs(m.verts[i][1]) > Math.abs(m.verts[best][1]) ? i : best), f.ids[0]);
  const e = unit(sub(m.verts[ref], f.centro));
  return [f.normal, e, cross(f.normal, e)];
}

export function direcoes(m) {
  return m.elementos === "vertices" ? m.verts.map(unit) : m.faces.map((f) => f.normal);
}

// Índice do elemento (face ou vértice) mais alinhado com "para cima" (+Y) dada a orientação q.
export function elementoDeCima(m, q) {
  let melhor = -1, alinhamento = -Infinity;
  direcoes(m).forEach((d, i) => {
    const y = quatRotate(q, d)[1];
    if (y > alinhamento) { alinhamento = y; melhor = i; }
  });
  return { indice: melhor, alinhamento };
}

export function valorDeCima(m, q) {
  return m.valores[elementoDeCima(m, q).indice];
}

// Quatérnio S (no corpo) que leva o elemento com valor `alvo` à posição do elemento `caiu`.
export function simetria(m, indiceAlvo, indiceCaiu) {
  const [a0, a1, a2] = referencial(m, indiceAlvo);
  const [b0, b1, b2] = referencial(m, indiceCaiu);
  // S = B · Aᵀ
  const col = (k) => [
    b0[0] * a0[k] + b1[0] * a1[k] + b2[0] * a2[k],
    b0[1] * a0[k] + b1[1] * a1[k] + b2[1] * a2[k],
    b0[2] * a0[k] + b1[2] * a1[k] + b2[2] * a2[k],
  ];
  return quatFromColumns(col(0), col(1), col(2));
}

export function indiceDoValor(m, valorFace) {
  const i = m.valores.indexOf(valorFace);
  if (i < 0) throw new Error(`${m.tipo}: valor ${valorFace} não existe`);
  return i;
}

// Converte um pedido do jogo em dados físicos. O d100 vira dois d10 (dezenas + unidades),
// com 00 + 0 = 100. O d10 sozinho mostra 0 para o 10.
export function expandirPedido(pedido) {
  const tipo = String(pedido.tipo || "").toLowerCase();
  const valor = Number(pedido.valor);
  if (tipo === "d100") {
    if (!Number.isInteger(valor) || valor < 1 || valor > 100) throw new Error("d100 fora de 1–100: " + pedido.valor);
    const dezenas = Math.floor(valor / 10) % 10;
    const unidades = valor % 10;
    return [
      { tipo: "d10", face: dezenas, papel: "dezenas", rotuloFace: (d) => (d === 0 ? "00" : d + "0") },
      { tipo: "d10", face: unidades, papel: "unidades" },
    ];
  }
  const lados = LADOS[tipo];
  if (!lados) throw new Error("tipo de dado desconhecido: " + pedido.tipo);
  if (!Number.isInteger(valor) || valor < 1 || valor > lados) throw new Error(`${tipo} fora de 1–${lados}: ${pedido.valor}`);
  return [{ tipo, face: tipo === "d10" ? valor % 10 : valor, papel: "simples" }];
}

// Valor de jogo lido a partir dos valores de face (inverso de expandirPedido).
export function valorDeJogo(tipoPedido, faces) {
  if (tipoPedido === "d100") {
    const v = faces[0] * 10 + faces[1];
    return v === 0 ? 100 : v;
  }
  if (tipoPedido === "d10") return faces[0] === 0 ? 10 : faces[0];
  return faces[0];
}
