# Tela da missão — novo arranjo do topo (pedido do Erick jogando, 27/12)

Frente Sasa · branch `sasa/hud-missao-layout` · worktree `hud-layout-wt` · base `origin/main` 57a8a88b.
Brief: `~/workspace/orquestracao-claude/prompt-sasa-hud-layout.md` · log: `~/workspace/orquestracao-claude/sasa-hud-layout.log`.

O Erick jogando a Prova (print de 27/12 10:04): o topo empilha PV/XP, vida do inimigo, fileira de botões, faixa
"Chamado do Poço 1/3" e uma caixa com os chips Ação/Bônus/Reação — a narração perde ~20% da tela.

## Escopo (decisão do Erick)

1. **Botões × vida do inimigo invertidos**: Missão · Mochila · Árvore · Diário sobem para logo abaixo do PV/XP; o
   bloco do alvo (nome, vida, defesa) desce para embaixo da fileira.
2. **Chamado do Poço vira botão compacto "Poço"** no lugar do antigo botão Mapa (1º da fileira), só com chamado
   ativo; tocar abre a vista do Chamado que já existe (card da aba Árvore → Seus poderes). Sai a faixa larga.
3. **Ação/Bônus/Reação saem da caixa e vão para a linha do PE**: itens compactos, sem caixa ao redor, legíveis em
   360×640.

Meta: a narração ganha o espaço; simetria; 360×640, 412×892 e 1366×768.

## Checkpoint

- [x] Branch a partir da main 57a8a88b; este documento (4b424310); branch publicada por SSH. O `create_pull_request` do
  conector foi negado nesta sessão: op `pr-sasa-hud-layout` na `fila-publicacao.json` (corpo em
  `~/workspace/orquestracao-claude/pr-sasa-hud-layout-corpo.md`).
- [x] Item 1 (3b0c06ca): `hud-missao.js` põe a faixa do alvo (`#hud-contexto`) logo depois de `#jogo .jogo-folhas` na
  missão solo (`posicionarContexto`; na mesa ela volta para baixo do HUD). No celular a fileira gruda no topo da
  coluna e o alvo gruda embaixo dela (`--folhas-altura`, medida por ResizeObserver).
- [x] Item 2 (3b0c06ca): a linha "Chamado do Poço 1/3" do `#cena-estado` sai do `app.js`; o botão "Poço 1/3" nasce no
  `hud-missao.js` como 1º da fileira, só com chamado ativo (no computador a fileira aparece só com ele). O toque abre
  o card do Chamado (`rpgChamado.card` com os dados de `/api/personagens/{id}/tecnicas`) na folha de detalhe.
- [x] Item 3 (3b0c06ca, d4fb54c0): `hud.turno` copia Ação/Bônus/Reação do bloco de combate para a linha do PE
  (`.hud-pe-linha`), "Ação" + "usada" menor, sem borda; as da caixa saem de vista e a caixa some se ficar vazia.
- [x] Testes: `tests/test_hud_layout_erick.py` (8); checadores `checar-hud-missao.mjs` e `checar-chamado.mjs`
  atualizados; pins app.js 129, ux.css 32, hud-missao.css 5, hud-missao.js 2.
- [x] `ruff check` limpo; `python scripts/catraca.py` passa (3 itens melhoraram; catraca NÃO regravada).
- [x] Peso da 1ª tela: main 245.736 B (folga 24); branch e merge simulado com a main 57a8a88b: 245.703 B (folga 57).
  A lógica nova foi toda para o `hud-missao.*` (tardio); o `app.js` emagreceu.
- [x] Prova visual (servidor falso 8931 × main 8932, sonda fora do repo): ordem HUD → fileira → alvo nas 3 réguas;
  "Poço 1/3" cabe sem crescer (63 px em 360); chips na linha do PE; fileira e alvo presos com a coluna rolada; 0 erro.
  Narração visível com texto longo: 360×640 256→257 px; 412×892 425→478 px; 1366×768 344→373 px.
- [x] Vizinhança (136 arquivos de teste que tocam app.js, ux.css, hud-missao, index.html, chamado, fileira, PE):
  1904 passaram, 14 pulados, 1 falha de pin (`ux.css?v=31` em changelog/privacidade/excluir-conta) corrigida (17f4288e).
  JS: `tests/js/hud-missao`, `chamado`, `entrada-saguao` verdes.
