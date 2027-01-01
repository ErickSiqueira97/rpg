# Painel de Rankings

Plano em 5 fases, um PR por fase. A Fase 0 (motor e API, sem tela) e a Fase 1 (telas) foram aprovadas pelo Erick em 13/12/2026.

Lore: o trono está vazio porque a gema que o coroava se partiu no Rasgo, e os pedaços se espalharam pelas mesas do multiverso. Os pontos da liga são esses pedaços, os **Fragmentos**. Quem junta Fragmentos sobe de liga; quem chega ao top 10 senta no **Trono Vazio**.

## Onde está no código

- `app/engine/liga.py`: a conta pura (sem banco, sem sorteio, o "agora" vem de fora).
- `app/liga.py`: temporadas, estado de cada jogador, histórico e o modo ranqueado da mesa em grupo.
- `app/rankings.py`: os 6 rankings, recortes, foto do dia, perfil público e as rotas `/api/rankings/...`.
- `app/grupo.py`: a coluna `grupos.ranqueado`, a rota `POST /api/grupos/{id}/ranqueado` e os ganchos no começo e no fim de cada noite.
- `app/vitrine.py`: Minha vitrine (o que o perfil público exibe), conferida peça por peça no servidor.
- `static/rankings-entrada.js` (sempre carregado, pequeno) e `static/rankings.js` + `static/rankings.css` (só quando a aba, um perfil ou a vitrine abre).
- Testes: `tests/test_liga_motor.py`, `tests/test_liga_mesa.py`, `tests/test_rankings_api.py`, `tests/test_rankings_vitrine.py`, `tests/js/rankings.test.mjs` e, na tela, `scripts/ux/checar-rankings.mjs` (360×640, 412×892 e 1280×800) e a parte de Rankings do `scripts/ux/checar-ci.mjs`.

## Ligas e Fragmentos

| Liga | Divisões | Fragmentos por divisão | Acumulado até sair dela |
|---|---|---|---|
| Recruta da Guilda | III, II, I | 2 | 6 |
| Andarilho dos Mundos | III, II, I | 3 | 15 |
| Guardião das Fendas | III, II, I | 3 | 24 |
| Veterano da Guilda | III, II, I | 4 | 36 |
| Mestre de Mesa | III, II, I | 4 | 48 |
| Lendas Vivas | sem divisão | total de Fragmentos de Lenda | — |
| Trono Vazio | as 10 maiores posições da Lendas Vivas com pelo menos 1 Fragmento de Lenda | — | — |

- Vitória +1, derrota −1. Encheu a divisão, sobe na hora e começa com 0. Perdeu com 0, desce de divisão com a barra cheia menos 1.
- Recruta da Guilda: a derrota não tira (e não gasta escudo).
- Chegada protegida: nas 3 primeiras partidas numa liga nova, a derrota com 0 não derruba de liga. Quem cai de liga não ganha essa proteção na de baixo.
- Lendas Vivas: abaixo de 0, volta para Mestre de Mesa I com 3.
- Escudo: 1 a cada 3 partidas seguidas jogadas até o fim, máximo 2, gasto sozinho na derrota que tiraria Fragmento.
- Abandono: −1 sempre (também no Recruta e na chegada), o escudo não protege e a barrinha do próximo escudo volta a 0.
- Mesa encerrada por 30 minutos sem ação: derrota para quem estava sentado.
- Decaimento (só Lendas Vivas): 7 dias sem partida ranqueada tira 1, e mais 1 a cada 7 dias; para em 0.

## Partida ranqueada (mesa em grupo)

- O anfitrião liga o modo no saguão, antes de começar. Sem o modo, nada muda.
- Cada **noite** é uma partida. Noite concluída: vitória. Todos caíram: derrota. Saiu no meio: abandono só para quem saiu.
- Pelo menos 2 jogadores na mesa no começo e no fim da noite; quem fica sozinho não ganha nem perde.
- Contra farm: só ganha Fragmento quem tem herói de rank de Guilda até 1 letra acima do rank da campanha, e a mesma noite da mesma campanha vale 1 vez por dia por jogador.
- O resultado e os Fragmentos são gravados na mesma transação que fecha a noite, uma vez só por jogador e noite.
- Temporada de 8 semanas a partir de `RPG_LIGA_INICIO`; sem a data, a liga não começou. O reinício suave e as recompensas são da Fase 3.

## Os 6 rankings

Uma linha por jogador. Nível e Poder mostram o melhor herói da conta naquele critério; os outros mostram o herói principal (o de maior nível).

