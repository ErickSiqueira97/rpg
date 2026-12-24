# RESUMO — F3 (tokens): hud-missao.css nos tokens do jogo (cartão 108)

Branch `caju/f3-hud-missao` (worktree `rpg-f3-sasa-hud`), base `018e4621` (main pós-#495). Ordem do Erick de
24/12 01:23 (todos no anti-IA). **Sem push e sem PR**: a mesa publica. Só `static/hud-missao.css` e este RESUMO mudam.

**Stylelint (config da casa): 68 → 26. Espaço 37 → 6**, e os 6 são falso positivo da F3.1 (3) ou literal sem passo
perto (3). Visual: deriva máxima de 1,6 px por valor, 4,9 px acumulados só dentro do menu "⋯". Checadores do HUD
verdes antes e depois.

## Checkpoint

- [x] 1. Stylelint antes: 68 (37 espaço, 16 cor, 2 raio, 13 fonte), igual à medição do plano.
- [x] 2. Prints antes (checar-hud-missao, servidor falso 18821): 229 OK, 0 FALHA.
- [x] 3. Migração no CSS: `fee0460c` (43 trocas em 36 linhas).
- [x] 4. Stylelint depois: 26.
- [x] 5. Prints depois (229 OK, 0 FALHA), diferença de pixels e medição A‑B‑A na mesma página.
- [x] 6. 616 testes focados passaram, JS 5/5, checadores da vizinhança, peso.
- [x] 7. RESUMO final.

## Trocas por categoria

**Espaço (31 declarações, 37 → 6), escala de 6 passos, passo mais perto:**

| Antes | Depois | Onde (linha) | Deriva |
|---|---|---|---|
| 0.15rem | `--espaco-minimo` | `.hud-delta` padding (98), `.hud-menu-secao-titulo` margem de baixo (192) | +1,6 px (mesmo caso do #492) |
| 0.2rem | `--espaco-minimo` | `.hud-alvo-linha` margem (134) | +0,8 |
| 0.25rem | `--espaco-minimo` | `.hud-menu-alca` (185), `.hud-menu-item` padding lateral (194) | 0 |
| 0.3rem | `--espaco-minimo` | `.hud-barras` gap (67), `.hud-contexto-conteudo` gap de linha (132) | −0,8 |
| 0.35rem | `--espaco-compacto` | `.hud-aviso` margem (112), `.hud-contexto` padding (125), `.hud-ordem-completa li` (161), `.hud-pe` margem (165) | +0,4 |
| 0.375rem | `--espaco-compacto` | `.hud-missao-conteudo` padding (52) | 0 |
| 0.4rem | `--espaco-compacto` | `.hud-aviso` (112), `.hud-linha` gap (70), `.hud-alvo-linha` gap (134), `.hud-menu-item` (194), `h2` do sem-turnos (206) | −0,4 |
| 0.45rem | `--espaco-grupo` | `.hud-pe` gap (165) | +0,8 |
| 0.5rem | `--espaco-grupo` | 51, 141, 185, 187, 191, 201 (padding-top), 206, 208 | 0 |
| 0.6rem | `--espaco-grupo` | `.hud-iniciativa` gap (140), contexto do diálogo (150) | −1,6 |
| 0.75rem | `--espaco` | 112, 147, 187, 192, 200 | 0 |
| 0.9rem | `--espaco-amplo` | `.hud-contexto-conteudo` gap de coluna (132) | +1,6 |
| 1rem | `--espaco-amplo` | 161, 174 (inclusive dentro do `calc(… + env(safe-area-inset-bottom))`), 207 | 0 |
| 1.5rem | `--espaco-largo` | `.hud-ordem-completa` padding-left (160) | 0 |

**Fonte (13 → 4), só onde o `--fs-*` tem o mesmo valor:** 0.75rem → `--fs-xs` (92); 0.875rem → `--fs-sm` (87, 141,
145, 158, 165); 1rem → `--fs-md` (77, 157); 1.25rem → `--fs-xl` (190). Deriva 0.

**Cor (16 → 14), só onde o `--fixo-*` é o mesmo hex:** `fill: #8c1c22` → `var(--fixo-carmim)` (80);
`stroke: #1d160d` → `var(--fixo-noite)` (81). Deriva 0. A faixa do HUD é escura nos dois temas, então só serve a
paleta fixa (`--fixo-*`); os tokens de tema (`--tinta`, `--ouro`…) virariam claros no tema claro.

**Raio (2 → 2):** nada muda (ver abaixo).

## Literais que ficaram, com motivo (26)

| Linha | Valor | Motivo |
|---|---|---|
| 42, 125 | `margin: calc(-1 * var(--respiro, 1rem))` | Falso positivo da F3.1 (`var()` dentro de `calc()`). O resíduo que o #492 já previa |
| 174 | `padding: … calc(var(--espaco-amplo) + env(safe-area-inset-bottom))` | Mesmo falso positivo: antes o aviso era o `1rem` literal, agora é o `calc()` com `var()`. O `1rem` virou token |
| 69, 181 (2×), 201 | `1.25rem` (gap das barras no tablet, padding do menu lateral, margem do "Abandonar") | Equidistante de 1rem e 1,5rem: "intermediário sem passo perto" segue livre (comentário da escala em `styles.css`). Arredondar seria escolher 4 px para um lado; decisão da mesa |
| 134, 200 | `font-size: 0.9375rem` (15 px) | Nenhum `--fs-*` igual. O mais perto é `--fs-base` 0,95rem (+0,2 px). Candidato para a mesa |
| 155, 206 | `font-size: 1.3rem` | Nenhum `--fs-*` igual. O mais perto é `--fs-xl` 1,25rem (−0,8 px). Candidato para a mesa |
| 44, 58, 76, 112, 153 | `color: #ecdfc4` | Nenhum `--fixo-*` igual (`--fixo-pergaminho` é `#eadfc4`, outro hex). `#ecdfc4` só existe como `--tinta` do tema escuro, e o HUD não segue tema |
| 73, 87 | `color: #d4bb98` | Idem: só existe como `--tinta-suave` do tema escuro |
| 91, 101; 80 (stroke) | `#e07a7f` | Idem: só existe como `--carmim` do tema escuro. A linha 91 também é fixada por `test_hud_missao.py` |
| 103; 86 (fill e stroke) | `#cfa94a` | Idem: só existe como `--ouro` do tema escuro |
| 102 | `color: #a9d79a` | `--fixo-verde-claro` é o mesmo hex, **mas** `test_medidas_e_cores_do_desenho` fixa o literal `.hud-delta[data-tipo="cura"] { color: #a9d79a; }`. Mudar o teste é mexer em outro arquivo (fora do escopo) e não vou enfraquecer um teste. Pode ir junto num PR que atualize o teste |
| 152 | `border-radius: 50%` | Falso positivo da F3.1 (círculo do retrato) |
| 185 | `border-radius: 999px` | Pílula da alça; não existe token de pílula. O plano manda conferir depois do #455/#460 (A79), sem duplicar |

Fora do contador e sem mudança: hex dentro de propriedades abreviadas (`background: #1d160d`, `border-bottom: 1px solid
#3a2f22`…) e o `+ 0.5rem` do `scroll-padding-top` (21). A config só olha as propriedades longas da lista, e mexer
nelas sairia da medição. Fica para a catraca da F5, se a mesa quiser.

## Provas (tudo em `~/workspace/orquestracao-claude/f3-hud-provas/`)

- **Stylelint** (`ferramentas/stylelint-tokens.config.cjs`, cópia exata da config da casa; `ferramentas/contar.sh`):
  `stylelint-antes.txt` 68 {espaço 37, cor 16, raio 2, fonte 13} → `stylelint-depois.txt` 26 {espaço 6, cor 14,
  raio 2, fonte 4}.
- **Prints** antes/depois: `antes/` e `depois/`, 45 cada. Solo (normal, crítico, combate, diálogo, menu "⋯", sem
  turnos, opções de turnos) e mesa em grupo (normal, menu) em 360×640, 412×892, 768×1024, 1024×768 e **1366×768**.
  Gerados pelo `scripts/ux/checar-hud-missao.mjs` da casa (servidor falso `RPG_LLM_FAKE=1`, porta 18821, Chrome
  chromium-1243): **229 OK, 0 FALHA nos dois lados**. Diferença de pixels: `comparacao.txt` e máscaras em `diferencas/`.
- **Medição A‑B‑A** (`ferramentas/medir-ab.mjs`, a cópia do checador, que em cada print troca só o `hud-missao.css`
  na mesma página: depois → antes → depois, e lê a caixa de todo nó `.hud-*` e dos painéis): 45 estados,
  `ab/ab.json` e `ab-analise.txt`. **Deriva máxima 4,9 px**. O que se mexe:
  - `.hud-delta` 3,2 px mais largo (padding 0,15→0,25rem dos dois lados). Fica invisível fora do "−17 PV".
  - `.hud-iniciativa` 3,2 px mais estreito (2 vãos de 0,6→0,5rem), e o "Ordem" anda 3,2 px.
  - Menu "⋯": cada título de seção ganha 1,6 px (0,15→0,25rem). Somados, 3,2 px (solo, 2 seções) e 4,9 px (mesa,
    3 seções) nos itens de baixo, dentro do painel que rola. Nenhum alvo de toque muda de tamanho (44 px).
  - Faixa contextual e barras do HUD: ±0,4 a 1,6 px. A altura do HUD (56/64/68 px) não muda.
  - 13 estados tiveram nó instável (A ≠ A', o pulso do crítico e a animação do delta). Esses nós ficaram fora da
    comparação.
- **Testes focados**: os 66 arquivos de `tests/` que leem CSS (`test_hud_missao`, `test_paleta_fixa`,
  `test_peso_do_front`, `test_mesa_espelho_topo`, `test_ux*`, …): **616 passed**. `node --test
  tests/js/hud-missao.test.mjs`: 5/5. ruff não se aplica (só CSS).
- **Checadores da vizinhança** (servidor falso com `CHARACTERS_FREE=3`, logs em `logs/`):
  | Checador | Resultado |
  |---|---|
  | `checar-hud-missao` | 229 OK, 0 FALHA (antes e depois) |
  | `checar-mesa-topo` | 117 OK, 0 FALHA |
  | `checar-hud` | 122 OK, 0 FALHA |
  | `checar-tablet` | 798 OK, 23 FALHA. **Com o `hud-missao.css` da main, no mesmo servidor, as mesmas 23** (`logs/checar-tablet-main.log`): Perfil "Retrato e corpo" 40 px, filtros da Loja 37 px, `chip-escolha` do Treino 37 px, "Regras: SRD" da Loja 40 px, `arv-dons-botao` coberto na Árvore. Nenhuma é tela de missão. Já falhavam na main |
- **Peso**: a primeira tela não muda: **243.588 B gzip (237,9 KB ≤ 240)**, e o `hud-missao.css` não entra nela
  (`test_hud_fora_da_primeira_tela`). O próprio arquivo, que baixa à parte ao entrar na missão: 3.043 → 3.087 B
  (minificado + gzip, +44 B; `var(--espaco-…)` é mais comprido que `0.5rem`).
- Sem pin para trocar: `app/estaticos.py` troca o `?v=` pelo hash do conteúdo (como no #492/#493).

## Divergências e notas

1. **Sequência (cartão 105):** o plano dizia "hud-missao.css depois do cartão 105 (mesmo arquivo)". O 105 segue na
   fila como DESENHO não implementado; a ordem de hoje é fechar o anti-IA, então a migração vai agora e o **105
   rebaseia sobre ela** quando sair. Os conflitos devem ser só de valor (literal → `var()`), linha a linha.
2. **Protocolo, por ordem do Caju:** sem `docs/fases/fase-*.md` e sem marcar `docs/mapa-do-que-falta.md` ("NÃO toque
   em nenhum outro arquivo"). O checkpoint vivo foi este RESUMO. Se a mesa quiser o item marcado no mapa, é uma linha
   no PR.
3. **"2 cores?" do pedido:** a medição tem **2 raios e 16 cores** (o plano lista Espaço, Raio, Cor e Fonte). Coincide
   que só **2 cores** podiam migrar sem mudar o visual nem o teste.
4. **`#a9d79a` → `--fixo-verde-claro`** ficou de fora só por causa do teste que fixa o literal (ver tabela).
5. **Candidatos para a mesa decidir** (cada um é um número numa linha): `1.25rem` (3×, para 1rem ou 1,5rem),
   `0.9375rem` → `--fs-base` (+0,2 px), `1.3rem` → `--fs-xl` (−0,8 px), e se `#ecdfc4`/`#d4bb98`/`#e07a7f`/`#cfa94a`
   ganham `--fixo-*` (token novo, fora desta frente). Com tudo isso, o arquivo cairia para os 5 falsos positivos da F3.1.
6. A máquina estava carregada (load até 9, 0,5 GB livres): a 1ª e a 2ª rodada da medição A‑B‑A caíram com "Page
   crashed" no `goto`. A 3ª, com `--disable-dev-shm-usage` só na cópia de medição, rodou inteira. Nenhuma asserção
   falhou em nenhuma rodada.
