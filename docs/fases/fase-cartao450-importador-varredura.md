# Fase: cartão 450, partes 2 e 3 — o verificador aprende a classe e a varredura zera

Branch `caju/cartao450-importador-varredura` (Conta 3), base `fa4aac52`. A parte 1 (mecanismo) é o PR #885
(`docs/fases/fase-cartao450-fechamento-grupo.md`). Sem PR aberto por esta frente: quem abre é a mesa.

## A classe do defeito

A rodada da mesa reconcilia os marcos sobre o mundo comum, que não tem `local` (o lugar é de cada herói). Um passo
que o juiz do turno fecha **pelo lugar do herói** (um marco narrativo com ponto `obj-<marco>` no mapa) fecha no solo e
fica 0/1 na mesa, se alguma leitura do juiz olhar só `world["local"]`. Dois caminhos fecham pelo lugar:

1. a chegada: o crédito `local_alcancado` (`passo_da_cena.credita_chegada`);
2. o marco do lugar: o teste vencido que não cita o marco vale para o do lugar onde o herói está
   (`desfecho.marco_da_acao`). Esse caminho serve a campanha, os contratos, as rotinas de caça e os atos de saga.

O #885 corrigiu os dois, mas o verificador (`caminho_de_avanco.chegada_na_mesa`) só jogava o caminho 1, e só nos
marcos do molde do importador.

## Checkpoint

- [x] Sonda diferencial (solo × mesa, herói no ponto do marco, chegada e teste vencido) no catálogo inteiro
  (`scripts/checar_catalogo_375.catalogo`, 416 roteiros que abrem em mesa): **0** com o mecanismo atual; **203**
  passos com a leitura antiga (só `local`). O `chegada_na_mesa` do #885 via 3 deles.
- [x] `chegada_na_mesa` vira a checagem da classe: todo marco narrativo com ponto no mapa que o solo cumpre ali
  (chegada ou teste vencido no lugar) a mesa cumpre com o herói no ponto; o `local_alcancado` do molde fecha sempre.
  Segue dentro de `caminho_de_avanco.conferir`, que o importador (`scripts/gerar_missao.py`, autoconferência) e o
  verificador do catálogo (`scripts/checar_catalogo_375.py`) já rodam: nenhum caminho novo.
- [x] Testes (`tests/test_cartao450_fechamento_grupo.py`): com a leitura antiga, a checagem pega o marco do lugar num
  contrato, num ato de saga, numa noite de grupo e numa rotina de caça (falham com o verificador do #885); a Caverna e
  esses quatro passam com o mecanismo atual.
- [x] Varredura com a checagem nova: 0 defeitos em 416 roteiros (17 s); com a leitura antiga, 203 em 199 roteiros.
  Nenhuma correção de dado: a classe já estava zerada pelo mecanismo do #885. `checar_catalogo_375 --check` passa
  sem mudar o relatório versionado.
- [x] Gates: ruff limpo; catraca exit 0 (1 ganho, não gravado); 13 arquivos da vizinhança (345, 358, 359, 365, 375,
  395, 398, 406, 450, gerar_missao, portao_missao, mapas, missoes_geradas): 241 passaram.
- [x] Push e relatórios em `comentarios/` (450 e 409)

## Divergências do brief

- O brief pedia corrigir pelo importador cada missão na classe. Não havia nenhuma: com o mecanismo do #885 a
  varredura já dá zero. A parte 3 ficou como medição (203 → 0) e como trava para a regressão.
- A classe não é um campo de dado que a entrada YAML possa recusar sozinha: todo marco com ponto no mapa fecha pelo
  lugar. O que falha é o juiz ler só `world["local"]`. Por isso a checagem joga o turno (solo × mesa) dentro de
  `conferir`, como as outras do cartão 395, e não entrou como regra P do `scripts/gerador/portao.py`.
