# Sistema de design (Fase D1)

As 9 regras valem para todas as telas, no celular (360×640 e 412×892) e no computador. A implementação comum fica na seção "Fase D1" do fim de `static/ux.css`, que é carregado por último. Os acertos de cada tela vêm nas fases D2 (lobby, hub, criação) e D3 (saga, aventuras, campanha, missão e o resto).

## As regras

1. **Um primário, um secundário e um terciário.** O primário é `.botao-selo` (carmim com relevo), o secundário é `.botao-contorno` (carmim contornado) e o terciário é `.botao-icone` (só ícone, ou ícone com rótulo curto, como "‹ Início"). Todos têm a mesma altura (`--botao-altura`, 44 px), o mesmo raio (`--botao-raio`, 0.5rem) e a mesma fonte (IM Fell SC). Os botões de marca (`.botao-marca`: Discord, WhatsApp, Grupo VIP) são um secundário com a cor e o ícone da marca. Nenhum botão é link sublinhado ou itálico, e há um só CTA principal por tela (fora dos cartões).
2. **Uma ação secundária só.** É sempre "Detalhes", com o estilo secundário. O "Ver detalhes" e o link sublinhado saíram do cartão do carrossel.
3. **Uma grade de espaçamento.** `--espaco` (0.75rem) separa blocos e `--espaco-grupo` (0.5rem) separa elementos do mesmo grupo. As margens laterais são as mesmas dos dois lados (`--respiro`).
4. **Uma linha de base comum.** Elementos do mesmo grupo ficam na mesma linha e com a mesma altura. O par do cartão (Jogar + Detalhes) divide a largura meio a meio, com `align-items: stretch`.
5. **Nenhum texto cortado.** Nenhum rótulo some com reticências ou sai da tela por falta de largura. As sugestões da cena viram uma coluna de largura total no celular.
6. **Nenhum vazio morto.** Nenhuma tela termina com um terço vazio: o conteúdo fica centralizado ou vai até o rodapé. No computador o lobby usa a largura (até 100rem) e as coleções viram grade; uma tela com um cartão só ou vazia centraliza o conteúdo e oferece a próxima ação.
7. **Zero redundância.** Nenhuma informação ou ação aparece duas vezes com a mesma função. Por exemplo, o selo "Escolhida para a preparação" saiu, porque a preparação já segue o cartão à vista, e a faixa da Guilda diz só o rank, porque o título já diz "Guilda do Arremate".
8. **Folga no fim da página.** Nada fica escondido atrás do rodapé fixo, que no celular é a barra de abas.
9. **Números consistentes.** O nível é sempre em algarismo arábico, e o mesmo dado sai sempre no mesmo formato. A EB Garamond desenha por padrão o "1" antigo, parecido com um "I", então o corpo usa `font-variant-numeric: lining-nums`. A IM Fell só tem algarismos antigos, então onde há número dentro de texto IM Fell (como o "nível" no cartão do herói) o texto vai em EB Garamond.
10. **Coleções em grade.** Nenhuma tela empilha mais de 3 blocos iguais em coluna no celular. Coleções viram grade, carrossel ou seletor segmentado, e o detalhe de um item abre numa folha de baixo (celular) ou num painel (computador).

## Bloqueio único

Uma saga, um ato ou uma missão bloqueados pelo rank da Guilda **nunca** mostram um Jogar ativo: nem no cartão, nem nos detalhes, nem no mapa. O servidor continua sendo o juiz e recusa o pedido (`409 rank_insuficiente`). A tela só deixa de oferecer o que ele recusaria.

- **Cartão:** no lugar de Jogar, aparece "Ir à Prova" quando o que falta é a Prova. Quando falta outra coisa, fica só "Detalhes".
- **Detalhes da saga:** o ato aparece como "Bloqueado", com o que falta.
- **Mapa:** o servidor marca o ato como `bloqueado` e tira a ação de abrir (`app/mapas.travar_atos_pelo_rank`). Os lugares que abriam esse ato também perdem a ação.
- **Preparação da missão:** mostra o objetivo da missão à vista e o motivo do bloqueio, e "Preparar e iniciar" fica desligado.
- **Campanha em grupo (UX5-01, reteste de 10/12):** o catálogo das campanhas não vem calculado por herói, então o cartão usa `rpgCarrossel.acessoRank`, a mesma conta de `app/guilda.acesso`, com a Guilda resumida que o servidor manda em cada herói de `GET /api/personagens` (`guilda`: rank, semRank, criadoNaGuilda, heroiAntigo). A ficha antiga não traz o bloco `guilda`, e por isso o cartão não pode ler `ficha.ficha.guilda`. Sem o rank, o cartão fica "Bloqueada", com o cadeado e "Rank E exigido", sem botão, e um aviso único no topo diz "Faça a Prova da Guilda para liberar N campanhas" + "Ir à Prova", como na Missão. O herói antigo (criado antes de 08/12) não perde acesso (ver `docs/campanha-em-grupo.md`). Trocar o herói refaz os cartões.
- **Cadeado:** toda trava de cartão (saga, missão e campanha) mostra o mesmo cadeado antes de "Rank X exigido".

