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
