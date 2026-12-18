// Antes de entrar numa missão ou num ato (Fase 1d). Carregado sob demanda pelo app.js, no clique (não pesa a
// primeira tela). É só tela: quem decide se a aventura começa é o servidor.
//   avisoDeNivel(nivel, sugerido, missao)  a frase do aviso quando está acima do nível do herói ("" se não está)
//   ocupar(botao, texto, fn)                ação longa: o botão desliga, diz a etapa em que está e volta no fim;
//                                           fn recebe progresso(texto) para trocar a etapa ("Narrando a abertura…")

// missao true: "Esta missão é recomendada"; senão "Este ato é recomendado".
export function avisoDeNivel(nivelHeroi, nivelSugerido, missao) {
  const heroi = Number(nivelHeroi) || 1;
  const sugerido = Number(nivelSugerido) || 0;
  if (!sugerido || heroi >= sugerido) return "";
  return (missao ? "Esta missão é recomendada" : "Este ato é recomendado") + " a partir do nível " + sugerido
    + ", e o seu herói está no nível " + heroi + ". Os inimigos podem ser fortes demais para esse nível.";
}

export async function ocupar(botao, texto, fn) {
  if (!botao) return fn(() => {});
  if (botao.dataset.ocupado === "true") return undefined;
  const rotulo = botao.textContent;
  const desligado = botao.disabled;
  botao.dataset.ocupado = "true";
  botao.setAttribute("aria-busy", "true");
  botao.disabled = true;
  botao.textContent = texto;
  try {
    return await fn((etapa) => { botao.textContent = etapa; });
  } finally {
    botao.dataset.ocupado = "false";
    botao.removeAttribute("aria-busy");
    botao.disabled = desligado;
    botao.textContent = rotulo;
  }
}
