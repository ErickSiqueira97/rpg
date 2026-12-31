# Decisões: amigos e saguão do grupo (branch `lobby-amigos`)

Tomadas sem a Sasa, como pedido: a opção mais simples e mais justa para o jogador. Tudo pode ser
revertido na revisão. As decisões das entregas anteriores continuam abaixo.

1. **O saguão é a mesa em `lobby` que já existe**, não uma tabela nova. "Começar campanha" chama o
   `POST /api/grupos/{id}/iniciar` de sempre. Alternativa: tabela de salas separada (duplicaria convite,
   assentos e herói).
2. **"Pronto" no saguão = aceitou e escolheu o herói** (`aceito`); "Escolhendo" = convidado que ainda não
   escolheu. Assim "2+ prontos" é a mesma regra que o `iniciar` já tinha (2+ aceitos). Alternativa: um
   segundo botão "pronto" depois de aceitar (mais um clique sem ganho).
3. **A sala abre sem convidado.** Antes a mesa exigia 1 nome; agora o anfitrião abre e chama amigos com
   1 clique ou manda o código. O teste antigo `test_mesa_exige_convidado` virou
   `test_sala_abre_sem_convidado_e_ignora_convite_a_si_mesmo`.
4. **Sala parada fecha em 30 min, e "atividade" inclui alguém com a sala aberta.** Convite, aceite, chat,
   código, troca de herói e a própria tela da sala aberta por alguém pronto (no máximo 1 gravação por
   minuto) contam. Sem isso, um grupo esperando na call teria a sala fechada no meio da conversa. Isso
   substitui, na prática, os 48 h de convite para salas em espera.
5. **Link da sala, um token por pessoa** (cartão 147, parte 2, 25/12; o link já tinha substituído o código de 6
   letras em 21/12). Cada jogador pronto (`aceito`) tem o próprio token longo e aleatório, vê o seu no saguão e
   compartilha (Copiar link e WhatsApp); o convidado que ainda não escolheu o herói não tem. O token vale 24 h e,
   vencido, renasce sozinho quando um pronto abre a sala. O anfitrião tem "Gerar novo link", que invalida na hora
   todos os links antigos, de todo mundo. O link morre com o dono: quem saiu da mesa leva o link junto, e quem já
   saiu (ou recusou) não volta por link nenhum; o anfitrião pode chamar de novo pelo nome. O bloqueio é conferido
   contra todos os sentados, não só contra o anfitrião, com a mesma mensagem neutra do link que não existe. Sala
   cheia: o botão vira "Sala cheia", desligado, para todos. Qualquer pronto pode colar o próprio link no `!narrar`
   do Discord. Quem entra pelo link senta e já leva o primeiro herói
   que serve, como antes. O link é `/?sala=<token>`; quem não está logado entra primeiro e o token espera. Por quê:
   o grupo se monta pelos próprios jogadores, sem depender de o anfitrião estar online, e o token por pessoa deixa
   o link de quem saiu morrer sem derrubar os outros. Alternativa: um link só da sala, que qualquer pronto
   copiaria (não dá para desligar o link de quem saiu sem trocar o de todos).
6. **Código errado: mensagem neutra e limite de 10 erros a cada 10 min** por conta (em memória). Removido
   pelo anfitrião não volta pelo mesmo código; o anfitrião pode chamar de novo pelo nome.
7. **Passar anfitrião só para quem já está pronto**, e vale também com a campanha rodando (quem narra
   "agora" é o anfitrião; se ele cair, o grupo não trava). Passar o papel **não** apaga os links: cada pronto
   segue com o seu token, e o novo anfitrião pode gerar um link novo (invalidando todos) se quiser recomeçar os
   convites. Alternativa: apagar os links na troca (derrubaria convites que já estão a caminho sem ganho).
8. **Remover só na sala** (antes de começar). Durante a campanha, a regra de quem sai continua a mesma.
9. **Amigos sem varredura de nomes**: nome inexistente, a própria conta e quem te bloqueou recebem a
   mesma mensagem ("Não deu para mandar o pedido. Confira o nome exato do jogador."), e toda tentativa,
   com ou sem sucesso, conta no limite de **10 por hora**. Bloquear um nome que não existe responde igual a
   bloquear alguém de verdade (e também conta no limite).
10. **Limites**: 100 amigos (vale para os dois lados ao aceitar), 20 pedidos pendentes enviados, 10
    tentativas por hora.
11. **Pedido cruzado vira amizade na hora** (se a outra pessoa já tinha te pedido, pedir de volta aceita).
12. **Bloqueio vale para os dois lados**: desfaz a amizade, apaga pedidos, e nenhum dos dois convida o
    outro para o grupo (nome, amigo ou código). Usa a mesma mensagem neutra do convite que já existia.
13. **Herói principal = o de nível mais alto** (empate: o mais novo). Mostra nome, raça + arquétipo e nível.
14. **Status**: Offline sem sinal nos últimos 2 min. Com sinal: **Em campanha** se está na tela da mesa
    em grupo ou tem campanha em grupo rodando; **Em missão** se está numa aventura; senão **Online**.
    Duelo aparece como Online (o pedido não lista um status de duelo).
15. **Aviso do lobby**: contador na aba Amigos = pedidos recebidos + convites de campanha pendentes,
    consultado a cada 45 s com o lobby visível. Sem push. A aba Campanha mantém o contador dela.
16. **Reconexão**: o mesmo aviso traz a campanha em grupo rodando; o lobby mostra "Sua campanha em grupo
    está rolando" com "Voltar para a mesa". Quem saiu da mesa não recebe o aviso.
17. **"Adicionar amigo" depois de sair**: no fim da campanha, a tela final lista quem jogou junto. Para quem
    sai no meio, a aba Amigos tem "Jogaram com você" (últimos 30 dias, só quem chegou a jogar e ainda não
    é amigo), e a tela vai para lá ao sair.
18. **Chat da sala**: só texto (desenhado com `textContent`, link não vira clicável), até 300 caracteres,
    5 mensagens por minuto por pessoa, a moderação do jogo (`Moderator.check`, a mesma das ações) e só as
    últimas 50 mensagens ficam no banco. Funciona na sala e durante a campanha; a tela mostra na sala.
19. **Contas de teste** aparecem normalmente em amigos e salas (o filtro de teste continua só no painel).
20. **Narração do grupo intocada**: 1 narração por rodada. Observação: o árbitro (chamada curta em JSON)
    já era 1 por ação antes desta entrega; não mudei isso (o pedido foi não mexer nas regras de rodada).

