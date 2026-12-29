# Cartão 126: Diário e Objetivos sem spoiler, fatia D1 (sem contagem)

Desenho: `missao31-astra-diario-objetivos.md` (Astra, 23/12/2026). As 4 decisões foram fechadas pelo Erick na ligação de 23/12.
Base: main `64428f31`.

**D1 aprovada:** sem total e sem "faltam X" antes do fim. O que falta fica "Por descobrir.", e no máximo aparece "N feitos".
D2 (limite de 40 eventos no Diário) já é o comportamento atual. D3 e D4 ficam fora desta fatia (ver abaixo).

## Checkpoint

- [x] Mapa da missão (`app/mapas.py`, `static/mapa.js`): o resumo diz "N objetivos concluídos", sem "de M".
- [x] Bússola e contador do mapa no celular (`static/app.js`): "N✓" no lugar de "N/M"; o aria-label diz "N objetivos feitos".
- [x] Cartões de Aventuras (`static/aventuras.js`): "N etapas feitas" no lugar de "Etapas N/M" em partidas solo, mesa e
      missão em andamento. Uma missão concluída continua com "Etapas M/M", porque depois do fim a lista completa pode ser mostrada.
- [x] Testes afinados para a régua nova: `test_nevoa`, `test_novato_fluxo_3`, `test_fase0_missao_farol` e `checar-aventuras.mjs`.
- [x] Gates: ruff, catraca, pytest focado (35 arquivos: 1346 ok depois de afinar a prévia do catálogo em `test_novato_fluxo_3`), JS 536/536, `checar-aventuras.mjs` local sem FALHA.

## Fora desta fatia (nomeado, não feito)

- A lista de marcos sem mapa (`preencherMarcos` em `static/app.js`) ainda mostra cada marco pendente pelo texto do objetivo.
  Pela R4, a correção seria "ativo + Por descobrir.". Isso muda o desenho da folha e fica para um PR próprio.
- D3 (revelação da missão para o grupo inteiro), D4 (título sem o chefe) e a regra do payload (R5, C-06) ficam de fora.
  D4 e o payload pré-jogo estão na frente do cartão 131 (Sasa).
