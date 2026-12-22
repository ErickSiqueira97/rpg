# Saldo com os ícones da Loja (topo = Loja)

Fonte da verdade do andamento. Branch `caju/saldo-icones-loja`, base `6b1d522` (main).

## Defeito

QA do Erick (22/12, 2 prints): no topo o saldo "ainda está como botão" — placas com glifo genérico de traço
(diamante vazado e um R num círculo). Dentro da Loja o mesmo saldo aparece com a gema facetada roxa
(`static/art/moeda-diamante.svg`) e a moeda de runa (`static/art/moeda-runa.svg`), e o da Loja é mais bonito.

## Onde mora (antes)

- Topo: `static/index.html` `#abrir-loja` com dois `.hud-chip` e SVG de traço inline; estilo em `static/ux.css`
  (`.hud-chip`, `.hud-icone`, `.hud-chip[data-moeda]`).
- Loja: `static/index.html` `.loja-moeda-chip > #loja-saldo.loja-saldo` / `#loja-saldo-runas.loja-saldo-runas`;
  estilo em `static/gravura.css` (pílula escura + `::before` com a arte), em dois blocos separados.
- Valores: `static/app.js` (`atualizarHudMoedas`, `atualizarMoedasLoja`, `contarNumero`) e
  `static/mesa/colecao.js` (saldo de Diamantes da Loja).
- Ficha e mesa: não têm saldo próprio; a mesa em grupo, a aventura e o duelo usam a mesma barra de cima.

## Plano

1. PR com este documento.
2. Componente único `.moeda-saldo[data-moeda]` (marcação + CSS num bloco só em `ux.css`): pílula da Loja com a
   arte rica no `::before`. Topo e Loja usam a mesma classe; os blocos antigos saem.
3. Topo: troca os SVG de traço pelo componente; cliques, ids, contador e `aria-label` iguais.
4. Loja: `#loja-saldo` e `#loja-saldo-runas` viram `.moeda-saldo`; "?" e destaque da moeda ativa iguais.
5. Testes de texto atualizados para a decisão nova + checador de tela (`checar-hud.mjs` e prints da Loja) em
   360×640, 412×892 e 1366×768.

Fora do escopo: os "?" da Loja, os Turnos (seguem `.hud-chip`), valores e regras de saldo.

## Andamento

- [~] 1. PR aberto — **BLOQUEADO**: esta sessão não tem credencial de push (`git push` pede usuário; `gh` sem login;
  o MCP do GitHub sem permissão). Os commits estão só no worktree `rpg-saldo-icones`, branch `caju/saldo-icones-loja`.
  Próximo passo de quem tiver acesso: `git push -u origin caju/saldo-icones-loja` e abrir o PR contra a `main` usando as seções "Defeito", "Provas" e "Divergências" deste documento como corpo.
- [x] 2. Componente `.moeda-saldo[data-moeda]` em `static/ux.css` (um bloco só): pílula de bronze sobre noite, arte no
  `::before` por `--moeda-arte`. Celular (≤ 32rem) com a pílula baixa da Loja; barra de cima no celular (≤ 30rem) com a
  mesma pílula mais justa (1.875rem, ícone 1.4rem) para o nome do herói não sumir.
- [x] 3. Topo: `#abrir-loja` sem SVG de traço; ids `#hud-diamantes`, `#hud-runas`, `#hud-runas-chip` iguais; clique abre a
  Loja como antes; brilho do contador acha o `.moeda-saldo`.
- [x] 4. Loja: `#loja-saldo` / `#loja-saldo-runas` viram `.moeda-saldo`; `preencherSaldo()` (app.js, exposto como
  `window.rpgPreencherSaldo` para `colecao.js`) monta número + nome. Saíram a cópia da pílula em `gravura.css` e a regra
  morta `.loja-saldo` de `mesa.css`. "?" e destaque da moeda ativa iguais.
- [x] 5. Testes: `tests/test_saldo_moeda.py` (novo); `tests/test_hud_chips.py` (a placa colorida de 21/12 virou a regra
  de 22/12). `checar-hud.mjs` abre a Loja pelo topo e compara ícone/pílula/fundo/borda dos dois lados.

## Provas (rodadas em 22/12)

- `checar-hud.mjs` em 320, 360, 390, 412, 1366 e 1440 px × lobby, saguão e aventura: **tudo certo** (inclui "topo e Loja
  com o mesmo componente" e "os dois ? da Loja continuam lá").
- Prints 360×640, 412×892 e 1366×768 do topo e da Loja aberta, main × branch: Loja idêntica à main; topo com a gema e a
  moeda de runa. Capturas em `~/tmp-saldo/v-novo`, `~/tmp-saldo/v-main` e `~/tmp-saldo/caps` (máquina local).
- pytest focado (22 arquivos que tocam HUD/Loja/estáticos + peso do front, paleta, cota de estáticos): 166 passaram.
  JS: loja-aventura, mesa-etapas-2-4, mesa-jogo, mesa-som-mudo, mesa-tabuleiros verdes. `ruff check .` limpo.
  `scripts/catraca.py` verde. Sem Python de produção tocado.

## Divergências e observações

- `tests/test_hud_chips.py::test_moedas_com_placa_de_hud_e_nao_botao_de_formulario` travava a decisão de 21/12 (placa de
  canto curto colorida por moeda, "não a pílula 999px"). O pedido de 22/12 a substitui: o teste virou
  `test_moedas_do_topo_sem_a_placa_antiga_de_glifo` e as regras novas estão em `test_saldo_moeda.py`.
- Barra do celular: com valores extremos (9999 ◆, 99999 Runas, 40/40) a 360 px o nome do herói corta em "A…" (na main
  já cortava em "Au…"). Com valores reais sobra espaço (ver `topo-360x640.png`).
- Gate para o Erick: os Turnos (ampulheta) seguem na placa clara `.hud-chip`, agora ao lado de duas pílulas escuras no
  computador. Fica fora do escopo desta frente; se ele quiser, é uma linha no mesmo componente.
- Fora do escopo, já existia na main: a 360 px o título "Loja" quebra em "Loj/A" ao lado das moedas.
- Primeira tela: as duas artes (1,5 KB + 2,1 KB) passam a baixar no lobby; `test_peso_do_front.py` verde.
