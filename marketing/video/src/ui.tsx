import React from "react";
import { AbsoluteFill, Img, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig, Easing } from "remotion";
import { loadFont as carregarGaramond } from "@remotion/google-fonts/EBGaramond";
import { loadFont as carregarFell } from "@remotion/google-fonts/IMFellEnglishSC";

// Fontes e cores do tema escuro do jogo (static/gravura.css).
export const { fontFamily: GARAMOND } = carregarGaramond("normal", { weights: ["400", "500", "600"], subsets: ["latin", "latin-ext"] });
carregarGaramond("italic", { weights: ["400"], subsets: ["latin", "latin-ext"] });
export const { fontFamily: FELL } = carregarFell("normal", { subsets: ["latin"] });

export const COR = {
  papel: "#241b12",
  fundo: "#1b140d",
  tinta: "#ecdfc4",
  sepia: "#ccae88",
  filete: "#7d6247",
  carmim: "#e07a7f",
  ouro: "#cfa94a",
  brilho: "#ffd98a",
};

// Fundo: papel escuro com vinheta e grão (o mesmo clima do jogo).
export const Fundo: React.FC<{ calor?: number }> = ({ calor = 0.35 }) => (
  <AbsoluteFill style={{
    background: `radial-gradient(ellipse at 50% 42%, rgba(207,169,74,${calor * 0.35}) 0%, rgba(36,27,18,1) 48%, #0f0a06 100%)`,
  }}>
    <svg width="100%" height="100%" style={{ position: "absolute", inset: 0, opacity: 0.18, mixBlendMode: "overlay" }}>
      <filter id="grao"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch" /></filter>
      <rect width="100%" height="100%" filter="url(#grao)" />
    </svg>
  </AbsoluteFill>
);

// Brasas subindo devagar (determinísticas).
export const Brasas: React.FC<{ quantas?: number }> = ({ quantas = 28 }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {Array.from({ length: quantas }, (_, i) => {
        const x = random("x" + i) * width;
        const vel = 0.6 + random("v" + i) * 1.6;
        const y = height - ((frame * vel * 2 + random("y" + i) * height) % (height + 80));
        const t = 2 + random("t" + i) * 4;
        const a = 0.25 + 0.55 * Math.abs(Math.sin(frame / 18 + i));
        return <div key={i} style={{
          position: "absolute", left: x + Math.sin(frame / 25 + i) * 14, top: y, width: t, height: t, borderRadius: "50%",
          background: COR.brilho, opacity: a, boxShadow: `0 0 ${t * 4}px ${COR.ouro}`,
        }} />;
      })}
    </AbsoluteFill>
  );
};

// Entrada/saída suave de cada cena.
export const Cena: React.FC<{ duracao: number; children: React.ReactNode }> = ({ duracao, children }) => {
  const frame = useCurrentFrame();
  const op = interpolate(frame, [0, 8, duracao - 8, duracao], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: op }}>{children}</AbsoluteFill>;
};

// Título grande que sobe e aparece com mola.
export const Titulo: React.FC<{
  texto: string; de?: number; top?: number; tamanho?: number; cor?: string; italico?: boolean; fonte?: string; peso?: number; sombra?: boolean;
}> = ({ texto, de = 0, top = 220, tamanho = 92, cor = COR.tinta, italico = false, fonte, peso = 500, sombra = true }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - de, fps, config: { damping: 18, mass: 0.8 } });
  if (frame < de) return null;
  return (
    <div style={{
      position: "absolute", left: 70, right: 70, top, textAlign: "center",
      fontFamily: fonte || GARAMOND, fontSize: tamanho, lineHeight: 1.08, color: cor, fontStyle: italico ? "italic" : "normal",
      fontWeight: peso, opacity: s, transform: `translateY(${(1 - s) * 40}px)`,
      textShadow: sombra ? "0 4px 24px rgba(0,0,0,.85), 0 0 2px rgba(0,0,0,.9)" : "none", whiteSpace: "pre-line",
    }}>{texto}</div>
  );
};

// Rótulo pequeno em versalete dourado (como os títulos de seção do jogo).
export const Rotulo: React.FC<{ texto: string; de?: number; top?: number }> = ({ texto, de = 0, top = 150 }) => {
  const frame = useCurrentFrame();
  const op = interpolate(frame - de, [0, 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top, textAlign: "center", opacity: op }}>
      <span style={{ fontFamily: GARAMOND, fontWeight: 600, fontSize: 34, letterSpacing: "0.22em", color: COR.ouro, textTransform: "uppercase" }}>
        ◆ {texto} ◆
      </span>
    </div>
  );
};

// Celular com a tela real do jogo, rolando de `yDe` a `yAte` (px da imagem).
export const Celular: React.FC<{
  tela: string; larguraImg: number; yDe?: number; yAte?: number; top?: number; largura?: number; altura?: number; de?: number; ate?: number;
  escalaDe?: number; escalaAte?: number;
}> = ({ tela, larguraImg, yDe = 0, yAte = 0, top = 470, largura = 800, altura = 1300, de = 0, ate = 120, escalaDe = 1, escalaAte = 1 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const entra = spring({ frame, fps, config: { damping: 20 } });
  const p = interpolate(frame, [de, ate], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const y = yDe + (yAte - yDe) * p;
  const esc = (largura - 36) / larguraImg;
  const zoom = escalaDe + (escalaAte - escalaDe) * p;
  return (
    <div style={{
      position: "absolute", left: (1080 - largura) / 2, top: top + (1 - entra) * 120, width: largura, height: altura,
      borderRadius: 64, padding: 18, background: "linear-gradient(160deg,#3a2c1d,#120c07)",
      boxShadow: `0 40px 120px rgba(0,0,0,.8), 0 0 0 2px ${COR.filete}, inset 0 0 0 2px rgba(207,169,74,.35)`, opacity: entra,
      transform: `scale(${zoom})`, transformOrigin: "50% 30%",
    }}>
      <div style={{ width: "100%", height: "100%", borderRadius: 48, overflow: "hidden", background: COR.papel, position: "relative" }}>
        <Img src={staticFile(`telas/${tela}.png`)} style={{ position: "absolute", left: 0, top: -y * esc, width: larguraImg * esc }} />
      </div>
    </div>
  );
};

// Destaque pulsante sobre um trecho (retângulo em coordenadas do vídeo).
export const Destaque: React.FC<{ x: number; y: number; l: number; a: number; de: number }> = ({ x, y, l, a, de }) => {
  const frame = useCurrentFrame();
  if (frame < de) return null;
  const k = interpolate(frame - de, [0, 8], [0, 1], { extrapolateRight: "clamp" });
  const pulso = 0.6 + 0.4 * Math.sin((frame - de) / 6);
  return <div style={{
    position: "absolute", left: x, top: y, width: l, height: a, borderRadius: 18, opacity: k,
    border: `4px solid ${COR.ouro}`, boxShadow: `0 0 ${30 * pulso}px ${COR.ouro}, inset 0 0 ${20 * pulso}px rgba(207,169,74,.25)`,
  }} />;
};
