# Fase — Cartão 359: mesa de grupo e o contrato de conclusão

Branch `caju/cartao359-grupo-conclusao`, de `main` `41086cb7` (depois do #755, 316+352). Sasa, 30/12.

## Pedido

Diagnóstico do Codex (leva 15): mesas de grupo nascem sem `marcosOrdem` e `ultimaRolagem` e com
`marcosConclusaoRequeridos` vazio. Nesse estado a mesa nunca conclui. Caso citado: Recado do duo, grupo `8c3fc329`.
Correção pedida: inicializar as chaves na criação do grupo, migrar os grupos legados e fazer o portão do importador
validar o contrato inteiro.

## O que o código mostra (DIVERGÊNCIA: o diagnóstico não se confirma)

- Os arquivos citados (`grupo_mapa:48-66`, `rotas_grupo:111-125`, `narrador:122-125`) não existem neste repositório.
  A mesa monta o mundo em `app/grupo_rodada.py::_montar_ato` com o **mesmo** `new_saga_world` do solo.
- `marcosConclusaoRequeridos` só alimenta o formato antigo do Farol (`story_progresso._LEGACY_MARKERS`). Toda missão
  do importador e das rotinas o tem `[]`, **também no solo**. A conclusão avalia `mission_markers(world)`, que lê
  `marcosConclusao`. Esse campo estava presente na mesa do Recado, com os 3 marcos.
- `marcosOrdem` nasce no primeiro marco creditado pelo turno (`registrar_ordem`). Quando o motor derruba o chefe sem o
  atalho pago, ele não o escreve (`chefe_creditado_pelo_motor`). O solo faz o mesmo.
- `ultimaRolagem` está em `VITAIS` (`grupo_comum.py:83`). Na mesa ela é de cada herói (bug 21), e o mundo comum não a
  guarda de propósito.
- A própria evidência do 352 (`cartao352-evidencia-producao.md`) fecha a causa do caso. O teste de Percepção da
  rodada 9 **falhou** (9 contra CD 13), por isso o destinatário não foi achado. A ação da Sol na rodada 11 ficou com
  `pronto=0` e a mesa pausou por inatividade. A mesa está `ativo`, pausada, e não quebrada.

## Passos

- [x] 1. Testes de prova (`tests/test_cartao359_grupo_conclusao.py`, commit `74ee0565`). A mesa nasce com o mesmo
  contrato do solo da mesma missão. Uma mesa posta no estado exato do `world_json` de produção (chefe caído,
  destinatário não achado, sem `marcosOrdem`/`ultimaRolagem`, requeridos `[]`) dá baixa no destinatário com o teste
  vencido, decide, termina `encerrado/vitoria`, paga XP e Runas aos dois e fecha o registro. **Passa na main sem
  nenhuma mudança de app.**
- [x] 2. Portão do importador (diretiva do Erick, commit `c44a6095`). `validar_roteiro` (rodado pela autoconferência
  de `scripts/gerar_missao.py` antes de a missão entrar) recusa roteiro sem marcos e roteiro com o marco final fora
  do último lugar. Antes só exigia "exatamente um final". `tests/test_cartao359_contrato_conclusao.py` confere as 417
  missões que abrem mesa (catálogo, rotinas, atos, histórias de grupo): cada uma nasce com o contrato inteiro.
  O teste está amarrado em `TESTES_AMARRADOS`, então a missão gerada que quebrar o contrato não entra. Os 2 casos
  novos do portão reprovam sem a mudança.
- [x] 3. Migração de grupos legados: **não feita, de propósito.** Não há chave faltando que a conclusão leia.
  Preencher `marcosConclusaoRequeridos` com ids novos seria inerte (`marcosConclusao` tem precedência) e enganaria a
  próxima leitura. Criar `marcosOrdem`/`ultimaRolagem` no mundo comum contrariaria o desenho (bug 21).
- [x] 4. Gates. `ruff check .` limpo. `python scripts/catraca.py` dá exit 0, sem item novo; a extração de
  `_contrato_de_conclusao` deixou `validar_roteiro` abaixo de 12. Testes focados fora do tmpfs, em 55 arquivos
  (359, 316/352, 346, grupo*, mesa*, conclusão*, fim*, contrato*, importador, portão e todos os que chamam
  `validar_roteiro`): **1243 passaram**.

## Fail-forward

Não é dado da missão: é do motor, para todo roteiro (`app/desfecho.py`, fim liberado "parado"/contornado, cartão
342). O importador não tem campo para declarar isso, e a validação o cobre pelo contrato acima.