---

# Decisões de regra (ajustes gerais de mecânicas)

Tomadas sem a Sasa, como pedido: a opção mais simples e mais justa para o jogador. Cada uma diz o que
escolhi, por quê e as alternativas. Tudo pode ser revertido na revisão.

## Base da branch

- **Atualização**: a pedido da Sasa, a branch foi rebaseada sobre `ajustes-origem-admin-cd-marcos`
  (309d82a) quando ela chegou ao GitHub. O texto abaixo é a escolha original.
- **Escolhi**: partir da `main` e mesclar `um-natural-psiquico`.
- **Por quê**: `ajustes-origem-admin-cd-marcos` ainda não existia no GitHub; outra conversa está criando
  essa branch agora. O Rancor (1d6 psíquico) ainda não estava na `main` e o item 6 pede testes dele.
- **Alternativas**: esperar a outra branch (parado); partir só da `main` (os testes do Rancor não teriam
  o que testar).

## 1. Narrador: árbitro e narrador continuam em duas chamadas

- **Escolhi**: manter o árbitro (JSON) e o narrador (prosa) separados, sem rodar em paralelo.
- **Por quê**: o narrador precisa do RESULTADO_TRAVADO (dados, CD, dano) que o motor só calcula depois
  do árbitro. Juntar os dois deixaria a IA narrar antes do dado, quebrando a regra "número do dado só do
  servidor" e as regras de teste/CD. O que dava para ganhar foi feito: texto ao vivo (o jogador lê a
  partir de ~4 s), prazo de 20 s por chamada com 1 nova tentativa, uma reescrita só no lugar de até 5, e
  a reescrita é pulada depois de 25 s de turno (vale a correção automática do motor).
- **Alternativas**: uma chamada só com a IA "pedindo" o dado no meio (exigiria duas idas de qualquer
  jeito); rodar o narrador em paralelo e descartar se o resultado mudar (gasta cota em dobro).

## 1. Narrador: espera pelo primeiro texto

- **Escolhi**: 8 s sem nenhum pedaço de texto = chamada travada, vai para a nova tentativa (no modelo
  reserva, se existir). Limite total de 20 s por chamada.
- **Por quê**: a meta é texto em até ~5 s. Esperar os 15 s antigos pelo primeiro token deixava o jogador
  parado; com 8 s, um provedor travado ainda cabe em 2 tentativas antes de 20 s.
- **Alternativas**: 5 s (cortaria respostas boas e lentas do Gemini em horário cheio); 15 s (o antigo).

## 1. Narrador: histórico enviado

- **Escolhi**: o histórico tem orçamento próprio (900 tokens): resumo das cenas antigas + as últimas
  6 mensagens (antes eram 8), cortando as mais antigas primeiro.
- **Por quê**: a parte fixa do prompt (regras, ficha, mundo, roteiro) já passava do teto de 2.800 tokens,
  e o código cortava o histórico inteiro para caber: o narrador escrevia **sem nenhuma mensagem recente**
  (achado do Passo 0). Agora o histórico antigo vai resumido e o recente vai sempre.
- **Alternativas**: aumentar o teto geral (manda tudo e fica mais lento); encurtar as regras do narrador
  (mexe no comportamento já calibrado).

## 2. Combate: quando o inimigo age

- **Escolhi**: o inimigo age na vez dele quando o herói **não ataca nem usa técnica/habilidade**:
  conversar, observar, hesitar, fazer teste de perícia, defender-se, fugir ou negociar (falhando). Se o
  herói está longe, o inimigo avança (longe → perto); se o herói acabou de recuar, o inimigo só ameaça e
  avança na próxima. Ação recusada pelo motor (técnica já usada, sem PE, cura bloqueada) **não** gasta a
  vez do herói.
- **Por quê**: resolve a luta parada sem punir o jogador por um pedido inválido; atacar e usar técnica já
  davam a vez ao inimigo (cada inimigo age no máximo uma vez por rodada, como antes). Repetir o mesmo
  texto depois de uma falha e usar dado de bônus continuam sem abrir rodada nova.
- **Alternativas**: inimigo age em todo turno, inclusive em ação recusada (mais "5e", mais punitivo);
  inimigo só "ameaça" sem atacar (a luta andaria sem risco).

## 2. Fugir e negociar no meio da luta

- **Escolhi**: são testes com a CD do árbitro (rótulo → número no motor; padrão "médio" = 13; desde a base
  `ajustes-origem-admin-cd-marcos` a CD não desce mais por causa da ficha, e a fuga segue essa regra). Fuga usa a **melhor** entre Atletismo e Acrobacia do
  herói; negociar usa Persuasão (ou Intimidação, a melhor) — ou a perícia social que o árbitro escolheu.
  Inimigo a metade da vida ou menos: vantagem para negociar. Pés de Corredor: vantagem para fugir.
  - Fuga com sucesso: a luta acaba (inimigos recuam, o herói fica longe), **o inimigo continua vivo** e o
    marco "inimigo superado" não conta. Atacar de novo traz o inimigo de volta.
  - Negociação com sucesso: o inimigo deixa de ser obstáculo (superado, sem cair) e, se for o inimigo
    final, o marco conta — é a "solução narrativa aceita pelo árbitro".
  - Falha em qualquer um: o inimigo usa a vez dele. Em combate a falha de negociação **não** bloqueia o
    alvo por 24 h (fora da luta a regra antiga continua).
- **Por quê**: é o mais simples e dá resultado real; escolher a melhor perícia é o mais justo.
- **Alternativas**: fuga sempre com Acrobacia; negociar só com o inimigo ferido; fuga com sucesso
  contando como "inimigo superado" (seria vitória fácil demais).
- A regra do **narrador** sobre inimigo derrotado com 0 de dano (validação do patch) é o item 5 da branch
  `ajustes-origem-admin-cd-marcos`; aqui não mexi nela para não duplicar. O motor desta branch só derruba
  inimigo por dano ou pelos testes acima.

## 2. Sugestões no combate

- **Escolhi**: 3 botões que preenchem o campo, calculados pelo motor a cada turno de luta: Atacar;
  depois Poção (se a vida está na metade ou menos e há poção — abre o inventário) ou Técnica (se há PE);
  depois Fugir (vida na metade ou menos) ou Negociar (vida acima da metade). Texto livre continua valendo.
