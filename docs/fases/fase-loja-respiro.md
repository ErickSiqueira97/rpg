# Loja — sem linhas redundantes, abas numa linha e respiro

Fonte da verdade do andamento. Branch `caju/loja-respiro`, base `e880623` (main).

## Pedido (QA do Erick, 22/12, 2 prints anotados + esclarecimento das 15:00)

1. Tirar "Comprando para <herói>" de dentro da Loja (o topo da tela já mostra foto + nome do herói).
2. Tirar a linha divisória logo abaixo do cabeçalho da Loja (entre título/saldos e as abas).
3. Alargar o painel no computador até as abas (Visuais … Diamantes) e as sub-abas de Visuais (Tabuleiro … Conjuntos)
   caberem cada uma numa linha só, sem encolher a fonte. No celular o painel já é a tela inteira: não quebrar o que existe.
   Respiro interno um pouco maior nas margens.

Sem mudar comportamento: compras, abas, sub-abas, preços e saldos iguais.

## Onde mora

- `static/loja.js::topo`: monta `p.loja-para` ("Comprando para …"). Só lá.
- `static/index.html`: `#loja-dialog` (cabeçalho, abas, painéis).
- `static/gravura.css` / `static/ux.css` / `static/mesa/mesa.css`: largura do diálogo, cabeçalho, abas, `#mesa-filtros`.

## Plano

1. PR com este documento.
2. Medir hoje nas 3 vistas (prints "antes"): de onde vem a divisória, largura do painel, se as abas/sub-abas quebram.
3. Tirar "Comprando para" (JS + CSS morto) e a divisória.
4. Alargar no desktop até abas e sub-abas caberem numa linha; respiro lateral maior.
5. Prints "depois" nas 3 vistas + checador de painéis + testes focados + ruff (catraca só se tocar Python).

## Causa (medida "antes", `scripts/ux/checar-loja-respiro.mjs`: 37 falhas)

- "Comprando para": `loja.js::topo`, em Equipamentos, Alquimia, Pergaminhos, Aventura e Serviços (Visuais e Diamantes não tinham).
- Divisória: `border-bottom: 3px double` do `.loja-cabecalho` no `mesa.css`. O gravura.css dizia "sem border-bottom", mas só
  deixava de declarar: a regra do mesa.css (carregado por último) seguia valendo nas 3 vistas.
- Largura: o painel tinha **832 px** (52rem do `mesa.css`). A regra de 64rem do gravura.css (21/12) nunca valeu: mesma
  especificidade, arquivo carregado antes. As sub-abas de Visuais pedem ~955 px e quebravam em 2 linhas.
- Respiro: a pílula de abas encostava nas bordas do painel (margem 1 px no computador, 0 no celular) — `margin-inline: 0`
  do ux.css por id vencia a margem de 1rem do gravura.css.
- Extra visto nos prints: no 360 o título quebrava em "Loj / A".

## O que mudou

- `static/loja.js`: sai a linha "Comprando para"; a caixa do topo (só reputação agora) fica `hidden` quando vazia.
- `static/gravura.css`: sai `.loja-para` (morto) e a regra de 64rem que nunca valia; `.loja-runas-topo[hidden]` esconde.
- `static/ux.css`, bloco "Loja com respiro": por id (`#loja-dialog`), para vencer o mesa.css —
  cabeçalho sem borda; título sem quebra; pílula com respiro (1rem celular, 1,5rem computador);
  no computador cabeçalho/painel/rodapé com 1,5rem de lado; painel `min(66rem, 100vw − 2rem)` a partir de 64rem;
  grade de Visuais presa em 4 colunas.
- `scripts/ux/checar-loja-respiro.mjs`: checador novo (3 vistas × 7 abas).

## Divergências

- Grade de Visuais: com o painel mais largo o `auto-fill` daria 6 colunas; prendi em 4 (critério do pedido). A largura extra
  vira cartão maior. As grades de Runas (Equipamentos etc.) seguem automáticas: 9 colunas em vez de 7.
- Entre 640 e ~1100 px de janela (tablet) as sub-abas ainda quebram linha (comportamento de antes): não há largura.
- Título "Loja" sem quebra no 360: fora do pedido, mesmo cabeçalho, uma linha de CSS.
- **Push/PR bloqueados nesta sessão**: sem credencial (HTTPS pede usuário, SSH cai no proxy, conector GitHub sem permissão).
  Os commits estão na branch local `caju/loja-respiro` do worktree `rpg-loja-respiro`.

## Provas

- `checar-loja-respiro.mjs`: antes 37 falhas → depois "Tudo certo" (360×640, 412×892, 1366×768). Prints em
  `../prints-loja-respiro/{antes,depois}/`. 1366: painel 1056 px, abas e sub-abas em 1 linha, fonte 15,2 px, 4 colunas.
- `checar-paineis.mjs` (Loja nas 3 vistas): tudo certo.
- pytest focado (loja, loja_tela, loja_vitrine, fase1d_loja, ux5_visual, ux5_layout, mesa_tela): 43 passaram;
  cota/paleta/peso do front: 10 passaram. ruff: limpo. Catraca: não se aplica (sem Python).
- Todos os testes Python que leem `index.html`/`ux.css`/`gravura.css`/`mesa.css`/`loja.js` (101 arquivos): 1008 passaram.
  A suíte inteira local estourou o teto de 10 min da sessão (outro pytest disputando a máquina): fica para o CI.
- `node --test tests/js/*.test.mjs`: 314/314.

## Andamento

- [x] 1. Documento da fase (PR pendente: ver Divergências)
- [x] 2. Medição "antes"
- [x] 3. "Comprando para" e divisória fora
- [x] 4. Largura + respiro
- [x] 5. Provas
- [ ] 6. Push + PR (bloqueado nesta sessão: corpo pronto em `../pr-loja-respiro-corpo.md`)
