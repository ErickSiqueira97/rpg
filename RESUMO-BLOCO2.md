# RESUMO — F3 (tokens): `ux.css`, bloco 2 de 3 (cartão 108)

Branch local `caju/f3-ux-css-bloco2` (worktree `rpg-f3-conta2-ux`, conta 2), criada do head final do bloco 1
(`43fa93f1`, branch `caju/f3-ux-css`). **Sem push e sem PR**: a mesa publica e rebaseia depois do bloco 1.
Checkpoint da fase: `docs/fases/fase-f3-tokens-ux-bloco2.md`. O do bloco 1 continua em `RESUMO.md` (não mexi nele).
Provas (persistentes): `~/workspace/orquestracao-claude/f3-ux-provas/bloco2/`.

Commits (um por seção): `4b368396` UX-5 · `4394c001` D1 · `1fb57779` D2 · `97b24988` D3 · `6549620e` C1 Bestiário ·
`305bde8f` UX5-01 · `2fb4fec1` UX5-02 · `339bdafa` UX5-03 · `093e2c37` UX5-04 · `1c212e4a` raio ×4 + cor S29 ·
`5fe65b71` polegar do volume de volta a −0,7rem · checkpoints e este RESUMO. Só `static/ux.css` muda (+ doc da fase e este arquivo).

## Mapa de blocos (atualizado)

Stylelint (`stylelint-tokens.config.cjs`, a mesma de `refatoracao-sem-cara-de-ia-23-12/config/`) no head do bloco 1:
**468** avisos (383 espaço, 71 raio, 10 cor, 4 fonte). Bloco 2 = **210** (168 espaço, 36 raio, 5 cor, 1 fonte): bate com o
mapa medido no bloco 1.

| Bloco | Seções (ordem do arquivo) | Linhas | Antes | Depois | Estado |
|---|---|---|--:|--:|---|
| 1 | topo, UX-1 missão, UX-2 criação, UX-3 saguão e hub, UX-4 secundárias | 1–901 | 233 | 45 (24 espaço, 19 raio, 2 fonte) | feito (branch `caju/f3-ux-css`) |
| **2** | **UX-5** celular (902), **D1** sistema de design (1116), **D2** simetria lobby/hub/Mochila/criação (1175), **D3** simetria Saga/missão/Duelos (1332), **C1** Bestiário (1465), **UX5-01** bloqueio e vazios (1503), **UX5-02** redundância e navegação (1518), **UX5-03** ícones e barra de baixo (1612), **UX5-04** listagens (1721) | 902–1936 | 210 (168 espaço, 36 raio, 5 cor, 1 fonte) | **60** (23 espaço, 32 raio, 4 cor, 1 fonte) | **feito** |
| 3 | UX5-05, UX5-06, retestes de 10/12 e do staging, Aparência em abas, Fase 4.1 (Aventuras), Heróis e Técnicas, F4g | 1937–fim | 213 (191 espaço, 16 raio, 5 cor, 1 fonte) | — | a fazer (próxima fatia) |

**Global: 468 → 318.** As linhas não mudaram de número (a troca é dentro da linha): os intervalos valem para o bloco 3.

Por seção, no bloco 2 (antes → depois): UX-5 50 → 17 · D1 1 → 0 · D2 10 → 3 · D3 15 → 3 · C1 13 → 1 · UX5-01 4 → 0 ·
UX5-02 20 → 5 · UX5-03 22 → 16 · UX5-04 75 → 15.

## Trocas do bloco 2, por categoria

**Espaço: 152 declarações, 201 valores** (UX-5 34/49, D1 1/2, D2 7/8, D3 13/19, C1 12/16, UX5-01 4/5, UX5-02 15/19,
UX5-03 7/9, UX5-04 59/74), passo mais perto. Nenhum desvio passa de 1,6 px:

| De → para | Valores | Desvio |
|---|--:|--:|
| 0,25rem → `--espaco-minimo` | 21 | 0 |
| 0,15 / 0,2 / 0,3rem → `--espaco-minimo` | 8 / 12 / 14 | +1,6 / +0,8 / −0,8 px |
| 0,35 / 0,4rem → `--espaco-compacto` | 20 / 22 | +0,4 / −0,4 px |
| 0,5rem → `--espaco-grupo` | 28 | 0 |
| 0,45 / 0,55 / 0,6rem → `--espaco-grupo` | 8 / 4 / 21 | +0,8 / −0,8 / −1,6 px |
| 0,75rem → `--espaco` | 11 | 0 |
| 0,65 / 0,7 / 0,8 / 0,85rem → `--espaco` | 1 / 2 / 5 / 1 | +1,6 / +0,8 / −0,8 / −1,6 px |
| 1rem → `--espaco-amplo` | 9 | 0 |
| 0,9 / 0,95 / 1,1rem → `--espaco-amplo` | 7 / 1 / 5 | +1,6 / +0,8 / −1,6 px |
| 1,5rem → `--espaco-largo` | 1 | 0 |

