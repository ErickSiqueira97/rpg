# Cartão 307: tela da Missão, a narração ganha a tela

Cadeira: Conta 2. Branch `caju/cartao307-missao`, base `ssh/main` `ef34f306` (já com o #686, cartão 105). PR #714 (draft).
Brief: `~/workspace/orquestracao-claude/prompt-307-missao-narracao.md`. Print do Erick (Android, 29/12 10:16, "Ponte
de gelo da Garganta Branca"): objetivo ~30% da tela, "Ir:" ~30%, narração espremida.

## Decisão do Erick (não redesenhar)

1. Objetivo, título e linha do local saem da tela principal; moram no painel **Missão** (texto completo) e como registro
   da missão ativa no **Diário**.
2. "Ir: ..." viram UM recolhível fechado por padrão. Escolhas da cena e "O que você faz?" seguem à vista.
3. Narração ≥ ~50% da altura útil, nas 3 réguas.

## O que mudou

- `hud-missao.css`: `.cena-objetivo` some da tela principal (o #686 já tirava `.cena-local`). O toque-no-objetivo do
  #686 (`hud-missao.js`) saiu junto: não há mais o que tocar.
- `gravura.css`: o painel Missão deixa de esconder `#objetivo` e `#painel-local` (a regra "o painel não repete o que a
  cena mostra" escondia o objetivo inteiro: no solo, o toque do #686 abria a aba Missão SEM o objetivo).
- `index.html` + `app.js`: título da missão no alto da aba Missão (`#painel-missao-titulo`) e "Missão ativa" (título +
  objetivo) no alto do Diário, preenchidos por `preencherMissaoAtiva` nos dois pontos que já escreviam o `#objetivo`
  (abrir a missão e cada resposta do servidor). `linhaDoLocal` é a linha da cena (local · momento · procurado ·
  Runas), agora também no "Você está em:" do painel — nada da linha antiga se perde.
- `app.js` (`atualizarViagens`): os "Ir:" entram num `<details class="atalhos-ir">` "Ir para (N)", fechado por padrão;
  "Seguir" e "Seguir viagem" (navio) ficam à vista. Viajar fecha o recolhível; aberto, ele rola para a vista dentro da
  bandeja (no 360 ela rola por dentro desde o #686). Os de dentro não contam para as 2 colunas do computador.
- Testes JS: o DOM falso do `sugestao-um-clique` ganhou `closest()`; o do `entrada-saguao` conhece o
  `preencherMissaoAtiva` (stub como o `preencherPainel`). Nenhuma asserção mudou.

## Medidas (servidor falso, headless 1243, 2D; a cena do print injetada pelo caminho do "done": objetivo de 4 linhas, local com momento e Runas, 2 escolhas da cena + "Seguir" + 4 "Ir:")

"Abaixo da fileira" = altura da janela menos HUD e fileira Missão/Mochila/Árvore/Diário (onde narração, objetivo e
escolhas disputam espaço). Narração = do fim da fileira (ou da cena) até o alto da bandeja.

| Régua | Narração antes | Narração depois | % abaixo da fileira (antes → depois) | % abaixo do HUD (antes → depois) | Objetivo | Escolhas à vista |
|---|---|---|---|---|---|---|
| 360×640 | 218 px | 246 px | 42% → **47%** | 37% → 42% | 28 → 0 | 7 (rolando) → 3 + "Ir para (4)" |
| 412×892 | 462 px | 490 px | 60% → **64%** | 56% → 59% | 28 → 0 | 7 (rolando) → 3 + "Ir para (4)" |
| 1366×768 | 333 px | 387 px | 51% → **60%** | 48% → 55% | 28 → 0 | 7 → 3 + "Ir para (4)" |

- No celular a bandeja já parava em 210 px desde o #686 (os "Ir:" rolavam escondidos dentro dela). O ganho de altura
  ali é a linha do objetivo; o resto é que as escolhas da cena ficam todas à vista, sem rolar a bandeja.
- **360 fica em 47%, abaixo da régua de ~50%** com 3 escolhas + o recolhível (3×48 + 44 + respiros). Para passar, só
  mexendo no que a decisão manteve à vista (escolhas de 48 px do #686, o "Seguir"): fica para o Erick.
- Vaza 0 nas 3. Prints: `~/workspace/orquestracao-claude/307-tmp/prints/` (`antes-*`, `depois-*`, `*-ir-aberto`,
  `*-missao`, `*-diario`, `jogada-*`).

## Prova jogada no 360 (`307-tmp/jogada.mjs`, UI real, servidor falso): 30/30

Abertura → 3 turnos pelo campo (um pediu teste: palco da rolagem do #686 abriu, "Lançar o d20", fechou) → "Investigar o
farol →" (Seguir) → "Ir para (1)" aberto, "Ir: Cais de Véspera" à vista, viagem → aba Missão → turno que fecha a
missão (mundo 3/3 gravado no banco, o caminho do save preso de `test_mundo_ja_preso_em_tres_de_tres`) → "Missão
concluída", aba Missão com "Objetivo cumprido: ...". Depois de cada resposta: objetivo e local fora da tela, "Ir para"
fechado, aba Missão com título e objetivo inteiros (232 letras), Diário com a missão ativa.

## Gates locais (`b614d40d`+, TMPDIR fora do tmpfs)

- `node --check` app.js e hud-missao.js; JS 540/540; ruff 0; catraca 0; pytest focado (139 arquivos que citam os
  estáticos mexidos) 1742 ok, 18 pulados; anti-IA: nenhum arquivo piorou (gravura 1=1, hud-missao 25=25).
- Checadores: `checar-hud-missao` 268/268; `checar-aventuras` 351/351 (mesa: bandeja recolhida, votos 52 px, um
  "Faltam", "Ver pergunta completa"); `checar-evento` 40/40.
- `checar-prova-aviso` 69/70: a falha (1440, espera "1 turno com IA") é da base — a cópia do saguão já diz "1 turno com
  narrador" (`aventuras.js`, #703); o 307 não toca o saguão.

## Checkpoint (fonte da verdade)

- [x] Brief e print lidos; base `ef34f306` (o worktree estava em `d7817ba6`, resetado para `ssh/main`).
- [x] PR #714 draft aberto com este documento.
- [x] Medida ANTES nas 3 réguas.
- [x] Implementação (commits `4d1c81e0`, `219f90a0`, `b614d40d` + teste do saguão).
- [x] Medida DEPOIS + prova jogada no 360.
- [x] Gates locais.
- [x] CI do #714 em `084bb23c`: 15 verdes + "balanceamento" pulado (só na main), 0 vermelhos.
- [x] Resultado em `~/workspace/orquestracao-claude/conta2-307-resultado.md`.
- [ ] Cartão 307 no Painel: esta sessão não tem a ferramenta de Artifact; a nota pronta (≤ 1000) está no resultado.
- Segue devido: decisão do Erick sobre os 47% do 360 e sobre a mesa; prova no celular de verdade. Sem merge.

## Divergências

- Worktree/branch: o brief pede `conta2-307-wt` / `conta2/307-missao-narracao`; a mensagem do Caju manda trabalhar no
  worktree `wt-conta2-307`, branch `caju/cartao307-missao`. Ficou a do Caju.
- 360×640 com 3 escolhas + "Ir para": narração 47% (régua ~50%). Ver Medidas.
- Mesa em grupo (`#grupo-mesa`) fora desta frente: lá o objetivo segue em 1 linha no alto (#686) e a aba Missão da mesa
  já traz o objetivo inteiro. A mesa não tem "Ir:". Tirar a linha também da mesa é um ajuste de 1 regra se o Erick quiser.
- Prova da Guilda e Evento usam a mesma tela solo (`abrirSaga`/`atualizarCena`): pegam a mudança igual; o banner de
  evento pré-revelação vive na lista de Aventuras (`aventuras.js`), não foi tocado.