| Ranking | Valor | Desempates, em ordem |
|---|---|---|
| Liga Ranqueada (por temporada) | posição na escada | quem chegou primeiro, menos derrotas, mais vitórias, nome |
| Nível e XP | nível | XP total, herói criado antes, nome |
| Poder | Pontos de Aferição da Guilda | nível, pontos de feitos, XP total, nome |
| Conquistas | pontos de honra (Normal 10, Rara 25, Épica 50, Lendária 100) | mais conquistas, quem fez a última antes, nome |
| Bestiário | espécies registradas | mais estudadas, mais vencidas, quem registrou a última antes, nome |
| Duelos | vitórias em duelos entre jogadores | menos derrotas, mais vitórias ranqueadas, nome |

- Recortes: `mundo:<nome>` (Metrônomo, Aquarela, Cinzário, Avesso, Rasgo; o mundo do herói é onde ele concluiu mais conteúdo entre esses 5), `guilda:<E a S>` e `amigos` (os amigos e você).
- As linhas ficam prontas em `ranking_linhas`: as suas são refeitas a cada leitura sua, as de todos quando passam de 10 minutos.
- Variação desde ontem: `ranking_fotos` guarda a posição geral no começo do dia (Brasília). A variação aparece só no recorte geral.
- Quem tem 0 num ranking não aparece na lista, menos a sua própria linha.

## API

- `GET /api/rankings/temporada`: temporada, os 6 rankings, os mundos e os ranks dos recortes.
- `GET /api/rankings/ligas`: a escada das 7 ligas (jogadores em cada, Fragmentos por divisão, os nomes do Trono, onde você está).
- `GET /api/rankings/{ranking}?recorte=...&limite=100`: lista ordenada e a sua linha (`eu`, com `euForaDoTopo`).
- `GET /api/rankings/eu`: a sua liga (divisão, "faltam", total, escudos, últimas 5) e a sua posição nos 6.
- `GET /api/rankings/perfil/{nome}`: perfil público. Nunca atributos, itens nem poderes.
- `GET /api/rankings/vitrine`: a vitrine atual, todas as opções (o que é seu e, do que se ganha jogando, a condição) e os limites.
- `POST /api/rankings/vitrine` com `{banner, titulo, titulo2, moldura, destaques[], cosmeticos[], dados}`: o servidor confere cada peça; qualquer peça alheia recusa tudo (`vitrine_<peça>`) e nada é gravado.
- `POST /api/grupos/{id}/ranqueado` com `{"ligado": true|false}`: só o anfitrião, só no saguão.

## Telas (Fase 1)

- **Aba Rankings** (7ª aba do lobby): temporada e dias que faltam; escada das 7 ligas, do Trono ao Recruta, com a sua aberta; Minha posição (divisão, barra de Fragmentos, "faltam", total, posição geral com variação, escudos e as últimas 5 como lascas acesas, apagadas ou rachadas); as abas em pílulas e os recortes Geral, Mundo, Guilda (folha que sobe) e Amigos, cada grupo numa faixa de uma linha que rola para o lado (cartão 386, R59); a lista com top 3 em lasca de ouro, prata e cobre, e a sua linha presa no pé quando está fora da tela. No computador, a escada e Minha posição ficam à esquerda e a lista à direita.
- **Perfil público** (folha no celular, painel no computador): banner, avatar com moldura, títulos, liga, as 5 placas dos outros rankings, destaques, cosméticos e dados exibidos, histórico (últimas 5, 3 heróis mais jogados, vitórias e derrotas) e o botão de amizade (Adicionar → Convite enviado com desfazer → Amigo; Aceitar ou Recusar quando o convite veio dele).
- **Minha vitrine**: prévia ao vivo em cima e as peças por encaixe embaixo. O que ainda não é seu aparece velado, com a condição e sem preço; item da Loja que você não tem nem aparece.
- **Duelos > Ranqueada**: mostra a sua liga (divisão, Fragmentos, escudos) e leva ao painel; a fila de duelo ranqueado continua igual.
- **Hub do herói**: pílula da liga ao lado da Guilda ("Veterano da Guilda II · 3/4"), que abre o painel.
- **Saguão**: chave "Partida ranqueada" (só o anfitrião liga, antes de começar); cada um vê "Vale Fragmento para você" ou "Não vale para você" com o motivo.

## Duelo ranqueado (Fase 4)

