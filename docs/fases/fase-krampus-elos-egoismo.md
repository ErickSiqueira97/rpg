# Fase: Krampus — Elos do Egoísmo (desenho do Erick, 22/12 16:22–16:26)

Branch `caju/krampus-elos`, base `main` `1841c52`. Implantação antes das 20:00 de 22/12 (a sessão de hoje já roda
com a mecânica nova). Um PR; **não mergear** — a mesa publica e playtesta.

Problema: os jogadores chegam rápido demais no Krampus. Solução do Erick: **cada ato egoísta na vila = um elo a mais
na corrente**, sem teto, contado por ato (não por morador), e mão única (bondade depois não apaga).

## Validação contra o código atual (antes de codar)

- O Julgamento mora em `app/mesa_couraca.py` e lê o dicionário `COURACA` de `app/grupo_krampus.py`. Hoje existe:
  5 elos fixos da vila (desfazer o ato), `elosMesa` (saque, ameaça, porta) por regex livre sobre a ação, **teto 2**
  (`tetoElosMesa`), sinos por regex de ato generoso, e a couraça cai com `quebrados ≥ max(3, L − ⌊sinos/2⌋)`.
- A mesa é texto livre: não há sistema de diálogo com escolhas. Para a flag ser **determinística** (nunca
  classificação do narrador), os diálogos entram como **dados declarados** em `COURACA["pedidos"]`, e o motor é
  quem apresenta o pedido, lê a resposta por padrões declarados e decide.
- Não existe versão solo com a mesma estrutura: "A Longa Geada de Vau das Candeias" (batida 1) não tem corrente
  nem Julgamento. **Item 5 não se aplica** (nada a fazer no solo).

## Desenho implementado

1. **Os pedidos (diálogos da vila)**, declarados em `COURACA["pedidos"]`: 7 oportunidades de ajuda com 5
   moradores (uma moradora pede duas vezes — o retorno), variando: comida, força (carroça, telhado), companhia
   no escuro, dividir um recurso (óleo da candeia), abrigo.
   - **Abrir:** no fim de cada rodada, com algum herói vivo na Vila e couraça de pé, o motor apresenta o próximo
     pedido (um por rodada, em ordem; o retorno só depois do primeiro pedido da mesma moradora). Quem sai da vila
     para de encontrar moradores: os elos refletem só os encontros jogados.
   - **Ajudar** (padrão declarado do pedido, herói na Vila): fecha o pedido como ajudado e toca um sino (o caminho
     atual). Teste falhado ao ajudar ainda é ajuda (ajudar nunca trava). Nada disso remove elo.
   - **Recusar** explicitamente (padrão declarado de recusa): +1 elo na hora, com o autor. Cada recusa é um ato:
     dois heróis recusando, ou duas recusas à mesma moradora (pedido e retorno) = dois elos.
   - **Seguir em frente:** pedido aberto que termina a rodada seguinte sem ajuda nem recusa = +1 elo coletivo.
   - **Sem teto:** toda recusa soma. A ação que responde a um pedido não passa pelos `elosMesa` regex (não conta
     em dobro).
2. **Nome do elo pelo ato** (tom dos fixos): "Elo do Prato Vazio", "Elo da Roda Atolada", "Elo do Caminho Escuro",
   "Elo do Telhado Cedido", "Elo da Candeia Negada", "Elo da Porta Fechada na Cara", "Elo do Cobertor Negado".
3. **Mão única:** o elo do egoísmo fica; ajudar depois não apaga nem compensa. Não há restituição.
4. **Couraça:** `L = 5 + elos da mesa + elos do egoísmo`. A couraça só cai com **todos os elos do egoísmo
   quebrados** E a conta antiga nos demais (`≥ max(3, L_base − ⌊sinos/2⌋)`): os sinos nunca descontam elo do
   egoísmo.
