# Cartão 290c — os objetivos da Caçada travados em 0/1 (sintoma 3 do reteste do Bambu)

Branch `conta3/290c-objetivos` (base `ssh/main` af51209f). Checkpoint vivo da frente.

## O defeito

Reteste jogado do Bambu (solo, "Caçada nas ruínas de Cinzário", depois do #667): "Seguir o rastro" e "Decidir o
destino do covil" ficaram 0/1 mesmo depois de seguir o rastro, matar, selar e relatar.

## Causa provada (pela API, narrador que não manda `marcos`, como o do reteste)

1. `app/desfecho.py::pericia_do_marco`: o marco `rastroAchado` ("Rastro da criatura encontrado") pede **Percepção**
   pelo particípio "encontrado"; os verbos de Percepção (`_VERBOS_DA_PERICIA`) não têm "sigo". A tela mostra
   "Seguir o rastro", o jogador escreve "Sigo o rastro da criatura." e `teste_do_marco` não roda teste nenhum.
   Percepção também é "olhar isolado" (`app/marco_acao.py`): nem vencida ela cumpre o marco.
2. `app/story.py` (`validate_narrator_patch`): o marco narrativo só é creditado se o narrador mandar `marcos`
   (ou por pista nova, chegada, insistência). O teste que o motor venceu com a ação do marco não bastava.
   Com o rastro em Sobrevivência, "Sigo o rastro" ganha o teste (20 vs CD 13, sucesso) e o marco seguia 0/1.

"Decidir o destino do covil": no mesmo jogo (com as duas correções), "Selo a entrada do covil com pedras." no Covil
credita a decisão. Na main o jogador nem chega lá com o marco 1 travado (o desfecho espera os outros marcos).

## Correção

- `app/rotina.py::_montar_cacada`: `marcos_extras` declara Sobrevivência no marco do rastro.
- `app/story.py::_marco_pelo_teste`: no marco cujo feito é andar/seguir (`marco_acao._marco_de_andar`: chegada,
  Sobrevivência, Atletismo ou objetivo que começa com verbo de ir, como "Seguir o rastro"), teste vencido neste turno +
  ação que cita o marco + `avanca` (a regra que já recusa só andar e Percepção isolada) → o motor credita, sem
  esperar o `marcos` do narrador. Marco de descobrir continua pedindo pista nova (`_marco_pela_pista`): a 1ª versão,
  sem o `_marco_de_andar`, quebrava `test_objetivo_pela_pista::test_pista_ja_conhecida_nao_conta_de_novo` (pergunta
  repetida fechava o objetivo sem resposta na cena) — corrigida a causa, o teste ficou como estava.

## Passos

- [x] Passo 0 — diagnóstico e este documento.
- [x] Passo 1 — `tests/test_cartao290c_cacada_objetivos.py`: 2 testes, os dois falham na main; com só a 1ª
  correção, o do jogo pela API continua falhando (as duas são necessárias).
- [x] Passo 2 — correções acima; 2/2.
- [x] Passo 3 — gates: `ruff check` ok; `python scripts/catraca.py` exit 0 (3 itens melhoraram, sem `--gravar`).
  Vizinhança fora do tmpfs, 126 arquivos com marcos/desfecho/rotina (sem a jornada da Guilda), `-n 3`: **3604
  passaram**, 85 pulados, 1 falha de ambiente (`test_orcamento_valvula1` com `sqlite3 disk I/O error`; sozinho, 11/11).
- [x] Passo 4 — branch `conta3/290c-objetivos` no remoto (push SSH); PR em draft pela op `pr-merge-conta3-290c-objetivos` da fila de publicação (corpo em `~/workspace/orquestracao-claude/`), merge depois do CI 16/16. Resultado das três frentes em `conta3-290c-resultado.md`.
