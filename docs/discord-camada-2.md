# Discord, camada 2: documento de aplicação (cartão 33)

Passo a passo para a mesa aplicar no servidor **RPG Multiverso** a camada 2: regras, avisos, categorias e
cargos. Este documento não foi aplicado no servidor; ele só descreve o que fazer.

## Leia antes

1. **Fonte do desenho.** O Erick colou o desenho no cartão 33 em 01/01/2027 (arquivo `camada-2-discord.md`,
   aprovado por ele em 23/12/2026; a aplicação foi aprovada em 31/12). Os textos das seções 2.3 a 2.5 estão
   copiados dele **sem nenhuma mudança**. A ordem da seção 4 é a ordem aprovada, com os cuidados de cada passo.
2. **O servidor não foi conferido.** A sessão que escreveu isto não alcança o Discord (a rede dela não abre
   `discord.com`) e não usou o token do bot. O estado atual vem só do que o repositório registra
   (`bot-discord/README.md`, de 22/12, e os links de convite do jogo). O que o repositório não registra está
   como **A CONFERIR** e se levanta no passo 0.
3. **O que o desenho não define está como PENDENTE** (lista completa na seção 6). Item PENDENTE não se aplica,
   nem "do jeito mais provável". Dois ajustes de ordem aparecem como **sugestão**, fora do desenho, e só
   valem com o ok do Erick.

## 1. Estado atual conhecido (pelo repositório)

| Item | Valor | Por que importa |
|---|---|---|
| Servidor | **RPG Multiverso**, id `1578766210970034410` | É o `DISCORD_GUILD_ID` do bot; o bot ignora qualquer outro servidor. |
| Canal de voz **Jogos** | id `1578766211955564570` | É o `DISCORD_CANAL_VOZ_ID` do bot: onde ele narra quando quem deu `!narrar` não está em call. |
| Canal de voz **Lobby** | id `1578766211955564569` | O outro canal de voz do servidor. |
| Bot **RPG Multiverso Narrador#0189** | dentro do servidor | Entra na call de quem deu `!narrar`, lê comandos no chat de texto e responde lá. |
| Convite `https://discord.gg/GfQUvEndq` | fixo no jogo | Está em `static/index.html` em três lugares (botão do login, texto de recuperação de conta, botão do saguão) e nos testes; o `DISCORD_URL` do Easypanel também aponta um convite. |
| Canais de texto e categorias atuais (se `#geral` já existe, por exemplo) | **A CONFERIR** | Canal que já existe não se recria: só se move. |
| Canal para onde o convite `GfQUvEndq` leva | **A CONFERIR** | Convite morre junto com o canal dele. |
| Canal de texto onde a mesa dá `!narrar` | **A CONFERIR** | O bot precisa continuar vendo e escrevendo nele. |

**O que o bot precisa, em cada lugar** (vem do código do `bot-discord/bot.py`):

- No canal de texto onde recebe comandos: **Ver canal** e **Enviar mensagens**. Ele lê o conteúdo das mensagens
  (intenção de conteúdo de mensagem ligada no portal do Discord). Se esse canal cair num canal somente leitura,
  o bot para de responder: dar `!narrar` num canal aberto (por exemplo `#mesas`) ou liberar Enviar mensagens
  para o cargo do bot ali.
- Nos canais de voz onde narra (Jogos e qualquer call de onde chamem): **Ver canal**, **Conectar** e **Falar**.
- Em Palco: **Silenciar membros**, para subir e falar sozinho. Sem ela, ele pede a palavra.

## 2. Estado alvo

### 2.1 Categorias e canais

"Somente leitura" quer dizer, nas permissões do canal: **Enviar mensagens** ❌, **Enviar mensagens em tópicos** ❌,
**Criar tópicos públicos** ❌ e **Criar tópicos privados** ❌. Quem aplica (dono ou Administrador) continua
podendo postar.

