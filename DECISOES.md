# Decisões de regra (ajustes gerais de mecânicas)

Tomadas sem a Sasa, como pedido: a opção mais simples e mais justa para o jogador. Cada uma diz o que
escolhi, por quê e as alternativas. Tudo pode ser revertido na revisão.

## Base da branch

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
