// Aparência, animação e efeito da mesa. Só visual: nada aqui é lido pelo servidor
// ao resolver uma ação, e nenhum valor daqui muda número, CD ou dano.
//
// "padrao" é grátis e completo. Os outros são amostras para o protótipo; no jogo
// eles virão do catálogo de cosméticos (Diamantes) na fase 5.

export const APARENCIAS = {
  osso: {
    nome: "Osso Entalhado",
    gratis: false,
    face: "#e8dcc0",
    faceBorda: "#b59f74",
    numero: "#2e2014",
    contorno: "rgba(60,40,20,.7)",
    rugosidade: 0.7,
    metal: 0,
    opacidade: 1,
    brilho: "#fff3d2",
  },
  coral: {
    nome: "Coral",
    gratis: false,
    face: "#f09d8e",
    faceBorda: "#fad0c4",
    numero: "#3a0c09",
    contorno: "rgba(255,236,226,.6)",
    rugosidade: 0.5,
    metal: 0.05,
    opacidade: 1,
    brilho: "#ffd9cc",
  },
  padrao: {
    nome: "Pedra Rúnica",
    gratis: true,
    // Sem roxo (24/12): os mesmos tons do tampo, --fixo-couro e --fixo-sepia de styles.css.
    face: "#2e2014",
    faceBorda: "#5a3f27",
    numero: "#e9c97b",
    contorno: "rgba(0,0,0,.55)",
    rugosidade: 0.55,
    metal: 0.12,
    opacidade: 1,
    brilho: "#f3d38a",
    // Veio de pedra (mármore CC0 do ambientCG) misturado na face: só este dado é de pedra.
    textura: "pedra",
  },
  // Exclusivo do Pacote Inicial: o marfim da carta gravada, números em carmim, filete de ouro.
  // Fase 2, item 27: recompensa do convite de amigo (nunca vendida).
  companheiro: {
    nome: "Companheiro",
    gratis: false,
    face: "#1f4a3b",
    faceBorda: "#4f9a7c",
    numero: "#e9c97b",
    contorno: "rgba(10,30,20,.6)",
    rugosidade: 0.4,
    metal: 0.1,
    opacidade: 1,
    brilho: "#bfe8d2",
  },
  farol_vespera: {
    nome: "Farol de Véspera",
    gratis: false,
    face: "#efe2c0",
    faceBorda: "#c79a45",
    numero: "#8e1f1a",
    contorno: "rgba(46,32,20,.75)",
    rugosidade: 0.42,
    metal: 0.08,
    opacidade: 1,
    brilho: "#ffd27a",
    // Esmalte: uma camada de verniz por cima do marfim.
    fisico: { verniz: 0.6, vernizRugosidade: 0.25 },
  },
  cristal_arcano: {
    nome: "Cristal Arcano",
    gratis: false,
    // Cristal claro e gelado, número entalhado em azul-noite (contraste alto) e arestas acesas.
    face: "#9fbcf6",
    faceBorda: "#eef3ff",
    numero: "#0e1848",
    contorno: "rgba(255,255,255,.75)",
    rugosidade: 0.06,
    metal: 0,
    opacidade: 0.88,
    emissivo: "#16224a",
    brilho: "#d6e4ff",
    arestas: "#f2f6ff",
    // Vidro: na alta, transmissão leve e clara (sem escurecer); na média e na baixa, translúcido
    // com verniz e brilho, sem transmissão.
    fisico: { transmissao: 0.35, ior: 1.5, espessura: 0.6, atenuacao: "#dce8ff", verniz: 1, vernizRugosidade: 0.03 },
  },
  chamas_eternas: {
    nome: "Chamas Eternas",
    gratis: false,
    face: "#3a0f08",
    faceBorda: "#7a2410",
    numero: "#ffb347",
    contorno: "rgba(0,0,0,.6)",
    rugosidade: 0.4,
    metal: 0.2,
    opacidade: 1,
    emissivo: "#2a0700",
    brilho: "#ff8a3d",
    fisico: { verniz: 0.3, vernizRugosidade: 0.3 },
  },
  obsidiana_real: {
    nome: "Obsidiana Real",
    gratis: false,
    face: "#0d0b10",
    faceBorda: "#3a3140",
    numero: "#f0cf7a",
    contorno: "rgba(0,0,0,.7)",
    rugosidade: 0.32,
    metal: 0.1,
    opacidade: 1,
    brilho: "#ffd98a",
    // Vidro vulcânico: escuro, verniz espelhado e reflexo do ambiente (não metal fosco).
    fisico: { verniz: 1, vernizRugosidade: 0.05, ior: 1.55, reflexo: 0.35 },
    // Sem o reflexo do ambiente (qualidade baixa) o verniz só pegaria o sol e a pedra ficaria
    // cinza e fosca: lá ela ganha um reflexo mínimo desenhado em canvas (render3d).
    brilhoSemAmbiente: { reflexo: 1, rugosidade: 0.12 },
  },
};

// Texturas CC0 (ambientCG, 1K reduzidas) usadas nos dados. Baixadas só quando o dado aparece.
export const TEXTURAS_DOS_DADOS = {
  pedra: "/static/mesa/recursos/texturas/pedra-256.jpg?v=1",
};

// Reflexo do estúdio (Poly Haven studio_small_03, CC0), convertido de .hdr 1k para JPG: só na
// qualidade alta, baixado quando a mesa abre e guardado em cache pelo navegador.
export const AMBIENTE_ALTA = "/static/mesa/recursos/ambiente/estudio-1k.jpg?v=1";

// Cartão 105 (desenho da Missão 19): quanto dura o lance, sem contar o resultado à vista, em segundos [piso, teto].
// Longa ("normal") 2,8–3,6 s; Rápida 0,9–1,4 s. O extra do tema (o rastro do Arcano) entra só no teto.
export function duracaoDoLance(ritmo, extra = 0) {
  return ritmo === "rapido" ? [0.9, 1.4 + extra] : [2.8, 3.6 + extra];
}

// Velocidade de reprodução da trajetória já simulada. Não altera o resultado.
export const ANIMACOES = {
  padrao: { nome: "Lance", gratis: true, velocidade: 1.15 },
  rapida: { nome: "Lance rápido", gratis: true, velocidade: 1.8 },
  // Premium: um clarão arcano único (~0,25 s) no arremesso, os dados surgem dele com as arestas
  // acesas e um rastro curto (o rastro sai na qualidade "baixa"). Um pouco mais longo que o comum.
  arcano: { nome: "Lance Arcano", gratis: false, velocidade: 1.0, entrada: "surgir", arcano: true, cor: "#a98bff", tetoExtra: 0.35 },
};

// Efeito ao parar. O básico (um pulso de luz e destaque no 20/1 natural) é grátis.
export const EFEITOS = {
  padrao: { nome: "Pulso", gratis: true, intensidade: 0.5, duracao: 0.55 },
  nenhum: { nome: "Sem efeito", gratis: true, intensidade: 0, duracao: 0 },
  aurea: { nome: "Aura", gratis: false, intensidade: 1.1, duracao: 0.9 },
};

// Luminância relativa (WCAG) de uma cor "#rrggbb".
export function luminancia(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [n >> 16, (n >> 8) & 255, n & 255]
    .map((c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; })
    .reduce((a, c, i) => a + c * [0.2126, 0.7152, 0.0722][i], 0);
}

export function contraste(a, b) {
  const x = luminancia(a), y = luminancia(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}

export function escolher(tabela, id) {
  return tabela[id] || tabela.padrao;
}
