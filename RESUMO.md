# RESUMO — F3 (tokens): recompensa.css na escala de espaço e na paleta (cartão 108)

Branch local `caju/f3-recompensa-css` (worktree `rpg-f3-conta3-recompensa`, conta 3), base `a6a274d6` (main pós-#501).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-f3-tokens-recompensa.md`.
Provas (persistentes): `~/workspace/orquestracao-claude/f3-recompensa-provas/`.

Commits: `261f9327` (doc da fase) · `dc2bee0a` (espaço) · `65e80617` (cores S23) · checkpoints e este RESUMO.
Estado: **concluído**; falta a mesa publicar.
Só `static/recompensa.css` muda no código; nenhum JS, nenhum pin.

## Resultado

stylelint (config da auditoria, `stylelint-tokens.config.cjs`), **só o recompensa.css: 24 → 0 avisos**.

| Categoria | Antes | Depois | O que aconteceu |
|---|--:|--:|---|
| Espaço | 19 | 0 | 14 declarações, 19 valores, todos para o passo mais próximo da escala F3.0 |
| Cor | 5 | 0 | As 9 cores S23 (5 que o portão mede + 4 em `border`/`box-shadow`, que ele não mede) viram tokens |
| Fonte | 0 | 0 | Todo `font-size` já era `var(--fs-*)`; não há `font-family` literal |
| Raio | 0 | 0 | O arquivo não tem raio |

O plano media o trio recompensa + pos-partida + convite-mesa em 60; pos-partida e convite-mesa já saíram (#493, #492).
Medido sozinho hoje, o recompensa.css tinha 24.

## Trocas de espaço (passo mais próximo)

| Linha | Seletor | Antes | Depois | Desvio |
|--:|---|---|---|---|
| 2 | `.fim-recompensa` | `margin: 0.8rem 0 0.4rem; padding: 0.7rem 0.9rem` | `espaco 0 compacto` / `espaco amplo` | −0,8 / −0,4 / +0,8 / +1,6 px |
| 4 | `.rec-titulo` | `margin: 0 0 0.4rem` | `0 0 compacto` | −0,4 px |
| 5 | `.rec-numeros` | `gap: 0.3rem 1.2rem` | `minimo amplo` | −0,8 / **−3,2 px** |
| 6 | `.rec-contador` | `gap: 0.4rem` | `compacto` | −0,4 px |
| 10 | `.rec-itens` | `gap: 0.4rem; margin: 0.6rem 0 0` | `compacto` / `grupo 0 0` | −0,4 / −1,6 px |
| 11 | `.rec-item` | `padding: 0.4rem 0.6rem` | `compacto grupo` | −0,4 / −1,6 px |
| 13 | `.rec-item-topo` | `gap: 0.6rem` | `grupo` | −1,6 px |
| 26 | `.rec-nivel` | `margin-top: 0.6rem; padding: 0.5rem 0.7rem` | `grupo` / `grupo espaco` | −1,6 / 0 / +0,8 px |
| 28 | `.rec-nivel-lista` | `margin: 0.3rem 0 0; padding-left: 1.1rem` | `minimo 0 0` / `amplo` | −0,8 / −1,6 px |
| 29 | `.rec-eco` | `margin-top: 0.6rem` | `grupo` | −1,6 px |
| 30 | `.rec-eco p` | `margin: 0.2rem 0` | `minimo 0` | +0,8 px |
| 41 | `.rec-convite` | `margin-top: 0.8rem; padding: 0.7rem 0.9rem` | `espaco` / `espaco amplo` | −0,8 / +0,8 / +1,6 px |
| 42 | `.rec-convite h4` | `margin: 0 0 0.3rem` | `0 0 minimo` | −0,8 px |
| 43 | `.rec-convite p` | `margin: 0 0 0.5rem` | `0 0 grupo` | 0 |

Os mesmos arredondamentos de #492/#493/#500: 0,3 → mínimo, 0,4 → compacto, 0,6 → grupo, 0,7/0,8 → espaco, 0,9 → amplo.

## Trocas de cor (S23: raridades do fim da missão)

O inventário (S23) aponta que a tela de recompensa pinta as raridades fora da paleta: épico roxo, raro azul, incomum
verde, enquanto na Mochila o épico é carmim. As cores vão para os tokens que o resto do jogo já usa para raridade
(selo E1 `gravura.css:1533-1537` e Mochila `gravura.css:1634-1638`):

| Raridade | Moldura antes → depois | Rótulo antes → depois |
|---|---|---|
| comum | `--tinta-suave` (já era token) | — |
| incomum | `#3f7a4a` → `--sepia` | `#2f6439` → `--sepia` |
| raro | `2px #2d5d8a` → `2px --ouro` | `#24507a` → `--ouro-texto` |
| épico | `2px #6b3f8f` + anel `#6b3f8f` 25% → `--carmim` nos dois | `#5a3279` → `--carmim` |
| lendário e mítico | `3px double #a86d12` + brilho `#d79a2b` 55% → `--ouro` nos dois | `#7d4f08` → `--ouro-texto` |

Contraste do rótulo no papel claro: sépia 7,5:1, ouro-texto 5,5:1, carmim 7,1:1 (antes 5,4 a 7,5:1). **No tema
escuro o ganho é grande:** os hex fixos não trocavam com o tema e os rótulos RARO, ÉPICO e LENDÁRIO quase sumiam no
papel escuro (ver `lado-a-lado/*-dark-2-meio.png`); os tokens trocam (#ccae88, #cfa94a, #e07a7f).

**Por que não "o token mais perto" pela distância de cor (ΔE):** pela distância pura o épico roxo cairia em
`--mitico` (ΔE 10), justamente a cor que o `styles.css` separou do épico ("épico e mítico deixam de ter a mesma cor"),
e o `--mitico` é cor de decisão (D3). O azul não tem token perto (o mais perto, `--fixo-anil-escuro`, está a ΔE 37).
O verde iria para `--fixo-verde-mata`, que não acompanha o tema. Os tokens das raridades do próprio jogo resolvem os
três casos e fecham a S23 ("na Mochila o épico é carmim"). Tabela ΔE no fim deste arquivo.

## Literais que ficam (com motivo)

- **Valores de reserva dentro de `var()`** (`var(--ouro, #b08a3e)`, `var(--fs-xl, 1.3rem)`, `var(--titulo, serif)`...):
  nunca valem (o `styles.css` carrega antes) e o portão não os conta. Ficam como nas frentes #499/#500. Alguns já não
  batem com o token (`--fs-min, 0.75rem` × 0,875; `--fs-xl, 1.3rem` × 1,25; `--fs-2xl, 1.6rem` × 1,45): limpeza
  possível para a mesa, sem efeito na tela.
- `translateY(6px)` e `scale(0.96)` da entrada (l. 38) e `letter-spacing` em `em`: não são espaço de layout nem medidos.
- Larguras de borda (1/2/3 px) e o raio do brilho (14 px): não são token no projeto.
- **Nenhuma cor D1–D12 neste arquivo.** O mítico continua dourado, junto do lendário, como antes: dar a ele o
  `--mitico` (violeta, D3) seria levar uma cor de decisão para esta tela, e não mexi.

## Provas

- **stylelint:** `stylelint-antes.json` 24 → `stylelint-depois.json` 0.
- **Estilos computados** (`ferramentas/capturar.mjs` + `comparar.py` → `comparacao.txt`): tela de recompensa
  pós-missão no servidor falso (missão encerrada pelo mesmo caminho do servidor, `preencherPainel` com
  `objetivoStatus: "concluida"` e uma recompensa com XP com motivo, Runas, Diamantes, um item de cada raridade, subida
  de nível, eco e convite da Guilda). 6 vistas (360×640, 412×892, 1366×768 × claro/escuro), 372 nós, 7.068
  propriedades: **504 mudaram, 396 de espaço e 108 de cor, todas as previstas nas tabelas acima; 0 de fonte e raio**.
  A página não rola de lado em nenhuma vista. O maior efeito somado é o cartão inteiro ~12,5 px mais baixo.
- **Prints** em `antes/`, `depois/` e `lado-a-lado/`: 18 de cada (3 telas × 2 temas × topo/meio/fim do cartão). Nada
  corta, nem quebra linha diferente, nem sai da tela.
- **pytest focado: 93 passed.** `test_fase2_frente_c test_peso_do_front test_cota_estaticos test_csp_estilo
  test_paleta_fixa test_contratos_contrapeso` → 44 passed; vizinhança da pós-partida `test_fase1d_rank_liga
  test_liga_duelo test_liga_mesa test_liga_motor test_emblemas_ligas test_xp_teto_recompensa test_aventura_tela` →
  49 passed (logs em `f3-recompensa-provas/logs/`).
- **Peso:** o recompensa.css não está na primeira tela (`test_fase2_frente_c` confere; carrega tarde, só no fim da
  missão), então a primeira tela não muda. O próprio arquivo: 3.751 → 4.274 B, gzip 1.353 → **1.417 B (+64)**.

## Divergências (nomeadas)

1. **Cor pela convenção de raridade do jogo, não pelo ΔE puro** (motivo acima). Muda o desenho: raro deixa de ser
   azul e épico deixa de ser roxo. É a S23 do inventário, mas quem aprova o visual final é a mesa ou o Erick.
2. **Comum e incomum ficam quase iguais no tema claro** (moldura `--tinta-suave` #4e3620 × `--sepia` #5a3f27). O
   rótulo escrito segue diferenciando, como no selo E1 ("sempre com o nome escrito"). Se a mesa quiser mais distância,
   a saída de uma linha é o comum em `--filete`, igual à Mochila; não fiz porque a linha do comum já era token.
3. **Raro e lendário no mesmo ouro; épico no mesmo carmim do cartão "Nível N!"**: diferenciam-se pela moldura (2 px ×
   dupla de 3 px com brilho) e pelo rótulo, como na Mochila.
4. **`.rec-numeros` perde 3,2 px de vão entre XP, Runas e Diamantes** (1,2 → 1rem): é o único desvio acima de 1,6 px;
   1,2rem fica mais perto de 1 que de 1,5.
5. **S24, S25 e S3 não estão neste arquivo** (pos-partida.css e convite-mesa.css). O pedido limitava a frente ao
   recompensa.css, então essas cores continuam como estão. O desfecho da F4e no plano (23/12) aprovou halo, ponto e
   mola; não há registro sobre o roxo S24, então não há o que seguir aqui.
6. **Caixa dentro de caixa** (Regra 10): os itens, o cartão de nível e o convite têm moldura dentro da moldura da
   `.fim-recompensa`. Era assim antes e não é desta frente (tokens); fica registrado para a mesa.
7. **Ambiente:** o `/tmp` (tmpfs de 512 MB, compartilhado) encheu durante a rodada com o `pytest-of-root` de outra
   sessão. Não apaguei nada alheio; banco, TMPDIR e provas desta frente ficam em `f3-recompensa-provas/`. A 1ª
   rodada do pytest (tudo junto, -n 4) passou de 20 min e foi parada pelo limite do terminal, sem resultado; refeita
   em duas partes, deu os 93 passed acima. Só esses números valem.

## Anexo: distância de cor (ΔE76 em Lab) das cores S23 aos tokens

| Cor | Mais perto | 2º | 3º |
|---|---|---|---|
| #3f7a4a (incomum) | `--fixo-verde-mata` 6 | `--fixo-verde-musgo` 10 | `--fixo-verde` 11 |
| #2d5d8a (raro) | `--fixo-anil-escuro` 37 | `--fixo-cinza-pedra` 39 | `--fixo-couro-claro` 44 |
| #6b3f8f (épico) | `--mitico` 10 | `--fixo-violeta` 17 | `--fixo-anil-escuro` 18 |
| #a86d12 (lendário) | `--ouro` 13 | `--fixo-ocre` 17 | `--ouro-texto` 25 |
| #d79a2b (brilho) | `--ouro` 18 | `--fixo-ouro-palido` 21 | `--fixo-ouro-claro` 24 |
| #7d4f08 (rótulo lendário) | `--ouro-texto` 12 | `--fixo-ocre` 12 | `--fixo-bronze` 20 |
