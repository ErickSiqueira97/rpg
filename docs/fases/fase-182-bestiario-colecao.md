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

- [x] Doc da fase
- [ ] Painel (JS + CSS)
- [ ] Gates: ruff, catraca, `test_bestiario*`, `test_csp_estilo`, trava do Padrão
- [ ] Prints 360×640, 412×892, 1366×768 (antes/depois)