- Com a temporada em curso, todo duelo ranqueado que termina com vencedor vale Fragmento: vitória +1, derrota pelas mesmas regras da mesa (Recruta não tira, escudo, chegada protegida). Gravado na mesma transação que encerra o duelo, uma vez só por duelo e jogador (`liga_partidas`, origem `duelo`).
- W.O. (prazo do turno esgotado) e rendição contam como derrota de quem perdeu, não como abandono (igual à mesa parada por 30 minutos).
- Contra farm: o mesmo par de jogadores vale Fragmento 1 vez por dia (dia de Brasília). Os duelos seguintes entre os dois no mesmo dia contam no ranking de Duelos, mas não na liga.
- A fila pareia pela divisão da liga (Recruta III = 0 até Mestre de Mesa I = 14; Lendas Vivas = 15), com a mesma janela que cresce com a espera. Sem liga, volta a parear pelas gemas.
- `GET /api/duelos/{id}` traz `liga` no duelo ranqueado encerrado: `{valeu, resultado, fragmentos, escudo, antes, depois}` ou `{valeu: false, motivo}`. A tela do fim do duelo diz o que mudou ("+1 Fragmento. Agora você está em Recruta da Guilda II.").
- `GET /api/duelos/{id}` traz `ligaEmJogo` no duelo ranqueado em andamento (cartão 386, R56): a sua posição, os Fragmentos e o que a vitória e a derrota fariam, calculados pelo motor da liga sem gravar nada (`{aberta, vale, posicaoNome, fragmentos, fragmentosPorDivisao, escudos, vitoria, derrota, texto}`). Mesmo par no mesmo dia vem com `vale: false`; sem temporada, `{aberta: false, texto}`. A tela do duelo mostra isso numa linha fina sob a rodada, e a rodada não fala mais em "faixa de nível" (cada um luta no nível real da ficha).
- As gemas (`ranked_gem_awards`) continuam gravadas por trás só para as conquistas antigas ("Brilho de Prata" e afins); a tela não as mostra.

## Pós-partida (Fase 2)

- Depois de cada partida ranqueada (duelo ou noite de campanha em grupo), um cartão por cima da tela mostra o que mudou: "Vitória!" ou "Derrota", o emblema da liga, a barra de pips com o pip que acende (+1) ou racha (−1), e o selo "Subiu para Recruta da Guilda II!" / "Nova liga: ..." / "Caiu para ..." com o emblema novo chegando. Também: escudo que segurou o Fragmento, escudo ganho, a proteção do Recruta e da chegada, "Você está sentado no Trono Vazio" e quantos faltam para a próxima divisão. Botões: Continuar e Ver o painel.
- Várias partidas não vistas: um cartão por partida ("1 de 2"), no máximo as 3 últimas; as mais antigas contam como vistas.
- Quem decide é o servidor: `liga_partidas` guarda o evento do motor (`evento_json`) e `vista`. As partidas gravadas antes desta fase entram como vistas (ninguém recebe uma fila de cartões velhos).
- **API**: `GET /api/rankings/pos-partida` devolve `{partidas: [{id, origem, resultado, fragmentos, escudo, subiu, caiu, protecao, antes, depois}], liga}` (antes e depois com liga, nome da posição, Fragmentos e o tamanho da barra). Ler não marca; `POST /api/rankings/pos-partida/visto` com `{ids}` marca essas e as mais antigas.
- **Quando abre**: no fim do duelo ranqueado (tela do duelo), na mesa em grupo quando `GET /api/grupos/{id}` traz `ligaPendente` e quando o hub do herói aparece (para quem não estava na tela, como num W.O.). `rankings-entrada.js` só pergunta ao servidor; o desenho (`static/pos-partida.js` e `.css`) só baixa quando há o que mostrar, então a primeira tela não engorda.
- Paleta dos Rankings (roxo e dourado, ou o pergaminho com o estilo Clássico). Com movimento reduzido, abre já no estado final. O resultado inteiro vai de uma vez para o leitor de tela.
- Teste: `tests/test_liga_duelo.py`; na tela, `scripts/ux/checar-pos-partida.mjs` (360×640, 412×892 e 1280×800, claro e escuro).

## Emblemas das ligas (Rankings com cara de jogo, Fase 1)

