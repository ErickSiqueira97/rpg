# Flake de marcos: segredo global do rng vazando entre testes (cartão 121)

Documento vivo da frente. Branch `caju/flake-marcos`, base `main` `16c02097`. Escopo: só `tests/`.
Sem push e sem PR (a mesa publica).

## Diagnóstico (Duet, 23/12) e confirmação

- `app/engine/rng.py` guarda `_SEGREDO` em variável global do módulo; `definir_segredo()` é chamado por
  `create_app()`. Com segredo, toda semente passa por HMAC e os dados rolados mudam.
- **Divergência de nome:** o cartão cita `TestMarcosClasse::test_marco_de_nivel_5_altera_a_acao[grimorista]`, que
  não existe (nem no histórico, `git log -S`). O teste que corresponde (grimorista, nível 4 contra 5, dano no Guarda)
  é `tests/test_marcos_classe.py::test_motor_aplica_dano_de_tecnica_do_marco`.
- Quem deixa o segredo ligado no processo:
  - `tests/test_seguranca_conta.py::test_servidor_le_o_ip_real_atras_do_proxy`: põe `RPG_SEMENTE_SEGREDO=teste` e
    importa `app.main`, que roda `create_app()` na importação. **Com o segredo `"teste"` o teste de marcos falha
    sempre** (`assert (90 - 90) == 2`). É o vazamento determinístico: depende só de os dois caírem no mesmo worker,
    o que explica passar numa run e falhar noutra no mesmo commit.
  - `tests/test_comparar_narradores.py` (`create_app` com segredo aleatório de `secrets.token_urlsafe`): com segredo
    aleatório o teste falha em ~4,5% das vezes (9 de 200 numa simulação).
  - `tests/test_semente_segredo.py` já limpava depois de si (fixture própria) e continua igual.

## Passos

- [x] Reproduzir: sem a fixture, `pytest -n0 -p no:randomly test_seguranca_conta.py::test_servidor_le_o_ip_real_atras_do_proxy
      test_marcos_classe.py::test_motor_aplica_dano_de_tecnica_do_marco` → 1 failed (`assert (90 - 90) == 2`).
- [x] Fixture autouse `_rng_sem_segredo` em `tests/conftest.py`: zera o segredo antes de cada teste e devolve o
      valor anterior no fim. Nenhum teste e nenhum código do jogo foi tocado. Commit `ba8fbfdb`.
- [x] Mesmo par com a fixture → 2 passed.
- [x] Prova 1: `tests/test_marcos_classe.py` com `-n auto`, 3 vezes: 4 passed, 4 passed, 4 passed.
- [x] Prova 2: vizinhança (`test_seguranca_conta`, `test_comparar_narradores`, `test_semente_segredo`,
      `test_marcos_classe`, `test_marcos_classe_altos`, `test_engine`) com `-n auto`, 3 vezes: 55 passed nas três.
- [x] Vizinhança em worker único e ordem fixa (`-n 1 -p no:randomly`): 55 passed.
- [x] Prova 3: `ruff check tests/conftest.py` limpo.
- [x] Suíte inteira com `-n auto` (4 núcleos): 6628 passed, 42 skipped, 1 failed. A falha é
      `test_carga.py::test_cem_jogadores_simultaneos` (p95 45,6 s > 30 s, teste de tempo com a máquina saturada);
      sozinho passa (1 passed, 32 s). Sem relação com o rng: nenhum teste dependia do segredo vazado.
- [x] RESUMO.md.
