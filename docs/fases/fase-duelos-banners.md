# Fase: banners aprovados na tela de Duelos

Branch `caju/duelos-banners`, base `main` em `02966a1`. Frente orquestrada pelo Caju; pedido do Erick em 21/12
("as 3 imagens dessa tela"). Este documento é o checkpoint vivo da frente.

## O que muda para o jogador

Na aba Duelos, cada modo ganha a sua pintura no topo do cartão:

- **Amistoso** — pintura a óleo, cavaleiros de costas no pátio (`banner-amistoso-v2.png`).
- **Ranqueada** — arena à noite com o clarão azul entre os guerreiros (`banner-ranqueado-v1.png`, a v1 escolhida
  pelo Erick às 20:30; a v2 das espadas cruzadas **não** entra).
- **Treino** — herói e bonecos de treino ao entardecer (`banner-treino-v1.png`).

Registro das escolhas: `~/workspace/proactivity/duelos-tela-21-12/aprovacoes.md`.

## Plano

1. [x] Doc da fase commitado antes do código (este arquivo).
2. [x] Gerar os 3 pares WebP (1536×512 cheia + 768×256 leve) a partir das origens 2688×1536, recorte 3:1
   preservando o sujeito. Script pontual **fora do repo** (`~/workspace/orquestracao-claude/tmp-testes/duelos-banners/converter.py`):
   é uma conversão única de 3 arquivos; o repo não tem um conversor genérico de PNG→banner e criar um agora seria
   código sem segundo uso. Nomes: `duelo-amistoso`, `duelo-ranqueada`, `duelo-treino` (+ `-768`).
3. [x] Plugar no `static/index.html`: `<img>` leve como primeiro filho de `#desafio-form`, `#ranqueada` e
   `#treino`, no padrão das outras imagens estáticas do HTML (`-768.webp?v=1`, `width/height`, `alt`,
   `loading="lazy"`, `decoding="async"`). Alt em pt-BR descrevendo a cena.
4. [x] CSS mínimo no bloco de Duelos do `static/gravura.css`: a arte encosta nas bordas do cartão (sangra o padding),
   sem borda própria (regra 10: a única borda continua sendo a do cartão, o elemento folha), proporção 3:1,
   `object-fit: cover`. Nenhum hex novo.
5. [x] Guardas: `scripts/ux/checar-duelos.mjs` confere os 3 banners (carregados, 3:1, dentro do cartão do seu modo,
   com alt) e conta a arte como conteúdo na medida de vão interno; teste pytest de HTML fixando as 3 artes nos 3 modos.
6. [x] Procedência no `LICENSES-ASSETS.md`; item no `docs/mapa-do-que-falta.md` marcado com o número do PR.
7. [x] Verificação local completa (pytest focado + vizinhança, ruff, catraca, checadores de tela em 360×640,
   412×892 e 1366×768 + `checar-duelos.mjs`, capturas dos 3 modos, peso dos 6 WebP).
8. [x] Push, PR aberto, op na `fila-publicacao.json`, doc fechado.

## Checkpoint

- Passo 1 feito (doc commitado, `6408ff0`); PR #365 aberto logo em seguida (PR primeiro).
- Passo 2 feito. Recorte 3:1 na largura inteira, topo em fração da altura: Amistoso 0,17; Ranqueada 0,215;
  Treino 0,215 (cabeças, espadas e o choque inteiros; pés cortados, que não cabem em 3:1). WebP `method=6`, qualidade
  escolhida pelo maior valor que cabe no teto (cheia ≤ 75 KB, leve ≤ 28 KB):

  | arquivo | tamanho | qualidade | bytes |
  |---|---|---|---|
  | `duelo-amistoso.webp` | 1536×512 | 56 | 73.622 |
  | `duelo-amistoso-768.webp` | 768×256 | 78 | 27.248 |
  | `duelo-ranqueada.webp` | 1536×512 | 42 | 72.580 |
  | `duelo-ranqueada-768.webp` | 768×256 | 58 | 27.882 |
  | `duelo-treino.webp` | 1536×512 | 78 | 70.206 |
  | `duelo-treino-768.webp` | 768×256 | 82 | 27.988 |

  As pinturas são densas (multidão na arena, palha e poeira no pátio): com o teto dos vizinhos (~20 KB leve) a
  Ranqueada perdia detalhe visível; ficaram em ~27–28 KB, abaixo do teto de 40.960 B da casa.
