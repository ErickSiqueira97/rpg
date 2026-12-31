# Cartão 75 — plugar os ícones de técnicas prontos que faltam na Árvore

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/cartao75-icones-plugue`, base `main` `f9d24c2`
(#781). Sasa (conta padrão), ordem da mesa (Caju). A mesa abre o PR pela branch.

## Escopo

- Fonte: `~/workspace/your_files/icones-arvore-23-12/tecnicas/<via>/<id>.webp` (1024×1024, família FLUX.2).
- Destino: `static/img/tecnicas/<id>.webp`, pasta plana, **256×256, WebP q80, PIL LANCZOS** (o mesmo tratamento do
  #580), arte como está: a borda de pedra é a borda (#645/#646), sem círculo nem moldura. `bordas.json` regerado por
  `scripts/arte/medir_borda_icones.py`.
- **Fora desta leva:** os 6 de Aura do lote de 30/12 (`aura_brado_racha`, `aura_couraca`, `aura_estalo`,
  `aura_onda_choque`, `aura_onda_sismica`, `aura_pulso_acelerado`) — aguardam a palavra do Erick.

## Plano

1. [ ] Doc da fase (este arquivo).
2. [ ] Reconciliação fonte × jogo (contagens e lista).
3. [ ] Plugar os que faltam (ids conferidos em `app/arvore_nos.json`) + `bordas.json`.
4. [ ] Gates: `tests/test_arvore_icones.py` e vizinhos, `node --test tests/js/*.test.mjs`, checador de cobertura se houver.
5. [ ] Push (`ssh`) + relatório `~/workspace/orquestracao-claude/sasa-icones-resultado.md`.