| Categoria (nome exato) | Canal | Tipo | Já existe? | Permissões diferentes do padrão |
|---|---|---|---|---|
| `📌 Comece aqui` | `#regras` | texto | novo | somente leitura para `@everyone` e `@Jogador` |
| `📌 Comece aqui` | `#comece-aqui` | texto | A CONFERIR | somente leitura para `@everyone` e `@Jogador` |
| `📌 Comece aqui` | `#narrador-ia` | texto | A CONFERIR | somente leitura para `@everyone` e `@Jogador` |
| `📌 Comece aqui` | `#avisos` | texto | A CONFERIR | somente leitura para `@everyone` e `@Jogador` |
| `💬 Comunidade` | `#geral` | texto | A CONFERIR | nenhuma (aberto) |
| `💬 Comunidade` | `#clipes-e-destaques` | texto | A CONFERIR | nenhuma (aberto) |
| `💬 Comunidade` | `#mesas` | texto | A CONFERIR | nenhuma (aberto) |
| `🛠 Suporte` | `#ajuda` | texto | A CONFERIR | nenhuma (aberto) |
| `🛠 Suporte` | `#sugestoes-e-bugs` | texto | A CONFERIR | nenhuma (aberto) |
| `🔊 Voz` | `Lobby` | voz | **existe** (só mover) | manter as de hoje; o bot segue com Ver canal, Conectar e Falar |
| `🔊 Voz` | `Jogos` | voz | **existe** (só mover) | manter as de hoje; o bot segue com Ver canal, Conectar e Falar |

- O desenho diz "somente leitura para @Jogador". O Discord não dá cargo sozinho a quem entra, então quem ainda
  não tem `@Jogador` cai em `@everyone`. Por isso a trava vai nos dois; sem ela em `@everyone`, quem chegou
  agora escreveria em `#regras`.
- **Tópico de cada canal:** o desenho não traz. PENDENTE; até lá, fica vazio.

### 2.2 Cargos

Nenhum dos cargos abaixo tem poder de moderação. As permissões gerais de cada um ficam como o Discord cria
(as padrão), sem marcar nada de moderação (Gerenciar canais, Gerenciar cargos, Expulsar, Banir, Silenciar,
Gerenciar mensagens, Administrador).

| Cargo (nome exato) | Cor | Quem recebe | Como recebe | Criar agora? |
|---|---|---|---|---|
| `Jogador` | neutra (o tom exato é PENDENTE) | todo mundo que entra (o padrão) | PENDENTE: o Discord não dá sozinho (manual, tela de Integração da Comunidade ou bot) | sim |
| `Apoiador` | PENDENTE | quem tem plano Pro ativo | manual no começo | sim |
| `Trono Vazio` | PENDENTE | os 10 do topo da liga | manual, a cada temporada | sim |
| `Moderação` | PENDENTE | alguém de confiança | manual | **não**: só quando houver essa pessoa; permissões PENDENTE |
| cargo automático do bot | não mexer | só o bot | já existe | não apagar |

### 2.3 Texto de `#regras` (postar e fixar)

```text
**Regras do servidor** 📜

1. **Respeito primeiro.** Sem ofensa, preconceito ou assédio. Discordância sobre o jogo é bem-vinda; ataque a pessoa, não.
2. **Nada de spam.** Divulgação de outros projetos só com permissão da moderação.
3. **Sem conteúdo impróprio.** Nada de NSFW, gore ou material ilegal.
4. **Bugs e sugestões têm canal próprio:** #sugestoes-e-bugs. Travou no jogo? #ajuda.
5. **Não compartilhe dados pessoais** (seus ou de outros) no servidor.
6. **O jogo é justo por desenho:** quem decide dados, dano e rank é o motor, não a IA. Explorar bug para subir no ranking = remoção do servidor e da conta pode ser avaliada.

Quem descumpre recebe aviso; reincidência = remoção. Bom jogo! 🎲
```

### 2.4 Primeiro post de `#avisos` (anúncio de abertura)

```text
**O servidor do RPG Multiverso está aberto!** 🎲

Aqui é a casa oficial do jogo. Para começar:
- Leia o tutorial em #comece-aqui
- Entenda o narrador de IA e os limites de turno em #narrador-ia
- Travou em algo? #ajuda
- Quer montar mesa com a galera? #mesas
- Achou bug ou teve ideia? #sugestoes-e-bugs

**Novidades recentes no jogo:**
- **Rankings no ar:** a Temporada 1 das ligas ranqueadas já está contando — dispute Fragmentos, suba do Recruta da Guilda até o Trono Vazio e apareça no painel de posições.
- **Voz do narrador:** ative em Aparência e ouça a história narrada, com emoção e vozes diferentes para os personagens.
- **Balanceamento:** as classes foram reajustadas para o combate ficar justo em todos os ranks.

O jogo roda direto no navegador do celular, sem instalar nada. Bom jogo — e que os dados estejam com você!
```

Antes de postar, conferir no jogo em produção (o texto não muda, só se confere):

- **Temporada 1 contando:** a liga só começa com `RPG_LIGA_INICIO` definido (`docs/rankings.md`), e a fila de
  01/01 tem o cartão 424, "Rankings com as ligas vazias em produção". Se a aba Rankings não mostrar a temporada
  em curso, o anúncio espera e o Erick decide.