- Passo 3 feito: as 3 `<img class="duelo-capa">` (leve, `?v=1`, 768×256, `lazy`/`async`, alt pt-BR) como primeiro
  filho de cada cartão. O HTML pede só a leve, como as outras imagens estáticas do `index.html` e o cartão do
  `banner.js`; a cheia fica no repo pela convenção dos dois tamanhos (`test_banners_tem_versao_leve`).
- Passo 4 feito: uma regra em `static/gravura.css` (bloco Duelos), `#lobby .duelo-cartao > .duelo-capa`, sem hex.
- Passo 5 feito.
  - `scripts/ux/checar-duelos.mjs`: novo item 5, em que cada modo confere a SUA pintura (primeiro filho do cartão, a
    leve carregada, 3:1, encostada nas bordas, sem borda própria, alt ≥ 30 caracteres); no celular, só a pintura do
    modo à vista e uma captura por modo. Resoluções 360×640, 412×892 e 1366×768 somadas às de antes. A pintura
    conta como conteúdo na medida de vão interno (é conteúdo, não vão).
  - O checador estava **parado desde antes desta frente** e não rodava contra o main de hoje (fora do CI): (a) o
    cadastro não aceitava o Termo de conduta (o modal cobria a tela; agora `termo: true`, como os checadores do CI);
    (b) pedia o texto antigo do Treino ("Arena não dá XP"/"Treinar dá XP"), que mudou no PR #267 para "Nenhum dá XP"
    (decisão de 15/12, registrada no mapa); (c) importava `playwright-core` por ESM, que ignora `NODE_PATH`; agora
    usa `createRequire` como o `checar-ci.mjs`. Nada foi afrouxado: as checagens antigas valem com o texto atual.
  - **Altura em 1366×768 (divergência nomeada):** a meta de "Duelos em até 1,15 tela" é a do PR #118, medida em 1440
    e 1920, e continua igual lá (1440×900: 1,14 com as pinturas; 1920×1080: 1,00). Em 1366×768 o Duelos já media
    1,14 sem arte; com a pintura 3:1 (142 px) vai a 1,33. Como não há layout que caiba sem inventar um novo (fora do
    escopo), o checador põe em 1366×768 um teto de 1,35, catraca no número medido para só cair.
  - `tests/test_duelos_banners.py` (pytest, no CI): as 3 pinturas são o primeiro filho dos 3 cartões, leves, com
    `width/height/lazy/async` e alt; três arquivos diferentes; WebP nos dois tamanhos certos; leve ≤ 40.960 B;
    procedência registrada.
- Passo 6 feito: linha em `LICENSES-ASSETS.md` (299.526 B nos 6 arquivos; o modelo e os prompts não ficaram
  registrados na pasta de origem, o que fica dito lá); item em `docs/mapa-do-que-falta.md` (seção dos pedidos de UI)
  com o PR #365.
