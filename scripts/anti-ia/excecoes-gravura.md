# Exceções registradas do `static/gravura.css`

F3 gravura, PR 3 (cartão 119, cartão-mãe 108). O que fica na folha depois dos PRs 1–3 é, quase todo,
**o desenho da gravura**, a identidade visual do jogo. Desenho não se migra: se classifica e se
registra aqui como exceção intencional, com motivo. Este registro não é brecha pra copiar o valor
em outro lugar (Padrão anti-IA, §6).

Há dois registros, e os dois valem:

1. **Este documento**: a lista completa, por grupo, com função, contagem, exemplos e motivo.
2. **O override da trava**: `scripts/anti-ia/stylelint-tokens.config.cjs`, bloco `excecoesGravura`,
   aplicado só a `**/gravura.css`. Ele cobre os grupos que o stylelint de tokens acusa (§ B1–B15).
   Cada bloco de lá aponta pra seção daqui. A exceção é **um valor nomeado por propriedade**:
   um valor que não está na lista continua acusando, mesmo numa propriedade vizinha.

Os grupos de geometria que a config de tokens **não mede** (traço, sombra, gradação, dimensões,
posição, letter-spacing, `font` abreviado) não viram alerta. Por isso entram só aqui, na seção G.

## Como as contagens foram medidas

As contagens são do fonte `static/gravura.css` no head da frente (3.770 linhas, 6.133 declarações).
O inventário da Sol mediu a folha servida, já minificada. Aqui cada número foi reancorado no fonte.

- **Pedaço**: o plugin acusa só o 1º valor fora do token em cada declaração. Para contar todos, os
  pedaços já vistos foram exceptuados e o stylelint rodou de novo, até não aparecer pedaço novo.
- **Grupos da seção G**: os literais numéricos diferentes de zero, contados fora de `var()`,
  `color-mix()`, `rgb()`, `env()` e `url()`. As custom properties (`--*`) e o `.banner-nevoa` ficam
  fora da conta. Nas sombras, cada camada é classificada à parte.
- Ferramentas (fora do repositório): `tmp-testes/exc/fer/` — `decls.cjs` (declarações via postcss),
  `esgotar.py` (pedaços), `por_grupo.cjs` e `exemplos.cjs` (grupo § do override), `geometria.py` (seção G).

**Fechamento:** 241 pedaços em 118 pares (propriedade, valor). 239 estão nos § B1–B15 e 1 é o
`.banner-nevoa`, que segue acusando de propósito. Some-se a ele o par do § B15. Rodando o stylelint
da casa no arquivo, sai **1 achado, e ele tem dono** (ver "Fora do registro").

## Grupos que o stylelint acusa (override da trava, § B1–B15)

| § | Grupo | Pedaços | Declarações | Valores nomeados |
|---|---|---:|---:|---|
| B1 | micro-espaço de gravura | 47 | 43 | `0.05rem` `0.1rem` `0.12rem` `1px` `2px` `3px` |
| B2 | respiro 1,25rem de bloco de gravura | 13 | 13 | `1.25rem` |
| B3 | 1,25rem de componente (com dono) | 5 | 5 | `1.25rem` |
| B4 | respiro de página e cerimônia | 9 | 8 | `1.75rem` `2rem` `2.25rem` `2.5rem` `2.75rem` `-2.75rem` |
| B5 | reserva de layout | 7 | 7 | `1.75rem` `4.2rem` `5rem` `4.5rem` `55vh` `calc(4.6rem + env(...))` `calc(var(--grupo-acao-altura, 13rem) + 0.5rem)` |
| B6 | medida relativa à letra | 53 | 30 | `0.08em`–`1.2em`, `0.5lh`, `font-size` `0.7em`–`1em` |
| B7 | token composto | 27 | 26 | 17 `calc()` só com tokens, `env()` e sangria `-1 * var()` |
| B8 | proporção de arte | 2 | 2 | `padding: 14%`, `font-size: clamp(1.15rem, 5.4vw, 1.5rem)` |
| B9 | círculo | 19 | 19 | `border-radius: 50%` |
| B10 | moldura | 11 | 7 | `border-radius` `2px` `3px` `38%` `4px` `/`, `margin: -1px` |
| B11 | pílula residual (com dono) | 2 | 2 | `border-radius` `999px` `99px` |
| B12 | mistura só de tokens | 28 | 26 | 28 `color-mix()` sobre `var()`/`currentColor` |
| B13 | cor do desenho e de estado | 5 | 5 | `#4a2e16` `#1a120a` `#f0d9a0` `#e07a7f`, `color-mix(#fff 30%, --papel)` |
| B14 | cor de texto sem token | 11 | 11 | 11 hex de `color` |
| B15 | destaque de estado (presença) | 1 | 1 | `border-color: color-mix(in srgb, var(--ouro) 70%, var(--filete))` |
| | **total com dono no override** | **240** | | |