- **Por quê**: pediu 2–3 opções; mostrar as 5 (atacar, técnica, poção, fugir, negociar) ocuparia a tela
  do celular. Sugestões do motor são instantâneas e sempre batem com o que o motor sabe resolver; pedir
  à IA custaria tempo de turno.
- **Alternativas**: sugestões escritas pelo narrador no fim da prosa (mais lentas e podem sugerir algo
  que o motor não resolve); mostrar as 5 sempre.

## 3. Primeira sessão: tutorial dentro da primeira missão

- **Escolhi**: tutorial dentro da primeira missão da conta (O sinal do farol), sem missão nova. Seis
  dicas curtas aparecem **na hora em que o assunto acontece**, uma por vez: o dado e a CD (primeiro
  teste), PV (primeira vez que perde vida), técnicas e a Via (primeira luta, citando fugir e negociar),
  Poção de Cura (vida na metade), testes contra a morte (0 PV) e sair/Abandonar (depois do primeiro
  turno). Cada uma tem "Entendi" (não volta mais) e "Pular as dicas" (desliga todas, inclusive as três do
  primeiro turno). O que foi visto fica salvo na conta, não no navegador.
- **Por quê**: ensina na prática, no momento em que o jogador precisa, sem criar e balancear outra missão.
  A missão do farol já tem teste, luta, perigo e a poção na mochila inicial.
- **Quem já tem personagem**: o tutorial só liga na **primeira missão da conta**. Quem já jogou uma
  missão antes não vê nada; e qualquer um pode pular.
- **Alternativas**: missão-tutorial separada e roteirizada (mais trabalho, mais um conteúdo para manter);
  todas as dicas de uma vez no começo (o jogador esquece antes de precisar).

## 4. Voltar a uma missão salva

- **Escolhi**: ao voltar a uma missão que já tem turnos (recarregar a página, "Continuar" no lobby,
  "Jogar" numa missão em andamento), aparece a janela "Missão salva" (ou "Seu herói está caído") com
  vida, PE, luta em andamento, os testes contra a morte e, se for o caso, a ação cujos dados já rolaram.
  Botões: **Continuar** (padrão; Esc também continua) e **Abandonar missão** (que ainda pede a
  confirmação de sempre). A ação com dados já rolados volta sozinha para o campo.
- **Por quê**: fechar sem querer não pode virar abandono; e quem volta caído vê o caminho (continuar
  rolando contra a morte ou abandonar com vida cheia). Abandonar continua sem recompensa e a missão
  abandonada não aceita mais turnos, então não serve de cura grátis.
- **Alternativas**: perguntar também ao abrir uma missão nova (não há o que retomar); abandonar sem a
  segunda confirmação (um toque errado perderia a missão).

## 5. Contas de teste no painel ADM

- **Escolhi**: coluna `is_teste` na conta; o prefixo `novato_` marca na criação e na migração. Com o
  filtro ligado (padrão), a lista esconde as contas de teste; os contadores de contas e de online contam
  só jogadores reais **sempre** (mesmo com o filtro desligado), e as contas de teste têm contador próprio.
  O admin só marca/desmarca, e cada mudança vai para o log do ADM.
- **Por quê**: o número que importa no painel é o de jogadores de verdade; deixar o total mudar com o
  filtro confundiria a leitura. Marcar/desmarcar é reversível e não apaga nada.
- **Alternativas**: detectar teste só pelo nome, sem coluna (não deixaria marcar outras contas); total
  que acompanha o filtro (mais um número para interpretar).

---

# Bugs da versão 97

Branch `ajustes-bugs-v97`. Onde precisei escolher uma regra, fiquei com a opção mais simples e justa para o
jogador.

## 1. Ação repetida

- **Escolhi**: a mensagem "A situação não mudou" só vale **fora de combate e com o herói de pé**. A 0 PV,
  qualquer texto (repetido ou não) é teste contra a morte. Em combate, a ação repetida **rola de novo**
  (cada rodada é uma situação nova, como já era para os obstáculos dentro da luta) e o inimigo age na vez
  dele. Fora de perigo, a mensagem ganha uma linha "Tente algo diferente" com três caminhos (outra
  perícia, citando a que falhou; um item da mochila ou do lugar; uma pista já descoberta ou observar
  melhor).
- **Substitui** a regra da PR #30 "repetir a mesma falha não abre rodada nova" (teste
  `test_repetir_a_mesma_falha_nao_abre_rodada_nova`, agora `..._em_combate_abre_rodada_nova`). O motivo
  dela (o narrador contava um golpe novo sem o PV mudar) deixa de existir: agora o golpe é real.
- **Alternativas**: em combate, manter "nada mudou" mas fazer só o inimigo agir (o jogador perderia a
  vez por repetir o texto, o que pune sem explicar).

## 2. Marco só com progresso real

- **Escolhi**: o marco **final** (a decisão do objetivo, ex.: "Destino da caixa decidido") agora segue a
  mesma regra dos outros: só avança com teste vencido no turno, inimigo caído/superado no turno, ou uma
  **decisão explícita do jogador**: um verbo de decisão (entregar, devolver, esconder, abrir, destruir,
  queimar, guardar, ficar com, confiar, prometer...) junto com o objeto do marco, tirado do rótulo
  ("caixa", "livro", "caderno", "Cinzário"...). Vale tanto quando a IA manda o marco quanto quando ela
  encerra a história.
- **Ação perigosa pede teste**: mexer com as mãos (desligar, desmontar, girar, puxar, consertar...) em algo
  perigoso vira teste de **Prestidigitação (Agilidade), CD média**, quando o perigo está no texto
  (faíscas, elétrico, choque, explosão, veneno, brasa...) ou quando o narrador já avisou daquele perigo
  (`perigosAvisados`). Sem perigo, desligar um mecanismo continua sendo só narração.
- **Por quê**: é o caso relatado (desligar o mecanismo completou o marco da caixa) sem travar quem
  realmente decide; a decisão do jogador não precisa de dado, como no SRD (escolha não é teste).
- **Alternativas**: exigir teste até para a decisão final (puniria quem só escolhe); perguntar à IA se foi
  decisão (a IA foi justamente quem errou).

## 3. Dica da poção e Poção de Cura inicial

- **Escolhi**: **todo herói novo nasce com 1 Poção de Cura** na mochila (criação e prévia do kit). Fichas
  já criadas não recebem de novo (nada muda em contas antigas). A dica "Poção de Cura" só aparece com
  Poção de Cura (ou Maior) na mochila da missão, e nenhuma dica aparece depois da tela de Derrota,
  Vitória, morte ou abandono.