- Passo 7 feito, com o placar local abaixo (servidor em modo falso, `RPG_LLM_FAKE=1`, SQLite temporário):

  | verificação | resultado |
  |---|---|
  | `tests/test_duelos_banners.py` (novo) | 3/3 |
  | pytest focado (banners, arte, peso do front, paleta, pinturas, telas de duelo) | 51/51 |
  | pytest vizinhança: todo teste que lê `index.html`, `gravura.css`, banners, mapa ou licenças (86 arquivos) | 1026/1026 |
  | `ruff check app` (como o CI) + o teste novo | limpo |
  | `python scripts/catraca.py` | exit 0 |
  | `checar-duelos.mjs`, em 360×640, 360×740, 390×844, 412×892, 1366×768, 1440×900 e 1920×1080 | 114/114 |
  | `checar-duelo-ao-vivo.mjs` | tudo certo |
  | `checar-ci.mjs` (375/1280, claro/escuro, com axe) | Duelos 16/16; total 226 OK e 1 falha fora da frente (abaixo) |
  | peso dos 6 WebP (leve ≤ 40.960 B) | 27.248 · 27.882 · 27.988 B (cheias: 73.622 · 72.580 · 70.206 B) |
  | hotlink | nenhum: as 3 `<img>` apontam para `/static/art/banners/`; nenhuma URL externa no diff |
  | peso da primeira tela | a mesma: as `<img>` são `lazy` dentro da aba escondida, e o CSS ganhou 1 linha (`test_peso_do_front` verde) |

  `checar-ci.mjs`: a falha "Heróis: #lobby aparece" mudou de lugar a cada rodada (375-claro na primeira, 1280-escuro
  na segunda), acontece na primeira tela depois do login, antes de chegar a Duelos, e não toca nada desta frente
  (3 `<img>` na aba Duelos e 1 regra `.duelo-capa`). A primeira rodada também correu junto com o pytest `-n 4`. É
  instabilidade do ambiente local; o job "testes de tela" do CI no PR é o juiz.

  Capturas (fora do repo, para não pesar), em `~/workspace/orquestracao-claude/tmp-testes/duelos-banners/capturas/`:
  - celular, um arquivo por modo: `duelos-360x640-{amistoso,ranqueada,treino}.png`,
    `duelos-412x892-{amistoso,ranqueada,treino}.png` (também 360×740 e 390×844);
  - computador, página inteira com os 3 cartões lado a lado: `duelos-1366x768.png`, `duelos-1440x900.png`,
    `duelos-1920x1080.png`.
- Passo 8 feito: push por SSH conferido com `git ls-remote`; PR #365; op `merge-365-duelos-banners` em
  `fila-publicacao.json` (`aguardando_ci`; o vigia mergeia).

## Divergências do plano (nomeadas)

1. **1366×768 passa de 1,15 tela:** o Duelos vai de 1,14 (sem arte) a 1,33 tela. A meta de 1,15 do PR #118 vale
   em 1440 e 1920 e continua verde lá (1,14 e 1,00). Em 1366×768 o checador ganhou um teto de 1,35, catraca no
   número medido. Caber sem rolar em 1366×768 pede layout novo (por exemplo, o título sobre a pintura), que fica
   fora desta frente e é decisão de design.
2. **Peso acima dos vizinhos:** as leves têm ~27–28 KB, contra ~11–20 KB das pinturas de missão. São pinturas densas
   (multidão, palha, poeira), e a Ranqueada perdia detalhe visível no teto dos vizinhos. Continuam bem abaixo do
   teto da casa (40.960 B).
3. **O HTML pede só a leve.** Segue o padrão das imagens estáticas do `index.html` e o cartão do `banner.js`. A
   cheia (1536×512) fica no repo pela convenção dos dois tamanhos (`test_banners_tem_versao_leve`).
4. **Amistoso v2:** o `aprovacoes.md` diz "ok final do Erick pendente" (aprovada pelo Caju às 20:27). O brief da
   frente dá o trio como escolhido e registrado. Plugado como o brief manda; se o Erick quiser outra, basta trocar
   os 2 arquivos `duelo-amistoso*.webp` e a linha de procedência.
5. **Procedência sem modelo e sem prompt:** a pasta de origem não registra o gerador nem os prompts, e o
   `LICENSES-ASSETS.md` diz isso em vez de inventar.
6. **`checar-duelos.mjs` estava parado** (termo de conduta, texto do PR #267, import ESM). Foi reparado nesta frente
   porque era o checador dela, e nenhuma checagem antiga foi afrouxada.

## Checkpoint final

Frente entregue: verificação local verde (com a ressalva nomeada do `checar-ci`), push conferido, PR #365 aberto
com o corpo final, op na fila para o vigia, doc fechado. Nada pendente nesta branch. Script de conversão:
`~/workspace/orquestracao-claude/tmp-testes/duelos-banners/converter.py` (fora do repo; recria os 6 WebP a partir
das origens).
