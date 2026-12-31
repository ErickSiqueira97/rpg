# Fase F3: tokens de CSS em `static/rankings.css` (espaço/medidas e cor)

Esta frente fecha a varredura F3 do plano anti-cara-de-IA: o `rankings.css` era o único arquivo grande que
ainda não tinha passado por ela. Ordem do Erick (25/12): "Coloca todo mundo finalizando o anti ia".

Frente de medidas: branch `caju/rankings-medidas`, base `main` `87986fc1` (checkpoint, sem commits novos).
Frente de cor: branch **`caju/rankings-cor`** = medidas rebaseada sobre a main `2fc60aa8` (com o #541, Regra do
Dourado) + cor. É a branch única de publicação. Sem push e sem PR: quem publica é a mesa.

## Regras

1. Escopo: só espaço, medidas e fonte. A cor fica pra um PR separado, depois do merge do #541 (Dourado).
   O aninhamento de cartões da liga não se conserta aqui (a auditoria 141 confere). O `rankings.js` não se toca.
2. A troca direta vale quando o token é exato ou desvia até 1,6px (Padrão §1). O micro-espaço de 0,1rem
   vira `--espaco-minimo` quando a troca não deforma. Quando é fio de desenho, vira exceção.
3. Uma exceção é um valor nomeado por propriedade, no override de `**/rankings.css`, e vem com o documento
   `scripts/anti-ia/excecoes-rankings.md`. Nunca se desliga a regra pro arquivo inteiro.

## Checkpoint

- [x] Passo 1: medida de partida confirmada, **106** achados (gap 50 · padding 32 · margin 6 · radius 5 · cor 13).
- [x] Passo 2: provas de ANTES em 360×640, 412×892 e 1366×768, nos temas escuro e claro (servidor falso na **8766**:
  a 8765 é de outra sessão).
- [x] Passo 3: troca direta `3c764e44` (106 → 33).
- [x] Passo 4: micro-espaço → `--espaco-minimo` `64584301` (33 → 28).
- [x] Passo 5: toque da cadeira do Trono `258b680d` (desenho de 30,4px, toque de ~44px medido).
- [x] Passo 6: registro de exceções `b57fb6a6` (28 → **13**, só cor, com dono).
- [x] Passo 7: provas de DEPOIS + medidas comparadas. Maior deslocamento: 6,5px, acumulado na coluna. Maior
  mudança de caixa: 5,3px. Sem vazamento lateral.
- [x] Passo 8: pytest da vizinhança com **992 passed**, ruff ok, catraca ok (54 / mypy 0), trava do Padrão
  `rankings.css` 96 → 13 ("Nenhum arquivo mudado piorou").

## Divergências do brief (nomeadas)

- O teto do desvio é **1,6px** (o do Padrão §1), não os 2px do brief. Nenhuma troca passou de 1,6px.
- A `.rk-assento-botao` chega a `--toque` por um `::after` em volta do círculo, e o círculo de 1,9rem fica
  (é o desenho do arco). Entre as duas fileiras, as áreas de toque se sobrepõem em até ~6px.
- **Pin de cache:** o `rankings.css` é carregado como `?v=10` pelo `rankings.js`. O precedente (#460) sobe
  essa cadeia de pins (`rankings.css?v` → `rankings.js?v` no `rankings-entrada.js` → `?v` no `index.html`).
  Como o brief proíbe tocar no JS, o pin **não** subiu. A mesa precisa decidir isso ao publicar
  (junto com o #541, que também não sobe o pin).
- O conflito com o #541 está previsto: os dois mexem nas mesmas linhas do `rankings.css` (`.rk-minha`,
  `.rk-guilda`, `.rk-duelo`, `.rk-jogar`), um na cor e o outro no espaço. Quem mergear depois resolve à mão.

## Checkpoint da frente de cor (`caju/rankings-cor`)

- [x] Passo C1: rebase da medidas sobre `2fc60aa8`. Conflito só no `static/rankings.css`, 10 trechos, todos
  "cor do #541 × espaço da medidas": ficaram os dois (espaço/token da medidas, cor do #541). Diff de cor do
  head rebaseado contra a main: nenhuma linha. A config fundiu sozinha (`excecoesRankings` e `ignorados()` íntegros).
- [x] Passo C2: sanidade pós-rebase deu **5**, não 13. Investigado: a própria main `2fc60aa8` já trocou 8 dos 13
  por token (#541: cor da fita, da vitória, do jogar e do enviar foto; borda do pip e da vitória; fill e stroke do escudo). Na main o arquivo tem 98 achados,
  dos quais 5 de cor (os mesmos 5).
- [x] Passo C3: os 5 viram exceção nomeada: § R7 (3 `color-mix` de fill só de tokens) e § R8 (`color: #1b140d`
  da cadeira do Trono e do degrau do pódio, sobre fundo fixo; nenhum token tem esse valor em todas as
  combinações). Stylelint do arquivo: **5 → 0**. Estreiteza testada num arquivo de prova.
- [x] Passo C4: stylelint nas outras folhas idêntico à base (gravura 1, ux 135, styles 8, mapa 35). Trava
  `--base 2fc60aa8`: rankings.css 83 → 0, "Nenhum arquivo mudado piorou", exit 0. `ruff` limpo, catraca exit 0,
  focado 125 passed / 2 skipped.
- [x] Passo C5: provas antes/depois (42 + 42, 42 pares) e conferência de `getComputedStyle`: 16 combinações
  (tema × paleta × tinta), fixture dos 13 576/576 e DOM real 2227/2227 idênticos, **0 divergências de cor**.
- [x] Passo C6: vizinhança completa no head, 99 arquivos de teste (os que citam rankings/raio/paleta/stylelint/trava):
  **2106 passed, 20 skipped**. A 1ª rodada esbarrou no /tmp cheio e foi refeita com `TMPDIR` da casa.

### Divergências da frente de cor (nomeadas)

- O brief previa 13 achados de cor; a main já trazia 8 em token pelo #541. Nenhum deles foi tocado aqui (vale a
  semântica do #541). A frente registrou só os 5 que restaram.
- Nenhuma migração pra token foi possível sem mudar valor computado (`--carmim-tinta` inverte no claro/clássica;
  `--fixo-breu` é `#120d08`). Por isso a frente não tem commit de migração, só o de exceções.
- **Pin de cache** segue em aberto (`rankings.css?v=10`): contra a main atual a branch muda espaço (a frente de
  medidas) e nenhuma cor computada. Decisão da mesa na publicação.

