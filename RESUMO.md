# RESUMO — F3 (tokens): admin.css nos tokens do jogo (cartão 108)

Branch `caju/f3-admin-css` (worktree `rpg-f3-conta3-admin`), base `d75aaacf` (main pós-#499). Ordem do Erick de
24/12 (todos no anti-IA). **Sem push e sem PR**: a mesa publica. Só `static/admin.css` e este RESUMO mudam.

**Stylelint (config da casa): 91 → 15.** Espaço 82 → 9, cor 2 → 0, fonte 2 → 1, raio 5 → 5. Os 15 que ficam são
falsos positivos da F3.1 ou literais fora da faixa da escala, cada um com motivo abaixo. Visual: a tela de acesso
restrito não muda nem 1 pixel. No painel, a deriva é de −2,4 a +1,6 px por linha de tabela, a ficha do diálogo a 412 px passa
de 2 para 3 colunas (reflow da grade `auto-fill`), e o Selo Pro troca o
amarelo de IA pelo ouro da paleta. 132 OK e 0 FALHA nos dois lados.

## Checkpoint

- [x] 1. Stylelint antes: 91 (82 espaço, 5 raio, 2 cor, 2 fonte), igual à medição do plano.
- [x] 2. Prints antes: feitos junto com o 5, na mesma página, trocando só o `admin.css` (antes = cópia da base).
- [x] 3. Migração: `51bb7f14` espaço, `0eb0c439` fonte, `179445dd` cor S40, `7b1d7ee9` célula do cartão volta a
  0.15rem. Raio: nada muda.
- [x] 4. Stylelint depois: 15 (era 14 antes do `7b1d7ee9`, que devolve o 0.15rem da linha 60).
- [x] 5. Prints depois (66 + 66, 132 OK / 0 FALHA), diferença de pixels e medição das caixas.
- [x] 6. Testes focados: 1181 passed, 41 skipped. Peso medido.
- [x] 7. RESUMO final.

## Trocas por categoria

**Espaço: 103 valores em 82 declarações viram `--espaco-*`, sempre pelo passo mais perto.** O stylelint conta um
aviso por declaração; uma declaração como `padding: 0.4rem 0.9rem` tem 2 valores.

| Antes | Depois | Valores | Linhas |
|---|---|--:|---|
| 0.15rem | `--espaco-minimo` | 4 | 18, 98, 120, 130 (mesmo caso do #492) |
| 0.2rem | `--espaco-minimo` | 5 | 10, 11, 35, 62, 83 |
| 0.25rem | `--espaco-minimo` | 5 | 4, 13, 16, 97, 120 |
| 0.3rem | `--espaco-minimo` | 8 | 23, 54, 68, 69, 71, 80, 101, 139 |
| 0.35rem | `--espaco-compacto` | 3 | 29, 46, 55 |
| 0.4rem | `--espaco-compacto` | 11 | 7, 18, 20, 22, 37, 59, 85, 100, 101, 109, 126 |
| 0.45rem | `--espaco-grupo` | 1 | 41 |
| 0.5rem | `--espaco-grupo` | 20 | 6, 9, 12, 22, 26, 27, 28, 30, 31, 32, 37, 41, 72, 73, 75, 76, 79, 108, 111, 122 |
| 0.55rem | `--espaco-grupo` | 1 | 55 |
| 0.6rem | `--espaco-grupo` | 6 | 32, 59 (2×), 69, 100, 126 |
| 0.7rem | `--espaco` | 5 | 23, 71, 80, 95, 126 |
| 0.75rem | `--espaco` | 12 | 6, 9, 15, 16, 27, 30, 72, 73, 97 |
| 0.8rem, 0.85rem | `--espaco` | 2 | 95 |
| 0.9rem | `--espaco-amplo` | 2 | 7, 81 |
| 16px | `--espaco-amplo` | 1 | 2 (16px = 1rem) |
| 1rem | `--espaco-amplo` | 11 | 4, 6, 9, 26, 31, 60 (gap), 74, 83, 137, 139 |
| 1.1rem | `--espaco-amplo` | 5 | 74, 81, 105, 129 |
| 1.4rem | `--espaco-largo` | 1 | 115 (margem do gráfico de reservas; 1,6 px do passo) |

Mais duas trocas que andam juntas: o padding do diálogo de fichas (`0.9rem 1.1rem 1.1rem`) virou
`var(--espaco-amplo)`, um valor só porque os três lados ficaram iguais. O `top: -0.9rem` do cabeçalho grudado
(`.fichas-topo`, linha 83), que existe para compensar esse padding, virou `calc(-1 * var(--espaco-amplo))`. Sem isso,
sobraria uma fresta de 1,6 px acima do cabeçalho quando a ficha rola (ver divergência 3).

**Fonte (2 → 1):** `font-family: "IM Fell English SC", serif` → `var(--titulo)` (13). O token tem a mesma família
primeiro e só acrescenta fontes de reserva. A regra é sobrescrita pela linha 139 (`font:` abreviado), então o
desenho não muda. O `0.8em` do contador de Pagamentos fica (ver abaixo).

**Cor (2 → 0), item S40 do inventário.** Nenhuma das cores do admin cai em D1–D12. O painel segue o tema, mas estes
elementos têm cor própria nos dois temas, então o destino é a paleta fixa (`--fixo-*`):

| Antes | Depois | ΔE76 | Onde | Contraste |
|---|---|--:|---|---|
| `#f5c542` (fundo do Selo Pro) | `--fixo-ouro-palido` `#d1ae5e` | 24,9 (o mais perto) | 112 | texto/fundo 9,84 → **7,45** (AAA) |
| `#2a2100` (texto do Selo Pro) | `--fixo-couro` `#2e2014` | 9,9 (o mais perto) | 112 | idem |
| `#3f7d3a` (bolinha "online") | `--fixo-verde-folha` `#3f8f4f` | 8,4 (o 2º mais perto) | 47 | contra o papel: claro 3,88 → 3,11, escuro 3,39 → **4,23** |
| `#3f7d3a` (filete do resultado do reset) | `--fixo-verde-folha` | 8,4 | 73 (abreviado `border-left`, fora do contador) | idem |

O verde mais perto é `--fixo-verde-musgo` (ΔE 7,5), mas ele cai para **2,63:1** no tema escuro e fica abaixo dos 3:1
de elemento não textual (WCAG 1.4.11). Por isso usei o segundo mais perto (divergência 2). O filete da linha 73 é a
mesma cor S40 numa propriedade abreviada. Migrei junto para o admin não ficar com duas versões do mesmo verde.

**Raio (5 → 5):** nada muda. Ver tabela abaixo.

## Literais que ficaram, com motivo (15 no stylelint)

| Linha | Valor | Motivo |
|---|---|---|
| 2 | `padding: … 2rem` (base do `body`) | Acima de 1,5rem: livre pela escala. O `16px` da mesma declaração virou token |
| 7 | `margin-bottom: -1px` | px que não é 16px: a aba ativa encosta no filete de baixo |
| 13 | `margin: 1.25rem 0 …` | Equidistante de 1rem e 1,5rem: livre (o mesmo caso do #499). A regra é sobrescrita pela linha 139 de qualquer forma. O `0.25rem` da mesma declaração virou token |
| 60 | `padding: 0.15rem 0` (célula da tabela em modo cartão, ≤ 48,99rem) | **Escolha desta frente** (divergência 1): o passo mais perto somava +3,2 px **por célula**, cerca de 10 células por conta |
| 106, 138 | `margin: 0.1rem 0` | Abaixo de 0,15rem: livre |
| 107 | `padding: 3rem 0` | Acima de 1,5rem |
| 111 | `padding: 0.05rem …` (Selo Pro) | Abaixo de 0,15rem. O `0.5rem` da mesma declaração virou token |
| 114 | `gap: 2px` | px (vão entre as barras do gráfico) |
| 29 | `font-size: 0.8em` | Falso positivo da F3.1 (`em` é livre): o contador acompanha a fonte da aba |
| 46 | `border-radius: 50%` | Falso positivo da F3.1 (círculo da bolinha) |
| 29, 111 | `border-radius: 999px` | Pílula (contador de Pagamentos e Selo Pro). Já coberta pelo #455/#460 (A79): conferido, não existe token de pílula, nada duplicado |
| 86 | `border-radius: 0.3rem` (checkbox) | Não há token equivalente. `--botao-raio` é 0,5rem e `--cartao-raio` 0,6rem: numa caixa de 1,25rem, isso deixaria a caixa visivelmente redonda |
| 117 | `border-radius: 4px 4px 0 0` (barra do gráfico) | Não há token equivalente, e é px |

Fora do contador e sem mudança: `rgb(20 12 6 / 0.55)` do fundo atrás do diálogo (82), o reserva
`var(--carmim, #8c1c22)` (117), larguras, alturas e `vertical-align`. A config não olha essas propriedades.

## Provas (tudo em `~/workspace/orquestracao-claude/f3-admin-provas/`)

- **Stylelint** (`ferramentas/stylelint-tokens.config.cjs`, cópia exata da config da casa; `ferramentas/contar.sh`):
  `stylelint-antes.txt` **91** {espaço 82, raio 5, cor 2, fonte 2} → `stylelint-depois.txt` **15** {espaço 9,
  raio 5, fonte 1}.
- **Prints antes/depois** (`antes/`, `depois/`, 66 cada) feitos por `ferramentas/capturar.cjs`, com servidor falso
  (`RPG_LLM_FAKE=1`, porta 18847, banco próprio em `db/`, semente `ferramentas/semear.mjs`: admin + 3 jogadores com
  herói, saga e relato) e o Chromium 1243 da casa. Telas: 360×640, 412×892 e **1366×768**, temas claro e escuro.
  Estados: "login" (sem sessão o `/admin` mostra o Acesso restrito), as 7 abas do painel (Contas, Heróis,
  Balanceamento, Jogando agora, Relatos, Narrador hoje, Pagamentos), diálogo de fichas e diálogo de reset (estes dois em print da janela visível,
  porque o `fullPage` não mostra o diálogo modal) e uma amostra das cores S40 (`amostra-s40-*`; lado a lado em `amostra-s40-lado-a-lado-360.png`). Cada página é a
  **mesma**, só com o `admin.css` trocado por rota (antes = `ferramentas/admin-antes.css`, a cópia da base).
  **132 OK, 0 FALHA nos dois lados** (sem rolagem horizontal em nenhum estado).
- **Diferença de pixels** (`comparacao.txt`, máscaras em `diferencas/`): Acesso restrito **idêntico** nas 6
  combinações de tela e tema. Altura das páginas do painel, depois − antes:
  | Tela | 360 / 412 | 1366 |
  |---|---|---|
  | Contas (página atrás dos diálogos) | −6 px | +29 px (o nome "Iracema Duarte de Albuquerque" passa a quebrar em 2 linhas: a tabela automática redistribui as colunas e a coluna "Vida em missão" fica 1,3 px mais estreita) |
  | Heróis | −1 | +5 |
  | Balanceamento | −7 | +1 |
  | Jogando agora | −1 | mesma altura |
  | Relatos | −2 / −3 | −2 |
  | Narrador hoje | −71 (31 cartões × −2,3 px: margem 0,6→0,5rem) | +47 (31 linhas × +1,6 px: célula 0,45→0,5rem) |
  | Pagamentos | −8 | mesma altura |
- **Medição das caixas** (`medidas.json`, `ferramentas/analisar.py`): todo nó do `.admin` medido nos dois lados.
  Fora os acúmulos da tabela acima, a deriva por elemento é de 0,4 a 3,2 px (botões 0,3/0,7rem → 0,25/0,75rem,
  1,6 px de cada lado no cabeçalho da ficha), com duas exceções que são **reflow**, não deriva:
  - **Ficha do diálogo, a 412 px:** as grades `.ficha-nums`/`.ficha-attrs` (`auto-fill, minmax(6.5rem, 1fr)`)
    passam de **2 para 3 colunas**, e o cartão fica 114 px mais baixo. A grade ganha 6,4 px de largura (padding do
    diálogo 1,1→1rem e do cartão 0,85→0,75rem) e o vão cai 0,4→0,375rem. Com isso, o ponto em que cabem 3 colunas
    desce de ~415 px para ~408 px de tela. A 360 e a 1366 o número de colunas não muda (o cartão fica −26 px e +3 px de altura).
    Print em `dialogo-fichas-*-412x892.png`.
  - Linha do nome comprido em Contas a 1366 (acima) e um `<em>` da ficha a 1366, que fica mais largo sem mudar de
    altura.
  Na primeira rodada, com a célula do cartão em `--espaco-minimo`, as Contas a 360 cresciam **+123 px** e o
  Narrador **+511 px**. Daí veio o `7b1d7ee9` (divergência 1).
- **Cores por estilo computado** (`logs/capturar.log`), iguais nas 3 telas e nos 2 temas: Selo Pro
  `rgb(245,197,66)/rgb(42,33,0)` → `rgb(209,174,94)/rgb(46,32,20)`. Bolinha e filete do reset `rgb(63,125,58)` →
  `rgb(63,143,79)`.
- **Testes focados**: os 100 arquivos de `tests/` que leem CSS ou falam do admin (`testes-css.txt`:
  `test_ux5_icones`, que fixa o checkbox do admin, `test_admin_*`, `test_csp_estilo`, `test_paleta_fixa`,
  `test_peso_do_front`, `test_cota_estaticos`, `test_vida_presa`, …): **1181 passed, 41 skipped**
  (`logs/pytest-focados.log`). Os skips são de PostgreSQL descartável e de `node` dentro de teste, que não se aplicam
  aqui. ruff não se aplica (só CSS). Não há teste JS nem checador de tela do admin em `scripts/ux/`.
- **Peso** (`peso.txt`): a primeira tela não muda: **243.546 B gzip (237,8 KB ≤ 240)**, e o `admin.css` não entra
  nela (só carrega no `/admin`). O próprio arquivo: 3.048 → **3.076 B** minificado + gzip (+28 B; bruto 14.897 →
  16.226 B). Ver divergência 4.
- Sem pin para trocar: o `?v=1` do `admin.html` é trocado pelo hash do conteúdo ao servir (`app/estaticos.py`).

## Divergências e notas

1. **Linha 60 fica `0.15rem`, contra a regra mecânica (e o #492).** Pela regra, 0,15rem vai para
   `--espaco-minimo`, e assim ficou nas outras 4 ocorrências. Esta é a célula da tabela em modo cartão no celular,
   que se repete cerca de 10 vezes por conta: com o token, cada conta ganhava uns 40 px (+123 px na lista de 3
   contas, +511 px no Narrador a 360), e isso cresce com o número de contas. Está na faixa da escala, então é
   **decisão para a mesa**: trocar é mudar um valor numa linha.
2. **Bolinha "online": usei o 2º verde mais perto (`--fixo-verde-folha`, ΔE 8,4), não o 1º (`--fixo-verde-musgo`,
   ΔE 7,5).** O 1º reprova o 3:1 de elemento não textual no tema escuro (2,63:1). O folha passa nos dois temas (3,11 e
   4,23).
3. **Duas mudanças fora das propriedades que o stylelint conta**, para manter o que já andava junto: o `top` do
   cabeçalho grudado da ficha (segue o padding do diálogo) e o filete verde do resultado do reset (é a mesma cor S40,
   escrita no `border-left` abreviado).
4. **"Peso não sobe":** a primeira tela não muda. O `admin.css` sobe 28 B no gzip porque `var(--espaco-grupo)` é
   mais comprido que `0.5rem`. É o mesmo efeito do #499 (+44 B). Só o admin baixa esse arquivo.
5. **Selo Pro muda de cor de propósito:** o amarelo `#f5c542`, que não existe na paleta, vira o ouro pálido
   `--fixo-ouro-palido`. É o que o S40 pede ("migram para o token mais perto"). O contraste cai de 9,84 para 7,45 e
   continua AAA.
6. **Protocolo, por ordem do Caju:** sem `docs/fases/fase-*.md` e sem marcar `docs/mapa-do-que-falta.md` ("NÃO toque
   em nenhum outro arquivo"). O checkpoint vivo foi este RESUMO, commitado a cada passo. Se a mesa quiser o item
   marcado no mapa, é uma linha no PR.
7. **Observação pré-existente, fora do escopo:** a 360 px a caixa do diálogo "Resetar vida?" mede 365 px de largura
   (368 px antes), um pouco mais que a tela, apesar do `max-width: min(26rem, calc(100vw - 2rem))`. Não investiguei
   a causa (o padding e a borda fora do `max-width` não explicam sozinhos os 365 px). Fica para uma frente de layout.
8. **Linhas 13 e 139:** a `.subtitulo-painel` é declarada duas vezes, e a segunda sobrescreve a primeira inteira.
   Migrei as duas sem apagar nada (apagar é refatoração, outra frente).
