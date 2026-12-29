// Física da mesa: simula o lance inteiro antes de mostrar, grava a trajetória e
// calcula a simetria visual de cada dado para que a face de cima seja a do servidor.
// A física só decide o movimento. Ela nunca decide o número.

import * as CANNON from "../vendor/cannon-es-0.20.0.js";
import { modelo, elementoDeCima, simetria, indiceDoValor, quatMul, valorDeCima } from "./geometria.js";

export const PASSO = 1 / 60;

// Tamanho visual de cada tipo (raio do circuncírculo).
export const RAIO = { d4: 1.25, d6: 1.05, d8: 1.1, d10: 1.1, d12: 1.15, d20: 1.2 };

// Gerador pequeno e determinístico (mulberry32). Só para o lance visual.
export function sorteador(semente) {
  let a = semente >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const FORMAS = new Map();
function forma(tipo) {
  if (FORMAS.has(tipo)) return FORMAS.get(tipo);
  const m = modelo(tipo);
  const r = RAIO[tipo];
  const shape = new CANNON.ConvexPolyhedron({
    vertices: m.verts.map((v) => new CANNON.Vec3(v[0] * r, v[1] * r, v[2] * r)),
    faces: m.faces.map((f) => f.ids),
  });
  FORMAS.set(tipo, shape);
  return shape;
}

// Mesa: chão em y = 0 e quatro paredes. Medidas em unidades de mundo.
// aspecto (largura/altura da tela da mesa) < 1, celular em pé no palco (cartão 295): a bandeja deitada cabia pela largura
// e o dado ficava pequeno num vazio. Fica estreita (o dado ~1/3 da largura) e comprida na proporção da tela (sem vazio).
export function limitesDaMesa(qtd, aspecto = 0) {
  const largura = Math.min(8, 4.2 + qtd * 0.45);
  if (!(aspecto > 0 && aspecto < 1)) return { x: largura, z: largura * 0.62 };
  const x = Math.max(2, largura - 2.6); // 1 dado: ~2 de meia largura para um d20 de 2,4: ele cabe e aparece grande
  // As mesmas folgas do enquadramento (render3d._ajustar): +1,2 nos lados, +1,6 no fundo e na frente.
  return { x, z: Math.max(x * 0.62, (x + 1.2) / aspecto - 1.6) };
}

function montarMundo(limites) {
  const world = new CANNON.World({ gravity: new CANNON.Vec3(0, -60, 0) });
  world.allowSleep = true;
  world.broadphase = new CANNON.NaiveBroadphase();
  world.solver.iterations = 12;
  const matDado = new CANNON.Material("dado");
  const matMesa = new CANNON.Material("mesa");
  world.addContactMaterial(new CANNON.ContactMaterial(matDado, matMesa, { friction: 0.28, restitution: 0.32 }));
  world.addContactMaterial(new CANNON.ContactMaterial(matDado, matDado, { friction: 0.2, restitution: 0.35 }));
  const plano = (pos, eixo, angulo) => {
    const b = new CANNON.Body({ mass: 0, material: matMesa, shape: new CANNON.Plane() });
    b.position.set(...pos);
    b.quaternion.setFromAxisAngle(new CANNON.Vec3(...eixo), angulo);
    world.addBody(b);
  };
  plano([0, 0, 0], [1, 0, 0], -Math.PI / 2); // chão, normal +Y
  plano([-limites.x, 0, 0], [0, 1, 0], Math.PI / 2); // parede esquerda, normal +X
  plano([limites.x, 0, 0], [0, 1, 0], -Math.PI / 2); // direita, normal -X
  plano([0, 0, -limites.z], [0, 1, 0], 0); // fundo, normal +Z
  plano([0, 0, limites.z], [0, 1, 0], Math.PI); // frente, normal -Z
  return { world, matDado };
}

function lancarUmaVez(dados, semente, opcoes) {
  const rnd = sorteador(semente);
  const limites = limitesDaMesa(dados.length, opcoes.aspecto);
  const { world, matDado } = montarMundo(limites);
  const forca = opcoes.forca ?? 1;
  const corpos = dados.map((d, i) => {
    const body = new CANNON.Body({
      mass: 1,
      material: matDado,
      shape: forma(d.tipo),
      linearDamping: 0.12,
      angularDamping: 0.14,
      allowSleep: true,
      sleepSpeedLimit: 0.35,
      sleepTimeLimit: 0.12,
    });
    const fileira = Math.floor(i / 4), coluna = i % 4;
    if (limites.z > limites.x) {
      // Bandeja em pé (cartão 295): o lance corre de cima para baixo da tela (de -z para +z), a fileira centrada na largura.
      const colunas = Math.min(4, dados.length);
      body.position.set((coluna - (colunas - 1) / 2) * 1.4 + (rnd() - 0.5) * 0.4, 2.3 + rnd() * 0.7, -limites.z + 1.6 + fileira * 1.4);
      body.quaternion.setFromEuler(rnd() * 6.283, rnd() * 6.283, rnd() * 6.283);
      body.velocity.set((rnd() - 0.5) * 8 * forca, -2 - rnd() * 3, (12 + rnd() * 6) * forca);
    } else {
      // Começa baixo e um pouco à frente: o dado entra inteiro no palco, sem cortar no topo da câmera.
      body.position.set(-limites.x + 1.6 + fileira * 1.4, 2.3 + rnd() * 0.7, -limites.z * 0.4 + coluna * 1.4 + rnd() * 0.4);
      body.quaternion.setFromEuler(rnd() * 6.283, rnd() * 6.283, rnd() * 6.283);
      body.velocity.set((12 + rnd() * 6) * forca, -2 - rnd() * 3, (rnd() - 0.5) * 8 * forca);
    }
    body.angularVelocity.set((rnd() - 0.5) * 30, (rnd() - 0.5) * 30, (rnd() - 0.5) * 30);
    world.addBody(body);
    return body;
  });
  const quadros = corpos.map(() => []);
  const maxPassos = opcoes.maxPassos ?? 480;
  let passos = 0;
  for (; passos < maxPassos; passos++) {
    world.step(PASSO);
    corpos.forEach((b, i) => {
      quadros[i].push(b.position.x, b.position.y, b.position.z, b.quaternion.x, b.quaternion.y, b.quaternion.z, b.quaternion.w);
    });
    if (passos > 20 && corpos.every((b) => b.sleepState === CANNON.Body.SLEEPING)) break;
  }
  const finais = corpos.map((b) => [b.quaternion.x, b.quaternion.y, b.quaternion.z, b.quaternion.w]);
  const parados = corpos.every((b) => b.sleepState === CANNON.Body.SLEEPING);
  return { quadros, finais, passos: passos + 1, parados, limites };
}

// Simula o lance de vários dados até todos pararem num ângulo limpo.
// dados: [{ tipo: "d20", face: 17 }, ...]  (face = valor físico; ver expandirPedido)
export function simularLance(dados, opcoes = {}) {
  if (!dados.length) throw new Error("nenhum dado para lançar");
  let semente = opcoes.semente ?? Math.floor(Math.random() * 2 ** 31);
  const tentativas = opcoes.tentativas ?? 6;
  let resultado = null;
  for (let t = 0; t < tentativas; t++) {
    resultado = lancarUmaVez(dados, semente + t * 7919, opcoes);
    const limpos = dados.every((d, i) => elementoDeCima(modelo(d.tipo), resultado.finais[i]).alinhamento > 0.9);
    // d4 parado num vértice para cima tem alinhamento ~1; faces deitadas também.
    resultado.tentativas = t + 1;
    if (resultado.parados && limpos) break;
  }
  resultado.simetrias = dados.map((d, i) => {
    const m = modelo(d.tipo);
    const caiu = elementoDeCima(m, resultado.finais[i]).indice;
    return simetria(m, indiceDoValor(m, d.face), caiu);
  });
  // Conferência: com a simetria aplicada, a face visível de cima precisa ser a pedida.
  resultado.visiveis = dados.map((d, i) => valorDeCima(modelo(d.tipo), quatMul(resultado.finais[i], resultado.simetrias[i])));
  resultado.confere = dados.every((d, i) => resultado.visiveis[i] === d.face);
  return resultado;
}
