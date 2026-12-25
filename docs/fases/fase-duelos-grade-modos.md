# Fase — Duelos em cartões de modo (grade no padrão das missões)

Ordem do Erick (21/12 23:15, com prints anotados): "nos duelos seguir o mesmo padrão das missões, apertou
subiu a animação, para sobrar espaço para os outros modos". A tela de Duelos mostrava os três modos como
formulários sempre abertos (no computador, lado a lado; no celular, um por vez pelo seletor segmentado) —
a tela inteira era formulário.

## O que mudou

- Os três modos (Desafiar um jogador, Ranqueada, Treino contra bot) viraram **cartões de uma grade**
  (`.duelo-modo`), no padrão das missões: cartão fechado mostra a pintura do modo (as do #365, versão leve
  -768, encostada nas bordas, sem borda própria) + o nome + **o resumo que importa na cara**:
  - Ranqueada: o posto e o que falta ("Recruta da Guilda II · falta 1 Fragmento"), ou o estado da fila/do
    duelo — preenchido pela mesma `renderizarRanqueada` que monta a placa;
  - Treino: a configuração atual ("Com Taro · Nível 5 · Padrão · Espelho"), que acompanha os chips
    (ouvindo o `change` dos selects) e a troca de herói;
  - Desafiar: só pintura e título, como pedido.
- **Apertou, abriu com animação** (grade de linhas 0fr → 1fr, 0,38s; com `prefers-reduced-motion`, abre de
  uma vez): o corpo mostra o formulário inteiro do modo, sem "ver mais" e sem nada removido — os ids e a
  lógica de `duelos.js` são os mesmos; o formulário perdeu só a caixa própria (nada de quadrado dentro de
  quadrado: o cartão é a caixa, o corpo é separado por um filete).
- **Sanfona**: um modo aberto por vez; abrir outro fecha o anterior; tocar no aberto fecha. O corpo fechado
  fica `inert` (fora do Tab) e, ao fim da animação de fechar, sai do fluxo (`hidden`) — corpo só recolhido
  pela grade continuava contando na altura da página (provado na medição: a página marcava 2,06 telas com
  os corpos só recolhidos).