## Mensagens e vazios (UX5-01)

- **A linha de status pertence à tela em que nasceu.** Ao trocar de tela (entrada, lobby, missão, mesa de grupo, duelo) ou de aba do lobby, a mensagem velha sai. Uma mensagem dada depois da troca fica.
- **Vazio sempre com caminho:** arte, uma frase e um botão primário. Saga sem herói: "Crie seu herói para começar a Saga" + "Criar herói". Aventuras sem nada: "Nenhuma aventura ainda" + "Ver missões" (ou "Criar herói", sem herói).
- **Sem saldo, o botão de compra fica desligado e diz quanto falta:** "Faltam 30 Runas" ou "Faltam 150 ◆". Nunca um "Comprar" ativo que vai falhar.
- **Oferta só promete o que a regra cumpre.** O texto do Pro lê a configuração do servidor (`/api/diamantes/pacotes` → `regras`).

## Caminho até a Guilda

A faixa "Guilda do Arremate" fica no hub do herói, logo abaixo do cabeçalho. Ela mostra o rank e um botão:

- **Sem rank:** o botão é "Fazer a Prova" e abre Herói → Missão no cartão da Prova.
- **Com rank:** o botão é "Ir à Guilda" e abre Herói → Missão no primeiro contrato liberado.

Do lobby até a Guilda é 1 toque. "Pedir reavaliação" fica na mesma faixa.

## Fase D2: lobby, hub, Mochila e criação

- **Barra de cima:** Feedback, Loja e Aparência têm o mesmo losango (0,6rem), a mesma altura (44 px) e vãos iguais, alinhados à margem direita.
- **Topo do lobby:** o título aparece inteiro. Perfil, Sair e Changelog usam o secundário, com a mesma altura e, no celular, a mesma largura (três colunas).
- **Seus heróis:** Perfil do herói e ⋯ usam o secundário e têm a mesma altura. "Novo personagem" aparece inteiro, em largura total, no fim da fila.
- **Cartão do herói:** a barra de XP ocupa a largura do texto, o losango fica no meio da linha do nome e o nível sai como "nível 1".
- **Ações pendentes:** o título quebra linha em vez de virar reticências, e a barra e o botão têm a mesma largura.
- **Abas do hub:** os vãos entre os rótulos são iguais e o sublinhado tem a largura do texto. O selo da barra de baixo é redondo, com o número no meio.
- **Mochila:**
  - as caixas da grade e os espaços do boneco têm a mesma altura, com o ícone e o rótulo no meio;
  - o rótulo quebra linha em vez de cortar;
  - na grade 3×3 do celular só aparece o fio do espaço escolhido (os outros cruzavam as caixas);
  - "Ampliar" fica abaixo do retrato, na largura dele.
- **Criação:**
  - o rodapé tem um secundário (Detalhar/Voltar) e um primário (Criar herói/Continuar), com a mesma largura. O "Cancelar" saiu, porque repetia o × do topo;
  - as etapas são numeradas de 1 a 5;
  - as descrições de arquétipo e classe aparecem inteiras, e o Conceito tem 3 linhas;
  - depois de escolher o arquétipo, uma linha diz a raça, a classe e a origem que ele trouxe.
- **Nomes:** quebram entre palavras, nunca no meio de uma.
- **Lobby sem herói:** a carta "?" fica no meio do quadro.

A conferência em 360×640 e 412×892 é feita por `scripts/ux/checar-d2.mjs`.

## Fase D3: Saga, Aventuras, Campanha, missão, mapa, Duelos, Amigos e Perfil

- **Carrossel (Saga, Aventuras, Missão, Campanha):**
  - as setas nunca ficam por cima do cartão. No celular, ficam nas pontas da linha das bolinhas; no computador, no vão ao lado do cartão;
  - o par de botões cabe numa linha: "Jogar" (a linha do cartão já diz qual ato é) e "Abrir sala";
  - palavra com hífen ("Corvo-Marinho") não quebra no hífen.
