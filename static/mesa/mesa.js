// API pública da mesa de dados. O jogo chama isto; nada aqui decide resultado.
//
//   const mesa = await abrirMesa(elemento, { aparencia: "padrao" });
//   await mesa.lancar([{ tipo: "d20", valor: 17 }]);   // valor vem do servidor
//   mesa.fechar();
//
// Sem WebGL (ou com "reduzir movimento"), a mesma API mostra cartões 2D.
// three.js e a física só são baixados quando a mesa 3D é aberta pela primeira vez.

import { expandirPedido, valorDeJogo } from "./geometria.js";
import { ANIMACOES, escolher, duracaoDoLance } from "./temas.js";

const MAX_VISIVEIS = 12;

function reduzirMovimento() {
  return typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
}

// Qualidade por aparelho (localStorage; nunca vai para o servidor):
// - "mesaQualidade": escolha do jogador ("auto", "alta", "media", "baixa", "2d");
// - "mesaQualidadeMedida": nível escolhido pela medição dos lances (desce se lento, sobe se folgado).
const CHAVE_ESCOLHA = "mesaQualidade";
const CHAVE_MEDIDA = "mesaQualidadeMedida";
function ler(chave) {
  try {
    return localStorage.getItem(chave) || "";
  } catch {
    return "";
  }
}
function gravar(chave, valor) {
  try {
    localStorage.setItem(chave, valor);
  } catch { /* sem armazenamento: mede de novo na próxima mesa */ }
}

// Níveis, do mais leve ao mais caro. "media" é o celular comum: reflexo de estúdio gerado,
// faíscas com poucas partículas, cristal sem transmissão e sombra leve.
export const QUALIDADES = ["2d", "baixa", "media", "alta"];
export const NOMES_QUALIDADE = { alta: "Alta", media: "Média", baixa: "Leve", "2d": "Sem 3D" };
// FPS médio abaixo do qual a próxima mesa abre um nível abaixo; acima de SOBE por 3 lances, sobe.
const LIMITE_FPS = { alta: 40, media: 30, baixa: 20 };
const SOBE_FPS = 55;
const CHAVE_BONS = "mesaQualidadeBons";
const CHAVE_FALHOU = "mesaQualidadeFalhou"; // níveis que já rodaram devagar: não sobe de volta

// Palpite antes de medir: memória e núcleos quando o navegador informa; senão, pelo tamanho da
// tela (celular começa em média). A medição dos primeiros lances corrige para cima ou para baixo.
export function palpiteDoHardware() {
  const nucleos = navigator.hardwareConcurrency;
  const memoria = navigator.deviceMemory;
  if ((memoria && memoria <= 2) || (nucleos && nucleos <= 2)) return "baixa";
  const pequena = typeof screen !== "undefined" && Math.min(screen.width, screen.height) < 500;
  if (pequena) return "media";
  if ((nucleos && nucleos <= 4) || (memoria && memoria <= 4)) return "media";
  return "alta";
}

export function qualidadeAutomatica() {
  const medida = ler(CHAVE_MEDIDA);
  if (QUALIDADES.includes(medida)) return medida;
  return palpiteDoHardware();
}

// "auto" respeita a escolha do aparelho; depois a medição; depois o palpite pelo hardware.
export function qualidadeDoAparelho(pedida = "auto") {
  if (pedida && pedida !== "auto") return pedida;
  const escolha = ler(CHAVE_ESCOLHA);
  if (QUALIDADES.includes(escolha)) return escolha;
  return qualidadeAutomatica();
}

// Qual qualidade está valendo e por quê (para mostrar nas opções).
export function qualidadeAtiva() {
  const escolha = ler(CHAVE_ESCOLHA);
  const qualidade = qualidadeDoAparelho();
  return { qualidade, nome: NOMES_QUALIDADE[qualidade], automatica: !QUALIDADES.includes(escolha) };
}

// Depois de um lance 3D (só no automático): devagar, a próxima mesa abre um nível abaixo; folgado
// em 3 lances seguidos, sobe um nível (nunca para um nível que já rodou devagar neste aparelho).
export function avaliarDesempenho(qualidade, est) {
  if (ler(CHAVE_ESCOLHA) && ler(CHAVE_ESCOLHA) !== "auto") return;
  if (!est || !est.fpsMedio || (est.quadros || 0) < 30) return;
  const i = QUALIDADES.indexOf(qualidade);
  if (i < 1) return;
  const falhou = ler(CHAVE_FALHOU).split(",").filter(Boolean);
  if (LIMITE_FPS[qualidade] && est.fpsMedio < LIMITE_FPS[qualidade]) {
    gravar(CHAVE_MEDIDA, QUALIDADES[i - 1]);
    gravar(CHAVE_FALHOU, [...new Set([...falhou, qualidade])].join(","));
    gravar(CHAVE_BONS, "0");
    return;
  }
  const acima = QUALIDADES[i + 1];
  if (!acima || falhou.includes(acima) || est.fpsMedio < SOBE_FPS) {
    gravar(CHAVE_BONS, "0");
    return;
  }
  const bons = (Number(ler(CHAVE_BONS)) || 0) + 1;
  if (bons >= 3) {
    gravar(CHAVE_MEDIDA, acima);
    gravar(CHAVE_BONS, "0");
  } else {
    gravar(CHAVE_BONS, String(bons));
  }
}

