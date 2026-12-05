# Amigos e saguão do grupo (branch `lobby-amigos`)

Branch `lobby-amigos`, a partir da `main` (2c49284, com o PR 36). As decisões tomadas sem a Sasa estão no
topo do [DECISOES.md](DECISOES.md). O relatório dos ajustes anteriores continua abaixo desta seção.

## Passo 0 — como o grupo funciona hoje (antes de mexer)

**Arquivos**: `app/grupo.py` (serviço e rotas), `app/grupo_historias.py` (histórias exclusivas do modo),
`static/grupo.js` (aba Campanha e mesa ao vivo), `tests/test_grupo.py`.

**Tabelas** (criadas pelo próprio `GrupoService`):
- `grupos`: `id`, `host_user_id`, `script_id`, `state` (`lobby` → `ativo` → `encerrado`, ou `cancelado`),
  `round`, `ato`, `world_json`, `dados_json`, `rolagens_json`, `resultado`, `created_at`, `updated_at`.
- `grupo_membros`: um assento (0 a 5) por conta, `character_id` e `state` (`convidado`, `aceito`,
  `recusado`, `saiu`).
- `grupo_acoes`: a ação de cada um na rodada, `pronto` e o `turno_dia` gasto da cota.
- `grupo_mensagens`: a crônica da mesa (jogador, narrador, sistema).

**Fluxo**:
1. `POST /api/grupos` cria a mesa em `lobby` com o anfitrião no assento 0 e **exige pelo menos um
   convidado por nome**. Máximo de 3 mesas em lobby por conta. Nome inexistente devolve a mensagem neutra
   `CONVITE_NEUTRO` (não revela se a conta existe).
2. `POST /api/grupos/{id}/convidar` (só anfitrião, só em lobby) põe a pessoa no primeiro assento livre.
3. `POST /api/grupos/{id}/aceitar` com `personagemId`: o convidado escolhe o herói. Convite vence em 48 h.
4. `POST /api/grupos/{id}/iniciar` (só anfitrião): precisa de 2+ `aceito`; quem ainda era `convidado`
   vira `recusado`; monta o mundo do ato 1 e pede a abertura ao narrador.
5. Rodada: `POST /acao` com `pronto` gasta 1 turno da cota de quem marcou (devolvido ao desmarcar ou se a
   rodada falhar). Quando todos os vivos estão prontos (ou o anfitrião usa `/narrar`), `_narrar` resolve
   cada ação no motor e faz **uma** narração da rodada inteira (árbitro + narrador uma vez por rodada,
   não por jogador).
6. `POST /sair`: anfitrião em lobby cancela a mesa; os outros saem (`saiu`/`recusado`) e o turno pronto
   volta.
7. A tela (`grupo.js`) consulta `GET /api/grupos/{id}` a cada 3 s. Na aba Campanha, `GET /api/grupos`
   lista as mesas e o contador da aba só atualiza quando a aba é aberta.

**Presença** (`app/presenca.py`): só em memória, sinal a cada ~30 s com a tela atual (`cidade`,
`aventura`, `grupo`...). Online = sinal nos últimos 120 s. Usada só pelo painel ADM ("Jogando agora").

**O que não existe hoje**: amizade, bloqueio, código de convite, chat de sala, remover alguém, passar o
anfitrião, fechar sala parada, aviso de campanha rolando ao abrir o jogo.

## Onde os amigos e o saguão se encaixam

- **Amigos** num módulo novo, `app/amigos.py` (tabelas próprias: pedidos, amizades, bloqueios e um registro
  de envios para o limite por hora). Usa a presença que já existe para o status, e o `GrupoService` para
  saber quem está em campanha e quem jogou junto.
- **Saguão = a mesa em `lobby` que já existe.** Não há tabela nova de "sala": a sala é o grupo antes de
  começar. Entra o que falta em cima das rotas `/api/grupos`: criar sem convidado, remover, passar o
  anfitrião, trocar o herói, código de 6 letras, chat (tabela `grupo_chat`, últimas 50), fechar por 30 min
  sem atividade. "Começar campanha" continua sendo `POST /api/grupos/{id}/iniciar`.
- **Bloqueio** entra no convite do grupo: o `convidar` e o `criar` consultam os amigos antes de convidar
  (mesma mensagem neutra de hoje).
- **Rodada, cota e narração não mudam**: nada novo toca `acao`, `_narrar`, `_rodada_completa` ou a cota.

## O que mudou

**Servidor**
- `app/amigos.py` (novo): pedidos (`/api/amigos/pedidos`, `/aceitar`, `/recusar`, `/cancelar`), `desfazer`,
  `bloquear`, `desbloquear`, lista (`GET /api/amigos`, com herói principal, status, pedidos, bloqueados e
  "jogaram com você") e aviso (`GET /api/amigos/avisos`: pedidos, convites e campanha rodando).
  Tabelas: `amizade_pedidos`, `amizades`, `amizade_bloqueios`, `amizade_envios`.
- `app/grupo.py`: sala abre sem convidado; bloqueio barra convite; novas rotas `/remover`, `/anfitriao`,
  `/heroi`, `/codigo`, `/chat` e `POST /api/grupos/entrar-codigo`; tabela `grupo_chat` (últimas 50);
  colunas `codigo` e `codigo_expira`; sala parada fecha em 30 min; `ver` traz assentos, `relacao` de cada
  jogador, código (só para o anfitrião) e chat. **`acao`, `_narrar`, `_rodada_completa` e a cota não
  mudaram.**
- `app/admin.py`: `contadores` ganha `amizades`, `pedidosPendentes`, `salasAbertas`, `campanhasGrupo`.
- `app/presenca.py`: tela `lobby-amigos`.

**Tela**
- Aba **Amigos** no lobby (6ª aba; no celular a barra de baixo virou 6 colunas, rótulos no piso de 12 px):
  adicionar por nome, entrar numa sala pelo código, pedidos recebidos/enviados, lista com status e herói,
  "Jogaram com você", bloqueados, estado vazio amigável. Contador discreto na aba.
- **Sala de espera** dentro da mesa em lobby: 6 assentos com herói e Pronto/Escolhendo, escolha/troca de
  herói, remover e passar anfitrião, "Começar campanha" (só anfitrião, liberado com 2+ prontos), convidar
  amigos com 1 clique (online primeiro) ou pelo nome, código com "Copiar convite" e "Mandar no WhatsApp",
  chat da sala, "Fechar a sala".
- Lobby: faixa "Sua campanha em grupo está rolando" com "Voltar para a mesa".
- Fim da campanha: "Adicionar amigo" para quem jogou junto.
- Painel ADM: 4 contadores novos.
- Capturas em `lobby-amigos/` nos arquivos do projeto (390, 360 e 1280 px).

**Testes**: `tests/test_amigos.py` (13) e `tests/test_saguao.py` (12) novos; 2 testes antigos atualizados
(a sala agora abre sem convidado; a lista de abas tem Amigos). Suíte completa: **1279 passaram** (antes: 1254).
O teste de regras do grupo confere que a rodada continua com 1 narração e o árbitro de cada ação, e que a
cota gasta 1 turno por ação pronta.

## O que ficou de fora

- Notificação push (pedido explícito: só contador).
- Chat com links clicáveis, emojis especiais ou imagens.
- Status "Em duelo" separado (aparece como Online).
- Convite de amigo para campanha já começada (a regra do grupo continua: só entra na sala).
- Teste no celular de verdade: as telas foram conferidas no Chrome sem interface em 360, 390 e 1280 px.
- Merge e deploy: esperando o "pode subir".

---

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

---

# Ajustes de turno da versão 98

