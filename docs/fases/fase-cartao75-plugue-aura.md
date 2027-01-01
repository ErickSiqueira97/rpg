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
2. [ ] Aura 5 + `bordas.json` (commit próprio).
3. [ ] Transmutação 6 + `bordas.json` (commit separado, segura até a aprovação).
4. [ ] Gates: ruff + catraca + testes focados + checador da árvore.
5. [ ] Push + relatório `~/workspace/orquestracao-claude/comentarios/75-sasa-2027-01-01.md`.
