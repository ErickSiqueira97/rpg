# Cartão 189: tela principal da Missão (Varredura Visual, triagem A)

Base: `ssh/main` `e07c3077`. Branch `caju/cartao189-missao`. Sequência com o #714 (cartão 307): este PR vem depois.

## Checkpoint

- [x] Entrega anterior conferida: `caju/varredura-missao-tela` (`e7c7ff98`, 26/12) nunca virou PR e é anterior ao #686
  (cartão 105). Não foi reaproveitada como está: o invólucro `.dicas-fluxo` dela quebrava a regra do Desfecho
  (`#fim-missao ~ #dicas-primeiro-turno`) e o selo "na base" caía em cima da bandeja de 230 px do #686.
- [x] Antes medido nas 3 réguas (servidor falso local, conta nova por régua, abertura pedida como o `criarMissao`).
- [x] Item 2: moldura sem narração não renderiza (`3c2fb546`).
- [x] Itens 1 e 3: tutorial no fluxo (`feb017c0`, acima da narração), corrigido para ENTRE o fim da narração e a ação
  (`d62c1521`): acima dela, a coluna do 360 rola até o último lance e o cartão subia para baixo das abas, e as dicas
  existem para aparecer na hora em que o assunto acontece (DECISOES §3).
- [x] Item 4: selo abaixo do HUD (`03cdf3e4`).
- [x] Item 5: resolvido pelo #714 (o objetivo sai da tela principal); conferido na aba Missão da branch do #714.
- [x] Depois medido nas 3 réguas + uma missão jogada no 360 até o Desfecho (semente do Sal, toque real numa escolha).
- [x] Merge de teste sobre o head do #714 (`c2da6854`): automático, sem conflito.
- [x] Gates: `ruff check` ok, `catraca.py` ok, trava anti-IA (stylelint) sem piora, 1163 testes focados verdes.
- [x] PR #721 (draft).
- [x] CI do PR verde em `273caa6f`: 15/16 success + "balanceamento (só na main)" skipped.
- [x] Portão vermelho em `1d0f7b49` (29/12): só o passo "painel Aventuras (4.1)" (`checar-aventuras.mjs`) do job
  "testes de tela (paineis)" caiu; o "portão do CI" só agrega os `needs` e caiu junto, sem causa própria. Flake:
  `1d0f7b49` difere de `273caa6f` (verde no mesmo job) só numa linha deste documento, e o checador passou 2× local
  no `1d0f7b49` (banco novo cada vez, 351/351 OK, rc=0). Sem mudança de código; este commit refaz o CI.
- [x] CI verde em `cb4680d2` (o commit da prova): 15/16 success, "testes de tela (paineis)" e "portão do CI"
  inclusos, + "balanceamento (só na main)" skipped.

## Causas

1. **Vão bege no 412** (~375 px na abertura): a narração fica ancorada embaixo (decisão do Erick, 21/12) e o cartão
   "Como jogar um turno" flutuava POR CIMA dela (`position: absolute/fixed`, `ux.css` + `hud-missao.css`). A abertura
   inteira ficava escondida atrás do cartão, e o que sobrava acima dele era papel vazio.
2. **Retângulo vazio** (c8, e no Desfecho): `.log-moldura` tem `min-height: 7rem` e aparecia com o `#log` ainda vazio
   (112 px medidos). Depois do #686 a moldura já não tem a borda dupla, mas o bloco vazio continuava lá.
3. **Tutorial cobrindo a narração**: mesma causa do 1. Cobria 2 a 5 lances nas 3 réguas.
4. **Selo sobre PV/XP**: `.celebracao` com `inset: 1rem 0 auto`; o HUD tem 56/64/68 px.
5. **Objetivo cortado no 360**: o #686 já tinha posto o objetivo em 1 linha com reticências, e o #714 tira o objetivo
   da tela principal. Nada a fazer aqui.

## Correção

- `ux.css`: `#jogo .log-moldura:has(> #log:empty) { display: none; }`.
- `ux.css`/`hud-missao.css`: as regras que punham os cartões de dica por cima da narração (`position: absolute`, no
  celular `fixed`, e o teto de altura do #686) saem; fica `flex: none`. O HTML não muda: os cartões já vinham entre a
  narração e a ação.
- `gravura.css`: `.celebracao` em `inset: 5rem 0 auto` (abaixo do HUD de até 68 px).

## Medidas (px; "dica × narração" = o cartão cruza a moldura da narração)

| Régua | Estado | Antes | Depois |
|---|---|---|---|
| 360 | abertura sem narração | moldura vazia 112 | não renderiza |
| 412 | abertura sem narração | moldura vazia 112 | não renderiza |
| 1366 | abertura sem narração | moldura vazia 112 | não renderiza |
| 360 | abertura + dica | dica × narração: sim | não |
| 412 | abertura + dica | narração inteira atrás da dica, vão de 375 acima | narração à vista; vão 132 |
| 1366 | abertura + dica | dica × narração: sim; vão 344 | não; vão 153 |
| 360/412/1366 | dica do tutorial após 2 turnos | dica × narração: sim | não |
| 360/412/1366 | selo | selo × HUD: sim | não |

Prints: `~/workspace/orquestracao-claude/189-trabalho/provas/{antes,depois}/` (`<régua>_<estado>.png` + `medidas.json`).

## Ressalvas

- No 360, com o cartão "Como jogar um turno" aberto, cartão e narração não cabem juntos acima da bandeja (sobram
  ~300 px para 252 de cartão + 112 de narração; na bandeja do Desfecho, menos ainda). A coluna rola, como no combate
  (cartão 285): nada cobre nada, o cartão fica à vista logo acima da ação, e o começo da narração fica acima, alcançado
  com a rolagem, até o jogador tocar "Entendi". Antes, a narração ficava ATRÁS do cartão. Um cartão mais compacto no 360
  seria uma decisão de desenho para o Erick. Com o #714 (sem a linha do objetivo) sobram mais 28 px.
- Com narração curta, ainda sobra papel acima do texto, porque a narração é ancorada embaixo (decisão do Erick, 21/12).
  Não mexi nessa decisão.