- **Atos:** sempre em algarismos arábicos ("Ato 1"), na tela, no mapa e nos títulos das sagas novas.
- **Saga:** depois de criar o primeiro herói, a Saga, as missões e a Campanha já aparecem sem recarregar.
- **Aventuras:** viram o mesmo carrossel. Cada cartão tem a capa da missão, o herói, a data, os marcos, a vida e o par "Continuar + Detalhes" ("Recomeçar" ou "Rever" quando for o caso). As missões vazias seguem na lista de baixo.
- **Campanha:** "Criar sala" fica no fim do formulário, na largura dele. Antes, fixo, cobria o cartão.
- **Missão:**
  - Início, Ficha e ⋯ usam o secundário, com a mesma altura, e o título quebra linha em vez de cortar;
  - lugar e objetivo aparecem inteiros;
  - Mapa, Missão, Mochila e Diário têm a mesma largura, e o selo "0/3" fica no canto, sem empurrar o rótulo;
  - Vida, PE e XP têm a mesma altura, e o XP diz "até o nível 2";
  - as sugestões ficam em duas colunas no celular, e a narração ganha altura;
  - a narração não hifeniza e mostra uma sombra quando há mais texto para rolar;
  - o campo de ação (sugestões, campo e Agir) fica sempre inteiro na tela, de 320×568 ao computador, com e sem combate, com 2 linhas de sugestões e com o teclado aberto (reteste de 10/12). No celular, quando falta altura, a coluna da cena rola como um todo, a ação fica presa embaixo e a coluna vai até o fim, com a última narração logo acima do campo. Em combate o objetivo sai da tela (fica em Missão). Com o teclado aberto, a aventura tem a altura da parte visível e mostra só a narração e a ação. A conferência é `scripts/ux/checar-combate-celular.mjs`, e o `checar-celular.mjs` tem o estado `jogo-combate`;
  - do pedido do dado até o fim da animação, a ação sai da frente e o dado fica à vista, com "Lançar o d20" no centro. No celular baixo, o painel de combate e o objetivo também saem enquanto o dado rola.
- **Mapa em tela cheia:** com a tela em pé, a carta ocupa a altura toda, centrada em "Você está aqui", e "Enquadrar" mostra a carta inteira. A legenda é espaçada e "Enquadrar" não é cortado.
- **Duelos:** as cinco gemas são losangos iguais, com o mesmo vão, e os números ficam na linha de base. "Enviar desafio" e "Entrar na fila" ocupam a largura do cartão no celular.
- **Amigos:** "Adicionar" tem a mesma altura do campo, e o exemplo do campo cabe inteiro.
- **Perfil:** o sublinhado da aba tem a largura do texto. A barra de conquista ocupa a largura do cartão, com o "1/5" no eixo dela.

A conferência em 360×640, 412×892 e 1280×800 é feita por `scripts/ux/checar-d3.mjs`.

## Zero redundância (UX5-02)

A regra 7 vale assim, depois da auditoria de 09/12:

