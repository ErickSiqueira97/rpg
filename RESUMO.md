# RESUMO — F3 (tokens): arvore.css na escala de espaço (cartão 108)

Branch local `caju/f3-arvore-css` (worktree `rpg-f3-conta2-arvore`, conta 2), base `018e4621` (main pós-#495).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-f3-tokens-arvore.md`.
Provas (persistentes): `~/workspace/orquestracao-claude/f3-arvore-provas/`.

Commits: `2d108a00` (doc da fase) · `8552db71` (a migração, só `static/arvore.css`) · checkpoint e este RESUMO.

## Resultado

stylelint (config da auditoria, `stylelint-tokens.config.cjs`): **50 → 29 avisos**.

| Categoria | Antes | Depois | O que aconteceu |
|---|--:|--:|---|
| Espaço | 28 | 7 | 22 declarações migradas; 7 restantes listadas abaixo (4 literais de propósito + 3 falsos positivos da F3.1) |
| Cor | 11 | 11 | Nada muda: cores das Vias (D4, decisão do Erick) e `color-mix()` só de `var()` |
| Raio | 3 | 3 | Nada muda: `999px` ×2 (pílula, sem token; o mesmo de #493) e `50%` (falso positivo F3.1) |
| Fonte | 8 | 8 | Nada muda: `px` dos `<text>` do SVG (unidade do mundo da teia, escala com o zoom; exceção da F6) |

A medição do plano dizia 49 (32/4/6/7); a de hoje, na main pós-#433/#464/#494/#495, dá 50 (28/3/11/8).

## Trocas de espaço (passo mais próximo da escala F3.0)

| Linha | Seletor | Antes | Depois | Desvio |
|--:|---|---|---|---|
| 50 | `.arv-cabeca` | `gap: 0.2rem 0.75rem; padding: 0.15rem 0.5rem` | `minimo espaco` / `minimo grupo` | gap +0,8 px; padding vertical **+1,6 px** |
| 53 | `.arv-cabeca .tec-voltar` | `padding: 0 0.3rem 0 0` | `0 minimo 0 0` | −0,8 px |
| 58 | `.arv-numeros` | `gap: 0.75rem` | `espaco` | 0 |
| 64 | `.arv-refazer/.arv-acender/.arv-via-voltar` | `padding: 0 0.8rem` | `0 espaco` | −0,8 px |
| 73 | `.arv-aviso` | `padding: 0.6rem calc(var(--toque) + 1rem)` | `grupo calc(...)` | −1,6 px vertical |
| 78 | `.arv-numeros` (≤26rem) | `gap: 0.4rem` | `compacto` | −0,4 px |
| 91 | `.arv-zooms` | `gap: 0.35rem` | `compacto` | +0,4 px |
| 193 | `.arv-dons-botao` | `gap: 0.45rem; padding: 0 0.9rem` | `grupo` / `0 amplo` | +0,8 / +1,6 px |
| 196 | `.arv-dons-botao b` | `padding: 0.05rem 0.35rem` | `0.05rem compacto` | +0,4 px (0,05 fica) |
| 241 | `.arv-papel` | `gap: 0.5rem; padding: 0.9rem 1rem 1rem` | `grupo` / `amplo amplo amplo` | topo +1,6 px |
| 259 | `.arv-carta-topo` | `gap: 0.7rem` | `espaco` | +0,8 px |
| 276 | `.arv-carta-numeros` | `gap: 0.2rem 1rem` | `minimo amplo` | +0,8 px |
| 279 | `.arv-carta-numeros div` | `gap: 0.3rem` | `minimo` | −0,8 px |
| 280 | `.arv-faltas` | `gap: 0.25rem` | `minimo` | 0 |
| 281 | `.arv-faltas li` | `gap: 0.4rem` | `compacto` | −0,4 px |
| 282 | `.arv-faltas b` | `padding-top: 0.15rem` | `minimo` | +1,6 px |
| 288 | `.arv-via-sobre` | `gap: 0.45rem` | `grupo` | +0,8 px |
| 293 | `.arv-dons-lista` | `gap: 0.9rem` | `amplo` | +1,6 px |
| 294 | `.arv-dom-item` | `gap: 0.3rem` | `minimo` | −0,8 px |
| 302 | `.arv-carta-acoes` | `gap: 0.5rem` | `grupo` | 0 |
| 324 | `[data-arvore-cheia] .arv-cabeca` | `max(0.15rem, env(...))`, `max(0.5rem, env(...))`, `0.15rem` | `max(var(--espaco-minimo), env(...))`, `max(var(--espaco-grupo), env(...))`, `minimo` | igual à linha 50 (é ela na vista cheia) |
| 328 | `[data-arvore-cheia] .arv-fechar` | `margin: 0 -0.25rem 0 0` | `0 calc(-1 * var(--espaco-minimo)) 0 0` | 0 |

0,3 → mínimo e 0,4/0,35 → compacto, 0,45 → grupo, 0,15 → mínimo, 0,9 → amplo: os mesmos arredondamentos de #492/#493.

## Literais que ficam (com motivo)

- `padding-block: 0.3em` (l. 57): em `em`, falso positivo F3.1; é a correção ARV2 (acento do "Á" dentro da caixa).
- `padding: 0.05rem …` (l. 196), `margin: 0.1rem 0 0` (l. 267), `gap: 0.1rem` (l. 289): abaixo de 0,15rem, ajuste fino livre pela F3.0.
- `calc(var(--toque) + 1rem)` (l. 73), `max(var(--espaco-minimo), env(...))` (l. 324), `calc(-1 * var(--espaco-minimo))` (l. 328): `var()` dentro de função, falso positivo F3.1 (o portão ainda não foi ajustado). O `1rem` do `calc` da l. 73 ficou como estava (regra da frente: `var()` em `calc()` não muda).
- Posições (`top/left/right/bottom` 0,5–0,6rem, `--rolo`) não são medidas pelo portão e ficaram fora, como nas outras frentes.
- **Cores das Vias e as `color-mix()` (11): intocadas (D4).** Nenhuma cor mudou: 0 diferenças em `color`/`fill`/`stroke` nos estilos computados.

## Provas

- **Estilos computados** (`comparar.py`, `comparacao.txt`): 15 vistas (3 telas × teia, carta acesa, carta bloqueada, dons, painel da Via), vista cheia nas 3, 42.702 nós, 640.530 propriedades. **371 mudaram, todas de espaço e todas as previstas na tabela** (≤ 1,6 px cada); 0 em cor, fonte e raio.
- **Prints** antes/depois/lado a lado em `antes/`, `depois/`, `lado-a-lado/` (360×640, 412×892, 1366×768). Nada corta, quebra linha diferente ou sai da tela.
- **Por que todo pixel da teia muda:** a faixa de cima passa de 48,8 para 52 px (padding 0,15 → 0,25rem, +1,6 px em cima e embaixo; o conteúdo já tem a altura do toque, 44 px). O palco fica 3,2 px mais baixo e o SVG reescala. Diferença visual pequena e explicada; é o caso "0,15 → 0,25" que a proposta da escala já marcou como risco.
- **pytest focado** (Árvore, estáticos, CSP, peso): `tests/test_arvore*.py test_cota_estaticos.py test_csp_cartao.py test_csp_estilo.py test_peso_do_front.py test_contratos_contrapeso.py` → **246 passed**.
- **Checadores de tela** (servidor falso, banco novo, semente nova por rodada), ramo × base `018e4621`:

| Checador | Ramo | Base |
|---|---|---|
| `checar-arvore` | 93 OK, 0 falha | 11 OK, **4 falhas** (instável: teia não pronta em 360×640) |
| `checar-arvore-centro` | 19 OK | 19 OK |
| `checar-arvore-responsiva` | 516/517 na 1ª; **517/517 em mais duas rodadas** | 517/517 |
| `checar-arvore-sem-via` | 26 OK | 26 OK |

  As falhas únicas (1 no ramo, 4 na base) não se repetem e trocam de lado: a da responsiva foi "4/10 emblemas"
  (o `data-emblema` só aparece quando a imagem da Via carrega). Nenhuma toca espaço.
- **Peso:** primeira tela inalterada (o `arvore.css` só baixa quando a teia abre; `test_peso_do_front` verde). O
  próprio `arvore.css` servido minificado: 22.405 → 22.837 B (+432), gzip 4.535 → 4.560 B (**+25 B**).

## Divergências (nomeadas)

1. **O peso do arquivo sobe +25 B gzip.** `var(--espaco-compacto)` é mais longo que `0.35rem`; não há como migrar para
   token e encolher o texto. A primeira tela não muda. As frentes #492/#493 tiveram o mesmo efeito.
2. **A faixa de controles fica 3,2 px mais alta** (48,8 → 52 px), na faixa que o QA do Erick pediu "fina" (22/12).
   Segue a regra da escala (0,15 → mínimo, como no #492). Se a mesa preferir a faixa como era, é uma exceção
   documentada de uma linha (l. 50 e l. 324 de volta a 0,15rem) — não mexi sem a decisão.
3. **Contagem diferente do plano** (50 hoje × 49 no plano; 28 de espaço × 32): o arquivo mudou com #433/#464/ARV1/ARV2.
4. **Pin `?v=6` do `arvore.css` não subiu:** o servidor troca o `?v=` pelo hash do conteúdo, e
   `test_arvore_cor_sangue` fixa o `?v=6`.
5. **Ambiente:** a 1ª rodada dos checadores caiu com o `/tmp` (tmpfs de 512 MB, compartilhado) cheio. Refiz tudo
   com banco, worktree da base e TMPDIR em `f3-arvore-provas/`; só os números dessa segunda rodada valem.
