# Inventário dos caminhos de renderização de missão (cartão 375, etapa 1)

Base: `main` `55a35887`. Régua: o padrão 318 (tela pelo tempo: Cena · Missão · Diário) + 348 (barra de técnicas
acima de Agir, modelo selecionar→AGIR, com os 6 medalhões do 360).

## Resposta curta

**A suspeita nº 1 do dono se confirma.** Existem **3 caminhos** de tela de missão, e quem decide qual vale é só o
MODO (solo, mesa, Torre) — nunca o rank, o evento ou a origem (importada ou escrita à mão):

| # | caminho | quem passa por ele | onde mora | recebeu 318+348? |
|---|---|---|---|---|
| 1 | **Solo** `#jogo` | toda missão do catálogo e todo ato de saga jogados sozinhos, de qualquer rank (D a S), de evento ou não, importada ou não | `static/index.html:781-942`, `static/app.js` (`atualizarCena` 5998, `atualizarAtalhos` 6396, `hudSolo`, `desenharTecnicasDaMissao` 2757), `static/hud-missao.css:411-439` | **sim** (é a missão-modelo) |
| 2 | **Mesa** `#grupo-mesa` | toda campanha em grupo (`app/grupo_historias.HISTORIAS`, 22 histórias, **inclusive `grupo-krampus`**) e toda missão do catálogo jogada em mesa (`tipo: "missao"`, `app/grupo_mesa.py:71`) | `static/index.html:943-1063`, `static/grupo.js` (`renderizar` 251), `static/grupo-ferramentas.js` (`atualizar` 257), painel gerado por `static/tela-jogo.js` (`montarPainel` 205) | **não** — parou no desenho do cartão 105 (bandeja de ideias no formulário) |
| 3 | **Torre** `#tela-torre` | subida solo da Torre Infinita | `static/torre.js` (`desenharSubida` 179, `luta` 191) | **não** — layout próprio, sem Cena/Missão/Diário |

Fora do escopo de missão, mas da mesma família: **Duelo** `#duelo` (PvP, `static/duelo-tela.js`) já usa o painel de
`tela-jogo.js`; não é missão (sem roteiro nem marcos). **Torre em grupo** (`app/torre_grupo*.py`) tem motor mas
nenhuma rota nem tela (`grep torre_grupo` fora dele mesmo = zero): nasce já no componente.

Por isso as divergências vistas ao vivo foram todas em mesa: o Krampus só existe como campanha em grupo (caminho 2),
e a S da sessão foi jogada em mesa (caminho 2). Não há `if rank`/`if evento` na tela: `grep` de `eventoNoAr`,
`sigla`, `krampus` e `rank` em `app.js`/`grupo.js` só acha cartaz, Guilda e recompensa, nunca a tela da missão.

**O dado já é um só.** Solo recebe `mundo_publico(world)` (`app/rotas_sagas.py:462/501/556`) e a mesa recebe
`meuMundo = mundo_publico(_visao(mundo, heroi))` (`app/grupo_mesa.py:320-333`): o mesmo contrato, a mesma função.
A mesa manda à parte só o que é dela (`marcos` com `objetivo`/`falta`, `jogadores`, `minhaAcao`, `votacao`,
`frentes`, `pausa`, `sozinho`...). Então o componente único consome `mundo_publico` + uma camada opcional de presença.

## Eixo 1 — Solo × Grupo, divergência por divergência

Classificação pedida pelo dono: **(a)** é a presença em si · **(b)** consequência inseparável da presença (provada) ·
**(c)** divergência acidental = defeito a eliminar.

### A raiz

| # | divergência | solo | mesa | classe |
|---|---|---|---|---|
| R1 | **Duas árvores de marcação** | `#jogo` com ids `#cena`, `#log`, `#acao`, `#texto`, `#atalhos`, `#painel-*` | `#grupo-mesa` com ids `#grupo-marcos`, `#grupo-log`, `#grupo-acao`, `#grupo-texto`, `#grupo-atalhos`, painel `#grupo-painel-*` gerado em JS | **(c)** — é a causa de todas as outras |
| R2 | **CSS por id de tela** | `#jogo …`: gravura 195 regras, ux 188, hud-missao 69 | `#grupo-mesa …`: gravura 48, ux 112, hud-missao 44 (só 38/55/9 regras cobrem as duas) | **(c)** — toda regra nova do solo (318, 348, 360) nasce `#jogo`-only |

### Cena (presente)

