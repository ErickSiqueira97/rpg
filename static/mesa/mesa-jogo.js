// Mesa de dados dentro do jogo (histórias e duelos).
//
// Recebe o pedido que o servidor montou (grupos de dados já rolados e resumo mecânico)
// e só encena: o jogador clica no próprio d20; dano, inimigos e perigos rolam sozinhos.
// Nada aqui calcula resultado. Ao terminar, libera a mesa 3D e deixa só o resumo em texto.

import { abrirMesa } from "./mesa.js";

const MAX_POR_LANCE = 12;

function no(tag, classe, texto) {
  const el = document.createElement(tag);
  if (classe) el.className = classe;
  if (texto != null) el.textContent = texto;
  return el;
}

const sinal = (v) => (v >= 0 ? "+" + v : String(v));

// Linha de um cartão: o servidor manda a conta inteira do dano quando há modificador
// ("D6 1 + modificador 2 = 3 contundente"); sem ela, só os dados.
export function textoDoGrupo(g) {
  return `${g.rotulo}: ${g.conta || g.dados.map((d) => `${d.tipo.toUpperCase()} ${d.valor}`).join(", ")}`;
}

// Quem assiste à rolagem de outro jogador (duelos): "Seu ataque" vira "Ataque de <nome>".
const DE_OUTRO = [
  [/^Seu dano \(reação\)$/, (n) => `Dano de ${n} (reação)`],
  [/^Seu ataque$/, (n) => `Ataque de ${n}`],
  [/^Seu dano$/, (n) => `Dano de ${n}`],
  [/^Sua técnica$/, (n) => `Técnica de ${n}`],
  [/^Sua reação(.*)$/, (n, resto) => `Reação de ${n}${resto}`],
  [/^Sua salvaguarda$/, (n) => `Salvaguarda de ${n}`],
];
export function rotuloDeOutro(rotulo, nome) {
  if (!nome) return rotulo;
  for (const [padrao, troca] of DE_OUTRO) {
    const m = padrao.exec(rotulo);
    if (m) return troca(nome, m[1] || "");
  }
  return rotulo;
}

// Junta os grupos em etapas: o d20 do jogador é uma etapa com clique; grupos automáticos
// seguidos do mesmo lado rolam juntos, para não alongar a cena.
// A iniciativa nunca junta: cada lado rola o seu dado sozinho, com o seu rótulo e a sua cor.
export function etapas(grupos) {
  const saida = [];
  for (const g of grupos || []) {
    const clicar = g.quem === "jogador" && g.dados.length > 0 && g.dados.every((d) => d.tipo === "d20");
    const iniciativa = g.quem === "iniciativa";
    const dados = g.dados.map((d) => (g.lado ? { ...d, lado: g.lado } : d));
    const ultima = saida[saida.length - 1];
    if (!clicar && !iniciativa && ultima && !ultima.clicar && ultima.quem === g.quem && ultima.dados.length + g.dados.length <= MAX_POR_LANCE) {
      ultima.grupos.push(g);
      ultima.dados.push(...dados);
      continue;
    }
    saida.push({ clicar, iniciativa, quem: g.quem, grupos: [g], dados });
  }
  return saida;
}

// Explicação da iniciativa só nas primeiras lutas; depois o veredito basta.
const CHAVE_EXPLICOU = "rpg.iniciativaExplicada";
export const LUTAS_COM_EXPLICACAO = 3;
export function deveExplicarIniciativa(armazem = globalThis.localStorage) {
  try {
    return Number(armazem?.getItem(CHAVE_EXPLICOU) || 0) < LUTAS_COM_EXPLICACAO;
  } catch {
    return true;
  }
}
function contarExplicacao(armazem = globalThis.localStorage) {
  try {
    armazem?.setItem(CHAVE_EXPLICOU, String(Number(armazem.getItem(CHAVE_EXPLICOU) || 0) + 1));
  } catch { /* modo privado: explica de novo, sem problema */ }
}

