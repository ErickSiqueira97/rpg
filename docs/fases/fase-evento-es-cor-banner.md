# Fase: cor própria do selo ES + banner do cervo espectral (Grimdale)

Branch `caju/evento-es-cor-banner`, a partir da `main` `1c6fa4c` (pós-#358).
Ordem do Erick (21/12 20:06): "a cor do ES tem que ser diferente". No mesmo PR, o banner provisório da missão
(silhueta de cervo em SVG) vira a arte aprovada do chefe (`banner-cervo-v1.png`).

## Checkpoint (fonte da verdade)

- [x] 0. Leitura: `static/styles.css` (variáveis `--rank-*`), `static/ux.css` (cartão, losango, regras antigas por
  `data-rank`), `static/carrossel.js` (`carta()`), `static/aventuras.js` (`preencherJanela`), `app/mapas.py`
  (`portal_do_evento`), `static/app.js` (`mostrarEvento`), importador (`scripts/gerador/assets.py`,
  `superficies.py`, `entrada.py`), `docs/arte/banners.md`.
- [x] 1. Doc da fase + PR aberto: **#364**.
- [x] 2. Cor do ES: `--evento-cor` em `styles.css`; cartão (`data-selo` no `article`), topo, losango e "ES · Especial"
  do detalhe (`data-selo` no `<small>`, cor puxada para a tinta do tema). Tom final decidido no passo 6 pelo print.
- [x] 3. Teste da cor: `tests/test_ux5_visual.py::test_selo_de_evento_com_cor_propria` + `tests/js/carrossel-carta.test.mjs`
  (cartão de evento com `data-selo`, cartão comum sem). 11/11 + 7/7.
- [x] 4. Importador: `banner_formato: webp` + `banner_faixa_topo` (validação em `entrada.py`, `banner_pintado()` em
  `assets.py`, `_banner_pintado()`/`_banner_svg()` em `superficies.py`, escrita binária, troca da linha de licença),
  LEIA-ME. `tests/test_gerar_missao.py` 48/48 (4 casos novos de recusa + WebP real nos dois tamanhos, idempotência,
  troca svg→webp com `--force`, faixa fora da arte).
- [x] 5. Banner do cervo: `banner-cervo-v1.png` copiada para o pacote como `artes/cervo-espectral.png` (sha256
  `a7112e81…`, idêntica à fonte); entrada com `banner_formato: webp` e `banner_faixa_topo: 16`; regerada com
  `--force` (autoconferência ok, 635 testes amarrados verdes). Saída: `longa-geada-de-vau-das-candeias.webp`
  1536×512, 58.826 B (q76) e `-768.webp` 768×256, 19.498 B. As duas imagens conferidas a olho. Segunda rodada sem
  `--force`: os 10 arquivos "igual" (byte-estável). Removido o `.svg` provisório (nada mais o cita; o `-768.webp`
  falso foi sobrescrito pelo WebP real). Teto da versão cheia: 60 KB (em q80 dava 72.278 B, acima dos 20 a 60 KB
  do guia `docs/arte/banners.md`). Guarda nova em `tests/test_grimdale_natal.py`. Focados: 595/595.
- [~] 6. Verificação: focados, JS, ruff, catraca, checadores e prints feitos (abaixo). `main` andou (#360, #363, #366,
  #365): mesclada na branch, conflito só em `LICENSES-ASSETS.md` (linhas vizinhas: mapa do #366 + banner daqui +
  duelos do #365), resolvido; gerador em dry-run na árvore mesclada = 10/10 "igual". Suíte completa na árvore mesclada.
- [ ] 7. Corpo do PR atualizado + operação de merge na fila.

## Decisões

### Cor: `--evento-cor` (azul-gelo)

- **Tom final: `#4a98b6`** (não o `#6fb6cf` sugerido). Medido e visto no print: o "ES" nata (`--fixo-nata`
  `#fff8e6`) sobre `#6fb6cf` dá 2,14:1, abaixo de 3:1 até para letra grande, e no print a sigla some no losango
  claro. `#4a98b6` dá 3,07:1, segue azul-gelo (frio, claro, puxado ao ciano) e fica longe do rank C (`#2f5d8a`, azul
  marinho, bem mais escuro: 6,49:1 contra a nata), do anil `#4752c4`, do rosa e do dourado. Lado a lado na barra de
  ranks e no cartão, ES e C não se confundem.
- "ES · Especial" no detalhe: `color-mix(in srgb, var(--evento-cor) 60%, var(--tinta))` = `#3e6774` no tema claro
  (≈5:1 no papel) e um gelo claro no escuro; o mesmo token, sem hex novo.

- Onde nasce: `static/styles.css`, ao lado das `--rank-*`. É o único hex novo do PR.
- Como entra no cartão: `carta()` marca também o `article` com `data-selo` quando há selo de evento. A regra
  `#lobby .carta-carrossel[data-selo]` (e o próprio `.carta-rank[data-selo]`) troca `--rank-cor` por
  `var(--evento-cor)`. Por que no `article` e não com `:has()`: a moldura e o topo colorido são do `article`; marcar o
  dono deixa a regra com a mesma forma das de rank (`[data-rank]`), sem depender de `:has()` em aparelho antigo, e
  o seletor ganha especificidade igual à das regras de rank, vindo depois delas. O `data-rank` do selo e do cartão
  continua "E" (o checador de Aventuras lê o rank do `dataset.rank`, correção `a68623f` do #358).
- Detalhe: o `<small>` do cabeçalho da janela ganha `data-selo` quando o item tem sigla e uma regra pinta o texto com
  a cor de evento. Item comum: o atributo sai, nada muda.

### Banner: modo `banner_formato: webp` no importador

O importador só sabia embrulhar o banner num SVG (WebP em base64, porque o canal de push antigo só levava texto) na
proporção da carta (2,28:1). O push agora é git de verdade e o padrão dos banners pintados é 3:1 em WebP. Para
trocar o banner **pela entrada** e regerar pela via oficial, o importador ganha um modo de dado, não código por
missão:

- `assets.banner_formato: webp` (padrão `svg`, que não muda nada para as outras missões geradas);
- `assets.banner_faixa_topo: <y>`: a linha da arte-fonte onde começa a faixa 3:1 (largura toda);
- saída: `static/art/banners/<id>.webp` (1536×512) e `<id>-768.webp` (768×256, ≤ 40.960 B), binários; o JSON da
  missão passa a `"banner": "<id>.webp"` e o `banner.js` pede a `-768.webp` no cartão.

## Divergências do plano (nomeadas)

- O importador mudou (Python), porque a entrada não tinha como pedir WebP 3:1. É mudança do importador (vale para
  qualquer missão futura com banner pintado), não código por missão.
- A faixa 3:1 na largura toda da arte (2688 px) tem 896 px de altura dos 1536: não cabe o cervo com cascos e reflexo.
  O recorte (y = 16..912) mantém a galhada inteira, a cabeça e o corpo; as pernas saem do quadro abaixo do peito.
- Portal no mapa: `app/mapas.py` monta o nó com `"sigla": "ES"`, mas nenhum arquivo de `static/` desenha esse nó
  hoje (o mapa-múndi da Guilda ainda não existe; o portal aparece como a faixa do topo). A faixa do topo não mostra
  sigla nem selo. Nos dois lugares não há selo para colorir sem criar componente novo (gate criativo): fica nomeado.

## Verificação

- Focados (eventos, grimdale, banners, arte, pinturas, peso, paleta, ux5, gerador, carrossel, aventuras, mapas,
  névoa, ganchos, estáticos): **595/595**.
- JS (`node --test tests/js/*.test.mjs`, o passo do CI): **291/291**.
- `ruff check app` (0.16.9, a do CI) limpo, e também nos arquivos de `scripts/gerador` e testes tocados;
  `python scripts/catraca.py` exit 0 (54 funções acima de 12, como antes; mypy do motor 0).
- Suíte completa (`pytest -n 6 --dist loadfile`), primeira rodada: 5.710 passaram e 24 pularam, nenhuma falha, mas o
  meu `timeout` de 25 min cortou em 99%. Repetida no fim (abaixo).
- Prints (servidor com `RPG_EVENTOS=grimdale-natal@2026-12-21..2027-01-06`, herói com o Farol e a Prova feitos pela
  `app.guilda.aplicar_prova`): cartão ES com `--rank-cor` `#4a98b6` e topo `rgb(74,152,182)`, cartão comum E com o
  ferro `rgb(104,108,113)`, selo com `data-rank="E"`, capa com a `-768.webp` nova (768×256), detalhe "ES · Especial"
  com `data-selo`, nos três tamanhos, sem erro de JS.
- **Armadilha do ambiente:** outras sessões na mesma VM (worktrees `rpg-grimdale-mapa` e outros) derrubam o que
  estiver na 8766 e sobem servidor na 8765. Isso derrubou os meus servidores no meio de uma rodada. A rodada final
  usa portas exclusivas (8841 sem evento, 8842 com evento) e registra pid e cwd do servidor medido.
- Checadores na árvore final, em portas exclusivas (pid e cwd do servidor conferidos = este worktree):
  `checar-evento.mjs` **34/34** em duas rodadas seguidas (numa rodada anterior, com a VM em carga 8 por pytest de outra
  sessão, o caso 1366 "no ar" estourou a espera fixa de 2,5 s; repetido sem mudança de código, passou);
  `checar-aventuras.mjs` **321/321** sem evento e **321/321** com o Grimdale no ar; prints do cartão ES e do detalhe
  nas 3 resoluções conferidos a olho.
- **Árvore mesclada com a `main` (`c632fe4`):** focados **599/599** (com `test_duelos_banners`), JS **291/291**, ruff
  limpo, catraca exit 0, gerador em dry-run 10/10 "igual". Suíte completa (`pytest -n 4 --dist loadfile`, 31 min):
  **5.777 passaram, 25 pularam, 1 falhou**: `tests/test_carga.py::test_cem_jogadores_simultaneos` (p95 de 39 s contra o
  teto de 30 s). É ambiente: a `main` pura, num worktree descartável, falha igual aqui (p95 38,6 s), esta frente não
  muda nenhum arquivo de `app/`, e no CI deste mesmo head o teste passa. **CI do PR no head `c632fe4`: 16/16 verde**
  (+ CodeRabbit pulado).
- Mapa do que falta: não há item desta frente em `docs/mapa-do-que-falta.md` (nada a marcar).
