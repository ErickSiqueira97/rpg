# Relatório dos ajustes gerais de mecânicas

Branch `ajustes-gerais-mecanicas`. **Base atual: `ajustes-origem-admin-cd-marcos` (309d82a)**, rebaseada
quando ela chegou ao GitHub (ver "Rebase" no fim). Base original: `main` (PR #28) **com a branch `um-natural-psiquico` mesclada**
(o Rancor ainda não tinha ido para a main e o item 6 pede os testes dele). A branch
`ajustes-origem-admin-cd-marcos`, do prompt anterior, ainda não existia no GitHub quando este trabalho
começou; por isso a base é a `main`. As decisões de regra estão em [DECISOES.md](DECISOES.md).

---

## Passo 0 — investigação (antes de mexer)

### 0.1 Tempo de cada etapa de um turno

Medido com `scripts/medir_turno.py` (novo): 10 turnos da missão inicial, com o **mesmo** `LiteLLMGateway`
do jogo, mas com a chamada de rede trocada por um provedor simulado com o atraso típico do Gemini
Flash-Lite (árbitro ~2 s; narrador: 1,5 s até o primeiro token e ~6 s no total). O banco é um arquivo
temporário. Os tempos de motor, prompt e banco são reais (medidos no código); os da IA são os simulados,
passando pelos prazos e tentativas de verdade do gateway.

**Cenário normal (provedor saudável)** — média 9,8 s, máximo 15,0 s:

| etapa | tempo |
|---|---|
| árbitro (chamada de IA em JSON) | 2,0 s |
| narrador (chamada de IA em prosa) | 6,2–6,5 s |
| reescrita (2ª chamada do narrador, quando um validador reclama) | +6,1 s em 3 de 10 turnos |
| motor (`resolve_action`) | 15–70 ms |
| montagem do prompt (contexto + memória + ECHO) | 20–60 ms |
| banco (gravações e leituras do turno) | 60–100 ms |
| **texto aparecendo para o jogador** | **só no fim do turno (8,4–15 s)** |

**Cenário com provedor lento** (a 1ª tentativa de algumas chamadas não responde) — média 19 s, máximo
46,6 s, e um turno com erro aos 45 s.

**Por que um turno chegou a 150 s** (código, `app/llm.py` e `app/narrator.py`):

1. **Cada chamada de IA tem o próprio prazo de 45 s** (`LLM_TURN_BUDGET_SECONDS`), não o turno. Dentro
   dele o gateway tenta: stream (espera até 15 s pelo 1º token) → pausa de até 3 s → stream de novo (15 s)
   → sem streaming (até 30 s, cortado no prazo) → próximo modelo, se sobrar prazo. Com o provedor
   travando, uma chamada sozinha consome os 45 s.
2. **Um turno faz várias chamadas em série**: árbitro + narrador + **até 5 reescritas separadas**
   (contradiz o resultado, revela segredo de NPC, repete a abertura, contradiz a memória, dá sermão),
   cada uma com os mesmos 45 s. Árbitro lento (45 s) + narrador lento (45 s) + uma ou duas reescritas
   (45 s + 15 s) ≈ **150 s**. No pior caso teórico passa de 300 s.
3. **O "streaming" não chegava ao jogador**: o gateway guardava todos os pedaços da resposta e só os
   entregava no fim (`_one` junta tudo antes de devolver), então o jogador olhava 10–15 s de tela parada
   mesmo com o provedor saudável. O navegador ainda corta em 70 s e mostra "a narração demorou demais",
   enquanto o servidor continua trabalhando.
4. O prompt **não** é o gargalo: a montagem leva < 60 ms e o contexto já tem teto (~2.800 tokens:
   resumo + últimas 8 mensagens + memória). Mesmo assim dá para cortar (ver item 1).

### 0.2 Como o combate avança quando o jogador não ataca

- Na **primeira** ação com inimigo ativo o motor rola a iniciativa; se o inimigo ganha, ele ataca antes.
- Depois disso, **o inimigo só age quando o herói ataca ou usa técnica** (`_attack`/`_technique` chamam
  `_enemy_turn`). Conversar, observar, hesitar ou fazer teste de perícia (`_check`) **não** dão a vez ao
  inimigo. Reproduzido: depois do 1º golpe, "Digo ao guardião que venho em paz", "Observo o guardião",
  "Hesito e olho em volta" e "Fico parado respirando" deixaram o Guardião parado, sem atacar.
- **Fugir** só troca a zona (corpo → longe) e provoca um ataque de oportunidade; o inimigo continua ativo
  e a luta não termina. Não há teste de fuga nem CD.
- **Negociar** cai no teste de Persuasão comum: sucesso não muda nada no motor (quem decide é o
  narrador, marcando o marco no texto), e **falha bloqueia o alvo por 24 horas reais** ("Influenciar
  recusado"), o que no meio da luta trava essa saída.
- Atalhos atuais no combate: Atacar, Técnica, Esconder-me. Não há Fugir, Negociar nem Poção.

### 0.3 Jogador recém-criado na primeira sessão

Cadastro → criação do herói (6 etapas) → cidade/lobby (boneco, mochila com a Poção de Cura) → Jogar →
lista com 2 missões ("O sinal do farol", ~8 turnos, e "O livro-caixa do Mercado de Sal"). Na primeira
missão da conta aparece só um quadro com 3 linhas ("Escreva o que você faz", "role o d20", "o resultado
muda a história"), que some no "Entendi". Nada explica **CD, PV, técnica/Via, poção, testes contra a
morte ou Abandonar** — o jogador descobre quando já está em perigo. Não há tutorial, e um jogador que já
tem herói cai no mesmo fluxo.

### 0.4 Sair da missão sem clicar em Abandonar

- **Início** (voltar ao menu) só esconde a mesa: a missão fica "ativa" do jeito que estava, inclusive a
  0 PV. Fechar o jogo também.
- Ao **recarregar**, o jogo reabre direto a última missão (guardada no navegador), sem resumo do estado.
  No lobby, o cartão da missão tem só "Continuar", que abre a mesa direto.
- **A 0 PV**: a mesa mostra o aviso "Caído a 0 PV…" com o botão Abandonar, e a próxima ação vira teste
  contra a morte (PR #27). Não fica preso, mas o jogador não recebe nenhum aviso antes de cair na mesa.
- **Dados já rolados**: se o jogador fechou durante a rolagem, a próxima frase diferente é recusada
  ("Os dados já rolaram para a sua ação anterior") e a ação antiga volta ao campo. Funciona, mas só
  depois de um erro.
- **Abandonar** encerra sem recompensa e devolve o herói com a vida cheia; a missão abandonada não aceita
  mais turnos (não vira cura grátis no meio da missão). A cidade, fora da missão, já mostra a vida cheia.

---

## O que mudou, item por item

### 1. Narrador mais rápido

- O texto chega **ao vivo**: o gateway entrega cada pedaço da resposta assim que chega (antes juntava
  tudo). Enquanto o árbitro decide, a tela mostra "O narrador está pensando…"; quando a prosa começa,
  "O narrador está escrevendo…".
- **20 s por chamada de IA** (`LLM_CALL_SECONDS`), com **1 nova tentativa** (no modelo seguinte, se
  houver). Se as duas falham, o jogador vê "O narrador se perdeu. Tente de novo: sua ação, seu turno e
  sua vida não foram gastos." — nada é salvo, a cota volta e o mesmo pedido reaproveita os mesmos dados.
  Se o texto já tinha começado a aparecer e a chamada cai, a tela limpa o rascunho antes da nova tentativa.
- **Uma reescrita só**, com todos os problemas juntos, no lugar de até 5 chamadas em série; e só se o
  turno ainda estiver abaixo de 25 s (`LLM_REWRITE_UNTIL_SECONDS`). Depois disso valem as correções do
  próprio motor.
- **Histórico resumido com teto próprio** (900 tokens, últimas 6 mensagens). Achado: a parte fixa do
  prompt já passava do teto antigo de 2.800 tokens, então o narrador recebia **zero** mensagens recentes.
  Agora recebe as últimas mensagens que cabem, e as mais antigas ficam no resumo.
- **Log de tempos** a cada turno (`turno saga=… arbitro=… narrador=… reescrita=… motor=… banco=…`) e
  os tempos vão no evento `done` (`tempos`).
- O navegador espera até 95 s (antes 70 s), acima do pior caso do servidor, para não cortar um turno que
  ainda vai dar certo.

**Antes e depois** (`scripts/medir_turno.py`, mesmo provedor simulado):

| cenário | antes | depois |
|---|---|---|
| normal: texto começa a aparecer | só no fim (8,4–15 s) | **3,6–3,7 s** |
| normal: fim do turno | média 9,8 s, máx 15,0 s | média 9,8 s, máx 15,0 s (com reescrita) |
| lento: fim do turno | média 19 s, máx 46,6 s; erro aos 45 s | média 10,8 s, máx 22,7 s; erro aos **16 s**, com "tente de novo" |

O fim do turno no cenário normal não mudou (árbitro + narrador continuam em série, ver DECISOES.md), mas
o jogador lê desde os ~4 s. Os 22,7 s do cenário lento são o único caso acima de 15 s: árbitro travado
na 1ª tentativa **e** cena que pediu reescrita. Baixar o prazo da reescrita deixaria passar narração que
contradiz o dado; preferi a regra a 7 s a menos.

### 2. Combate que não trava

- Se o jogador faz qualquer coisa que não é ataque (olhar, falar, teste de perícia, mexer em algo), o
  inimigo de pé **age** no mesmo turno: ataca se está perto; se está longe, avança; se o herói acabou de
  recuar, ameaça.
- **Fugir** e **negociar** viraram testes reais com CD (Atletismo/Acrobacia para fugir; Persuasão ou
  Intimidação para negociar, com vantagem se o inimigo está abaixo da metade da vida). Fugir com sucesso
  tira o herói da luta; falhar dá a vez ao inimigo. Negociar com sucesso encerra a luta como superada
  (conta para o objetivo); falhar não bloqueia por 24 h.
- O inimigo só sai da luta por dano real, por fuga/negociação que passou no teste, ou por solução que o
  árbitro aceitou.
- Depois de cada turno de luta aparecem 2–3 botões curtos: Atacar; Poção (se ferido e com poção) ou
  Técnica; Fugir (se ferido) ou Negociar.

### 3. Primeira sessão guiada

Na primeira missão, uma dica por vez, no momento em que ela importa: o dado e a CD (no primeiro teste), PV
(ao perder vida), técnica/Via e PE, poção, testes contra a morte (ao cair) e Abandonar. Cada dica tem
"Entendi" e "Pular as dicas"; dica vista ou pulada não volta (fica no perfil). Quem já jogou antes não vê
nada.

### 4. Sair da missão sem Abandonar

Voltar a uma missão salva (recarregar, "Continuar" no lobby, "Jogar" numa missão em andamento) mostra o
estado (vida, PE, luta, testes contra a morte, ação já rolada) com **Continuar** e **Abandonar missão**.
Caído a 0 PV, o caminho fica claro: continuar rolando contra a morte ou abandonar. Abandonar continua
sem recompensa e devolve a vida cheia; a missão abandonada não aceita mais turnos (não é cura grátis).

### 5. Painel ADM: contas de teste

Coluna `is_teste` na conta. `novato_solo01`–`06` e qualquer `novato_…` ficam marcadas (na criação e na
migração). Filtro "Ocultar contas de teste" ligado por padrão; os totais (contas, hoje, semana, online)
contam só jogadores reais e as contas de teste têm contador separado. O admin só marca ou desmarca (vai
para o log); não há rota de apagar, banir ou editar.

### 6. Testes automáticos

- **Rancor**: d20 forçado em 1 em **todas** as técnicas de Rancor do catálogo (1d6 psíquico em cada),
  nenhuma das que não atacam leva abaixo de 1 PV fora de combate, e **nenhuma** técnica das outras Vias
  causa o recuo. Os testes antigos de `test_um_natural_psiquico.py` continuam.
- **Mesa, etapas 2 a 4** (PR #19 e #20): li os commits e listei o que cada um promete. Já tinham teste:
  contraste dos números, cristal e obsidiana com material físico, texturas e sons versionados e leves,
  qualidade automática, ritmo Normal/Rápido, Pular, crítico, folga do HUD, mudo e volume, peso das
  mesas, Rolar para testar. **Ganharam teste agora**: caminho Leve (pixel 1, sem antialias, low-power,
  sem sombra nem reflexo), números da qualidade Média, RoomEnvironment da r170 importando o núcleo
  0.170, reflexo mínimo da Obsidiana na Leve, falha crítica sóbria (vermelho-escuro, pausa menor, sem
  vibrar), crítico só no d20 do jogador, Rápido mais curto que o Normal, Taverna de feltro verde e
  Convés de madeira, zoom do desktop limitado a 1,15×. **Nada quebrado** encontrado: todos passaram
  sem mudar código.
- **Vida**: 3º sucesso contra a morte levanta com 1 PV (fora e dentro de combate, pela rota de turno);
  3ª falha é Derrota sem XP, Runas nem Diamantes, sem novos turnos e com vida cheia na cidade; abandonar
  ferido e missão concluída voltam com vida cheia.

## Testes

- Python: **1069 passando** depois do rebase (1049 antes) (`python -m pytest -q`), 104 deles novos nesta branch
  (`tests/test_ajustes_*.py`).
- JavaScript: **135 passando** depois do rebase (130 antes) (`node --test tests/js/*.test.mjs`), 13 novos
  (`tutorial.test.mjs`, `mesa-etapas-2-4.test.mjs`).

## O que ficou de fora e por quê

- **Juntar árbitro e narrador numa chamada só**: quebraria a regra de o número do dado vir do servidor
  (o narrador precisa do resultado travado). Detalhe em DECISOES.md.
- **Regra do lado do narrador sobre quando um inimigo é derrotado** e ajustes de CD/árbitro: vêm da
  branch base (`ajustes-origem-admin-cd-marcos`); aqui só o motor (fuga/negociação com teste).
- **Medição com o provedor de verdade**: os tempos são do provedor simulado; vale conferir os logs
  `turno saga=…` em produção depois de subir.
- Arte/visual, compras/diamantes/pagamentos e apagar contas: fora do pedido.

## Rebase sobre `ajustes-origem-admin-cd-marcos`

Conflitos resolvidos juntando as duas mudanças:

- `app/narrator.py`: ficaram as regras novas de CD no prompt do árbitro (a CD mede a situação, não a
  ficha; escala com exemplos), o progresso real do turno para os marcos e o "ferimento sem PV perdido"
  da base, agora dentro do validador único da reescrita deste trabalho.
- `app/engine/resolve.py` (falha repetida): ficou o texto da base ("Nada novo acontece neste turno: sem
  dano e sem mudança de PV", sem a mesa) com a marca `semRodada` daqui, para o inimigo não agir num
  turno que só repete a falha.
- Fugir e negociar usam a CD nova da base: "médio" é 13 para todos, sem descer para 10.
- Versões dos estáticos acima das duas branches: `app.js?v=97`, `gravura.css?v=101` (todas as
  páginas), `aviso.js?v=3`. O teste da base que fixava `app.js?v=95` e `gravura.css?v=100` passou a
  aceitar versões iguais ou maiores.

---

# Ajustes de bugs da versão 97

Branch `ajustes-bugs-v97`, criada da `main` em `3dc3a22` (PRs #29 e #30 já mesclados). Suíte antes de
mexer: **1069 testes passando**. Decisões de regra em [DECISOES.md](DECISOES.md), seção "Bugs da versão 97".

## Passo 0 — onde nasce cada bug (antes de mexer)

### 1. Ação repetida trava

- **Onde:** `app/engine/resolve.py`, `_resolve_action`, logo no começo: `if _repeat_failure(world, action)`.
  `_repeat_failure` só compara o texto com `ultimaAcao` e vê se `ultimaRolagem.resultado == "falha"`.
- **Causa:** o atalho roda **antes** de tudo: antes do teste contra a morte e antes da rodada dos inimigos.
  Devolve a resolução anterior com `semRodada = True`, e `combate_vivo.pressao_do_inimigo` não faz o
  inimigo agir quando vê `semRodada`. Resultado:
  - **a 0 PV**: `_death_save` grava `ultimaRolagem` (falha quando o d20 < 10) mas **não** troca
    `ultimaAcao`. Se o herói caiu depois de uma ação que falhou e o jogador repete o texto, ou se o teste
    contra a morte falhou e ele repete "continuo lutando", sai "A situação não mudou…" e o teste contra a
    morte nunca é rolado. O herói fica a 0 PV para sempre;
  - **em combate**: errar um ataque e repetir "ataco o guardião" não abre rodada; o inimigo não age e a
    luta empaca.

### 2. Marco sem teste

- **Onde:** `app/story.py`, `validate_narrator_patch`, no laço do marco do tipo `final` e no bloco do
  `objetivoStatus = concluida`.
- **Causa:** o marco narrativo já exigia progresso real (`avancou`), mas o marco **final** ("Destino da
  caixa decidido") só exigia que os outros marcos estivessem cumpridos. Se a IA mandasse
  `marcos.escolhaFinal` (ou encerrasse a história), qualquer ação depois do Guardião completava o marco,
  inclusive "desligo o mecanismo da lanterna", que nem fala da caixa.
- **Ação perigosa sem teste:** `_force_risky` (`resolve.py`) só força teste quando o árbitro devolve
  `tipo: nenhum` **e** o texto tem verbo de ataque/técnica/furtividade/influência ou "saltar/escalar/
  arrombar/forçar" com perigo. Mexer num mecanismo que solta faíscas não entra em nenhum desses, e
  `testes.PERIGO_WORDS` não conhece "faísca", "elétrico", "choque" nem "explosão".

### 3. Dica da poção

- **Onde:** `static/tutorial.js`, `GATILHOS.pocao` e `proximaDica`.
- **Causa:** o gatilho só olha a vida (`vida * 2 <= vidaMax`), nunca a mochila; e `proximaDica` não sabe
  se a missão acabou, então depois da Derrota/Vitória a dica ainda pode aparecer (o mundo final continua
  com vida baixa ou 1 PV).
- **Poção inicial:** a criação (`app/factory.py`, `criar_personagem`) monta a mochila só com o pertence,
  o kit da classe e o item do arquétipo. Nenhum herói novo nasce com Poção de Cura; a do farol só vem
  ao superar o Guardião (`RECOMPENSA_GUARDIAO`). O tutorial ensina a beber uma poção que o herói não tem.

### 4. Texto da técnica do Rancor

- **Onde:** `app/engine/resolve.py`, `_technique`, linhas do ataque de técnica:
  `"✨ Técnica ({rotulo}, {pe}, CD {dc}): {used} + {bonus} = {total} vs CA {ac}"` e o sufixo
  `" · teto CD {dc}"`.
- **Causa:** a CD de técnica (`technique_dc`) só vale para salvaguarda do alvo, mas a linha do **ataque**
  também a imprime. Com Rancor (ataque psíquico) a linha diz "CD 10" e logo depois "vs CA 12": parece que
  a técnica rola contra a CD. As técnicas de salvaguarda (condição, área) estão certas. Na mesa de dados,
  `dados.resumo_mecanico` marca `alvo: "CA"` para todo `tipo: tecnica`; só não aparece errado porque o
  resumo de técnica de condição tem `efeito` e esconde a conta.

### 5. Vida na API após a Derrota

- **Onde:** `app/engine/resolve.py`, `_resolve_collapse` (3 falhas contra a morte em missão) põe
  `world["vida"] = 1` e marca `derrota`; `ensure_defeated` (chamado no próximo POST de turno) põe
  `vida = 0`. Nenhum dos dois devolve a vida cheia.
- **Causa:** a tela (cartão da cidade, `_character_cards`) ignora missão encerrada e mostra a vida
  máxima da ficha, mas o mundo salvo da missão fica com 1 PV (ou 0). `GET /api/sagas` e
  `GET /api/sagas/{id}` devolvem esse 1. Abandonar já usa `restaurar_vida`; a derrota não.

### 6. Boas-vindas no lobby

- **Onde:** não existe. O lobby (`static/index.html`, `#lobby`) só tem o vazio "Nenhum herói no
  registro"; as dicas existentes são dentro da missão (`app/tutorial.py`).

### 7. Heróis presos em 0 PV no painel

- **Onde o painel conta:** `app/admin_store.py`, `admin_missoes_em_andamento` (missão não encerrada,
  `vida <= 0` aparece em vermelho).
- **Se eles voltam sozinhos com as regras novas:** simulei os estados antigos possíveis em
  `tests/test_bugs_v97.py` (estável com o Guardião de pé; não estável com testes pela metade; Implacável;
  caído com a última ação repetida). Com as regras da PR #28 em diante, todos voltam pela janela "Seu
  herói está caído" (Continuar → teste contra a morte ou levantar; Abandonar → cidade com vida cheia),
  **exceto** o caso do bug 1: caído com a mesma ação que falhou antes; aí a ação repetida nunca rolava o
  teste. Com o item 1 corrigido esse caso também destrava. Mesa em grupo e duelo seguem o fluxo próprio
  (não são "presos" do painel solo).
- **Não vi os dados reais.** O banco de produção (e o `data/rpg.sqlite` local) não está acessível daqui,
  e não pedi acesso. A lista de contas sai do script de leitura descrito no item 7 abaixo.

## O que mudou, item por item

1. **Ação repetida** (`resolve.py`): "A situação não mudou" só fora de combate e com o herói de pé, agora
   com a linha "Tente algo diferente" (três caminhos). A 0 PV, qualquer ação rola o teste contra a morte;
   em combate a ação repetida rola de novo e o inimigo age. Dois testes antigos que garantiam o
   comportamento velho foram ajustados (um passou a valer fora de combate).
2. **Marco** (`story.py`, `testes.py`): o marco final só avança com teste vencido, inimigo caído/superado
   ou decisão explícita do jogador citando o objeto ("entrego a caixa"). Mexer num mecanismo com faíscas,
   choque, veneno etc. (no texto ou avisado pelo narrador) vira teste de Prestidigitação.
3. **Poção** (`tutorial.js`, `equipment.py`, `factory.py`): dica só com Poção de Cura na mochila; nenhuma
   dica depois da Derrota/Vitória/abandono; herói novo nasce com 1 Poção de Cura (`tutorial.js?v=2`).
4. **Técnicas** (`resolve.py`, `dados.py`): ataque de técnica mostra "ataque X + Y = Z contra CA N"; CD só
   nas técnicas de salvaguarda (condição e área). Conferido em todas as técnicas com rolagem do catálogo.
5. **Derrota** (`resolve.py`): grava vida cheia; derrotas antigas com 1 PV se corrigem quando o servidor as
   toca. `GET /api/sagas`, `GET /api/sagas/{id}` e o cartão do herói mostram o mesmo número.
6. **Boas-vindas** (`index.html`, `app.js?v=98`, `gravura.css?v=102`, `factory.py`, `db.py`): quadro no
   topo do lobby para conta sem missão encerrada; some ao fechar (salvo na conta) ou quando a 1ª missão
   termina. Prints em `bugs-v97/boas-vindas-lobby-390.png` e `-1280.png` (pasta do projeto).
7. **Presos em 0 PV** (`app/destravar.py`, `scripts/destravar_presos.py`): diagnóstico só-leitura e
   migração segura, **não aplicada**. Detalhes abaixo.

### Item 7: quem seria afetado

Não consegui ver os dados reais: o banco de produção não está neste ambiente e não pedi acesso ao
`data/rpg.sqlite` da sua máquina. Para listar as contas (sem gravar nada, o banco abre só para leitura):

```
python scripts/destravar_presos.py data/rpg.sqlite
```

Cada linha sai como `conta / herói / missão (id): 0/12 PV, em luta -> volta sozinho` ou
`-> PRECISA DESTRAVAR`. Pela simulação dos estados antigos conhecidos, os 5 do painel devem aparecer como
"volta sozinho" com esta branch no ar (entrar na missão → "Seu herói está caído" → Continuar). Se algum
aparecer como "PRECISA DESTRAVAR", `--aplicar` destrava só esse(s): missão encerrada como abandonada, sem
recompensa, vida cheia e mochila da missão devolvida; nada mais da conta muda. Faça backup antes.

## Testes

- Suíte Python inteira: **1129 passando** (eram 1069; +60 em `tests/test_bugs_v97.py`).
- Testes de JS (`node --test tests/js/*.test.mjs`): **137 passando** (+2 do tutorial).
- Pedidos explícitos cobertos: 3 sucessos contra a morte → volta com 1 PV
  (`test_tres_sucessos_contra_a_morte_voltam_com_1_pv`); ação repetida a 0 PV ainda rola teste contra a
  morte (`test_acao_repetida_a_0_pv_ainda_rola_teste_contra_a_morte`); ação repetida em combate → inimigo
  age (`test_acao_repetida_em_combate_inimigo_age` e a versão com teste de perícia).
- Conferi que os testes do item 1 falham no código antigo (5 de 6 falhavam antes da correção).

## O que ficou de fora

- **Rodar o item 7 em dados reais**: não rodei nada contra o banco de verdade, como pedido.
- **Decisão explícita por palavras**: o marco final reconhece o objeto pelo rótulo do marco. Um jogador que
  decide sem citar o objeto ("entrego para ela") não completa o marco por decisão; completa com o teste ou
  quando o narrador o levar a citar. Preferi errar para o lado de não dar marco de graça.
- **Mesa em grupo e duelo**: a ação repetida em grupo segue o fluxo próprio da mesa (não mexi).
- Sem deploy, sem PR e sem merge. Não mexi em three.js, `.env` nem `data/rpg.sqlite`.
