# Cartão 297: fim da missão difícil de ler no celular (relato do Wendel, 28/12)

"Quando finaliza a missão, fica bem pequeno a visualização quando vc ganha algo."

## Causa

No celular (`max-width: 59.99rem`) a coluna da cena rola como um todo. A narração (`.log-moldura`) só tem
`min-height: 7rem` fora do combate. No fim da missão entra o painel `#fim-missao` com as recompensas, que é
`flex: none`. A narração encolhe até os 7rem (~4 linhas) e o detalhamento do último golpe fica numa janela de
112 px cortada no alto. As fontes são as de leitura do jogo (`--fs-md` 16 px, `--fs-sm` 14 px). Quem encolhe é a
área de leitura, não a letra. Além disso, o cartão de recompensas era uma caixa (borda + padding) dentro da caixa do
fim (regra 10), o que roubava largura do texto no 360.

## Correção

1. No celular, com o fim da missão à vista, a narração mantém pelo menos 45% da tela (a mesma regra do combate,
   playtest de 15/12). O painel do fim fica logo abaixo, na rolagem da coluna.
2. `.fim-recompensa` fica plano (sem borda nem padding próprio): a borda fica só na folha (`.rec-nivel`, itens).
3. O detalhamento das recompensas (parcelas "Missão de rank E +180", "Guardião vencido…", saldo) estava em
   `--fs-sm` (14 px, legenda) e passa ao corpo de leitura (`--fs-md`, 16 px). Rótulos em versalete (XP, Runas,
   raridade, rank) seguem como selo.

## Medida (Chrome, semente `semear_desfecho.py`, encerrando a missão)

| Tela | Narração (`.log-moldura`) | Detalhamento | Rolagem horizontal |
|---|---|---|---|
| 360×640 | 312 px (era 7rem = 112 px) | 16 px | não |
| 412×892 | 425 px | 16 px | não |
| 1366×768 | 136 px (desktop não muda: regra só no celular) | 16 px | não |

Fora do escopo (relato seguinte do Wendel, 09:54): o dano somando arco e machado juntos é outro defeito (motor),
fica para cartão próprio.

## Checkpoint

- [x] Worktree `rpg-sasa297` a partir de origin/main, branch `sasa/cartao297-fim-missao-fonte`
- [x] Causa localizada
- [x] Correção no CSS + teste (`tests/test_fim_missao_celular.py`)
- [x] Conferência 360×640, 412×892, 1366×768
- [x] Gates: ruff ok, catraca 0, 384 testes focados (47 arquivos que tocam ux.css/recompensa/fim-missao) verdes
- [x] PR em rascunho: #666 (não mergear; CI a conferir)
