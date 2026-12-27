# Cartão 294: a progressão não trava em teste repetido

Defeito provado jogando (27/12, "Os coelhos-de-tinta do Horto Borrado"). No objetivo do cano rachado, o jogador
falhou três testes seguidos: Intuição 11 vs CD 12, Atletismo 7 vs CD 17 e Atletismo 11 vs CD 13. As falhas
tiraram PV (27 → 25 → 22) e a cena repetiu a mesma falta. Nenhuma rota alternativa apareceu. Só destravou quando
o jogador falou com a NPC. Falhar não pode virar beco sem saída nem dreno de PV.

Branch `caju/progressao-294`, base `origin/main` d3ff9418. Ordem do Caju (brief da Conta 3), modo `/ponytail`.

## Plano

1. Achar no motor o que acontece na falha repetida do mesmo objetivo.
2. Correção mínima, sem sistema novo: falhar de novo no mesmo ponto não cobra PV toda vez, e o servidor abre a saída
   (a pista ou a NPC pendente, outra perícia).
3. Testes focados, vistos falhando antes. Depois a vizinhança, `ruff check` e `python scripts/catraca.py`.

## Causa

O motor já tinha duas válvulas contra o teste repetido em `app/engine/acao_testes.py`, mas as duas contam por
**obstáculo**, com a chave `alvo|grupo da perícia` em `world["desafios"]`:

- o mesmo teste no mesmo alvo, sem nada novo, repete o resultado anterior sem rolar (`_challenge_repeat`);
- duas falhas no mesmo obstáculo fazem a terceira passar com custo, sem PV (`_challenge_pass_with_cost`).

No relato, o árbitro mudou o alvo e a perícia a cada tentativa: Intuição no cano, depois Atletismo no muro e Atletismo na
tampa. As CDs 17 e 13 mostram isso, porque no mesmo obstáculo a CD ficaria fixa. Cada tentativa virou um obstáculo novo,
com zero falhas. Nenhuma válvula disparou, e cada falha arriscada passou pelo dano de `_finish` (`acao_vida.py`). O rumo
do ponto pendente (`pontos.texto_do_rumo`) só aparece com o botão Rumo, depois de 3 turnos sem progresso. Uma pista nova
zera essa conta, e o narrador registra uma pista a cada falha. A saída nunca chegou sozinha.

Reprodução no teste novo, no mundo real do Horto e com um herói fraco: a vida cai 8 → 6 → 2 em três falhas seguidas.

## Correção (mínima, sem sistema novo)

`app/engine/falha_repetida.py` conta as falhas por **ponto**: mesma cena (`local`) e nenhum marco novo em
`progressoConclusao`. Uma pista nova não zera a conta, pelo motivo acima. Um sucesso zera. Só entram testes de perícia
ou atributo fora da luta, com rolagem de verdade. Em `_check`, o fecho passa por `_fechar_teste`:

1. **PV uma vez por ponto.** A primeira falha arriscada no ponto cobra normalmente. As seguintes, no mesmo ponto, não
   cobram, e a linha diz "A falha se repete no mesmo ponto: desta vez, sem perder PV." As condições do risco continuam.
2. **Saída a partir da segunda falha seguida.** O servidor acrescenta a linha `Rumo: …`, a mesma dica do ponto pendente
   que o botão Rumo daria (a pista ou a pessoa que a narração já apresentou), e preenche `opcoesRepeticao`, os botões
   "Pedir ajuda a …", "Seguir a última pista" e "Tentar de outro jeito". Na mesa (`heroiChave`), só a linha.

Mudar de cena ou fechar um marco abre outro ponto, e aí a falha volta a cobrar. As válvulas por obstáculo continuam
iguais.

## Checkpoint

- [x] Documento da fase (este arquivo) e PR em draft. Push feito, e o PR está na fila do vigia (`push-pr-294-progressao`).
- [x] Causa registrada aqui.
- [x] Testes novos falhando antes (`tests/test_cartao294_falha_repetida.py`: 3 de 4, com 6 → 2 PV).
- [x] Correção (commit "só a primeira falha arriscada cobra PV").
- [x] `ruff check` limpo. `scripts/catraca.py` sem piora: a primeira versão subia `_check` de 26 para 28, e o fecho foi
  para `_fechar_teste`.
- [x] Vizinhança: os 137 arquivos que tocam `resolve_action`, o turno e as opções passaram inteiros (3744 testes,
  14 min), sem a jornada da Guilda. JS `node --test tests/js/*.test.mjs`: 491 de 491.
- [x] Linha no `docs/mapa-do-que-falta.md`. Trocar pelo número do PR quando o vigia abrir.
- [ ] CI 16/16 no PR (ele roda quando o PR abre). Revisão e merge ficam com o Caju e o vigia.

## Divergências

- **A saída é o rumo do ponto, não um teste novo.** O brief listava três opções: outra perícia, outro custo ou a
  pista/NPC como saída. Fiquei com a terceira, que já existia (`texto_do_rumo` e `opcoes_de_repeticao`), mais o PV
  cobrado uma vez por ponto. Nenhum teste é forçado a passar: o servidor continua juiz da próxima tentativa.
- **Pista nova não conta como progresso nesta conta.** Isso é diferente de `turnosSemProgresso`, de propósito (ver a
  causa).
