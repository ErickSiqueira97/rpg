// Renderizador 3D da mesa (three.js). Só desenha a trajetória que fisica.js já simulou.
// Não renderiza nada quando está parado: o laço só roda durante a animação.

import * as THREE from "../vendor/three-0.170.0.module.min.js";
import { RoomEnvironment } from "../vendor/three-r170-addons/RoomEnvironment.js";
import { modelo, dot, sub, cross, unit } from "./geometria.js";
import { RAIO, limitesDaMesa, PASSO } from "./fisica.js";
import { APARENCIAS, ANIMACOES, EFEITOS, escolher, luminancia, TEXTURAS_DOS_DADOS, AMBIENTE_ALTA, duracaoDoLance } from "./temas.js";

const CELULA = 128;

const COR_INIMIGO = "#ff8a7a";

// O que cada qualidade liga. "baixa" segue o caminho de aparelho fraco (pixel ratio 1, sem
// antialias, low-power, sem sombra nem reflexo). "media" é o celular comum.
export const NIVEIS = {
  alta: { pixel: 2, antialias: true, sombra: 1024, sombraSuave: true, reflexo: true, estudio: true, vidro: true, faiscas: 48, rastro: true, anisotropia: 4 },
  media: { pixel: 1.5, antialias: false, sombra: 512, sombraSuave: false, reflexo: true, estudio: false, vidro: false, faiscas: 20, rastro: true, anisotropia: 2 },
  baixa: { pixel: 1, antialias: false, sombra: 0, sombraSuave: false, reflexo: false, estudio: false, vidro: false, faiscas: 0, rastro: false, anisotropia: 1 },
};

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

// Imagens de textura (uma requisição por URL na página inteira).
const imagens = new Map();
function carregarImagem(url) {
  if (!imagens.has(url)) {
    imagens.set(url, new Promise((ok, falha) => {
      const img = new Image();
      img.decoding = "async";
      img.onload = () => ok(img);
      img.onerror = () => { imagens.delete(url); falha(new Error("textura não carregou: " + url)); };
      img.src = url;
    }));
  }
  return imagens.get(url);
}

