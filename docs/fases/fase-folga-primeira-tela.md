# Fase: folga no peso da primeira tela (frente Sasa)

Branch `caju/folga-primeira-tela`, base `main` `b1a51055`. Worktree `rpg-folga-primeira-tela`.

## Problema

O teto da primeira tela (`tests/test_peso_do_front.py::test_primeira_tela_nao_engorda`, 240 KB =
245.760 B, gzip do minificado) estava com poucos bytes de folga: 4 B depois do rebase do 271 e 248 B na main
`b1a51055`. Qualquer tela nova estourava o teto e derrubava o CI (foi a causa escondida do #614).
**Meta:** ter pelo menos 3 KB de folga sem mudar o visual nem o comportamento de nenhuma tela.

## Auditoria (main `b1a51055`, bytes gzip do minificado)

| arquivo | B | primeira pintura? |
|---|---:|---|
| app.js | 65.898 | sim (núcleo) |
| gravura.css | 34.919 | sim, mas tem ~4,3 KB do **hub de Técnicas** (`.tec-*`) |
| ux.css | 30.980 | sim, mas tem ~1 KB do **hub de Técnicas** (`.tec-*`) |
| index.html | 23.632 | sim |
| inventario.js | 16.863 | Mochila: muitos pontos de chamada síncronos |
| grupo.js | 11.428 | mesa em grupo: síncrono |
| mapa.js | 8.848 | mapa: chamado de forma síncrona em app/aventuras/grupo-ferramentas |
| demais (29 arquivos) | 53.944 | |
| **total** | **245.512** | folga 248 B |

Por que o hub de Técnicas:
- O `tecnicas.js` **já baixa tarde** (`carregarTecnicasJs` no `app.js`, plano de 14/12, Fase B), mas o CSS dele
  ficou no `gravura.css` e no `ux.css`, que entram na primeira pintura.
- As classes `.tec-*` só são geradas pelo `tecnicas.js`. A única exceção é `tec-voltar`, que o `arvore.js` também
  usa. As regras que citam `tec-voltar` continuam onde estão.
- O padrão é o do `hud-missao.css`, `arvore.css` e `rankings.css`: a folha da própria tela baixa com o módulo, e a
  tela só monta depois que a folha chega, então nada pisca sem estilo.

Descartados: tirar `mapa.js`, `inventario.js` ou `grupo.js` da primeira tela exigiria transformar em assíncronas
dezenas de chamadas síncronas (`rpgMapa.montar`, `rpgInventario...`) no `app.js` e nos módulos de mesa. O risco de
mudar o comportamento é alto, e o próprio `app.js` engordaria.

## Plano

1. [x] Extrair para `static/tecnicas.css` toda regra em que **todo** seletor depende de uma classe `.tec-*` (menos
   `tec-voltar`), tirada do `gravura.css` e depois do `ux.css`, na ordem original e com o mesmo `@media`/`@container`.
   Regra com seletor misto (ex.: `dialog:is(.folha-baixo, .confirmar, .tec-folha)`) fica onde está.
2. [x] `carregarTecnicasJs` baixa `tecnicas.css` junto com o `tecnicas.js` e só libera a montagem quando os dois
   chegarem. Os `?v=` **não** sobem: são só marcas, e o servidor troca cada um pelo hash do conteúdo (`app/estaticos.py`).
   Mexer no pin só criaria conflito com outras frentes no `index.html`.
3. [x] Teste que impede o CSS de Técnicas de voltar para a primeira tela.
4. [ ] Provas: estilos calculados de cada elemento do hub (antes × depois) e capturas em 360×640, 412×892 e
   1366×768; suíte de telas; checadores de peso; `ruff check`; `python scripts/catraca.py`; pytest fora do tmpfs.
5. [ ] Conta do peso por arquivo no corpo do PR. Publicar a op push+pr na fila.

## Checkpoint

- 27/12: worktree e branch criadas, auditoria feita, documento da fase aberto (este commit).
- 27/12: passos 1 e 2 feitos. 293 regras movidas (214 do gravura.css, 78 do ux.css e o `@keyframes tec-folha-sobe`),
  separadas por um analisador de blocos (`folga-tmp/extrair_tec.py`, fora do repo). A conferência
  (`folga-tmp/conferir.py`) dá o mesmo multiconjunto de regras antes e depois: 3.415 regras, nada perdido nem duplicado.
  Os comentários que ficaram sem regra saíram (`folga-tmp/limpar_orfaos.py`). Peso: 245.512 → **240.230 B (folga
  5.530 B)**. O `tecnicas.css` pesa 6.067 B gzip e baixa com o hub. Próximo passo: provas de estilo calculado e capturas.
- 27/12: passo 3 feito. `test_css_do_hub_de_tecnicas_fica_fora_da_primeira_tela` (no `test_peso_do_front.py`)
  acusa 258 regras do hub na main (193 no gravura.css e 65 no ux.css) e 0 nesta branch. Cinco testes de tela conferiam
  regras que se mudaram (`test_herois_tecnicas_redesenho`, `test_novato_fluxo`, `test_sobras_reteste`,
  `test_tecnicas_desktop` e `test_ux5_listagens`). As asserções continuam com o mesmo texto e só passam a ler o
  `tecnicas.css`. As que conferem regras que não se mudaram continuam no `ux.css`/`gravura.css`. Rodando os 10 arquivos
  da vizinhança: 98 passam.
- 27/12: **regressão achada pela prova de estilo calculado e corrigida.** No 360, o link da licença do hub
  (`.tec-srd a`) caía de 44 px para 24 px. A regra mista do `ux.css` (`.gravura .tec-srd a, body:has(.changelog-corpo)
  header.topo a { min-height: var(--toque) }`) ficou na primeira tela e passou a perder para uma regra movida, que agora
  chega depois. Correção geral: toda regra que **fica** mas também alcança `.tec-*` ganha no `tecnicas.css` uma cópia da
  parte `.tec-*` do seletor, no mesmo ponto da ordem. São 9 cópias: `tec-voltar` (a Árvore também usa), `.tec-srd a` e as
  folhas `dialog:is(.tec-folha)[open]`. Dentro do `:is()` só de classes, a cópia guarda só a classe `.tec-*`, com a mesma
  especificidade. Ficam sem cópia o `html:has(dialog.tec-folha[open])`, cujo alvo é o `html`, que nenhuma regra movida
  pega, e o `:is(...)` do `celular.css`, que tem especificidade (1,1,0) e por isso ganha de toda regra movida (nenhuma
  tem `#id`) em qualquer ordem. Conferência: 3.415 regras = ficaram + 293 movidas, e mais as 9 cópias. Peso:
  **240.229 B (folga 5.531 B)**. O `tecnicas.css` pesa 6.251 B gzip. ruff ok, catraca ok, vizinhança 98/98.
- 27/12: provas em andamento. Servidores próprios: base `b1a51055` e branch, com a Árvore ligada (8891/8892) e
  desligada (8893/8894), minificados como em produção. Bancos `/tmp/rpg-folga-*.sqlite`.
  - Árvore ligada (padrão da produção): checadores do CI iguais e verdes na base e na branch: `checar-ci` 199/199
    (sem axe, que não está instalado nesta máquina), `checar-herois-tecnicas` 108/108, `checar-carregando` 53/53 e
    `checar-aventuras` 345/345.
  - Árvore desligada (o hub do `tecnicas.js`): `playtest-518-tools/folga-comparar-tecnicas.mjs` compara o
    getComputedStyle inteiro (com ::before/::after) e a caixa de todo elemento do documento, base × branch. Estados:
    lobby, hub, cada aba interna e o detalhe aberto e fechado. Em 360 e 412 tudo saiu igual. As únicas diferenças são
    de conteúdo, não de CSS: a largura do nome da conta (sorteado na semente, corrigido no roteiro) e a lista de
    desafios de hoje, sorteada por conta.
  - Peso no merge com a main atual `9536ecdf`: main 245.699 B (61 B de folga) → merge 240.421 B (**5.339 B de folga**).
