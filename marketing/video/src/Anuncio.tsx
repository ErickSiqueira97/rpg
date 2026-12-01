import React from "react";
import { AbsoluteFill, Audio, Img, interpolate, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig, Easing } from "remotion";
import { Dados3D } from "./dados/Dados3D";
import { Brasas, Celular, Cena, COR, Destaque, FELL, Fundo, GARAMOND, Rotulo, Titulo } from "./ui";

// Roteiro (30 fps). Cada cena: [início, duração].
export const CENAS = {
  gancho: [0, 96],
  mundo: [96, 102],
  historia: [198, 150],
  mesa: [348, 156],
  saga: [504, 120],
  campanha: [624, 120],
  ranqueado: [744, 138],
  cosmeticos: [882, 72],
  chamada: [954, 108],
} as const;
export const DURACAO = 1062;

const Seq: React.FC<{ c: readonly [number, number]; children: React.ReactNode }> = ({ c, children }) => (
  <Sequence from={c[0]} durationInFrames={c[1]}>
    <Cena duracao={c[1]}>{children}</Cena>
  </Sequence>
);

// ------------------------------------------------------------------ 1. Gancho: o 20 natural
const Gancho: React.FC = () => {
  const frame = useCurrentFrame();
  const flash = interpolate(frame, [44, 48, 62], [0, 0.55, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill>
      <Fundo calor={0.55} />
      <AbsoluteFill style={{ WebkitMaskImage: "radial-gradient(ellipse 62% 40% at 50% 44%, #000 55%, transparent 100%)", maskImage: "radial-gradient(ellipse 62% 40% at 50% 44%, #000 55%, transparent 100%)" }}>
        <Dados3D dados={[{ tipo: "d20", face: 20, destaque: true }]} semente={11} inicio={2} velocidade={1.25}
          largura={1080} altura={1920} camera={{ altura: 11.5, recuo: 2.6, fov: 32 }} feltro />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: COR.brilho, opacity: flash, mixBlendMode: "screen" }} />
      <Brasas quantas={18} />
      <Rotulo texto="Você rolou" de={4} top={210} />
      <Titulo texto="20 NATURAL" de={48} top={1500} tamanho={124} fonte={FELL} cor={COR.brilho} />
      <Titulo texto="Crítico." de={60} top={1680} tamanho={78} italico cor={COR.tinta} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ 2. Mundo
const Mundo: React.FC = () => {
  const frame = useCurrentFrame();
  const z = interpolate(frame, [0, 102], [1.25, 1.45]);
  const x = interpolate(frame, [0, 102], [-60, 40]);
  return (
    <AbsoluteFill>
      <Fundo />
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <Img src={staticFile("art/mapa.svg")} style={{
          position: "absolute", width: 1600, left: -90 + x, top: 360, transform: `scale(${z})`, transformOrigin: "50% 40%",
          filter: "sepia(.45) brightness(.58) contrast(1.1) saturate(.9)",
        }} />
        <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(15,10,6,1) 0%, rgba(15,10,6,.85) 22%, rgba(15,10,6,.1) 40%, rgba(15,10,6,.15) 62%, rgba(15,10,6,.97) 82%)" }} />
      </AbsoluteFill>
      <Brasas quantas={20} />
      <Titulo texto={"Dungeons rasgaram\no mundo."} de={6} top={140} tamanho={96} />
      <Titulo texto={"Ninguém sabe\no que vem do outro lado."} de={40} top={1500} tamanho={70} italico cor={COR.sepia} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ 3. História (tela real)
const Historia: React.FC = () => (
  <AbsoluteFill>
    <Fundo />
    <Rotulo texto="Sem roteiro fixo" de={0} top={110} />
    <Titulo texto="Escreva qualquer ação." de={4} top={170} tamanho={84} />
    <Celular tela="historia" larguraImg={1104} yDe={1120} yAte={1560} top={430} altura={1330} de={20} ate={135} />
    <Titulo texto="O mestre narra o resto." de={70} top={1785} tamanho={70} italico cor={COR.ouro} />
  </AbsoluteFill>
);

// ------------------------------------------------------------------ 4. Mesa de dados
const LINHAS = [
  { r: "D20", v: "17", cor: COR.tinta },
  { r: "Força", v: "+3", cor: COR.sepia },
  { r: "Proficiência", v: "+2", cor: COR.sepia },
  { r: "Total", v: "22  vs  CD 15", cor: COR.tinta },
];
const Resultado: React.FC<{ de: number }> = ({ de }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (frame < de) return null;
  const caixa = spring({ frame: frame - de, fps, config: { damping: 18 } });
  const sucesso = spring({ frame: frame - de - 4 * 7 - 6, fps, config: { damping: 10, mass: 0.7 } });
  return (
    <div style={{
      position: "absolute", left: 150, right: 150, top: 1290, padding: "34px 46px", borderRadius: 28,
      background: "rgba(27,20,13,.92)", border: `2px solid ${COR.filete}`, boxShadow: "0 30px 80px rgba(0,0,0,.7)",
      opacity: caixa, transform: `translateY(${(1 - caixa) * 60}px)`, fontFamily: GARAMOND,
    }}>
      {LINHAS.map((l, i) => {
        const k = interpolate(frame - de - 6 - i * 7, [0, 8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return (
          <div key={l.r} style={{ display: "flex", justifyContent: "space-between", fontSize: 50, lineHeight: 1.45, color: l.cor, opacity: k, transform: `translateX(${(1 - k) * -30}px)` }}>
            <span>{l.r}</span><span style={{ fontWeight: 600 }}>{l.v}</span>
          </div>
        );
      })}
      <div style={{
        marginTop: 16, textAlign: "center", fontFamily: FELL, fontSize: 92, color: COR.brilho, letterSpacing: "0.04em",
        transform: `scale(${0.6 + 0.4 * sucesso})`, opacity: sucesso, textShadow: `0 0 30px ${COR.ouro}`,
      }}>SUCESSO</div>
    </div>
  );
};
const Mesa: React.FC = () => (
  <AbsoluteFill>
    <Fundo calor={0.45} />
    <Rotulo texto="Mesa de dados 3D" de={0} top={110} />
    <Titulo texto="Os dados decidem." de={2} top={170} tamanho={96} />
    <div style={{ position: "absolute", left: 60, right: 60, top: 380, height: 860, borderRadius: 36, overflow: "hidden",
      background: "radial-gradient(ellipse at 50% 45%, #3a2f45 0%, #1d1726 60%, #0d0a11 100%)",
      boxShadow: `inset 0 0 0 4px #6b5a3e, inset 0 0 80px rgba(0,0,0,.8), 0 30px 90px rgba(0,0,0,.7)` }}>
      <div style={{ position: "absolute", left: "50%", top: "50%", width: 420, height: 420, marginLeft: -210, marginTop: -210, borderRadius: "50%",
        border: "3px solid rgba(212,176,106,.16)", boxShadow: "inset 0 0 0 120px rgba(212,176,106,.06)" }} />
      <Dados3D dados={[{ tipo: "d20", face: 17 }, { tipo: "d6", face: 5 }, { tipo: "d8", face: 6 }]} semente={23} inicio={10} velocidade={1.2}
        largura={960} altura={860} camera={{ altura: 24, recuo: 1.2, fov: 20 }} brilhoFinal={false} />
    </div>
    <Resultado de={82} />
    <Titulo texto="Tudo calculado pelo motor do jogo." de={112} top={1830} tamanho={46} italico cor={COR.sepia} />
  </AbsoluteFill>
);

// ------------------------------------------------------------------ 5. Saga
const Saga: React.FC = () => (
  <AbsoluteFill>
    <Fundo />
    <Rotulo texto="A Cicatriz do Multiverso" de={0} top={110} />
    <Titulo texto="Uma saga em 6 atos." de={2} top={170} tamanho={90} />
    <Celular tela="saga-mapa" larguraImg={1200} yDe={180} yAte={760} top={420} altura={1300} de={10} ate={110} escalaAte={1.06} />
    <Titulo texto={"Suas escolhas mudam\no próximo capítulo."} de={52} top={1760} tamanho={62} italico cor={COR.ouro} />
  </AbsoluteFill>
);

// ------------------------------------------------------------------ 6. Campanha em grupo
const Campanha: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const discord = spring({ frame: frame - 50, fps, config: { damping: 14 } });
  return (
    <AbsoluteFill>
      <Fundo />
      <Rotulo texto="Campanha em grupo" de={0} top={110} />
      <Titulo texto={"De 2 a 6 heróis\nna mesma mesa."} de={2} top={160} tamanho={86} />
      <Celular tela="grupo-mesa" larguraImg={1104} yDe={1060} yAte={2950} top={470} altura={1260} de={12} ate={112} />
      <div style={{
        position: "absolute", left: 250, right: 250, top: 1770, padding: "26px 0", borderRadius: 22, textAlign: "center",
        background: "#5865F2", color: "white", fontFamily: GARAMOND, fontSize: 44, fontWeight: 600,
        opacity: discord, transform: `scale(${0.8 + 0.2 * discord})`, boxShadow: "0 20px 50px rgba(88,101,242,.45)",
      }}>Joguem juntos na call</div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ 7. Ranqueado
const DIVISOES = ["Bronze", "Prata", "Ouro", "Platina", "Diamante", "Mestre"];
const Ranqueado: React.FC = () => {
  const frame = useCurrentFrame();
  const i = Math.min(DIVISOES.length - 1, Math.floor(interpolate(frame, [64, 124], [0, DIVISOES.length - 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) + 0.0001));
  const subir = interpolate(frame, [58, 66], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill>
      <Fundo calor={0.4} />
      <Rotulo texto="PvP ranqueado" de={0} top={110} />
      <Titulo texto="Duele de verdade." de={2} top={170} tamanho={92} />
      <Celular tela="duelo" larguraImg={1104} yDe={560} yAte={1180} top={410} altura={1080} de={4} ate={30} />
      <Destaque x={150} y={652} l={780} a={410} de={34} />
      <div style={{ position: "absolute", left: 0, right: 0, top: 1560, textAlign: "center", opacity: subir }}>
        <div style={{ fontFamily: GARAMOND, fontSize: 40, color: COR.sepia, letterSpacing: "0.18em", textTransform: "uppercase" }}>Suba de divisão</div>
        <div style={{ fontFamily: FELL, fontSize: 132, color: i === DIVISOES.length - 1 ? COR.brilho : COR.tinta,
          textShadow: i === DIVISOES.length - 1 ? `0 0 40px ${COR.ouro}` : "0 6px 20px rgba(0,0,0,.8)" }}>{DIVISOES[i]}</div>
        <div style={{ display: "flex", justifyContent: "center", gap: 18, marginTop: 6 }}>
          {DIVISOES.map((d, k) => (
            <div key={d} style={{ width: 30, height: 30, transform: "rotate(45deg)", border: `3px solid ${COR.ouro}`,
              background: k <= i ? COR.ouro : "transparent", boxShadow: k <= i ? `0 0 16px ${COR.ouro}` : "none" }} />
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ 8. Cosméticos
const SKINS = [
  { id: "padrao", nome: "Pedra Rúnica" },
  { id: "cristal_arcano", nome: "Cristal Arcano" },
  { id: "obsidiana_real", nome: "Obsidiana Real" },
];
const Cosmeticos: React.FC = () => (
  <AbsoluteFill>
    <Fundo calor={0.5} />
    <Titulo texto="Dados com a sua cara." de={0} top={430} tamanho={88} />
    <div style={{ position: "absolute", left: 0, right: 0, top: 700, display: "flex", justifyContent: "center", gap: 0 }}>
      {SKINS.map((s) => (
        <div key={s.id} style={{ width: 360, textAlign: "center" }}>
          <Dados3D modo="girar" dados={[{ tipo: "d20", face: 20 }]} aparencia={s.id} largura={360} altura={520}
            camera={{ altura: 4.2, recuo: 5.2, fov: 32, alvo: [0, 1.2, 0] }} sombra={false} />
          <div style={{ fontFamily: GARAMOND, fontSize: 38, color: COR.tinta }}>{s.nome}</div>
        </div>
      ))}
    </div>
    <Titulo texto="Só visual. Nenhuma vantagem comprada." de={14} top={1420} tamanho={48} italico cor={COR.sepia} />
  </AbsoluteFill>
);

// ------------------------------------------------------------------ 9. Chamada
const Chamada: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const botao = spring({ frame: frame - 26, fps, config: { damping: 12 } });
  const pulso = 1 + 0.025 * Math.sin(frame / 5);
  return (
    <AbsoluteFill>
      <Fundo calor={0.6} />
      <Img src={staticFile("art/mapa-local.svg")} style={{
        position: "absolute", width: 1700, left: -310, top: 200, opacity: 0.13, filter: "sepia(.6) brightness(.9)",
        transform: `scale(${1.05 + frame * 0.0012})`, transformOrigin: "50% 45%",
      }} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse 70% 50% at 50% 48%, transparent 0%, rgba(15,10,6,.9) 100%)" }} />
      <Brasas quantas={34} />
      <Titulo texto="RPG" de={0} top={560} tamanho={150} fonte={FELL} cor={COR.tinta} />
      <Titulo texto="MULTIVERSO" de={4} top={720} tamanho={140} fonte={FELL} cor={COR.ouro} />
      <Titulo texto="Um RPG de texto onde a história é sua." de={14} top={930} tamanho={52} italico cor={COR.sepia} />
      <div style={{
        position: "absolute", left: 200, right: 200, top: 1150, padding: "34px 0", textAlign: "center",
        background: COR.carmim, color: "#1b140d", fontFamily: FELL, fontSize: 64, letterSpacing: "0.05em",
        boxShadow: `inset 0 0 0 4px ${COR.carmim}, inset 0 0 0 7px #1b140d, 0 24px 70px rgba(224,122,127,.35)`,
        opacity: botao, transform: `scale(${(0.8 + 0.2 * botao) * pulso})`,
      }}>Comece sua saga</div>
      <Titulo texto="Comece grátis · direto no navegador" de={36} top={1360} tamanho={40} cor={COR.sepia} sombra={false} />
    </AbsoluteFill>
  );
};

export const Anuncio: React.FC = () => (
  <AbsoluteFill style={{ background: "#0f0a06" }}>
    {/* Trilha original gerada por gerar-trilha.mjs (livre de direitos). */}
    <Audio src={staticFile("audio/trilha.wav")} />
    <Seq c={CENAS.gancho}><Gancho /></Seq>
    <Seq c={CENAS.mundo}><Mundo /></Seq>
    <Seq c={CENAS.historia}><Historia /></Seq>
    <Seq c={CENAS.mesa}><Mesa /></Seq>
    <Seq c={CENAS.saga}><Saga /></Seq>
    <Seq c={CENAS.campanha}><Campanha /></Seq>
    <Seq c={CENAS.ranqueado}><Ranqueado /></Seq>
    <Seq c={CENAS.cosmeticos}><Cosmeticos /></Seq>
    <Seq c={CENAS.chamada}><Chamada /></Seq>
  </AbsoluteFill>
);
