# Fase: re-ranqueamento do conteúdo (rank × trava separados)

Origem: auditoria de 20/12 dos 76 conteúdos jogáveis e decisão do Erick (20/12, 14:45): o rank da saga e a trava de
entrada são duas coisas. Branch `caju/re-ranqueamento`, base `e4c343d`. O push e o PR são do Caju.

## As 10 mudanças

| Conteúdo | Arquivo | Trava (`rank_minimo`, não muda) | Rank antes | Rank novo |
|---|---|---|---|---|
| A Cicatriz do Multiverso (`cicatriz-do-multiverso`) | `app/sagas.py` | livre (`None`) | E | C |
| A Colmeia de Bronze (`colmeia-de-bronze`) | `app/saga_colmeia.py` | E | E | C |
| A Cidade Sem Retrato (`cidade-sem-retrato`) | `app/saga_retrato.py` | E | E | C |
| As Fendas do Chamado (`fendas-do-chamado`) | `app/saga_fendas.py` | D | D | C |
| O Cerco de Urdume (`cerco-de-urdume`) | `app/saga_urdume.py` | C | C | B |
| Os Herdeiros do Inverno Parado (`herdeiros-do-inverno-parado`) | `app/saga_herdeiros.py` | C | C | B |
| A Coroa de Ferrugem (`coroa-de-ferrugem`) | `app/saga_ferrugem.py` | B | B | A |
| Os Quatro Mestres Antes do Ocaso (`quatro-mestres-antes-do-ocaso`) | `app/saga_mestres.py` | B | B | A |
| As Seis Eras de Véspera (`seis-eras-de-vespera`) | `app/saga_eras.py` | A | A | S |
| A Cripta de Khorval (`cripta-de-khorval`, missão solo) | `app/missoes_pacote.py` | D | E | D |

Não mudam: contratos, campanhas de grupo, Prova da Guilda, as outras 7 sagas, `app/progressao.py`, `static/`, o nível e o
rank de cada ato.

## Plano

- [x] Documento da fase (`bcee779`)
- [x] Campo `Saga.rank`, ajudante `guilda.rank_da_saga`, cartão da saga e catálogo único (`173b3d4`)
- [x] Campo `MissionScript.rank`, precedência em `guilda.rank_de_roteiro`, Cripta em D (`989bb47`)
- [x] `tests/test_re_ranqueamento.py` (`ae2dc1d`)
- [x] Suítes vizinhas, ruff e catraca
- [ ] Suíte Python inteira

## O que foi feito

- `Saga.rank` (opcional): exibição e escala. `Saga.rank_minimo` segue sendo a trava do Ato 1, com o valor de antes.
- `guilda.rank_da_saga(saga)`: o rank declarado ou, sem ele, o do Ato 1 (E se não há roteiro). Fica em `app/guilda.py`, ao
  lado de `rank_de_roteiro`, e não importa nada, então não cria import circular.
- `MissionScript.rank` (opcional), só na Cripta. Em `rank_de_roteiro`, a regra do contrato vem primeiro, como antes;
  depois o rank declarado; depois o nível.

### Superfícies que mudaram

| Onde | Mudança |
|---|---|
| `app/rotas_sagas.py`, `_com_rank_da_saga` | o `rank` do cartão da saga vem de `rank_da_saga`; `rankMinimo` e os atos não mudam |
| `app/aventuras.py`, `itens` | o item da saga ganhou `rank` |
| `app/guilda.py`, `feitos_antigos` | missão concluída antes da Guilda usa `rank_de_roteiro`, não o nível: sem isso a Cripta contaria como feito E por esse caminho. Conferido: é o único roteiro, entre catálogo e rotinas, em que os dois dão letras diferentes |

Seguem `rank_de_roteiro` e mudaram sozinhos para a Cripta: cartão da missão, prêmio e teto de faixa (solo e mesa, que paga
por `turno_etapas.pagar_conclusao`), feitos e o limiar das pistas de caça (a Cripta não declara nenhuma).

### Superfícies que leem o `rank_minimo` da saga e ficaram como estão