Branch `ajustes-turno-v98`, criada da `main` em `3d55fb8` (PRs #29, #30 e #31 já mesclados). Suíte antes
de mexer: **1129 testes passando**. Decisões de regra em [DECISOES.md](DECISOES.md), seção "Ajustes de turno
da versão 98".

## Passo 0 — onde nasce cada item (antes de mexer)

### 1. "O narrador se perdeu" depois de ataque já resolvido

- **Onde:** `app/narrator.py`, `Narrator.play`: o motor (`resolve_action`) roda, a rolagem é gravada
  (`save_roll`) e travada (`lock_roll`), o evento `dados` vai para a tela (o cartão mostra acerto e dano) e
  **só depois** a IA escreve a prosa. Se `self._stream(...)` levanta `NarratorUnavailable` (o prazo/tentativas
  da PR #30 em `app/llm.py`, mensagem `NARRADOR_PERDIDO`), o turno devolve 503 e **nada é gravado** (mundo,
  PV, mensagens); o turno do dia é devolvido. O mesmo para cena vazia ("O narrador não devolveu uma cena").
- **Causa:** a mecânica já estava decidida e exibida, mas o turno inteiro dependia da prosa da IA. O dano
  não duplicava (reenviar a mesma frase reusava a rolagem gravada), mas o jogador via o acerto e depois "se
  perdeu", e precisava reenviar a mesma frase exata para o resultado valer.

### 2. Dados já rolados travam o turno

- **Onde:** `app/narrator.py`, `Narrator.play`, bloco `if pending and pending["turn_key"] != key` →
  erro 409 `rolagem_pendente`; a tela (`static/app.js`, `lerEventos`) devolvia a frase antiga ao campo.
- **Causa:** a trava (`pending_rolls`) nasce quando os dados rolam e só sai quando o turno é gravado. Se o
  turno não grava (item 1, ou a conexão cai entre os dados e a prosa), **qualquer** outra frase recebe 409
  até o jogador reenviar exatamente a anterior. Não havia caminho para fechar o turno pendente.
- **Achado extra:** quando a conexão caía no meio, o turno do dia só era devolvido quando o coletor de lixo
  fechasse o gerador (o `finally` do turno não rodava na hora).

### 3. Ação repetida fora de combate

- **Onde:** `app/engine/resolve.py`, `_resolve_action` → `_repeat_failure` e `alternativas_para_repeticao`.
- **Situação após a PR #31:** a repetição de uma falha fora de combate já não travava e já mostrava uma
  linha "Tente algo diferente", mas (a) as alternativas eram genéricas ("outra perícia", "algo da mochila"),
  sem nada da cena; (b) não havia botões; (c) a IA ainda era chamada e escrevia uma cena longa para "nada
  mudou", gastando turno e tempo.

### 4. Texto da técnica do Rancor

- **Onde:** `app/engine/resolve.py`, `_technique`; `app/engine/dados.py`, `resumo_mecanico`;
  `app/techniques.py`, `regra`; `static/tecnicas.js`, `quadroRegra`.
- **Situação após a PR #31:** já correto. Ataque de técnica (incluindo Toque do Rancor) mostra "ataque X + Y
  = Z contra CA N"; só condição/área (salvaguarda) mostram "CD N"; a mesa marca `alvo: "CA"`. Única sobra:
  o quadro da técnica no hub dizia "+5 vs CA" (agora "contra a CA"). Mensagens antigas já gravadas no log
  de missões (antes da v97) continuam com o texto velho; não reescrevi histórico.

### 5. Estabilidade

- **Logs do servidor:** não tenho acesso ao Easypanel nem aos logs de produção daqui; não vi as quedas reais.
  Inspecionei o código:
  - **Timeouts de IA:** ok. Cada chamada tem prazo (`LLM_CALL_SECONDS` 20 s, 1º token 15 s, orçamento
    `LLM_TURN_BUDGET_SECONDS` 45 s), a moderação por webhook tem 2 s, e o Mercado Pago roda em
    `asyncio.to_thread` com 10 s. Nenhuma chamada de rede síncrona dentro do loop do servidor.
  - **Keep-alive (causa provável no app):** `app/main.py` chamava `uvicorn.run` sem `timeout_keep_alive`:
    o padrão do uvicorn é **5 s**. O proxy do Easypanel (Traefik) mantém conexões ociosas com o app por mais
    tempo e as reaproveita; quando o app já fechou a dele, a requisição cai com 502 / "connection reset"
    (no navegador aparece como queda de conexão).
  - **Stream sem bytes:** o turno é um SSE; entre o "pensando" e o primeiro texto a IA pode ficar 15–45 s
    sem mandar nada. Proxies e redes móveis cortam conexões ociosas assim.
  - **Um processo só:** o app roda 1 worker uvicorn com SQLite síncrono no loop (60–100 ms por turno, medido
    na v97). Não trava, mas um pico de muitos turnos ao mesmo tempo enfileira. Não mudei (SQLite com vários
    workers pede outro cuidado).

## O que mudou, item por item

1. **Narração de reserva** (`narrator.py`, `memory.py`): IA falhou ou devolveu vazio **com dados rolados** →
   o turno grava com uma frase curta do resultado do motor (`memoria.narrativa_de_reserva`: acerto e dano no
   inimigo, queda, erro, teste, PV perdidos) mais as linhas de mecânica; `done` traz `narracaoReserva: true`.
   Sem dados rolados, o erro de antes continua. **Não duplica**: a tela manda `idTurno` por envio
   (`app.js`, `idDoEnvio`); o mesmo id volta igual em reenvios da mesma frase depois de falha, e o servidor
   devolve o turno já gravado (`repetido: true`) sem rolar nada (`world.ultimoIdTurno`).
2. **Turno pendente fecha sozinho** (`narrator.py`): o corpo do turno virou `Narrator._turno`. Com dados
   pendentes e outra frase, `play` primeiro roda `_turno(reserva=True, cobrar=False)` para a ação antiga
   (mesma rolagem gravada, sem IA, sem gastar turno), manda o evento `fechado` e depois roda a ação nova.
   A tela põe o turno fechado no log antes do atual. Os turnos internos rodam com `aclosing`: conexão caída
   devolve o turno do dia na hora. `app.js?v=99`.
3. **Ação repetida** (`resolve.py`, `narrator.py`, `app.js`): `opcoes_de_repeticao` monta 2–3 opções da cena
   (NPC presente, objeto no lugar ou na mão, última pista; completa com "Tentar de outro jeito (não X)" e
   "Observar melhor"), gravadas em `mundo.opcoesRepeticao` só naquele turno. A resposta é curta e fixa, sem IA
   e sem gastar turno; as opções viram os botões de ideias da aventura (só preenchem o campo).
4. **Técnicas** (`tecnicas.js?v=3`): quadro "contra a CA". Testes novos travam o Toque do Rancor em acerto e
   erro e a regra de todas as técnicas (ataque sem CD, salvaguarda com CD).
5. **Estabilidade** (`main.py`, `config.py`, `factory.py`): `timeout_keep_alive` 75 s (`KEEP_ALIVE_SECONDS`) e
   ": ping" no SSE a cada 15 s enquanto o próximo evento não chega (`SSE_PING_SECONDS`, 0 desliga). O leitor
   da tela já ignora blocos sem `event:`.

### Item 5: o que conferir no Easypanel

- **Logs do serviço** (Easypanel → app → Logs) perto dos horários das quedas: procurar `narrador falhou`
  (vem com `provedor`, `modelo`, `causa`), `turno saga=… total=` acima de 45 s, `Traceback`, e linhas do
  uvicorn como `Invalid HTTP request` ou reinícios do container (OOM). Se aparecer `SSL`/`UNEXPECTED_EOF`
  nas linhas `narrador falhou`, a queda é na chamada à IA (provedor), não no jogador; o item 1 já cobre.
- **Proxy (Traefik):** confirmar que não há timeout de resposta curto para o domínio (precisa aguentar um
  turno de até ~60 s com o stream aberto) e que o buffering está desligado para `text/event-stream` (o app já
  manda `X-Accel-Buffering: no`). Se o Easypanel deixar ajustar, idle timeout do upstream **acima de 75 s**
  não é necessário: o app agora segura a conexão mais tempo que o proxy.
- **Certificado:** se as quedas "SSL" forem no navegador (ERR_SSL_PROTOCOL_ERROR / ERR_CONNECTION_CLOSED),
  conferir a renovação do Let's Encrypt no Easypanel (Domains) e se o domínio aponta só para este serviço.
- **Recursos:** memória/CPU do container no momento das quedas; um reinício derruba todos os streams abertos.
- **Deploy:** cada deploy reinicia o app e corta turnos em andamento; com esta branch, o turno cortado depois
  dos dados fecha sozinho na próxima ação (item 2).

## Testes

- Suíte Python inteira: **1151 passando** (eram 1129; +22 em `tests/test_ajustes_turno_v98.py`).
- Testes de JS (`node --test tests/js/*.test.mjs`): **137 passando** (sem mudança).
- Pedidos explícitos: narração falha após dano → dano aplicado uma vez só, e reenviar não aplica de novo
  (`test_narracao_falha_apos_dano_aplica_o_dano_uma_vez_so`); dado rolado + nova ação → turno não trava
  (`test_dado_rolado_e_nova_acao_o_turno_nao_trava`).
- Testes antigos ajustados ao comportamento novo: `test_narrador_perdido_*` (agora um sem dados → 503 e um com
  dados → reserva), `test_reescrever_a_acao_nao_rerrola` (outra frase fecha o pendente com os mesmos dados em
  vez de 409) e a checagem de versão do `app.js` em `test_bugs_v97.py` (aceita v98 ou mais nova).
- Rodei os testes novos de combate 25 vezes seguidas (o id da saga muda a semente): estáveis.

## O que ficou de fora

- **Logs reais do servidor**: sem acesso daqui; o item 5 corrige o que é do app e lista o que conferir.
- **Mesa em grupo e duelo**: seguem o fluxo próprio (`grupo.py`, `pvp.py`); não mexi.
- **Commits dos itens 1 e 2** saíram juntos no servidor: os dois mudam o mesmo trecho de `Narrator.play`
  (o turno virou `_turno` para poder fechar o pendente e usar a reserva).
- **Histórico antigo** com "CD … vs CA" no texto do ataque (antes da v97) não foi reescrito.
- Sem deploy, sem PR e sem merge. Não mexi em three.js, `.env` nem `data/rpg.sqlite`.

---

# Ajustes do narrador da versão 99

Branch `ajustes-narrador-v99`, criada da `main` em `81cc858` (PR #33 já mesclado). Suíte antes de mexer:
**1153 testes passando**. Decisões de regra em [DECISOES.md](DECISOES.md), seção "Ajustes do narrador da
versão 99".

## Passo 0 — onde nasce cada item (antes de mexer)

Não tenho acesso aos logs de produção. Para achar o tipo exato de cada erro, montei uma reprodução com as
peças de verdade: o app inteiro (uvicorn + `create_app`), o `LiteLLMGateway` e o **LiteLLM 1.111 de verdade**,
falando com um **Gemini falso local** (servidor aiohttp que responde no formato do
`streamGenerateContent`), com os turnos enviados pelo **SSE**, como o navegador faz. O Gemini falso sabe
responder normal, com 429 (cota), 503 (sobrecarga), JSON dentro de bloco ```` ```json ````, stream cortado no
meio e primeiro token lento.

### 1. "O narrador se perdeu" em ~metade dos turnos

- **Onde nasce:** `app/llm.py`, `LiteLLMGateway._stream_live` (modo ao vivo da PR #30). O turno chama a IA
  duas vezes por esse caminho: o **árbitro** (`expect="json"`, `narrator.py` → `_gather`) e o **narrador**
  (`expect="prose"`). Cada um tem 2 tentativas; se as duas falham, sai `NARRADOR_PERDIDO`
  ("O narrador se perdeu…"). O árbitro falhando também mostra essa mesma frase.
- **O que a reprodução mostrou (tipo exato de cada caso):**

  | caso do provedor | o que acontecia | tempo até o erro |
  |---|---|---|
  | **429 (cota/RPM do Gemini grátis)** | 2 tentativas **coladas, sem nenhuma espera**: a 2ª bate na mesma cota e também leva 429 | **0,6 s** local (2–4 s com a rede real) |
  | 503 (sobrecarga) | igual ao 429 | 0,6 s local |
  | **1º token depois de 8 s** (`LLM_FIRST_TOKEN_LIVE_SECONDS=8`) | a 1ª tentativa é derrubada aos 8 s; a 2ª, no modelo reserva, costuma levar 429/sobrecarga na hora | **8–10 s** |
  | JSON do árbitro em bloco ```` ```json ```` ou com texto em volta | `_usable` exigia `json.loads` do texto inteiro e jogava fora uma resposta que `parse_intent` sabia ler | 2–4 s |
  | stream cortado no meio | aceito calado: a prosa saía truncada, sem `<estado>`, e nada ia para o log | — |
  | SSE com `: ping` (PR #33) e id do envio | **sem efeito**: 5 turnos seguidos com ping a cada 0,5 s e geração lenta, todos certos | — |

- **Causa (as duas faixas de tempo que a Sasa viu):**
  - **2–4 s:** erro imediato do provedor, **429 de cota** (ou 503), repetido na hora sem espera. O Gemini do
    pool grátis tem limite de pedidos por minuto **por chave**, e todas as contas do jogo usam a mesma chave:
    cada turno faz 2 chamadas (árbitro + narrador), cada falha vira mais 1 chamada imediata, e o jogador que
    reenvia na hora faz mais 2. Por isso o erro aparecia em rajadas ("5 vezes seguidas") e em todas as contas.
  - **8–10 s:** o prazo de **8 s para o primeiro token** no modo ao vivo é curto para o Gemini 3.x
    Flash-Lite com prompt grande (o turno normal leva 11–24 s; o "pensamento" do modelo não conta como
    texto). A 2ª tentativa vai para o modelo reserva e, com a cota já apertada, cai rápido.
  - **Agravante:** o prazo de **20 s por chamada** cortava a narração no meio quando ela passava de 20 s
    contando do pedido (o stream simplesmente parava, sem erro).
  - **Por que piorou da v98 para a v99:** no código, a PR #33 não mudou nada no caminho da IA (comparei
    `app/llm.py`, `narrator.py` e `factory.py` entre `c6e877e` e `81cc858`; o ping e o id do envio foram
    testados acima e não quebram o turno). O que muda é a **carga**: com mais jogadores na mesma chave, o
    caminho sem espera transforma qualquer 429 em falha certa. Sem os logs de produção não consigo
    confirmar a proporção exata entre 429 e timeout; por isso o log novo grava o motivo de cada tentativa.
- **Log antes:** `narrador ao vivo falhou tentativa=1 modelo=… tipo=VertexAIError`: sem status HTTP, sem
  tempo e sem dizer se era cota, timeout ou formato.

### 2. Ação repetida fora de combate sem alternativas

- **Onde nasce:** `app/engine/resolve.py`, `_resolve_action` → `_repeat_failure`.
- **Causa:** a detecção da PR #33 só dispara quando (a) o texto é **idêntico** depois de minúsculas e acentos
  (um ponto final, uma vírgula ou um "de novo" a mais já não batem) **e** (b) a ação anterior foi um **teste
  que falhou**. No uso real, o que se repete fora de combate é ação **sem teste** ("olho em volta", "procuro
  pistas", "pergunto ao velho"), que o árbitro classifica como `nenhum`: `ultimaRolagem` fica vazia e a
  repetição nunca é reconhecida. Os testes da PR #33 montavam o mundo à mão com uma falha já gravada, por
  isso passavam. Além disso, o árbitro (IA) era chamado antes de o motor ver a repetição.

### 3. "Estabilizado" com só 1 sucesso

- **Onde nasce:** `app/engine/resolve.py`, `_death_save` e `format_locked`.
- **Causa:** a salvaguarda contra a morte com 10+ grava `rolagem.resultado = "sucesso"`, e o
  `RESULTADO_TRAVADO` que vai para o narrador leva só "sucesso", a linha do dado e `vida: 0`. Não leva o
  estado (sucessos/falhas/estável) nem diz que o herói **continua caído**. O narrador lê "sucesso" e
  escreve "desperta, estabilizado". Nenhum validador (`contradicts`, `memoria.validar`) olhava a morte.

### 4. Carregamento da página com 60 s

- **Onde:** os endpoints do carregamento (`/api/eu`, `/api/personagens`, `/api/sagas`, `/api/sagas/{id}`,
  `/api/personagens/{id}/cidade`) só leem o SQLite; nenhum chama a IA nem espera o `Gate` dos turnos.
  Medi com a reprodução: 5 GETs seguidos a cada 0,2 s **enquanto um turno espera a IA** → mediana 35 ms.
  Recarregar a página no meio de um turno (conexão cortada) também não deixou nada preso.
- **Causa encontrada:** no **primeiro turno depois de cada deploy/reinício**, `import litellm` acontece
  dentro da chamada (`_litellm_complete`), **no laço do servidor**: 2,6 s parado aqui (medido com
  `-X importtime`) e bem mais numa VPS pequena. Nesse intervalo, **nenhuma** requisição de ninguém é
  atendida (o pior GET da reprodução foi 2,5 s, sempre no 1º turno). Não reproduzi 60 s inteiros: o mais
  provável é esse congelamento somado a um reinício (deploy) com o proxy segurando a requisição até o
  tempo-limite dele (60 s). Não há lock longo no SQLite (cada operação pega o `RLock` e solta na hora, e
  o Mercado Pago roda em thread fora dele).

## O que mudou, item por item

### Item 1: falhas do narrador (`app/llm.py`, `app/narrator.py`, `app/config.py`)

- **Causa encontrada**: 429 de cota repetido sem espera (erros de 2–4 s) e 1º token limitado a 8 s
  (erros de 8–10 s); os dois somados ao corte da chamada aos 20 s e ao JSON do árbitro recusado por formato.
- **Prazos realistas**: 1º token 20 s, chamada 40 s, teto de 42 s por etapa (árbitro e narrador). O
  "pensando…" e o ping do SSE continuam.
- **429/503**: espera curta antes de tentar de novo (2 s, 4 s ou o Retry-After até 6 s no 429; 1,5 s no 503),
  passando ao modelo reserva; até 3 tentativas. 429 até o fim mostra a mensagem amigável de "muitas mesas".
  Timeout repete 1 vez só; chave inválida não repete; modelo inexistente pula para o próximo.
- **Formato**: o JSON do árbitro é lido com tolerância (bloco de código, texto em volta, vírgula sobrando).
  Resposta ilegível ou stream cortado: a nova tentativa vai **sem streaming**. Árbitro ilegível até o fim:
  o turno segue com a intenção tirada do texto do jogador (DECISOES.md). Narração cortada sem outra
  resposta: fica o pedaço que chegou.
- **Log**: cada tentativa que falha grava
  `narrador ao vivo falhou tentativa=1 provedor=Gemini modelo=… motivo=cota status=429 tempo=0.3s finish=-`;
  a espera grava `narrador espera 2.3s antes da tentativa 2 (motivo=cota)`; a falha final grava
  `motivo`, `status`, a lista de `tentativas` e o tempo total; a linha `turno saga=… fim=erro_…` ganhou
  `motivo=`. Motivos: `cota`, `servidor`, `timeout_1o_token`, `timeout`, `chave`, `modelo`, `json_invalido`,
  `sem_texto`, `stream_cortado`, `outro`. A chave é apagada do texto do erro (`redact`).
- **Streaming**: mantido. A reprodução mostrou que ele não quebra a resposta; quando um stream vem cortado
  ou ilegível, a tentativa seguinte já vai sem streaming.

**Antes e depois** (38 turnos + abertura pelo SSE, app e LiteLLM de verdade, Gemini falso com **20% de 429 e
15% de respostas com 1º token em 9,5 s**, mesma semente; `main` em `81cc858` × esta branch):

| | antes (v99 em produção) | depois |
|---|---|---|
| "O narrador se perdeu" | **11 de 39 (28%)** | **0 de 39** |
| tempo dos erros | 0,6–2 s (429), 8,3–9,8 s (1º token), 16 s | — |
| tempo do turno (mediana / máx.) | 4,0 s / 16 s | 6,4 s / 23 s |

Os tempos dos erros "antes" batem com o que a Sasa viu (2–4 s e 8–10 s). Com 20% de erro aleatório por
chamada, o teste `test_com_20_por_cento_de_erros_do_provedor_menos_de_5_por_cento_dos_turnos_falham` fica
abaixo de 5% (meta). Se a cota do Gemini estiver estourada por vários minutos seguidos, nenhuma espera
curta resolve: aí o jogador vê a mensagem de "muitas mesas" e o log mostra `motivo=cota`.

### Item 2: ação repetida (`app/engine/resolve.py`, `app/narrator.py`)

- `acao_repetida` compara o texto normalizado (acentos, pontuação, "de novo", ordem, uma palavra a mais,
  erro de digitação) e vale para ação que **falhou** e para ação **sem teste** (marcada em `ultimaSemTeste`
  quando o árbitro diz "nenhum" e o motor só narra; antes esse caminho nem gravava `ultimaAcao`. Protegida
  contra o patch da IA). Sucesso, seguir adiante, combate, 0 PV e
  itens/técnicas seguem como antes.
- Na repetição, o árbitro (IA) nem é chamado: resposta curta, sem gastar turno, com 2–3 sugestões da cena
  em botões (os da v98, que a tela já mostrava). Texto livre continua livre.

### Item 3: salvaguarda contra a morte (`app/engine/resolve.py`, `app/memory.py`)

- O `RESULTADO_TRAVADO` leva `contraAMorte` com sucessos, falhas, estável, consciente e a regra do turno
  ("NÃO está estável: 1 de 3 sucessos…"). A rolagem ganha `contraMorte: true`.
- Validador `MORTE` em `memoria.validar`: herói a 0 PV não "estabiliza" com menos de 3 sucessos nem
  "desperta/abre os olhos/se levanta"; negações passam. Contradição → uma reescrita; se insistir, a cena
  segura diz que ele segue caído e quantos sucessos tem.

### Item 4: carregamento (`app/llm.py`, `app/factory.py`)

- O LiteLLM é importado numa **thread** no início do app (e no 1º turno, se ainda não foi). Medido: pior GET
  durante o 1º turno caiu de **2,5 s para 0,3 s** na reprodução.
- Logs novos para a próxima vez: `laço do servidor parado por N s` (vigia a cada 0,5 s) e
  `requisição lenta GET /api/… N s` (acima de 3 s, fora o turno).
- Teste: lobby, herói, sagas, missão salva, cidade, missões e saúde respondem em menos de 1 s com um turno
  pendurado na IA.

## Testes

- Suíte antes: 1153 passando. Depois: **1184 passando**, nenhuma falhando.
- Novo `tests/test_narrador_v99.py` (31 testes): 429 → espera e tenta no reserva, com log de motivo/status e
  sem a chave; 429 até o fim → mensagem amigável; 503; chave inválida não repete; timeout repete 1 vez;
  JSON em bloco de código; JSON ilegível → sem streaming; stream cortado → sem streaming e, sem outra
  resposta, o pedaço; meta de < 5% com 20% de erros; **timeout do narrador depois dos dados → reserva, dano
  uma vez só, reenvio não dói de novo**; 429 no árbitro pela rota SSE → mensagem amigável e nada gasto;
  árbitro ilegível → intenção do texto; **repetição pela rota SSE do front**; normalização do texto;
  **1 sucesso → narrador recebe "não estável" e a prosa "desperta, estabilizada" é trocada**; 3 sucessos e
  20 natural; carregamento com a IA pendurada; LiteLLM fora do laço; log de requisição lenta.
- Ajustado: `test_padroes_do_narrador_mais_curto` fixava os prazos antigos (8 s/20 s), que eram a causa do
  item 1.

## O que ficou de fora

- **Logs de produção**: não tive acesso. A proporção real entre 429 e timeout na v99 vem da reprodução, não
  dos logs; depois do deploy, `grep "ao vivo falhou"` mostra o motivo de cada falha.
- **Cota do Gemini**: se a chave grátis estiver no limite por minutos seguidos, o jogo vai mostrar "muitas
  mesas". A saída de verdade é outra chave/provedor no pool (OpenRouter/Cloudflare já são suportados) ou a
  rota paga; não mexi no `.env`.
- **60 s inteiros**: não reproduzi. Achei e tirei o congelamento do 1º turno depois do deploy; os logs novos
  mostram se houver outro.
- **`.env` do Easypanel**: se tiver `LLM_FIRST_TOKEN_LIVE_SECONDS=8` ou `LLM_CALL_SECONDS=20`, eles vencem
  os padrões novos. Conferir antes de subir.
- Nada mudou no `static/` (as sugestões da repetição já tinham botões na v98), então não houve troca de `?v=`.
  three.js, vendor, `.env` e `data/rpg.sqlite` intocados.

### Atualização antes do merge

- **CI**: a `opentelemetry-api` 1.46, publicada hoje, muda `get_logger` e quebra o FastAPI 0.165 em toda
  requisição (a `main` também quebraria num build novo, inclusive o Docker do deploy). `requirements.txt`
  agora fixa `opentelemetry-api<1.46`.
- **Item 2**: um teste instável mostrou que a ação "sem teste" do motor (árbitro "nenhum") não gravava
  `ultimaAcao`; a repetição só pegava por acaso. Corrigido no ramo sem teste do motor, com teste direto.

---

# Ajustes de cota do narrador

Branch `ajustes-cota-narrador`, a partir da `main` (52d465b, merge da PR #34). Sem merge e sem deploy. `.env`,
`data/rpg.sqlite`, three.js e `static/vendor/` intocados. Decisões de regra em [DECISOES.md](DECISOES.md),
seção "Ajustes de cota do narrador".

## Passo 0 — onde nasce cada item e a causa (antes de mexer)

### 1. Cota do provedor derrubando turnos

- **Onde nasce**: `app/narrator.py` (`_turno`) e `app/llm.py` (`LiteLLMGateway._stream_live`).
- **Duas chamadas por turno, sempre**: o árbitro (JSON, `expect="json"`) e depois o narrador (prosa). O
  árbitro era chamado **até na abertura**, em que o motor ignora a intenção (`resolve_action` devolve
  `empty_resolution`), e a 0 PV, em que o motor faz o teste contra a morte sem olhar a intenção. Ação comum
  (escada, porta, conversar) também passava pelo árbitro só para ouvir "tipo nenhum". Quando um validador
  reclamava da cena, uma 3ª chamada (reescrita).
- **Prompt repetido**: o árbitro recebia a ficha e o mundo inteiros, que o narrador recebia de novo logo em
  seguida (~5.100 tokens de entrada por turno no total, medido abaixo).
- **Retentativas que gastam mais cota e tempo**: cada etapa tinha o próprio prazo de 42 s
  (`LLM_LIVE_BUDGET_SECONDS`) e até 3 tentativas. 429 esperava 2–6 s de backoff e tentava **o próximo
  modelo do Gemini, com a mesma chave**; o 1º token tinha 20 s (`LLM_FIRST_TOKEN_LIVE_SECONDS`) e o timeout
  repetia 1 vez. Sequência típica do "motivo" relatado: 429 → espera 2–6 s → reserva do Gemini lenta → 20 s
  sem texto → mais 20 s → fim da etapa. Só o árbitro já chegava a 42 s; árbitro + narrador, ~84 s no pior
  caso. É daí que vêm os 11–44 s até o erro ou a reserva.
- **Sem outro provedor na prática**: no `.env` atual só o Gemini tem chave (OpenRouter e Cloudflare vazios),
  então todas as reservas dividiam a mesma conta. O Groq e o Hugging Face não existiam no código.
- **Por que 17–35% falham**: cada turno pede 2–3 requisições (e cada retentativa mais uma) à mesma conta do
  plano grátis; com várias mesas no mesmo minuto o limite por minuto estoura, e a retentativa ainda soma
  pedidos. Não tive acesso aos logs de produção: a proporção vem do relato, a causa vem do código.

### 2. Chip que vaza a técnica

- **Onde nasce**: `app/engine/resolve.py`, `opcoes_de_repeticao`: o botão "outro" era montado como
  `"Tentar de outro jeito" + f" (não {rotulo})"`, com `rotulo` vindo de `ultimaRolagem.rotulo`, que é o rótulo
  interno da rolagem (ex.: "Toque do Rancor · Rancor"). A mesma lista vira a linha "Tente algo diferente: …".

### 3. Herói com 1 PV e "Inconsciente (Nr)"

- **Sem dano a 1 PV**: `app/engine/testes.py`, `limitar_dano_sem_aviso`. Dano de cenário sem aviso prévio
  era limitado a `vida - 1`. Com 1 PV isso dá **0 de dano, sempre**: o herói que voltou com 3 sucessos ficava
  imune a qualquer perigo não avisado ("Dano 0" + "você fica com 1 PV").
- **"Inconsciente (Nr)" alternando**: `parse_intent` aceitava `riscos.condicao_na_falha = "inconsciente"` do
  árbitro, e `_finish` aplica a condição de falha por 3 rodadas. Num herói de pé isso mostrava
  "Inconsciente (3r)", que caía a cada rodada e voltava na falha seguinte. Inconsciente só deveria existir a
  0 PV (o motor põe na queda e tira ao levantar).
- **Tela de Derrota**: o fluxo normal já mostra a tela pelo `done` (`mundo.derrota`). Mas quando o servidor
  responde que a missão já acabou (`409` com `derrotado` ou `missao_encerrada`, por exemplo depois de
  recarregar no meio), `static/app.js` só mostrava o texto do erro e o jogador ficava sem os botões
  Recomeçar / Voltar à cidade.

### 4. Cache do front

- **Onde nasce**: os `?v=` são escritos à mão em `static/index.html` (`app.js?v=99`), `admin.html`,
  `changelog.html` e dentro dos próprios JS/CSS (`app.js` importa `/static/mesa/mesa-jogo.js?v=18`,
  `colecao.js` importa `./mesa-jogo.js?v=18`). `CacheDosEstaticos` (`app/factory.py`) dá cache de **um ano,
  imutável** a qualquer URL com `?v=`. Deploy que muda o `app.js` sem subir o número → mesma URL → o
  navegador segue com o JS antigo.

## O que mudou, item por item

### 1. Cota do narrador

- **Chamada única** (`NARRADOR_CHAMADA_UNICA=1`, padrão; `app/narrador_unico.py`): a IA recebe o mesmo
  contexto do narrador e devolve um JSON com a classificação da ação (o que o árbitro devolvia) **e** a
  narração para cada resultado: `cena` (sem teste) ou `sucesso` e `falha`. O servidor valida a classificação
  (`parse_intent`), rola os dados e aplica dano/PV/CD/CA no motor, como antes; só então escolhe a narração
  que combina com o resultado. A IA nunca decide sucesso, número, dano, PV, item, XP nem morte.
- **Fallback seguro**: resposta única inválida (JSON ruim, faltando uma das narrações) ou resultado que
  nenhuma narração cobre (teste forçado pelo motor, teste contra a morte, queda a 0 PV, Derrota) → a
  decisão que deu para ler segue para o motor e a narração vem do narrador com o resultado travado, se ainda
  houver tempo no turno; senão, a narração de reserva.
- **Com `NARRADOR_CHAMADA_UNICA=0`**: volta às duas chamadas (árbitro + narrador), sem deploy de código.
- **Sem chamada de decisão**: abertura, ação repetida (já era v99), herói a 0 PV e ação sem risco (escada,
  porta, andar, conversar, perguntar, fora de combate e sem perigo no texto nem avisado). A ação sem risco
  vai direto à narração, com `max_tokens` curto (`NARRADOR_MAX_TOKENS_CURTA`, 400).
- **Menos tokens**: o prompt do árbitro (ficha + mundo repetidos) sumiu no modo único; `max_tokens` da
  resposta única 1100 e da narração curta 400. O histórico já é resumido (`NARRADOR_HISTORY_TOKENS`, 900).
- **Fila de provedores grátis** (`NARRADOR_PROVEDORES`; vazio = `gemini,groq,huggingface,openrouter,cloudflare`):
  Gemini principal (`LLM_GEMINI_MODEL`, hoje `gemini-3.5-flash-lite`) → reservas do Gemini com a mesma chave
  (`LLM_GEMINI_FALLBACK_MODEL`, o Flash-Lite 3.1 primeiro) → Groq (`openai/gpt-oss-120b`, `GROQ_API_KEY`) →
  Hugging Face Inference Providers (`HF_TOKEN`, `deepseek-ai/DeepSeek-V4.1-Flash:fastest`, pela API
  compatível com OpenAI em `router.huggingface.co/v1`) → OpenRouter `:free` (`OPENROUTER_API_KEY`) →
  Cloudflare (se configurado). Provedor sem chave fica fora da fila, sem erro. Mesmo prompt e mesmo formato
  para todos; a resposta de qualquer um passa pela mesma validação. Tudo pelo LiteLLM.
- **429 sem fazer o jogador esperar**: 429 (e 402 de crédito, 503, modelo inexistente, chave recusada,
  resposta ruim) passa **na hora** para o próximo da fila. Se todos derem 429, **no máximo 1** retentativa
  curta, respeitando o `Retry-After` (cabeçalho ou "retry in Ns" do Gemini) até
  `NARRADOR_RETRY_MAX_SEGUNDOS` (4 s); maior que isso, não espera.
- **Orçamento do turno** (`NARRADOR_ORCAMENTO_SEGUNDOS`, 20 s): um prazo só para todas as chamadas do turno.
  O provedor que demora a mandar o 1º texto tem o prazo do 1º token menos uma reserva
  (`NARRADOR_RESERVA_SEGUNDOS`, 6 s) para o próximo da fila; 2 provedores lentos encerram.
- **Tudo falhou**: se a ação tem teste reconhecível pelo texto (atacar, técnica, esconder, convencer,
  escalar), o motor resolve e o turno fecha com a **narração de reserva baseada no resultado** dentro do
  orçamento (~20 s, não 40). Sem teste (olhar, conversar), o jogador vê "Muitas mesas pedindo ao narrador
  agora…" e nada é gasto (turno, ação e vida).
- **Log por turno** (linha `turno saga=…`): `modo` (unica/duas), `chamadasIA` (pedidos do narrador),
  `tentativasIA`, `provedores` (provedor:motivo de cada tentativa), `respondeu` (modelo), `falhasIA`,
  `tokensApiEntrada`/`tokensApiSaida` (quando a API informa), `tokensUnica` (estimado), `motivo`, `tempoIA`
  e o tempo de cada etapa.
- **Painel ADM**: aba **Narrador hoje** com chamadas do dia por provedor, falhas por cota e por timeout
  (tabela `narrador_uso` no SQLite, por dia no fuso do jogo; `GET /api/admin/narrador`).

### 2. Chip

- O botão é só "Tentar de outro jeito", sem rótulo da rolagem.

### 3. 1 PV e Derrota

- Dano de cenário sem aviso só é limitado a 1 PV quando o herói **tem folga** (2 PV ou mais). Com 1 PV o
  dano vale normal: o herói cai a 0 PV de novo, os testes contra a morte recomeçam do zero e as regras de
  Derrota valem (3 falhas na missão = Derrota). O recuo do Rancor fora de combate mantém o piso de 1 PV
  (regra anterior, a técnica do próprio herói não o derruba).
- O árbitro (e a chamada única) não pode mais pôr "inconsciente" como condição de falha; herói com PV perde
  o Inconsciente que tenha sobrado (missões salvas antes).
- A resposta `derrotado`/`missao_encerrada` do servidor agora recarrega o mundo e abre a tela de fim com
  Recomeçar / Voltar à cidade.

### 4. Versão dos estáticos

- `app/estaticos.py`: ao servir HTML, JS e CSS, cada referência `arquivo?v=…` (absoluta ou relativa) é
  trocada pelo hash do conteúdo do arquivo, que inclui as versões do que ele importa (se só o
  `mesa-jogo.js` mudar, a URL do `app.js` também muda). Calculado na hora, em memória, e refeito quando o
  arquivo muda: cada deploy gera as versões sozinho, sem número para lembrar. O número escrito nos
  arquivos virou só marca. ETag = versão (304 barato).

## Chamadas à IA por turno: antes e agora

Medido com um provedor simulado (mesmo `LiteLLMGateway` do jogo, rede trocada por uma função), 11 turnos da
missão do farol (abertura + 10 ações, incluindo 2 ataques). Tokens de entrada estimados (caracteres/4).

| cenário | chamadas por turno | tokens de entrada por turno | turnos com erro |
|---|---|---|---|
| **antes** (`main`), provedor saudável | **2,0** | ~5.100 | 0 de 11 |
| **agora**, chamada única, provedor saudável | **1,0–1,1** (às vezes 1 turno tem 2: reescrita da cena ou queda do herói) | ~3.600 | 0 de 11 |
| agora, `NARRADOR_CHAMADA_UNICA=0` | 1,6 | ~4.500 | 0 de 11 |
| **antes**, 30% das chamadas com 429 | 3,0 | ~6.900 | 1 de 11 |
| **agora**, 30% com 429 (só Gemini configurado) | 1,7 | ~6.300 | 0 de 11 |

Tempo até a reserva com todos os provedores fora: antes até ~44 s (relato) e até ~84 s no pior caso pelo
código; agora o turno para em `NARRADOR_ORCAMENTO_SEGUNDOS` (20 s). Teste com o orçamento reduzido a 1,5 s:
reserva em < 2,3 s.

## Variáveis para configurar no Easypanel

Obrigatórias para ganhar a fila nova (crie as contas grátis e cole as chaves só no Easypanel):

- `GROQ_API_KEY` — chave do plano grátis do Groq (console.groq.com/keys).
- `HF_TOKEN` — token *fine-grained* do Hugging Face com a permissão "Make calls to Inference Providers".
- `OPENROUTER_API_KEY` — opcional, já existia (vazio hoje).

Já têm padrão bom (só defina se quiser mudar):

- `NARRADOR_CHAMADA_UNICA=1` (0 volta às duas chamadas, sem deploy de código).
- `NARRADOR_PROVEDORES=` (vazio = `gemini,groq,huggingface,openrouter,cloudflare`).
- `NARRADOR_ORCAMENTO_SEGUNDOS=20`, `NARRADOR_RETRY_MAX_SEGUNDOS=4`, `NARRADOR_RESERVA_SEGUNDOS=6`.
- `NARRADOR_MAX_TOKENS_UNICA=1100`, `NARRADOR_MAX_TOKENS_CURTA=400`.
- `LLM_GROQ_MODEL=openai/gpt-oss-120b`, `LLM_HF_MODEL=deepseek-ai/DeepSeek-V4.1-Flash:fastest`,
  `LLM_OPENROUTER_MODEL=google/gemma-4-26b-a4b-it:free`.

Continuam como estão: `GEMINI_API_KEY`, `LLM_GEMINI_MODEL`, `LLM_GEMINI_FALLBACK_MODEL`,
`LLM_FIRST_TOKEN_SECONDS`, `LLM_TIMEOUT_SECONDS`, `LLM_TURN_BUDGET_SECONDS` e as do turno ao vivo. O turno ao
vivo fica, além delas, limitado aos 20 s do orçamento novo.

## Testes

- Suíte antes: 1184 passando. Depois: **1221 passando**, nenhuma falhando.
- `tests/test_cota_narrador.py` (25): ordem padrão (Gemini → Flash-Lite → Groq → Hugging Face →
  OpenRouter); **provedor sem chave é pulado** (na fila e na chamada); `NARRADOR_PROVEDORES` define ordem e
  modelos e ignora item inválido; variáveis lidas do ambiente e as antigas continuam valendo; **429 no
  principal → próximo provedor na hora**, sem espera; Retry-After curto = 1 retentativa, longo = nenhuma;
  todos com 429 → ocupado, cada provedor 1 vez; o prazo do turno corta a fila; resposta única válida e
  inválida; escolha da narração pelo resultado do motor; **chamada única válida aplica o dano uma vez**
  (e o reenvio não chama a IA nem dói de novo); **`NARRADOR_CHAMADA_UNICA=0` volta às duas chamadas**;
  resposta única inválida → caminho seguro sem duplicar dano; ação sem risco sem árbitro e com narração
  curta; abertura sem árbitro; **todos com 429 → narração de reserva dentro do prazo**; todos travados →
  reserva dentro do orçamento; sem dado e sem IA → aviso rápido e nada gasto; log do turno e contador do
  painel; painel só para admin; aba no admin; README/.env.example sem valores reais; gesto de risco numa
  frase comum vai ao árbitro.
- `tests/test_cota_chip.py` (2): **chip sem nome de técnica** nem rótulo interno.
- `tests/test_cota_um_pv.py` (6): volta com 3 sucessos consciente; **1 PV sofre dano e cai de novo** com
  testes zerados e Derrota em 3 falhas; com folga o perigo sem aviso ainda para em 1 PV; árbitro não põe
  Inconsciente; Inconsciente que sobrou some; tela de Derrota pela resposta do servidor.
- `tests/test_cota_estaticos.py` (4): **versão muda quando o arquivo muda** (e só então); módulo importado
  que muda muda a versão de quem importa; o `index.html` do jogo sai com o hash do `app.js`; o servidor
  entrega as versões automáticas com cache de um ano e 304.
- Ajustados para as regras novas: 4 testes da v99 (429/503 agora passam na hora, sem backoff; 1
  retentativa curta), `test_armadilha_sem_aviso_tambem_nao_derruba` (agora com 3 PV), o teste do chip da
  v98/v97 e `test_api` (o pacote da última chamada é o da chamada única). `test_narracao_com_npc_ausente`
  roda no modo de duas chamadas.

## O que ficou de fora

- **Provedores de verdade**: os testes usam provedor simulado; não tenho as chaves. Depois de configurar,
  `python -m app.check_llm` manda um "ok" para cada modelo da fila (inclusive Groq e Hugging Face).
- **Modelo do Hugging Face**: `deepseek-ai/DeepSeek-V4.1-Flash:fastest` é o exemplo atual da documentação
  do Inference Providers (dez/2026), mas não foi chamado de verdade. Os créditos grátis do Hugging Face são
  pequenos: quando acabam, o 402 conta como cota e a fila segue. Se o modelo sumir, troque `LLM_HF_MODEL`.
- **Groq**: o plano grátis do `gpt-oss-120b` tem 8 mil tokens por minuto; a chamada única tem ~3.600 tokens
  de entrada, então o Groq aguenta poucos turnos por minuto sozinho. Ele é reserva, não principal.
- **Prosa ao vivo no modo único**: a narração chega inteira (o JSON precisa estar completo para o motor
  escolher a versão certa). O jogador espera menos no total, mas não vê o texto "escrevendo". Com
  `NARRADOR_CHAMADA_UNICA=0` volta o texto ao vivo.
- **Reescrita da cena**: continua existindo (uma só, quando um validador reclama), mas só se sobrarem 5 s do
  orçamento; senão vale a correção do próprio motor.
- `scripts/medir_turno.py` não foi adaptado ao formato da chamada única (no modo único ele mede o caminho
  seguro). A medição acima usou um script separado com o mesmo gateway.
- Sem teste em navegador de verdade da tela de Derrota e da aba do painel (só testes do código e do HTML/JS).

# Fila de provedores do narrador

Branch `ajustes-fila-provedores`, a partir da `main` (060d05c, merge da PR #35). Sem merge e sem deploy.
`.env`, `data/rpg.sqlite`, three.js e `static/vendor/` intocados; nenhuma chave no código, nos testes, nos
logs, no painel ou neste relatório. Decisões em [DECISOES.md](DECISOES.md), seção "Fila de provedores do
narrador". Só provedores grátis, uma conta por provedor.

## Passo 0 — a causa do "Muitas mesas"

- O aviso "Muitas mesas pedindo ao narrador agora. Espere uns segundos" (`NARRADOR_OCUPADO`) saía do gateway
  sempre que o **último** provedor tentado respondia 429. Com só o Gemini configurado e a cota diária dele
  esgotada, todo turno tentava os 3 modelos do Gemini, levava 429 em todos e mostrava o aviso, mesmo com
  uma mesa só, até o reset das 05:00. A fila não guardava que o provedor estava esgotado.
- Repetir a frase depois desse erro chamava a IA de novo: o turno que falhou não é gravado, então a frase não
  conta como "ação repetida" para o motor. A ação repetida de verdade (motor responde curto) não chamava a
  IA, mas ainda pedia vaga no limitador (`Gate`).

## O que mudou, item por item

### 1. Fila inteligente (`app/fila_provedores.py`, `app/llm.py`)

- **Pausa por provedor**: cota (429/402) põe o modelo em pausa até a próxima janela: `Retry-After`; limite
  diário até o reset (Gemini 05:00, OpenRouter e Cloudflare 21:00 de Brasília, Groq pelo tempo da
  mensagem, Hugging Face no dia 1º); sem pista, 60 s. Chave recusada e modelo inexistente: 15 min. O
  modelo em pausa sai da fila de cada pedido (log `narrador pula provedor=... motivo=pausa`).
- **Rodízio ponderado**: a ordem de cada pedido vem da fração da capacidade diária já gasta
  (`NARRADOR_PESOS`); o Gemini tem folga de 0,25 (`NARRADOR_PREFERENCIA`). O uso do dia vem do banco.
- **Tokens por minuto**: entrada estimada + `max_tokens` numa janela de 60 s; Groq 8.000 (`NARRADOR_TPM`).
  Se não couber, o pedido vai direto ao próximo (log `motivo=tpm`).
- **Todos fora**: nenhuma chamada; `NarratorUnavailable` com "tente de novo em ~X min" (tempo real até o
  primeiro voltar) e `motivos=("pausa",)`. Vale também para a geração da ficha (`complete_json`).

### 2. Mesma qualidade em todos (`app/narrator.py`, `app/llm.py`)

- O narrador passa ao gateway o validador do formato (chamada única: `ler_resposta_unica`; árbitro: JSON com
  `teste`). Depois da correção leve de sempre (`extrair_json`), resposta fora do formato vai ao próximo
  provedor, com as mesmas mensagens. A mecânica continua toda no servidor.
- Prompt enxuto: `max_recent` 6 → 4, `history_max_tokens` 900 → 600, `summary_max_tokens` e
  `memory_max_tokens` 450 → 300 (e o `.env.example` deixou de mandar 8 mensagens e 450 de resumo).

### 3. "Muitas mesas" (`app/narrator.py`, `app/llm.py`)

- Ação repetida e turno sem provedor livre passam antes do limitador (não pedem vaga).
- O aviso só sai com todos os provedores em pausa ou no limite do minuto, com o tempo real; com dado a rolar
  sai a narração de reserva. O limitador de vagas lotado dá o mesmo aviso com o tempo estimado (antes:
  "muitas mesas... em instantes").

### 4. Painel e teste de chaves (`app/admin.py`, `static/admin.*`, `app/db.py`)

- Aba "Narrador hoje", por provedor: configurado sim/não (nunca a chave), chamadas, sucessos, falhas por
  cota, timeout e formato, tokens (os do provedor; sem eles, os estimados) e "Em pausa até HH:MM (motivo)"
  ou "Livre · N/8000 tokens no minuto". A tabela `narrador_uso` ganhou `sucessos`, `falhas_formato` e
  `tokens` (migração automática).
- Botão **Testar provedores** (`POST /api/admin/narrador/testar`, só admin): 1 chamada mínima ao 1º modelo
  de cada provedor configurado, mostra ok/erro, motivo, HTTP e tempo, sem a chave. Chave recusada ou cota no
  teste já pausam o provedor. Cada teste gasta 1 pedido de cada cota.

### 5. Limite diário por jogador (`app/limite_ia.py`, `app/narrator.py`, `app/db.py`)

- Tabela `turnos_ia` (jogador, dia, turnos). Conta o turno gravado que usou a IA. Ao atingir
  `NARRADOR_TURNOS_IA_DIA` (padrão 40; 0 = sem limite): evento `cota` com `codigo=limite_ia`, HTTP 429,
  mensagem dizendo que renova à meia-noite de Brasília e daqui a quanto tempo, e `resetEm`. Contas de teste e
  admins ficam fora; ação repetida segue funcionando. Sem cobrança nem tela de compra.

## Variáveis novas (Easypanel)

Nenhuma é obrigatória: vazias, valem os padrões abaixo. As chaves de Groq, Hugging Face, OpenRouter e
Cloudflare já configuradas continuam como estão.

- `NARRADOR_PESOS` — capacidade diária por provedor, peso do rodízio. Padrão
  `gemini:250,groq:100,huggingface:10,openrouter:50,cloudflare:300`.
- `NARRADOR_TPM` — tokens por minuto por provedor. Padrão `groq:8000`.
- `NARRADOR_PREFERENCIA` — folga do Gemini no rodízio (0 a 1). Padrão `0.25`.
- `NARRADOR_TURNOS_IA_DIA` — turnos com IA por jogador por dia. Padrão `40`; `0` desliga.

Atenção: se o Easypanel tiver `NARRATOR_MAX_RECENT=8` ou `SUMMARY_MAX_TOKENS=450` copiados do `.env.example`
antigo, eles continuam valendo sobre o prompt enxuto. Para o enxuto, apague essas duas ou use 4 e 300.

## Testes

- Suíte antes: 1221 passando. Depois: **1254 passando**, nenhuma falhando.
- `tests/test_fila_provedores.py` (18): **provedor com cota diária fica em pausa e é pulado** nos próximos
  turnos; reset por provedor (Gemini 08:00 UTC, OpenRouter/Cloudflare 00:00 UTC, Groq pelo texto, Hugging
  Face no mês seguinte); Retry-After, 429 sem pista, chave, timeout; pausa expira; **rodízio distribui pela
  capacidade** (20/10/10 em 40 pedidos); Gemini preferido enquanto tem folga; rodízio começa do uso do banco;
  rodízio no gateway alterna; **limite de tokens/minuto do Groq desvia** para o próximo; janela de 60 s;
  todos em pausa → nenhuma chamada e "~7 min"; todos com 429 → a menor espera; variáveis do ambiente;
  **JSON inválido de um provedor vai ao próximo** com o mesmo prompt (3 formas de inválido); cerca e vírgula
  corrigidas sem trocar de provedor; inválido em todos conta como falha de formato.
- `tests/test_muitas_mesas.py` (3): **ação repetida não passa pelo limitador** (limitador lotado e a
  repetição responde; ação nova recebe o aviso com tempo); um provedor esgotado e outro livre não dão aviso;
  **limitador só barra com todos esgotados**, diz "~12 min", não gasta nada, e ação com teste sai com a
  narração de reserva sem chamar a IA.
- `tests/test_painel_provedores.py` (5): painel por provedor (configurado, cota, pausa, sucessos, tokens,
  limite do minuto); botão de teste com ok/erro e pausa por chave recusada; só admin; colunas e botão no
  HTML/JS; **nenhuma chave no log, no painel nem no estado da fila**, mesmo quando o erro do provedor traz a
  chave.
- `tests/test_limite_ia_jogador.py` (7): padrão 40 e variável; mensagem com a hora do reset; **limite barra
  depois de N turnos com IA** sem chamar a IA e a repetição segue; turno que falhou não conta; sem limite para
  admin, conta de teste e 0.
- Ajustados: `test_padroes_do_narrador_mais_curto` (prompt enxuto) e a lista de rotas de escrita do admin
  (`/narrador/testar` não grava nada).

## O que ficou de fora

- **Prompt de ~1.500 tokens**: as regras fixas do narrador já têm ~2.350 tokens estimados. Cortei o
  histórico, o resumo e a memória; cortar as regras muda a narração e pede revisão. Hoje a chamada única fica
  em ~3.800 tokens de entrada (medição com 12 turnos e narrador falso). Com isso e o `max_tokens` de 1.100, o
  Groq aguenta ~1 turno por minuto na conta segura; reduzir `NARRADOR_MAX_TOKENS_UNICA` (ex.: 700) dobra isso,
  mas pode cortar o JSON de modelos que "pensam" (gpt-oss).
- **Provedores de verdade**: os testes usam provedor simulado. As palavras que identificam "limite diário"
  foram tiradas das mensagens públicas de cada provedor; se mudarem, o pior caso é pausar 60 s e tentar de
  novo. Depois do deploy, use o botão **Testar provedores** no painel.
- **Pausas sobrevivem a reinício?** Não (em memória). O primeiro pedido depois do reinício a um provedor
  esgotado gasta 1 chamada e volta a pausá-lo.
- **Duelos e campanha em grupo** não entram no limite diário por jogador (continuam na cota do plano).
- **Pesos padrão** são estimativas das cotas grátis de dez/2026 (Groq 200 mil tokens/dia no gpt-oss-120b,
  Cloudflare 10 mil neurônios/dia, OpenRouter 50 pedidos/dia sem crédito). Ajuste olhando o painel.
- Sem teste em navegador de verdade da aba do painel e do botão (só testes do código e do HTML/JS).
