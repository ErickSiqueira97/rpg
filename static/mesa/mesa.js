// API pública da mesa de dados. O jogo chama isto; nada aqui decide resultado.
//
//   const mesa = await abrirMesa(elemento, { aparencia: "padrao" });
//   await mesa.lancar([{ tipo: "d20", valor: 17 }]);   // valor vem do servidor
//   mesa.fechar();
//
// Sem WebGL (ou com "reduzir movimento"), a mesma API mostra cartões 2D.
// three.js e a física só são baixados quando a mesa 3D é aberta pela primeira vez.

import { expandirPedido, valorDeJogo } from "./geometria.js";
import { ANIMACOES, escolher } from "./temas.js";

const MAX_VISIVEIS = 12;

function reduzirMovimento() {
  return typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
}

// Qualidade por aparelho (localStorage; nunca vai para o servidor):
// - "mesaQualidade": escolha do jogador ("auto", "alta", "baixa", "2d");
// - "mesaQualidadeMedida": rebaixamento automático depois de medir lances lentos.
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

export function qualidadeAutomatica() {
  const medida = ler(CHAVE_MEDIDA);
  if (medida === "baixa" || medida === "2d") return medida;
  const nucleos = navigator.hardwareConcurrency || 4;
  const memoria = navigator.deviceMemory || 4;
  const pequena = Math.min(screen.width, screen.height) < 500;
  return nucleos <= 4 || memoria <= 2 || pequena ? "baixa" : "alta";
}

// "auto" respeita a escolha do aparelho; depois a medição; depois o palpite pelo hardware.
export function qualidadeDoAparelho(pedida = "auto") {
  if (pedida && pedida !== "auto") return pedida;
  const escolha = ler(CHAVE_ESCOLHA);
  if (["alta", "baixa", "2d"].includes(escolha)) return escolha;
  return qualidadeAutomatica();
}

// Depois de um lance 3D: se rodou devagar, a próxima mesa abre mais leve (só no modo automático).
export function avaliarDesempenho(qualidade, est) {
  if (ler(CHAVE_ESCOLHA) && ler(CHAVE_ESCOLHA) !== "auto") return;
  if (!est || !est.fpsMedio || (est.quadros || 0) < 30) return;
  if (qualidade === "alta" && est.fpsMedio < 40) gravar(CHAVE_MEDIDA, "baixa");
  else if (qualidade === "baixa" && est.fpsMedio < 20) gravar(CHAVE_MEDIDA, "2d");
}

// Converte pedidos do jogo em dados físicos, preservando a que pedido cada um pertence.
function preparar(pedidos) {
  const fisicos = [];
  pedidos.forEach((p, i) => {
    for (const d of expandirPedido(p)) {
      fisicos.push({ tipo: d.tipo, face: d.face, papel: d.papel, pedido: i, destaque: !!p.destaque, lado: p.lado === "inimigo" ? "inimigo" : "" });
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
      no.className = "mesa-2d-dado" + (d.destaque ? " destaque" : "") + (d.lado === "inimigo" ? " inimigo" : "");
      no.style.clipPath = FORMA_2D[d.tipo];
      no.dataset.tipo = d.tipo;
      this.raiz.appendChild(no);
      return no;
    });
    const parado = reduzirMovimento();
    // Normal: o número gira por 0,7 s, legível; Rápido: um relance.
    const duracao = parado ? 0 : this.ritmo === "rapido" ? 350 : 700;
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
          const sim = simular(visiveisNaMesa, { semente });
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
