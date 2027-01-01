# Discord, camada 2: documento de aplicação (cartão 33)

Passo a passo para a mesa aplicar no servidor **RPG Multiverso** a camada 2 que o Erick aprovou em 31/12:
regras, categorias e cargos. Este documento não foi aplicado no servidor; ele só descreve o que fazer.

## Leia antes: como este documento foi montado

1. **O servidor não foi conferido.** A sessão que escreveu isto não alcança o Discord (a rede dela não abre
   `discord.com`) e não usou o token do bot. O "estado atual" abaixo vem só do que o repositório registra
   (`bot-discord/README.md`, atualizado em 22/12, e os links de convite do jogo). Tudo que o repositório não
   registra aparece como **A CONFERIR** e é levantado no passo 0.
2. **O desenho aprovado não foi encontrado.** O texto das regras, os nomes das categorias e canais e os nomes,
   cores e permissões dos cargos aprovados em 31/12 não estão no repositório (docs/, raiz, PRs, issues,
   branches) nem nas conversas que a sessão consegue ler. A fila de 31/12 só diz "33 Discord camada 2".
   O mais provável é que estejam no cartão 33 do Painel.
3. **Por isso, todo conteúdo está PENDENTE.** Nenhum texto de regra, nome de canal ou nome de cargo foi
   inventado. O que este documento já entrega pronto: as dependências do jogo e do bot no servidor, a ordem
   segura de aplicação, o que não apagar nem mexer, e como desfazer cada passo.

**Como destravar:** quem tem o desenho aprovado copia cada item para as tabelas da seção 2, troca
`PENDENTE` por `aprovado 31/12` e abre um PR com essa mudança. Só se aplica no servidor item marcado
`aprovado 31/12`. Item que continuar `PENDENTE` não se aplica, nem "do jeito mais provável".

## 1. Estado atual conhecido (pelo repositório)

| Item | Valor | Por que importa |
|---|---|---|
| Servidor | **RPG Multiverso**, id `1578766210970034410` | É o `DISCORD_GUILD_ID` do bot; o bot ignora qualquer outro servidor. |
| Canal de voz **Jogos** | id `1578766211955564570` | É o `DISCORD_CANAL_VOZ_ID` do bot: onde ele narra quando quem deu `!narrar` não está em call. |
| Canal de voz **Lobby** | id `1578766211955564569` | O outro canal de voz do servidor (registrado em 22/12). |
| Bot **RPG Multiverso Narrador#0189** | dentro do servidor | Entra na call de quem deu `!narrar`, lê comandos no chat de texto e responde lá. |
| Convite `https://discord.gg/GfQUvEndq` | fixo no jogo | Está em `static/index.html` em três lugares (botão do login, texto de recuperação de conta, botão do saguão) e nos testes; o `DISCORD_URL` do Easypanel também aponta um convite. |
| Canais de texto, categorias, cargos atuais | **A CONFERIR** | O repositório não registra. Levantar no passo 0. |
| Canal para onde o convite leva | **A CONFERIR** | Convite morre junto com o canal dele. |
| Canal(is) de texto onde a mesa dá `!narrar` | **A CONFERIR** | O bot precisa continuar vendo e escrevendo nele. |

**O que o bot precisa, em cada lugar** (vem do código do `bot-discord/bot.py`):

- No canal de texto onde recebe comandos: **Ver canal** e **Enviar mensagens**.
  Ele lê o conteúdo das mensagens (intenção de conteúdo de mensagem ligada no portal do Discord).
- Nos canais de voz onde narra (Jogos e qualquer call de onde chamem): **Ver canal**, **Conectar** e **Falar**.
- Em Palco: **Silenciar membros**, para subir e falar sozinho. Sem ela, ele pede a palavra e alguém da
  moderação precisa aceitar.

## 2. Estado alvo

### 2.1 Regras

| Nº | Texto integral aprovado | Situação |
|---|---|---|
| 1 | PENDENTE | PENDENTE |
| … | PENDENTE | PENDENTE |

| Decisão | Situação |
|---|---|
| Canal onde as regras ficam (nome e categoria) | PENDENTE |
| Publicar como mensagem fixada, como tela de regras da Comunidade do Discord, ou as duas | PENDENTE |
| Quem publica (a mensagem sai com o nome de quem posta) | PENDENTE |

