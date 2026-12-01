// Renderizador 3D da mesa (three.js). Só desenha a trajetória que fisica.js já simulou.
// Não renderiza nada quando está parado: o laço só roda durante a animação.

import * as THREE from "three";
import { modelo, dot, sub, cross, unit } from "./geometria.js";
import { RAIO, limitesDaMesa, PASSO } from "./fisica.js";

const CELULA = 128;

export function suportaWebGL() {
  try {
    const c = document.createElement("canvas");
    return !!(window.WebGLRenderingContext && (c.getContext("webgl2") || c.getContext("webgl")));
  } catch {
    return false;
  }
}

// Base 2D de cada face no atlas: e aponta para o vértice de referência, r = e × n.
function baseDaFace(m, f) {
  let ref = f.ids[0];
  if (m.tipo === "d10") ref = f.ids.reduce((b, i) => (Math.abs(m.verts[i][1]) > Math.abs(m.verts[b][1]) ? i : b), f.ids[0]);
  const e = unit(sub(m.verts[ref], f.centro));
  return { e, r: cross(e, f.normal) };
}

function layout(m) {
  const n = m.faces.length;
  const cols = Math.ceil(Math.sqrt(n));
  const rows = Math.ceil(n / cols);
  return {
    cols, rows,
    faces: m.faces.map((f, i) => {
      const { e, r } = baseDaFace(m, f);
      const p2 = f.ids.map((id) => {
        const d = sub(m.verts[id], f.centro);
        return [dot(d, r), dot(d, e)];
      });
      const raio = Math.max(...p2.map(([x, y]) => Math.hypot(x, y)));
      const s = 0.47 / raio;
      const col = i % cols, row = Math.floor(i / cols);
      // Pixels no canvas (y para baixo) e uv (v para cima, flipY do three).
      const px = p2.map(([x, y]) => [(col + 0.5 + s * x) * CELULA, (row + 0.5 - s * y) * CELULA]);
      return { e, r, s, col, row, px, ids: f.ids };
    }),
  };
}

function rotuloFace(tipo, papel, valor) {
  if (tipo === "d10") {
    if (papel === "dezenas") return valor === 0 ? "00" : valor + "0";
    if (papel === "unidades") return String(valor);
    return valor === 0 ? "10" : String(valor);
  }
  return String(valor);
}

function desenharAtlas(m, lay, ap, papel) {
  const canvas = document.createElement("canvas");
  canvas.width = lay.cols * CELULA;
  canvas.height = lay.rows * CELULA;
  const g = canvas.getContext("2d");
  g.fillStyle = ap.face;
  g.fillRect(0, 0, canvas.width, canvas.height);
  const sublinhar = m.lados >= 8;
  lay.faces.forEach((f, i) => {
    // Borda interna clara dá a sensação de chanfro sem custo de geometria.
    g.beginPath();
    f.px.forEach(([x, y], k) => (k ? g.lineTo(x, y) : g.moveTo(x, y)));
    g.closePath();
    const cx = (f.col + 0.5) * CELULA, cy = (f.row + 0.5) * CELULA;
    const grad = g.createRadialGradient(cx, cy, 2, cx, cy, CELULA * 0.55);
    grad.addColorStop(0, ap.face);
    grad.addColorStop(1, ap.faceBorda);
    g.fillStyle = grad;
    g.fill();
    g.lineWidth = 3;
    g.strokeStyle = ap.faceBorda;
    g.stroke();

    const escrever = (texto, x, y, ang, tam) => {
      g.save();
      g.translate(x, y);
      g.rotate(ang);
      g.font = `700 ${tam}px Georgia, "Times New Roman", serif`;
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.lineWidth = Math.max(2, tam / 9);
      g.strokeStyle = ap.contorno;
      g.strokeText(texto, 0, 0);
      g.fillStyle = ap.numero;
      g.fillText(texto, 0, 0);
      if (sublinhar && (texto === "6" || texto === "9")) g.fillRect(-tam * 0.22, tam * 0.42, tam * 0.44, tam * 0.07);
      g.restore();
    };

    if (m.elementos === "vertices") {
      // d4: o número de cada vértice perto dele, com o topo do texto apontando para o vértice.
      f.ids.forEach((id, k) => {
        const [vx, vy] = f.px[k];
        const x = cx + (vx - cx) * 0.58, y = cy + (vy - cy) * 0.58;
        escrever(String(m.valores[id]), x, y, Math.atan2(vx - cx, -(vy - cy)), CELULA * 0.2);
      });
      return;
    }
    const texto = rotuloFace(m.tipo, papel, m.valores[i]);
    const tam = { d6: 0.42, d8: 0.3, d10: 0.26, d12: 0.3, d20: 0.24 }[m.tipo] * CELULA * (texto.length > 1 ? 0.92 : 1);
    // No d10 o centro geométrico da pipa fica perto do polo; o número desce um pouco.
    const desloc = m.tipo === "d10" ? CELULA * 0.06 : m.tipo === "d8" || m.tipo === "d20" ? CELULA * 0.04 : 0;
    escrever(texto, cx, cy + desloc, 0, tam);
  });
  return canvas;
}

function geometria(m, lay) {
  const r = RAIO[m.tipo];
  const pos = [], nor = [], uv = [];
  const W = lay.cols * CELULA, H = lay.rows * CELULA;
  lay.faces.forEach((f, i) => {
    const face = m.faces[i];
    for (let k = 1; k < f.ids.length - 1; k++) {
      for (const j of [0, k, k + 1]) {
        const v = m.verts[f.ids[j]];
        pos.push(v[0] * r, v[1] * r, v[2] * r);
        nor.push(...face.normal);
        uv.push(f.px[j][0] / W, 1 - f.px[j][1] / H);
      }
    }
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  return geo;
}

export { layout, desenharAtlas, geometria, CELULA };