- **Topo:** um avatar redondo abre o menu da conta (Perfil, Aparência, Feedback, Novidades, Sair e, para o admin, Painel ADM). Cada item aparece uma vez. Logado, o "Aparência" solto da barra some. O sino ao lado junta "sua vez" e os convites (duelo, grupo e amizade), com o número num selo.
- **Herói:** o botão do herói no hub é "Ficha" (o "Perfil" é só o da conta).
- **Lobby:** a boas-vindas só aparece para quem ainda não tem herói. Os atalhos Saga, Duelos e Campanha saíram, porque são abas. O card de retomada ("Continuar") e o "Jogar" do cartão do herói saíram no redesenho de 19/12: a missão começa em Aventuras (ver o fim deste arquivo).
- **Missão do hub:** o cartão só seleciona (borda dourada no centro). A ação é uma só, o CTA fixo: "Preparar e iniciar", ou "Continuar missão" quando ela está em andamento. O cartão bloqueado mostra o cadeado e o rank, sem botão. No topo da lista, um aviso único: "Faça a Prova da Guilda para liberar N missões" + "Ir à Prova". Na aba Missão, a faixa da Guilda mostra só o rank. A Saga segue a mesma regra para os cartões bloqueados.
- **Treino:** saiu do hub e virou o modo "Treino contra bot" em Duelos, com os mesmos endpoints. "Treinar (com XP)" e "Arena (sem XP)" ficam lado a lado em todo tamanho, e a diferença é a linha curta "Arena não dá XP" com o "?" que abre o texto inteiro. No computador (≥75rem), Desafiar, Ranqueada e Treino formam 3 colunas na ordem do HTML, cada cartão com a altura do próprio conteúdo; entre 52 e 75rem o Treino ocupa a linha inteira (reteste do staging e53992b).
- **Tela de jogo:** no celular, Mapa, Missão, Mochila e Diário abrem a folha no painel certo, sem abas internas. No desktop, a coluna mantém as abas com os mesmos nomes ("Mochila", nunca "Inventário").
- **Duelo:** o placar em "VS", com retratos redondos (o toque abre o perfil do jogador), é o único lugar dos lutadores.
- **Loja:** a explicação de Runas e de Diamantes abre no "?" ao lado de cada saldo, uma vez só.
- **Campanha:** um verbo só, "Abrir sala" no cartão; o convite é feito dentro do saguão. "Suas mesas" não repete a mesa que o cartão já leva.
- **Técnicas:** sem o cabeçalho do herói e sem o "Deck N/M" repetido; a Trilha aparece só na aba Trilha.
- **Títulos:** o título que repete a aba ativa fica só para leitor de tela (`visually-hidden`). Na Ficha, a vida aparece uma vez ("PV 8/8").
- **Atualizar:** o duelo e a sala se atualizam sozinhos; no lugar do botão fica o selo "ao vivo".
- **Login:** uma frase de apresentação só.

A conferência é feita por `scripts/ux/checar-ux5-redundancias.mjs` em 360×740, 390×844, 1440×900 e 1920×1080.

## Ícones, contadores, avatares e fechar (UX5-03)

- **Contadores:** sempre redondos (`border-radius: 999px`), com o mesmo tamanho (20 px) e o número no meio. Têm dois jeitos só. Quando a ação é sua (sua vez, convite, pedido de amizade, o sino), o contador é cheio em carmim, com `data-urgente="true"`. Quando é só informativo (aventuras em andamento), vira um ponto dourado de 10 px, e o número fica só para leitor de tela. O selo "duelo esperando" no Início das telas de jogo segue o mesmo desenho.
- **Barra de baixo (celular):** na aba ativa, um fundo de 56×32 (raio padrão) fica atrás do ícone, o ícone fica cheio e o rótulo em carmim. O retângulo dourado e o filete de cima saíram. A área de toque continua com pelo menos 48 px, e a safe-area é respeitada. As abas do desktop usam os mesmos ícones e os mesmos contadores.
- **Ícones:** os 6 ícones da navegação são um conjunto só. Seguem a grade de 24 px, com traço 1.75 e pontas e juntas redondas. Toda cabeça é um `<circle>`, e as três cabeças da Campanha têm o mesmo tamanho. As espadas de Duelos seguem o `swords` do Lucide (ISC), com o crédito em `LICENSES-ASSETS.md`.
- **Avatares:** o rosto do herói principal aparece num círculo de 40 px com uma bolinha de status no canto: verde para online, âmbar para quem está em missão ou campanha (ou, no saguão, ainda escolhendo o herói) e cinza para offline. Isso vale para Amigos, para o "Chamar o grupo", para os assentos do saguão e para o placar do duelo. O placar não tem bolinha, porque o duelo não sabe quem está online. O avatar é feito por `rpgRetrato.avatar(heroi, status)`, e o texto do status continua ao lado do nome.
- **Fechar:** existe um jeito só de fechar, o `.fechar-x`. É um × redondo de 44 px no canto de cima à direita, sempre com `aria-label`. Vale para todo diálogo, folha e detalhe: criação, Loja, Perfil, perfil do herói, Ficha, Feedback, "Missão salva", aviso do deck, folha do jogo, mapa em tela cheia, detalhe do mapa, detalhe da Mochila e da Loja, e as fichas do admin. No mapa em tela cheia do celular, o título fica embaixo, perto do polegar, mas o × fica em cima. "Voltar" fica só em fluxo de etapas e como resposta de confirmação.
- **Admin:** o checkbox segue o tom do jogo: caixa de papel com filete e, quando marcado, fundo carmim com um visto.

A conferência é feita por `scripts/ux/checar-ux5-icones.mjs` em 360×740, 390×844, 1440×900 e 1920×1080.

## Listagens em grade (UX5-04)

