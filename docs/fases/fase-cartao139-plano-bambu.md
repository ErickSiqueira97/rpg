# Cartão 139 — Plano de correção dos achados do QA Bambu

Documento de despacho, sem código. Lido contra a main `77301c0` (01/01/2027, 16:17 BRT), que já tem os PRs #862, #864,
#865, #866 e #867 de hoje e os lotes #848, #849, #856 e #860.

## Como ler

- **Aberto**: a correção não está na main (PR aberto, diff guardado fora do repositório ou nada feito).
- **Na main, prova devida**: o código entrou, mas ninguém jogou o caso do QA em produção. Essa prova é do cartão 310
  (dívidas de prova) e não se repete aqui.
- **Lacuna**: defeito ou risco que nenhum cartão da fila cobre. Cada lacuna tem uma proposta de cartão.
- A ordem de despacho segue a régua do cartão: o que **trava** o jogador vem antes do que **paga errado**, que vem
  antes do que só **aparece feio**.
- A régua da casa vale para tudo: a correção vai no mecanismo compartilhado e vira checagem do importador ou da
  varredura do catálogo (`scripts/checar_catalogo_375.py`). Nada de remendo missão a missão.

## Fontes, e o que não foi conferido

Os relatórios do Bambu em si não estão em lugar que esta sessão alcance. Não estão no repositório, nem em issues
(busca por "bambu" em issues: zero), nem no Notion conectado. Os PRs citam arquivos que ficam em outro workspace
(`comentarios/…`, `cartao290-evidencia-bambu.md`, `conta3-290c-resultado.md`, `conta3-338-resultado.md`) e o detalhe
dos cartões no Painel de Controle, que também ficou fora do alcance. Todos os PRs de correção de 31/12 e 01/01 dizem a
mesma coisa: o relato do QA não estava acessível e a causa foi achada pelo código.

O que foi lido:

1. As filas coladas pela Sasa no chat do projeto (31/12 14:30, 31/12 15:08 e 01/01 13:54), com os títulos dos cartões.
2. O corpo dos PRs #753, #776, #778, #785, #792 a #798, #803, #835, #838, #841 a #874.
3. Os documentos de fase em `docs/fases/` (395, 329, 423, 290, 341, 394, os `fase-bambu-*`) e `docs/mapa-do-que-falta.md`.
4. As notas das análises guardadas na pasta do projeto (cartões 340, 341 e 350) e os diffs delas, testados contra a
   main com `git apply --check`.
5. O código de `app/desfecho.py`, `app/story_progresso.py`, `app/engine/falha_repetida.py`, `app/caminho_de_avanco.py`,
   `app/progressao.py`, `app/poderes_mundo.py`, `app/recompensa.py` e `app/rotas_sagas.py`.

Não conferido:

- **O texto dos achados do Bambu.** A lista abaixo parte dos títulos dos cartões e do que os PRs dizem do caso. Um
  achado que o Bambu relatou e que nunca virou cartão não aparece aqui.
- **O cartão 339, "Lapidação do Bambu: névoas, repetição e vazio".** Só o título existe nas filas. Não há PR, doc nem
  branch com esse número.
- **O Diário vivo do cartão 340.** O diff guardado não aplica mais na main (`static/missao-tela.js` mudou). O #847
  (cartão 319, Diário-livro) pode ter coberto o caso, mas isso não foi conferido.
- **Produção.** Nada foi jogado em rpgmultiverso.com.br. Isso é do cartão 310.

## Resumo

| Família | Achados mapeados | Abertos | Lacunas sem cartão |
|---|---|---|---|
| 1. Soft-lock (o jogador não tem como seguir) | 12 | 0 | 2 |
| 2. Marco que não fecha | 7 | 0 | 3 |
| 3. Decisão sem opções | 5 | 0 | 1 |
| 4. Recompensa anunciada ≠ creditada | 11 | 2 (338, 341) | 2 |
| 5. Narrador que se perde | 11 | 1 (429) | 2 |
| Fora das cinco famílias | 5 | 3 (339, Diário do 340, nomes colados) | 0 |