- Arquivos: `static/emblemas/<liga>-{512,256,96}.webp`, fundo transparente. Ids: recruta, andarilho, guardiao, veterano, mestre, lendas, trono.
- Gerados com o Qwen-Image (Space `mcp-tools/Qwen-Image` no Hugging Face) e aprovados pelo Erick em 13/12/2026. Prompts e sementes em `scripts/arte/emblemas/` (`prompts.py`, `gerar.py`).
- Acabamento (`scripts/arte/emblemas/finalizar.py`): recorte do fundo (rembg somado à diferença do fundo liso, porque o rembg perdia as asas douradas), escala que cresce a cada liga (o Trono Vazio ocupa o quadro inteiro) e brilho na cor de cada liga.
- No cliente, `emblema(liga, tamanho)` em `static/rankings.js` escolhe 96 ou 256 (com 2× para telas densas). Só baixam quando o painel abre; a primeira tela não muda.

## Escada das ligas (cartão 386, auditoria 108 R58 e R60; antes, carrossel da Fase 2)

- **Celular e computador**: as 7 ligas numa escada vertical, do Trono Vazio (em cima) ao Recruta (embaixo). Cada degrau é uma linha plana do próprio painel, sem caixa, sombra nem fundo, com um filete entre os degraus e pelo menos a altura de toque. Os degraus de fora mostram o emblema pequeno, o nome e a regra ("3 Fragmentos por divisão" ou quantos jogadores estão nela). A sua liga ganha o traço de ouro à esquerda e abre com o emblema maior, os pips de Fragmento, "faltam N para <próxima divisão>", o prêmio e "Você está aqui". O carrossel com 7 pontos de 23 px saiu (alvo pequeno demais).
- **Computador**: a escada fica na coluna da esquerda, em cima de Minha posição; a lista ocupa a coluna da direita.
- **Pips**: um segmento por Fragmento da divisão, dourado com brilho quando cheio, e a conta "1/3" do lado. Quando você volta ao painel com Fragmento novo, o pip que chegou acende (o cliente lembra só a última conta que viu, em `localStorage`, por temporada; quem decide o valor é o servidor). Com movimento reduzido, não anima.
- **Escudos**: 20 px, dourado cheio ou só o contorno.
- **Trono Vazio**: 10 assentos em arco. Ocupado mostra a inicial e abre o perfil; vazio mostra a silhueta apagada do emblema do Trono.
- **API**: `/api/rankings/eu` e as linhas da liga trazem `proximaPosicao` (nome da próxima divisão ou liga; `null` nas Lendas Vivas). `/api/rankings/ligas` traz `recompensa` em cada liga: `titulo` e `moldura` da Minha vitrine (a Recruta não dá nada) e, no Trono, `banner`. Tudo só visual.

## Lista e Minha posição (Rankings com cara de jogo, Fase 3)

- **Pódio**: os 3 primeiros lado a lado (2º, 1º, 3º), com degrau de prata, ouro e bronze; o 1º mais alto e com retrato maior. Cada um com avatar, emblema da liga, nome e valor. Toque abre o perfil.
- **Linhas do 4º em diante**: posição, avatar de 36 px com a cor da liga, nome e herói, valor e o chip da liga ("Guardião II", "Lendas · 4", "Trono") numa linha só. ▲▼ só quando a posição mudou (sem "–").
- **Sua linha presa**: mora junto das linhas do 4º em diante, então nunca cobre o pódio; some quando a linha de verdade está à vista.
- **Minha posição** (sem repetir a escada): o seu número grande (15º) com ▲▼, a divisão e o total da temporada; o mini-duelo com quem está logo acima ("Supere wendel por 2 Fragmentos", toque abre o perfil dele) ou "Você lidera a liga"; as últimas 5 em bolinhas V, D e A; escudos; e o botão "Ir para a fila", que leva à fila em Duelos (lá o botão é "Entrar na fila"). No celular sem emblema (ele já está na escada).
- **Vazio**: emblema apagado e "Seja o primeiro da liga" com "Ir para a fila" na Liga; nos outros, só o emblema apagado e o recado.
- **Sem temporada** (`RPG_LIGA_INICIO` vazio no servidor): a escada mostra as 7 ligas só com o nome e a regra, sem "0 jogadores nesta liga" nem as 10 cadeiras apagadas do Trono, que liam como ligas vazias (cartão 424). O cabeçalho diz que a liga ainda não começou.
- **API**: `/api/rankings/eu` traz `rival` (quem está logo acima na Liga, a posição dele e quantos Fragmentos faltam para passar; empate fica com quem chegou antes, por isso +1). As listas dos outros 5 rankings trazem `liga`, `posicaoNome` e `trono` de cada um. O cliente só desenha.

## Foto de perfil e perfil público (Rankings com cara de jogo, Fase 4)