| # | divergência | solo | mesa | classe |
|---|---|---|---|---|
| C1 | Linha de direção | `#cena-objetivo` = `linhaDeDirecao` (app.js:5864): "Falta: …" (decisão final ou dica do marco, 1ª frase) ou "Objetivo: …" com o status | `.grupo-objetivo` = `d.objetivo` cru (grupo.js:268-272): sem "Falta", sem decisão final, sem status | **(c)** |
| C2 | Lugar | `#cena-local`: lugar · quando · procurado · runas | lugar dentro de `#grupo-meta` ("Rodada N · lugar"), some se a mesa tem frentes | lugar **(c)**; "Rodada N" **(b)** (ritmo por rodada da mesa) |
| C3 | Bússola do mapa e "Até aqui" | `#missao-bussola` (contador de marcos) e `#ate-aqui` | não existem | **(c)** |
| C4 | PV/PE/XP | `#cena-estado` com `medidorHud` + condições (`hud-condicoes`) + vida cheia ao encerrar | `#grupo-estado` com o mesmo `medidorHud` (grupo.js:209), **sem condições** e sem a regra do encerrado | condições e encerrado **(c)** |
| C5 | **Chips Ação · Bônus · Reação** | `hud.turno(#acao, #cena-combate)` (app.js:6113; hud-missao.js:449, comentário "na missão solo em combate") | **não chama** `hud.turno` (grupo.js:939 só `hud.pe`) | **(c)** |
| C6 | Bloco de combate | `desenharCombate` com a ordem de iniciativa do motor | o mesmo `rpgDesenharCombate` com "Ordem da rodada" pelos assentos (grupo.js:861) | ordem por assento **(b)** (na mesa cada herói age na ordem dos assentos; o motor não rola iniciativa com `heroiChave`) |
| C7 | Inimigos por frente | — | lista `.grupo-inimigos` dentro de `#grupo-marcos` (nome · frente · PV) | frentes **(b)** (herói em lugar diferente na mesma rodada só existe com mais de um herói); mas a lista repete o PV que a faixa do alvo já mostra → apresentação **(c)** |
| C8 | **Barra de técnicas (348/360)** | `#tecnicas-cena` + `barraDeTecnicas` (tela-jogo.js:108), CSS `#jogo #tecnicas-cena` | `atualizar` chama `desenharTecnicas` **sem `barra`/`campo`/`envio`** (grupo-ferramentas.js:284): nenhuma barra; técnica só pela aba Árvore | **(c)** |
| C9 | **Golpes em combate na Cena (318 final)** | `#golpes` acima do campo em combate | ações de combate na bandeja "Ideias para esta cena" (`#grupo-atalhos`) dentro do formulário | **(c)** |
| C10 | Avisos acima do campo | `#acao-dado`, `#aviso-caido` (com Abandonar), `#acao-aviso`, `#aviso-desfecho` | não existem | **(c)** (caído na mesa tem regra própria — cartão 313 — mas o aviso é o mesmo lugar) |
| C11 | Novidade do Bestiário | `#bestiario-novidade` | não existe | **(c)** |

### Ação (campo, Agir × Pronto)

| # | divergência | solo | mesa | classe |
|---|---|---|---|---|
| A1 | Botão | "Agir" envia o turno | "Marcar pronto" / "Desmarcar" (`estadoDoPronto`) | **(b)** — a rodada da mesa só fecha com todos; o pronto é o "Agir" de quem joga junto. Mesmo lugar, outro rótulo |
| A2 | Rótulo e dica | rótulo e dica só para leitor de tela; placeholder "O que você faz?" | rótulo visível "Sua ação nesta rodada" + dica visível + placeholder longo | **(c)** |
| A3 | **Ideia = rascunho** | toque preenche o campo, envio só pelo Agir (cartão 327) | toque **envia e marca pronto** (`enviarAcao(texto, true)`, grupo-ferramentas.js:153 + grupo.js:787) | **(c)** |
| A4 | Lista de ideias | `atualizarAtalhos`: desfecho + "Encerrar agora", escolha aberta, combate (arma, Via, Nulo, Inspiração no ataque), repetição, "Pedir um rumo", ideias da cena, fuga, sombras, Restaurar do Poço, oferta de Inspiração, viagens "Ir:"/"Seguir" | `ideiasDaCena` (grupo-ferramentas.js:48): desfecho, combate sem arma/Via/Nulo, ideias da cena, fuga, rerrolar | o que falta na mesa **(c)**; escolha aberta → votação **(b)** (ver A5) |
| A5 | Escolha consequente | chips no painel Missão | `#grupo-votacao`, folha própria com "Faltam N de M" | **(b)** — com mais de um herói a escolha é voto; as opções são as mesmas, o toque vira voto e o "Faltam" é presença |
| A6 | Status da rodada | — | `#grupo-status` ("Faltam 1 de 3: …"), `#grupo-narrar`, `#grupo-pausar`, `#grupo-limite-ia` de outros | **(a)** |
| A7 | Frente | — | `#grupo-frente` (select) | **(b)** (C7) |

### Missão (futuro) e Diário (passado)

