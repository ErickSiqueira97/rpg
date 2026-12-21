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
- [ ] 4. Defeito 2 — reproduzir a prévia no navegador e achar onde a névoa se perde
- [ ] 5. Defeito 2 — correção na camada certa + teste
- [ ] 6. Verificação: pytest focado, node --test, ruff, catraca, telas (360×640, 412×892, 1366×768)
- [ ] 7. Corpo do PR e fila de publicação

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