- **Foto de perfil**: primeira seção da Minha vitrine. "Enviar foto" abre um recorte em círculo no próprio navegador (arrastar ou setas para posicionar, zoom de 1 a 3×) e sobe um WEBP de 512×512. Também dá para escolher uma gravura de raça da galeria do jogo ou voltar ao herói principal.
- **Servidor**: `POST /api/rankings/vitrine/foto` com a imagem (o servidor confere a assinatura PNG/JPG/WEBP, não o Content-Type, e o limite de 2 MB), `{"galeria": "raca:<id>"}` ou `{"remover": true}`. A imagem fica junto dos retratos dos heróis (`retratos/` ao lado do banco, servida por `/api/retratos/<arquivo>`); trocar de foto apaga o envio anterior. Guardada em `prefs.vitrine.foto`. Só visual.
- **Onde aparece**: nas listas, no pódio, no mini-duelo, no perfil público e na prévia da vitrine (campo `foto` em cada linha, no `rival` e em `vitrine.foto`).
- **Perfil público**: banner com a arte da liga atravessando, avatar de 72 px com a moldura na cor da liga, título principal em dourado (o secundário menor embaixo) e "Nos outros rankings" em 3 colunas no celular.
- **Minha vitrine**: cada seção abre e fecha com um toque e mostra o que está escolhido; peças bloqueadas mostram um selo curto ("3/10", "Liga Guardião", "Rank A"); a condição inteira vai no leitor de tela e na dica do mouse. O botão Salvar fica no fim, sem cobrir nada.

## Identidade e acabamento (Rankings com cara de jogo, Fase 5)

- **Paleta única dos Rankings** (aba e folhas de recorte), igual no celular e no computador e nos temas claro e escuro: fundo roxo profundo `#241538`→`#12081f`, seleção em ametista `#6d3bd1` com texto branco (6,6:1), dourado `#e8a81c`/`#ffd76a`. Texto `#f3ead8` (14:1) e texto secundário `#c9b9e0` (9:1). O resto do jogo continua em pergaminho (decisão do Erick em 13/12/2026). Os tokens do `styles.css` são trocados só dentro desses elementos, no topo de `static/rankings.css`.
- **Perfil público e Minha vitrine na paleta oficial** (item 12 do testador Samuel, 23/12/2026): fundo `#241b12`→`#1b140d`, texto `#ecdfc4`/`#d4bb98`, ouros `#cfa94a`/`#a8822a`, borda `#7d6247`, nos temas claro e escuro. Nada de roxo: a moldura das ligas Mestre e Lendas e o banner do Avesso usam os ouros (os emblemas das ligas são arte própria e não mudam). No estilo Clássico as duas telas seguem o pergaminho do tema. O avatar fica isolado no cartão (`isolation`) e não passa por cima do nome preso no topo ao rolar. Checador: `scripts/ux/checar-perfil.mjs`.
- **Barra de baixo do celular** (`static/ux.css`): ícones de 26 px numa pílula maior e o rótulo só na aba ativa; as outras guardam o nome para o leitor de tela.
- **Cabeçalho** (até 480 px): o nome do herói cresce com o espaço que sobra e os saldos perdem a pílula (só ícone e número), para o nome não virar "Herói e…".
- **Estilo dos Rankings na Aparência** (pedido do Erick em 13/12/2026): Aparência > Visual > "Estilo dos Rankings" escolhe entre **Roxo e dourado** (o padrão) e **Clássico** (o pergaminho do resto do jogo). A escolha fica neste aparelho (`localStorage` `rpg-paleta-rankings`) e o `tema.js` a grava como `data-rk-paleta` no `<html>` antes da primeira pintura. Toda regra da paleta no topo do `rankings.css` começa com `:root:not([data-rk-paleta="classica"])`; no clássico nenhuma vale.
- **Aparência em abas**: o painel virou três abas, **Visual** (tema, tinta, estilo dos Rankings), **Dados e som** (qualidade dos dados e volume) e **Voz** (voz do narrador). Antes era uma lista de uns 1000 px; agora a parte mais alta (Voz) tem cerca de 615 px no celular e as outras ficam entre 210 e 390 px. No celular as abas ficam numa linha no topo e o painel fica centrado na tela; no computador as abas ficam numa coluna à esquerda e o painel tem até 38rem. "Voz do narrador", no menu da conta, abre direto na aba Voz. Os ids de sempre continuam. Teste: `tests/test_aparencia_abas.py`; medida real no `scripts/ux/checar-rankings.mjs`.
