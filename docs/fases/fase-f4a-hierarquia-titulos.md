# Fase F4a residual: hierarquia de títulos no celular

Frente da auditoria anti-"cara de IA" (F4). O levantamento do Duet (23/12) derrubou quase tudo da F4a como artefato
de medição (h1 do lobby visually-hidden no computador, h1 do admin escondido até o login, `mesa/mesa.html` inexistente).
Sobra o resíduo real, só no celular. Worktree `rpg-f4a-sasa`, branch `caju/f4-hierarquia-titulos`, saída de
`23576e97` (main). Sem push e sem PR: a mesa publica.

## Régua

Em cada tela, o h1 é o maior texto no celular (empate vale; o h1 nunca fica abaixo). Ajusta o h1 para cima ou o
número para baixo, o que perturbar menos o desenho. Paleta e layout não mudam. Telas fora da lista não mudam.

## Medição de partida (navegador, `scripts/ux/checar-hierarquia-titulos.mjs`)

| Tela | 360×640 | 412×892 |
|---|---|---|
| #duelo | h1 22,4 px < placar (PV e "VS") 23,2 px | h1 24,7 px ≥ 23,2 px (já passa) |
| #jogo | h1 21,4 px; número dos dados 38,4 px; h2 da Ficha da aventura 32 px | h1 21,7 px; 38,4 px; 32 px |
| #lobby | h1 23,2 px; divisão da ranqueada 28 px | igual |

Notas da medição:
- No #jogo o HUD da missão esconde o topo inteiro (`hud-missao.css:27`), então o h1 só aparece no caminho sem HUD
  (HUD que não carregou). A régua vale para esse caminho e para a folha da Ficha, que abre por cima da missão.
- `.carta-rank` no celular: na capa da carta (o único lugar onde aparece hoje) já é `--fs-2xl` = 23,2 px, empate
  com o h1. A regra solta `#lobby .carta-rank { font-size: var(--fs-3xl) }` do `@media (max-width: 40rem)` perde
  para a da capa; fica igual (código morto, fora do escopo de layout).

## Passos

- [x] 1. Documento da fase.
- [ ] 2. Checador `scripts/ux/checar-hierarquia-titulos.mjs` (falha na main, nos casos acima).
- [ ] 3. #duelo: piso do h1 de 1,4rem para 1,5rem.
- [ ] 4. #jogo: h1 em `--fs-2xl` no celular; número dos dados e h2 da Ficha em `--fs-2xl` no celular.
- [ ] 5. #lobby: divisão da ranqueada em `--fs-2xl` no celular.
- [ ] 6. Prints antes/depois, checadores da vizinhança, stylelint, mapa, RESUMO.md.