- **Folha de baixo:** `rpgFolha.abrir({ titulo, subtitulo, corpo, classe, aoFechar })` (`static/folha.js`) abre o detalhe de um item. No celular é uma folha que sobe de baixo (até 85% da altura, com alça); no computador é um painel centrado de 30rem. Tem o × padrão, fecha tocando fora e devolve o foco a quem abriu. Usam a folha: medalha do Perfil, criatura do Bestiário, item da Loja → Visuais e assento do saguão. As Técnicas mantêm a folha própria (celular) e o painel ao lado (computador).
- **Tiles de número:** estatísticas são tiles (`.stat-tiles > .stat-tile`) com ícone, rótulo curto e número grande, em 3 colunas no celular. Vale para o Perfil, o perfil do herói e os atributos derivados da Ficha (`.stat-ficha`, 2 a 4 por linha, com a fórmula escondida até o toque).
- **Medalhas:** conquistas são uma grade de medalhas (`.medalhas-grade`, 3 por linha no celular) com um anel de progresso em volta da letra. O detalhe vai para a folha.
- **Seletor segmentado:** `.segmentado` é uma pílula de uma linha só que rola para o lado, com o escolhido em carmim e um contador opcional (`.segmentado-conta`). No celular, Duelos (Amistoso, Ranqueada, Treino) mostra um modo por vez; a partir de 48rem o seletor some e tudo aparece. A Campanha (Abrir sala, Entrar com código, Minhas mesas) usa o seletor em toda largura (reteste de 10/12). O Bestiário usa o mesmo seletor para os grupos, com "achadas/total".
- **Grade densa:** o Bestiário tem 4 colunas no celular e 8 no computador, com silhueta para o que não foi encontrado. As Técnicas têm 3 colunas no celular (medalha, nome e estado; o resumo fica no detalhe), e os Mestres ficam num carrossel que rola para o lado. A Loja → Visuais tem 2 colunas no celular, com a prévia quadrada, o nome e o preço; testar e comprar ficam na folha.
- **Faixa e tabela:** duelos que esperam você ficam numa faixa horizontal no topo de Duelos; o ranking é uma tabela Top 10.
- **Carrossel:** com mais de 5 cartões, as bolinhas dão lugar a um contador "1/N". O cartão atual fica centralizado, e no computador as setas ficam fora do cartão.
- **Saguão:** os assentos são uma grade 4×2 (mesa de 8) ou 3×2. Tocar num assento com herói abre a ficha dele na folha (retrato, classe, nível e o registro do perfil público), com as ações embaixo (passar anfitrião, remover, adicionar amigo); assento vazio é "+ Convidar" para o anfitrião. WhatsApp e Discord ficam lado a lado, iguais e em contorno; "Começar" é o único botão cheio e o maior da sala. A conversa é uma gaveta fechada com o balão e o número de mensagens. No celular, "Começar" aparece sem rolar, inclusive em 360×640 (`scripts/ux/checar-sala-espera.mjs`).
- **Ficha:** os fólios são numerados em algarismos (1, 2, 3), seguindo a regra 9.
- **Altura:** em 390×844, Perfil, Bestiário, Técnicas, Duelos e Campanha cabem em até 1,5 tela.

A conferência é feita por `scripts/ux/checar-ux5-listagens.mjs` em 360×740, 390×844, 1440×900 e 1920×1080.

## Layout do computador e espaços (UX5-05)

