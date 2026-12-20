# Wendel: ação rápida e Percepção não cumprem marco sozinhas

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/wendel-acoes-rapidas`, base `main` `25bb357`.
Recorte da frente "integridade dos marcos" (Prompt 3 da Fase 2 de 20/12). Só motor: nada em `static/`, nada de
Inspiração, A2, A3, XP ou Vida.

## Defeitos (relato do Wendel)

1. **A ação rápida cumpre o marco sozinha.** O atalho "vá até X" é enviado e o marco fecha, sem a cena ser jogada.
2. **Um teste de Percepção isolado cumpre marco** que pede ação ou descoberta de verdade.

## Hipóteses de caminho de crédito (todas confirmadas pelos testes)

| Caminho | Arquivo e função | Suspeita |
|---|---|---|
| Texto do atalho | `app/mapas.py::_texto_de_ir` | "Sigo para X para examinar Y." repete o objetivo inteiro |
| Teste forçado | `app/desfecho.py::teste_do_marco` | o verbo do objetivo, copiado no atalho, vira teste do marco |
| Pista | `app/desfecho.py::marco_descoberto_pela_pista` | qualquer teste vencido + citação + pista nova fecha |
| Campo `marcos` do narrador | `app/story.py::validate_narrator_patch` e `marco_da_acao` | qualquer teste vencido + citação ou lugar fecha |
| Encerramento do narrador | `app/story.py::validate_narrator_patch` (`objetivoStatus`) | idem, pelo `marco_da_acao` |
| Segredo na pista | `app/story.py::_marco_pela_pista` (`ator_revelado_pela_pista`) | qualquer teste vencido revela o NPC |

Fora de suspeita: chegada (`chegada_pelo_evento`, `viagem.py`). Nesses marcos, chegar **é** o feito.

## Plano de testes

- Atalho ou movimento que só repete o objetivo, com teste vencido e pista: não fecha o marco.
- Percepção isolada vencida: não fecha marco substantivo.
- Ação substantiva + teste vencido + pista: continua fechando (#185, #188).
- Marco de chegada: continua fechando ao chegar.

## Causa confirmada

O motor tratava qualquer teste vencido + citação do objetivo como descoberta. O atalho copia o objetivo, então o
clique bastava. Dois caminhos a mais apareceram na reprodução:

- o crítico de Percepção com alvo liberava a pista de observar (peso 1) e a de investigar (peso 2) e fechava a
  identidade do NPC, e o marco dela, numa olhada só;
- a insistência do narrador no segredo de um NPC contava também em turnos de atalho.

## O que mudou

| Arquivo | Mudança |
|---|---|
| `app/marco_acao.py` (novo) | a regra: `so_movimento`, `motivo_sem_marco`, `avanca` e a nota ao narrador |
| `app/story.py` | campo `marcos`, encerramento, segredo na pista, marco de inimigo e insistência usam a regra |
| `app/desfecho.py` | `marco_descoberto_pela_pista` usa a regra |
| `app/story_progresso.py` | cada teste leva a ação de quem rolou (na mesa, o atalho de um não usa o teste de outro) |
| `app/engine/acao_testes.py` | a rolagem recebe `semMarco` e, nesse caso, não deixa o alvo "já resolvido" (sem beco) |
| `app/engine/npcs.py` | nota ao narrador; a pista extra do crítico de observar não fecha a identidade |
| `tests/test_marco_acao_rapida.py` (novo) | 57 testes |

## Comportamento

- Atalho ou movimento ("Sigo para X para examinar Y."): viaja, pode rolar o teste e render pista; não fecha o marco.
  "Vou até X e examino Y" é ação jogada e fecha.
- Percepção só de olhar ou escutar: rende pista; não fecha. Vasculhar, procurar, abrir ou pegar, mesmo rolando
  Percepção, continua fechando.
- Exceções: marcos em que andar é o feito (chegar, descer, atravessar) ou cuja perícia é Percepção (ver, achar).

## Divergências e limites (para o corpo do PR)

- O atalho continua rolando o teste no mesmo turno, como `tests/test_playtest_saga_1512.py` exige; só o crédito mudou.
- "Vou até Maíra perguntar sobre Y" é lido como movimento: a pergunta credita no turno seguinte.
- A leitura é por padrões de texto em português; um verbo raro depois de "vou até X" pode ser lido como só movimento.
- Fora do recorte: o resto do Prompt 3 (marco "pulado", ordem, marco de decisão).
- `docs/mapa-do-que-falta.md` cita a branch; trocar pelo número do PR ao abrir.

## Passos

1. [x] Documento da fase.
2. [x] Testes de regressão, falhando pelo motivo certo (25 falhas antes da correção; uma era erro do próprio teste).
3. [x] Correção no motor.
4. [x] Verificações.

## Checkpoint final

Commits: `d4f569e` (doc), `cd91a59` (testes), `ab2e2b7` (correção), `9531b6c` (insistência e mapa), mais o deste
checkpoint. Sem push e sem PR: ficam com o Caju.

| Verificação | Resultado |
|---|---|
| Suíte focada (65 arquivos de marcos, desfecho e mundo + testes novos), no código final | 1174 passaram |
| Suíte completa, em 4 partes paralelas, iniciada em `ab2e2b7` | 3471 passaram, 22 pulados, 2 falhas explicadas abaixo |
| `ruff check app` | limpo |
| `python scripts/catraca.py` | exit 0, `docs/catraca.json` intocado |
| `test_peso_do_front.py` e `test_paleta_fixa.py` | 6 passaram; nada mudou em `static/` |

As 2 falhas: `test_carga.py` (limite de tempo, com 4 suítes ao mesmo tempo; sozinho passou) e o teste da insistência,
escrito com a suíte já rodando sobre o código anterior (passou no código final). A suíte completa não foi repetida
depois de `9531b6c`. PostgreSQL e os testes JS não rodaram aqui: ficam para o CI.
