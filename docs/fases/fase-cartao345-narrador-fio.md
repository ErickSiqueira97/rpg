# Cartão 345 · BLOQUEADOR: o narrador perde o fio de novo (reteste do 329 falhou depois do #746)

Branch `caju/cartao345-narrador-fio`, base main `e3406a2e`, PR #752 (draft). Conta 3. Sem merge.

## O caso (Quati, 30/12, caça solo A–S)

Na Longa Geada de Vau das Candeias (evento Grimdale), a frase livre "ataco golpe direto" virou o atalho do chefe com
spoiler; a matilha sumiu; Gerlo teleportou; os objetivos seguiram "em falta" depois do sucesso. O cartão pede as três
pernas juntas: conversão da ação livre, persistência de NPC/grupo e baixa de objetivo.

## O que o 329 (#746) já corrigiu e não se repete aqui

O histórico do narrador guardava só o começo de cada cena; agora guarda o fim. Isso é o fio entre turnos do texto.
O 345 não é texto perdido: é o motor convertendo a ação para o lugar errado (ver causa raiz).

## Checkpoint (fonte da verdade)

- [x] 0. Leitura da evidência (329, 290, 326, 321) e do conteúdo da Geada
- [x] 1. Reprodução determinística pela API na main e3406a2e
- [x] 2. Causa raiz nomeada com a reprodução
- [ ] 3. Correção no motor
- [ ] 4. Testes: caso exato + variações + vizinhança
- [ ] 5. Gates: ruff, catraca
- [ ] 6. Push, PR draft, CI
- [ ] 7. Resultado em `conta3-345-resultado.md`

## Reprodução (main e3406a2e, pela API, narrador roteirizado da Geada, d20 fixo em 15)

Abertura → "Sigo para Orla do bosque na bruma…" → "ataco golpe direto" três vezes. O árbitro devolve ataque de Força
(com e sem alvo "lobos da matilha", o resultado é o mesmo):

- golpe 1: `🧭 Atalho direto a Rimo-Pardo: você ainda não tem pista…` — o motor nomeia o chefe, cujo objetivo ainda é
  "Seguir a trilha até onde ela termina" (spoiler), e o golpe na matilha não rola nada;
- golpe 2: `Atalho aceito: −1 PV` + `Você inicia o combate contra Rimo-Pardo` **na Orla do bosque**; o cervo entra no
  painel como presente, ataca com vantagem e o herói cai a 0 PV;
- nos três: `matilhaRepelida = False` e `Falta: romper o cerco da matilha` depois do golpe que acertou;
- o narrador recebe, na casa e na orla, "Gerlo Cardo, o lenhador-guia (fora de cena)" e "NPCs presentes: nenhum",
  embora a abertura mande abrir com Gerlo na porta, com as raquetes, para guiar o herói.

## Causa raiz (uma só, nas três pernas)

O roteiro declara fatos da cena que o motor nunca pôs no estado. Por isso o motor resolve a ação livre contra listas
globais (todos os inimigos, `locais` fixos), e não contra a cena atual (o local e o passo da vez):

1. **Conversão.** A matilha não é inimigo do estado, é um marco `teste_do_motor` (o portão do importador já acusa na
   Geada: "o único combate é o chefe"). `_combat_target` (`app/engine/acao_vida.py`), fora de luta, com um único
   inimigo vivo e um ataque com qualquer complemento ("golpe direto" casa `has_target`), chama `_start_fight` contra
   ele, esteja onde estiver. O chefe fica na Clareira do Altar de Gelo (`story._local_do_inimigo`), mas o golpe na orla
   puxa o cervo para a orla e o aviso do atalho entrega o nome dele.
2. **Baixa.** `teste_do_motor` é, pelo contrato do importador, "o motor marca com um teste de perícia rolado no
   servidor" (`scripts/gerador/entrada.py`), e o portão recusa crédito que "ficaria esperando o narrador". O motor,
   porém, nunca lê o crédito: a baixa de marco narrativo só sai se o narrador mandar `marcos` (ou, desde o 290c, se o
   marco for "de andar"). E o golpe é rolagem `ataque`, que `progresso_do_turno` nem conta como teste. 4 missões, 7
   marcos dependem disso (Geada, Caverna dos Cogumelos, Labirinto dos Espelhos, Minas do Rei sem Sombra).
3. **Presença.** Gerlo tem duas verdades de lugar: a abertura o põe ao lado do herói; o ator só conta presente pelos
   `locais` fixos (campo de neve, garganta, altar). Na casa e na orla ele está "fora de cena" para o narrador (e a trava
   de presença do 326 recusa a prosa que o mostra); no campo de neve ele surge sem evento nenhum. O guia some e
   reaparece: é o teleporte.

## Hipótese inicial (provada acima)

`_combat_target` (`app/engine/acao_vida.py`): fora de luta, com um inimigo registrado só (a besta da missão, o
chefe) e um ataque com qualquer complemento ("ataco golpe direto" casa `has_target`), o motor chama `_start_fight`
contra o chefe, de qualquer ponto do mapa. A matilha não é inimigo do estado (é marco `teste_do_motor`), então o
golpe na matilha vira golpe no chefe.
