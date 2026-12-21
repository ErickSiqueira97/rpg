# Árvore de Habilidades — Lote A1, PR2: flag no Settings + `aprendidas()` derivando da Árvore

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-a1-pr2-flag-aprendidas`, base `main`
`9c70f4f` (PR1 #352 mergeado, squash `c9cf53af`). Conta 3. Brief:
`~/workspace/proactivity/arvore-habilidades-17-12/brief-lote-a1.md`; PR anterior: `docs/fases/fase-arvore-a1-pr1.md`.

Escopo (só isto): campo `feature_arvore` no `Settings` e `aprendidas()` passando a derivar da Árvore com a flag
ligada. Nenhuma rota, tela ou `static/`. A flag continua desligada em todo default: com ela desligada o jogo é o de
hoje, byte a byte.

## Plano

1. [x] Doc da fase (este arquivo).
2. [x] `app/config.py`: `feature_arvore: bool = False` + `FEATURE_ARVORE` no `load_settings`.
3. [x] `app/techniques.py`: corpo atual de `aprendidas()` vira `aprendidas_legado()` (único caminho legado);
   `aprendidas(sheet, settings=None)` delega a `arvore.utilizaveis` com a flag ligada. `app/arvore.py`:
   `utilizaveis()` e a migração chamam `aprendidas_legado()` (sem recursão).
4. [ ] Testes `tests/test_arvore_pr2.py` (Settings, flag desligada idêntica, Wendel-like/Tizatto-like com flag
   ligada, Ranking de Poder igual, ficha sem Árvore cai no legado).
5. [ ] Verificação local: testes focados + vizinhança, `ruff check app`, `python scripts/catraca.py`.
6. [ ] Checkpoint final (arquivos, desenho, placar, o que fica pro PR3, divergências).

## Desenho da ligação flag → `aprendidas()`

(preenchido ao concluir o passo 3)

## Placar

(preenchido ao concluir o passo 5)

## O que fica pro PR3

- Ação de aprender pela Árvore (ponto → caminho → atributo permanente → camada → Mestre/dip).
- Taxa de Mestre por camada (0/0/75/150/350/750).
- Materializar `arvore.pergaminhosGuardados`.

## Divergências

(preenchido ao fechar)