Quase todo achado das cinco famílias já tem correção na main. O risco de lançamento mudou de lugar: agora está em
(a) nenhuma dessas correções ter sido jogada em produção, (b) mecanismos que ainda são escritos em vários lugares e
voltam a quebrar por outra porta, e (c) três PRs abertos que precisam de rebase.

## Ordem de despacho

| # | Frente | Tipo | Família | Cartão |
|---|---|---|---|---|
| 1 | Prova jogada das travas corrigidas (Praga, Naufrágio, Sinos, Geada, Cogumelos, primeiro herói) | trava | 1, 2 | 310 (existe) |
| 2 | Agir liberado por um estado só do servidor | trava | 1 | **lacuna L1** |
| 3 | Varredura do catálogo jogando a mesa, não só um herói | trava | 1, 2, 3 | **lacuna L2** |
| 4 | Um caminho só para creditar marco | trava | 2 | **lacuna L3** |
| 5 | Portão que exige saídas escritas pelo roteiro, não derivadas do nome do passo | trava | 3 | **lacuna L4** |
| 6 | Rebase e merge do #863 (409 e 429), com reteste sob carga | trava sob carga | 5 | 409, 429 (existem) |
| 7 | Rebase e merge do #785 e do #846 (custo de PE) | paga errado | 4 | 338 (existe) |
| 8 | Recibo único da recompensa, lido por toda tela | paga errado | 4 | **lacuna L5** |
| 9 | ECHO só grava o que o herói fez | paga errado | 4 | **lacuna L6** |
| 10 | Diário com recompensas e sem especulação | feio / paga errado | 4, 5 | 341 (saiu da fila sem a correção) |
| 11 | Narrador ancorado nos fatos do motor também na mesa sob carga | feio | 5 | **lacuna L7** |
| 12 | Resíduos visuais: 339, 340, nomes colados, 350 | feio | fora | 339, 340, 350 |

As frentes 2 a 5 mexem em arquivos diferentes (`static/` do núcleo da tela, `scripts/checar_catalogo_375.py` e
`app/caminho_de_avanco.py`, a escrita do progresso no motor, `app/desfecho.py` e o importador) e podem correr em
paralelo. A frente 4 toca `app/story.py` e `app/engine/npcs.py`, os mesmos arquivos do #863 (frente 6): uma depois da
outra.

---

## Família 1 · Soft-lock

O jogador fica sem ação válida: controles travados, missão sem saída, trancamento por tempo ou funil que não deixa
entrar.

### Achados e estado

