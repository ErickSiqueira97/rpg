# Fase — Varredura Visual, cartão 191: conteúdo cortado pela barra fixa

**Achado:** grupo "Conteúdo cortado pela barra fixa" da Varredura Visual
(`varredura-visual-resultado.md`, seção 3, cartão 191). Padrão comum nas duas réguas
mobile: a barra inferior fixa come o fim do conteúdo — Ficha no estado inicial (360 e
412), "Recompensa de retorno" em Heróis no 360, título "Seus duelos" fatiado pela
navegação no Treino 360, 3º cartão de Duelos cortado no 360, 1º herói cortado em
Conta-nova 360, recap do Desfecho truncado.

## Causa (provada, medida no servidor falso, base 700bc989)

Não falta respiro: falta **um** respiro. Cada tela/contexto inventou o seu valor, e
nenhum é o mesmo:

- A barra (`.lobby-nav` fixa, ≤40rem) mede **69 px** de altura (360 e 412, Chromium).
- `gravura.css`: `body:has(#lobby)` ganha `padding-bottom: var(--barra-baixo)`
  (4,6rem = 73,6 px) — folga real de só **4,6 px** sobre a barra, e o respiro mora
  **depois do rodapé**, fora do `#lobby`: a tela em si não tem respiro próprio.
- `ux.css` (Regra 8): `#lobby { padding-bottom: var(--espaco) }` — 12 px, dentro de
  uma media de 47,99rem que nem é a da barra (40rem).
- Âncoras/foco: `scroll-margin-bottom: 4.5rem` (ux.css), `scroll-padding-bottom`
  genérico de 4,6rem + `--espaco-grupo` (gravura.css) e uma variante só de Aventuras
  com `+ 1rem` solto (ux.css) — três valores para a mesma barra.
- Fora do lobby, cada barra fixa tem o seu remendo literal: `.coluna-log` do jogo
  (Desfecho) com `--acao-altura + 0.5rem`, o corpo com `#grupo-acao` com
  `--grupo-acao-altura + 0.5rem` (gravura.css) e o formulário da Ficha
  (`#ficha-dialog`) com `scroll-padding-bottom: 5.5rem` escrito à mão.

Medido no ANTES (rolando até o fim, 360/412/desktop): no lobby o conteúdo até passa
da barra, mas raspando (4,6 px) e só por causa do rodapé que vem depois; qualquer
tela cujo fim não seja o fim do documento (ou cuja rolagem seja interna) fica sem
essa rede.

## Correção — UM mecanismo único (ux.css, fim do arquivo)

Token compartilhado no padrão F3, derivado do token que a barra já tem:

- `--respiro-barra-fixa: calc(var(--barra-baixo) + var(--espaco-largo))` — a altura
  da barra (`--barra-baixo`, que já inclui a área segura) mais um passo largo da
  escala de espaços. Nenhum valor novo solto.

Aplicado, por cima dos remendos antigos (ux.css carrega depois de gravura.css e
vence na cascata), a **todas** as superfícies que rolam sob uma barra fixa:

1. **Lobby inteiro** (Heróis, Ficha/hub, Duelos, Treino, Conta-nova, Aventuras…):
   `body` e o próprio `#lobby` com `padding-bottom: var(--respiro-barra-fixa)`;
   `html` com `scroll-padding-bottom` do mesmo token (inclusive na variante de
   Aventuras, que perdia o `+ 1rem` solto); âncoras do lobby com
   `scroll-margin-bottom` do mesmo token (some o 4,5rem à mão).
2. **Missão/Desfecho** (`#jogo`, rolagem interna): `.coluna-log` com
   `scroll-padding-bottom: calc(var(--acao-altura, 7.5rem) + var(--espaco-largo))`
   — sai o `+ 0.5rem` literal.
3. **Mesa em grupo** (`#grupo-acao` fixo): `body` com
   `calc(var(--grupo-acao-altura, 13rem) + var(--espaco-largo))` — sai o `+ 0.5rem`.
4. **Ficha de criação** (`#ficha-dialog`, rolagem interna com colofão preso):
   `scroll-padding-bottom` montado só de tokens
   (`--toque + --espaco-largo + --espaco-amplo + --espaco-minimo + área segura`
   = os mesmos 5,5rem de antes, sem literal).

Nada muda acima de 40rem (a barra de baixo não existe no computador; conferido no
desktop) e nenhum valor de respiro diminui em relação ao que cada tela já tinha.

## Prova

Servidor falso (`RPG_LLM_FAKE=1`) + Chromium headless, script de medição próprio:
para cada tela, rola até o fim e mede o quanto do conteúdo visível fica atrás da
barra fixa (tem que ser 0), nas réguas 360×640, 412×892 e desktop de conferência.
Prints em `~/workspace/orquestracao-claude/auditoria-141-sprint/prints-extra/`,
prefixo `fix-barra-fixa-` (antes/depois × herois/ficha/duelos/treino/conta-nova/
desfecho). O Desfecho é medido na tela de missão (`#jogo`, coluna que rola por
dentro) com o cartão de fim de missão aberto.

## Gates

- Stylelint da casa em `static/ux.css`: 0.
- `ruff check` e `python scripts/catraca.py`: limpos (sem tocar Python).
- Testes focados de tela/CSS do que foi tocado + JS da casa.
- Checador novo `scripts/ux/checar-barra-fixa.mjs` no padrão dos demais.