// Texto do resultado mecânico, só com números do motor.
export function linhasDoResumo(r) {
  // Técnica de cura/vigor: o d20 não decide nada, então não há conta a mostrar.
  if (!r || r.efeito) return [];
  const linhas = [];
  const dados = r.dados || [];
  if (dados.length > 1) linhas.push(`D20: ${dados.join(" e ")} (${r.modo}) → ${r.natural}`);
  else linhas.push(`D20: ${r.natural}`);
  for (const m of r.modificadores || []) linhas.push(`${m.rotulo}: ${sinal(m.valor)}`);
  if (r.total != null) linhas.push(`Total: ${r.total}`);
  if (r.cd != null && !r.efeito) linhas.push(`${r.alvo || "CD"}: ${r.cd}`);
  if (r.resultado && !r.efeito) {
    let res = r.resultado === "sucesso" ? (r.alvo === "CA" ? "Acerto" : "Sucesso") : (r.alvo === "CA" ? "Erro" : "Falha");
    if (r.critico) res = "Crítico";
    linhas.push(`Resultado: ${res}`);
  }
  if (r.dano) linhas.push(`Dano: ${r.dano}`);
  return linhas;
}

// Placar do lance: o número que decide (total ou d20), contra o quê, e o veredito em palavra.
// A conta completa continua em linhasDoResumo; o placar só dá a hierarquia para o olho.
export function placarDoResumo(r) {
  if (!r || r.efeito) return null;
  const natural = r.natural ?? (r.dados || [])[0];
  if (natural == null) return null;
  const numero = r.total != null ? r.total : natural;
  let veredito = "";
  let tom = "";
  if (r.resultado) {
    const ataque = r.alvo === "CA";
    if (r.critico) { veredito = "Crítico"; tom = "critico"; }
    else if (r.resultado === "sucesso") { veredito = ataque ? "Acerto" : "Sucesso"; tom = "sucesso"; }
    else { veredito = ataque ? "Erro" : "Falha"; tom = "falha"; }
  }
  const contra = r.cd != null ? `contra ${r.alvo || "CD"} ${r.cd}` : "";
  const dano = r.dano ? `Dano ${r.dano}` : "";
  const d20 = (r.dados || []).length > 1 ? `d20 ${r.dados.join(" e ")} (${r.modo}) → ${natural}` : `d20 ${natural}`;
  return { numero, contra, veredito, tom, dano, d20 };
}

export function explicaResumo(etapa, resumo) {
  if (!resumo || !Array.isArray(resumo.dados)) return false;
  const valores = etapa.dados.map((d) => d.valor);
  return valores.length === resumo.dados.length && valores.every((v, i) => v === resumo.dados[i]);
}

// ---------------------------------------------------------------- sequência
// A rolagem é contada como uma sequência de passos, sempre na mesma ordem que o servidor mandou
// (iniciativa sua, iniciativa do inimigo, quem começa, a ação e o que vier depois). Cada passo
// ganha uma faixa curta na mesa: "Passo 2 de 4 · Seu ataque · d20 + 5" e, ao parar, o valor.

// Ritmo (salvo no perfil): Normal é devagar e pede o clique no seu d20; Rápido rola sozinho,
// com pausas curtas. "Pular" vale só para a rolagem da vez. Nenhum dos dois muda número algum.
export const RITMOS = {
  normal: { nome: "Normal", passo: 900, veredito: 1600, destaque: 1800, clicar: true },
  rapido: { nome: "Rápido", passo: 250, veredito: 600, destaque: 700, clicar: false },
};
export function ritmoValido(r) {
  return r === "rapido" ? "rapido" : "normal";
}

const somaMods = (r) => (r.modificadores || []).reduce((t, m) => t + (Number(m.valor) || 0), 0);
const comEspaco = (v) => (v >= 0 ? `+ ${v}` : `− ${Math.abs(v)}`);

// Fórmula curta do passo, antes de rolar: "d20 + 5" (o modificador vem do resumo do motor),
// "2d20 (vantagem) + 5", "2d6", "d8 + d6".
export function formulaDaEtapa(etapa, resumo) {
  if (resumo && explicaResumo(etapa, resumo) && !resumo.efeito) {
    const n = (resumo.dados || []).length;
    const base = n > 1 ? `${n}d20 (${resumo.modo})` : "d20";
    const mod = somaMods(resumo);
    return mod ? `${base} ${comEspaco(mod)}` : base;
  }
  const contagem = new Map();
  for (const d of etapa.dados) contagem.set(d.tipo, (contagem.get(d.tipo) || 0) + 1);
  return [...contagem].map(([tipo, n]) => (n > 1 ? `${n}${tipo}` : tipo)).join(" + ");
}