- **`app/ganchos.py`, cartão "O que vem depois".** A tela usa esse `rank` como trava: `static/app.js`, `linhaDoProximo`,
  escreve "abre no rank X". Com o rank novo, a Cicatriz, que é livre, apareceria como "abre no rank C". Para mostrar o rank
  novo ali, o servidor teria de mandar rank e `rankMinimo`, e a tela ler o segundo como trava. `static/` está fora desta
  frente. Até lá, esse cartão mostra a letra da trava (Colmeia: "Rank E").
- **`app/bestiario.py`, criaturas das sagas.** É o rank da criatura e decide o que está ao alcance da conta (`etapa`):
  subir a letra esconderia rastros que o jogador já vê.
- **`scripts/gerar_missao.py`, `docs/referencias/mapeamento.json` e os testes deles.** Contagem e ordem de conteúdo pelo
  `rank_minimo`, fora do servidor do jogo. A distribuição por rank do mapeamento continua contando pela trava.
- **Travas:** `guilda.rank_minimo_de_roteiro`, `guilda.acesso`, `app/mesa_missoes.py` e a checagem de `rotas_sagas.py`.

## Testes

- Novo: `tests/test_re_ranqueamento.py`, 49 casos: rank novo no cartão e no catálogo, trava de cada saga, herói no rank da
  trava entra, nível e rank dos 54 atos, as 7 sagas sem mudança e a Cripta (D, 480 XP, 80 Runas, teto no nível 4).
- Existente atualizado, um só: `tests/test_guilda_quadro.py::test_api_quadro_de_missoes_e_sagas_com_rank`. Fixava o rank
  exibido da Colmeia em E; agora C. `rankMinimo` E, `liberada` e os atos na mesma asserção não mudaram.
- Vizinhança (saga, guilda, progressão, aventuras, paleta e peso do front): 253 passaram e 1 falhou, a asserção acima.
- `ruff check app` limpo. `python scripts/catraca.py` com exit 0; avisa 1 item melhor que a base e `docs/catraca.json` não
  foi tocado.

## Desvios do plano

- `feitos_antigos` não estava na lista de superfícies; mudou para a Cripta contar como D também no histórico antigo.
- `app/ganchos.py` e `app/bestiario.py` não migraram, pelos motivos acima.
- `CLAUDE.md` pede o `[x]` e o número do PR em `docs/mapa-do-que-falta.md`: esta frente não fecha nenhum item de lá.
- Suíte Python inteira não rodou local (só a vizinhança): fica pro CI do PR, declarado.

## Checkpoint final — PRONTO PARA REVISÃO DO CAJU

Nota do coordenador: a sessão da conta 2 foi interrompida (SIGTERM) depois de commitar tudo; o Caju reconferiu o
diff item a item contra a tabela da auditoria, rodou de novo a prova e a vizinhança e fechou este checkpoint.

- Prova nova: `tests/test_re_ranqueamento.py` — 49/49.
- Vizinhança (saga, guilda, cripta, progressão, aventuras, paleta, peso): 366 passaram, 0 falhas (repetição do Caju).
  `tests/test_gerar_missao.py` não coleta na venv local por falta do Pillow (`PIL`) — falha pré-existente, também na
  base; o CI instala as dependências completas.
- `ruff check app` limpo; `python scripts/catraca.py` exit 0 (1 item melhor que a base, `docs/catraca.json` intocado).
- Arquivos do diff (18): `app/aventuras.py`, `app/guilda.py`, `app/missions.py`, `app/missoes_pacote.py`,
  `app/rotas_sagas.py`, `app/saga_base.py`, `app/saga_colmeia.py`, `app/saga_eras.py`, `app/saga_fendas.py`,
  `app/saga_ferrugem.py`, `app/saga_herdeiros.py`, `app/saga_mestres.py`, `app/saga_retrato.py`, `app/saga_urdume.py`,
  `app/sagas.py`, `docs/fases/fase-re-ranqueamento.md`, `tests/test_guilda_quadro.py`,
  `tests/test_re_ranqueamento.py`.

