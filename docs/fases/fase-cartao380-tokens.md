# Fase — Cartão 380 · Auditoria 108 · F7 Tokens (R72, R73)

Branch `caju/cartao380-tokens` · Conta 2 · base `0ce07663`.
Fonte: `auditoria-108-rodada-nova-30-12.md` (R72, R73; linha F7 da tabela de frentes).

## Escopo

- **R72 `hud-missao.css`**: 13 cores em hex cru que são os valores do tema escuro de `--tinta`
  (`#ecdfc4`), `--tinta-suave` (`#d4bb98`), `--carmim` (`#e07a7f`) e `--ouro` (`#cfa94a`).
  A faixa do HUD é escura fixa (`--fixo-noite`) nos dois temas, então `var(--tinta)` direto
  inverteria no tema claro. Correção: a raiz da faixa (`.hud-missao`) e o retrato do NPC
  (fundo `--fixo-couro`) redeclaram esses 4 tokens com o valor do tema escuro (precedente:
  `rankings.css:8`), e as regras passam a usar `var(--token)`. Pixel igual nos dois temas.
- **R72 pílulas**: `border-radius: 999px` (alça do menu, `hud-missao.css`) e `99px` (alça da
  folha, `tecnicas.css`) → `var(--raio)`. Em caixa mais baixa que 16 px o navegador reduz o raio
  à metade da altura: o desenho não muda. Sai a exceção `99px` do registro do `tecnicas.css`.
- **R72 `#4e3620`** em `tecnicas.css` (cadeado): é `--tinta-suave` do tema claro; ver nota abaixo.
- **R72 `font-size: 9px`** (`arvore.css`, letra da insígnia H/K/… do nó) → `var(--fs-xs)`,
  com o disco da insígnia acompanhando (só CSS; `arvore.js` fica de fora — é JS e é vizinho
  das frentes 202/343).
- **R73** mola que passa do ponto `cubic-bezier(.2, 1.4, .4, 1)` em `gravura.css` e
  `mesa/mesa.css` → saída suave sem overshoot.

Fora: R29 (desenho dos ícones = cartão 75), qualquer JS.

## Checkpoint

- [x] PR aberto com este documento
- [ ] hud-missao.css: tokens no lugar do hex
- [ ] pílulas → --raio (hud-missao, tecnicas)
- [ ] 9px da Árvore
- [ ] R73 mola
- [ ] gates: ruff + catraca + stylelint (achados não sobem) + testes da área
- [ ] relatório em comentarios/

## Notas

(atualizadas a cada passo)
