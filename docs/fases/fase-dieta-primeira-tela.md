# Fase — Dieta geral da primeira tela (desbloqueio do teto de peso)

Branch `caju/dieta-primeira-tela` (worktree `rpg-dieta-peso`), aberta pela conta 3 a partir da main `87acbda8`; retomada pela
Sasa em 26/12 ~03:05 -03 e rebaseada sobre a main `00ee40a8` (#596 + #599).

## Objetivo

A main mede **245.760 B gzip = exatamente 240,000 KB** na primeira tela (`tests/test_peso_do_front.py::_primeira_tela`):
folga zero. Achar **≥ 400 B** de gordura real (alvo: folga ≥ 250 B) sem mudar desenho, comportamento nem texto
visível. O teto (240 KB) e o helper de medida não mudam.

## Fronteiras

Fronteiras atualizadas (26/12 02:47): `gravura.css` LIVRE (campo principal). Reservados, não editados: `index.html`,
`app.js` (cartão 205), `ux.css` (179→193), `styles.css` (o #595 segue aberto). `mapa.css`, `mesa/mesa.css` e
`celular.css` são CSS tardio, fora desta conta. Remoção de regra só com prova de que nada em runtime a usa.

## Checkpoint

- [x] Worktree e branch criados; base medida: 245.760 B, folga 0 B.
- [x] Rebase sobre `00ee40a8`: a base agora mede **245.620 B** (folga 140 B; o #596/#599 já tiraram 140 B).
- [x] gravura.css: regras mortas removidas (**245.620 → 245.233 B, −387 B**). Prova de uso zero por grep no repo
  (HTML, JS, Python) e, em 5 dos 7 nomes, testes que já afirmam a ausência no markup: `#cadastrar`, `#ranqueada-ranking`,
  `.tabela-atributos`, `.loja-ajuda`/`.loja-ajuda-resumo`, `.tec-topo-retrato`, `.modal-conteudo`, `.grupo-cartao`.
  Pytest dos 55 arquivos que citam gravura ou esses nomes: 747 passed.
- [x] gravura.css: declarações que nunca vencem (**245.233 → 245.164 B, −69 B**). Cada uma tem uma gêmea mais abaixo, com o mesmo
  seletor e no mesmo contexto, então a de cima nunca decide nada: `.aparencia-painel button` (linha avulsa),
  `.gravura .muted` duplicado, a capitular `::first-letter` (anulada inteira pela regra da prosa), `#lobby .card-personagem`
  (bloco do retrato e `transition`), `h3` (margin/padding-right), `.gravura .link` (min-height). A troca `0.5`→`.5` foi
  testada e descartada: 389 trocas para 24 B, com risco nos testes que leem o CSS literal.
  Suíte JS 397/397; pytest de 55 arquivos: 723 passed.
- [x] index.html e app.js: reservados nesta noite (cartão 205), fora. Meta de ≥ 400 B batida só com o gravura.css.
- [x] Gates: `test_peso_do_front` verde (**245.620 → 245.164 B, −456 B; folga 596 B**). Suíte JS 397/397. Pytest de 55
  arquivos (gravura, card-personagem, first-letter, aparencia-painel, .muted, .link, peso): 723 passed. Trava anti-IA
  (stylelint 16.26.1): `gravura.css` 1 → 1, igual. Prints da entrada e do lobby com herói em 360×640, 412×892 e
  1366×768, main × dieta em servidores próprios: idênticos pixel a pixel. A única diferença é a porta no link de
  convite (8781 × 8782).
- [x] Aviso à mesa: a Onda 4 (`caju/animejs-onda4-mapa-arvore-mesa`, ainda local) apaga parte das mesmas regras
  mortas (`.tabela-atributos`, `.loja-ajuda`, `.tec-topo-retrato`), uns 322 B dos 456 B. Quem mergear depois perde
  esses bytes na conta do peso líquido.
- [x] Relatório (`dieta-geral-resultado.md`) e op `push-pr-dieta-primeira-tela` na fila.
