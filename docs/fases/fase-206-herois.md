# Cartão 206: Heróis (Varredura Visual)

Achados de `varredura-visual-resultado.md` (seção Heróis) e `varredura-206-resultado.md` (diagnóstico anterior):

1. O cartão do herói fica oco à direita no 412.
2. "Novo personagem" e "Copiar link" aparecem no rosa do desabilitado, fora da paleta.

## Diagnóstico (main 2440f9b1, servidor local, 360/412/desktop)

1. **Não reproduz mais.** As barras de Vida e de XP já ocupam a largura do cartão, e a lixeira está na linha do
   nome. As linhas curtas (nome, "Errante · nível 1") deixam o vazio natural de texto curto. Sem mudança.
2. **A causa está no sistema de botões, não na tela.** Os dois botões são `.botao-contorno`, o secundário do jogo
   (`static/ux.css`, bloco UX5-06), que tinha fundo `color-mix(carmim 14%, papel)`. Esse rosado é quase o tom do
   desabilitado (`tinta 6%, papel`), e por isso todo secundário lia como apagado. A correção é uma linha:
   `background: transparent`, ou seja, um contorno de verdade (borda e texto carmim). O hover segue com o tom de 24%.
   O desabilitado não muda.

## Divergência (nomeada no PR)

- A mudança vale para **todo** `.botao-contorno` do jogo, não só para Heróis. É a causa: corrigir só nesta tela
  deixaria o mesmo defeito nas outras.

## Checkpoint

- [x] Diagnóstico nas 3 vistas (prints `sasa-varredura2/prints/206-{base,novo}_*`)
- [x] `static/ux.css`: `.botao-contorno` com fundo transparente
- [x] Gates: ruff ok, catraca ok, trava anti-IA ux.css 0→0, 380 testes que citam ux.css ou botao-contorno verdes
- [x] CI vermelho em `painel Aventuras (4.1)` (`checar-aventuras.mjs`): Detalhes/Abandonar do cartão são
  `.botao-contorno`, e o checador do #322 exige fundo opaco da paleta nesses dois. Correção: o par do cartão
  (`.carta-acoes > .botao-contorno`) mantém o tom de 14%; o resto do jogo fica com o contorno transparente.
  Local: checar-aventuras OK; ruff, catraca e os 380 testes de ux.css verdes.
- [x] Main (8dc95f70) trazida por merge, sem conflito. Segundo vermelho, `pytest (grupo 2)`:
  `tests/test_paleta_fixa.py::test_hex_soltos_so_diminuem` contou o `#322` do meu comentário como cor hex
  (16 > teto 15). Comentário reescrito como "PR 322"; o teste não mudou.
- [x] Prova da causa: `checar-aventuras` no head original (1eced7a7) falha sempre em "nenhum cinza" (Detalhes com
  `opaco: 0`); no head corrigido, 5 de 5 verdes (banco novo a cada rodada). O vermelho do CI em 0c5f712b no mesmo
  passo é a instabilidade que também derruba a main (203c005f, 0d84b381) e outros PRs: fora do escopo do 206.