// Converte pedidos do jogo em dados físicos, preservando a que pedido cada um pertence.
function preparar(pedidos) {
  const fisicos = [];
  pedidos.forEach((p, i) => {
    for (const d of expandirPedido(p)) {
      // 1 natural em destaque: brilho sóbrio (vermelho-escuro), nunca o dourado do 20.
      const falha = !!p.destaque && p.tipo === "d20" && Number(p.valor) === 1;
      fisicos.push({ tipo: d.tipo, face: d.face, papel: d.papel, pedido: i, destaque: !!p.destaque, falha, lado: p.lado === "inimigo" ? "inimigo" : "" });
    }
  });
  return fisicos;
}

function resumo(pedidos, fisicos, visiveis) {
  return pedidos.map((p, i) => {
    const faces = fisicos.map((d, k) => (d.pedido === i ? visiveis[k] : null)).filter((v) => v !== null);
    return { tipo: p.tipo, valor: p.valor, exibido: valorDeJogo(String(p.tipo).toLowerCase(), faces) };
  });
}

// ------------------------------------------------------------- fallback 2D
const FORMA_2D = {
  d4: "polygon(50% 4%, 96% 92%, 4% 92%)",
  d6: "inset(6% round 14%)",
  d8: "polygon(50% 2%, 96% 50%, 50% 98%, 4% 50%)",
  d10: "polygon(50% 2%, 96% 42%, 50% 98%, 4% 42%)",
  d12: "polygon(50% 2%, 97% 36%, 79% 95%, 21% 95%, 3% 36%)",
  d20: "polygon(50% 2%, 94% 26%, 94% 74%, 50% 98%, 6% 74%, 6% 26%)",
};

class Mesa2D {
  constructor(container, opcoes = {}) {
    this.container = container;
    this.ritmo = opcoes.ritmo || "normal";
    this.animacao = opcoes.animacao || "padrao";
    this.raiz = document.createElement("div");
    this.raiz.className = "mesa-2d";
    // Cartão 367: enquanto gira, o dado 2D troca de número a cada 60 ms ao acaso; o leitor de tela lia esses números
    // como se fossem o resultado. O número que vale sai na lista do cartão (ou no texto da subida de nível).
    this.raiz.setAttribute("aria-hidden", "true");
    container.appendChild(this.raiz);
    this.timer = 0;
  }
  rotulo(d, v) {
    if (d.tipo === "d10") {
      if (d.papel === "dezenas") return v === 0 ? "00" : v + "0";
      if (d.papel === "unidades") return String(v);
      return v === 0 ? "10" : String(v);
    }
    return String(v);
  }
  reproduzir(dados) {
    this.raiz.innerHTML = "";
    // Lance Arcano no 2D (movimento reduzido, sem WebGL): sem clarão; cor violeta e o rótulo.
    const arcano = escolher(ANIMACOES, this.animacao).arcano;
    this.raiz.dataset.animacao = arcano ? "arcano" : "";
    if (arcano) {
      const selo = document.createElement("span");
      selo.className = "mesa-2d-selo";
      selo.textContent = "Lance Arcano";
      this.raiz.appendChild(selo);
    }
    const nos = dados.map((d) => {
      const no = document.createElement("div");
      no.className = "mesa-2d-dado" + (d.destaque ? (d.falha ? " destaque falha" : " destaque") : "") + (d.lado === "inimigo" ? " inimigo" : "");
      no.style.clipPath = FORMA_2D[d.tipo];
      no.dataset.tipo = d.tipo;
      this.raiz.appendChild(no);
      return no;
    });
    const parado = reduzirMovimento();
    // Cartão 105: o número gira o piso do ritmo (Longa 2,8 s; Rápida 0,9 s), dentro da faixa do desenho.
    const duracao = parado ? 0 : duracaoDoLance(this.ritmo)[0] * 1000;
    const inicio = performance.now();
    return new Promise((resolve) => {
      const passo = () => {
        const fim = performance.now() - inicio >= duracao || this.pulou;
        dados.forEach((d, i) => {
          const lados = d.tipo === "d10" ? 10 : Number(d.tipo.slice(1));
          const v = fim ? d.face : (d.tipo === "d10" ? 0 : 1) + Math.floor(Math.random() * lados);
          nos[i].textContent = this.rotulo(d, v);
          nos[i].classList.toggle("rolando", !fim);
        });
        if (fim) {
          this.pulou = false;
          resolve({ ms: Math.round(performance.now() - inicio) });
        } else {
          this.timer = setTimeout(passo, 60);
        }
      };
      passo();
    });
  }
  pular() { this.pulou = true; }
  // Onda 2 (tela cheia): o centro do dado em destaque (ou do primeiro), em fração do contêiner.
  posicaoDoDestaque() {
    const el = this.raiz.querySelector(".mesa-2d-dado.destaque") || this.raiz.querySelector(".mesa-2d-dado");
    if (!el || !el.getBoundingClientRect) return null;
    const r = el.getBoundingClientRect(), c = this.container.getBoundingClientRect();
    if (!c.width || !c.height) return null;
    return { x: (r.left + r.width / 2 - c.left) / c.width, y: (r.top + r.height / 2 - c.top) / c.height };
  }
  limpar() { this.raiz.innerHTML = ""; }
  definirVisual({ animacao } = {}) { if (animacao) this.animacao = animacao; }
  definirRitmo(r) { this.ritmo = r; }
  estatisticas() { return { modo: "2d" }; }
  zerarMedidas() {}
  fechar() {
    clearTimeout(this.timer);
    this.raiz.remove();
  }
}