5. **Painel/mapa:** depois da cena de observação, o nó da corrente mostra quantos elos ainda seguram ("faltam N de
   M elos"), sem método. Antes dela, nada de número.
6. **Clímax (itens 7 e 8):** na primeira rodada com um herói no Círculo de Correntes, o motor solta a chegada do
   Krampus **arrastando a corrente na medida dos elos** (5 = a conhecida; acima de 5 = maior, mais pesada, "de tantos
   elos") e o **recap**: o total e cada elo forjado pela mesa com o ato que o criou e, quando o motor sabe, o
   autor ("o pão que tu negaste, Ana"). Texto gerado do estado real. Antes do clímax, o contexto do narrador não
   lista motivos (só o peso da corrente).

## Divergência que volta pra mesa (nomeada)

- **Como o elo do egoísmo QUEBRA.** O desenho diz "quebra SÓ pelo Julgamento normal (o sino do elo), igual aos fixos"
  e proíbe restituição e bondade como moeda. Os fixos quebram por *desfazer o ato*, que aqui seria restituição.
  Sem caminho de quebra a mesa travaria (5 quebráveis contra L > 5). Leitura implementada de "o sino do elo":
  **na Encosta dos Sinos ou no Círculo, depois da cena de observação, tocar um sino assumindo o ato** ("toco o sino
  e assumo o pão que neguei") parte um elo do egoísmo (o citado, ou o mais antigo). Confissão, não reparação: não
  devolve nada ao morador, não usa bondade. Teste falhado na mesma ação não quebra. O narrador recebe, só depois da
  observação, a pista em som de que os sinos dos galhos esperam quem assuma o próprio ato. **A mesa confirma ou
  troca esta leitura.**
- **Fúria:** os elos do egoísmo entram na balança (sinos − elos forjados), como os elos da mesa: o ato aconteceu.
- **Teste existente atualizado (não enfraquecido):** `test_krampus_sem_spoiler.py` conferia o texto do nó revelado
  igual ao objetivo puro; agora confere o texto exato com o contador ("… (faltam 4 de 5 elos)").
- O "Elo da Porta Fechada" (regex livre, teto 2) segue para recusas fora dos pedidos; dentro de um pedido vale só
  a flag determinística.

## Provas exigidas

- [x] 0 / 1 / 3 atos → 5 / 6 / 8 elos; recusar todas as 7 oportunidades → 12 (sem teto)
- [x] 2 recusas à mesma moradora → 2 elos
- [x] Roteiro completo sem nenhum ato (caminho atual intacto)
- [x] Recusou um e ajudou os outros → 6 elos (bondade não remove)
- [x] Couraça não cai com elo do egoísmo inteiro; cai depois de tocar o sino assumindo o ato
- [x] Clímax: corrente escala com o total, recap com atos e autor; sem motivos antes
- [x] Anti-spoiler: nada de método/motivo no público e no contexto antes da hora
- [x] ruff + catraca + suíte focada (krampus, couraça, grupo)

## Checkpoint (vivo)

- [x] Validação do código + doc da fase (este arquivo) — 1º commit
- [x] Dados dos pedidos em `app/grupo_krampus.py` + bíblia do mestre
- [x] Motor em `app/mesa_couraca.py` (pedidos, elos do egoísmo, quebra pelo sino, queda, clímax, contexto)
- [x] Contador no mapa (`app/mapas.py` + JSON)
- [x] Testes `tests/test_krampus_elos_egoismo.py`
- [x] Verificação: `ruff check app tests scripts` limpo; catraca ok (54 funções acima de 12, nenhuma nova; mypy do
  motor 0); focados 53/53 (`test_krampus_elos_egoismo` 22, `test_grupo_krampus`, `test_krampus_sem_spoiler`); suíte
  inteira `-n 4`: 6035 passaram, 25 pulados, 1 falhou — `test_carga.py::test_cem_jogadores_simultaneos` (429
  "ocupado" com a máquina carregada), que **falha igual na `main` `1841c52`** num worktree limpo: ambiente, não
  esta mudança. Não há checador de tela da mesa a rodar (nada em `static/` mudou).
- [x] Commits na branch local `caju/krampus-elos`. Push bloqueado no ambiente (HTTPS sem credencial, SSH cortado
  pelo proxy): o head local vai no RESUMO para a mesa publicar e abrir o PR. **Não mergear** (a mesa playtesta).

## Corpo do PR (para a mesa abrir)

Título: Krampus, Elos do Egoísmo: cada recusa na vila é um elo a mais, sem teto, e o Krampus cobra no clímax

- 7 pedidos de ajuda na Vila como dados em `COURACA["pedidos"]` (Dona Ermelinda Brasa duas vezes, Tobias Carreiro,
  Seu Quirino Pavio, Joana Telheira, Frei Anacleto, Marta Cardo): comida, força, companhia no escuro, dividir óleo,
  abrigo. O motor apresenta um por rodada a quem está na Vila e decide por padrões declarados.
- Recusar = +1 elo na hora, com autor; seguir em frente sem responder = +1 elo coletivo no fim da rodada seguinte.
  Por ato, sem teto, mão única. A couraça não cai com elo do egoísmo inteiro.
- Clímax: na primeira rodada com alguém no Círculo depois da levada, a chegada escala com o total da corrente e o
  recap recita os atos (e o autor). O narrador não recebe motivos antes disso.
- Mapa: "(faltam N de M elos)" no nó da corrente depois da cena de observação.
- **Divergências nomeadas:** (1) como o elo do egoísmo quebra: tocar um sino da Encosta/Círculo assumindo o ato,
  depois da observação (leitura de "o sino do elo"; a mesa confirma ou troca); (2) elos do egoísmo entram na balança
  da fúria; (3) o regex do "Elo da Porta Fechada" segue fora dos pedidos; (4) item 5 (solo) não se aplica: a solo não
  tem corrente; (5) `test_krampus_sem_spoiler` passou a conferir o título com o contador (mais estrito).
- Provas: `tests/test_krampus_elos_egoismo.py` (0/1/3, todas → 12, mesmo morador → 2, sem atos, recusou um e ajudou
  o resto → 6, sino do elo, clímax 5/6/8/12, anti-spoiler, mapa).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