- **Voz em Aparência:** confere com o código (Aparência › aba Voz › "Ler a narração em voz alta").

### 2.5 Boas-vindas para fixar no `#geral`

```text
**Chegou agora?** 👋 Comece pelo #comece-aqui (tutorial completo) e pelo #narrador-ia (como funciona a IA e os limites de turno). Depois se apresenta aqui no #geral: qual herói você criou e em que saga está? 🎲
```

O anúncio e as boas-vindas mandam as pessoas para `#comece-aqui` (tutorial) e `#narrador-ia`. O texto desses
dois canais **não está no desenho** e é PENDENTE.

## 3. O que não apagar nem mexer

- **Canal de voz Jogos: não apagar, não recriar, não renomear, não mexer nas permissões.** O id dele está no app
  do bot no Easypanel; canal recriado ganha id novo e o bot passa a procurar um canal que não existe. O único
  movimento previsto é arrastar para `🔊 Voz` (não muda o id).
- **Canal de voz Lobby: não apagar.** Só arrastar para `🔊 Voz`.
- **Convite `GfQUvEndq` e o canal para onde ele leva: não apagar o canal nem revogar o convite.** O link está
  fixo no jogo (login, recuperação de conta e saguão). O convite permanente do passo 6, se sair, é outro
  convite; não substitui este no jogo.
- **Cargo automático do bot: não apagar** nem tirar dele as permissões da seção 1.
- **Canal de texto onde a mesa dá `!narrar`: não apagar**, e o bot continua vendo e escrevendo nele.
- **Canais que já existem: não recriar.** Se o passo 0 achar `#geral` (ou outro da tabela 2.1), ele só é movido.
  Mensagens já fixadas e histórico: não apagar.
- **Dono e quem tem Administrador hoje: não tirar Administrador** durante a aplicação.

## 4. Ordem de aplicação (a aprovada)

0. **Foto do estado atual (não muda nada).**
   - Print da lista de canais e categorias, inteira.
   - Configurações do servidor › **Cargos**: print da lista e das permissões de cada cargo, inclusive `@everyone`.
   - Em cada canal existente: Editar canal › **Permissões**, print.
   - Configurações do servidor › **Convites**: anotar para qual canal aponta o `GfQUvEndq`.
   - Anotar o canal onde a mesa dá `!narrar` e as mensagens fixadas.
   - Preencher os **A CONFERIR** das seções 1 e 2.1.
1. **Criar `#regras`, postar o texto da 2.3 e fixar.**
   - Na lista de canais, **+** › Texto › nome `regras`. Ele nasce solto e vai para a categoria no passo 4.
   - Colar o texto da 2.3 exatamente como está e enviar. Passar o mouse na mensagem › **⋯** › **Fixar mensagem**.
   - A mensagem sai no nome de quem posta (quem posta é PENDENTE, seção 6).
   - Sugestão (fora do desenho, precisa do ok do Erick): já aqui, pôr a trava de somente leitura de
     `@everyone` em `#regras`. Pela ordem aprovada ela só vem no passo 5, e até lá qualquer um escreve no canal.
2. **Postar o anúncio da 2.4 em `#avisos`.** Se `#avisos` não existir, criar (**+** › Texto › `avisos`) antes.
   Fazer as duas conferências da 2.4 antes de enviar.
3. **Fixar as boas-vindas da 2.5 no `#geral`.** Se `#geral` não existir, criar. Enviar e fixar como no passo 1.
4. **Criar as categorias e mover os canais.**
   - Clique direito na lista de canais › **Criar categoria**, uma por vez, com os nomes exatos da 2.1
     (com o emoji).
   - Criar os canais que faltam da 2.1, cada um dentro da sua categoria.
   - Arrastar os existentes (`#regras`, `#avisos`, `#geral`, Lobby, Jogos e outros da 2.1) para as categorias.
     Quando o Discord perguntar se sincroniza as permissões com a categoria: em Lobby e Jogos, **manter as do
     canal**; nos demais, tanto faz, porque a trava vem no passo 5.
   - Logo depois: `!status` num canal de texto, e numa call `!narrar <código-da-sala>` e `!calar`. O bot tem
     que responder, entrar e sair.
   - **Conferir os links.** As três mensagens dos passos 1 a 3 citam canais que só passam a existir agora.
     Abrir cada uma: se algum `#canal` não estiver clicável, **Editar mensagem**, apagar só aquele nome, digitar
     `#` e escolher o canal no menu. O texto continua o mesmo. (Sugestão, fora do desenho: criar os canais
     vazios antes do passo 1 evita essa edição.)
