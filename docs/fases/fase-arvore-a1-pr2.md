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
4. [x] Testes `tests/test_arvore_pr2.py` (Settings, flag desligada idêntica, Wendel-like/Tizatto-like com flag
   ligada, Ranking de Poder igual, ficha sem Árvore cai no legado).
5. [x] Verificação local: testes focados + vizinhança, `ruff check app`, `python scripts/catraca.py`.
6. [x] Checkpoint final (arquivos, desenho, placar, o que fica pro PR3, divergências).

## Arquivos tocados

- `app/config.py` — campo `feature_arvore: bool = False` no `Settings` (ao lado de `feature_oficina`) e
  `feature_arvore=_bool(get("FEATURE_ARVORE"))` no `load_settings`.
- `app/techniques.py` — `aprendidas(sheet, settings=None)` vira o roteador da flag; o corpo de antes, sem mudar uma
  linha, passa a se chamar `aprendidas_legado(sheet)`.
- `app/arvore.py` — `utilizaveis()` (caminho sem Árvore), `_candidatas()` e `migrar()` (o "antes") chamam
  `aprendidas_legado()` em vez de `aprendidas()`. `arvore_ligada` não mudou.
- `tests/test_arvore_pr2.py` (novo) e este documento.

## Desenho da ligação flag → `aprendidas()`

```
aprendidas(sheet, settings=None)
  ├─ arvore_ligada(settings)?  não → aprendidas_legado(sheet)        # o jogo de hoje, byte a byte
  └─ sim → arvore.utilizaveis(sheet)
             ├─ ficha sem bloco "arvore" → aprendidas_legado(sheet)  # o MESMO caminho legado
             └─ com Árvore → nós acesos (heranca|ponto) não suspensos + concedidas
```

- **Um caminho legado só:** `aprendidas_legado()`. A Árvore nunca chama `aprendidas()`, então não há recursão; os
  imports seguem locais nos dois módulos (padrão da casa), sem ciclo no carregamento.
- **A migração lê o legado de propósito:** a herança é o `aprendidas()` de antes da Árvore. Com a flag ligada o
  resultado da migração é idêntico (teste `test_migracao_le_o_legado_mesmo_com_a_flag_ligada`).
- **Como a flag chega aos 18 chamadores:** nenhum deles recebe `Settings` hoje (`techniques`, `guilda`,
  `engine/duel`, `admin_herois` são funções puras sobre a ficha; o `Settings` só existe em `create_app` /
  `app.state.settings`). O caminho que o projeto já tinha para esta flag nesses módulos é o do PR1:
  `arvore_ligada(None)` lê `FEATURE_ARVORE`, a mesma variável que o `load_settings` lê. Então `settings` entrou como
  parâmetro **opcional** (quem tiver o `Settings` pode passar; `arvore_ligada` o honra acima da variável) e **nenhum
  chamador mudou**. Nenhum global novo.
- **Ranking de Poder** (`guilda._pontos_ficha` → `aprendidas()`): com a ficha migrada, o conjunto com a flag ligada é
  o mesmo da desligada, então o Poder não muda (teste nos dois casos-modelo e em duas fichas abaixo do teto de 5
  técnicas do Poder, onde a contagem pesa de verdade — Wendel/Tizatto batem no teto).

## Placar (21/12, base `9c70f4f`)

- `tests/test_arvore_pr2.py`: **48/48** verdes; com `tests/test_arvore.py` (PR1, sem mudança): **84/84**.
- Vizinhança (75 arquivos: técnicas, magias SRD, deck, hub, guilda/rank/rankings, poderes/fontes, duelo/liga,
  balanceamento, admin de heróis, saga de mestres, design, termos proibidos, segurança, saúde e todo teste que monta
  `Settings`/`load_settings`): **854/854** verdes (`pytest -n auto`, 8 min).
- `ruff check app tests/test_arvore_pr2.py` (0.16.9): limpo. `python scripts/catraca.py`: código 0 (54 funções acima
  de 12, nenhuma nova; mypy no motor: 0 erros).
- `TMPDIR=~/workspace/orquestracao-claude/tmp-testes`, venv `~/workspace/orquestracao-claude/venv-verif` (a catraca
  precisa do `ruff` do venv no `PATH`).

## O que fica pro PR3

- Ação de aprender pela Árvore (ponto → caminho → atributo permanente → camada → Mestre/dip), gravando
  `origem: ponto` e `gastos`.
- Taxa de Mestre por camada (0/0/75/150/350/750) na rota de instrutor existente.
- Materializar `arvore.pergaminhosGuardados` (excedente da trilha da Via sem item de pergaminho).
- Ainda do lote, fora do PR3: motor sem deck (Loadout nenhum), tela da Árvore, creditar as Runas do relatório,
  rodar a migração (PR6) e as decisões abertas do PR1 (leitura 5, caminho utilizável?; leitura 11, id desconhecido).

## Divergências (nomear no corpo do PR)

- **`Settings` criado à mão não chega aos chamadores.** Como nenhum dos 18 chamadores recebe `Settings`, quem liga a
  Árvore em produção é a variável `FEATURE_ARVORE` (que o `load_settings` também lê, então o `Settings` do app e os
  módulos concordam). Um `create_app(Settings(feature_arvore=True))` em teste, sem a variável, liga o campo mas **não**
  muda `aprendidas()`. Passar o `Settings` por todos os chamadores (e pelos chamadores deles: motor, narrador, rotas)
  seria um PR grande, fora do "cirúrgico"; o parâmetro opcional deixa o PR que ligar as rotas passar `settings` onde
  ele já existe.
- **Nome novo `aprendidas_legado`** (público, sem `_`): é importado por `app/arvore.py`. Os 18 chamadores seguem em
  `aprendidas()`.
- Nada mais: nenhuma rota, tela, `static/`, default de flag ou valor do Poder mudou. `docs/mapa-do-que-falta.md` não
  tem item da Árvore: nada a marcar.
