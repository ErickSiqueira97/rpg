# Cartão 105: a tela da missão no 360 (Auditoria UX, frente 2)

Dona: Sasa. Branch `sasa/105-tela-missao-360`, base `main` `72ab226f`.
Desenho (é lei): `~/workspace/orquestracao-claude/missao19-astra-tela-missao-360.md` (Astra, 23/12, com as 8 decisões do
Erick). Critérios C-01..C-24 no fim deste documento.

## Linha de base (main 72ab226f, servidor falso, sonda própria fora do repo)

360×640, missão solo, 2 escolhas da missão + "Seguir:":

- HUD 56 px com voltar, PV, XP e ⋯ (ok). Fileira Poço · Missão · Mochila · Árvore · Diário presa logo abaixo (cartão 285).
- Objetivo em 6 linhas, em itálico grande, no alto da coluna (~176 px).
- Narração com moldura dupla (`box-shadow` inset em `.log-moldura`) e fundo próprio em gradiente no `#log`; o bloco
  "Escolha:" da narração tem caixa com borda + filete à esquerda (caixa dentro de caixa).
- Bandeja (`#acao`) com borda de caixa; PE 1/1 sempre à vista, mesmo sem nada que custe PE; escolhas em 2 colunas, em
  versalete; "Seguir: Investigar o farol" tracejado, como rótulo, no FIM da lista.
- Narração visível entre a fileira e a bandeja: **121 px** (desenho: ≥ 340 px com 2 escolhas).
- 412×892: narração 223 px. 1366×768: 159 px.

## O que prevalece por estar no ar (divergências do desenho, nomeadas também no PR)

1. **Abas fora do ⋯ (cartão 285, 26/12, decisão do Erick jogando).** O desenho manda as abas para o ⋯; no ar, Missão ·
   Mochila · Árvore · Diário vivem numa fileira presa logo abaixo do HUD (com o botão Poço na frente quando há
   Chamado), e o ⋯ ficou SEM elas. Fica a fileira. C-14 passa a ser provado na fileira (mesmos nomes, mesma ordem, ativa
   marcada). O orçamento de altura do 360 perde ~62 px para ela: os mínimos de narração (C-01) são medidos com a fileira.
2. **Ação · Bônus · Reação na linha do PE (pedido do Erick, 27/12).** Em combate a linha do PE existe sempre (leva os
   três chips), mesmo sem custo de PE; fora de combate, só com custo (C-16).
3. **Botão "Lançar o d20" no palco da rolagem (cartão 270, 26/12).** O desenho pede palco sem botões; no ar, no ritmo
   com clique o palco abre já com o Lançar. Fica: sem botões só DURANTE o lance (C-17 lido assim).
4. **Voltar à esquerda no HUD (HUD-05 da Missão 13, base que o próprio desenho declara).** Fica.

## Checkpoint (fonte da verdade)

- [x] Desenho lido inteiro; fases vizinhas lidas (hud-missao, 285, 270); linha de base medida nas 3 réguas.
- [x] PR #686 em draft com este documento.
- [x] Narração plana (sem moldura dupla), "Sua jogada" só com filete de 3 px, rolagem resolvida = única folha com
  borda (selo vira texto). Commit `Cartão 105: narração plana...`.
- [x] Objetivo em 1 linha (28 px) no alto da narração; toque/Enter abre a aba Missão (texto inteiro).
- [x] Bandeja: filete no alto; PE só com custo (`data-custa-pe`) ou em combate (chips); escolhas 1 coluna, 48 px,
  corpo normal; "Seguir" primeira escolha com seta (sem prefixo de rótulo); mais de 4 rolam dentro da bandeja;
  campo de uma linha. Medido (360×640): narração 353 px com 2 escolhas, 245 px com 4 (base: 121 px).
- [x] Mesa em grupo: votação em folha própria embaixo, bandeja recolhida, pergunta em 2 linhas + "Ver pergunta
  completa", opções de 52 px, "Faltam N de M" (um só); sem "Votar na decisão"; faixa "Faltam N de M: nomes" +
  Marcar pronto na bandeja; objetivo 1 linha → aba Missão (que agora traz o objetivo inteiro); "Sair da mesa" só no ⋯.
  `checar-aventuras.mjs` e `sugestao-um-clique.test.mjs` acompanham o desenho novo.
- [x] Rolagem: ritmos Longa × Rápida (nomes do desenho); lance preso na faixa (`duracaoDoLance`: Longa 2,8–3,6 s,
  Rápida 0,9–1,4 s; 3D e 2D); fecha ~1.200 ms (Longa) / ~600 ms (Rápida) depois do resultado; toque pula e mostra o
  resultado 400 ms antes de fechar; quem nunca escolheu = Longa na 1ª rolagem da sessão e Rápida depois
  (`ritmoMesaEscolhido`); ⋯ → Rolagem troca entre as duas e guarda no perfil. Medido no app real (360×640, servidor
  falso): 2D Longa 2.884 ms → fecha +1.130; Rápida 963 → +584; pulada → +401. 3D (swiftshader) Longa 3.098 → +1.219;
  Rápida 1.287 → +765; pulada → +493. HUD, bandeja e ⋯ cobertos durante todo o palco; folha já na narração nas 3.
- [ ] Testes, gates (ruff, catraca, focados), prova visual nas 3 réguas.
- [ ] Resultado em `~/workspace/orquestracao-claude/sasa-105-resultado.md`.