// Soma visível do resultado: "17 + 5 = 22". Só quando a conta do motor fecha com o d20 e os
// modificadores que ele mandou; senão mostra só o total (nada é recalculado aqui).
export function somaDoResumo(r) {
  if (!r || r.efeito || r.total == null) return "";
  const natural = r.natural ?? (r.dados || [])[0];
  if (natural == null) return "";
  const mod = somaMods(r);
  if (!mod) return natural === r.total ? `${natural}` : "";
  return natural + mod === r.total ? `${natural} ${comEspaco(mod)} = ${r.total}` : "";
}

// Valor de um grupo para a faixa: a conta do servidor, ou os dados como vieram.
export function valorDoGrupo(g) {
  return g.conta || g.dados.map((d) => String(d.valor)).join(", ");
}

let mesasCriadas = 0;

// host: elemento onde a mesa entra. pedido: { grupos, resumo, iniciativa? } do servidor.
// opcoes.titulo: nome da ação (opcional); opcoes.aoEsperar(bool): avisa quando espera o clique.
// opcoes.ritmo: "normal" | "rapido" (preferência do perfil); opcoes.aoMudarRitmo(r): o jogador
// trocou o ritmo no painel, para salvar no perfil. opcoes.pularAnimacao (antigo) vale como "rapido".
// opcoes.pausas: { passo, veredito, destaque } em ms (testes); opcoes.sinal: AbortSignal que
// encerra a cena na hora (fechar a loja), com os números já na tela.
// Teclado: o painel recebe o foco; Enter lança o d20 pendente; Esc não cancela o teste.
export async function jogarPedido(host, pedido, opcoes = {}) {
  if (!pedido || !pedido.grupos || !pedido.grupos.length) return null;
  if (opcoes.ator) {
    // opcoes.ator: nome de quem rolou, quando não é o próprio jogador.
    pedido = { ...pedido, grupos: pedido.grupos.map((g) => ({ ...g, rotulo: rotuloDeOutro(g.rotulo, opcoes.ator) })) };
  }
  const caixa = no("div", "mesa-jogo");
  caixa.setAttribute("role", "group");
  caixa.tabIndex = -1;
  const idDica = "mesa-jogo-dica-" + ++mesasCriadas;
  const primeiro = pedido.grupos[0];
  caixa.setAttribute("aria-label", "Mesa de dados: " + (opcoes.titulo || primeiro.rotulo));
  const titulo = no("p", "mesa-jogo-titulo", opcoes.titulo || primeiro.rotulo);
  const area = no("div", "mesa-dados");
  // Faixa do passo, logo acima da mesa (sem cobrir os dados): o que rola agora e quanto deu.
  const faixa = no("div", "mesa-faixa");
  faixa.setAttribute("role", "status");
  const faixaPasso = no("span", "mesa-faixa-passo");
  const faixaRotulo = no("span", "mesa-faixa-rotulo");
  const faixaFormula = no("span", "mesa-faixa-formula");
  const faixaValor = no("span", "mesa-faixa-valor");
  faixa.append(faixaPasso, faixaRotulo, faixaFormula, faixaValor);
  faixa.hidden = true;
  const controles = no("div", "mesa-jogo-controles");
  const lancar = no("button", "mesa-jogo-lancar", "Lançar o d20");
  lancar.type = "button";
  lancar.hidden = true;
  lancar.setAttribute("aria-describedby", idDica);
  // "Pular" sempre à vista: encerra a animação desta rolagem e mostra o resultado na hora.
  const pular = no("button", "mesa-jogo-pular", "Pular");
  pular.type = "button";
  pular.title = "Mostra o resultado agora. Os números são os mesmos.";
  // Ritmo: dois botões (Normal / Rápido); a escolha fica salva no perfil.
  const ritmoCaixa = no("div", "mesa-jogo-ritmo");
  ritmoCaixa.setAttribute("role", "group");
  ritmoCaixa.setAttribute("aria-label", "Ritmo da rolagem");
  const botoesRitmo = Object.entries(RITMOS).map(([id, r]) => {
    const b = no("button", "mesa-jogo-ritmo-opcao", r.nome);
    b.type = "button";
    b.dataset.ritmo = id;
    return b;
  });
  ritmoCaixa.append(no("span", "mesa-jogo-ritmo-rotulo", "Ritmo"), ...botoesRitmo);
  const dica = no("p", "mesa-jogo-dica", "Enter lança o dado. O teste não pode ser cancelado.");
  dica.id = idDica;
  dica.hidden = true;
  controles.append(lancar, pular, ritmoCaixa, dica);
  const lista = no("ul", "mesa-jogo-lista");
  const resumo = no("p", "mesa-jogo-resumo");
  resumo.hidden = true;
  resumo.setAttribute("role", "status");
  caixa.append(titulo, faixa, area, controles, lista, resumo);
  host.append(caixa);
  caixa.scrollIntoView({ block: "nearest" });

  let ritmo = ritmoValido(opcoes.ritmo || (opcoes.pularAnimacao ? "rapido" : "normal"));
  const pausa = (qual) => (opcoes.pausas && opcoes.pausas[qual] != null ? opcoes.pausas[qual] : RITMOS[ritmo][qual]);
  let pulando = false;
  let mesa = null;
  // Esperas que o "Pular" encerra na hora.
  const acordar = new Set();
  const esperar = (ms) => (pulando || ms <= 0 ? Promise.resolve() : new Promise((r) => {
    const fim = () => { clearTimeout(t); acordar.delete(fim); r(); };
    const t = setTimeout(fim, ms);
    acordar.add(fim);
  }));
  const pularTudo = () => {
    if (pulando) return;
    pulando = true;
    caixa.dataset.pulando = "true";
    if (mesa) mesa.pular();
    if (!lancar.hidden) lancar.click();
    for (const fim of [...acordar]) fim();
  };
  const marcarRitmo = () => {
    caixa.dataset.ritmo = ritmo;
    for (const b of botoesRitmo) b.setAttribute("aria-pressed", String(b.dataset.ritmo === ritmo));
    if (mesa && mesa.definirRitmo) mesa.definirRitmo(ritmo);
  };
  marcarRitmo();
  for (const b of botoesRitmo) {
    b.addEventListener("click", () => {
      if (b.dataset.ritmo === ritmo) return;
      ritmo = b.dataset.ritmo;
      marcarRitmo();
      if (opcoes.aoMudarRitmo) opcoes.aoMudarRitmo(ritmo);
    });
  }
  pular.addEventListener("click", pularTudo);
  if (opcoes.sinal) {
    if (opcoes.sinal.aborted) pulando = true;
    else opcoes.sinal.addEventListener("abort", pularTudo, { once: true });
  }
  caixa.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      // O teste já foi rolado pelo motor: Esc não fecha nem cancela a mesa.
      event.preventDefault();
      event.stopPropagation();
      return;
    }
    if (event.key === "Enter" && !lancar.hidden && event.target !== pular && !botoesRitmo.includes(event.target)) {
      event.preventDefault();
      lancar.click();
    }
  });

  const mostrarFaixa = ({ passo, rotulo, formula, valor, tom } = {}) => {
    faixa.hidden = false;
    if (passo != null) faixaPasso.textContent = passo;
    if (rotulo != null) faixaRotulo.textContent = rotulo;
    if (formula != null) faixaFormula.textContent = formula;
    if (valor !== undefined) {
      faixaValor.textContent = valor || "";
      faixaValor.hidden = !valor;
    }
    if (tom) faixa.dataset.tom = tom;
    else delete faixa.dataset.tom;
  };

  // Destaque do resultado por cima da mesa: número grande, a soma, contra o quê e o veredito.
  let destaque = null;
  const mostrarDestaque = (placar, soma) => {
    destaque = no("div", "mesa-destaque");
    destaque.dataset.tom = placar.tom || "neutro";
    destaque.setAttribute("aria-hidden", "true"); // o mesmo texto sai no resumo (role=status)
    destaque.append(no("span", "mesa-destaque-numero", String(placar.numero)));
    if (soma && soma !== String(placar.numero)) destaque.append(no("span", "mesa-destaque-soma", soma));
    if (placar.contra) destaque.append(no("span", "mesa-destaque-contra", placar.contra));
    if (placar.veredito) destaque.append(no("span", "mesa-destaque-selo", placar.veredito));
    if (placar.dano) destaque.append(no("span", "mesa-destaque-dano", placar.dano));
    area.append(destaque);
  };
  const tirarDestaque = () => {
    if (destaque) destaque.remove();
    destaque = null;
  };

  const mostrarResumo = () => {
    const linhas = linhasDoResumo(pedido.resumo);
    if (!linhas.length || !resumo.hidden) return null;
    resumo.dataset.resultado = pedido.resumo.critico ? "critico" : pedido.resumo.resultado || "";
    const placar = placarDoResumo(pedido.resumo);
    const soma = somaDoResumo(pedido.resumo);
    if (placar) {
      // Número grande + soma + veredito em selo; a conta inteira fica embaixo, menor.
      const topo = no("span", "mesa-placar");
      topo.append(no("span", "mesa-placar-numero", String(placar.numero)));
      if (soma && soma !== String(placar.numero)) topo.append(no("span", "mesa-placar-soma", soma));
      if (placar.contra) topo.append(no("span", "mesa-placar-contra", placar.contra));
      if (placar.veredito) {
        const selo = no("span", "mesa-placar-selo", placar.veredito);
        selo.dataset.tom = placar.tom;
        topo.append(selo);
      }
      if (placar.dano) topo.append(no("span", "mesa-placar-dano", placar.dano));
      resumo.replaceChildren(topo, no("span", "mesa-placar-conta", linhas.join(" · ")));
    } else {
      resumo.textContent = linhas.join(" · ");
    }
    resumo.hidden = false;
    // O número grande do resultado não pode ficar embaixo do HUD preso no alto (celular):
    // a mesa inteira volta para a vista, com o scroll-margin-top da altura do HUD.
    if (caixa.scrollIntoView) caixa.scrollIntoView({ block: "nearest" });
    return placar ? { placar, soma } : null;
  };

  // Veredito da iniciativa ("Você começa." / "Guardião começa."), com a explicação nas primeiras lutas.
  let vereditoMostrado = false;
  const mostrarVeredito = () => {
    const ini = pedido.iniciativa;
    if (!ini || !ini.veredito || vereditoMostrado) return false;
    vereditoMostrado = true;
    const item = no("li", "mesa-jogo-veredito", ini.veredito);
    item.setAttribute("role", "status");
    lista.append(item);
    if (ini.explicacao && deveExplicarIniciativa(opcoes.armazem)) {
      lista.append(no("li", "mesa-jogo-explica", ini.explicacao));
      contarExplicacao(opcoes.armazem);
    }
    return true;
  };

  try {
    mesa = await (opcoes.abrirMesa || abrirMesa)(area, {
      tabuleiro: opcoes.tabuleiro, aparencia: opcoes.aparencia, animacao: opcoes.animacao, efeito: opcoes.efeito, qualidade: "auto", ritmo,
    });
    caixa.dataset.modo = mesa.modo;
    let resumoMostrado = false;
    const todasEtapas = etapas(pedido.grupos);
    // O veredito da iniciativa conta como um passo próprio, entre os dados dela e a ação.
    const temVeredito = Boolean(pedido.iniciativa && pedido.iniciativa.veredito && todasEtapas.some((e) => e.iniciativa));
    const totalPassos = todasEtapas.length + (temVeredito ? 1 : 0);
    let numeroPasso = 0;
    let indiceEtapa = 0;
    for (const etapa of todasEtapas) {
      numeroPasso += 1;
      const rotuloEtapa = etapa.grupos.map((g) => g.rotulo).join(" + ");
      const explica = etapa.clicar && !resumoMostrado && explicaResumo(etapa, pedido.resumo);
      mostrarFaixa({
        passo: totalPassos > 1 ? `Passo ${numeroPasso} de ${totalPassos}` : "",
        rotulo: rotuloEtapa,
        formula: formulaDaEtapa(etapa, explica ? pedido.resumo : null),
        valor: "",
      });
      faixa.dataset.quem = etapa.iniciativa ? (etapa.dados[0]?.lado || "jogador") : etapa.quem;
      if (etapa.clicar && !pulando && RITMOS[ritmo].clicar && !opcoes.semClique) {
        opcoes.aoEsperar && opcoes.aoEsperar(true);
        lancar.textContent = etapa.dados.length > 1 ? `Lançar os ${etapa.dados.length} d20` : "Lançar o d20";
        caixa.dataset.esperando = "true";
        dica.hidden = false;
        if (caixa.scrollIntoView) caixa.scrollIntoView({ block: "nearest" });
        await esperarClique(lancar);
        delete caixa.dataset.esperando;
        dica.hidden = true;
        opcoes.aoEsperar && opcoes.aoEsperar(false);
      }
      const pedidos = etapa.dados.map((d) => ({
        tipo: d.tipo, valor: d.valor, lado: d.lado || "",
        destaque: d.tipo === "d20" && etapa.quem === "jogador" && (d.valor === 20 || d.valor === 1),
      }));
      const lance = mesa.lancar(pedidos);
      if (pulando) mesa.pular();
      await lance;
      // O resumo do motor explica um d20 do jogador (no ataque múltiplo, o último golpe).
      // Esse grupo não ganha linha própria: o resumo já mostra o dado com a conta.
      for (const g of etapa.grupos) {
        if (explica && linhasDoResumo(pedido.resumo).length) continue;
        const item = no("li", "mesa-jogo-item");
        item.dataset.quem = g.quem;
        item.textContent = textoDoGrupo(g);
        lista.append(item);
      }
      const proxima = todasEtapas[indiceEtapa + 1];
      if (explica) {
        resumoMostrado = true;
        const r = pedido.resumo;
        const natural = r && (r.natural ?? (r.dados || [])[0]);
        mostrarFaixa({ valor: natural != null ? `d20 deu ${natural}` : "" });
        const visto = mostrarResumo();
        if (visto) {
          mostrarFaixa({ tom: visto.placar.tom });
          mostrarDestaque(visto.placar, visto.soma);
          await esperar(pausa("destaque"));
          if (proxima) tirarDestaque();
        }
      } else {
        mostrarFaixa({
          valor: etapa.grupos.length > 1
            ? etapa.grupos.map((g) => `${g.rotulo}: ${valorDoGrupo(g)}`).join(" · ")
            : valorDoGrupo(etapa.grupos[0]),
        });
        if (proxima) await esperar(pausa("passo"));
      }
      if (etapa.iniciativa && !(proxima && proxima.iniciativa)) {
        // Fim da iniciativa: diz quem começa e, se houver mais dados, limpa a mesa antes da ação.
        if (mostrarVeredito()) {
          numeroPasso += 1;
          mostrarFaixa({ passo: `Passo ${numeroPasso} de ${totalPassos}`, rotulo: "Quem começa", formula: "", valor: pedido.iniciativa.veredito });
          faixa.dataset.quem = "veredito";
        }
        if (proxima) {
          await esperar(opcoes.pausaVeredito ?? pausa("veredito"));
          if (mesa.limpar) mesa.limpar();
        }
      }
      indiceEtapa += 1;
    }
    const final = mostrarResumo();
    if (final && !destaque) {
      mostrarDestaque(final.placar, final.soma);
      await esperar(pausa("destaque"));
    }
  } catch (erro) {
    // Sem mesa (módulo não carregou, WebGL caiu): os números continuam na tela em texto.
    console.warn("Mesa de dados indisponível:", erro);
    for (const g of pedido.grupos) {
      lista.append(no("li", "mesa-jogo-item", textoDoGrupo(g)));
      if (g.quem === "iniciativa" && !pedido.grupos.slice(pedido.grupos.indexOf(g) + 1).some((x) => x.quem === "iniciativa")) mostrarVeredito();
    }
    mostrarResumo();
  } finally {
    opcoes.aoEsperar && opcoes.aoEsperar(false);
    if (opcoes.sinal) opcoes.sinal.removeEventListener?.("abort", pularTudo);
    if (mesa) mesa.fechar();
    faixa.remove();
    // O cartão fica com o título da ação de quem rolou primeiro ("Seu ataque"), não com o da
    // última etapa (o ataque do inimigo que veio depois); cada dado segue rotulado na lista.
    titulo.textContent = opcoes.titulo || pedido.grupos[0].rotulo;
    area.remove();
    controles.remove();
    caixa.classList.add("mesa-jogo-fim");
  }
  return caixa;
}

function esperarClique(botao) {
  return new Promise((resolve) => {
    botao.hidden = false;
    botao.disabled = false;
    // Destaque (pulso dourado no CSS) enquanto o teste espera o lance.
    botao.dataset.pendente = "true";
    botao.focus({ preventScroll: true });
    botao.addEventListener("click", () => {
      botao.hidden = true;
      delete botao.dataset.pendente;
      resolve();
    }, { once: true });
  });
}
