# Cartão 75 (emenda) — plugar os ícones de Aura liberados e deixar Transmutação pronta

Documento vivo da frente. Branch `caju/cartao75-plugue-aura`, base `main` `07256c0` (#857). Sasa, ordem da mesa
(Caju). A mesa abre o PR pela branch.

## Escopo

- Fonte: `~/workspace/proactivity/icones-tecnicas-piloto/tecnicas/<via>/<id>.webp` (1024×1024, FLUX.2).
- Destino: `static/img/tecnicas/<id>.webp`, **256×256, WebP q80, PIL LANCZOS** (mesmo tratamento do #580/#799);
  `bordas.json` regerado por `scripts/arte/medir_borda_icones.py`.
- Aura (liberados pelo Erick no #799): `aura_brado_racha`, `aura_couraca`, `aura_estalo`, `aura_onda_choque`,
  `aura_onda_sismica`. **Fora:** `aura_pulso_acelerado` — a arte atual tem anéis e pulseiras dourados na mão (a
  ressalva do Erick) e, além disso, foge da família (anel de runas no lugar das 4 gemas cardeais). Pede nova geração.
- Transmutação lote 1 (aguardam o Erick): `trans_chao_engole`, `trans_corrosao`, `trans_lanca_pedra`,
  `trans_pele_pedra`, `trans_remendo`, `trans_respingo_acido` — plugue em **commit separado**, não mergear antes da
  aprovação.
- Nada foi gerado nesta frente (geração é da mesa).

## Plano

1. [x] Doc da fase (este arquivo).
2. [x] Aura 5 + `bordas.json`: `2bb8475` (256 px: 7,0–10,6 KB cada; o comentário de contagem do teste foi 99 → 94).
3. [x] Transmutação 6 + `bordas.json`: **último commit da branch** (a mesa tira só a ponta se o Erick não aprovar).
4. [x] Gates (abaixo).
5. [x] Push (ssh, remoto `ssh`) + relatório `~/workspace/orquestracao-claude/comentarios/75-sasa-2027-01-01.md`.

## Gates (01/01, estado só com Aura, `2bb8475`)

- `ruff check .`: limpo. `scripts/catraca.py`: saída 0 (54 funções acima de 12, mypy 0 — sem subir).
- pytest de vizinhança (arte, `test_arvore*`, bug05, 114a, cota de estáticos, hub, mesa/entrega, peso do front,
  `test_tecnicas*`, heróis/técnicas, catálogo 1d): **292 passaram**.
- `scripts/ux/checar-arvore.mjs` (servidor falso na 8857, banco próprio): "208 marcas, nenhuma repetida; 114 com
  ícone", "114/114 image/webp" nas 3 telas (114 = 115 arquivos menos o caminho de herança). Rodei 3 vezes: 1ª e 2ª
  caíram em pontos diferentes e sem relação com ícone (360 "Acender o caminho" 0 nós; 412 a teia medida com 0 px +
  timeout de clique), com load 16; a 3ª deu **102/102**. A main `07256c0` no mesmo ambiente: 102/102.
- Resultado: **115 ícones** na Árvore (121 com Transmutação); **94 nós** seguem no selo (88 com Transmutação).

## Divergências do brief

- `aura_pulso_acelerado` fica de fora (ressalva do Erick confirmada: anéis e pulseira dourados; e o anel de runas sai da
  família). Pede nova geração da mesa.