## Diagnóstico do CI vermelho no head 733ad5f3 (Caju, 20/12)

A mesa atualizou a branch pra main atual e o CI fechou com **1 falha em `python 3.12`**
(a outra perna, 3.13, passou no mesmo head). Reprodução local sobre a base atual
(árvore reconstruída: os 18 arquivos da frente + o conteúdo atual da main, conferido
arquivo a arquivo por SHA; Python 3.12.3, a versão da perna que falhou):

- Testes da frente + vizinhança (sagas, guilda, aventuras, catálogo, progressão): **302 verdes**.
- Suíte completa, fora o teste de carga: **3.648 passed, 22 skipped, 0 falhas**.
- `tests/test_carga.py::test_cem_jogadores_simultaneos` isolado: falha nesta VM com
  p95 de ~47 s contra o teto de 30 s — **e falha igual, com o mesmo p95, no código da
  main sem nenhuma mudança desta frente** (conferido duas vezes em 20/12). É a VM local
  (CPU compartilhada), não a frente.

**Veredito: flaky/ambiental, sem bug do re-ranqueamento.** Nenhum teste determinístico
falha; a única falha reproduzível é o teste de tempo/carga, cujo modo de falha é o
ambiente. Este registro sobe pra branch pra re-disparar o CI no head atual como prova
final. Sem merge — volta pra mesa de merges.

## Falha determinística do job `telas` — `checar-aventuras.mjs` (21/12)

**Sintoma.** No head b0df6f18 (árvore local 382608c), `scripts/ux/checar-aventuras.mjs`
quebrava em ~2 s na linha 60 com `TypeError: Cannot read properties of undefined (reading 'id')`:
o `indice.find((x) => x.tipo === "saga" && x.rank === "E")` não achava nenhuma saga.

**Ranks das 16 sagas em `/api/aventuras`:**

| Rank | main 54be14e5 | esta branch |
|------|---------------|-------------|
| E    | 3 (cicatriz-do-multiverso, colmeia-de-bronze, cidade-sem-retrato) | 0 |
| D    | — | 0 |
| C    | — | 4 (as 3 acima entre elas) |
| B    | — | 2 |
| A    | — | 5 |
| S    | — | 5 |

(— na coluna da main = não medido na sonda; só a contagem em E foi conferida lá.)

**Causa.** É o desenho do PR: `app/aventuras.py` passou a exibir `guilda.rank_da_saga(saga)`
(o rank declarado da saga), separando o rank de exibição da trava de entrada. As três sagas
que a main mostrava em E agora mostram C. O produto está certo; desatualizada estava a
**semente** do script de tela, que pressupunha existir uma saga em E.

**Por que a correção é no teste, e não no produto.** `ids.saga` só serve para abrir o
detalhe de *uma* saga e conferir a estrutura do bloco (mapa, objetivos, botão embaixo, sem
dificuldade). Nenhuma asserção depende do rank E. Rebaixar sagas para E só para o teste
passar desfaria a mudança central da frente. Nenhuma asserção foi enfraquecida.

**Correção (commit separado, só `scripts/ux/checar-aventuras.mjs`).** A saga de referência
passa a ser a de **menor rank presente** no índice (ordem E,D,C,B,A,S), a de entrada pela
regra de exibição atual, e ganhou um `ok(...)` explícito de que existe, para uma ausência
futura falhar como FALHA legível e não como TypeError. `ids.campanha` ficou igual. O
cabeçalho do script não afirmava nada sobre saga em E (o "o E abre sempre" fala da trava),
então não mudou.

**Verificação.** `rodar-telas.sh … pr321-corrigido`, os 5 scripts:

| Script | rc | duração |
|--------|----|---------|
| checar-ci | 0 | 142 s |
| duelo | 0 | 70 s |
| termo-a1 | 0 | 18 s |
| aventuras | 0 | 259 s (212 OK, 0 FALHA; saga de referência: cicatriz-do-multiverso, rank C) |
| herois-tecnicas | 0 | 21 s |

Nenhuma FALHA em nenhum log; nenhum script precisou ser rodado de novo.