- **Por quê**: o tutorial da primeira missão ensina a beber a poção; sem ela a dica não faz sentido.
  Uma poção (2d4+2, 50 Runas) não desequilibra o nível 1 e ainda sobra a do Guardião como recompensa.
- **Alternativas**: só esconder a dica sem dar poção (o jogador novo nunca vê a mecânica); dar a poção só
  na primeira missão (mais uma regra escondida).

## 4. Texto das técnicas: CA no ataque, CD na salvaguarda

- **Escolhi**: a linha da técnica de ataque fica "✨ Técnica (Rancor, 1 PE): ataque 12 + 4 = 16 contra CA 12
  — acerto". A CD só aparece nas técnicas em que o alvo faz salvaguarda (condição e área). Sai também o
  "teto CD" do ataque (o teto da CD não muda nada num ataque). Na mesa de dados, técnica de condição ou
  área conta como "CD", não "CA".
- **Por quê**: SRD 5.2: ataque de magia rola contra a CA; a CD de magia é só para a salvaguarda do alvo.

## 5. Vida depois da Derrota

- **Escolhi**: a Derrota (3 falhas contra a morte na missão) grava **vida cheia** no mundo da missão, sem
  Caído, Inconsciente nem ficha de morte, como já fazia Abandonar. A missão continua "falhou", sem
  recompensa. Missões derrotadas salvas antes (com 1 PV ou 0) se corrigem na próxima vez que o servidor
  as toca (`ensure_defeated`). A linha do teste ganha "Derrota: … volta à cidade com a vida cheia".
  Morte de verdade (saga Brutal, `morto`) continua a 0 PV.
- **Por quê**: o jogador vê a vida cheia ao voltar à cidade; a API precisa dizer o mesmo.

## 6. Boas-vindas no lobby

- **Escolhi**: um quadro curto no topo do lobby ("Boas-vindas ao RPG Multiverso": o que é o jogo e
  "Comece pela primeira missão") para contas **sem nenhuma missão encerrada** (vitória, derrota, morte ou
  abandono). Some quando a primeira missão termina ou ao tocar em Fechar; o "fechado" fica salvo na conta
  (`boasVindasFechadas`), não no navegador.
- **Por quê**: "depois da 1ª missão" = quando ela acaba, não quando começa: quem abre a missão e volta ao
  lobby no meio ainda está aprendendo. Contas antigas que já jogaram não veem nada.
- **Alternativas**: guardar no navegador (voltaria em outro aparelho); sumir ao criar o herói (cedo demais).

## 7. Heróis presos em 0 PV em missões antigas