5. **Criar os cargos e ajustar as permissões.**
   - Configurações do servidor › Cargos › **Criar cargo**: `Jogador`, `Apoiador` e `Trono Vazio`, com as cores
     da 2.2 (as PENDENTE ficam na cor padrão até o Erick decidir). `Moderação` não se cria agora.
   - Em `#regras`, `#comece-aqui`, `#narrador-ia` e `#avisos`: Editar canal › Permissões › adicionar
     `@everyone` e `Jogador` › negar as quatro permissões de "somente leitura" (2.1).
   - Conferir: Cargos › `Jogador` › **Ver servidor como cargo**. Nos quatro canais de `📌 Comece aqui` não pode
     haver caixa de escrever; nos demais, sim. Sair da visualização.
   - Dar os cargos: `Jogador` a quem já está no servidor (como, para quem entra depois, é PENDENTE); `Apoiador`
     a quem tem Pro ativo; `Trono Vazio` aos 10 do topo, quando houver temporada fechada.
6. **Convite permanente (opcional, PENDENTE).** Só com um "pode" novo do Erick. Se vier: Editar canal
   `#comece-aqui` › **Convites** › criar convite › **Expira em: Nunca**, **Máximo de usos: Sem limite**. Não
   trocar o link do jogo por ele sem decisão à parte.
7. **Prova final.** Abrir `https://discord.gg/GfQUvEndq` numa aba anônima (tem que mostrar o servidor),
   repetir `!status`, `!narrar` e `!calar`, e tirar uma foto nova do estado.

## 5. Como desfazer

O **Registro de auditoria** (Configurações do servidor › Registro de auditoria) lista cada mudança com quem fez e
quando. A foto do passo 0 é a referência do "antes".

| Se deu errado em | Como desfazer |
|---|---|
| Mensagem postada ou fixada (passos 1 a 3) | **⋯** › Desafixar, e **⋯** › Excluir mensagem. Republicar com o texto certo da seção 2. |
| Canal novo (passos 1 a 4) | Apagar só os que a 2.1 e o passo 0 marcam como novos. Nunca os existentes. |
| Categoria nova (passo 4) | Tirar os canais de dentro (arrastar para fora) e apagar a categoria. |
| Canal existente movido (passo 4) | Arrastar de volta e refazer as permissões do canal pela foto do passo 0. |
| Cargo criado ou dado errado (passo 5) | Tirar o cargo da pessoa pelo perfil; ou apagar o cargo (some de todos e das permissões de canal). |
| Trava de leitura errada (passo 5) | Editar canal › Permissões › voltar para a foto do passo 0. |
| Convite permanente (passo 6) | Configurações do servidor › Convites › revogar **só o novo**. Nunca o `GfQUvEndq`. |
| Bot parou de responder ou de entrar | Conferir, no canal em questão, Ver canal, Enviar mensagens, Conectar e Falar do cargo do bot (seção 1). |
| Canal Jogos apagado por engano | Criar um canal de voz novo e trocar `DISCORD_CANAL_VOZ_ID` no app do bot no Easypanel pelo id novo (ver `bot-discord/README.md`). Passo do Caju. |
| Convite `GfQUvEndq` morreu | Criar convite novo sem validade e sem limite de usos, trocar o link em `static/index.html` e nos testes que conferem o link (PR), e trocar o `DISCORD_URL` no Easypanel. |

## 6. O que depende do Erick (PENDENTE)

1. **Cores:** o tom exato do "neutro" de `Jogador`, e as cores de `Apoiador` e `Trono Vazio`.
2. **Como `Jogador` chega em quem entra:** o Discord não dá cargo sozinho (manual, Integração da Comunidade ou bot).
3. **Textos de `#comece-aqui` (tutorial) e `#narrador-ia`:** o anúncio e as boas-vindas mandam as pessoas para lá.
4. **Tópicos dos canais:** o desenho não traz; até lá, vazios.
5. **Quem posta** as três mensagens (elas saem no nome de quem posta).
6. **Anúncio:** se a Temporada 1 não estiver contando em produção, se o anúncio espera ou sai assim.
7. **Convite permanente:** precisa de um "pode" novo.
8. **`Moderação`:** quem recebe e quais permissões, quando houver alguém.
9. **Duas sugestões fora do desenho:** pôr a trava de leitura em `#regras` já no passo 1; e criar os canais
   vazios antes do passo 1 para os `#canais` das mensagens já nascerem clicáveis.