| Cartão | Achado | Estado |
|---|---|---|
| 342 | Praga travada pelo atalho (rastro ultrapassado) | Na main (#753), prova devida |
| 370 | Geada: ponte não registra depois de falhar a viagem | Na main (#795), prova devida |
| 395 | Praga, Naufrágio (mesa) e Sinos solo sem ação que avance | Na main (#842), prova devida nas três |
| 158 | Narrador trava os controles da mesa por até um minuto | Na main (#803) |
| 400 | A voz do narrador trava Agir e Atacar durante a leitura | Na main (#857) |
| 405 | Agir travado na mesa dos Sinos | Na main (#860); o PR diz que os testes cobrem a ordem das respostas, sem confirmar a causa do relato ao vivo |
| 407 | A mesa declara e joga o turno pelo jogador | Na main (#860) |
| 397 | Cena e PV divergem entre os jogadores da mesa | Na main (#860) |
| 431 | Missão solo pausada segura a mesa em grupo | Na main (#858) |
| 414 | Cogumelos trancados por 24 h sem esgotar a missão | Na main (#862) |
| 423 | Exigência de nível inventada pelo narrador, missão em loop | Na main (#868) |
| 433 | Criação de herói inalcançável sem Pro | Na main (#860) |

### Mecanismo

Dois mecanismos, e os dois já existem em parte.

**Avanço da história.** Solo, rotinas e mesa passam pelo mesmo `resolve_action` e pelo mesmo `desfecho.atualizar`. O
#842 fechou a trava nesse ponto: `falha_repetida.destravar_parado` anda um passo depois de 10 turnos parados, e
`app/caminho_de_avanco.conferir` joga cada um dos 418 roteiros pelo motor no pior caso. A varredura zerou nessa classe.

**Controles da tela.** Aqui não há mecanismo único. O Agir travou por quatro caminhos diferentes, e cada um foi
consertado no seu lugar: o prazo da rodada da mesa (158), a leitura da voz (400), o envio pendente e a resposta
atrasada (405, 397, 407) e a pausa do solo (431). O próximo caminho novo (um som, um modal, um terceiro jogador) trava
de novo.

### Lacunas

- **L1 · Agir liberado por um estado só.** Proposta: no núcleo da tela de partida (cartão 375), o botão Agir deixa de ter
  travas locais somadas. Ele passa a ser uma função de um estado que vem do servidor: a rodada, quem pode agir, se há
  ação minha pendente e até quando. A voz, as animações e os modais só atrasam a leitura, nunca o botão.
  **Teste que prova:** um teste de JS que gera as sequências de eventos (resposta atrasada, erro de rede, resposta de
  rodada velha, voz em andamento, modal aberto, pausa do solo) e afirma, para cada uma, que o Agir volta a ficar
  liberado até o prazo da rodada e que uma resposta de rodada velha nunca reverte cena nem PV. Os casos de 158, 397,
  400, 405 e 431 entram como sequências fixas.
- **L2 · A varredura joga só um herói.** O `caminho_de_avanco.conferir` monta um mundo de um herói e joga pelo motor.
  Os atos de grupo entram na varredura (48 roteiros), mas sem rodada, sem votação (`grupo_votos`) e sem dois heróis em
  lugares diferentes. O Naufrágio travou justamente na mesa. Proposta: um modo mesa no verificador, com dois heróis, a
  rodada de `grupo_rodada` e a votação, jogado nos 48 atos de grupo. **Teste que prova:** a família "Caminho de avanço
  (mesa)" na varredura, zerada, mais um teste de mutação que tira a saída de um ato e faz a varredura reprovar.

---

## Família 2 · Marco que não fecha

O objetivo fica em 0/1 (ou "pulado") mesmo quando o jogador fez o que ele pede. Trava o fim da missão ou corta a
recompensa.

### Achados e estado

| Cartão | Achado | Estado |
|---|---|---|
| 398 | Marco travado em 0/1 depois de vencer o chefe; XP cortada em 25% | Na main (#867); a mesa em grupo usa o mesmo caminho, mas não foi jogada |
| 290c | Caçada: "seguir o rastro" vencido não cumpria o marco | Na main (#677) |
| 390 | Poço da mesa em 0/3 | Na main (#843) |
| 370 | Ponte da Geada não registra | Na main (#795) |
| 365 | Primeira missão, cadeados e marcos | Na main (#835) |
| — | As cinco rotinas não pagavam (lugar do objetivo) | Na main (#478) |
| 412 | Torre: marcos sem pagamento | Na main (#864); a regra da escada seguiu igual, a tela passou a explicar |

### Mecanismo

O progresso do marco (`world["progressoConclusao"]`) é escrito direto em pelo menos oito módulos: `story`
(`validate_narrator_patch`), `story_progresso`, `engine/npcs`, `engine/falha_repetida`, `engine/prova`, `escolhas`,
`mesa_couraca` e `rotas_sagas`. Cada um tem a sua guarda. O 398 nasceu disso: o valor "pulado" é verdadeiro, e todo
caminho que credita pulava o que já tinha valor. O #867 ensinou quatro desses caminhos a aceitar o pulado. O próximo
caminho novo não vai saber.

### Lacunas

- **L3 · Um caminho só para creditar marco.** Proposta: uma função no motor, por exemplo `creditar_marco(world, id,
  como)`, com os estados explícitos (aberto, cumprido, pulado, cumprido depois de pulado) e as regras de hoje dentro
  dela: missão concluída não reabre, chefe nunca é pulado, narrador sozinho não fecha identidade. Os oito módulos
  passam a chamar só essa função, e `registrar_ordem` e o Diário saem dela. **Teste que prova:** um teste
  parametrizado que cruza cada caminho de crédito (narrador, evento, chegada, inimigo, pista, rede do turno parado,
  escolha, Prova) com cada estado anterior e confere o estado final. Mais uma regra na catraca ou no ruff que reprova
  escrita direta em `progressoConclusao` fora desse módulo.
- **L3b · Crédito só do motor não zera o contador parado no solo.** O próprio doc do 395 registra: no solo,
  `turnosSemMarco` não zera quando o crédito vem só do motor, então a rede pode andar um passo depois de um avanço. Não
  trava, mas dá um passo de graça. Cabe na L3, porque a função única zera o contador.
- **L3c · Prova da mesa no 398.** O passo pulado que se cumpre jogando não foi jogado na mesa. **Teste que prova:** um
  teste pela API com a mesa do Farol, chefe vencido antes de investigar e investigação depois, com o mapa em 1/1 e a
  XP cheia para os dois heróis.

A varredura também lista 25 roteiros com 29 marcos narrativos sem perícia de reserva (seção de revisão do
`cartao375-contrato-catalogo.md`). Hoje a rede do 395 cobre esses marcos depois de 10 turnos, mas é a rede, não o
jogo. Esses 29 entram na frente do importador (cartão 409) como revisão editorial.

---

## Família 3 · Decisão sem opções

A decisão final não abre, abre com uma saída só, ou abre com saídas que o roteiro não escreveu.

### Achados e estado

| Cartão | Achado | Estado |
|---|---|---|
| 410 | Votação final da mesa não abre ou abre sem opções | Na main (#866) |
| 368 | Decisão final automática inventa um "poupado" | Na main (#793) |
| — | Farol: escolha final marcada pelo narrador não fechava | Na main (#421) |
| — | Longa Geada: decisão final não concluía | Na main (#480) |
| 395 | Escolha presa ao passo sem saída na tela | Na main (#842) |

### Mecanismo

`desfecho.opcoes` lê as saídas do roteiro. Quando o roteiro não escreve no formato que ele lê, as saídas são montadas
do nome do passo ("Destruir a escadaria"). O #866 achou o roteiro das noites de mesa e escreveu à mão
(`marcos_extras`) as saídas de quatro noites: Contenção II e III, Escadaria das Doze Horas II e Seis Lentes I. O
Erick precisa revisar esse texto.

O portão de hoje (`checar_catalogo_375.py`, revisão "Opções geradas") só conta se há de 3 a 4 opções. Uma decisão com
3 opções inventadas do nome do passo passa.

### Lacuna

- **L4 · Saída vem do roteiro ou o roteiro não nasce.** Proposta: `desfecho.opcoes` devolve também a origem de cada
  saída (escrita no roteiro ou derivada). O portão do importador (`scripts/gerar_missao.py`) e a varredura reprovam
  decisão final com saída derivada. A derivação fica só para saves antigos. **Teste que prova:** um teste
  parametrizado nos 418 roteiros (solo, rotina, saga, grupo) que afirma de 3 a 4 saídas, todas com origem "roteiro",
  mais um teste de mutação que apaga as saídas de um roteiro e faz o importador recusar. O
  `tests/test_cartao410_decisao_final_mesa.py` já faz isso para a mesa e é o molde.

---

## Família 4 · Recompensa anunciada ≠ creditada

O que a tela promete, conta ou resume não é o que entrou na ficha. Inclui a consequência anunciada que não aconteceu.

### Achados e estado

| Cartão | Achado | Estado |
|---|---|---|
| 398 | Recompensa não paga / XP cortada por passo pulado | Na main (#867) |
| 412 | Torre: queda sem recompensa, marcos sem pagamento, PV travado | Na main (#864); decisões abertas 2 e 3 da queda seguem provisórias (Erick) |
| 413 | Estimativa de XP errada | Na main (#856) |
| 418 | Contrato que não paga sem avisar | Na main (#856) |
| 357 | Cabeçalho de Runas velho depois da Torre | Na main (#793) |
| 427 | Saldos trocados entre fichas | Na main (#849); o PR não reproduziu o caso no servidor |
| 437 | Custo de PE diferente entre ficha e Árvore | Na main (#848); reproduzido só com dados parciais |
| 335 | Poção consumida sem curar | Na main (#784) |
| 432 | Faixa de consequência cita crime que não aconteceu | Na main (#865) |
| **338** | **Verbos sem custo de PE; técnica narrada sem motor na mesa** | **Aberto.** #785 com conflito; #846 atrás da main; decisão do Erick pendente sobre o alvo da cura tocada na barra |
| **341** | **Diário omite recompensas** | **Aberto.** O diff `cartao-341-diario-sobre-main-0e29ede2.diff` aplica limpo na main, ou seja, não entrou. O cartão saiu da fila depois do #797, que só corrigiu o título do mapa e a pista repetida |

### Mecanismo

O valor vem de um lugar só, `progressao.recompensa_de_conclusao`. O problema está em quem anuncia. Há pelo menos
cinco superfícies que recalculam em vez de ler o que foi pago:

- o cartão do carrossel (`poderes_mundo.recompensa_publica`), que mostra a primeira vez, antes dos freios;
- a prévia por herói (`rotas_sagas._previa_da_missao`), com freios e teto;
- o cartão da campanha de grupo (`grupo_historias._recompensa_publica`), com a base;
- a Torre, com regras próprias de temporada;
- o cabeçalho e os saldos, lidos numa hora diferente do crédito.

A tela de conclusão (`recompensa.montar`) já lê só números do motor. Ela é o molde.

### Lacunas

- **L5 · Recibo único.** Proposta: o crédito devolve um recibo (XP, Runas, itens, freios aplicados com o motivo, o que
  ficou para depois), gravado no mundo. A tela de conclusão, o Diário, o cabeçalho, o fim da Torre e o aviso de rotina
  só leem o recibo. A prévia antes de jogar chama a mesma função com o herói e o dia. Quando não dá para saber (primeira
  vez, grupo), o texto diz "até X". **Teste que prova:** um teste de invariante pela API que joga até o fim uma missão
  solo, uma rotina (a 3ª e a 4ª do dia), um ato de saga, uma noite de mesa, uma subida da Torre e um Chamado do Poço, e
  afirma para cada uma: diferença na ficha = recibo = o que a tela de conclusão recebe, e prévia ≥ recibo com o motivo
  da diferença.
- **L6 · ECHO grava o que o herói só disse.** O #865 deixou registrado: `echo.DECLARACOES` ainda grava "ajuda",
  "traição" e "ameaça" ditas em cena pela regex do texto, e o fio do cartão 291 pode dizer "Porque você traiu X" a
  partir de uma fala. É a mesma classe do 432, agora nas consequências tardias. Proposta: o ECHO usa a mesma leitura de
  ato do herói do `acao_fontes._tipo_de_crime` (fora de pergunta, sem negação, infinitivo preso ao herói). **Teste que
  prova:** o molde do `tests/test_cartao432_crime_do_jogador.py` com frases de ajuda, traição e ameaça só citadas
  contra frases que cometem, mais um turno inteiro que confere o ECHO e o "Porque você…" da conclusão.

---

## Família 5 · Narrador que se perde

O narrador recomeça a cena, esquece o que acabou de acontecer, inventa fato ou contradiz o motor, no meio ou no fim da
missão.

### Achados e estado

| Cartão | Achado | Estado |
|---|---|---|
| 290 | O narrador apagava a cena que o jogador lia | Na main (#634, #636, #667) |
| 329 | O narrador não recebia o fim da cena anterior | Na main (#746) |
| 354 | Mesa recicla a abertura, inventa diálogo, contradiz a furtividade | Na main (#796); o PR diz que o discurso indireto ainda depende do narrador |
| 361 | Prosa limpa e fiel ao estado | Na main (#823) |
| 368 | Decisão final automática inventa poupado | Na main (#793) |
| 399 | Narração colada no streaming | Na main (#839) |
| 408 | Prompt interno vaza para a Cena e o Diário | Na main (#840) |
| 428 | Vazamento interno na abertura da Praga | Na main (#860) |
| 423 | Exigência de nível inventada | Na main (#868) |
| 430 | Narração colada na Torre | Na main (#850) |
| **429** | **Narrador volta a se perder sob carga** | **Aberto.** #863 com conflito. O PR pede reteste com provedor real sob carga e diz que não cobre a mesa em grupo |

### Mecanismo

Duas pontas, e as duas já existem.

- **Entrada:** o pacote do turno (`story.assemble_context`) leva o fim da cena anterior (329). O #863 acrescenta a última
  cena completa quando as reservas vêm em sequência (429). O teto do contexto é de 2800 tokens.
- **Saída:** toda prosa passa por `prosa_limpa.limpar_prosa` e o estado por `estado_sem_prompt`, no solo, na mesa e na
  Torre. Prosa que sobra vazia reprova e cai na nova tentativa ou na reserva.

Falta a ponta do meio: conferir a prosa contra os fatos que o motor já decidiu. O 368 e o 432 mostram que o fim da
missão é onde isso mais aparece (quem foi poupado, o que foi escolhido).

### Lacunas

- **L7 · Fatos do motor como trava da prosa, também na mesa sob carga.** Proposta: no desfecho, a prosa que contradiz a
  decisão tomada (`desfecho.decisao_final_tomada`), o destino de um NPC ou a furtividade de um herói reprova do mesmo
  jeito que a prosa vazia. Isso se soma ao que o #796 já filtra. O índice da última cena completa do #863 passa a valer
  também para a mesa. **Teste que prova:** testes com narrador falso que devolvem prosa contradizendo cada fato e
  afirmam reprova e reserva; e o teste de carga do #863 rodado com uma mesa de dois heróis e três reservas seguidas.
- **L7b · O Diário ainda mostra texto da IA.** A análise do 341 achou duas entradas de especulação: a pista do narrador
  que especula (o diff guardado barra) e o bloco "Até aqui na missão" de `missao-tela.js`, que mostra linhas do resumo
  da IA (o diff não cobre). Cabe na frente 10.

---

## Fora das cinco famílias (só aparece feio)

| Cartão | Achado | Estado |
|---|---|---|
| 339 | Lapidação do Bambu: névoas, repetição e vazio | Aberto, sem PR e sem detalhe alcançável |
| 340 | Poço solto no topo da Cena; Diário morto no desktop | Poço na main (#793); #776 em rascunho e com conflito; Diário não conferido depois do #847 |
| — | Nomes colados na narração lida pelo leitor de tela ("OEscavador de Ácidoemerge") | Diff `cartao-nomes-colados-realce.diff` aplica limpo na main, ou seja, não entrou; sem cartão na fila de 01/01 |
| 350 | Dois "Copiar link" e "Abrir mesa" inalcançável | Na main (#778); o diff de guardas (só testes, sem mudar comportamento) não entrou |
| 341 | Matriarca vazando na Praga | Na main (#792) |

## Decisões do dono que tocam estas famílias

- Torre: a queda arredonda para cima e o marco perdido bloqueia o mesmo marco na temporada (decisões abertas 2 e 3,
  provisórias, #864).
- Torre: a regra depois do andar 20 é provisória (#802).
- Mesa: a cura tocada na barra pergunta o alvo em vez de curar quem lança (#846).
- As saídas escritas para as quatro noites de mesa (#866).
- A contagem de Avisos que troca a do cartão 168 (#848).

## Dívida de prova (entrada do cartão 310)

Nenhum dos PRs de correção destas famílias foi visto num navegador nem jogado em produção. Cada um diz isso no corpo.
A lista que o 310 precisa cobrir para liberar o lançamento, na ordem deste plano: 395 (Praga, Naufrágio em mesa,
Sinos solo), 342, 370, 405 e 397 (Sinos com dois navegadores e rede lenta), 414, 433 (conta grátis nova), 398 (Farol
pela luta, solo e mesa), 410 (Krampus e Lentes I em mesa), 412 (duas subidas da Torre), 418 (4ª rotina do dia), 429
(depois do merge, com provedor real).
