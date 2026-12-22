# Fase: eventos pelo sininho (a faixa sai da tela)

Branch `caju/eventos-sininho`, base `main` `39f1dee`. Desenho do Erick, ditado por ele jogando (21/12 21:53):
a faixa do evento ("Grimdale · Participe do evento de Natal" + "ENTRAR NO PORTAL") não ocupa mais a tela de
Aventuras — quem avisa é o **sininho do topo**, que fica **piscando/pulsando** com **selo de notificação**
enquanto houver evento no ar; tocar no sino abre, de forma responsiva, a **listinha de eventos** (nome, até
quando vai e o botão de entrar no portal). Sem evento ativo: sino normal, sem selo, sem pulso.

## Checkpoint (fonte da verdade)

- [x] 1. Servidor: `/api/topo` ganha `eventos` (a lista de todos os eventos no ar, `app/eventos.py::lista_do_topo`);
  o `evento` (o primeiro) continua como estava. Fora do ar, nenhum dos dois campos existe.
- [x] 2. Front: a seção `#evento-chamada` sai do `index.html` e o CSS da faixa sai do `ux.css`. No painel do
  sino entra a seção `#avisos-eventos` (escondida sem evento), desenhada pelo `renderizarSino` (`duelos.js`)
  a partir de `window.rpgEventosNoAr`: cada evento vira um item com título, chamada, "até dd/mm" e o botão
  "Entrar no portal" (fecha o painel e abre a missão em Aventuras, o mesmo caminho da faixa antiga).
- [x] 3. Selo e pulso: os eventos entram na conta do selo do sino e no `aria-label`; com evento no ar o
  `#avisos` ganha a classe `com-evento` e o ícone balança (`@keyframes sino-pulsa`, desligado com
  `prefers-reduced-motion`). As duas alimentações valem: o `/api/topo` manda a lista inteira (substitui) e o
  `/api/aventuras` manda o evento em destaque (entra na lista sem apagar os demais).
- [x] 4. Testes: `tests/test_eventos.py` (a lista no `/api/topo` + o guarda de front novo no lugar do da faixa) e
  `scripts/ux/checar-evento.mjs` reescrito: nas 3 resoluções, fora do ar o sino fica quieto e nenhuma faixa
  existe; no ar, o sino pulsa com selo, o toque abre a lista e o botão entra no portal.

## Divergências nomeadas

- **O portal ES no mapa-múndi da Guilda não é esta faixa e não foi tocado**: o nó `portal` do campo `evento`
  do `/api/aventuras` (`app/eventos.py::da_guilda`, `app/mapas.py::portal_do_evento`) segue idêntico; o front
  só parou de desenhar a tira a partir desse mesmo campo.
- **Fechar o painel**: o painel do sino já é o `<details>` da casa — fecha com toque fora (o ouvinte global do
  `app.js`) ou tocando no sino de novo. Não ganhou um X próprio: é o mesmo caminho de fechar dos outros painéis
  do topo (menu da conta), um padrão só.
- **Dois eventos ao mesmo tempo**: a lista do sino mostra todos os que o `/api/topo` mandar; o destaque do
  catálogo da Guilda (e o portal do mapa) continua sendo o primeiro, como já era no desenho do sistema.

## Correção pós-CI (mesa de reparos, 21/12 22:1x)

O CI do PR #372 caiu nos jobs python 3.12/3.13 com falhas que a verificação local da frente não pegou
(a frente rodou test_eventos + vizinhança, não a suíte inteira). Causas provadas, as duas do mesmo tipo —
versão de estático que a frente subiu numa página e esqueceu de acompanhar no resto:

1. `static/index.html` subiu o `app.js` para `?v=114`, mas o pin de `tests/test_ajustes_turno_v98.py`
   continuou esperando `?v=113` → pin atualizado para 114 (o teste existe justamente para obrigar o
   registro da troca de versão; quem estava desatualizado era o pin, não o código).
2. O `ux.css` subiu para `?v=14` no `index.html`, mas o `changelog.html` continuou pedindo `?v=13` →
   `test_arte_ia.py::test_paginas_usam_a_mesma_versao_dos_estaticos` (o navegador guarda `?v=` por um ano:
   páginas não podem pedir o mesmo arquivo com versões diferentes). Changelog alinhado para `?v=14`.

Verificação da correção: test_arte_ia + test_ajustes_turno_v98 + test_eventos = 44/44 verdes locais.
3. (achada na segunda rodada do CI) `test_ux5_visual.py::test_microanimacao_respeita_movimento_reduzido`:
   o teste lê o ÚLTIMO bloco `@media (prefers-reduced-motion: no-preference)` do `ux.css` esperando o bloco
   das microanimações da casa (aba-entra, brilho-ouro, brilho-recompensa). A frente criou um bloco NOVO com
   essa mídia só para o pulso do sino, no fim do arquivo — e o teste passou a ler o bloco errado. Correção
   no CSS, não no teste: a regra do sino entrou no bloco de movimento permitido que já existia, junto das
   demais microanimações, e o bloco duplicado saiu (o `@keyframes sino-pulsa` ficou). Verificação:
   test_ux5_visual + test_eventos + test_arte_ia = 31/31; e o subconjunto de 121 arquivos que leem os
   estáticos/endpoints tocados rodou 1500 verdes com só essa falha antes da correção.