Negativos viraram `calc(-1 * var(--token))`: l. 1716 (`.loja-moeda-ajuda`, −0,5rem), l. 1734 (`.folha-baixo-topo`,
−1,1rem, o mesmo passo do padding lateral da folha, que também foi para `--espaco-amplo`), l. 1905 (miniatura da Loja →
Visuais, −0,4rem, o mesmo passo do padding do cartão, `--espaco-compacto`): os sangramentos continuam batendo com o padding
que anulam. Tabela linha a linha: `bloco2/plano-sec{1..9}.txt` (saída do `ferramentas/migrar.py`).

**Raio: 4** (desvio 0, mesmo valor do token): l. 1750 `.registro-tile`, 1763 `.medalha-item`, 1811 tile da Ficha (L8):
`0.5rem` → `var(--botao-raio)`; l. 1857 `.saguao-assento-botao`: `0.6rem` → `var(--cartao-raio)`.

**Cor: 1 dos 5.** l. 1868 "✓ Pronto" do assento da sala (**S29**, não é decisão): `#2f6e3b` → `var(--fixo-verde-mata)`
`#2e6b3a`, ΔE00 **1,06** (limite da casa 3; o 2º mais perto, `--fixo-verde-musgo`, dá 2,59). Os outros 4 ficam (abaixo).

**Fonte: 0** (o único aviso é `clamp()`, falso positivo F3.1). Nenhum `font-family` literal no bloco.

## Literais que ficaram no bloco 2 (60 avisos), com motivo