// --------------------------------------------------------------- abertura
export async function abrirMesa(container, opcoes = {}) {
  // Tabuleiro (cosmético): só a superfície em CSS; os dados e o resultado são os mesmos.
  container.dataset.tabuleiro = opcoes.tabuleiro || "padrao";
  // A textura CC0 do tabuleiro só baixa numa mesa de verdade (jogo ou prévia), não na miniatura.
  container.dataset.textura = "";
  let modo = "2d";
  let mesa;
  let simular = null;
  const qualidade = qualidadeDoAparelho(opcoes.qualidade);
  const quer3d = !opcoes.forcar2d && qualidade !== "2d" && !reduzirMovimento();
  container.dataset.qualidade = quer3d ? qualidade : "2d";
  if (quer3d) {
    try {
      const r3d = await import("./render3d.js");
      if (r3d.suportaWebGL()) {
        const fis = await import("./fisica.js");
        simular = fis.simularLance;
        mesa = new r3d.Mesa3D(container, { ...opcoes, qualidade });
        modo = "3d";
      }
    } catch (erro) {
      console.warn("Mesa 3D indisponível, usando 2D:", erro);
      mesa = null;
    }
  }
  if (!mesa) mesa = new Mesa2D(container, opcoes);

  let ocupada = false;
  return {
    modo,
    // pedidos: [{ tipo: "d20", valor: 17, destaque? }]. Os valores são do servidor.
    // momento: "critico" | "falha" | null, só para o efeito visual (o número não muda).
    async lancar(pedidos, { semente, momento } = {}) {
      if (ocupada) throw new Error("a mesa já está rolando");
      ocupada = true;
      try {
        const fisicos = preparar(pedidos);
        const visiveisNaMesa = fisicos.slice(0, MAX_VISIVEIS);
        let visiveis;
        let ms;
        if (modo === "3d") {
          const sim = simular(visiveisNaMesa, { semente, aspecto: container.clientWidth / Math.max(1, container.clientHeight) });
          if (!sim.confere) throw new Error("conferência visual falhou");
          mesa.zerarMedidas();
          ({ ms } = await mesa.reproduzir(visiveisNaMesa, sim, { momento }));
          avaliarDesempenho(qualidade, mesa.estatisticas());
          visiveis = [...sim.visiveis, ...fisicos.slice(MAX_VISIVEIS).map((d) => d.face)];
        } else {
          ({ ms } = await mesa.reproduzir(visiveisNaMesa));
          visiveis = fisicos.map((d) => d.face);
        }
        return { ms, ocultos: Math.max(0, fisicos.length - MAX_VISIVEIS), dados: resumo(pedidos, fisicos, visiveis) };
      } finally {
        ocupada = false;
      }
    },
    pular: () => mesa.pular(),
    // Onda 2: onde o dado em destaque está ({ x, y } em fração da mesa) ou null; só leitura.
    posicao: () => (typeof mesa.posicaoDoDestaque === "function" ? mesa.posicaoDoDestaque() : null),
    // Tira os dados parados da bandeja (ex.: a iniciativa antes do d20 do ataque).
    limpar: () => mesa.limpar(),
    definirVisual: (v) => mesa.definirVisual(v),
    // Ritmo da rolagem ("normal" | "rapido"): só a velocidade de reprodução muda.
    definirRitmo: (r) => mesa.definirRitmo(r),
    estatisticas: () => ({ modo, ...mesa.estatisticas() }),
    zerarMedidas: () => mesa.zerarMedidas(),
    fechar: () => mesa.fechar(),
  };
}
