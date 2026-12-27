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

1. [ ] Extrair para `static/tecnicas.css` toda regra em que **todo** seletor depende de uma classe `.tec-*` (menos
   `tec-voltar`), tirada do `gravura.css` e depois do `ux.css`, na ordem original e com o mesmo `@media`/`@container`.
   Regra com seletor misto (ex.: `dialog:is(.folha-baixo, .confirmar, .tec-folha)`) fica onde está.
2. [ ] `carregarTecnicasJs` baixa `tecnicas.css` junto com o `tecnicas.js` e só libera a montagem quando os dois
   chegarem. Subir o `?v=` de `gravura.css`, `ux.css` e `tecnicas.js` e ajustar os testes de pin.
3. [ ] Teste que impede o CSS de Técnicas de voltar para a primeira tela.
4. [ ] Provas: estilos calculados de cada elemento do hub (antes × depois) e capturas em 360×640, 412×892 e
   1366×768; suíte de telas; checadores de peso; `ruff check`; `python scripts/catraca.py`; pytest fora do tmpfs.
5. [ ] Conta do peso por arquivo no corpo do PR. Publicar a op push+pr na fila.

## Checkpoint

- 27/12: worktree e branch criadas, auditoria feita, documento da fase aberto (este commit).
