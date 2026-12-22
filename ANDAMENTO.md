# ANDAMENTO — PWA do site (passo 1 do empacotamento Android por TWA)

Conta 3, worktree `rpg-pwa-twa`, branch `caju/pwa-manifesto-twa`, base `main` 6d0bcb9. Fonte da verdade:
`docs/fases/fase-pwa-manifesto-twa.md`.

## Estado: CONCLUÍDO (parte web), sem push e sem PR — a mesa publica

Commits:
- 1c610df documento da fase
- 427737c ícones any e maskable (static/icons/)
- c174c36 manifesto, sw.js, pwa-register.js e rotas de raiz (app/rotas_pwa.py)
- 7f06c91 head do index.html + tests/test_pwa.py + teste do favicon atualizado
- (este) checkpoint final

Provas: 13/13 focados; vizinhança 962/962; ruff ok; catraca ok (54, mypy 0); Chromium 360×640 sem erro de
manifesto nem de instalabilidade, SW controlando `/`, página offline aparecendo.

Divergências nomeadas (detalhe no doc da fase): maskable em 384 (não 360); Pillow no lugar de ImageMagick;
favicon SVG trocado no index.html com o teste antigo atualizado ao requisito novo.

Fica de fora: assetlinks.json (sem fingerprint ainda), Bubblewrap/AAB.
