# Torre Infinita — PR 03: o combate solo (`app/torre_motor.py`)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr03-combate-solo`, base: o commit
de merge que a mesa preparou (PR 02 `71e1d51` + PR 01 mergeado por cima, `49568cc`). Passo 3 do checklist do
Astra (Missão 9), complexidade média. Sem interface e sem rota pública (entrada na Torre é o PR 11).

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`), lote piloto (`lote-piloto-torre-infinita.md`) e checklist do
  Astra (`checklist-implantacao-astra-missao9.md`), em `~/workspace/goals/torre-infinita-.../files/`.
- RESUMOs dos PRs 01 (catálogo, `piloto-1`) e 02 (persistência, `combate_json` reservado para este PR).
- Riscos que valem aqui: R01 (recuperação entre andares: aqui, nenhuma), R06 (recuo no meio da luta), R10 (ranking
  contando ação errada: contador próprio de turnos), R13 (farm das missões originais), R14 (catálogo/bestiário
  mudando numa subida ativa).

## Plano

1. `app/torre_motor.py`, chamado por serviço/testes (sem rota):
   - `abrir_andar(store, subida_id, now)`: monta o guardião do andar com a mesma receita de
     `story.initial_world` (`final_enemy` + `ficha_do_chefe(final_enemy_stats)` + `afinidades`) a partir do
     roteiro que o catálogo cita, e **congela** a ficha inteira em `combate_json` (com versão/impressão da escada).
     Etapa vai para `combate`.
   - `agir(store, subida_id, personagem_id, acao, now)`: uma ação do herói pelo motor das missões
     (`app/engine/resolve.resolve_action`, que chama `acao_inimigos`, `chefe`, `combate_vivo`), num mundo da
     Torre sem `roteiroId` (nenhuma missão por trás). O mundo da luta e a ficha da luta ficam no `combate_json`
     (retomada). PV/PE do herói vão para o participante a cada ação.
   - Vitória (guardião a 0 PV ou superado na luta): trilha `vitoria`, `andar_atual + 1`, `andar_maximo`,
     `turnos` acumulados, etapa `intervalo`, PV/PE como terminaram (nada de recuperar).
   - Derrota (herói a 0 PV): trilha `derrota`, luta do andar encerrada, `queda_pendente` no `combate_json`,
     etapa segue `combate` (nada de intervalo: sem descanso/recuo depois de cair). Perda nenhuma aplicada: o gancho
     `queda_pendente()` fica para o PR 06.
2. Ficha real, sem nivelamento: atributos, ficha (técnicas, classe, nível) do herói como estão no Store; PV/PE os
   do participante da subida.
3. Testes em `tests/test_torre_motor.py`.

## Andamento

- [x] Leitura: CLAUDE.local, RESUMOs 01/02, desenho, lote, checklist; motor das missões (`resolve`,
  `acao_inimigos`, `chefe`, `combate_vivo`), duelo (`duel.py`), Prova da Guilda (precedente de luta fora de missão).
- [x] Experimento: guardião do andar 1 montado à moda de `initial_world` e luta crua no `resolve_action` (funciona
  sem tocar no motor).
- [ ] `app/torre_motor.py`.
- [ ] `tests/test_torre_motor.py`.
- [ ] Vizinhança, `ruff`, `scripts/catraca.py`.
- [ ] RESUMO.md.

## Decisões de desenho (e por quê)

- **Motor das missões, não o duelo.** O brief e o Astra apontam `resolve.py`/`acao_inimigos.py`/`chefe.py`; o
  lote falava do `duel.py` (luta automática). O caminho das missões é o que tem poções, técnicas escolhidas, a
  inspiração e as reações, que os PRs 04/06 precisam; o turno a turno é do herói. Custo de narrador continua 0: o
  motor não chama LLM.
- **Nenhuma mudança no motor compartilhado.** A Torre só monta o mundo e lê o resultado.