### B1 · micro-espaço de gravura

- **Função:** o fio entre a letra e o filete, como o recuo do campo, a folga do balão do jogador e o
  respiro do selo.
- **Exemplos:** `.gravura input:not([type="number"])…` (`padding: … 0.1rem`), `#jogo #log .jogador`,
  `#lobby .card-personagem p` (`margin: 0.1rem`), `.gravura .retrato-opcao` (`padding: 2px`),
  `#lobby .duelo-estado`, `.hist-faixa` (`gap: 0.1rem`).
- **Motivo:** fica abaixo do menor passo (`--espaco-minimo`, 0,25rem = 4px). Subir até ele muda de
  2,4 a 3,2px, acima do teto de 1,6px. É traço de gravura, não espaço de componente.

### B2 · respiro 1,25rem de bloco de gravura

- **Função:** a margem da página impressa, ou seja, o respiro interno de folha, fólio, log, painel e diálogo.
- **Exemplos:** `#ficha-dialog form`, `.gravura .folio`, `.gravura #quero`, `.gravura #quero-revisao`,
  `.gravura .colofao`, `#jogo #log`.
- **Motivo:** 1,25rem cai entre `--espaco-amplo` (1rem) e `--espaco-largo` (1,5rem), 4px pra qualquer
  lado. Arredondar muda a página.

### B3 · 1,25rem de componente (com dono)

- **Função:** espaço de componente (botões do auth e do lobby, navegação do lobby). Linhas 653, 676,
  877, 886 e 1044.
- **Exemplos:** `#auth-form #cadastrar`, `#auth-form button` (`margin-top`), `#lobby .duelos-acoes`
  (`gap`), `#lobby #desafio-form button[type="submit"]`, `#lobby .lobby-nav` (`gap`).
- **Motivo:** o valor é o mesmo do B2, mas aqui é espaço de componente, que deveria estar na escala.
  Nenhum passo fica a ≤1,6px dele, e arredondar é mudança visual, fora deste PR. Fica registrado com
  dono **até a mesa decidir** entre um passo novo na escala e o arredondamento com prova visual.
  O override não distingue B2 de B3, porque os dois têm o mesmo valor na mesma propriedade. A
  separação vale neste documento.

### B4 · respiro de página e cerimônia

- **Função:** o respiro de rodapé, abertura do auth, diálogo da ficha e colofão. A sangria do colofão
  (`-2.75rem`/`2.75rem`) compensa o padding da folha.
- **Exemplos:** `body > footer` (`margin-top: 2rem`), `#ficha-dialog form` (`padding: 2rem 2.75rem 0`),
  `.gravura .colofao` (`margin: … -2.75rem`), `#auth` (`2.5rem`), `#auth > h2` (`2rem`).
- **Motivo:** o Padrão (§1) aceita espaço acima de 1,5rem como respiro de página. A escala para em
  `--espaco-largo`.

### B5 · reserva de layout

- **Função:** o espaço guardado pra outra coisa: a seta do `select`, o selo ou a medalha posicionados no
  canto, as barras fixas do celular e a gaveta do inventário.
- **Exemplos:** `.gravura select` (`padding-right: 1.75rem`), `#lobby .card-personagem h3` (`5rem`),
  `.gravura .inv-det-topo` (`4.2rem`), `.gravura .inventario[data-selecionado="true"]`
  (`padding-bottom: 55vh`), `body:has(#lobby:not([hidden])) > footer`
  (`calc(4.6rem + env(safe-area-inset-bottom))`) e a reserva da barra de ação da mesa em grupo
  (`calc(var(--grupo-acao-altura, 13rem) + 0.5rem)`, com a altura medida pelo `grupo.js`). Essa última
  string é pinada por `tests/test_regressao_celular.py`. Por isso o `0.5rem` não virou `--espaco-grupo`,
  embora seja o mesmo valor.
- **Motivo:** a medida acompanha o vizinho, não um passo de espaçamento. Trocar por token desalinha
  a reserva.

### B6 · medida relativa à letra

- **Função:** as marcas `::before`/`::after`, a capitular do narrador, os glifos de lista e o recuo dos
  marcos. Tudo acompanha o corpo do texto em que está.
