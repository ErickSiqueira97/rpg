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
5. **Desktop com painel lateral (achado na prova visual da Conta 2, 29/12; decisão da mesa).** O desenho pede, no
   desktop, "mesma coluna centrada, ≤ 720 px". No ar, desde antes do 105 (`3ea94fb8`), a missão no desktop tem duas
   colunas: narração + bandeja à esquerda (886 px em 1366×768, centro em 466 px) e o painel Missão · Mochila · Árvore ·
   Diário à direita. O 105 não mexeu nesse esqueleto; refazer o desktop é decisão de desenho, fica fora desta frente.
   C-04 cumpre o "412 nada muda de lugar" e as "2 colunas com 3+", e NÃO cumpre a coluna ≤ 720 px centrada.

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
- [x] Troca de cadeira (29/12): a Sasa ficou sem sessão; a Conta 2 seguiu do checkpoint. Trabalho não commitado dela
  resgatado em `03f24422`; refs `conta2/105-continuacao` e `sasa/105-tela-missao-360` no mesmo head. CI do #686 em
  `03f24422`: 15 jobs verdes + "balanceamento" pulado (só roda na main).
- [x] Gates locais em `03f24422` (TMPDIR fora do tmpfs): ruff 0; catraca 0; pytest focado (107 arquivos que tocam os
  estáticos mexidos + `test_feedback_jogadores`) 1281 ok, 3 pulados; JS 538/538. `checar-hud-missao` 268/268 (1ª
  rodada: HUD-12 em 1366 caiu por tempo, 1 de 268; repetida passou nas 5 telas em 800–810 ms; o 105 não toca o HUD-12);
  `checar-aventuras` 348/348.
- [x] Prova visual nas 3 réguas (medidas abaixo). Achado e corrigido: "Ver pergunta completa" sumia na votação.
- [x] Correção (Conta 2): o "Ver pergunta completa" era decidido num só `requestAnimationFrame`; quando o corte de 2
  linhas ou a fonte chegavam depois, o botão ficava escondido com a pergunta cortada (sonda: 360 e 1366 escondido com
  77 px de texto em 51 px; 412 à vista). Agora `ResizeObserver` na pergunta mede de novo a cada mudança
  (`grupo-ferramentas.js`), e o `checar-aventuras` (job "testes de tela") cobra "cortada ⇒ botão à vista" nas 3 réguas.
  Depois: ruff 0, catraca 0, pytest dos estáticos (47 arquivos) 688 ok, JS 538/538, anti-IA "nada piorou",
  `checar-aventuras` 351/351.
- [x] Checklist C-01..C-24 fechado abaixo.
- [x] Resultado em `~/workspace/orquestracao-claude/conta2-105-resultado.md` (a frente trocou de cadeira).
- [x] Merge de `ssh/main` (`64428f31`, 19 commits) limpo em `69946c29`; gates na árvore mesclada verdes (pytest 116
  arquivos 1364 ok, JS 540/540); CI do #686 nesse head 15 verdes + balanceamento pulado. Segue devido: prova jogada
  (C-12, C-18, C-22..C-24) e as decisões da divergência 5 e dos cantos de 12 px. Sem merge do PR.
- [x] Fechamento (Conta 3, 29/12). CI de `e3e05671` vermelho só em "testes de tela (paineis)" (+ o portão que soma):
  instabilidade, não defeito — `e3e05671` difere de `69946c29` (15 verdes) só em 3 linhas deste doc, e os 4 checadores
  do grupo passam local nesse head (aventuras 351, saguão-link 120, heróis-técnicas 113, loja-visuais 34; 0 FALHA).
  Merge de `ssh/main` (`9e9c00a1`, 8 commits) limpo em `c8225ad5`; na árvore mesclada: ruff 0, catraca 0, JS 540/540,
  pytest focado 23 ok, os 4 checadores paineis 351/120/113/49, 0 FALHA. Empurrado nas duas refs (a do PR é
  `sasa/105-tela-missao-360`). Prova visual refeita em `c8225ad5` (abaixo, "Reprova"). Checklist sem mudança de estado.

## Prova visual (Conta 2, 29/12, servidor falso, Chromium headless 1243, 2D)

Missão solo na abertura do Farol (as escolhas que o servidor deu: Investigar o farol → · Socorrer o guarda · Seguir o
símbolo). "Narração" = do fim da fileira até o alto da bandeja. Com 2 e 4 escolhas: mesma tela, escondendo ou
clonando escolhas (no desktop isso não refaz a conta das 2 colunas, que é do `app.js`; ali vale a linha do servidor).

| Régua | HUD | Fim da fileira | Objetivo | Narração (2 / 3 / 4 escolhas) | Escolhas | Colunas | Vaza |
|---|---|---|---|---|---|---|---|
| 360×640 | 56 | 118 | 28 | **354** / 300 / **246** | 48 px | 1 | 0 |
| 412×892 | 64 | 126 | 28 | 598 / 544 / 490 | 48 px | 1 | 0 |
| 1366×768 | 68 | 120 | 28 | 535 / 479 / 423 | 48 px | 2 (com 3) | 0 |

- Narração plana nas 3: `.log-moldura` sem sombra/contorno/borda e fundo transparente; `#log` sem borda e sem cor de
  fundo. Fica só a sombra de rolagem de `ux.css` (gradiente da cor do papel em cima e embaixo, aparece quando há mais
  texto) — não é fundo próprio. Na narração, borda só no filete de 1 px à esquerda do bloco "Escolha:"; o que tem borda
  inteira são as folhas (escolhas, Agir). Medido por pixel no 1366: nenhum contorno em volta do `#log`.
