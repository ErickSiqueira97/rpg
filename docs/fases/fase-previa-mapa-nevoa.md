# Prévia do mapa: sem faixa bege e sob a névoa

Origem: relato do Erick (dono) com prints de produção, desktop, 21/12 ~16:55. A prévia do mapa da Cripta de Khorval
aparece com faixa bege (letterbox) e as prévias (Cripta e Minas do Rei Sem Sombra) mostram o mapa inteiro revelado, sem a
névoa. Decisão do Erick: a prévia mostra o mapa como ele COMEÇA na missão — sob névoa, só a entrada e o próximo objetivo à
vista.

Branch: `caju/previa-mapa-nevoa`, a partir da main `77b593c1`. Defeito 3 (pílulas de moeda da barra superior) só entra
aqui se tocar os mesmos arquivos; senão vai em `caju/hud-moedas-desktop` com documento próprio.

## Passos (checkpoint vivo)

- [x] 0. Documento da fase (este arquivo)
- [x] 1. Defeito 1 — reproduzir: Cache-Control do fundo `?v=1` e prova de que o `?v=` do JSON não passa por `app/estaticos.py`
- [x] 2. Defeito 1 — correção: URL do fundo entregue pela API com a versão do conteúdo do arquivo (4 mapas do importador e o
      fundo padrão), fallback para o declarado sem arquivo; teste de guarda
- [x] 3. Defeito 1 — `scripts/gerador/assets.py`: o `?v=` do JSON vira só marca (documentado)
- [x] 4. Defeito 2 — reproduzir a prévia no navegador e achar onde a névoa se perde
- [x] 5. Defeito 2 — guarda na camada do payload e da montagem (não havia perda no código; ver Divergência)
- [x] 6. Verificação: pytest focado, node --test, ruff, catraca, telas (360×640, 412×892, 1366×768)
- [x] 7. Corpo do PR (`pr-previa-mapa-corpo.md`) e fila de publicação (`merge-previa-mapa-nevoa`, aguardando_pr)

## Achados

### Defeito 1 — faixa bege na Cripta: cache de um ano numa URL que nunca muda (confirmado)

Evidência (app local, modo falso, porta 8791):

- `curl -I /static/img/mapas/cripta-de-khorval.svg?v=1` → `cache-control: public, max-age=31536000, immutable`
  (`app/factory.py`, `CacheDosEstaticos`: qualquer `?v=` não vazio = cache longo).
- `GET /api/missoes` → `mapa.fundo = "/static/img/mapas/cripta-de-khorval.svg?v=1"`, literal: a URL vem de
  `data/mapas/missao-*.json` pelo `app/mapas.py` e não passa pelo `app/estaticos.py`, que só reescreve `?v=` dentro de
  HTML/JS/CSS servidos.
- `git log` do SVG: `0e8cf39`/`b8af038` com `viewBox="0 0 1600 900"`; `8db7995` (#349) com `1600 1120`, mesmo nome e
  mesmo `?v=1`. Quem baixou o 16:9 antes do #349 segue com ele (immutable, um ano) → letterbox; quem não tinha (Minas no
  aparelho do Erick) vê certo.

Correção: `Versoes.url()` (novo, `app/estaticos.py`) troca o `?v=` de uma URL avulsa de `/static` pelo hash do arquivo
(mesmo hash e o mesmo cache por mtime/tamanho do resto do sistema); `app.mapas.fundo_versionado()` aplica no `fundo` do
mapa da missão (4 do importador e o padrão `mapa-local.svg`) e do mapa da saga. Sem arquivo, sai o declarado. Hoje:
`cripta-de-khorval.svg?v=d1a5a87856`, `minas-do-rei-sem-sombra.svg?v=3471d1b6af`.

Gerador: a URL é escrita em `scripts/gerador/superficies.py` (`mapa_json`), não em `assets.py`; o `?v=1` ficou e virou
só marca (comentado no código). Regerar o SVG muda a URL sozinho.

Testes: `test_fundo_sai_com_a_versao_do_conteudo_do_arquivo` e `test_mudou_o_svg_do_fundo_muda_a_url_entregue`
(`tests/test_mapas.py`, 16/16 verde).

Prova na tela: com o SVG de antes do #349 (`b8af038`, 1600×900) servido no lugar do fundo, a prévia da Cripta em
1366×768 mostra as duas faixas bege em cima e embaixo — o print do Erick. Com o arquivo atual, nenhuma faixa.