- **Exemplos:** `.gravura details > summary::before` (`margin: 0 0.4em 0 0.1em`),
  `.gravura .catalog-option[aria-current="true"] h4::after` (`font-size: 0.8em`),
  `#jogo #log .narrador:first-of-type::first-letter` (`0.08em 0.12em`), `#jogo #objetivo:not(:empty)::before`,
  `#ficha-aventura .milestone-track li[data-unlocked="true"]…`, `#jogo .marcos li` (`1.2em`).
- **Motivo:** o Padrão (§1) aceita valores em `em`/`lh`. Um token em rem quebraria a escala com a letra.

### B7 · token composto

- **Função:** a soma de tokens com a área segura do aparelho (`env(safe-area-inset-*)`) e a sangria
  negativa de um token (`calc(-1 * var(--espaco-*))`).
- **Exemplos:** `.gravura .colofao` (`calc(var(--espaco) + env(safe-area-inset-bottom))`),
  `#lobby .duelo-cartao > .duelo-capa` (`calc(-1 * var(--espaco-amplo))`),
  `#lobby #ranqueada-ranking li.muted`, `#jogo #log .consequencias`, `#duelo #duelo-log .consequencias`.
- **Motivo:** o Padrão (§1) aceita `var()` dentro de `calc()`. O plugin acusa toda função porque a
  config usa `ignoreFunctions: false`, então cada `calc()` é nomeado pela string exata.

### B8 · proporção de arte

- **Função:** o respiro da gravura dentro do medalhão de Técnica (`.gravura .tec-medalha > img.tec-gravura`,
  `padding: 14%`) e o título fluido da cena (`:is(#jogo, …)`, `clamp(1.15rem, 5.4vw, 1.5rem)`).
- **Motivo:** é uma proporção do desenho e uma fonte display em `clamp()` (Padrão §1). Nenhum token
  expressa nenhuma das duas.

### B9 · círculo

- **Função:** os medalhões, os numerais das etapas, os selos, as setas e os naipes redondos.
- **Exemplos:** `.gravura .etapas-progresso .numeral`, `.gravura .inv-medalha`, `.gravura .inv-selo`,
  `.hist-seta`, `.gravura .inv-naipe`.
- **Motivo:** o Padrão (§1) aceita `border-radius: 50%` explicitamente.

### B10 · moldura

- **Função:** a caixa de marco desenhada (`#jogo .marcos li[data-feito="false"]::before`, 2px), o quadro
  pequeno da arte (`.inv-espaco > img.arte-ia`, `.inv-opcoes button > img.arte-ia`, 3px), o arco do
  retrato do mestre (`.gravura .tec-retrato`, `50% 50% 4px 4px / 38% 38% 4px 4px`) e a aba do auth que
  encaixa no filete (`#auth .auth-modos [role="tab"]`, `margin: -1px`).
- **Motivo:** é o encaixe da moldura. O único token de raio da casa é `--raio` (8px), maior do que
  esses cantos, e o arco elíptico não existe como token.

### B11 · pílula residual (com dono)

- **Função:** o contador de quantidade do item (`.gravura .inv-qtd`, `999px`) e a alça da folha de
  Técnica (`.tec-folha-alca::before`, `99px`).
- **Motivo:** o Padrão pede 8px em chips. Trocar é mudança visual, fora deste PR. Fica com dono
  **até a mesa decidir**.

### B12 · mistura só de tokens

- **Função:** a tinta dos medalhões e das figuras do inventário (raridade, sépia e tinta sobre o papel)
  e os véus de filete.
- **Exemplos:** `.gravura .inv-peca` (`fill: color-mix(in srgb, var(--cor-raridade) 48%, var(--papel))`),
  `.inv-metal`, `.inv-tecido`, `.inv-oco`, e o filete do duelo encerrado
  `#lobby .duelo-item[data-estado="encerrado"]` (`border-left-color`).
- **Motivo:** o Padrão (§1) aceita `color-mix()` feito só de `var()`/`currentColor`. Esse é o mesmo
  idioma das folhas migradas nos PRs 1–2. O plugin acusa a string inteira, então cada mistura é
  nomeada pela string exata.
- **Acrescentado no rebase do PR do Dourado (25/12):** `color: color-mix(in srgb, var(--carmim) 60%,
  var(--fixo-neve))` — a tinta pessoal do botão de ampliar do inventário (`.gravura .inventario
  .inv-ampliar`), que a frente da Regra do Dourado pôs no lugar do ouro. Mistura só de tokens, mesmo
  idioma; sem ela a catraca do arquivo subia de 1 pra 2 contra a main pós-F3.

### B13 · cor do desenho e cor de estado (herdado dos PRs 1–2, E1/E6)

