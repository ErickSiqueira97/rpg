# RESUMO — flake de marcos: segredo global do rng vazando entre testes (cartão 121)

Branch `caju/flake-marcos`, base `main` `16c02097`. Sem push e sem PR (a mesa publica). Documento da fase:
`docs/fases/fase-flake-marcos.md`.

## O que mudou

Só `tests/conftest.py`: nova fixture autouse `_rng_sem_segredo`. Ela zera o segredo de `app.engine.rng` antes de
cada teste (`definir_segredo("")`) e devolve no fim o valor que havia antes. Nenhum teste e nenhum código do jogo
foi tocado, e nenhuma asserção foi afrouxada.

## Diagnóstico: confirmado, com um ajuste

- **Nome do teste (divergência para o corpo do PR):** `TestMarcosClasse::test_marco_de_nivel_5_altera_a_acao[grimorista]`
  não existe no repositório nem no histórico (`git log -S`). O teste correspondente (grimorista, nível 4 contra 5,
  dano no Guarda) é `tests/test_marcos_classe.py::test_motor_aplica_dano_de_tecnica_do_marco`.
- **Mecanismo:** confirmado. `_SEGREDO` é global do processo, e `create_app()` o liga. Com segredo, as sementes passam
  por HMAC e os dados mudam. Com um segredo que dá rolagem ruim, a técnica não causa dano e
  `assert sem - com == 2` cai (`assert (90 - 90) == 2`).
- **Quem vaza (achado novo):** o principal culpado é determinístico, não aleatório.
  `tests/test_seguranca_conta.py::test_servidor_le_o_ip_real_atras_do_proxy` põe `RPG_SEMENTE_SEGREDO=teste` e importa
  `app.main`, que cria o app na importação. Com o segredo `"teste"`, o teste de marcos **falha sempre**. Então a
  falha depende só de os dois testes caírem no mesmo worker do xdist, o que explica passar numa run e falhar noutra
  no mesmo commit. `tests/test_comparar_narradores.py` também vaza (segredo aleatório; ~4,5% de falha, 9 em 200 numa
  simulação).

## Provas

| Prova | Comando | Resultado |
|---|---|---|
| Reprodução, sem a fixture | `pytest -n0 -p no:randomly tests/test_seguranca_conta.py::test_servidor_le_o_ip_real_atras_do_proxy tests/test_marcos_classe.py::test_motor_aplica_dano_de_tecnica_do_marco` | 1 failed, 1 passed (`assert (90 - 90) == 2`) |
| Mesmo par, com a fixture | idem | 2 passed |
| 1. Arquivo inteiro, xdist, 3× | `pytest -n auto tests/test_marcos_classe.py` | 4 passed ×3 |
| 2. Vizinhança, xdist, 3× | `pytest -n auto` com `test_seguranca_conta`, `test_comparar_narradores`, `test_semente_segredo`, `test_marcos_classe`, `test_marcos_classe_altos`, `test_engine` | 55 passed ×3 |
| 2b. Vizinhança, worker único, ordem fixa | idem com `-n 1 -p no:randomly` | 55 passed |
| 3. Ruff | `ruff check tests/conftest.py` | All checks passed |
| Suíte inteira | `pytest -n auto tests` (4 núcleos) | 6628 passed, 42 skipped, 1 failed: `test_carga.py::test_cem_jogadores_simultaneos` (p95 45,6 s > 30 s com a máquina saturada; sozinho, 1 passed em 32 s; sem relação com o rng) |

Ambiente: `venv-verif`, `TMPDIR=~/workspace/orquestracao-claude/tmp-testes`.

## Commits

- `ba8fbfdb` conftest: todo teste começa sem o segredo global do rng
- `546924f9` / `928ebc0f` doc da fase (checkpoint)
- este RESUMO