- **Verificação**: com as regras atuais (PR #28 em diante) **mais o item 1 desta branch**, os estados
  antigos que conheço voltam sozinhos pela janela "Seu herói está caído" → Continuar: estável com o
  Guardião de pé (o inimigo recua e o herói levanta), testes pela metade, ficha de morte sem "estável",
  Implacável, e o caso que ainda travava: caído com a última ação repetida (o bug 1 pulava o teste).
  Abandonar continua devolvendo a vida cheia.
- **Escolhi**: escrever a migração, mas **não rodar**. `scripts/destravar_presos.py BANCO` abre o banco
  **só para leitura**, lista cada herói a 0 PV em missão em andamento e simula no motor (numa cópia) até
  40 ações iguais: "volta sozinho" ou "PRECISA DESTRAVAR". Com `--aplicar`, destrava **só** quem não volta
  sozinho (`--todos` inclui os outros): a missão antiga vira "abandonada" sem recompensa, vida cheia sem
  Caído/Inconsciente/ficha de morte, e a mochila da missão volta para a ficha, igual ao botão Abandonar
  (senão os itens levados para a missão sumiriam). Nada mais da conta muda (XP, Runas, outras missões).
  Cada destrave vira uma linha `destravar_preso_0pv` no `admin_log`. Rodar de novo não faz nada.
- **Por quê**: destravar à força quem já consegue voltar tiraria do jogador a chance de continuar a missão.
- **Contas afetadas**: não tenho acesso ao banco de produção nem ao `data/rpg.sqlite` daqui; a lista sai
  do script em modo leitura (ver docs/historico/RELATORIO-AJUSTES.md).

# Ajustes de turno da versão 98

Branch `ajustes-turno-v98`. Relatório em docs/historico/RELATORIO-AJUSTES.md, seção "Ajustes de turno da versão 98".

## 1. Narrador falha depois que os dados rolaram

- **Escolhi**: se a IA falha (ou devolve cena vazia) **depois** que o motor rolou dados, o turno grava
  com uma narração curta feita do resultado ("Seu golpe acerta: Guardião sofre 5 de dano. O que você faz
  agora?"), mais as linhas de mecânica de sempre. O turno conta como turno do dia (é um turno de verdade).
  Sem dado rolado (conversa, olhar em volta) continua "O narrador se perdeu", nada gravado e o turno devolvido.
- **Por quê**: o jogador já viu o dado e o dano no cartão; apagar isso e pedir para repetir confunde. Sem dado
  não houve resultado, então repetir é justo e mais rico que um texto genérico.
- **Nomes sem artigo**: "Guardião sofre 5 de dano" em vez de "acerta o Guardião", para não errar o gênero
  ("a Sentinela") em nomes de inimigos.
- **Reenvio**: a tela manda um `idTurno` por envio; reenviar a mesma frase depois de uma falha usa o mesmo id
  e o servidor devolve o turno já gravado, sem rolar nem aplicar dano de novo. Uma frase igual digitada
  **depois** de um turno confirmado é uma ação nova (atacar de novo é legítimo).

## 2. Dado rolado e outra ação

- **Escolhi**: com dados já rolados e outra frase enviada, o servidor **fecha o turno pendente primeiro**
  (narração curta do resultado, com os mesmos dados, sem IA e **sem gastar turno do dia**) e depois processa
  a ação nova normalmente. Se o turno fechado encerrar a missão, a ação nova não roda.
- **Por quê**: o jogador nunca fica travado e o resultado já visto vale exatamente uma vez. Não cobrar o
  fechamento porque o jogador não pediu esse turno e ele não gastou IA.

## 3. Ação repetida fora de combate

- **Escolhi**: repetir o texto de uma ação que **falhou**, fora de combate e de pé, responde curto ("Insistir
  do mesmo jeito não muda nada…"), **sem chamar a IA e sem gastar turno**, com 2 a 3 sugestões concretas da
  cena: pedir ajuda a quem está ali, examinar/usar um objeto do lugar ou da mão, seguir a última pista;
  completa com "Tentar de outro jeito (não Perícia)" e "Observar melhor". As sugestões viram botões que só
  preenchem o campo; texto livre continua valendo.
- **Repetir um sucesso** não é bloqueado (procurar de novo, atacar de novo são ações válidas).
- **Por quê**: SRD: sem mudar algo, a tentativa repetida dá o mesmo resultado; o jogador precisa de saídas,
  não de um beco.

## 4. Técnicas: "contra CA X"

- Sem mudança de regra (a v97 já resolvia). Só o quadro da técnica no hub passou de "vs CA" para "contra a CA".

## 5. Estabilidade

- **Escolhi**: keep-alive do servidor em 75 s e um comentário ": ping" no stream a cada 15 s enquanto a IA
  pensa. Ambos configuráveis (`KEEP_ALIVE_SECONDS`, `SSE_PING_SECONDS`). Não mexi em proxy/Easypanel.

---

# Ajustes do narrador da versão 99

Tomadas sem a Sasa, como pedido: a opção mais simples e mais justa para o jogador.

## 1. Falhas do narrador

- **Prazos**: 1º token em até **20 s** (era 8 s) e chamada inteira em até **40 s** (era 20 s), com teto de
  **42 s por etapa** (árbitro ou narrador) somando tentativas e esperas. Árbitro + narrador no pior caso
  ficam abaixo dos 95 s que o navegador espera. **Por quê**: o turno normal leva 11–24 s; 8 s derrubava
  turnos bons e 20 s cortava narração que ainda vinha. "Pensando…" e o ping do SSE continuam.
- **429/503**: até **3 tentativas**, com espera de 2 s e depois 4 s (ou o Retry-After do provedor, até 6 s)
  no 429 e 1,5 s no 503, passando ao modelo reserva do Gemini (a cota é por modelo). **Timeout repete 1 vez
  só** (uma 3ª espera longa passaria do prazo do navegador). Chave inválida não repete.
- **Mensagem**: 429 até o fim mostra "Muitas mesas pedindo ao narrador agora. Espere uns segundos e tente de
  novo: sua ação, seu turno e sua vida não foram gastos."; o resto continua "O narrador se perdeu…".
  Nada é gravado e o turno do dia volta, como antes.
- **JSON do árbitro ilegível** (o provedor respondeu, mas não deu para ler nem com o parser tolerante, nem
  na tentativa sem streaming): o turno **segue com a intenção tirada do texto do jogador** (atacar → ataque,
  esconder → Furtividade, convencer → Persuasão, escalar/saltar → Atletismo, técnica → técnica, resto sem
  teste), sempre em dificuldade média e **sem dano nem condição na falha**. **Por quê**: o jogador não paga
  pelo formato da IA; a intenção simples nunca é mais dura que a do árbitro. **Alternativa**: "se perdeu"
  (o que acontecia).
- **Stream cortado**: a nova tentativa vai **sem streaming**. Se nenhuma vier inteira, fica o pedaço que
  chegou (melhor um parágrafo curto que "se perdeu").
- **Configuração**: tudo por variável (`LLM_FIRST_TOKEN_LIVE_SECONDS`, `LLM_CALL_SECONDS`,
  `LLM_LIVE_BUDGET_SECONDS`, `LLM_LIVE_TRIES`). Se o `.env` do Easypanel tiver os valores antigos (8/20),
  eles vencem o padrão novo: confira antes do deploy.

## 2. Ação repetida fora de combate

- **Escolhi**: "repetida" é o mesmo texto ou quase (sem acento, pontuação, "de novo", "outra vez", artigos;
  palavras em outra ordem; uma palavra a mais numa ação de 4+ palavras; erro de digitação) de uma ação que
  **falhou** ou que **não pediu teste**. Trocar o alvo ("perguntar sobre o farol" → "sobre o navio") é ação
  nova.
- **Não conta como repetida**: repetir um **sucesso** (procurar de novo, atacar de novo: decisão da v98),
  verbos de seguir adiante ou esperar ("sigo", "continuo", "avanço", "espero", "descanso"), qualquer coisa
  em combate ou a 0 PV, e itens/técnicas/habilidades (têm o próprio "já usou").
- **Resposta**: curta, sem IA (nem árbitro), sem gastar turno do dia, com 2–3 sugestões da cena em botões
  (as da v98). Texto livre nunca é bloqueado.

## 3. Salvaguarda contra a morte

- Sem mudança de regra: 3 sucessos estabilizam (e, sem a Implacável, o inimigo recua e o herói levanta com
  1 PV, decisão da Sasa na rodada 4); 20 natural volta com 1 PV; 1 natural são 2 falhas.
- **Escolhi**: o narrador recebe o estado exato (`contraAMorte`: sucessos, falhas, estável, consciente e a
  frase da regra). Prosa que diga "estável/estabilizado" com menos de 3 sucessos, ou "desperta/abre os
  olhos/se levanta" a 0 PV, é recusada: uma reescrita e, se insistir, a cena segura "Você segue caído… (N de
  3 sucessos). Ainda não está estável." Negação ("não está estável", "sem despertar") passa.
- A regra vai **só** no turno do herói caído, não no prompt fixo: o prompt fixo já está no teto de tokens
  (o teste de 2.800 tokens quebrava com uma linha a mais).

## 4. Carregamento

- **Escolhi**: carregar o LiteLLM numa thread no início do app (e no 1º turno, se ainda não carregou), e
  registrar no log "laço do servidor parado por N s" (`VIGIA_LACO_SEGUNDOS`, padrão 1 s; 0 desliga) e
  "requisição lenta" acima de 3 s. **Não mudei** para vários workers: SQLite com vários processos pede outro
  cuidado, e os endpoints do carregamento já não dependem da IA.

# Ajustes de cota do narrador

Tomadas sem a Sasa, como pedido: a opção mais simples e mais justa para o jogador.

## 1. Formato da chamada única

- **Escolhi**: a IA devolve a classificação da ação e **duas narrações** (sucesso e falha) quando há teste,
  ou uma (`cena`) quando não há. O servidor rola e escolhe.
- **Por quê**: a IA continua sem saber o resultado (não decide nada de mecânica) e o turno precisa de uma
  chamada só. A decisão anterior (v98, "árbitro e narrador continuam em duas chamadas") partia de que a IA
  precisaria narrar antes do dado; com as duas versões isso não acontece.
- **Alternativas**: o servidor classificar sozinho por regras (pior que a IA para a CD); pedir uma narração
  "neutra" (fica vaga); IA pedir o dado no meio (duas idas de qualquer jeito).

## 2. Quando a narração pronta não serve

- **Escolhi**: se o motor resolveu algo que a IA não previu (teste forçado, teste contra a morte, herói a 0
  PV, Derrota) ou a resposta veio inválida, a decisão que deu para ler segue para o motor e a narração vem
  do narrador com o resultado travado (2ª chamada) **só se sobrarem tempo de orçamento**; senão, a
  narração de reserva.
- **Por quê**: queda e Derrota precisam da prosa fiel ao resultado; é raro (1 em 11 turnos na medição).

## 3. Nenhum provedor respondeu a tempo

- **Escolhi**: se o texto do jogador indica um teste claro (atacar, técnica, esconder, convencer, escalar),
  o motor resolve pela intenção tirada do texto (as mesmas regras simples da v99) e o turno fecha com a
  narração de reserva baseada no resultado, dentro dos 20 s. Sem teste claro (olhar, conversar), aparece o
  aviso de "tente de novo" e nada é gasto.
- **Por quê**: o pedido é ver a reserva em até ~20 s; numa ação sem dado não há resultado para narrar, e
  gastar o turno do dia sem cena seria injusto. Com dado rolado o turno conta, como a reserva da v98.
- **Alternativas**: sempre erro (o jogador espera e tenta de novo, que era o problema); sempre reserva
  (gastaria o turno numa ação sem efeito).

## 4. Quando não chamar a decisão

- **Escolhi**: sem árbitro na abertura (o motor ignora a intenção), na ação repetida (v99), com o herói a 0
  PV (o motor só faz o teste contra a morte) e na ação sem risco (escada, porta, andar, conversar,
  perguntar), fora de combate e sem perigo no texto nem avisado. A ação sem risco tem só a narração, curta.
- **Cuidado**: verbos de violência, fuga, roubo, ameaça ou arma na frase ("vou até o guarda e o esfaqueio")
  tiram a ação dessa lista e ela vai à IA como sempre.

## 5. Fila de provedores

- **Escolhi**: ordem padrão Gemini principal → reservas do Gemini (mesma chave, Flash-Lite primeiro) → Groq
  `openai/gpt-oss-120b` → Hugging Face → OpenRouter `:free` → Cloudflare (se já configurado). 429, 402, 503,
  modelo inexistente e resposta ruim passam **na hora**; chave recusada pula também os outros modelos da
  mesma chave (antes parava o turno). Todos com 429: 1 retentativa curta, só se o `Retry-After` for de até 4
  s (sem cabeçalho, 1 s) e couber no prazo.
- **Hugging Face**: pela API compatível com OpenAI (`router.huggingface.co/v1`) com
  `deepseek-ai/DeepSeek-V4.1-Flash:fastest`, o exemplo atual da documentação; configurável em `LLM_HF_MODEL`.
- **Sem serviço pago**: só planos grátis; o OpenRouter continua exigindo id `:free`.

## 6. Orçamento do turno

- **Escolhi**: 20 s para todas as chamadas do turno somadas (`NARRADOR_ORCAMENTO_SEGUNDOS`). O provedor que
  não manda o 1º texto tem o prazo do 1º token menos 6 s guardados para o próximo; dois provedores lentos
  encerram. A reescrita da cena só roda se sobrarem 5 s.
- **Compatível**: as variáveis antigas de prazo continuam valendo; o orçamento novo só corta o que passaria
  de 20 s.

## 7. Herói a 1 PV

- **Escolhi**: dano de cenário sem aviso só para em 1 PV quando o herói tem folga (2 PV ou mais). A 1 PV o
  dano vale, ele cai, os testes contra a morte recomeçam do zero e a Derrota vale. O recuo do Rancor fora de
  combate mantém o piso de 1 PV (a técnica do próprio herói nunca o derruba sozinha).
- **Inconsciente**: só existe a 0 PV. O árbitro não pode mais pedir essa condição numa falha.

## 8. Versão dos estáticos

- **Escolhi**: o hash do conteúdo, calculado pelo servidor ao servir HTML/JS/CSS (e refeito quando o
  arquivo muda), em vez de um passo de build.
- **Por quê**: o projeto não tem build (o Dockerfile só copia `static/`); o hash do arquivo muda sozinho a
  cada deploy que muda o arquivo e não muda quando o arquivo é o mesmo (o cache de um ano continua valendo).
  O commit mudaria a URL de tudo a cada deploy, mesmo sem mudança.

# Fila de provedores do narrador

Tomadas sem a Sasa, como pedido: a opção mais simples e mais justa para o jogador.

## 1. Onde guardar a pausa de cada provedor

- **Escolhi**: em memória, no processo (`app/fila_provedores.py`). O uso do dia (peso do rodízio) vem do
  banco (`narrador_uso`), então sobrevive a um reinício.
- **Por quê**: o jogo roda num processo só; reiniciar esquece a pausa, e o primeiro pedido a um provedor
  ainda esgotado volta a pausá-lo, ao custo de 1 chamada. Guardar no SQLite pediria tabela e limpeza para
  ganhar essa chamada.
- **Alternativa**: SQLite (sobrevive a reinício; mais código e uma escrita por falha).

## 2. Até quando pausar

- **Escolhi**: `Retry-After` (cabeçalho ou "retry in Ns" no corpo do Gemini) quando vem; limite diário até o
  reset informado pela Sasa (Gemini 05:00, OpenRouter e Cloudflare 21:00 de Brasília); Groq pelo tempo que
  ele escreve na mensagem ("try again in 7m54s", a janela dele é móvel; sem tempo, 1 h); Hugging Face até o
  dia 1º do mês seguinte (os créditos grátis são mensais); 429 sem pista nenhuma: 60 s. Chave recusada ou
  modelo inexistente: 15 min. Timeout e 503 não pausam (costumam passar sozinhos).
- **Como sei que é diário**: palavras do erro de cada provedor ("PerDay" no Gemini, "free-models-per-day" no
  OpenRouter, "daily free allocation"/4006 no Cloudflare, "tokens per day (TPD)" no Groq). Se a mensagem
  mudar, o pior caso é pausar 60 s e tentar de novo.
- **Pausa por modelo**: o Gemini tem cota separada por modelo, então o Flash-Lite esgotado não tira as
  reservas do Gemini da fila. Os outros provedores usam um modelo só, então dá no mesmo.

## 3. Rodízio

- **Escolhi**: cada pedido vai primeiro ao provedor que gastou a **menor fração da capacidade do dia**
  (chamadas de hoje ÷ peso em `NARRADOR_PESOS`); o 1º da fila (Gemini) ganha uma folga de 0,25
  (`NARRADOR_PREFERENCIA`): vai primeiro até gastar 25 pontos percentuais a mais que os outros. Os demais
  provedores da fila continuam como reserva na mesma chamada, nessa ordem.
- **Por quê**: todos acabam perto da mesma hora em vez de um esgotar e o resto ficar parado, e o Gemini (o
  melhor narrador) continua sendo o mais usado enquanto tem folga. Sem estado novo além do contador do dia.
- **Pesos padrão (turnos/dia, estimados)**: Gemini 250, Groq 100 (200 mil tokens/dia ÷ ~1.800 por turno),
  Hugging Face 10 (créditos mensais pequenos), OpenRouter 50 (50 pedidos/dia nos modelos `:free` sem
  crédito), Cloudflare 300 (10 mil neurônios/dia; o Llama 8B gasta ~17 por turno, mas é o mais fraco, então
  ficou abaixo do teto). Ajuste em `NARRADOR_PESOS` olhando o painel.
- **Alternativas**: sorteio ponderado (menos previsível nos testes e no painel); round-robin puro (gasta o
  Hugging Face, que tem pouquíssimo, no mesmo ritmo do Gemini).

## 3b. Gemma por último (staging, 14/12/2026)

- **Causa**: com Groq e Cloudflare em pausa, o rodízio punha o `gemma-4-31b-it` na frente (peso 350 contra
  250 dos Flash-Lite). Ele levava 14-20 s sem 1º texto, o `gemma-4-26b` ficava com o resto e o turno da
  campanha em grupo terminava em erro aos 20 s, enquanto os Flash-Lite respondiam em 2-5 s.
- **Escolhi**: slots lentos (`NARRADOR_LENTOS`, padrão `gemini:gemma-`) vão para o fim da fila, atrás de
  todo slot rápido livre, qualquer que seja o rodízio. Não saem da fila: com os rápidos em pausa ou com
  cota esgotada, os Gemma respondem. Um lento que não é o último da fila tem no máximo
  `NARRADOR_LENTO_SEGUNDOS` (9 s) para o 1º texto, para sobrar prazo ao próximo; o último fica com o resto.
- **Mantido**: a decisão 3 dos ajustes de cota. Ação sem teste claro (olhar, conversar) sem nenhum provedor a
  tempo continua dando o aviso de "tente de novo" sem gastar o turno, em vez da narração de reserva.
- **Alternativas**: tirar os Gemma da fila (perde a reserva com a maior cota do dia); baixar o peso deles
  (o rodízio ainda os poria na frente quando os Flash-Lite tivessem gastado mais).

## 4. Tokens por minuto

- **Escolhi**: estimar entrada (4 caracteres por token) **mais o `max_tokens` do pedido** e somar numa janela
  de 60 s por provedor. Groq 8.000 por padrão (`NARRADOR_TPM`).
- **Por quê**: a documentação do Groq não diz se o `max_tokens` conta; contar é o lado seguro (evita um 429
  que custaria tempo ao jogador). Na prática o Groq aguenta ~1 turno por minuto na chamada única (~3.800 de entrada + 1.100 de teto).

## 5. "Muitas mesas"

- **Causa**: o aviso vinha do gateway quando o último provedor da fila respondia 429. Com só o Gemini
  configurado e a cota diária dele esgotada, **todo** turno batia nos 3 modelos, levava 429 e mostrava o
  aviso, com uma mesa só e por horas (até o reset das 05:00), embora dissesse "uns segundos". Uma ação
  repetida depois de um erro também chamava a IA, porque o turno que falhou não foi gravado e a frase não
  contava como repetida.
- **Escolhi**: (a) a ação repetida e o turno sem nenhum provedor livre passam **antes** do limitador (não
  pedem vaga nem esperam); (b) o aviso só sai quando todos os provedores estão em pausa ou no limite do
  minuto, e diz o tempo real até o primeiro voltar ("tente de novo em ~X min"); (c) com dado a rolar (ataque,
  técnica, esconder...), sai a narração de reserva com o resultado do motor em vez do aviso (decisão 3 da
  cota, mantida); (d) o limitador de vagas (`LLM_MAX_CONCURRENCY`, 20 narrações ao mesmo tempo) continua
  como proteção do servidor e, se lotar, dá o mesmo aviso com o tempo estimado.

## 6. Mesma qualidade em todos

- **Escolhi**: o gateway recebe o validador do formato (o mesmo da chamada única, `ler_resposta_unica`, ou
  "tem `teste`" no árbitro). A correção leve é a de sempre (`extrair_json`: tira o bloco \`\`\`json, o texto em
  volta e a vírgula sobrando). Se ainda não servir, vai ao próximo provedor (antes ficava no mesmo e caía no
  caminho seguro, gastando outra chamada). Todos recebem exatamente as mesmas mensagens.
- **Prompt enxuto**: histórico de 900 → 600 tokens e 6 → 4 mensagens recentes, resumo e memória de 450 → 300.
  **Não cortei as regras do narrador**: a parte fixa (regras + árbitro + formato) tem ~2.350 tokens
  estimados, então ~1.500 de entrada não cabe sem reescrever as regras do jogo, o que muda a qualidade da
  narração e pede revisão da Sasa. A medição com 12 turnos dá ~3.800 tokens por chamada única (2.350 fixos +
  ~1.450 de ficha, mundo, roteiro e histórico).

## 7. Limite diário por jogador

- **Escolhi**: conta só o turno que **usou a IA e foi gravado** (abertura inclusive). Ação repetida,
  narração de reserva e turno que falhou não contam, e a ação repetida continua funcionando depois do limite.
  O dia é o do jogo (meia-noite de Brasília). Vale para missões e sagas solo; duelos e campanha em grupo
  ficam de fora (já contam na cota do plano, e lá o turno é por rodada de vários jogadores).
- **Mensagem**: "Você usou os 40 turnos com narrador de hoje. Eles renovam à meia-noite (horário de
  Brasília), daqui a cerca de N h. Sua ação, seu turno e sua vida não foram gastos." Sem botão de compra.
- **Fora do limite**: contas marcadas como teste no painel e quem está em `ADMIN_USUARIOS`.
- **Pro (13/12/2026)**: a Sasa marcou contas como Pro e elas continuavam presas aos 40. O Pro ativo (plano
  `paid` gravado ou `pro_ate` no futuro) passa a usar `NARRADOR_TURNOS_IA_DIA_PRO`, padrão 0 = sem teto. A Loja
  diz "Turnos com narrador sem limite diário" quando é sem teto. Substitui a regra da UX5-01 (limite igual
  para todos). O painel ADM mostra o plano de cada conta, o total de Pro ativos e o filtro "Só contas Pro".


# Fase 0: a primeira missão de ponta a ponta (branch `fase-0-missao-farol`)

Playtest de 05/12/2026 (conta `caju_teste`, "O sinal do farol"): a missão travou em 2/3. Teste de ponta a
ponta em `tests/test_fase0_missao_farol.py`, com o narrador roteirizado que de propósito não marca o fim.

## 1. Decisão final reconhecida pelo motor

- **Escolhi**: com os marcos narrativo e de inimigo já cumpridos **antes** do turno, a frase do jogador que
  decide o destino citando o objeto do objetivo (`decisao_final_explicita`) marca o objetivo final e conclui
  a missão, mesmo que o narrador não mande `marcos` nem `objetivoStatus`. Pergunta (termina em "?") não
  decide; o nome do inimigo ("Guardião") não conta como o verbo "guardar".
- **Por quê**: o narrador falha ou esquece o campo; a escolha é do jogador e o texto dele é a prova.
- **Alternativas**: botão de escolha com destinos fixos (tira a liberdade do texto); aceitar no mesmo turno
  em que o Guardião foi superado (abria a missão no gesto de "mostrar a caixa").

## 2 e 5. Cena atual e viagem

- **Escolhi**: o mapa da missão é a fonte dos lugares. `world.local` começa na entrada; `locaisVisitados`
  (campo novo, padrão seguro: só a entrada) guarda os pontos onde o herói esteve. Ir a um ponto visitado
  (por nome, apelido do mapa, NPC que está lá, ou "Ir para cá" no mapa) troca a cena no motor antes da
  rolagem e do alcance de diálogo; nesse turno a narração não muda o lugar. A região inteira ("Porto de
  Véspera") não substitui o ponto atual. Sem ponto conhecido, o mapa fica no último visitado (antes ia para o
  próximo objetivo, o que causava "cabeçalho no cais, mapa no farol").
- **Fora daqui**: ir a um lugar ainda não visitado continua com a narração (a regra antiga).

## 7. Acordo com inimigo alerta

- **Escolhi**: inimigo ativo sem iniciativa rolada e o herói abre com negociação: sem iniciativa antes da
  ação. Acordo aceito: o inimigo é superado e não há combate. Acordo recusado: o inimigo usa a vez e a
  iniciativa rola depois, como numa luta que o outro lado começou.

## 3 e 4. Furtividade e iniciativa

- "Sem ser notado/visto", "me escondo", "furtivo" viram Furtividade (Agilidade) no motor, sobrescrevendo a
  perícia do árbitro (rótulo da mesa, perícia e atributo saem dessa intenção). "Rastros escondidos" não.
- `bonus_de_iniciativa` (app/engine/math.py) é a conta única: rolagem, mesa, ficha e duelo. Não reproduzi o
  "d20+1" do relato; as três telas agora vêm da mesma função e há teste comparando-as.

## 8 a 14. Pequenos

- "Mafra" não existe no código nem nos dados: o objetivo vem só de `app/missions.py` (teste de fonte única).
- Narração de reserva cita a ação do jogador e a cena (lugar e quem acompanha), sem inventar resultado.
- Nome conhecido grudado na palavra seguinte ganha espaço no servidor; o campo de ação junta espaços duplos.
- Habilidades com escolha que o motor ainda não aplica (Estilo de Luta, Maestria de Arma) aparecem como
  "chega numa próxima atualização", não como passo pendente. A escolha de verdade é da Fase 2 (maestria).
- Retrato da ficha diferente do boneco do inventário: exige rever o sistema de retratos; ficou para depois.


# Fase 1: polir o combate (branch `fase-1-combate`)

Teste do critério de aceite em `tests/test_fase1_combate.py`, só com chamadas do motor: um turno com ação +
ação bônus + reação, um ataque contra alvo em cobertura e uma concentração quebrada por dano.

## Economia de ação

- Escolha da Sasa: tudo numa mensagem. Ação e ação bônus no mesmo texto; a reação continua automática.
- `world["turno"]` é a fonte; `acaoBonusUsada` e `reacaoUsada` seguem sincronizados (saves antigos que só
  têm esses campos contam como gastos). Recusa não gasta a ação.
- Divergência do SRD 5.2: o movimento não é um recurso separado (o jogo usa zonas, não metros). Mudar de
  zona é livre, exceto em terreno difícil, onde custa a ação (no SRD, custa o dobro de deslocamento).
- Divergência: uma segunda ação principal no mesmo texto não é jogada; o motor avisa. Só a técnica citada
  pelo nome é detectada numa mensagem que virou ataque.

## Cobertura, luz e terreno

- Cobertura do herói fora do teto do bônus temporário de CA: é posição, tem preço (longe do corpo a corpo,
  some ao mover) e não vem de item nem de raridade.
- "Me escondo atrás de…" continua sendo Furtividade; cobertura só com "busco cobertura" ou "me abrigo/protejo atrás".
- Lanterna sem item no inventário: a luz é da cena, e o preço (ser visto) vale para todos.
- No escuro, só os ataques à distância do herói têm Desvantagem. Os inimigos ainda não têm ataque à
  distância no motor; quando tiverem, a mesma regra vale para eles.

## Concentração

- Ponteiro Parado ficou de fora: dura 1 rodada, a concentração não mudaria nada.
- Dano que o herói sofre fora do ataque inimigo (perigo, preço de técnica) também pede a salvaguarda, no fim do turno.

## Inspiração Heroica

- Antes, o gatilho do sucesso com margem valia uma vez na vida do herói. Agora volta a valer a cada
  descanso longo (o SRD deixa a concessão com o mestre; uma vez por descanso evita farmar).
- Rerrolar depois do resultado vale só para teste e salvaguarda. Ataque e técnica rerrolam se a
  inspiração for pedida no mesmo texto da ação (rerrolar depois mudaria dano já aplicado).