- **HUD de jogo:** a barra de cima tem uma linha só (44–60 px): avatar (menu da conta), herói escolhido (nome, nível e barra de XP; tocar abre a Tela do Herói), moedas em chips (diamantes e runas; tocar abre a Loja), turnos do dia com ampulheta e o sino. Não há "RPG Multiverso", linha de plano nem a palavra "Loja": o plano mora no menu da conta. Na aventura, no duelo e na mesa do grupo o herói e os turnos saem da barra, porque a própria tela já os mostra.
- **HUD sem sobreposição (reteste de 10/12):** só o nome do herói cede espaço (reticências, no máximo 35% da largura no celular); avatar, moedas, turnos e sino nunca encolhem. Até 336 px os turnos saem da barra e ficam só no menu do avatar. O lobby, o saguão da Campanha e a aventura usam o mesmo HUD: avatar à esquerda, moedas, turnos e sino encostados à direita, numa linha só (a aventura mantém a barra baixa). A conferência é `scripts/ux/checar-hud.mjs` (320, 360, 390, 412 e 1440 px, nome de 40 letras, 9999 ◆, 99999 Runas e 40/40).
- **Largura:** a partir de 1024 px (64rem) o lobby vai até 100rem. Saga, Missões, Aventuras e Campanha mostram os cartões em grade (`.carrossel[data-grade]`, cartão de no mínimo 19rem, 3–4 por linha); setas, bolinhas e contador ficam para o celular, e clicar no cartão escolhe. Campanha e Amigos usam 2 colunas, e o saguão põe convidar e conversa numa coluna ao lado (a conversa já vem aberta).
- **Tela do Herói (celular):** abaixo de 64rem, Heróis mostra só a lista. Tocar no herói (ou no HUD, ou no "Próximo passo") abre a tela dele com "‹ Heróis", o cabeçalho e as abas fixas no topo ao rolar. No computador lista e herói ficam lado a lado.
- **Amigos online:** embaixo da lista de heróis, um cartão mostra até 4 amigos online, com atalho para Amigos quando não há ninguém. O "Próximo passo" saiu no redesenho de 19/12, porque repetia o botão da faixa da Guilda.
- **Vazios:** telas vazias ou com um cartão só centralizam o conteúdo; Aventuras com 1–2 cartões oferece Missões e Sagas ao lado; Amigos vazio tem ilustração e ação. A Mochila sem limite mostra um espaço livre só, e as sugestões não deixam linha pela metade (3 por linha no computador).
- **Login:** a partir de 64rem, vitrine (arte e chamada) à esquerda e acesso (abas, formulário, comunidade) à direita, sem rolagem.
- **Âncoras:** no celular `scroll-margin` deixa o alvo de uma rolagem acima da barra de abas e abaixo do HUD.

A conferência é feita por `scripts/ux/checar-ux5-layout.mjs` em 360×740, 390×844, 1440×900 e 1920×1080.

## Botões e visual de jogo (UX5-06)

Cara de jogo de estúdio sem perder a gravura. Os tokens ficam na camada única do topo de `static/styles.css` (antes no `:root` do bloco UX5-06 de `static/ux.css`).

| Token | Valor | Uso |
| --- | --- | --- |
| `--raio` | 8px | raio único: carta, painel, botão, aba, campo e select. Redondo total só no que é redondo de verdade (selo, moeda, avatar, dado); nada de pílula nem de canto quadrado nesses elementos. `scripts/ux/checar-raio.mjs` confere nas telas |
| `--botao-raio`, `--cartao-raio` | `var(--raio)` | apelidos do raio único |
| `--relevo-primario` | gradiente do carmim (claro → carmim → escuro) | fundo do primário e da aba escolhida; recalculado no `body` e na `.gravura` para seguir a tinta |
| `--sombra-botao` | brilho em cima, sombra embaixo e sombra curta | primário, marca e aba escolhida |
| `--sombra-pressionado` | sombra interna | todo botão pressionado |
| `--sombra-cartao` | sombra de profundidade | cartões do carrossel |
| `--foco-jogo` | ouro `#c99a2e` | contorno de foco (3 px) |
| `--rank-e` … `--rank-s` | E ferro `#686c71`, D verde `#3f7a3a`, C azul `#2f5d8a`, B roxo `#6a3f8f`, A ouro `#b08a2e`, S carmim `#9b1b2a` | moldura e selo do cartão |
| `--dur-curta`, `--dur-media` | 140 ms, 240 ms | pressionar e trocar de aba |

- **Estados:** pressionado = `scale(.97)` com sombra interna; foco = contorno de ouro de 3 px; desabilitado = textura listrada apagada, sem sombra, com o motivo escrito ao lado (`aria-describedby`, ex.: "Precisa de pelo menos 2 prontos", "A compra de Diamantes ainda não abriu").
- **Cartões por rank:** moldura e faixa de cima na cor do rank e selo em losango (brasão). "Disponível" é o padrão e não tem selo; só aparecem Em andamento, Concluída e Bloqueada.
- **Abas internas** (hub, Loja, Perfil): pílula com ícone SVG da casa e a escolhida em carmim com relevo. Na Loja, no celular, as 6 abas ficam em 2 linhas de 3 (ícone em cima do rótulo) e os filtros quebram linha: nada fica cortado.
- **Microanimação** (só com `prefers-reduced-motion: no-preference`): o número do HUD sobe até o valor novo e o chip brilha quando é ganho (`contarNumero` em `app.js`); a aba nova desliza; o cartão escolhido da Missão e o herói selecionado ganham brilho dourado. Com movimento reduzido nada anima e o número troca na hora.
- **Tipografia:** versalete (IM Fell SC) só em títulos e botões; rótulos, números e textos de apoio em EB Garamond, no máximo 2 tamanhos por cartão. Título de seção usa o token `--fs-titulo-secao` (1,45rem): o título dos fólios e o "Seus heróis" da coluna dos heróis, igual em Mochila, Técnicas e Missão no computador (reteste do staging e53992b).
- **Não são botões de ação** (e ficam fora da regra das 3 classes): abas e seletor segmentado, chips de filtro, cartões e tiles clicáveis (herói, item, técnica, medalha, assento, retrato), o HUD, as setas e bolinhas do carrossel, itens de menu e o × padrão (`.fechar-x`, que já é o terciário de fechar).

