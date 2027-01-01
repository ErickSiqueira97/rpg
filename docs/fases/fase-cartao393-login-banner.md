# Fase — cartão 393: banner do login raso e espaço morto

Branch: `caju/cartao393-login-banner` (a partir da main `0e29ede2`, avançada por fast-forward para `a968dd19` antes do commit). PR: aberto pela mesa.

## Defeito

Print do Erick (31/12 18:24): no celular o banner do Farol na entrada era uma faixa rasa, com espaço morto em cima.

## Causa

1. `static/ux.css` (cartão 385, R01) forçava o banner do celular a `aspect-ratio: 6 / 1` → 330×57 no 360, 382×65 no 412.
2. Na entrada a `.barra-superior` fica vazia (a Aparência some no R01), mas mantinha `min-height` de 44 px + margem:
   ~48 px mortos acima do título.
3. Mesmo com a faixa rasa, no 360×640 em "Criar conta" o botão ficava 56 px abaixo da dobra (enviar bottom 696).

## Correção (na regra do 385, sem camada nova por cima)

- [x] Barra vazia da entrada sem altura mínima (o `#status`, quando tem texto, ainda ocupa a linha).
- [x] Celular (`max-width: 30rem`): banner 5:2 (capa), sem margem/padding morto em cima do título.
- [x] Celular baixo (`max-width: 30rem` e `max-height: 44rem`): banner 7:2, a vinheta decorativa (`aria-hidden`) sai,
      respiro entre frase e abas aperta. O formulário não muda.
- [x] `tests/js/cartao385-entrada-criacao-lobby.test.mjs`: a asserção do 6:1 (especificação reprovada pelo Erick) vira
      o teste do 393 (nada de 6:1, barra sem altura, 5:2, 7:2, celular baixo sem tocar no `#auth-form`).
- [x] Medição real (Chromium, servidor local, script `393-tmp/medir-login.mjs` fora do repo):

| Tela | Modo | Banner antes → depois | Botão (bottom) antes → depois |
|---|---|---|---|
| 360×640 | Entrar | 330×57 → 330×96 | 624 → 550 |
| 360×640 | Criar conta (com termo) | 330×57 → 330×96 | **696 (fora)** → 622 |
| 412×892 | Entrar | 382×65 → 382×154 | 638 → 659 |
| 412×892 | Criar conta | 382×65 → 382×154 | 710 → 731 |
| 1366×768 | ambos | 615×340 (igual) | 500/537 → 456/493 (só a barra vazia saiu) |

- [x] Gates: ruff ✅, catraca ✅, `node --test tests/js/*.test.mjs` 722/722 ✅, pytest de tudo que lê `ux.css`/primeira tela 587 passed ✅.
- [x] `docs/mapa-do-que-falta.md`: linha do cartão 393.

## Fora do escopo (nomeado)

- No computador o banner usa o `-768.webp` esticado para 615×340 (um pouco borrado); existe `farol-de-vespera.webp`
  (1536 px, 16,7 KB) que caberia num `srcset` dentro do orçamento da primeira tela. Cartão próprio se o Erick quiser.

## Checkpoint

- Pronto, verificado e pushado. PR fica com a mesa.
