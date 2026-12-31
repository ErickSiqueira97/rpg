# Cartão 182 — "Coleção e prêmios" do Bestiário como tela de jogo

**Cadeira:** Conta 2 · **Branch:** `conta2/182-bestiario-colecao` · **Base:** `ssh/main` `2440f9b1`
**Origem:** Varredura Visual (25/12), achado do dono 1.4 — print `image-48143313.png`.

## Defeito

`static/bestiario.js` `colecao()` desenhava um `<details>` fechado ("◆ Coleção e prêmios") com duas listas de texto
separadas por fios — cara de planilha. Os tipos saíam em minúscula ("aberração", "besta", "celestial", "o Rasgo").

## Direção do dono (registrada na varredura)

Painel de coleção de verdade: progresso visual por mundo (barra), prêmio em destaque como item, títulos por tipo
como conquistas exibíveis, tudo de uma vez sem "ver mais"; corrigir a caixa minúscula dos tipos.

## Plano

- `static/bestiario.js`: `colecao()` vira `<section>` aberta: grade de cartões por mundo (nome, "N/T vencidas",
  barra, prêmio como item ou o botão "Receber", lore quando completo) e grade de títulos por tipo (título em
  destaque, tipo + progresso, barra). Nomes de mundo e tipo com inicial maiúscula (também nas abas das vistas).
- `static/ux.css`: o bloco da lista crua dá lugar ao painel. Regra 10: borda só no cartão (folha); a barra é trilho
  tingido sem contorno. Ouro = conquistado (mundo completo, título conquistado) — a régua do cartão 183.

## Checkpoint

- [x] Doc da fase e PR em draft (#695)
- [x] Painel (JS + CSS)
- [x] Gates: ruff ok, catraca ok, pytest `test_bestiario*` + `test_csp_estilo` 77/77, `test_textos*` +
  `test_ux5_visual` + `test_design_d1` 55/55, trava do Padrão (stylelint `ux.css` 0 → 0)
- [x] Prints 360×640, 412×892, 1366×768 antes/depois, conta semeada (Véspera completo, Metrônomo pela metade, limo
  estudado) — `orquestracao-claude/conta2-varredura-prints/182/`

## Notas para a mesa

- O `<details>` saiu, então o losango "◆" de expandir some desta tela (o caso 1 do cartão 183) sem mexer no
  `gravura.css`.
- No computador, um cartão de mundo ao lado do completo (com botão e lore) estica até a altura dele (simetria da
  linha), com respiro embaixo do prêmio.
