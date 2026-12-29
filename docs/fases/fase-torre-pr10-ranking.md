# Torre Infinita — PR 10: a leitura do ranking (`app/torre_ranking.py`)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr10-ranking`, empilhada no head do
PR 09 (`382da25`, com a pilha 01–09 inteira). Passo 10 do checklist do Astra (Missão 9), complexidade média. Só a
camada de leitura: nada de tela, HTML ou rota (a tela é do PR 11). Commits locais, **sem push e sem PR**.

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`), seção "Painel público — dois quadros, sem misturar".
- Checklist do Astra, item 10 ("classificações independentes, ordenação andar → turnos → data, temporadas
  separadas"), risco R10 e decisões abertas nº 4 e nº 7.
- RESUMO do PR 02 (`torre_recordes`, PK temporada + modalidade + dono, upsert que só troca por resultado melhor),
  do PR 06 (recorde solo = andar mais alto vencido + turnos da subida) e do PR 08 (recorde da mesa: dono = mesa,
  elenco = quem começou, por assento).
- A casa: `app/rankings.py` (`TOPO = 100`, `listar` devolve `total`, `linhas[:limite]`, `eu` e `euForaDoTopo`) e
  `app/liga.py` (temporada de 8 semanas, id `temporada-N`).

## Plano

1. `app/torre_ranking.py`, funções puras sobre a store (só leitura, nenhuma escrita):
   - `chave_de_ordem` / `ordenar`: andar maior → menos turnos → data mais antiga (e o `dono_id` só para a ordem ser
     estável se tudo empatar no mesmo segundo).
   - `quadro(store, modalidade, temporada, limite=, dono_id=)`: o quadro da temporada, no formato da casa
     (`total`, `linhas`, `eu`, `euForaDoTopo`).
   - `quadro_historico(...)`: o melhor de cada dono em todas as temporadas (o "painel histórico" do desenho).
   - `posicao(...)`: a linha de um dono no quadro (com `de` = total), mesmo fora do topo.
   - `temporada_corrente(liga)`: o id da temporada da liga (o "mesmo relógio das ligas" do desenho).
   - Decisão nº 4: `quadro_por_participante` (cada herói com o melhor resultado de grupo dele) e
     `posicoes_do_heroi` ficam prontas, sem exibição.
2. Cada linha: posição, modalidade, temporada, dono, andar, turnos, data, subida, o herói (solo) ou a mesa + elenco
   (grupo, com classe/Via/nível/faixa de cada um e o tamanho da mesa) e os descansos da subida do recorde (solo:
   `descanso` do PR 04; grupo: `votacao_descanso` do PR 09).
3. Testes `tests/test_torre_ranking.py`, SQLite × PG.

## Andamento

- [x] Leitura do desenho, do checklist, dos RESUMOs 02/06/08/09 e dos rankings da casa.
- [x] `app/torre_ranking.py` (`817e176`).
- [x] Testes (SQLite + PG): `tests/test_torre_ranking.py`, 22 verdes, 0 pulados (`80c1024`).
- [x] Mutações (SQLite): 9 peças tiradas uma por vez, todas derrubam pelo menos 1 teste (tabela no RESUMO).
- [x] Vizinhança: Torre ×10 SQLite + PG **251 verdes**; rankings/liga do jogo **55 verdes**; `ruff check .` limpo;
  `python scripts/catraca.py` exit 0.
- [x] RESUMO.md na raiz do worktree. **Checkpoint: frente concluída (sem push, sem PR).**

## Divergências e leituras (nomeadas)

1. **Sem rota.** A Torre não tem serviço nem rota ainda; as funções ficam prontas e a rota (no molde de
   `app/rankings.py`) é do PR 11.
2. **Quarto desempate** pelo `dono_id`, só para a ordem não mudar entre leituras (o desenho tem três).
3. **Decisão nº 7:** a subida vale pela temporada em que abriu (o que a store grava). O PR 11 tem que abrir a subida
   com o id da temporada da liga (`temporada_corrente`).
4. **Decisão nº 4:** o quadro Grupo é da mesa, com o elenco. A leitura por participante está pronta, sem exibição.
5. **Faltas de fonte / furos da gravação, não corrigidos:** a ficha é a atual (o recorde guarda só ids); "empurrou"
   não existe; a data é o fim da subida, não a chegada ao andar; o dono do grupo é o `mesa_id`, não o elenco. Detalhe
   no RESUMO.
