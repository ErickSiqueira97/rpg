# RESUMO — Árvore ARV1 + ARV2 (frente F6 do plano anti-cara-de-IA)

Branch `caju/arvore-arv1-arv2`, base `main` `16c02097`. Sem push e sem PR (a mesa publica). Documento da fase
(checkpoint e divergências): `docs/fases/fase-arvore-arv1-arv2.md`. Arquivo mudado: só `static/arvore.css`.

## O que mudou

### ARV1: nome dos Dons invisível (`f853d4ed`)

- **Causa:** `#lobby [role="tabpanel"] h4` (`gravura.css:738`, 1-1-1) vencia `.arvore .arv-dom-item h4` (0-2-1). O nome
  saía em `rgb(78,54,32)`, tinta sobre o pergaminho escuro.
- **Conserto:** a regra passa a ser `.arvore .arv-dom-item h4, #lobby .arvore .arv-dom-item h4` e define a fonte
  inteira (peso 400, entrelinha 1.2, sem espaçamento nem caixa), para o nome sair igual no herói e na missão.
- **`p.arv-carta-meta`:** `color-mix` com 40% da Via (era 55%) e o resto em `--fixo-areia`. A cor de Via não muda.

### ARV2: acento do "Árvore" cortado (`709f446e`)

- **Causa:** `overflow: hidden` (para a reticência) recorta na caixa do texto, e o acento da IM Fell passa da
  entrelinha.
- **Conserto:** `padding-block: 0.3em` no `.arv-titulo`. O acento fica dentro da caixa, a reticência continua e a
  faixa segue com a altura do toque (48,8 px antes e depois, nas 5 vistas). No celular em pé o título fica escondido
  (só para leitor de tela) e zera o padding, para voltar a ter 1 px.

## Medidas (contraste pelo pixel: cor computada × mediana do fundo com o texto apagado)

| Vista | `h4` Dons antes | `h4` Dons depois | pior `arv-carta-meta` antes | depois | título |
|---|---|---|---|---|---|
| 360×640 | 1,06–1,14 | 5,58–5,69 | 4,50 (Aura) | 5,20 | escondido (em pé) |
| 412×892 | 1,06–1,07 | 5,58–5,61 | 4,56 (Aura) | 5,28 | escondido (em pé) |
| 1366×768 | 1,01–1,08 | 5,26–5,69 | **4,24** (Aura), 4,29 (Sangue), 4,46 (Engenho) | 4,90 | "Arvore" → "Árvore" |
| 640×360 | 1,04–1,05 | 5,75–7,24 | 4,56 (Aura) | 5,28 | "Arvore" → "Árvore" |
| 892×412 | 1,07–1,18 | 5,55–5,86 | 4,50 (Aura) | 5,20 | "Arvore" → "Árvore" |

A meta foi medida numa carta de cada Via (as 10 e Qualquer Via), nas 5 vistas.

## Provas

- Checadores (servidor falso, `DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite`, sementes do `semear_arvore.py`):
  `checar-arvore.mjs`, `checar-arvore-responsiva.mjs` e `checar-arvore-centro.mjs`: "Tudo certo".
  `checar-arvore-sem-via.mjs` passou "Tudo certo" em 2 de 5 rodadas. A falha é intermitente e também acontece na base
  (1 de 3): às vezes a aba Técnicas é desmarcada antes da medida. Detalhe nas divergências do doc da fase.
- `pytest tests/test_arvore*.py tests/test_mesa_entrega.py`: 207 passaram. `tests/test_arte.py` e
  `tests/test_saldo_moeda.py` (que leem CSS): 10 passaram.
- `ruff check .`: ok. `python scripts/catraca.py`: saída 0.
- Prints de antes e depois, fora do repo: `~/workspace/orquestracao-claude/tmp-testes/arv-f6/{antes,depois}/`
  (`*-01-teia`, `*-01b-titulo` recorte do título, `*-02-carta-*`, `*-05-dons`, e `medidas.json`), nas vistas 360×640,
  412×892, 1366×768, 640×360 e 892×412. O script é `tmp-testes/arv-f6/medir.mjs`.

## Ajuste da mesa no PR #484 (23/12, pós-revisão do Duet)

- A revisão apontou o pior caso da meta como 4,29:1 (Sangue, 1366x768). A mesa RE-MEDIU com o mesmo roteiro
  (`tmp-testes/arv-f6/medir.mjs`, servidor falso na branch): a 40% o pior caso é **4,90:1 (Aura, 1366x768)** e
  Sangue marca 4,95:1 — o 4,29 era o valor de ANTES da correção (tabela acima). Medidas em `/tmp/med-40/`.
- Mesmo assim, a pedido da revisão, a mistura desceu mais um passo: **40% → 35%** da Via em `.arv-carta-meta`.
  Re-medido nas 5 vistas (`/tmp/med-35/`): pior caso **5,14:1 (Aura, 1366x768)**, Sangue 5,18:1, Engenho 5,32:1;
  nas demais vistas o pior é 5,46:1. Todas as Vias acima do AA (4,5:1) com margem.