- **A grade nasce pronta pros próximos modos** (mata-mata e equipe contra equipe, aprovados em 21/12, e o
  duelo por link do #362): modo novo é um `<article class="duelo-modo">` a mais na grade, sem redesenho.
  Nenhum modo novo foi construído aqui.
- No computador, os cartões fechados dividem a linha (2 colunas; 3 em tela bem larga, na ordem do HTML);
  o aberto ocupa a largura inteira e os fechados sobem pra primeira linha (`grid-auto-flow: dense`) — com
  um aberto em tela larga a grade cai pra 2 colunas, pros dois fechados encherem a linha, sem buraco.
- No celular, a pintura do cartão fechado entra **recortada na faixa central** (4,5:1; a cena das pinturas
  é centrada) e o bloco do nome aperta: é o que faz os três cartões caberem sem empurrar a aba.

## Medição (mesmo seed, antes × depois, aba fechada)

| Tela | Antes | Depois |
| --- | --- | --- |
| 360×640 | 1,44 tela | **1,28** |
| 412×892 | 1,05 | **1,00** |
| 1366×768 | 1,33 | **1,00** |
| 1440×900 | 1,14 | **1,00** |

No computador e no 412×892 a aba inteira — cartões + "Seus duelos" — cabe numa tela só.

## Verificação

- `scripts/ux/checar-duelos.mjs` reescrito pro padrão novo: **104 OK, 0 falhas** em 360×640, 412×892,
  1366×768 e 1440×900 (cartões fechados ao abrir, pinturas e resumos na cara, sanfona, formulários inteiros
  nos cartões abertos, Treinar/Arena lado a lado com 44 px, resumo do Treino acompanhando os chips, sem
  rolagem horizontal). Capturas em `~/workspace/orquestracao-claude/prints-duelos-grade/`.
- pytest focado + vizinhança: 45 + 196 verdes (incl. `test_duelos_banners`, `test_duelos_treino`,
  `test_ux5_listagens`, `test_ux5_redundancias` atualizados pra estrutura nova); JS 299/299;
  ruff limpo; `scripts/catraca.py` exit 0.

## Divergências e notas

- A faixa do evento de Grimdale (frente do sininho, #372) não foi tocada; ela aparece acima da grade como
  em todas as telas e não interfere no padrão (conferido nas capturas).
- O seletor genérico `seletorDeModos` segue exportado (`window.rpgSeletorDeModos`) para outras telas; os
  modos de Duelos não o usam mais.
- Com um herói só, os selects de personagem somem e viram a frase "Com <herói>" (comportamento da
  `selecaoUnica`, anterior a esta frente) — o checador aceita um dos dois à vista.
- Os `?v=` de `gravura.css`/`ux.css` no index.html foram adiantados à mão; a camada de estáticos
  (`app/estaticos.py`) reescreve a versão pelo conteúdo no deploy, então o número é só convenção local.

## Rebase sobre a main 59c3473 (cura do #385, 22/12)

- Conflitos só de pin `?v=` (`ux.css` no index e no changelog); ficou o pin da main em cada passo. O commit
  que só subia os pins nas páginas ficou vazio frente à main e saiu do histórico.
- `duelos.js`, `gravura.css`, `ux.css` e o HTML fundiram sozinhos: a main (#372/#397/#399 e vizinhas) mexeu
  no sino/eventos e em outras telas, sem tocar nos blocos de Duelos.
- Pins re-aplicados num commit próprio sobre a main: `gravura.css ?v=115`, `ux.css ?v=16`,
  `duelos.js ?v=37` (o duelos.js não tinha bump no PR original; entra porque o conteúdo muda).
- Re-verificação: 53 testes de Duelos/guardas (incl. `test_fase41_aventuras`) + 813 da vizinhança que lê
  esses estáticos, verdes; ruff limpo; `scripts/catraca.py` exit 0. O veredito completo é o CI do head novo.

## Rebase sobre a main 2fc60aa8 (cura do #385, 25/12)

- A main avançou o fecho anti-IA inteiro (F3, Dourado, #539, #541) e o PR voltou a ficar `dirty`.
  Rebase dos 5 commits da frente sobre `2fc60aa8`, no worktree próprio `rpg-385-rebase`; o merge
  commit que a branch carregava caiu fora, como manda o rebase.
- Conflitos: `gravura.css` (o bloco `.duelo-cartao` tokenizado pela F3 × o bloco novo `.duelo-modo`;
  e a media query antiga dos formulários × a remoção da regra `.perfil-btn` na main), `ux.css`
  (a linha do carrossel tokenizada × o bloco novo do corpo do cartão; o bloco L4 do seletor de modos
  sai, substituído pela grade), `checar-duelos.mjs` (cabeçalho: fica o texto da grade, com o
  `CADASTRO_MAX_POR_IP=100` da main) e os pins das páginas. Régua de resolução: forma da main pós-F3
  (tokens `--espaco-*`, `color-mix`, `--toque`) + a mudança semântica da frente intacta. A regra
  `.duelo-cartao > .duelo-capa` sai (a pintura mora no botão do cartão de modo, como a frente fez) e a
  media query antiga `1fr 1fr` da `.duelos-acoes` sai (as media queries da grade, no `ux.css`, a
  substituem).
- Os blocos novos da frente nasceram antes da F3 e traziam espaços crus; na resolução eles entraram
  já tokenizados, na régua da F3 (valor exato num passo da escala ou a ≤1,6px dele migra pro token):
  0,95→`--espaco-amplo`, 1,1→`--espaco-amplo`, 0,7→`--espaco`, 0,8→`--espaco`, 0,25→`--espaco-minimo`,
  1,6→`--espaco-largo`, 0,45→`--espaco-grupo`, 0,6→`--espaco-grupo`. Desvio máximo 1,6px, dentro da
  régua; nenhum comportamento muda.
- **Raio do token**: o cartão de modo tinha só a borda e nenhum raio — o padrão das missões
  (`.carta-carrossel`) usa `border-radius: var(--cartao-raio)` com `overflow: hidden` pra pintura
  encostada. O `.duelo-modo` ganhou os dois, no mesmo token.
- Pins: fica o maior por arquivo — `gravura.css ?v=124` e `ux.css ?v=27` (os da main; os 115/16 da
  frente ficaram pra trás) e `duelos.js ?v=37` (o da frente, maior que os 36 da main — é o único
  resíduo do commit de pins). O servidor reescreve `?v=` pelo conteúdo no deploy; é só convenção.
- **Ajuste do checador**: o `checar-duelos.mjs` ainda lia `c.dataset.aberto`, mas o `duelos.js` grava
  `dataset.dueloAberto` desde a renomeação — o checador lia sempre "fechado" e a sanfona passava sem
  prova. Corrigido pra `c.dataset.dueloAberto` neste commit.