### Defeito 2 — prévia sem névoa: o código atual não perde a névoa; a tela do print era de antes do deploy dela

Reprodução (app local, modo falso, Chrome do Playwright, 360×640, 412×892 e 1366×768), camada por camada:

- Payload do catálogo (`/api/missoes`) e de progresso (`/api/missoes/progresso`, aventura em andamento): `nevoa.raio`
  presente e só a entrada e o próximo objetivo fora da névoa (Cripta: 3 cobertos; Minas: 5).
- Janela de Aventuras (`aventuras.js`, `rpgMapa.montar` só leitura): `.mp-veu` desenhado, `fill` `rgb(243,231,201)`,
  `opacity 0.88`, máscara e degradê com id próprio (`mp-veu-N`) no mesmo SVG, bruma nos pontos cobertos. Captura igual ao
  mapa da missão no turno 1.
- Produção (GET públicos, só leitura): `/api/missoes` já traz `nevoa` e os ícones `nevoa` nas duas missões; o
  `mapa.js?v=77a3ccb566` de produção é **byte a byte** o local; não há cache persistente do catálogo no cliente
  (localStorage/sessionStorage) e o `index.html` sai `no-cache`.
- Linha do tempo: a névoa (#313) entrou na main às 16:42; o `Last-Modified` dos estáticos de produção é 16:48:03 (o #325),
  então o deploy com a névoa é de 16:48 em diante; o print é de ~16:55. A página aberta no desktop do Erick quase certamente
  é de antes desse deploy: o lobby é uma página única, e `app.js`/`aventuras.js`/`mapa.js` (o `mapa.js` antigo ignora o
  campo `nevoa`) e o catálogo ficam na memória até recarregar.

Guarda (para a névoa não se perder no caminho daqui em diante):

- `tests/test_nevoa.py::test_previa_do_catalogo_nasce_sob_a_nevoa_igual_ao_comeco_da_missao`: pela API, as 4 missões do
  importador saem com `nevoa`, só entrada + próximo objetivo à vista, cobertos sem nome nem objetivos, e o conjunto coberto
  é o mesmo do mapa dentro da missão no começo.
- `tests/js/mapa-nevoa.test.mjs`: duas prévias só leitura na mesma página, cada véu com a máscara e o degradê no próprio SVG
  e ids diferentes.
- `scripts/ux/checar-aventuras.mjs` (job de telas do CI): a prévia da Cripta e das Minas nasce sob a névoa e o fundo vem
  com `?v=<hash>` nas três telas.

### Placar das verificações (local, versões do CI)

- pytest focado + vizinhança (`test_mapas`, `test_nevoa`, `test_cota_estaticos`, `test_peso_do_front`, `test_arte_ia`,
  `test_gerar_missao`, `test_missoes_geradas`, `test_fase41_aventuras`, `test_aventura_tela`, `test_pista_nao_e_marco`,
  `test_objetivo_pela_pista`, `test_hud_chips`): **596 passed**.
- `node --test tests/js/*.test.mjs`: **286/286** (node 24.22 nesta máquina; o CI usa 22).
- `ruff check app` (0.16.9): limpo. `python scripts/catraca.py`: **exit 0** (1 item melhorou; não gravado).
- Telas (Chrome do Playwright, 360×640, 412×892, 1366×768): `checar-aventuras.mjs` **309 OK / 0 falha** (com as 6
  conferências novas da prévia); `checar-mapa.mjs` **39 OK / 0 falha**.

### Divergência do plano

- Defeito 2: o plano pedia achar onde a névoa se perde e corrigir a camada. A reprodução provou que nenhuma camada perde a
  névoa no código atual (= produção); a causa do print é tempo de deploy/aba aberta antes dele. Nada no mapa mudou —
  o comportamento dentro da missão segue idêntico. Entraram só as guardas acima. Fica como sugestão (fora desta frente):
  avisar a aba aberta quando sai um deploy novo, para o jogador recarregar.
- `scripts/ux/checar-mapa.mjs` falhava na main (3 falhas, "o detalhe da missão não mostrou Abrir mapa"): procurava o
  detalhe antigo `#aventura-bloco`, que o #327 trocou pela janela `#aventura-janela`. O seletor aceita os dois agora.
- Defeito 1: a URL do fundo é escrita pelo gerador em `scripts/gerador/superficies.py`, não em `assets.py`.