function desenharAtlas(m, lay, ap, papel, detalhe = null) {
  const canvas = document.createElement("canvas");
  canvas.width = lay.cols * CELULA;
  canvas.height = lay.rows * CELULA;
  const g = canvas.getContext("2d");
  g.fillStyle = ap.face;
  g.fillRect(0, 0, canvas.width, canvas.height);
  const sublinhar = m.lados >= 8;
  const numeroEscuro = luminancia(ap.numero) < luminancia(ap.face);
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
    if (detalhe) {
      // Veio da pedra por cima do gradiente (luz suave: não muda a cor média da face).
      g.save();
      g.clip();
      g.globalAlpha = 0.55;
      g.globalCompositeOperation = "overlay";
      g.drawImage(detalhe, (i * 37) % 128, (i * 59) % 128, CELULA, CELULA, f.col * CELULA, f.row * CELULA, CELULA, CELULA);
      g.restore();
    }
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
      // Número claro: contorno escuro e grosso (lê melhor na tela pequena). Número escuro: contorno
      // fino, senão o claro do contorno "lava" o número quando a textura reduz no celular.
      g.lineWidth = numeroEscuro ? Math.max(1.5, tam / 16) : Math.max(2.5, tam / 7);
      g.lineJoin = "round";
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

// 1 natural (falha crítica): cor sóbria no pulso do dado, nunca o dourado do crítico.
export const COR_FALHA = "#7a1c1c";
// Quanto os dados podem crescer na tela larga (desktop), sem cortar a mesa nas bordas.
export const ZOOM_DESKTOP = 1.15;

export class Mesa3D {
  constructor(container, opcoes = {}) {
    this.container = container;
    this.qualidade = opcoes.qualidade || "alta";
    this.aparencia = opcoes.aparencia || "padrao";
    this.animacao = opcoes.animacao || "padrao";
    this.efeito = opcoes.efeito || "padrao";
    this.ritmo = opcoes.ritmo || "normal";
    this.geos = new Map();
    this.mats = new Map();
    this.texs = new Map();
    this.dados = [];
    this.raf = 0;
    this.medidas = { quadros: 0, tempoQuadros: 0, piorQuadro: 0 };
    this._montar();
  }

  _montar() {
    const nivel = (this.nivel = NIVEIS[this.qualidade] || NIVEIS.baixa);
    const baixa = this.qualidade === "baixa";
    const renderer = new THREE.WebGLRenderer({ antialias: nivel.antialias, alpha: true, powerPreference: baixa ? "low-power" : "default" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, nivel.pixel));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = nivel.sombra > 0;
    renderer.shadowMap.type = nivel.sombraSuave ? THREE.PCFSoftShadowMap : THREE.PCFShadowMap;
    renderer.domElement.className = "mesa-canvas";
    // Cartão 367: o dado 3D é só para o olho. O número sai na lista do cartão e na região viva da rolagem; o canvas
    // sem nome era um "gráfico" mudo para o leitor de tela.
    renderer.domElement.setAttribute("aria-hidden", "true");
    this.container.appendChild(renderer.domElement);
    this.renderer = renderer;

    const scene = new THREE.Scene();
    // Reflexo: uma sala de estúdio gerada no próprio navegador (RoomEnvironment, zero download),
    // filtrada uma vez pelo PMREM ao abrir a mesa. É o que faz verniz, vidro e obsidiana brilharem.
    this.ambiente = null;
    if (nivel.reflexo) try {
      const pmrem = new THREE.PMREMGenerator(renderer);
      const sala = new RoomEnvironment();
      this.ambiente = pmrem.fromScene(sala, 0.04).texture;
      sala.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
      pmrem.dispose();
      scene.environment = this.ambiente;
      scene.environmentIntensity = 0.25;
    } catch { this.ambiente = null; /* sem reflexo: as luzes abaixo bastam */ }
    if (this.ambiente && nivel.estudio) this._carregarEstudio();
    scene.add(new THREE.HemisphereLight(0xd8ccff, 0x1a1420, this.ambiente ? 0.8 : 1.25));
    const sol = new THREE.DirectionalLight(0xfff1dc, this.ambiente ? 1.8 : 2.1);
    sol.position.set(-6, 18, 8);
    sol.castShadow = nivel.sombra > 0;
    sol.shadow.mapSize.set(nivel.sombra || 512, nivel.sombra || 512);
    Object.assign(sol.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 40 });
    sol.shadow.bias = -0.0015;
    scene.add(sol);
    this.pulso = new THREE.PointLight(0xffffff, 0, 9, 1.6);
    this.pulso.position.set(0, 4, 0);
    scene.add(this.pulso);
    // O chão só recebe sombra; a mesa em si é o fundo CSS do contêiner (barato e tematizável).
    const chao = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ opacity: 0.42 }));
    chao.rotation.x = -Math.PI / 2;
    chao.receiveShadow = true;
    scene.add(chao);
    this.chao = chao;
    this.scene = scene;

    this.camera = new THREE.PerspectiveCamera(34, 1, 0.5, 100);
    this._ajustar();
    this.observador = new ResizeObserver(() => {
      this._ajustar();
      this._desenhar();
    });
    this.observador.observe(this.container);
    // Pré-aquece shaders e texturas fora da animação: evita o tranco no primeiro lance.
    const ocioso = window.requestIdleCallback || ((fn) => setTimeout(fn, 50));
    ocioso(() => this.aquecer());
  }

  // Qualidade alta: troca a sala gerada pelo estúdio fotografado (HDRI CC0 em JPG 1k, ~46 KB).
  _carregarEstudio() {
    new THREE.TextureLoader().load(AMBIENTE_ALTA, (tex) => {
      if (!this.renderer) { tex.dispose(); return; }
      tex.mapping = THREE.EquirectangularReflectionMapping;
      tex.colorSpace = THREE.SRGBColorSpace;
      const pmrem = new THREE.PMREMGenerator(this.renderer);
      const novo = pmrem.fromEquirectangular(tex).texture;
      pmrem.dispose();
      tex.dispose();
      this.ambiente?.dispose();
      this.ambiente = novo;
      this.scene.environment = novo;
      this.scene.environmentIntensity = 0.5;
      this._desenhar();
    }, undefined, () => { /* sem o estúdio: fica a sala gerada */ });
  }

  aquecer() {
    if (!this.renderer || this.raf || this.aquecido) return;
    this.aquecido = true;
    const temp = ["d4", "d6", "d8", "d10", "d12", "d20"].map((tipo) => {
      const { geo, mat } = this._recursos(tipo, "simples");
      const mesh = new THREE.Mesh(geo, mat);
      mesh.castShadow = this.nivel.sombra > 0;
      // Desenhado de verdade (fora do descarte por câmera) e minúsculo: força o driver a terminar
      // o shader e subir a textura agora, não no primeiro quadro do lance.
      mesh.frustumCulled = false;
      mesh.scale.setScalar(0.001);
      mesh.position.set(0, 0.5, 0);
      this.scene.add(mesh);
      this.renderer.initTexture(mat.map);
      return mesh;
    });
    this.renderer.compile(this.scene, this.camera);
    this.renderer.render(this.scene, this.camera);
    // Ler 1 pixel espera a GPU terminar (link dos shaders inclusive): o custo fica aqui, na abertura.
    try {
      const gl = this.renderer.getContext();
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
    } catch { /* sem leitura: segue, no pior caso o primeiro quadro demora */ }
    for (const m of temp) this.scene.remove(m);
    this._desenhar();
  }

  _ajustar(qtd = this.dados.length || 1, lim = null) {
    const w = Math.max(1, this.container.clientWidth), h = Math.max(1, this.container.clientHeight);
    // Redimensionar o canvas realoca o buffer da GPU: só quando o tamanho muda de fato.
    if (w !== this._w || h !== this._h) {
      this.renderer.setSize(w, h, false);
      this._w = w;
      this._h = h;
    }
    this.camera.aspect = w / h;
    // Enquadra a área da mesa inteira, em qualquer proporção de tela.
    // No lance, a bandeja da simulação (a física leu a mesma tela); com dados parados nela, a mesma, em qualquer tela.
    if (lim) this._lim = lim;
    else lim = (this.dados.length && this._lim) || limitesDaMesa(qtd, w / h);
    const meiaAltura = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    const d0 = Math.max((lim.x + 1.2) / (meiaAltura * this.camera.aspect), (lim.z + 1.6) / meiaAltura) * 1.02;
    let dist = d0, alvo = 0.3;
    const por = () => {
      this.camera.position.set(0, dist * 0.94, dist * 0.34 + alvo - 0.3);
      this.camera.lookAt(0, 0, alvo);
      this.camera.updateProjectionMatrix();
      this.camera.updateMatrixWorld();
    };
    // Tela larga (desktop): a mesa sobrava em cima e embaixo e os dados ficavam pequenos. Centra
    // os cantos da mesa (com a altura de um dado) na tela e aproxima até ~94% dela (os dados ficam cerca de 20% maiores).
    // Celular em pé fica como estava.
    if (this.camera.aspect >= 1.25) {
      const v = new THREE.Vector3();
      for (let i = 0; i < 4; i++) {
        por();
        let mx = 0, ymin = Infinity, ymax = -Infinity;
        for (const sx of [-1, 1]) for (const sz of [-1, 1]) for (const y of [0, 2.4]) {
          v.set(sx * lim.x, y, sz * lim.z).project(this.camera);
          mx = Math.max(mx, Math.abs(v.x));
          ymin = Math.min(ymin, v.y);
          ymax = Math.max(ymax, v.y);
        }
        alvo -= ((ymin + ymax) / 2) * dist * meiaAltura;
        dist = Math.min(d0, Math.max(d0 / ZOOM_DESKTOP, dist * Math.max((ymax - ymin) / 2, mx) / 0.94));
      }
    }
    por();
  }

  _recursos(tipo, papel, destaque = false, lado = "") {
    const m = modelo(tipo);
    if (!this.geos.has(tipo)) {
      const lay = layout(m);
      this.geos.set(tipo, { geo: geometria(m, lay), lay });
    }
    // Material compartilhado (sem clone por dado): o destaque tem o seu, porque o pulso é dele.
    const chave = `${tipo}|${papel}|${this.aparencia}|${destaque ? 1 : 0}|${lado}`;
    if (!this.mats.has(chave)) {
      const ap = escolher(APARENCIAS, this.aparencia);
      const chaveTex = `${tipo}|${papel}|${this.aparencia}`;
      if (!this.texs.has(chaveTex)) {
        const lay = this.geos.get(tipo).lay;
        const t = new THREE.CanvasTexture(desenharAtlas(m, lay, ap, papel));
        t.colorSpace = THREE.SRGBColorSpace;
        t.anisotropy = this.nivel.anisotropia;
        this.texs.set(chaveTex, t);
        const url = ap.textura && TEXTURAS_DOS_DADOS[ap.textura];
        if (url) {
          // A face lisa aparece já; a textura entra quando chega (e fica no cache do navegador).
          const aparencia = this.aparencia;
          carregarImagem(url).then((img) => {
            if (!this.renderer || this.aparencia !== aparencia || this.texs.get(chaveTex) !== t) return;
            t.image = desenharAtlas(m, lay, ap, papel, img);
            t.needsUpdate = true;
            this._desenhar();
          }, () => { /* sem textura: segue com a face lisa */ });
        }
      }
      const tex = this.texs.get(chaveTex);
      const fis = ap.fisico;
      const base = {
        map: tex,
        roughness: ap.rugosidade,
        metalness: ap.metal,
        transparent: ap.opacidade < 1,
        opacity: ap.opacidade,
        emissive: new THREE.Color(ap.emissivo || "#000000"),
        // Dado do inimigo: a mesma aparência tingida de vermelho, para não confundir com o seu.
        color: new THREE.Color(lado === "inimigo" ? COR_INIMIGO : "#ffffff"),
        flatShading: true,
      };
      let mat;
      if (fis) {
        // Material físico só onde muda o visual: verniz (clearcoat), vidro (transmissão, IOR).
        // A transmissão pede um passe extra de render: só na qualidade alta.
        const vidro = fis.transmissao && this.nivel.vidro;
        mat = new THREE.MeshPhysicalMaterial({
          ...base,
          clearcoat: fis.verniz || 0,
          clearcoatRoughness: fis.vernizRugosidade ?? 0.1,
          ior: fis.ior ?? 1.5,
          envMapIntensity: fis.reflexo ?? 1,
          // Vidro com transmissão (alta): as faces de trás aparecem através das da frente. Sem ela,
          // só a frente, para o número de trás (espelhado) não competir com o de cima.
          side: fis.transmissao && this.nivel.vidro ? THREE.DoubleSide : THREE.FrontSide,
        });
        // Qualidade sem reflexo do ambiente: quem pede (Obsidiana) ganha um reflexo mínimo em canvas,
        // só no próprio material (128×64, sem arquivo e sem RoomEnvironment).
        if (!this.nivel.reflexo && ap.brilhoSemAmbiente) {
          mat.envMap = this._reflexoMinimo();
          mat.envMapIntensity = ap.brilhoSemAmbiente.reflexo;
          mat.roughness = ap.brilhoSemAmbiente.rugosidade;
        }
        if (vidro) {
          Object.assign(mat, { transmission: fis.transmissao, thickness: fis.espessura || 0.5, transparent: false, opacity: 1 });
          mat.attenuationColor.set(fis.atenuacao || "#ffffff");
          mat.attenuationDistance = 6;
        }
      } else {
        mat = new THREE.MeshStandardMaterial(base);
      }
      this.mats.set(chave, mat);
    }
    return { geo: this.geos.get(tipo).geo, mat: this.mats.get(chave) };
  }

  // Reflexo barato para a qualidade baixa: um "estúdio" em gradiente (teto claro, uma faixa de
  // janela, chão escuro), suficiente para as facetas de uma pedra escura e lisa brilharem.
  _reflexoMinimo() {
    if (!this._reflexoBaixa) {
      const c = document.createElement("canvas");
      c.width = 128;
      c.height = 64;
      const g = c.getContext("2d");
      const grad = g.createLinearGradient(0, 0, 0, 64);
      // Tons quentes da paleta: --fixo-noite, breu a 75% e a 35% sobre o preto, --fixo-breu.
      grad.addColorStop(0, "#1d160d");
      grad.addColorStop(0.42, "#0e0a06");
      grad.addColorStop(0.5, "#120d08");
      grad.addColorStop(1, "#060503");
      g.fillStyle = grad;
      g.fillRect(0, 0, 128, 64);
      // Janelas em degradê: a faceta que as reflete ganha um brilho que corre, não um cinza chapado.
      for (const [x, y, w, h] of [[14, 4, 10, 18], [28, 4, 10, 18], [78, 8, 16, 8]]) {
        const j = g.createLinearGradient(x, y, x + w, y + h);
        j.addColorStop(0, "rgba(255,246,230,1)");
        j.addColorStop(0.5, "rgba(255,246,230,0.25)");
        j.addColorStop(1, "rgba(255,246,230,0)");
        g.fillStyle = j;
        g.fillRect(x, y, w, h);
      }
      const t = new THREE.CanvasTexture(c);
      t.mapping = THREE.EquirectangularReflectionMapping;
      t.colorSpace = THREE.SRGBColorSpace;
      this._reflexoBaixa = t;
    }
    return this._reflexoBaixa;
  }

  // Arestas acesas (aparências com "arestas", como o Cristal): linhas finas e claras, baratas.
  _vestir(mesh, tipo) {
    const ap = escolher(APARENCIAS, this.aparencia);
    if (!ap.arestas) return;
    if (!this._arestas) this._arestas = new Map();
    if (!this._arestas.has(tipo)) this._arestas.set(tipo, new THREE.EdgesGeometry(mesh.geometry, 1));
    if (!this._matArestas || this._matArestas.userData.cor !== ap.arestas) {
      this._matArestas?.dispose();
      this._matArestas = new THREE.LineBasicMaterial({ color: ap.arestas, transparent: true, opacity: 0.75 });
      this._matArestas.userData.cor = ap.arestas;
    }
    const linhas = new THREE.LineSegments(this._arestas.get(tipo), this._matArestas);
    linhas.scale.setScalar(1.004);
    mesh.add(linhas);
  }

  // Troca de cosmético: libera só as texturas antigas; geometrias continuam no cache.
  definirVisual({ aparencia, animacao, efeito } = {}) {
    if (aparencia && aparencia !== this.aparencia) {
      this.aparencia = aparencia;
      this._liberarMateriais();
      this.aquecido = false;
      for (const d of this.dados) d.mesh.material = this._recursos(d.tipo, d.papel, d.destaque, d.lado).mat;
      this._desenhar();
    }
    if (animacao) this.animacao = animacao;
    if (efeito) this.efeito = efeito;
  }

  _liberarMateriais() {
    for (const mat of this.mats.values()) mat.dispose();
    for (const tex of this.texs.values()) tex.dispose();
    this.mats.clear();
    this.texs.clear();
  }

  _limpar() {
    this._limparArcano();
    this._limparFaiscas();
    for (const d of this.dados) this.scene.remove(d.grupo);
    this.dados = [];
  }

  limpar() {
    this._limpar();
    this._desenhar();
  }

  // dados: [{ tipo, face, papel, destaque }], sim: retorno de simularLance.
  // opcoes.momento: "critico" | "falha" | null (20 ou 1 natural do seu d20, decidido pelo servidor).
  reproduzir(dados, sim, opcoes = {}) {
    cancelAnimationFrame(this.raf);
    this.raf = 0;
    // O pulso do lance anterior pode ainda estar correndo: deixa luz e materiais no estado final.
    if (this._finalizar) this._finalizar();
    this.aquecer(); // se o lance veio antes do ocioso, o custo fica antes da animação, não no meio
    this._limpar();
    this._ajustar(dados.length, sim.limites);
    this.dados = dados.map((d, i) => {
      const { geo, mat } = this._recursos(d.tipo, d.papel, d.destaque, d.lado);
      const mesh = new THREE.Mesh(geo, mat);
      mesh.castShadow = this.nivel.sombra > 0;
      this._vestir(mesh, d.tipo);
      const [x, y, z, w] = sim.simetrias[i];
      mesh.quaternion.set(x, y, z, w);
      const grupo = new THREE.Group();
      grupo.add(mesh);
      this.scene.add(grupo);
      return { ...d, mesh, grupo, quadros: sim.quadros[i] };
    });
    // Teto de duração: lance raro e longo é acelerado para não atrasar a narrativa.
    // Ritmo Rápido (perfil): a mesma trajetória, reproduzida mais depressa e com teto menor.
    const anim = escolher(ANIMACOES, this.animacao);
    // Cartão 105 (desenho da Missão 19): o lance dura Longa 2,8–3,6 s e Rápida 0,9–1,4 s, sem contar o resultado à
    // vista (o Arcano ganha um pouco mais no teto, para o rastro aparecer).
    const rapido = this.ritmo === "rapido";
    const [piso, teto] = duracaoDoLance(this.ritmo, anim.tetoExtra);
    // Crítico: câmera lenta leve no fim do lance (o último quinto do trajeto a 45%) e faíscas
    // ao parar. Só na Longa: a Rápida e o Pular vão direto ao resultado. A câmera lenta cabe dentro da faixa.
    const critico = opcoes.momento === "critico" && !rapido;
    const LENTO = 0.45, esticar = critico ? 0.8 + 0.2 / LENTO : 1;
    const trajeto = (sim.passos - 1) * PASSO;
    const vel = Math.min(Math.max(anim.velocidade * (rapido ? 1.8 : 1), (trajeto * esticar) / teto), (trajeto * esticar) / piso);
    const arcano = anim.arcano ? this._prepararArcano(anim) : null;
    const ef = escolher(EFEITOS, this.efeito);
    const totalSim = trajeto / vel;
    const corte = totalSim * 0.8;
    const total = critico ? corte + (totalSim - corte) / LENTO : totalSim;
    const tempoSim = (t) => (critico && t > corte ? Math.min(totalSim, corte + (t - corte) * LENTO) : Math.min(t, totalSim));
    const faiscas = critico && this.nivel.faiscas ? this._prepararFaiscas(this.nivel.faiscas) : null;
    const DUR_FAISCAS = 1.0;
    const fimDaCena = Math.max(ef.duracao, faiscas ? DUR_FAISCAS : 0);
    let inicio = 0;
    let anterior = 0;
    const qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
    return new Promise((resolveFinal) => {
      // O lance "termina" quando os dados param: o pulso de luz depois disso corre junto com a
      // pausa em que o valor fica na tela (não soma tempo à cena).
      let resolvido = false;
      this._finalizar = () => {
        this._finalizar = null;
        for (const d of this.dados) d.mesh.material.emissiveIntensity = d.destaque && ef.duracao ? 0.25 : 1;
        this.pulso.intensity = 0;
        if (arcano) this._quadroArcano(arcano, Infinity, total, sim.passos - 1);
        if (faiscas) this._limparFaiscas();
      };
      const resolve = (v) => { if (!resolvido) { resolvido = true; resolveFinal(v); } };
      this._terminar = () => { this._pularPara = true; };
      this._pularPara = false;
      const quadro = (agora) => {
        const dt = agora - anterior;
        anterior = agora;
        if (dt > 0 && agora !== inicio) {
          this.medidas.quadros++;
          this.medidas.tempoQuadros += dt;
          this.medidas.piorQuadro = Math.max(this.medidas.piorQuadro, dt);
        }
        let t = (agora - inicio) / 1000;
        if (this._pularPara) t = total + fimDaCena;
        const f = Math.min(tempoSim(t) * vel / PASSO, sim.passos - 1);
        const i0 = Math.floor(f), i1 = Math.min(i0 + 1, sim.passos - 1), a = f - i0;
        for (const d of this.dados) {
          const q = d.quadros, o0 = i0 * 7, o1 = i1 * 7;
          d.grupo.position.set(
            q[o0] + (q[o1] - q[o0]) * a, q[o0 + 1] + (q[o1 + 1] - q[o0 + 1]) * a, q[o0 + 2] + (q[o1 + 2] - q[o0 + 2]) * a,
          );
          qa.set(q[o0 + 3], q[o0 + 4], q[o0 + 5], q[o0 + 6]);
          qb.set(q[o1 + 3], q[o1 + 4], q[o1 + 5], q[o1 + 6]);
          d.grupo.quaternion.slerpQuaternions(qa, qb, a);
          // Entrada "surgir" (cosmético): o dado cresce de um lampejo nos primeiros 0,3 s.
          if (anim.entrada === "surgir") {
            const k = Math.min(1, t / 0.3);
            const e = 1 + 2.2 * Math.pow(k - 1, 3) + 1.2 * Math.pow(k - 1, 2);
            d.grupo.scale.setScalar(Math.max(0.05, k >= 1 ? 1 : e));
          } else if (d.grupo.scale.x !== 1) {
            d.grupo.scale.setScalar(1);
          }
        }
        // Pulso ao parar: só luz, discreto; mais forte no 20/1 natural.
        const pos = t - total;
        const ap = escolher(APARENCIAS, this.aparencia);
        if (pos > 0 && ef.duracao > 0 && pos < ef.duracao) {
          const k = Math.sin((pos / ef.duracao) * Math.PI);
          for (const d of this.dados) {
            const cor = d.destaque ? (d.falha ? COR_FALHA : ap.brilho) : (ap.emissivo || "#000000");
            d.mesh.material.emissive.set(cor);
            d.mesh.material.emissiveIntensity = d.destaque ? 0.25 + k * ef.intensidade * (d.falha ? 0.5 : 1) : 1;
          }
          // Só falhas em destaque: luz vermelho-escura e fraca; havendo um 20, o dourado vence.
          const soFalha = this.dados.some((d) => d.destaque) && this.dados.every((d) => !d.destaque || d.falha);
          this.pulso.color.set(soFalha ? COR_FALHA : ap.brilho);
          this.pulso.intensity = k * ef.intensidade * (soFalha ? 14 : 40);
        } else {
          this.pulso.intensity = 0;
        }
        if (arcano) this._quadroArcano(arcano, t, total, f);
        if (faiscas) this._quadroFaiscas(faiscas, pos, DUR_FAISCAS);
        this.renderer.render(this.scene, this.camera);
        if (t >= total) resolve({ ms: Math.round(performance.now() - inicio) });
        if (t < total + fimDaCena) {
          this.raf = requestAnimationFrame(quadro);
        } else {
          this._finalizar();
          this.renderer.render(this.scene, this.camera);
          this.raf = 0;
          resolve({ ms: Math.round(performance.now() - inicio) });
        }
      };
      // Dois quadros com a mesa vazia antes do movimento: se o navegador demorar para
      // apresentar o canvas (acontece no primeiro uso), a espera cai aqui, não no meio do lance.
      const comecar = (agora) => {
        inicio = agora;
        anterior = agora;
        for (const d of this.dados) d.grupo.visible = true;
        quadro(agora);
      };
      for (const d of this.dados) d.grupo.visible = false;
      this.renderer.render(this.scene, this.camera);
      this.raf = requestAnimationFrame(() => {
        this.renderer.render(this.scene, this.camera);
        this.raf = requestAnimationFrame(comecar);
      });
    });
  }

  pular() {
    if (this._terminar) this._terminar();
  }

  // Onda 2 (tela cheia): onde o dado em destaque (20 ou 1 do seu d20; sem ele, o primeiro) está na tela, em fração do
  // contêiner (0 a 1). Só leitura: o anel do crítico se centra nele.
  posicaoDoDestaque() {
    const d = this.dados.find((x) => x.destaque) || this.dados[0];
    if (!d || !d.grupo) return null;
    const v = d.grupo.position.clone().project(this.camera);
    return { x: (v.x + 1) / 2, y: (1 - v.y) / 2 };
  }

  // ---- Crítico: brilho dourado e faíscas saindo do dado em destaque (fora da qualidade baixa).
  // Só núcleo: Points com textura de gradiente e um Sprite aditivo (substitui o bloom).
  _texturaBrilho() {
    if (!this._brilho) {
      const c = document.createElement("canvas");
      c.width = c.height = 64;
      const g = c.getContext("2d");
      const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      grad.addColorStop(0, "rgba(255,255,255,1)");
      grad.addColorStop(0.35, "rgba(255,255,255,0.45)");
      grad.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = grad;
      g.fillRect(0, 0, 64, 64);
      this._brilho = new THREE.CanvasTexture(c);
    }
    return this._brilho;
  }

  _prepararFaiscas(N = 48) {
    const alvo = this.dados.find((d) => d.destaque) || this.dados[0];
    if (!alvo) return null;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(N * 3), 3));
    const cor = new THREE.Color("#ffd27a");
    const mat = new THREE.PointsMaterial({ size: 0.55, map: this._texturaBrilho(), color: cor, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
    const pontos = new THREE.Points(geo, mat);
    pontos.frustumCulled = false;
    pontos.visible = false;
    // Velocidades fixas por faísca (determinísticas: nada aqui depende do resultado).
    const vel = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) {
      const a = (i / N) * Math.PI * 2 * 3.7, sobe = 0.55 + ((i * 37) % 11) / 11;
      const r = 2.2 + ((i * 53) % 7) / 3;
      vel.set([Math.cos(a) * r, 4 + sobe * 3.2, Math.sin(a) * r], i * 3);
    }
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: this._texturaBrilho(), color: cor, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false }));
    halo.renderOrder = 10;
    halo.visible = false;
    this.scene.add(pontos, halo);
    this._faiscas = { pontos, halo, vel, alvo, N };
    return this._faiscas;
  }

  _quadroFaiscas(fx, pos, dur) {
    if (pos <= 0 || pos >= dur) {
      fx.pontos.visible = fx.halo.visible = false;
      return;
    }
    const o = fx.alvo.grupo.position;
    const arr = fx.pontos.geometry.attributes.position;
    for (let i = 0; i < fx.N; i++) {
      const vx = fx.vel[i * 3], vy = fx.vel[i * 3 + 1], vz = fx.vel[i * 3 + 2];
      arr.setXYZ(i, o.x + vx * pos, Math.max(0.1, o.y + vy * pos - 4.9 * pos * pos), o.z + vz * pos);
    }
    arr.needsUpdate = true;
    const k = 1 - pos / dur;
    fx.pontos.visible = true;
    fx.pontos.material.opacity = Math.min(1, k * 1.6);
    // Brilho: acende rápido e apaga em 0,6 s.
    const b = pos < 0.6 ? Math.sin((pos / 0.6) * Math.PI) : 0;
    fx.halo.visible = b > 0;
    fx.halo.material.opacity = b * 0.85;
    fx.halo.position.set(o.x, o.y + 0.4, o.z);
    fx.halo.scale.setScalar(3 + 3 * b);
  }

  _limparFaiscas() {
    const fx = this._faiscas;
    if (!fx) return;
    this.scene.remove(fx.pontos, fx.halo);
    fx.pontos.geometry.dispose();
    fx.pontos.material.dispose();
    fx.halo.material.dispose();
    this._faiscas = null;
  }

  // ---- Lance Arcano (cosmético): arestas acesas, halo, um clarão único e rastro curto.
  // Só recursos do núcleo: LineSegments, MeshBasicMaterial aditivo, PointLight e Points.
  _prepararArcano(anim) {
    const cor = new THREE.Color(anim.cor || "#a98bff");
    if (!this.arc) {
      this.arc = {
        arestas: new Map(),
        matAresta: new THREE.LineBasicMaterial({ color: cor, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false }),
        matHalo: new THREE.MeshBasicMaterial({ color: cor, transparent: true, opacity: 0.12, side: THREE.BackSide, blending: THREE.AdditiveBlending, depthWrite: false }),
      };
    }
    const arc = this.arc;
    for (const d of this.dados) {
      if (!arc.arestas.has(d.tipo)) arc.arestas.set(d.tipo, new THREE.EdgesGeometry(d.mesh.geometry, 1));
      const linhas = new THREE.LineSegments(arc.arestas.get(d.tipo), arc.matAresta);
      linhas.scale.setScalar(1.005);
      const halo = new THREE.Mesh(d.mesh.geometry, arc.matHalo);
      halo.scale.setScalar(1.14);
      d.mesh.add(linhas, halo);
    }
    // Textura de brilho (gradiente radial em canvas): serve ao clarão e ao rastro.
    {
      if (!arc.brilho) {
        const c = document.createElement("canvas");
        c.width = c.height = 64;
        const g = c.getContext("2d");
        const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
        grad.addColorStop(0, "rgba(255,255,255,1)");
        grad.addColorStop(0.35, "rgba(255,255,255,0.45)");
        grad.addColorStop(1, "rgba(255,255,255,0)");
        g.fillStyle = grad;
        g.fillRect(0, 0, 64, 64);
        arc.brilho = new THREE.CanvasTexture(c);
      }
    }
    // Clarão: um sprite aditivo grande que acende e apaga uma vez no arremesso (0,25 s).
    if (!arc.clarao) {
      arc.clarao = new THREE.Sprite(new THREE.SpriteMaterial({ map: arc.brilho, color: cor, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false }));
      arc.clarao.renderOrder = 10;
    }
    this.scene.add(arc.clarao);
    // Rastro: poucos pontos por dado, seguindo a trajetória já simulada (sai na qualidade baixa).
    const N = 6;
    let rastro = null;
    if (this.nivel.rastro) {
      const n = this.dados.length * N;
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 3), 3));
      const cores = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) {
        const k = 1 - (i % N) / N; // o ponto mais novo é o mais forte (aditivo: escuro = transparente)
        cores.set([cor.r * k, cor.g * k, cor.b * k], i * 3);
      }
      geo.setAttribute("color", new THREE.BufferAttribute(cores, 3));
      const mat = new THREE.PointsMaterial({ size: 1.1, map: arc.brilho, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
      rastro = new THREE.Points(geo, mat);
      rastro.frustumCulled = false;
      this.scene.add(rastro);
    }
    this.pulso.position.set(0, 4, 0);
    return { cor, N, rastro };
  }

  _quadroArcano(arc, t, total, f) {
    // Clarão único de 0,25 s no arremesso (seno: sobe e desce uma vez, sem piscar).
    const CLARAO = 0.25;
    const k = t >= 0 && t < CLARAO ? Math.sin((t / CLARAO) * Math.PI) : 0;
    const parado = t >= total;
    this.arc.matAresta.opacity = parado ? 0.35 : 0.45 + 0.55 * k;
    this.arc.matHalo.opacity = parado ? 0.08 : 0.12 + 0.5 * k;
    if (k > 0) {
      this.pulso.color.copy(arc.cor);
      this.pulso.intensity = k * 70;
    }
    // O clarão nasce onde os dados estão e cresce enquanto apaga.
    const clarao = this.arc.clarao;
    clarao.material.opacity = k * 0.95;
    clarao.visible = k > 0;
    if (k > 0 && this.dados.length) {
      let x = 0, y = 0, z = 0;
      for (const d of this.dados) { x += d.grupo.position.x; y += d.grupo.position.y; z += d.grupo.position.z; }
      const n = this.dados.length;
      clarao.position.set(x / n, y / n + 0.5, z / n);
      clarao.scale.setScalar(4 + 7 * Math.min(1, t / CLARAO));
    }
    if (arc.rastro) {
      arc.rastro.visible = !parado;
      if (!parado) {
        const pos = arc.rastro.geometry.attributes.position;
        const i0 = Math.floor(f);
        this.dados.forEach((d, di) => {
          for (let j = 0; j < arc.N; j++) {
            const o = Math.max(0, i0 - j * 3) * 7;
            pos.setXYZ(di * arc.N + j, d.quadros[o], d.quadros[o + 1], d.quadros[o + 2]);
          }
        });
        pos.needsUpdate = true;
      }
    }
  }

  _limparArcano() {
    if (!this.arc) return;
    for (const d of this.dados) d.mesh.clear();
    if (this.arc.clarao) this.scene.remove(this.arc.clarao);
    const r = this.scene.children.filter((c) => c.isPoints);
    for (const p of r) {
      this.scene.remove(p);
      p.geometry.dispose();
      p.material.dispose();
    }
  }

  definirRitmo(r) {
    this.ritmo = r;
  }

  _desenhar() {
    if (!this.raf && this.renderer) this.renderer.render(this.scene, this.camera);
  }

  estatisticas() {
    const mem = this.renderer ? this.renderer.info.memory : { geometries: 0, textures: 0 };
    const q = this.medidas.quadros;
    return {
      geometrias: mem.geometries, texturas: mem.textures, programas: this.renderer?.info.programs?.length || 0,
      quadros: q, fpsMedio: q ? +(1000 / (this.medidas.tempoQuadros / q)).toFixed(1) : null, piorQuadroMs: +this.medidas.piorQuadro.toFixed(1),
    };
  }

  zerarMedidas() {
    this.medidas = { quadros: 0, tempoQuadros: 0, piorQuadro: 0 };
  }

  // Libera tudo: nada fica na GPU nem rodando depois de fechar.
  fechar() {
    cancelAnimationFrame(this.raf);
    this.raf = 0;
    this.observador?.disconnect();
    this._limpar();
    if (this.arc) {
      for (const g of this.arc.arestas.values()) g.dispose();
      this.arc.matAresta.dispose();
      this.arc.matHalo.dispose();
      this.arc.brilho?.dispose();
      this.arc.clarao?.material.dispose();
      this.arc = null;
    }
    for (const { geo } of this.geos.values()) geo.dispose();
    this._brilho?.dispose();
    this._reflexoBaixa?.dispose();
    this._reflexoBaixa = null;
    if (this._arestas) for (const g of this._arestas.values()) g.dispose();
    this._matArestas?.dispose();
    this._liberarMateriais();
    this.geos.clear();
    this.chao.geometry.dispose();
    this.chao.material.dispose();
    this.ambiente?.dispose();
    this.scene.environment = null;
    this.renderer.dispose();
    this.renderer.forceContextLoss();
    this.renderer.domElement.remove();
    this.renderer = null;
  }
}