### 2.2 Categorias e canais

Preencher uma linha por canal. "Permissões diferentes do padrão" lista só o que muda em relação à
categoria (por cargo: permitido ou negado).

| Categoria (ordem) | Canal | Tipo | Tópico | Permissões diferentes do padrão | Novo ou existente | Situação |
|---|---|---|---|---|---|---|
| PENDENTE | **Jogos** | voz | — | manter Ver canal, Conectar e Falar para o bot | existente (não recriar) | categoria de destino PENDENTE |
| PENDENTE | **Lobby** | voz | — | manter Ver canal, Conectar e Falar para o bot | existente (não recriar) | categoria de destino PENDENTE |
| PENDENTE | canal de comandos do bot (A CONFERIR) | texto | PENDENTE | manter Ver canal e Enviar mensagens para o bot | existente | PENDENTE |
| PENDENTE | canal do convite (A CONFERIR) | PENDENTE | PENDENTE | PENDENTE | existente (não apagar) | PENDENTE |
| PENDENTE | PENDENTE | PENDENTE | PENDENTE | PENDENTE | novo | PENDENTE |

### 2.3 Cargos

Listar na ordem em que ficam na lista de cargos, de cima para baixo. Um cargo só consegue mexer em cargos
que estão abaixo dele.

| Posição | Nome | Cor | Permissões gerais | Quem recebe | Situação |
|---|---|---|---|---|---|
| PENDENTE | PENDENTE | PENDENTE | PENDENTE | PENDENTE | PENDENTE |
| — | cargo automático do bot (criado pelo Discord ao convidar) | não mexer | não tirar Ver canal, Conectar, Falar, Enviar mensagens | só o bot | existente |
| base | `@everyone` | — | PENDENTE (o que todo mundo pode por padrão) | todos | PENDENTE |

## 3. O que não apagar nem mexer

- **Canal de voz Jogos: não apagar nem recriar.** O id dele está no app do bot no Easypanel. Canal recriado
  ganha id novo, e o bot passa a procurar um canal que não existe. Renomear e mover de categoria não mudam o
  id e são seguros, desde que o bot continue com as permissões da seção 1.
- **Canal de voz Lobby: não apagar.**
- **Canal para onde o convite `GfQUvEndq` leva: não apagar, e o convite não se revoga.** O link está fixo no
  jogo (login, recuperação de conta e saguão). Se o canal sumir, todos esses botões passam a dar "convite
  inválido".
- **Cargo automático do bot: não apagar** nem tirar dele as permissões da seção 1.
- **Canal de texto onde a mesa dá `!narrar`: não apagar**, e o bot continua vendo e escrevendo nele.
- **Mensagens já fixadas e mensagens com histórico de uso: não apagar.** Levantá-las no passo 0.
- **O dono do servidor e quem tem Administrador hoje: não tirar Administrador** durante a aplicação.

## 4. Ordem de aplicação

A ordem é: tirar a foto, criar sem tirar nada de ninguém, testar, e só no fim restringir. Assim ninguém fica
trancado para fora no meio do caminho.

0. **Foto do estado atual (não muda nada).**
   - Print da lista de canais e categorias, inteira.
   - Configurações do servidor › **Cargos**: print da lista e das permissões de cada cargo, inclusive `@everyone`.
   - Em cada canal existente: Editar canal › **Permissões**, print.
   - Configurações do servidor › **Convites**: anotar para qual canal aponta o `GfQUvEndq`.
   - Anotar o canal de texto onde a mesa dá `!narrar` e as mensagens fixadas em cada canal.
   - Preencher os **A CONFERIR** das seções 1 e 2 com o que a foto mostrar.
   - Conferir que nenhum item a aplicar está `PENDENTE`.
1. **Cargos.** Configurações do servidor › Cargos › **Criar cargo**. Para cada cargo aprovado: nome, cor e
   permissões gerais da tabela 2.3. Arrastar para a posição da tabela. **Ainda não atribuir a ninguém.**