A conferência é feita por `scripts/ux/checar-ux5-visual.mjs` em 360×740, 390×844, 1440×900 e 1920×1080: ela lista os botões visíveis de cada tela e falha se algum estiver fora do sistema.

## Reteste de 10/12: Missão no computador e sobras

- **Missão no computador:** a grade mostra uma linha de contratos com "Ver mais N". Os bloqueados ficam recolhidos atrás de "Ver N bloqueadas", e chips de rank ("Todas", "Rank E", "Rank D"…, com a contagem) filtram a lista. O contrato escolhido nunca some. A aba cabe em até 2 telas em 1440×900.
- **Preparar missão:** no hub, a preparação não repete o resumo do herói, os atributos nem o XP (o cabeçalho do herói já mostra), e há um aviso só da Prova (ver o reteste do ajuste, abaixo).
- **Treinar e Arena:** os botões dizem "Treinar (com XP)" e "Arena (sem XP)", com uma linha embaixo que explica a diferença. As regras são as mesmas de antes.
- **Campanha no computador:** seletor segmentado (um modo por vez) e uma linha de cartões com "Ver todas (N)" (`rpgCarrossel.umaLinha`). O cartão escolhido continua à vista.
- **Saga e Aventuras no celular:** abaixo do carrossel, "Enquanto isso" oferece Continuar (a aventura em andamento), Ver missões e Campanha, para a tela não ficar vazia.
- **Nome do herói:** tocar no nome na lista abre a tela do herói, como tocar no cartão.
- **Técnicas:** o voltar diz "‹ Nome do herói", sem a seta solta.
- **Mão de técnicas:** as cartas da mão ficam numa linha só que rola para o lado no celular.

A conferência é feita por `scripts/ux/checar-sobras.mjs` (360×740, 390×844 e 1440×900).

## Reteste do ajuste de 10/12: Técnicas no computador

- **Duas colunas sempre:** na aba Técnicas a coluna "Seus heróis" fica igual à das abas Mochila e Missão. Só a coluna do herói se arruma em grade (`.tec-colunas` com áreas): mão e trilha em cima, poderes (fechados) embaixo da mão e trilha do arquétipo ao lado, a grade de técnicas larga (busca e filtros numa linha, 6 por linha) com o detalhe preso à direita, e os mestres numa faixa de 3 que rola para o lado, na largura toda.
- **Mestres no computador:** cada aula é uma linha (nome, regra cortada com o texto inteiro no `title`, botão à direita); cada mestre mostra 3 aulas e o resto fica em "Mais N aulas".
- **Altura:** com 15 técnicas, menos de 2 telas em 1440×900. O cartão do herói nunca passa da borda, mesmo com nome de 40 letras.
- **Celular:** uma seta de voltar só ("‹ nome do herói", do topo das Técnicas); o "‹ Heróis" sai enquanto a aba Técnicas está aberta.

A conferência é feita por `scripts/ux/checar-sobras.mjs` (1440×900, 1920×1080, 390×844 e 360×740).
## Reteste do ajuste de 10/12: Prova com um aviso só

