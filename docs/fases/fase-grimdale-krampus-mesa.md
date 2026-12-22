# Fase: Grimdale — a mesa do Krampus (batida 2 do evento de Natal)

Prioridade do Erick (21/12 20:51–20:57): a comunidade votou Krampus (3 × 0 × 0) e ele mandou priorizar — com o refinamento **"tem que ser uma mesa de alto nível"** e **clima de terror de verdade** com o padrão de narração da casa. Chefe: **Krampus** (nome do folclore, decisão do Erick 21/12 20:55: "vamos deixar o nome original"). Arte nossa (banner-krampus-v2), textos nossos.

Base: a branch nasceu em `02966a1`; a main avançou (#365, #366, #368) e a branch foi avançada (ff) para `39f1dee` antes de codar (22/12).

Janela do evento: 24/12/2026–06/01/2027 (sigla ES). Prazo: merges+deploy até 23/12, playtest 23–24/12.

## Desenho da mesa

- **Formato:** campanha de grupo de **1 ato** (`CampanhaGrupo`), id **`grupo-krampus`**, no motor de campanhas de grupo (`app/grupo_historias.py` / `HISTORIAS`).
- **Título (proposta):** "Os Sinos da Noite Longa". **Lugar:** Vau das Candeias e a encosta acima da vila, na noite mais longa da Longa Geada (mesma geografia da batida 1).
- **Faixa:** `recommended_level=15`, `rank_minimo="A"` (padrão das mesas de topo de `app/grupo_topo.py`), `minimo=2`, `maximo=8`. Escala por assentos = a do jogo (`app/mesa_escala.py`: vida do chefe, capangas por frente, prêmio por nº de heróis) — não criar escala nova.
- **Frentes (3, simultâneas):**
  1. **A Vila em Silêncio** — investigar a vila muda: moradores trancados, um sino que não toca; atos de ajuda à vila acontecem aqui.
  2. **A Encosta dos Sinos** — rastros na neve, sinos pendurados nas árvores, correntes arrastadas; a caçada se aproxima.
  3. **O Círculo de Correntes** — o confronto final (`final_frente`): o Krampus aparece INTEIRO só aqui.
- **Inimigos menores:** correntados (espíritos presos às correntes dele) via `inimigos_frente` nas frentes 1–2.

## Mecânica central: invulnerável, a Caçada, os Elos e o Julgamento (requisito do Erick, 21/12 20:58)

**O puzzle tem desenho próprio e FECHADO em `docs/fases/puzzle-grimdale-krampus.md`** (os 5 elos da vila, as pistas com caminhos alternativos, os elos da mesa, a conta da couraça, o anti-softlock) — é o primeiro entregável da frente e a implementação segue ele. O resumo:

**Esta criatura NÃO cai no dano — nem pro jogador mais forte do jogo (referência: Wendel, nv 16/A).** Força bruta não resolve: a mesa precisa ENTENDER a criatura. Quatro peças amarradas:

### 1. Invulnerabilidade de verdade (regra do servidor)
O Krampus começa **invulnerável**: arma e magia resvalam (dano **zerado pelo servidor** enquanto as flags do puzzle não fecham — nunca dependente da boa vontade do narrador; a narração só mostra o resvale). Ele só passa a receber dano quando a couraça de elos cai (peça 3).

> **Substituído pelo adendo do Erick (21/12 22:06), o BAIT DA VIDA:** o dano entra e a barra desce, mas a vida que chegaria a zero restaura cheia até o puzzle; depois do puzzle a restauração desliga pra sempre. Ver "Implementação" abaixo e o adendo no fim de `puzzle-grimdale-krampus.md`.

### 2. A Caçada não para durante a investigação
Enquanto a mesa procura pistas e desfaz os atos, **ele caça ativamente**: o relógio da Caçada roda nesta fase (emboscadas e pressão; reusar a maquinaria de caçada/relógio que o motor já tem, no menor encaixe). Investigar não é fase segura.

### 3. O puzzle são os Elos — e o Julgamento vira mecânica
A proteção dele é a **corrente**: cada **elo** nasceu de um ato egoísta/cruel concreto da história da vila (e, durante a missão, da própria mesa). A mesa descobre **quais atos forjaram os elos** por pistas com **mais de um caminho** (investigação, NPCs, rotas sociais — usar a **superação generalizada** do motor, `superacao` com `exige`/`rotas` do #353, pra mesa forte não travar nem pular a fase). **Desfazer o ato** (devolver o que foi tomado, libertar quem foi acorrentado, reparar o dano) **quebra o elo correspondente**. Elos suficientes quebrados → a couraça cai → ele recebe dano.

O **Julgamento (sinos × elos)** alimenta o puzzle:
- **Sinos** = atos generosos da mesa (ajudar, proteger, poupar, cumprir promessas); **Elos** = atos egoístas da mesa (saquear, abandonar, ameaçar, quebrar palavra) — marcadores declarados nos dois grupos.
- **Mesa que julgou bem chega com menos elos pra quebrar** (elos da vila já rachados/fracos pelo saldo positivo); **mesa egoísta forjou elos a mais** (os atos dela viram elos extras na corrente). O Julgamento é a mecânica, não um placar.

### 4. A luta depois da couraça — o chefe mais duro do evento
Vulnerável, ele continua brutal: escala de mesa de alto nível (`app/mesa_escala.py`), e a balança sinos × elos modula **fúria contida** (saldo positivo: dano contido, sem invocação extra) × **fúria total** (saldo negativo: dano maior + invoca correntados, teto pela escala). Nada de saco de pancada.
- **O Saco é o resgate no lugar da morte:** herói que cai vai **pro Saco** (capturado, fora de combate, resgatável pela mesa com ação própria) em vez de morrer; se a mesa inteira cair, o desfecho é **captura**, não morte. Dentro do Saco também estão **os levados da vila** (ver "A levada" abaixo): libertá-los é parte do desfecho.
- A missão **só conclui na escolha final explícita** da mesa (marco tipo `final`, votação): o destino do Krampus e do sino, com saídas moldadas pelo saldo e pelos elos quebrados.

Implementação: a menor que funcione de verdade — dados declarados no roteiro (elos e seus atos, grupos do julgamento, limiar de quebra) + regras no motor da mesa (invulnerabilidade no ponto de dano do chefe; leitura dos marcos no `_motor_da_mesa`/`mesa_escala`), com testes provando: dano zerado antes da quebra, dano normal depois; quebra de elo por desfazer o ato; elos a mais por ato egoísta da mesa; os dois modos de fúria; herói caído vai pro Saco e pode ser resgatado. Sem sistema genérico novo além dos ganchos declarativos.

## Clima: terror com o padrão de narração da casa (requisito do Erick, 21/12 20:57)

A missão **declara o clima nos campos que já alimentam o narrador** (`lore`, `ambiente`, `abertura`, `beats` — via `format_script`/contexto da mesa em `app/grupo_narracao.py`); nenhum sistema novo de tom:

- **Antecipação e som:** o Krampus é OUVIDO muito antes de ser visto (sinos ao longe, corrente arrastando, o silêncio errado da vila); aparição inteira só no clímax (Círculo de Correntes).
- **Prosa sensorial e curta** na tensão (frio, respiração, escuridão, o sino que toca uma vez só); medo do que não se vê; **sem gore gratuito**.
- **Ganchos de dado no tema:** crítico = o sino toca limpo/perto; falha = a corrente arrasta mais perto. O Julgamento aparece na narração **como som** (sinos × correntes), nunca como placar frio.
- **Fechamento:** monólogo no padrão combinado (iniciativa, posições, feitos, próximo passo) em tom de terror ao fim do ato.
- **Prova automatizada:** teste de que as diretivas de clima entram no contexto do narrador da mesa. **Playtest de turnos reais** conferindo o registro de terror sustentado = pós-merge (23–24/12), na rotina de playtest — quebra de clima é defeito (lente de imersão do Erick).

### Terror: rumores, lendas e a levada (escalada do Erick, 21/12 21:00)

Palavras dele: "rumores de crianças sumindo, contos, lendas, sequestro em tempo real sem eles poderem fazer nada — temos que meter o terror."

1. **A vila vive de rumores.** Crianças somem há invernos; os NPCs contam contos e lendas do Krampus em **versões contraditórias** — e **cada lenda esconde uma pista verdadeira do puzzle dos elos** no meio do exagero de taverna. Investigar = ouvir as histórias e separar verdade de exagero (casa com as rotas sociais/superação da peça 3). As lendas plantam o medo muito antes de qualquer encontro.
2. **A levada em tempo real, com impotência — cena TEATRAL (refino do Erick, 21/12 21:00).** Durante a Caçada, a mesa **presencia uma levada acontecendo — e não consegue impedir**: algo os segura (a porta acorrentada por fora, a ponte de gelo cedendo, a distância e a neve) — a cena é construída pra mesa chegar **meio minuto tarde demais**. O terror é a impotência de herói de alto nível assistindo sem poder agir.
   - **O grito é o centro da cena:** a criança **grita o caminho inteiro** enquanto a silhueta a carrega pra dentro da mata — o grito vai ficando mais longe, ecoando entre as árvores, até a neve e o vento engolirem o som. A mesa OUVE tudo, em tempo real, sem conseguir alcançar.
   - **Camadas de som na narração:** o grito; o sino batendo a cada passo dele; o arrastar da corrente — e depois **o silêncio de repente, que é pior que o grito**.
   - **Visual só em silhueta e distância:** galhos quebrando, a neve caindo dos galhos onde ele passou, o rastro que some na mata fechada. **Nada de violência gráfica** — o terror é o grito se afastando e a impotência.
   - **Encenação:** cena roteirizada como momento de palco, em **ponto fixo da Caçada (gatilho da missão)**, com diretivas de narração marcando o ritmo — frases curtas, o som antes da imagem, e o monólogo de fechamento retomando **o grito que parou**.
   - A cena é **funcional**: revela/confirma uma pista do puzzle — a criança levada é justamente a que a vila "entregou" num ato egoísta antigo, ligando a levada a um elo da corrente (desfazer esse ato ganha peso de resgate).
3. **Registro (regra dura de conteúdo):** terror por **implicação e som** — a cama vazia ainda quente, um sapatinho na neve, a mãe gritando o nome, o sino parando de repente. **NUNCA violência gráfica contra criança em cena.** Os levados **podem ser resgatados**: estão **dentro do Saco** — na luta final, libertar os levados (crianças e heróis capturados) faz parte do desfecho e pode entrar na escolha final.
4. As diretivas de narração reforçam: Krampus inteiro só no clímax; o medo se constrói de **rumor, som e ausência**.

## Mapa pintado (padrão oficial de arte, item 2)

Hoje o mapa de campanha em grupo é montado sem arte (`app/mapas.py::_mapa_do_grupo`: marcadores em diagonal sobre o fundo neutro) — é o visual que o Erick reprovou na batida 1. Para esta mesa:

- **Ponte mínima em `app/mapas.py`:** se existir `data/mapas/missao-grupo-krampus.json` (formato das missões solo: `coord`, `fundo`, `entrada`, `objetivos` com x/y, `nevoa`), o mapa da noite usa esse arquivo (fundo versionado como nas solo); sem arquivo, vale a montagem atual (as outras campanhas não mudam).
- **Arte:** script de pintura próprio em `~/workspace/orquestracao-claude/grimdale-arte/pintar_mapa_krampus.py` (seguindo o `pintar_mapa.py` da batida 1) gerando `static/img/mapas/grupo-krampus.svg` — battlemap pintado/texturizado 1600×1120 (coord 1000×700), nós **dentro** dos lugares (vila, encosta, círculo), névoa por cima. Nada de desenho vetorial chapado por script.
- Procedência registrada em `LICENSES-ASSETS.md`.

## Banner

`~/workspace/proactivity/grimdale-banner-es-21-12/banner-krampus-v2.png` (aprovado) → `static/art/banners/grupo-krampus.webp` (1536×512) + `grupo-krampus-768.webp` (≤ 40.960 B), registro em `app/banners.py` e `LICENSES-ASSETS.md`.

## Registro no evento (pontes mínimas)

- `data/eventos/grimdale-natal.json`: `missoes` ganha `"grupo-krampus"`.
- `app/eventos.py::_missoes_no_catalogo` só aceita `missions.CATALOG` — campanhas de grupo vivem em `HISTORIAS`. Ponte mínima: aceitar também ids de `HISTORIAS` (com testes; o evento continua exigindo missão existente de verdade).
- `historias_publicas()` expõe a sigla do evento (`app.eventos.sigla_da_missao`) e o front (Aventuras/carrossel) mostra **ES** no cartão da mesa como mostra no da missão solo — ajuste mínimo no JS + checador de tela, se faltar.

## Recompensa

Maquinaria de mesa existente (`app/mesa_escala.premiar` + exclusivo de mesa = selo/título, padrão de `app/mesa_missoes.py`). Item/título originais desta mesa.

## Implementação (decisões da sessão, 22/12)

Como o desenho do puzzle vira motor, sem sistema genérico novo além dos ganchos declarativos:

- **Campanha:** `app/grupo_krampus.py` (CampanhaGrupo de 1 ato, roteiro `grupo-krampus`) + registro em `HISTORIAS`.
  O puzzle fica **declarado** no ato (`AtoGrupo.couraca`: os 5 elos da vila, os 3 elos da mesa, os sinos, os números).
- **Descobrir o ato de cada elo = ator com pistas** (o mecanismo de pistas do motor, `app/engine/npcs.py`): cada elo
  da vila é um ator com 3 pistas, uma por caminho (conversar = social, investigar = registros, arredores =
  exploração), peso 1 cada, `pistasParaIdentificar: 2` — dois caminhos de três se confirmam (separar a verdade do
  exagero da lenda); falhar um deixa os outros dois. Ganho mínimo no motor: o ator pode declarar `chaves` (palavras
  que apontam para ele na ação), porque com 5 atores na mesma frente "examino o livro da capela" precisava cair no
  elo certo.
- **Couraça como regra do servidor — o BAIT DA VIDA (adendo do Erick, 21/12 22:06, que SUBSTITUIU o "dano zerado"):**
  `app/mesa_couraca.py` com uma guarda única depois de CADA ação de herói e de novo depois do patch do narrador.
  Antes do puzzle o dano é real e a barra desce (a mesa acha que está ganhando); quando a vida chegaria a zero, ela
  restaura CHEIA, quantas vezes for, com sinal narrativo ("devia cair, e não cai: os elos o seguram"). Rendição,
  convencimento, fuga e o marco dele também são desfeitos. Quem deu o golpe que o "derrubou" sente a corrente
  revidar (20% da vida máxima) e a Caçada sobe um nível inteiro. Couraça caída: `caida` é permanente nos dados da
  mesa e a restauração desliga pra sempre (nada rearma: fúria, Caçada, Saco, retomada — testado). Um ponto só cobre
  os ~15 caminhos de dano do motor (arma, magia, técnica, item, maestria, Ambição de Ferro) e a negociação do 20
  natural.
- **Quebrar elo:** elo descoberto (ator revelado) + ação na frente certa citando o desfazer declarado + o teste da
  ação (se houve) não falhou + não é só movimento. Elo da mesa: forjado pelo ato egoísta declarado (saque, ameaça —
  inclusive Intimidação contra um dos NPCs dos elos —, recusar abrigo), máx. +2; quebrado pelo desfazer dele.
  Sino: ato generoso declarado dirigido à vila (1 por ação). Couraça cai com quebrados ≥ max(3, L − ⌊sinos/2⌋).
- **Caçada:** relógio em `dados` da mesa: 3 rodadas sem elo quebrado = +1 nível; a restauração pelo golpe de um
  herói (o golpe que o "derrubaria") sobe um nível inteiro. Nível 1: emboscada de correntado; nível 2: um NPC
  em fuga entrega uma pista de um elo ainda não descoberto (`liberar_pista`); nível 3: a levada.
- **A levada (ponto fixo):** dispara no nível 3 da Caçada OU quando o 2º elo quebra (o que vier antes) — garante a
  cena também para a mesa rápida, sempre antes de a couraça cair (mínimo 3). Entrega o elo central (Nome Negado) e
  marca `levadaTestemunhada` (marco só do motor).
- **Depois da couraça:** marco `couracaRompida` (só do motor); fúria pela balança sinos − elos da mesa forjados:
  contida (dano −2, sem invocação) × total (dano +2 e invoca correntados até o teto da escala).
- **O Saco:** herói a 0 PV vai para o Saco (sem testes de morte, sem morrer); fica fora da rodada; resgate por ação
  própria no Círculo ("rasgo o saco", "liberto X do saco") com o teste não falhado → volta com 1/4 da vida. Mesa
  inteira no Saco = derrota narrada como captura.
- **Conclusão:** só no marco `final` (decisão dita da mesa, como em todas as campanhas de grupo), depois do Krampus
  superado — e ele só pode ser superado depois da couraça.
- **Narrador:** a mesa passa a mandar o `lore` do roteiro (bíblia do mestre) e o bloco do estado da corrente (em som,
  nunca placar) no contexto. Hoje o `lore` só ia para o solo (`format_script`); a ponte é uma linha.

## Publicação

- [x] Doc da fase commitado (este arquivo) — 1º commit da branch
- [x] Campanha + mecânica completa (invulnerabilidade, Caçada, Elos/Julgamento, fúria, Saco) com testes de cada regra
- [x] Diretivas de terror declaradas + teste de contexto do narrador
- [x] Banner convertido e registrado
- [x] Mapa pintado + ponte em `app/mapas.py` + JSON do mapa
- [x] Registro no evento + pontes (eventos/historias_publicas/front) com testes
- [ ] Verificação local completa (pytest focado + vizinhança, ruff, catraca, checadores de tela nas 3 resoluções com prints)
- [ ] Push por git SSH + PR aberto (não-draft) + op na fila de publicação
- [ ] (Pós-merge) Playtest de turnos reais: registro de terror + julgamento — 23–24/12

Divergências e checkpoint final: (preencher ao fechar)
