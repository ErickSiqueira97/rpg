# Fase F3: tokens de CSS em `static/rankings.css` (espaço/medidas)

Esta frente fecha a varredura F3 do plano anti-cara-de-IA: o `rankings.css` era o único arquivo grande que
ainda não tinha passado por ela. Ordem do Erick (25/12): "Coloca todo mundo finalizando o anti ia".

Branch `caju/rankings-medidas`, base `main` `87986fc1`. Sem push e sem PR: quem publica é a mesa.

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