2. **Categorias.** Na lista de canais, clique direito › **Criar categoria**, com o nome aprovado. Se a
   categoria for privada, a tela pergunta quais cargos veem: marcar os da tabela. Depois, Editar categoria ›
   Permissões, e acertar as sobrescritas por cargo.
3. **Canais novos.** Em cada categoria, **+** › tipo e nome aprovados. Deixar as permissões sincronizadas com
   a categoria; depois aplicar só as diferenças da coluna "Permissões diferentes do padrão". Editar canal ›
   Visão geral › **Tópico do canal**, com o texto aprovado.
4. **Conferir como cada cargo vê.** Configurações do servidor › Cargos › escolher o cargo › **Ver servidor como
   cargo**. Conferir que cada cargo vê só o que a tabela diz. Sair da visualização.
5. **Mover os canais existentes** (Jogos, Lobby, canal de comandos) para as categorias aprovadas, arrastando.
   Se o Discord perguntar se sincroniza as permissões com a categoria: sincronizar só se a categoria já dá ao
   bot o que a seção 1 pede; senão, manter as permissões do canal. Logo depois, num canal de texto, `!status`,
   e numa call, `!narrar <código-da-sala>` e `!calar`: o bot tem que responder, entrar e sair.
6. **Publicar as regras** com o texto integral aprovado, no canal aprovado, por quem foi definido na tabela
   2.1. Publicar é postar em nome de alguém: só com o texto aprovado pelo Erick, sem ajustes na hora.
7. **Atribuir os cargos** às pessoas, conforme a coluna "Quem recebe".
8. **Por último, restringir `@everyone`**, se o desenho aprovado pedir. Só depois do passo 7, para ninguém
   que precisa de acesso perder acesso antes de ter o cargo.
9. **Prova final:** abrir o convite `https://discord.gg/GfQUvEndq` numa aba anônima (tem que mostrar o
   servidor), repetir o `!status` e o `!narrar`/`!calar`, e tirar uma foto nova do estado.

## 5. Como desfazer

O **Registro de auditoria** (Configurações do servidor › Registro de auditoria) lista cada mudança com quem fez
e quando. É por ele que se acha o que voltar. A foto do passo 0 é a referência do "antes".

| Se deu errado em | Como desfazer |
|---|---|
| Cargo criado (passo 1) | Apagar o cargo. Some dele e das sobrescritas em que aparecia; nada mais muda. |
| Categoria ou canal novo (passos 2 e 3) | Apagar só os novos, conferindo na tabela 2.2 que a linha é "novo". Nunca os existentes. |
| Canal existente movido (passo 5) | Arrastar de volta e refazer as permissões do canal pela foto do passo 0. |
| Regras publicadas (passo 6) | Apagar a mensagem e republicar com o texto certo. |
| Cargo atribuído errado (passo 7) | Perfil da pessoa › tirar o cargo. |
| `@everyone` restrito demais (passo 8) | Voltar as permissões de `@everyone` pela foto do passo 0. |
| Bot parou de responder ou de entrar | Conferir, no canal em questão, Ver canal, Enviar mensagens, Conectar e Falar do cargo do bot (seção 1). |
| Canal Jogos apagado por engano | Criar um canal de voz novo e trocar `DISCORD_CANAL_VOZ_ID` no app do bot no Easypanel pelo id novo (ver `bot-discord/README.md`). Passo do Caju. |
| Convite `GfQUvEndq` morreu | Criar convite novo sem validade e sem limite de usos, trocar o link em `static/index.html` e nos testes que conferem o link (PR), e trocar o `DISCORD_URL` no Easypanel. |

## 6. O que depende do Erick (PENDENTE)

1. O texto integral de cada regra, onde ela fica e quem publica.
2. Os nomes e a ordem das categorias, e os canais de cada uma, com tipo, tópico e permissões.
3. Para onde vão Jogos, Lobby e o canal de comandos do bot.
4. Os cargos: nome, cor, permissões gerais, posição e quem recebe cada um.
5. Se `@everyone` perde alguma permissão que tem hoje.

Se o desenho aprovado estiver no cartão 33 do Painel, basta copiá-lo para as seções 2.1 a 2.3; nada aqui
precisa de decisão nova além do que já foi aprovado.