- **Função:** o traço da figura (`.gravura .inv-figura .inv-peca`, `stroke: #4a2e16`), o cravo e a gema do
  aro (`.inv-aro-cravo` `#1a120a`, `.inv-aro-gema` `#f0d9a0`), a face do dado
  (`.tec-dado-face`, `color-mix(in srgb, #fff 30%, var(--papel))`) e o filete de erro do aviso
  (`.aviso-rapido[data-tipo="erro"]`, `#e07a7f`).
- **Motivo:** já foi decidido nos PRs 1–2 e não se redecide aqui. Nenhum `--fixo-*` tem o mesmo valor,
  e aproximar muda a cor.

### B14 · cor de texto sem token (herdado dos PRs 1–2, E7)

- **Função:** os rótulos do boneco (`.inv-espaco-rotulo` `#a8956f`), o subtítulo da história
  (`.hist-sub` `#ecdcb8`), o selo crítico do placar (`.mesa-placar-selo[data-tom="critico"]…` `#f0c66b`)
  e o ganho e a perda (`.troca-marca[data-delta="1"]` `#2f5a2a`, `[data-delta="-1"]` `#7a1f24`), entre outros.
- **Motivo:** nenhum `--fixo-*` tem o mesmo valor. O `#4e3620` é igual a `--tinta-suave`, mas esse
  token é de tema e inverteria no escuro. São candidatas a token novo em `styles.css`, numa outra frente.

### B15 · destaque de estado (presença)

- **Função:** o contorno do cartão do amigo online (`.amigo-cartao.amigo-online`,
  `border-color: color-mix(in srgb, var(--ouro) 70%, var(--filete))`).
- **Motivo:** é uma mistura só de tokens (Padrão §1) e um dourado de estado que já existia na base.
  O registro não doura nada novo nem apaga dourado (Regra do Dourado, §2). Só essa string está nomeada,
  e só em `border-color`. Outra proporção de `--ouro` no arquivo, ou a mesma string em `outline-color`,
  continua acusando. Isso foi testado num arquivo de prova com o override.

## G · Grupos fora do stylelint (só registro documental)

A config de tokens não mede `width`/`height`, `letter-spacing`, `border-width`, a geometria de
`box-shadow`, gradientes, posição nem `font` abreviado. Ninguém migra esses grupos: eles são o
desenho e ficam byte a byte.

| Grupo | Declarações | Literais | Base `2d54842d` | Inventário da Sol (folha servida) |
|---|---:|---:|---:|---|
| G1 traço de gravura (≤3px em borda, `outline`, `stroke-width`, `text-decoration-thickness`) | 314 | 314 | 314 | px fino 496, ver nota |
| G1b traço grosso ou em outra unidade | 37 | 37 | 37 | (dentro do px fino) |
| G2 textura: sombra em camadas | 60 | 92 | 92 | — |
| G2b textura: gradação (gradientes de material) | 26 | 85 | 85 | — |
| G3 moldura: anel `inset 0 0 0 Npx` | 72 | 82 | 82 | — |
| G3b moldura: encaixe (`outline-offset`, `aspect-ratio`) | 42 | 51 | 51 | — |
| G4 brilho: fulgor `0 0 Npx` | 14 | 16 | 16 | — |
| G5 proporção de arte: dimensões (`width`/`height`/`min-*`/`max-*`/`flex-basis`) | 299 | 312 | 360 | dimensões fixas 380 |
| G5b letter-spacing tipográfico | 90 | 90 | 90 | 97 |
| G5c fonte display (`font` abreviado de cerimônia) | 11 | 21 | 21 | — |
| G6 posição (`top`/`left`/`inset`/`translate`) | 49 | 55 | 55 | — |

**Reancoragem:** as dimensões caem de 360 para 312 literais porque a Parte A migrou 48 `min-height` de
alvo de toque (2,75rem, 44px e 3rem) para `--toque`/`--toque-fino`. Os outros grupos não mudam nesta
frente. A Sol mediu a folha servida, minificada e antes dos PRs 1–2, e contou "px fino" como todo
literal em px. No fonte há 553 literais em px na base e 551 no head, fora das custom properties. A
seção G os reparte por função. As diferenças de 380 para 360 e de 97 para 90 vêm da medição: são
folhas de versões diferentes, e aqui `0`, `normal` e `var()` foram excluídos.

### G1 · traço de gravura

- **Função:** os filetes e as bordas de 1 a 3px que desenham a página: régua, moldura de cartão,
  fio de lista pontilhado.
- **Exemplos:** `.aparencia-painel button`, `.gravura .vinheta::before`, `.gravura .arquetipo-opcoes`,
  `#jogo .coluna-painel`. No G1b: `.gravura .inv-peca`, `.inv-icone`, `.gravura .inv-peca .inv-anel`
  (`stroke-width` do desenho SVG).
