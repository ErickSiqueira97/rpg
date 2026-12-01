// Dados 3D quadro a quadro para o Remotion, com a mesma geometria, física e faces do jogo.
// "lance": simula o lance (semente fixa) e mostra o quadro certo da trajetória.
// "girar": um dado girando parado no centro (vitrine de cosméticos).
import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { continueRender, delayRender, random, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";
// @ts-ignore módulos JS do jogo
import { modelo } from "./geometria.js";
// @ts-ignore
import { simularLance, PASSO } from "./fisica.js";
// @ts-ignore
import { layout, desenharAtlas, geometria } from "./faces.js";
// @ts-ignore
import { APARENCIAS } from "./temas.js";

export type Dado = { tipo: string; face: number; papel?: string; destaque?: boolean };

type Props = {
  dados: Dado[];
  semente?: number;
  inicio?: number; // quadro em que o lance começa
  velocidade?: number; // 1 = tempo real da física
  aparencia?: string;
  modo?: "lance" | "girar";
  largura: number;
  altura: number;
  camera?: { altura: number; recuo: number; fov: number; alvo?: [number, number, number] };
  sombra?: boolean;
  brilhoFinal?: boolean;
  seguir?: boolean; // câmera mira onde os dados param (a trajetória já é conhecida)
  feltro?: boolean; // mesa de feltro com o anel rúnico do jogo (senão, só a sombra)
};

function criarMalha(d: Dado, aparencia: string) {
  const m = modelo(d.tipo);
  const lay = layout(m);
  const ap = APARENCIAS[aparencia] || APARENCIAS.padrao;
  const tex = new THREE.CanvasTexture(desenharAtlas(m, lay, ap, d.papel || "simples"));
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  const mat = new THREE.MeshStandardMaterial({
    map: tex,
    roughness: ap.rugosidade,
    metalness: ap.metal,
    transparent: ap.opacidade < 1,
    opacity: ap.opacidade,
    emissive: new THREE.Color(ap.emissivo || "#000000"),
    flatShading: true,
  });
  const mesh = new THREE.Mesh(geometria(m, lay), mat);
  mesh.castShadow = true;
  return { mesh, mat, brilho: ap.brilho as string };
}

export const Dados3D: React.FC<Props> = ({
  dados, semente = 7, inicio = 0, velocidade = 1, aparencia = "padrao", modo = "lance",
  largura, altura, camera = { altura: 15, recuo: 7.5, fov: 34 }, sombra = true, brilhoFinal = true, seguir = true, feltro = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const canvas = useRef<HTMLCanvasElement>(null);
  const [handle] = useState(() => delayRender("montando a mesa 3D"));
  const cena = useRef<any>(null);

  const sim = useMemo(() => (modo === "lance" ? simularLance(dados, { semente }) : null), [modo, semente, JSON.stringify(dados)]);

  useEffect(() => {
    const renderer = new THREE.WebGLRenderer({ canvas: canvas.current!, antialias: true, alpha: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(1);
    renderer.setSize(largura, altura, false);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = sombra;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    const scene = new THREE.Scene();
    scene.add(new THREE.HemisphereLight(0xe6dcff, 0x1a1420, 1.3));
    const sol = new THREE.DirectionalLight(0xfff1dc, 2.4);
    sol.position.set(-6, 18, 8);
    sol.castShadow = sombra;
    sol.shadow.mapSize.set(2048, 2048);
    Object.assign(sol.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 40 });
    sol.shadow.bias = -0.0015;
    scene.add(sol);
    const pulso = new THREE.PointLight(0xffd98a, 0, 12, 1.6);
    pulso.position.set(0, 4, 0);
    scene.add(pulso);
    const chao = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.ShadowMaterial({ opacity: 0.5 }));
    chao.rotation.x = -Math.PI / 2;
    chao.receiveShadow = true;
    scene.add(chao);
    if (feltro) {
      // Feltro escuro (cores da mesa do jogo) com o anel rúnico dourado sob o ponto onde os dados param.
      const tela = document.createElement("canvas");
      tela.width = tela.height = 2048;
      const g = tela.getContext("2d")!;
      const grad = g.createRadialGradient(1024, 1024, 60, 1024, 1024, 1300);
      grad.addColorStop(0, "#3d3249"); grad.addColorStop(0.45, "#231c2d"); grad.addColorStop(1, "#0b0810");
      g.fillStyle = grad; g.fillRect(0, 0, 2048, 2048);
      for (let i = 0; i < 26000; i++) { // fibras do feltro
        g.fillStyle = `rgba(255,255,255,${random("a" + i) * 0.025})`;
        g.fillRect(random("x" + i) * 2048, random("y" + i) * 2048, 2, 2);
      }
      g.strokeStyle = "rgba(212,176,106,.28)"; g.lineWidth = 6;
      g.beginPath(); g.arc(1024, 1024, 430, 0, Math.PI * 2); g.stroke();
      g.strokeStyle = "rgba(212,176,106,.14)"; g.lineWidth = 3;
      g.beginPath(); g.arc(1024, 1024, 470, 0, Math.PI * 2); g.stroke();
      g.font = "40px serif"; g.fillStyle = "rgba(212,176,106,.22)"; g.textAlign = "center";
      const runas = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ";
      for (let i = 0; i < runas.length; i++) {
        const ang = (i / runas.length) * Math.PI * 2;
        g.save(); g.translate(1024 + Math.cos(ang) * 450, 1024 + Math.sin(ang) * 450); g.rotate(ang + Math.PI / 2);
        g.fillText(runas[i], 0, 14); g.restore();
      }
      const tex = new THREE.CanvasTexture(tela);
      tex.colorSpace = THREE.SRGBColorSpace;
      const mesa = new THREE.Mesh(new THREE.PlaneGeometry(26, 26), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95, metalness: 0 }));
      mesa.rotation.x = -Math.PI / 2;
      mesa.position.set(0, -0.002, 0);
      mesa.receiveShadow = true;
      scene.add(mesa);
      cena.current = { ...(cena.current || {}), mesa };
    }
    const cam = new THREE.PerspectiveCamera(camera.fov, largura / altura, 0.5, 120);
    let alvo = camera.alvo || [0, 0, 0];
    if (sim && seguir && !camera.alvo) {
      // Média das posições finais, puxada 35% para o centro (a câmera não encosta na parede da mesa).
      const ult = (sim.passos - 1) * 7;
      const xs = sim.quadros.map((q: number[]) => q[ult]), zs = sim.quadros.map((q: number[]) => q[ult + 2]);
      const mx = xs.reduce((a: number, b: number) => a + b, 0) / xs.length, mz = zs.reduce((a: number, b: number) => a + b, 0) / zs.length;
      alvo = [mx * 0.92, 0, mz * 0.92];
    }
    if (cena.current?.mesa) cena.current.mesa.position.set(alvo[0], -0.002, alvo[2]);
    cam.position.set(alvo[0], camera.altura, alvo[2] + camera.recuo);
    cam.lookAt(alvo[0], alvo[1], alvo[2]);
    const pecas = dados.map((d, i) => {
      const { mesh, mat, brilho } = criarMalha(d, aparencia);
      const grupo = new THREE.Group();
      grupo.add(mesh);
      if (sim) {
        const [x, y, z, w] = sim.simetrias[i];
        mesh.quaternion.set(x, y, z, w);
      }
      scene.add(grupo);
      return { grupo, mesh, mat, brilho, destaque: !!d.destaque };
    });
    cena.current = { renderer, scene, cam, pecas, pulso };
    desenhar(cena.current);
    continueRender(handle);
    return () => {
      renderer.dispose();
    };
  }, []);

  // Desenha o quadro atual (síncrono: o Remotion captura logo depois).
  const desenhar = (c: any) => {
    const t = Math.max(0, (frame - inicio) / fps);
    if (sim) {
      const passos = sim.passos;
      const f = Math.min((t * velocidade) / PASSO, passos - 1);
      const i0 = Math.floor(f), i1 = Math.min(i0 + 1, passos - 1), a = f - i0;
      const qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
      c.pecas.forEach((p: any, i: number) => {
        const q = sim.quadros[i], o0 = i0 * 7, o1 = i1 * 7;
        p.grupo.position.set(q[o0] + (q[o1] - q[o0]) * a, q[o0 + 1] + (q[o1 + 1] - q[o0 + 1]) * a, q[o0 + 2] + (q[o1 + 2] - q[o0 + 2]) * a);
        qa.set(q[o0 + 3], q[o0 + 4], q[o0 + 5], q[o0 + 6]);
        qb.set(q[o1 + 3], q[o1 + 4], q[o1 + 5], q[o1 + 6]);
        p.grupo.quaternion.slerpQuaternions(qa, qb, a);
        p.grupo.visible = frame >= inicio;
      });
      // Brilho ao parar: só no dado em destaque (20 natural).
      const fim = ((passos - 1) * PASSO) / velocidade;
      const depois = t - fim;
      const k = brilhoFinal && depois > 0 ? Math.max(0, Math.sin(Math.min(1, depois / 0.9) * Math.PI)) : 0;
      c.pecas.forEach((p: any) => {
        if (p.destaque) {
          p.mat.emissive.set(p.brilho);
          p.mat.emissiveIntensity = depois > 0 ? 0.05 + k * 0.22 : 0;
        }
      });
      c.pulso.intensity = k * 28;
    } else {
      // Vitrine: gira devagar no centro, um pouco inclinado.
      c.pecas.forEach((p: any, i: number) => {
        p.grupo.position.set(0, 1.4, 0);
        p.grupo.rotation.set(0.5 + Math.sin(t * 0.8 + i) * 0.15, t * 0.9 + i, 0.35);
      });
    }
    c.renderer.render(c.scene, c.cam);
  };
  useLayoutEffect(() => {
    if (cena.current) desenhar(cena.current);
  }, [frame]);

  return <canvas ref={canvas} width={largura} height={altura} style={{ width: largura, height: altura }} />;
};