- **Espaço (23):**
  - falso positivo F3.1, já no token ou função: `calc(-1 * var(…))` l. 1716, 1734, 1905; `calc(var(--toque) + 0.25rem)`
    l. 1344; `var(--espaco, 0.75rem)` l. 1507 (fallback; o portão não acusa);
  - `%`: l. 1035 `padding: 10%`, l. 1679 e 1699 `margin: -12%` (recorte do rosto no avatar); l. 1046 e 1462
    `calc(50% - min(17rem, 35%))` (centra o cartão do carrossel; 17rem acima da escala);
  - equidistantes 1 / 1,5rem: l. 911, 915, 1741 `calc(1.25rem + env(safe-area-inset-bottom))`, l. 1438 `gap: 1.25rem`,
    l. 1727 `padding: … 1.25rem` (o resto migrou);
  - acima de 1,5rem: l. 1329 `gap: 2.5rem`, l. 1707 `padding-right: 2.75rem` (= `--toque`, troca semântica, fora da regra);
  - abaixo de 0,15rem: l. 1060 e 1795 `0.1rem`, l. 1713 `0.125rem`, l. 1887 `gap: 0.1rem`;
  - px ≠ 16: l. 1662 `margin: -1px` (encosto do sublinhado da aba);
  - **literal fixado por teste (1)**: l. 1647 `padding: 0.25rem 1rem` da pílula da aba ativa
    (`test_ux5_icones.py:49` confere a string inteira = 56×32). Não mexi no teste (precedente do #499);
  - **geometria (1)**: l. 932 `margin-top: -0.7rem` do polegar do volume = −(1,75rem − 0,35rem) ÷ 2. Migrou com o resto e
    voltei (`5fe65b71`): com `--espaco` o polegar saía 0,8 px fora do centro do trilho. Ver divergência 2.
- **Raio (32):** `50%` ×16 (círculo, falso positivo F3.1) e `999px` ×12 (pílula, sem token; o bloco 1 já conferiu que não
  há token de pílula). Sem token igual: l. 915 `0.9rem` (bottom sheet do confirmar), l. 1069 `0.3rem` (barrinha do carrossel),
  l. 1647 `1rem` (pílula 56×32, fixada pelo mesmo teste) e l. 1741 `1rem 1rem 0 0` (topo da folha no celular). Precedente do
  bloco 2 da gravura: raio só migra com token de mesmo valor.
- **Cor (4), todas `color-mix()` só de tokens:** l. 1636 `currentColor 22%` (ícone cheio da aba), l. 1767 `var(--tinta) 14%`
  (anel da medalha), l. 1771 `var(--ouro) 18%, var(--papel)` (miolo da medalha), l. 1865 `var(--filete) 55%` (assento "+" vazio).
  Precedente da Árvore (`fase-f3-tokens-arvore.md`, regra 2): `color-mix()` só de `var()` fica. Trocar por um `--fixo-*`
  mudaria a cor e quebraria os temas (claro/escuro/tintas). Ver divergência 1.
- **Fonte (1):** l. 1317 `clamp(1.25rem, 6vw, 2rem)` (falso positivo F3.1).

Intocado de propósito: **F4e** — o ponto `.ao-vivo::before` (l. 1577) ficou exatamente como está (só o `gap` do rótulo
`.ao-vivo`, l. 1575, foi 0,35rem → `--espaco-compacto`, +0,4 px, igual a todo o resto). F4b/F4c/F4d/F4f/F4g sem linha neste bloco
com valor trocado. Nenhum `rankings.css`, `gravura.css`, JS ou pin tocado.

## Provas

- **stylelint** (`bloco2/stylelint-antes.json` → `stylelint-depois.json`, `ferramentas/contar.py`): global 468 → 318;
  bloco 2 210 → 60; blocos 1 (45) e 3 (213) iguais.
- **Estilos computados e prints** (`ferramentas/capturar-b2.mjs`, servidor falso porta 8851, Chrome headless do pw-avr,
  `TMPDIR` em `bloco2/tmp`): 16 telas — criação etapas I, II, IV, V (conta sem herói: UX-5 celular e rodapé D2), saguão/Heróis,
  Aventuras (carrossel D3/UX-5), Duelos (L4), Loja → Visuais (L7), menu da conta e sino (UX5-02), Perfil → Registro e
  Conquistas (L1), Perfil → Bestiário (C1/L2), missão, folha da missão (só celular), Ficha da aventura (L8), mapa em tela
  cheia — × 360×640, 412×892, 1366×768 = **47 vistas**. Mesma página e mesmo estado, troca só o `<link>` do ux.css:
  A (head do bloco 1) → B (ramo) → A'. **47/47 estáveis**; 20.370 nós; **3.415 propriedades diferentes, todas de
  padding/margin/gap**; **0 em cor, fonte, família e raio**; nenhuma página rola de lado (A e B). Maior desvio num valor
  declarado: 1,6 px. A única diferença maior é uma margem `auto` (`#lobby .carta-acoes`, Aventuras 1366: 42,2 → 18,2 px), que
  absorve o resto da altura fixa do cartão quando o corpo dele muda alguns px. `comparacao.txt`; prints em `antes/`,
  `depois/`, `lado-a-lado/`.
  O duelo ao vivo e a sala de espera (que pedem duas contas) foram vistos pelos checadores `duelo-ao-vivo` e `sala-espera`,
  com as capturas deles em `checadores-{ramo,base}/`.
- **pytest**: 42 arquivos focados (`test_ux*`, os que leem `ux.css`, `test_csp_estilo`, `test_peso_do_front`,
  `test_cota_estaticos`, `test_paleta_fixa`, `test_design_d*`): **344 passed** (`pytest.log`); os 115 arquivos de `tests/` que
  leem `static/` ou `.css`: **1.247 passed, 3 skipped** (`pytest-css.log`).
- **Peso** da primeira tela (método do `test_peso_do_front`, minificado + gzip): **243.611 → 243.576 B (−35 B)**; ux.css
  30.392 → 30.357 B. Não sobe.
- **Checadores de tela** (ramo × base, mesmo script, servidor falso e banco próprios de cada lado): tabela abaixo.

| Checador (`scripts/ux/`) | Seções do bloco 2 | Ramo | Base `43fa93f1` | Leitura |
|---|---|---|---|---|
| `checar-duelos` | D3, UX5-04 (Duelos L4) | 114 OK, 0 falha | 114 OK, 0 falha | igual, verde |
| `checar-duelo-ao-vivo` | UX5-02/03 (placar, `.ao-vivo`) | 23 OK, 0 falha | 21 OK, 0 falha | verde nos dois (o nº de turnos do duelo varia) |
| `checar-celular` | UX-5 | 105 OK, 4 falhas | 104 OK, 5 falhas | **as mesmas 4 nos dois** (`button.link` "Ver o perfil de Taro" 38×44 em duelos/treino, 360 e 412); a 5ª da base é `page.fill` estourado em jogo-dados (oscilação) |
| `checar-ux5-icones` | UX5-03 | 47 OK, 26 falhas | 47 OK, 26 falhas | linha a linha igual → já existia |
| `checar-ux5-visual` | UX5-01…04 | 16 OK, 1 falha | 16 OK, 1 falha | igual |
| `checar-ux5-redundancias` | UX5-02 | 6 OK, 2 falhas + para | 6 OK, 2 falhas + para | igual |
| `checar-ux5-listagens` | UX5-04 | 4 OK, 5 falhas + para | 4 OK, 5 falhas + para | igual |
| `checar-c1` | C1 Bestiário | 0 OK, 9 falhas | 0 OK, 9 falhas | igual (contador "0 de 339", alturas 87/60, ficha sem PV…) → já existia |
| `checar-bestiario-aviso` | C1 | 5 OK, 2 falhas + para (2ª rodada; 1ª 4/3) | 5 OK, 2 falhas + para | igual na 2ª rodada; a 1ª do ramo oscilou (`page.tap` 8 s) |
| `checar-sala-espera` | UX5-04 (saguão L6) | banco novo: 25 OK, 13 falhas | 1ª rodada (banco novo): 38 OK, 17 falhas; 2ª e 3ª: param no início | a sala abre ou não conforme o banco/tempo, nos dois lados. Onde os dois abriram (360 claro e escuro), mesmas falhas ("toque em Rin/Taro abre a ficha (null)", "ações do anfitrião") e mesmas medidas ± 0,4 px; "convidado: só o Discord" oscila na própria base (OK em 360 claro, FALHA em 360 escuro e 412) |
| `checar-d1`, `checar-d2` | D1, D2 | 0 OK, 1–2 falhas + para | igual | "faixa da Guilda não aparece" / `#guilda-ir` → já existia |
| `checar-d3`, `checar-ux5-bugs`, `checar-ux5-layout`, `checar-carrossel` | D3, UX-5, carrossel | param no início (exceção do Playwright) | igual | já existia |

Servidor falso de cada lado (`RPG_LLM_FAKE=1`, `CADASTRO_MAX_POR_IP=100`, banco e `TMPDIR` em `bloco2/`), Chrome headless padrão
do Playwright (pw-avr), base num worktree temporário em `43fa93f1` (removido no fim). Logs em `checadores-ramo/` e
`checadores-base/` (1ª rodada da sala e do bestiário em `rodada1-{ramo,base}/`); resumo em `logs/checadores-{ramo,base}.txt`.
Ferramenta: `ferramentas/rodar-checadores-b2.sh`. **Nada que o ramo faz falhar e a base não.**

## Divergências (nomeadas)

1. **A ordem fala em 5 cores migrando; migrou 1.** Das 5 do bloco, 4 são `color-mix()` feitas só de tokens
   (`var(--tinta)`, `var(--ouro)`, `var(--filete)`, `currentColor`): não há literal de cor para trocar, e o token "mais perto"
   seria um `--fixo-*` de tema fixo, que apagaria o claro/escuro e as tintas. Segui o precedente da Árvore. Nenhuma das 5 é
   decisão D1–D12. A única cor literal (S29) migrou.
2. **O polegar do volume (l. 932) ficou em −0,7rem.** O passo mais perto (`--espaco`) descentraria o polegar no trilho em
   0,8 px; o valor é conta de geometria, não ritmo. A mesa pode preferir `calc((0.35rem - 1.75rem) / 2)`, que diz a conta.
3. **1 literal fixado por teste** (l. 1647, `test_ux5_icones.py:49`): fica até um PR que mude o teste junto.
4. **`gap` do rótulo `.ao-vivo` migrou** (+0,4 px). A ordem diz que o ponto da F4e fica; o ponto (`::before`, l. 1577) não foi
   tocado, mas o rótulo ao lado está na mesma regra de espaço do resto. Se a mesa quiser a linha inteira congelada, é reverter
   uma troca.
5. **Muitos checadores do bloco não dão verde nem na base** (ver tabela): quebram no meio ou falham igual nos dois lados. O
   defeito está no checador ou na tela de antes, não neste PR; não mexi neles (seria outra frente).
6. Os títulos dos commits de seção saíram com `_` no lugar de espaço (ex.: `UX-5_(celular)`), sobra do laço que os gerou.
   Não reescrevi o histórico (sem rebase interativo aqui); a mesa pode ajustar no squash.
