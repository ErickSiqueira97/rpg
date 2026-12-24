# RESUMO — F3 (tokens): gravura.css, bloco 1 (cartão 108)

Branch `caju/f3-gravura-css` (worktree `rpg-f3-sasa-gravura`), base `e6eb36cc` (main pós-#504). Ordem do Erick de
24/12 09:06 (todos na varredura até fechar). **Sem push e sem PR**: a mesa publica. Só `static/gravura.css`,
`docs/fases/fase-f3-tokens-gravura-bloco1.md` e este RESUMO mudam. Provas em
`~/workspace/orquestracao-claude/f3-gravura-provas/bloco1/` (a pasta `bloco2/` ao lado é da conta3).

**Stylelint (config da casa): arquivo 1.011 → 782; bloco 1 291 → 62.** No bloco 1, o espaço vai de 286 para 57; raio
(2), cor (1) e fonte (2) ficam como estavam porque são todos falsos positivos. Os blocos 2–3 não mudam (720). Deriva
visual: no máximo 3,2 px por propriedade (passo mais perto), zero vazamento horizontal nas 50 telas, nenhuma cor muda.

## Medição inicial (a de hoje governa)

| | Espaço | Raio | Cor | Fonte | Total |
|---|--:|--:|--:|--:|--:|
| Plano (23/12) | 898 | 42 | 58 | 15 | 1.013 |
| **Arquivo hoje (e6eb36cc)** | 896 | 42 | 58 | 15 | **1.011** |
| **Bloco 1 hoje (l. 1–1337)** | 286 | 2 | 1 | 2 | **291** |
| Bloco 1 depois | 57 | 2 | 1 | 2 | 62 |
| Arquivo depois | 667 | 42 | 58 | 15 | 782 |

`bloco1/stylelint-antes.{json,txt}` e `bloco1/stylelint-depois.{json,txt}` (a ferramenta `ferramentas/contar.sh` conta
o arquivo e o recorte do bloco no mesmo JSON).

## Mapa de blocos (fronteira pela seção)

| Bloco | Seções | Linhas (base e6eb36cc) | Stylelint hoje |
|---|---|---|--:|
| **1 (este)** | Folha, Frontispício, Fólios, Campos, Botões, Detalhes, Atributos, Colofão, Telas maiores, Aventura (#jogo), Ficha do personagem, Elementos comuns, Login (#auth), Lobby (#lobby), Changelog, Retrato, Painel da aventura, Duelos (cartões), Perfis, PADRÕES DE COMPONENTE, CRIAÇÃO EM ETAPAS (Missão 2) | 1–1337 | 291 |
| 2–3 (outras frentes) | de "AVENTURA (Missão 2)" (comentário na l. 1338) até o fim: Duelo M2, Raridades E1, Mochila/Baú E2, Loja E3, Saga, Inventário, Loja em Runas, Lobby como telas de jogo, acabamento da auditoria, inventário vitruviano, auditorias de UX, arte de IA, ajustes, teste manual, espaços/fios/ícones, boneco, regressão, Hub de Técnicas, Novato (4 rodadas), Amigos, Responsividade, UX5-03 | 1338–3864 | 720 |

As cores **S6** (setas ▲▼ da mochila, ~l. 2966) e **S22** (selos da mesa, ~l. 2451) moram nos blocos 2–3: **nenhuma
cor migra neste bloco.**

## Trocas por categoria

### Espaço: 334 valores em 254 declarações viram `--espaco-*` (passo mais perto)

Um commit por seção (21 commits) e mais um que devolve a margem do `details` (ver Divergência 1).

| Antes | Token | Desvio | Valores |
|---|---|--:|--:|
| 0.15rem | `--espaco-minimo` | +1,6 px | 16 |
| 0.2rem | `--espaco-minimo` | +0,8 px | 12 |
| 0.25rem | `--espaco-minimo` | 0 | 30 |
| 0.3rem | `--espaco-minimo` | −0,8 px | 14 |
| 0.35rem | `--espaco-compacto` | +0,4 px | 16 |
| 0.4rem | `--espaco-compacto` | −0,4 px | 24 |
| 0.45rem | `--espaco-grupo` | +0,8 px | 10 |
| 0.5rem | `--espaco-grupo` | 0 | 33 |
| 0.55rem | `--espaco-grupo` | −0,8 px | 7 |
| 0.6rem | `--espaco-grupo` | −1,6 px | 28 |
| 0.65rem | `--espaco` | +1,6 px | 1 |
| 0.7rem | `--espaco` | +0,8 px | 8 |
| 0.75rem | `--espaco` | 0 | 36 |
| 0.8rem | `--espaco` | −0,8 px | 7 |
| 0.85rem | `--espaco` | −1,6 px | 3 |
| 0.9rem | `--espaco-amplo` | +1,6 px | 22 (23 − 1 devolvido) |
| 1rem | `--espaco-amplo` | 0 | 34 |
| 1.1rem | `--espaco-amplo` | −1,6 px | 12 |
| 1.2rem | `--espaco-amplo` | −3,2 px | 1 |
| 1.3rem | `--espaco-largo` | +3,2 px | 2 |
| 1.4rem | `--espaco-largo` | +1,6 px | 3 |
| 1.5rem | `--espaco-largo` | 0 | 15 |

Negativos viram `calc(-1 * var(--token))`: colofão (`-1rem`, casado com o padding de 1rem do form), capa do cartão de
duelo (`-1rem -1.1rem`) e o "fora do ranking" (`-1.4rem`, casado com o `padding-left: 1.4rem` da lista; os dois vão
para `--espaco-largo`, o par continua alinhado).

**Par mantido de pé (valor fora do stylelint):** a capa do cartão de duelo encosta nas bordas do cartão com
`width: calc(100% + 2.2rem)` casado com o padding lateral de 1,1rem. Com o padding no passo mais perto (1rem), a largura
passa a `calc(100% + 2 * var(--espaco-amplo))`. Sem isso a capa sairia 3,2 px pela direita. Seletor intocado.
Precedente: o `top` do cabeçalho da ficha no #504.

### Fonte, raio e cor: nada migra (todos falsos positivos)

- Fonte (2): `font-size: 0.8em` nas marcas `::after` do verbete escolhido (l. 281) e da conquista (l. 1001). `em` é
  falso positivo da F3.1. O bloco não tem `font-family` literal: os "IM Fell English SC" já estavam em `--titulo`.
- Raio (2): `border-radius: 50%` (l. 823 retrato, l. 1204 marca da etapa). Círculo, falso positivo da F3.1. O bloco
  não tem 999px.
- Cor (1): `border-left-color: color-mix(in srgb, var(--filete) 50%, transparent)` (l. 916, duelo expirado/cancelado).
  Só `var()` e `transparent`, falso positivo. Nenhuma cor D1–D12 no bloco.

## Literais que ficam (71 valores em 57 declarações de espaço), com motivo

- **Fixado por checador (1):** 233 `0.9rem` (`.gravura details`), ver Divergência 1.
- **Acima de 1,5rem (14):** 17 `2rem`, 141 `1.75rem`, 385 `2rem` e `2.75rem`, 386 `-2.75rem` e `2.75rem` (colofão
  casado com o form em telas maiores), 487 `1.6rem`, 661 `2.5rem`, 665 `2rem`, 703 `1.75rem`, 717 `5rem`, 735 `1.75rem`,
  956 `1.6rem`, 1223 `2.25rem`.
- **Equidistantes de 1 e 1,5rem (20 × `1.25rem`):** 41, 85, 209, 354, 367, 444, 522, 655, 672 (×2), 678, 897, 906,
  945, 969, 977 (×2), 1069, 1165, 1300.
- **Abaixo de 0,15rem (8 × `0.1rem`):** 121, 463 (×2), 718, 918, 963, 1132, 1283.
- **`em`, falso positivo F3.1 (27):** 246, 281, 513, 602, 764, 791, 880, 951, 1001, 1053, 1101, 1273 (`0.4em`/`0.1em`
  das marcas), 456 (`0.08em`/`0.12em`, capitular), 933 (`0.3em`).
- **px ≠ 16 (1):** 840 `2px` (aro do retrato).

## Sinalizações pedidas

- **Papel pautado (F4f):** a pauta (`repeating-linear-gradient`, l. 134) não muda. Na mesma regra
  (`.gravura textarea`, l. 132), só o padding migra: `0.5rem 0.6rem` → `var(--espaco-grupo) var(--espaco-grupo)`.
  O vertical continua 0,5rem, então a pauta fica alinhada à primeira linha como antes. O horizontal perde 1,6 px.
- **Dons da Árvore (ARV1):** a regra não está no bloco 1 (nenhum seletor de Dons em l. 1–1337). Nada a sinalizar.
- **F4a/F4d/F4e/F4g:** só valores de espaço mudaram. Hierarquia de títulos, `--ouro-texto`, filete sem halo e medidas
  de leitura ficam como estão na main.
- **Seletores e especificidade:** intocados (`git diff` só mexe em valores).

## Provas

- **Prints A/B (mesmo estado de página, troca só o `<link>` do gravura.css, mede A → B → A'):** 17 telas × 3 tamanhos
  (360×640, 412×892, 1366×768). O painel da aventura em folha só existe no celular, então são 50 prints por lado.
  Telas: login, login/criar, changelog, criação nas etapas 1 a 5, lobby (heróis), hub do herói, lobby/duelos,
  cartões de duelo, perfil, aventura, painel da aventura, ficha da aventura, tela do duelo.
  `bloco1/antes/`, `bloco1/depois/`, `bloco1/lado-a-lado/`, `bloco1/medidas-ab.json`, `bloco1/comparacao.txt`.
  Resultado (recaptura final com o CSS do HEAD, `gravura-depois.css` idêntico a `static/gravura.css` de `ea2c58a8`;
  `gravura-antes.css` idêntico à base; `logs/capturar-3.log`): **50/50 prints por lado, 50 lado a lado.**
  - **Deriva máxima: 3,2 px** por propriedade (o 1,2rem → 1rem e o 1,3rem → 1,5rem), igual à tabela de trocas. As
    telas do login, changelog, hub, criação (etapas 1 e 5) e duelo ficam em ≤ 1,6 px; o changelog em 0,4 px.
  - **Vazamento horizontal: 0 nas 50 telas, nos dois lados** (`scrollWidth − innerWidth` = 0 em A e em B).
  - **Só espaço muda:** as propriedades que diferem são padding/margin/gap (padding-top/bottom em 45 telas,
    margin-bottom 45, margin-top 43, padding-left/right 39/38, gaps 21–23, margin-left/right 15/9). Nenhuma diferença
    em `font-size`, `font-family`, raio, `color`, `background-color`, cor de borda, `fill` ou `stroke`; nenhum nó
    some ou aparece (soA = soB = 0). Pixels diferentes por tela: 0 % a 11,2 % (o deslocamento de alguns px empurra o
    texto abaixo; changelog, lobby e aventura no celular ficam em 0–0,2 %).
  - **Estabilidade A → A': 48/50.** As duas instáveis são `07-duelos-cartoes` em 412×892 e 1366×768: nenhuma
    propriedade muda entre A e A', só caixas na coordenada da janela. É a rolagem: a tela vem de um `scrollIntoView`
    e a ancoragem do Chrome ajusta o `scrollY` quando a altura do documento muda em B. A sonda
    (`ferramentas/sonda-07.mjs`, `logs/sonda-07.log`) mede em coordenada de documento: A' = A em 0 de 84/131 caixas,
    `scrollY` 350 → 351 → 350 (412) e altura do documento 1255 → 1251 → 1255 (1366). Não é instabilidade de CSS.
    (A 1ª rodada, antes de devolver o `0.9rem` do `details`, deu 50/50 estáveis; a variação vem da rolagem, não do valor.)
- **Stylelint:** acima.
- **Testes focados** (68 arquivos que leem CSS, mais `test_peso_do_front` e `test_mesa_entrega`; lista em
  `bloco1/logs/testes-alvo.txt`): **758 passed** (`bloco1/logs/pytest-ramo.log`).
- **Checadores de tela** (servidor falso + chrome headless da casa, base e ramo; `bloco1/checadores-*/`):
  rodada final com dois servidores falsos novos lado a lado (ramo na 18881 servindo `static/gravura.css` do HEAD,
  base na 18882 servindo a cópia `rpg-base/` de e6eb36cc, que só difere no `gravura.css`), bancos novos e
  `CADASTRO_MAX_POR_IP=100000`. `bloco1/checadores-ramo-final2/`, `bloco1/checadores-base-final2/`,
  `logs/checadores-{ramo,base}-final2.txt`, `logs/caixas-vazias-resto-{ramo,base}.txt`.

  | Checador | Ramo (OK/FALHA) | Base (OK/FALHA) | Leitura |
  |---|--:|--:|---|
  | `checar-criacao` | 104/0 | 104/0 | igual |
  | `checar-duelos` | 114/0 | 114/0 | igual |
  | `checar-hierarquia-titulos` | 19/0 | 19/0 | igual (mesmas 19 linhas) |
  | `checar-secundarias` | 90/1 | 90/1 | igual; a falha é a aparência a 768×1024 ("não cobre o avatar nem a aba Loja"), **já existia** (Divergência 4). A linha busca + Mais filtros da loja dá 60 px nos dois (o `0.9rem` do `details` segura o teto) |
  | `checar-paineis` | 80/3 | 80/3 | igual, as 3 falhas com os mesmos números: 360×640 Aparência/Voz `[8..352]x[109..661]`, Loja `[16..344]x[108..1134]`, Loja "página de trás não cresceu (1247 vs 983)". **Já existiam** |
  | `checar-jogo` | 2/1 + erro | 2/1 + erro | igual; "card do próximo objetivo tem 'Seguir para cá'" e depois `TimeoutError` no clique de `#missao-mapa .mp-expandir`, nos dois. **Já existia** (Divergência 3) |
  | `checar-saguao` | 1/0 + erro | 1/0 + erro | igual; quebra na l. 42 clicando `#tela-tab-saga`, aba que não existe mais no `index.html`. **Já existia** (Divergência 3) |
  | `checar-ux5-layout` | 3/0 + erro | 3/0 + erro | igual; quebra na l. 109 pelo mesmo `#tela-tab-saga`. **Já existia** (Divergência 3) |
  | `checar-caixas-vazias`, conta teste | 244/0 | 243/1 | a falha da base (1366×768 escuro, `loja-diamantes` vazia) é intermitente: repetida 3× nos dois lados (`SO=loja-diamantes TAMANHOS=1366x768`), dá 20/0 em todas as 6 |
  | `checar-caixas-vazias`, conta Pro | 244/0 | 244/0 | igual (a rodada inteira estoura o teto de 1500 s nos dois lados, então a conta Pro rodou à parte, `ferramentas/caixas-vazias-resto.sh`) |

  **Nenhum checador diverge por causa da migração.** As falhas que existem já falham igual na base e6eb36cc.
  Nota de método: a 1ª tentativa desta rodada bateu no limite de 5 cadastros por IP do servidor falso (429 no
  `/api/cadastro`, a criação perdia a sessão no meio); foi descartada e guardada em
  `bloco1/checadores-*-final-invalida-429/`. Os servidores foram reiniciados com o limite alto e tudo rodou de novo.
- **Peso da primeira tela** (método do `test_peso_do_front`, minificado + gzip): base 243.649 B → ramo 243.648 B
  (gravura.css 36.434 B nos dois). Não sobe. `bloco1/peso.txt`.

## Divergências (nomeadas)

1. **`.gravura details { margin: 0.9rem 0 0 }` fica literal (l. 233), fora do passo mais perto.** A regra genérica do
   `details` também pega o "Mais filtros" da loja (`ux.css`, fora desta frente). No passo mais perto (1rem, +1,6 px), a
   linha busca + Mais filtros vai de 60,4 para 62 px, e o `checar-secundarias` (teto de 60 px, em 768×1024 e
   1920×1000) falha. Na base ele passa. Não enfraqueci o checador nem mexi no `ux.css`: o valor fica como estava e
   vai para a lista. Quando o bloco de loja do `ux.css` migrar, dá para tirar a margem herdada lá e trazer este valor
   para `--espaco-amplo`. Commit próprio (`F3 gravura bloco 1: margem do details fica 0.9rem`).
2. **Largura da capa do cartão de duelo** (propriedade que o stylelint não olha) mudou de `2.2rem` para
   `2 * var(--espaco-amplo)` para continuar encostada no padding novo. É só valor, o seletor não muda.
3. **Checadores desatualizados (não são regressão):** `checar-saguao` e `checar-ux5-layout` quebram no script
   procurando `#tela-tab-saga`, aba que não existe mais no `index.html`. `checar-jogo` falha em "card do próximo
   objetivo tem 'Seguir para cá'". Os três falham igual na base e6eb36cc (tabela dos checadores, acima).
4. Na aparência a 768×1024, a falha "não cobre o avatar nem a aba Loja" é **pré-existente** (falha igual na base).
5. **Merge da main na branch, feito por outra sessão durante o fecho.** Às 16:11 entraram nesta branch o merge
   `5cc62fe0` (`ssh/main`: #505, #506, #507, #508, #509, #448, #461, #462) e o pin `c2c8b3ef` (gravura.css v123 nas 5
   páginas). Não fui eu e não mexi neles. Todas as provas deste RESUMO (prints, checadores, sonda) terminaram antes,
   às 16:10:41, sobre o ramo pré-merge (`static/gravura.css` = `ea2c58a8`) contra a base e6eb36cc. O merge não toca o
   bloco 1: as linhas 1–1337 do `gravura.css` atual são idênticas às medidas (`gravura-depois.css`); ele muda só os
   blocos 2–3 (frentes #505/#508) e outros arquivos. Os números de stylelint do **arquivo inteiro** (1.011 → 782) e
   do peso valem para o ramo pré-merge; os do **bloco 1** (291 → 62) continuam valendo.