| # | divergência | solo | mesa | classe |
|---|---|---|---|---|
| M1 | Painel Missão | estático: vitais, **"O que fazer agora" (318)**, Ficha, objetivo, lugar, mundo, **mapa embutido** `#missao-mapa`, marcos `#painel-marcos` (com dica), loja, NPCs | gerado (`atualizarPainel`): vitais em texto, botão "Ver o mapa", objetivo inteiro, marcos "☐ …· Falta:" em texto, presença (`#grupo-jogadores` cai dentro da aba) | **(c)**, exceto a presença **(a)** |
| M2 | Faixa do celular | Missão · Mochila · Árvore · Diário (+ Poço) | **Mapa** · Missão · Mochila · Árvore · Diário (o Mapa que o cartão 285 tirou do solo) | **(c)** |
| M3 | Poço (Chamado) | `hud.poco` só em `#jogo .jogo-folhas` | não existe | **(c)** — conferir na etapa 3 se o Chamado vale na mesa |
| D1 | Diário | pergunta da história, pistas (com "Ver todas"), abertos, Guilda, perguntas em aberto, linha do tempo | "Pessoas" + "Pistas achadas" (`diarioDaMesa`) | **(c)** nos dois sentidos: falta a linha do tempo na mesa e "Pessoas" no solo |
| D2 | Seus Ecos | — | `#grupo-ecos` na cena (Grande Contenção) | dado de campanha, não de presença → **(c)** como lugar (vai para o Diário) |

### Desfecho

| # | divergência | solo | mesa | classe |
|---|---|---|---|---|
| F1 | Fim | `#fim-missao`: Recomeçar, Voltar à cidade, "O que vem depois", revelação da recompensa (`rpgRecompensa.revelar`) | `#grupo-fim`: frase + a linha "Recompensa de …" em texto, Voltar ao início | **(c)** |
| F2 | Amigos no fim | — | `#grupo-fim-amigos` (Adicionar amigo) | **(a)** |

### Presença (a): o que é da sala e só dela

Faixa de jogadores (`#grupo-jogadores`: nome, anfitrião, PV, pronto/escrevendo, vez, selo), "Faltam N de M",
Narrar agora, Pausar/Retomar (`#grupo-pausa`), Encerrar para todos, Sair da mesa, sobrou só você
(`#grupo-sozinho`), troca de anfitrião, sem turnos de outros, participantes/iniciativa no ⋯ do HUD, amigos no fim.
O saguão (`#grupo-preparo`) é antes da missão: fica fora do componente.

### Já unificado (não mexer)

Topo/HUD (`hud-missao.js`, modos `solo`/`mesa`/`torre`, #403/#447), `medidorHud`, `rpgDesenharCombate`, Mochila
(`inventario.js`), Ficha (`rpgFichaAventura`), mapa em tela cheia (`rpgMapa`), voz (a `#voz-faixa` é a mesma, a
mesa a move), dados da rodada (`mesa/mesa-jogo.js`).

## Eixo 2 — Evento × Rank × Origem

| caminho | divergência de TELA | observação |
|---|---|---|
| Evento (Krampus, ES) | nenhuma própria | o Krampus é campanha em grupo → caminho 2. É o eixo 1 (cartão 372) |
| Ranks altos / S | nenhuma própria | solo → caminho 1; em mesa → caminho 2 |
| Importadas (`scripts/gerador/`) | nenhuma própria | viram `data/missoes/<id>.json` → `CATALOG`; `modos: [solo, mesa]` → caminhos 1 e 2 |
| Torre (solo) | **total** | caminho 3: relato próprio, ataque e consumíveis no formulário, sem Cena/Missão/Diário, sem barra 348, sem chips; tem HUD e PE. O mundo da Torre não tem roteiro nem marcos (R13 de `app/torre_grupo.py`) |

As divergências de DADO (objetivo que não dá baixa, marco sem conclusão) são da etapa 4 (cartão 358).

## O que isso pede ao componente (entrada da etapa 2)

1. Uma marcação só (Cena · ação · painel Missão/Mochila/Árvore/Diário), com ids sem prefixo de modo e o CSS
   preso à classe do componente, nunca a `#jogo`/`#grupo-mesa`.
2. Entrada = `mundo_publico` + `marcos` (`marcosConclusao` com `objetivo`/`falta`, o contrato do cartão 359 que
   `app/validar_historias.py` valida) + `presenca` opcional.
3. Toda a lógica de C1, C4, C5, C8, C9, A2-A4, M1, M2, D1, F1 num lugar só; a presença (a) e o (b) provado
   (pronto no lugar do Agir, voto no lugar da escolha, ordem por assento, frente, rodada) entram por `presenca`.
4. Torre: decisão para a mesa/Erick na etapa 3 — entrar pelo componente com o contrato "sem marcos" (objetivo =
   vencer o guardião do andar) ou ficar declarada como modo à parte (não é missão de roteiro).