- [x] `checar-hud-missao.mjs` inteiro (360×640, 412×892, 768×1024, 1024×768, 1366×768; solo e mesa): **Tudo certo**,
  258 OK. Inclui as provas novas: fileira presa sob o PV/XP, alvo preso sob a fileira, botão Poço sem crescer (sozinho
  no computador), Ação/Bônus/Reação na linha do PE sem borda e o card do Chamado ao tocar no Poço.
- [x] `checar-chamado.mjs`: as 9 provas do botão Poço/card passam nas 3 réguas. As 2 da restauração ("aparece no log",
  "o chip some") falham numa régua por rodada, que muda a cada rodada (360, desktop), e falham igual na main (390): o
  narrador falso às vezes pede um d20 para "Uso a restauração do Poço." e a tela dos dados fica esperando. Não é desta frente.
- [x] Alvo na largura da coluna no computador (sem o recuo de 720 px centralizado), alinhado à fileira e à narração.
- O cartão não está em `docs/mapa-do-que-falta.md` (nada a marcar).

### CI do PR #648 (27/12, brief do Caju)

- [x] Vermelhos em a6d369aa: "portão do CI" só agrega (`needs`) e caiu porque "padrão anti-IA" caiu no passo
  "catraca do padrão nos arquivos mudados". Reproduzido local (stylelint 16.26.1 + Vale 3.9.5, base 57a8a88b):
  `static/hud-missao.css` 25 → 26, achado novo na linha 217 `.hud-turno-estado { margin-left: 0.25em }`
  (declaration-strict-value, valor fora do token).
- [x] Causa: regra NASCIDA nesta frente (3b0c06ca), não existia em arquivo nenhum da base. Não é a família do #643
  (regra migrada que perdeu a exceção). Correção: `margin-left: var(--espaco-minimo)` (4 px no lugar de 3 px:
  0,25em × `--fs-xs` 12 px; 1 px, abaixo do teto de 1,6 px). Catraca local: 25 → 25, "Nenhum arquivo mudado piorou".
- [x] Branch mesclada com a main 82c67e8c (a main andou além de 88bf7aaf; merge sem conflito). Peso da 1ª tela no
  merge: 245.708 B (folga 52); main sozinha 245.735 B (folga 25). `hud-missao.css` é tardio, não entra na 1ª tela.
- [x] `ruff check` limpo; `python scripts/catraca.py` passa (3 melhoraram, NÃO regravada); focados 25/25.
- [x] Suíte inteira no merge (-n 8, fora do tmpfs): 7108 passaram, 124 pulados, 1 falha: `test_carga.py`
  (p95 dos 100 jogadores 87,7 s; teto 30 s). Sozinho na branch: 35,9 s; sozinho na main 82c67e8c pura, mesma hora:
  43,2 s (falha igual). Load average da máquina ~10 (outras sessões). A branch não toca `app/` (diff vazio); no CI os
  grupos python passaram. É ambiente local, não desta frente.

## Divergências do plano

- **Vista do Chamado:** o card existente (`rpgChamado.card`) só aparecia no hub antigo de Técnicas, que não é desenhado
  com a Árvore ligada (produção). O Poço abre esse MESMO card (mesma função, mesmos dados, mesmas classes
  `.tec-chamado*`) na folha de detalhe da casa (`rpgFolha`), em vez de mandar para a Árvore, onde ele não existe.
- **Computador:** a fileira Missão · Mochila · Árvore · Diário não existe no computador (abas no painel ao lado). Lá a
  fileira aparece só com o botão Poço, alinhado à esquerda, logo abaixo do HUD; o alvo vem embaixo dele.
- **Só a missão solo:** a mesa em grupo segue com o alvo logo abaixo do HUD e as caixinhas na caixa do combate (outra
  tela, `grupo.js`, na 1ª tela sem folga). O PE da mesa ganha o mesmo wrapper `.hud-pe-linha`, sem mudança visual.
- **360×640 em combate:** a narração visível fica igual (256→257 px): ali a moldura já tinha o mínimo de 45dvh e a
  linha do Chamado e a caixa dos chips ficavam roladas por baixo da fileira. O ganho aparece em 412×892 e no computador.
- **checar-chamado:** já falhava na main antes desta frente (a semente não aceitava o termo e o diálogo de consentimento
  bloqueava o clique); a semente agora manda `termo: true`.
