# Fase F3 — tokens de CSS: `gravura.css`, bloco 1

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, seção F3, ordem 11; cartão 108).
Ordem do Erick de 24/12 09:06: todos na varredura até fechar. O plano divide o `gravura.css` em 3 PRs por seção; este é o
**bloco 1**.

Branch: `caju/f3-gravura-css` (worktree `rpg-f3-sasa-gravura`, base `main` e6eb36cc, pós-#504). Sem push e sem PR: a
mesa publica. Só `static/gravura.css`, este doc e o `RESUMO.md` mudam. Provas em
`~/workspace/orquestracao-claude/f3-gravura-provas/bloco1/` (o `bloco2/` ao lado é da conta3).

## Mapa de blocos (fronteiras pela seção, não pelo número)

| Bloco | Seções | Linhas na base e6eb36cc | Stylelint hoje |
|---|---|---|--:|
| **1 (este)** | Folha, Frontispício, Fólios, Campos, Botões, Detalhes, Atributos, Colofão, Telas maiores, Aventura (#jogo), Ficha do personagem, Elementos comuns, Login (#auth), Lobby (#lobby), Changelog, Retrato, Painel da aventura, Duelos (cartões), Perfis, PADRÕES DE COMPONENTE, CRIAÇÃO EM ETAPAS (Missão 2) | 1–1337 | 291 |
| 2–3 (outras frentes) | de "AVENTURA (Missão 2)" (l. 1338) até o fim: Duelo M2, Raridades, Mochila/Baú, Loja, Saga, Inventário, Loja em Runas, Lobby como telas de jogo, acabamento, auditorias, Hub de Técnicas, Novato, Amigos, Responsividade, UX5-03 | 1338–3864 | 720 |

## Regras da migração (as mesmas das frentes F3 aprovadas)

1. Espaço (padding/margin/gap) vai para o passo mais próximo da escala F3.0: 0,25 `--espaco-minimo`, 0,375
   `--espaco-compacto`, 0,5 `--espaco-grupo`, 0,75 `--espaco`, 1 `--espaco-amplo`, 1,5rem `--espaco-largo`.
   Negativo = `calc(-1 * var(--token))`. Ficam literais e listados: abaixo de 0,15rem, acima de 1,5rem, equidistantes
   (1,25rem), `em`, px ≠ 16, `var()` dentro de `calc()`.
2. Fonte: `font-size` para `--fs-*`; `font-family` literal para `--titulo`/`--texto`. (No bloco 1 só há `0.8em`: fica.)
3. Raio: `50%` é círculo (falso positivo F3.1) e não muda.
4. Cor: só S6 e S22 migram — **as duas moram fora do bloco 1** (l. ~2966 e ~2451). O único aviso de cor do bloco é um
   `color-mix()` só de `var()` (falso positivo).
5. Papel pautado (F4f) fica; F4a/F4d/F4e/F4g já na main não se refazem; seletores intocados (ARV1 incluído).

## Checkpoint

- [x] Passo 1 — stylelint antes: arquivo **1.011** (896 espaço, 42 raio, 58 cor, 15 fonte); bloco 1 **291** (286
  espaço, 2 raio, 1 cor, 2 fonte). `bloco1/stylelint-antes.{json,txt}`.
- [x] Passo 2 — migração do espaço: 255 declarações / 335 valores, 21 commits (um por seção, até `a7d2d611`); capa do
  cartão de duelo com largura casada ao padding novo (commit da seção Duelos).
- [x] Passo 3 — stylelint depois: arquivo 1.011 → **781**; bloco 1 291 → **61** (56 espaço literal listado, 2 raio 50%,
  2 fonte em, 1 color-mix só de var). Blocos 2–3 intactos (720).
- [ ] Passo 4 — prints antes/depois (A/B no mesmo estado de página) nas 3 telas + medidas.
- [ ] Passo 5 — testes focados, checadores de tela, peso da primeira tela.
- [ ] Passo 6 — `RESUMO.md` final.

**Estado: em andamento.**