- Única caixa dentro de caixa achada na tela do jogador: as dicas do 1º turno ("Como jogar um turno" com o "Entendi"),
  componente anterior ao 105, que aparece uma vez e some no "Entendi".
- PE fora na abertura (sem custo, fora de combate) nas 3; "Seguir" é a 1ª escolha à vista com seta (ordem por CSS).
- Mesa em grupo, voto aberto (`checar-aventuras` + sonda): bandeja recolhida, um "Faltam" só, nenhum "Votar na decisão";
  pergunta em 2 linhas (51 px) + "Ver pergunta completa"; votos de 52 px. Folha: 360 → 260 px de altura (narração
  324 px acima dela); 412 → 304 px (524 px); 1366 → cartão de 480 px centrado (x 443) e 260 px de altura (440 px).
- Rolagem: as medidas no app real são as do item acima (Sasa, 29/12, em `0455ddc9`); o resgate `03f24422` não tocou o
  JS da rolagem (só doc, `checar-hud-missao.mjs` e `hud-missao.css`), e o `checar-hud-missao` passou depois dele.

### Reprova (Conta 3, 29/12, `c8225ad5`, headless 1260, 2D)

Mesmas sondas da Conta 2. Solo: HUD 56/64/68, fileira até 118/126/120, objetivo 28, narração 360 = 354 (2) / 246 (4),
412 = 598 / 490, 1366 = 479 (2 colunas); escolhas 48 px; vaza 0 nas 3. Combate: PE à vista nas 3. Mesa: bandeja
recolhida, votos 52 px à vista, um "Faltam 2 de 2", zero "Votar na decisão", "Ver pergunta completa" à vista com a
pergunta cortada; a folha agora mede 304 px nas 3 (o link do `96accf70` soma uma linha). Rolagem em tela cheia (3 réguas):
Longa resultado em 2,8–3,0 s, Rápida 0,93–1,13 s, pulada fecha ~400 ms depois do resultado; HUD e bandeja cobertos
durante o lance; folha da rolagem já na narração ao fechar.

## Critérios C-01..C-24 (teste = asserção que o CI roda; medido = sonda desta prova, sem asserção no CI; mesa = prova jogada)

| C | Situação | Como |
|---|---|---|
| C-01 | ok | medido: 354 px com 2, 246 px com 4 (360) |
| C-02 | ok | teste: `checar-hud-missao` HUD-01..04 (56/64/68, só PV e XP, ⋯) |
| C-03 | ok, com ressalva | teste: HUD-22 (mesmas medidas solo × mesa); mesa: o anfitrião ainda vê "Encerrar para todos" na narração |
| C-04 | parcial | medido: 412 mesma ordem; 2 colunas com 3+ (`app.js`, `atalhos-duas`). Coluna ≤ 720 centrada: NÃO (divergência 5) |
| C-05 | ok | medido (ver acima; sombra de rolagem nomeada) |
| C-06 | ok, com ressalva | medido: "Sua jogada" filete 3 px; folha da rolagem com borda 1 px, cantos `--raio` = 8 px (o desenho diz 12; ficou o token da casa, o anti-IA cobra token — decisão da mesa se quiser 12) |
| C-07 | ok, com ressalva | medido: só as dicas do 1º turno (anteriores ao 105) |
| C-08 | ok | teste: `checar-aventuras` "bandeja recolhe" (3 réguas) |
| C-09 | ok | teste: votos ≥ 44 px (medido 52) e "cortada ⇒ Ver pergunta completa" (novo); medido: 2 linhas |
| C-10 | ok | teste: um "Faltam", zero "Votar na decisão" (3 réguas) |
| C-11 | ok | teste: votos à vista na folha com a bandeja recolhida |
| C-12 | ok + mesa | medido: objetivo 28 px (1 linha); toque → aba Missão é prova jogada |
| C-13 | ok | teste: `checar-hud-missao` "Sair da mesa" no ⋯ da mesa; `test_hud_missao.py` |
| C-14 | ok (divergência 1) | teste: HUD-17/285 — as abas vivem na fileira, mesmos nomes e ordem |
| C-15 | ok | medido: "Investigar o farol →" 1ª, 48 px, sem "Seguir:" de rótulo |
| C-16 | ok | teste: `checar-hud-missao` HUD-15/C-16 (solo e mesa) |
| C-17 | ok (divergência 3) | medido no app real (Sasa): HUD, bandeja e ⋯ cobertos durante o palco |
| C-18 | mesa | o quique nas quinas e o assentar ao centro são de olho, no celular |
| C-19 | ok | teste: `cartao105-rolagem.test.mjs` (fecha ~1.200 / ~600 ms); medido no app real |
| C-20 | ok | teste: idem (toque pula, 400 ms); medido: pulada fecha +401 (2D) / +493 (3D) |
| C-21 | ok | teste: faixas Longa 2,8–3,6 s e Rápida 0,9–1,4 s; ⋯ → Rolagem guarda no perfil |
| C-22 | mesa | prova jogada (Bambu no 360) |
| C-23 | mesa | prova jogada; a parte "lê a pergunta inteira" agora tem o botão garantido por teste |
| C-24 | mesa | prova jogada |