- **Um botão da Prova por tela:** na tela do herói, o aviso é a faixa "Guilda do Arremate · Sem rank" com "Fazer a Prova". A aba Missão mostra só os cadeados nos cartões e uma frase que remete à faixa ("N missões com cadeado abrem com a Prova da Guilda (botão acima)"), sem segundo botão (`avisoDaProva(host, n, nome, null)`). O "Próximo passo" da coluna dos heróis saiu de vez no redesenho de 19/12. Saga e Campanha mantêm o aviso com "Ir à Prova", um por tela.
- **Bloco da missão (19/12):** o "Preparar e iniciar" não é mais fixo. Fica no fim do bloco colado ao cartão escolhido (objetivo, detalhes, mapa, aviso da queda, botão), e o "Detalhes" fica sempre no pé do cartão, nunca sobre a arte. No computador o bloco abre logo abaixo da linha da grade, com uma ponta dourada na coluna do cartão. Sem aventura daquela missão, "Preparar e iniciar" sempre pede confirmação ("Começar agora? Isso gasta 1 turno com IA"); "Continuar missão" não pergunta (reteste do staging e53992b). Com limite de turnos, a confirmação diz quantos restam hoje, o mesmo número do HUD.
- **Não duplicar aventura:** uma aventura da mesma missão em andamento, mesmo só com a abertura, troca o CTA por "Continuar missão". Antes, a aventura "vazia" não contava, e cada toque criava outra (e chamava a IA).
- **Saga no celular:** o botão diz sempre "Continuar aventura" e, embaixo, numa linha pequena com reticências, qual é, com o herói primeiro para as reticências não o esconderem ("Taro · A Cicatriz do Multiverso"); o nome inteiro está no `title`/`aria-label`. O "Enquanto isso" usa `minmax(0, 1fr)` e `min-width: 0`, então nenhum título empurra o bloco (reteste do staging e53992b: "Continuar: <título>" vazava a partir de 24 letras em 360 px).

A conferência é feita por `scripts/ux/checar-prova-aviso.mjs` (360×740, 390×844 e 1440×900).

## Redesenho de Heróis e Técnicas (19/12)

Reclamação do Erick: a tela de Heróis "está muito ruim", um herói ocupava a tela inteira no computador, o "Convide um amigo" abria um vão gigante, sobravam botões indevidos (inclusive um atalho que abria a missão pulando Aventuras) e as Técnicas estavam desarrumadas. Só apresentação: nenhum dado, rota ou regra mudou.

- **Mestre-detalhe no computador (≥ 64rem):** a coluna "Seus heróis" (cartões, "Novo personagem" na largura dela, amigos online e, por último, a recompensa de retorno e o convite) fica à esquerda, com 17 a 21rem. O herói escolhido (cabeçalho, faixa da Guilda, abas Mochila e Técnicas) ocupa o resto, começando na mesma altura. A coluna é a mesma nas duas abas e não fica presa ao rolar.
- **Por que o vão:** o bloco de recompensa e convite era o primeiro filho da grade de Heróis e tomava a célula da coluna dos heróis; o herói caía para a linha de baixo, numa coluna de 21rem, e a página ficava com meia tela vazia. Agora o bloco mora dentro da coluna dos heróis, e o convite põe o link e "Copiar link" numa linha só. Os dias da sequência são marcas redondas.
- **Mochila no computador:** o boneco à esquerda; o detalhe do item e a mochila à direita, embaixo um do outro.
- **Celular (360×640 e 412×892):** um cartão de herói por vez, inteiro, com retrato, nome, classe, nível, vida e XP com as barras (antes a classe e a barra de vida sumiam). Na tela do herói, o nome e a classe voltam ao topo, entre "‹ Heróis" e Ficha/⋯.
- **Sem botão de missão em Heróis:** saíram o "Jogar" do cartão do herói (fica só "Manter ativo" no adormecido), o cartão de retomada "Continuar" do topo (abria a missão direto; o que está em andamento fica em Aventuras › Em andamento, com o ponto na aba) e o "Próximo passo" (repetia "Fazer a Prova" da faixa). O botão da faixa da Guilda continua e leva a Aventuras › Guilda.
- **Técnicas no computador:** o detalhe da técnica é uma coluna com filete à esquerda, sem caixa em volta, e mostra o botão inteiro (antes a caixa cortava o "Tirar do deck"). A busca tem a linha dela e os filtros quebram linha, sem "Su…" cortado. O retrato dos mestres não tem moldura dentro do cartão. "Mais 1 aula" no singular.
- **Técnicas no celular:** a mesma tela do herói da Mochila: topo do herói, abas Mochila e Técnicas, e uma seta de voltar só ("‹ Heróis"). O "‹ nome do herói" do topo das Técnicas saiu (era a segunda seta e abria um vão). A faixa da Guilda fica na Mochila, para a mão aparecer logo.
- **Caixa dentro de caixa (regra 10):** caixa é um contêiner com borda nos quatro lados. Controles (botão, campo, seletor, resumo), peças redondas (medalhas, marcas e selos) e traços finos (barras de vida e XP) não contam.

A conferência é feita por `scripts/ux/checar-herois-tecnicas.mjs` (360×640, 412×892 e 1366×768, também no CI).