- **Motivo:** o traço é a gravura. Não há token de espessura, e o Padrão trata a borda como elemento
  folha (Regra 10), não como escala.

### G2 · textura

- **Função:** as sombras em camadas, os véus e as gradações que fazem o material (papel, pergaminho,
  metal), incluída a geometria de `box-shadow` dos medalhões.
- **Exemplos:** `.gravura .inv-medalha`, `.gravura .inv-figura`,
  `.gravura .inventario .inv-espaco[aria-pressed="true"]`, `.gravura .inv-vitrine`. Na gradação:
  `#jogo .log-moldura > #log`, `.gravura .inventario .inv-palco`, `.gravura .loja-runas .inv-filtros`.
- **Motivo:** é o desenho do material. As cores dessas camadas já passaram pelos PRs 1–2, e só a
  geometria fica aqui.

### G3 · moldura

- **Função:** o anel interno `inset 0 0 0 Npx` do pergaminho, a moldura dupla dos botões e as
  proporções fixas de carta e medalhão (`aspect-ratio`), além do `outline-offset` negativo do encaixe.
- **Exemplos:** `#ficha-dialog form`, `.gravura #quero`, `.gravura #confirmar-ficha`, `#jogo #log`. No
  encaixe: `.gravura .inv-figura`, `.botao-discord:hover`, `.gravura button:focus-visible`.
- **Motivo:** é o encaixe de moldura e carta. A medida vem do traço, não de uma escala de interface.

### G4 · brilho

- **Função:** o realce, o anel e o fulgor com medida própria: o anel do pergaminho selecionado, o nó de
  Técnica e a celebração.
- **Exemplos:** `.gravura .inventario .inv-espaco[aria-pressed="true"]`, `.gravura .tec-no-nome`,
  `.gravura .inv-realce`, `.gravura .inventario .inv-palco`.
- **Motivo:** é o brilho do desenho. A regra de um glow por página vale para o brilho, mas não
  muda a medida dele.

### G5 · proporção de arte

- **Função:** as dimensões fixas que são a proporção do desenho (medalhão, figura, vitrine, ícone,
  cerimônia), as fontes display de cerimônia entre 1,5 e 3,4rem e o letter-spacing tipográfico, que é
  a assinatura da gravura.
- **Exemplos:** `.gravura .inv-figura`, `.gravura .inv-vitrine`, `.gravura .tec-voltar .tec-ico`,
  `#ficha-dialog`. No letter-spacing: `.gravura .sobretitulo`, `.gravura h2`, `.gravura label`. Na fonte
  display: `.gravura h2`, `:is(#jogo, #grupo-mesa) .topo h1`, `#auth h1`.
- **Motivo:** é a proporção do desenho. A altura de toque, que era interface, já migrou na Parte A.
  Pela régua dos botões, o token padroniza a régua e não iguala tamanhos.

### G6 · posição

- **Função:** os deslocamentos de selo, aviso e marca (`top`/`right`/`inset`/`translate`).
- **Exemplos:** `.aviso-rapido`, `.aviso-rapido[data-lado="oposto"]`, `#auth .auth-comunidade`,
  `.gravura .catalog-option[aria-current="true"]::before`.
- **Motivo:** a medida acompanha o desenho posicionado. Não há escala de posição.

## Exceções já decididas pelo Erick (sem redecidir)

- **Papel pautado FICA** (decisão F4f, Padrão §6). No fonte é `.gravura textarea`, a "pauta de caderno
  de bordo" (`repeating-linear-gradient` a cada `1.4em`), contada no G2b. As duas hachuras de gravura
  ficam pelo mesmo motivo: `.inv-medalha:not([data-arte="ia"])` e `.tec-vaga-livre`. Elas foram
  registradas no PR 1.
- **Faixa da cor do rank no topo da carta FICA** (decisão F4f, Padrão §6). **Não está nesta folha**:
  0 ocorrências medidas no `gravura.css`. Ela mora em `ux.css`/`rankings.css`. Entra aqui só pra
  constar como decidida.

## Fora do registro (segue acusando, com dono)

- **`.banner-nevoa`** (linha 2250: `font: italic 30px var(--titulo-italico); fill: #4a4238`) pertence
  ao bloco do anti-spoiler. Não foi mexido nem exceptuado. É o único achado do stylelint no arquivo e
  fica de propósito como **pendência da frente anti-spoiler**. O `30px` do `font` abreviado o
  stylelint não mede, e ele fica junto da pendência.
- **`.carta-nevoa`** mora no `ux.css` (cartão 131), fora desta folha.
