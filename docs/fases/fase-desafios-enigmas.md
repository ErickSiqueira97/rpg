# Fase Desafios — Desafios, Enigmas e Armadilhas (desenho)

Documento de desenho (protocolo de continuidade do Plano Master, regras 2, 2a e 7). **Este PR não mexe no motor,
no front nem no importador.** Ele entrega só este documento e o esqueleto `data/desafios.json`. A implantação vem
em PRs próprios, depois da unificação de Aventuras (ver "Plano de implantação").

Convenção: **[DECIDIDO]** é o que segue o pedido e o motor de hoje, e já pode ser implementado assim.
**[PROPOSTA]** depende de ver as cartas, de playtest ou de aval do Erick/da Sasa.

## Objetivo

Levar para as missões o pacote de 110 cartas de enigmas, armadilhas e desafios (arte em pergaminho sépia: título no
topo, ilustração, **uma** frase de desafio no rodapé, sem solução impressa), com três garantias:

1. **O servidor é o juiz.** Quem abre o desafio, escolhe a perícia aceita, fixa a CD, rola e aplica a consequência é
   o motor. A IA só narra o que o motor decidiu.
2. **Só efeitos que o motor já conhece.** Falha custa dano, condição, recurso ou alarme. Nada de efeito novo sem
   [PROPOSTA].
3. **Desafio nunca trava a missão.** Todo desafio tem rota alternativa, e o motor já tem duas redes de segurança que
   continuam valendo.

## Entradas lidas

1. `docs/fases/fase-1-importador-missoes.md` e `scripts/gerador/entrada.py`: o molde da missão, os tipos de marco
   (`enigma` já existe, com crédito `teste_do_motor`), `CD_FURTIVIDADE` por rank e a regra da ameaça
   (`rota_da_ameaca` + `rota_alternativa`: "ninguém fica preso por um d20").
2. `data/missoes/labirinto-dos-espelhos-quebrados.json`: o molde gerado (bloco `molde`, marcos com `credito`).
3. `docs/fases/fase-4-1-painel-aventuras.md`: a unificação em andamento (4.1 feita; 4.2 mesa piloto; 4.3 trilha).
4. Motor:
   - `app/engine/testes.py`: escala de CD, "2 falhas no mesmo obstáculo e a ação passa com custo", dano de cenário
     com piso de 1 PV sem aviso;
   - `app/engine/acao_testes.py`: o registro de obstáculos em `world["desafios"]`;
   - `app/engine/acao_vida.py`: dano de falha só em salvaguarda e esforço físico (`_hazard_check`), `RISK_DICE`;
   - `app/engine/math.py`: `DC_LABELS`, `SKILLS`, `CONDITIONS`;
   - `app/engine/condicoes.py`: condição com rodadas, CD e salvaguarda de saída;
   - `app/engine/npcs.py`: estímulo `ruido`/`ruido_forte` que deixa os atores desconfiados ou em alerta;
   - `app/desfecho.py` e `app/progressao.py`: fim liberado, marco narrativo "pulado", corte de 25% no XP.
5. `app/missions.py` (`CATALOG`): as missões atuais, com lugar, rank e nível.
6. `docs/arte/ART-BIBLE.md`, `docs/ux/sistema-de-design.md` e `tests/test_peso_do_front.py`: a família visual de
   hoje (gravura e tarô), as regras de tela e o teto de 240 KB.
7. `CLAUDE.md`. Não há `CLAUDE.local.md` no repositório.

## Divergências nomeadas (regra 6)

**D1. O pacote das 110 cartas não está no repositório.** Não há imagem, lista nem título de carta em `docs/`,
`data/` ou `static/`. As famílias abaixo foram desenhadas a partir dos lugares das missões e do que o pedido descreve.
Tudo o que depende de ver as cartas (nomes das famílias, quantas cartas por família, proporção da imagem,
legibilidade do texto impresso) está marcado [PROPOSTA]. As três cartas de `data/desafios.json` são **exemplos de
formato**, com `"exemplo": true`, e não cartas do pacote.

**D2. `world["desafios"]` já existe no motor.** É a memória de obstáculos genéricos de `acao_testes.py` (CD fixa,
tentativas, "2 falhas e passa com custo"). Para não colidir:
- o campo da missão se chama `desafio`, dentro do bloco `molde`, como o pedido diz;
- o estado da carta durante a partida fica em `world["desafiosCarta"]`;
- o desafio de carta **usa** a entrada de `world["desafios"]` do seu obstáculo, para herdar a regra das 2 falhas.

**D3. "Alarme" não é um efeito com esse nome no motor.** O que existe é o estímulo `ruido_forte` de
`app/engine/npcs.py`, que leva os atores em cena a desconfiado ou alerta e pode disparar a reação deles. Alarme =
esse estímulo. Missão sem ator em cena não tem a quem alarmar: ver E4.

**D4. O teto de 240 KB mede só HTML, CSS e JS da primeira tela** (gzip, `tests/test_peso_do_front.py`). Imagem não
entra na conta. A carta cabe no orçamento ficando **fora** da primeira tela (CSS, JS e imagem baixados sob demanda) e
ganha um teto de bytes próprio, como o banner leve (40.960 B).

**D5. Falhar num enigma não machuca.** O motor só aplica dano e condição de falha em salvaguarda e esforço físico
(`_hazard_check`): investigar, perceber ou decifrar não tira PV. A regra fica. Enigma falho custa recurso ou alarme.

**D6. CD numérica fixa, e não o rótulo do árbitro.** Hoje a CD de um teste comum sai do rótulo que o árbitro escolhe
(`facil` 10, `medio` 13...). No desafio de carta a CD sai da tabela do rank, como a CD das pistas dos atores
(`npcs._cd_pista`) e a da Furtividade da ameaça. O árbitro só classifica a abordagem.

**D7. São 39 missões no catálogo de hoje, não 26.** A tabela de casamento cobre as 39.

## Desenho

### 1. O campo `desafio` no molde da missão

- **[DECIDIDO]** Cada missão tem de 1 a 2 desafios. O campo é uma lista em `molde.desafio` no JSON gerado (e
  `desafio:` na entrada YAML). Missão com 2 desafios usa famílias ou categorias diferentes e marcos diferentes.
- **[DECIDIDO]** Toda missão ganha um campo novo, `lugar_tipo`, com 1 ou 2 tipos do vocabulário de lugares
  (seção 5). É o `lugar_tipo` que casa a missão com as famílias de cartas. O `lugar` de hoje é nome próprio
  ("Calix, a vila dos vidraceiros") e não serve para casar.
- **[DECIDIDO]** O desafio mora num marco do próprio roteiro, do tipo `enigma` ou `exploracao` (os dois viram
  `narrativo` no motor), com crédito `teste_do_motor`. Nunca num marco de `combate`, `decisao` ou `fuga`.
- **[DECIDIDO]** A entrada não traz número de CD, de dano ou de recurso. Traz o **degrau** da carta (fácil, normal,
  difícil) e o motor calcula o resto pela tabela do rank, como `recompensa.xp_runas: tabela_do_rank`.
- **[DECIDIDO]** As 37 missões escritas em Python não são editadas: o desafio delas vem da seção `casamentos` de
  `data/desafios.json`. As missões geradas pelo importador levam o desafio no próprio JSON. O carregador lê os dois.

Forma na entrada YAML (e igual em `molde.desafio` do JSON gerado):

```yaml
lugar_tipo: [labirinto]
desafio:
  - carta: exemplo-corredor-de-reflexos     # id de data/desafios.json
    marco: caminhoDoReflexo                   # marco enigma/exploracao com credito teste_do_motor
    degrau: normal                            # facil | normal | dificil
    gancho: "Os espelhos do corredor estão quebrados em ângulos certos."   # 1 frase para o narrador, sem solução
    rota_alternativa:
      texto: "Seguir os riscos de giz dos que se perderam antes, mais devagar."
      abordagem: sobrevivencia                # perícia de SKILLS ou "sem_teste"
      custo: alarme                           # um efeito da seção 2 ou "nenhum"
```

### 2. Resolução pelo motor

**Quando abre.** **[DECIDIDO]** O servidor abre o desafio quando o marco que o hospeda vira "Próximo objetivo" e o
herói age no lugar dele. A IA nunca abre, fecha nem resolve um desafio. Ao abrir:
- a carta aparece na mesa (seção 3);
- a frase da carta entra em `world["perigosAvisados"]`. Com isso, "atravesso a ponte" deixa de ser ação trivial ali
  (`testes.dispensar_trivial` já respeita o perigo avisado);
- o motor semeia o obstáculo em `world["desafios"]` com a CD da tabela, para a regra das 2 falhas valer desde o
  primeiro teste.

**Categorias.** **[DECIDIDO]** Cada carta tem uma categoria, e ela define o teste e o que a falha pode custar:

| Categoria | Teste | Falha pode custar | Exemplo de abordagem |
| --- | --- | --- | --- |
| `enigma` | perícia de Intelecto ou Percepção (Investigação, Arcano, História, Crenças, Natureza, Intuição, Percepção) | recurso ou alarme. **Nunca dano nem condição** (D5) | decifrar a inscrição, achar a lógica das estátuas |
| `armadilha` | salvaguarda (Agilidade, Vigor ou Percepção) para escapar, ou perícia para achar e desarmar (Investigação, Percepção, Prestidigitação) | dano, condição, recurso ou alarme | placa de pressão, agulha, alçapão |
| `desafio` | perícia física ou de campo (Atletismo, Acrobacia, Sobrevivência, Furtividade, Adestrar Animais) | dano, condição ou recurso | atravessar a ponte podre, subir o poço |

**Perícia aceita.** **[DECIDIDO]** A carta lista as perícias aceitas. O árbitro classifica a ação do jogador como de
costume; o servidor confere se a perícia está na lista:
- perícia da carta: CD da tabela;
- abordagem fora da lista: **[PROPOSTA]** CD da tabela +3. Continua possível; o jogo nunca diz "isso não funciona".

**CD por rank.** **[DECIDIDO]** A base é a da Furtividade da ameaça (`CD_FURTIVIDADE` do importador), estendida ao
rank E, porque é a única tabela de CD por rank que o jogo já tem:

| Rank | E | D | C | B | A | S |
| --- | --- | --- | --- | --- | --- | --- |
| Nível sugerido | 1–2 | 3–4 | 5–7 | 8–10 | 11–16 | 17–20 |
| CD base | 10 | 12 | 13 | 14 | 15 | 16 |

- Degrau da carta: fácil −2, normal 0, difícil +2. **[PROPOSTA]** os valores do degrau, a conferir em playtest.
- A CD final fica entre 8 e 18. O motor já limita qualquer teste de missão a 20.
- Missão sem rank (a inicial, Farol de Véspera) usa a linha E.

**Consequências da falha.** **[DECIDIDO]** Só quatro famílias de efeito, todas com código no motor hoje:

| Efeito | Como o motor já faz | Limites do desafio |
| --- | --- | --- |
| `dano` | `RISK_DICE` (`dano_leve` 1d4, `dano_medio` 1d6, `dano_grave` 1d8, mais o bônus do nível) por `acao_vida._risk_damage` | Faixa pelo rank: E–D leve, C–B médio, A–S grave; o degrau sobe ou desce uma faixa, sem passar de grave. **Piso de 1 PV sempre** (`limitar_dano_sem_aviso(..., sempre=True)`): desafio nunca derruba o herói |
| `condicao` | `condicoes.aplicar(alvo, cid, rodadas, cd=..., salvar=...)` | Só `caido`, `envenenado`, `amedrontado`, `cego`, `surdo`, `agarrado`, `contido`; `atordoado` só em A e S. De 1 a 3 rodadas, com salvaguarda de saída na CD do desafio. Proibidas: `paralisado`, `petrificado`, `inconsciente`, `exaustao`, e as que não são castigo (`invisivel`, `enfeiticado`) |
| `recurso` | `world["pe"]` (PE) e a mochila (`inventory`, uma unidade de um consumível) | PE: E–D 1, C–B 2, A–S 3 **[PROPOSTA]**. Consumível: a carta nomeia a categoria (tocha, corda, poção); sem o item, vira perda de PE. **Runas nunca** (a economia fica fora da mesa) |
| `alarme` | estímulo `ruido_forte` aos atores em cena (`npcs.reagir`) | Só tem efeito com ator em cena (D3, E4) |

Mais duas coisas que o motor já faz e que continuam valendo em toda falha de desafio, sem nada novo:
- a falha deixa uma pista parcial conforme a margem (`_clue_grade`);
- repetir a mesma tentativa sem abordagem nova não rola de novo (`_challenge_repeat`).

**Sucesso.** **[DECIDIDO]** O sucesso credita o marco (`teste_do_motor`) e o estado da carta vira `superado`. Uma
carta pode liberar uma pista ou um ponto de interesse do roteiro, por id, como as escolhas fazem hoje.

**Mesa (grupo de até 8).** **[PROPOSTA]**, porque depende do motor de mesa da Fase 4.2:
- enigma: qualquer herói tenta, um por vez na rodada; a primeira aprovação resolve; quem ajuda dá vantagem;
- armadilha: salvaguarda de cada herói na área, com o dano rolado uma vez para todos (regra já adotada em
  `docs/regras.md`, "Dano por salvaguarda");
- desafio físico: cada herói que atravessa faz o teste; as falhas contam no obstáculo do grupo;
- escolher a rota alternativa em mesa é votável, como `escolha.votavel`, com desempate do anfitrião.

**Estado.** **[DECIDIDO]** `world["desafiosCarta"][<id da carta>]` guarda `estado` (`pendente`, `aberto`,
`superado`, `superado_com_custo`, `contornado`, `pulado`), `marco`, `cd`, `rota` e a chave do obstáculo em
`world["desafios"]`.

**O narrador.** **[DECIDIDO]** A IA recebe o título, a frase, o `gancho`, o estado e a linha do motor com o
resultado. A instrução é: descrever o obstáculo da carta, nunca resolvê-lo, nunca inventar efeito. A IA não recebe a
lista de perícias aceitas, para não soprar a solução.

### 3. A carta visual na mesa

**Segunda família visual.** **[DECIDIDO]** O jogo passa a ter duas famílias:
- **Gravura** (a de hoje): tarô, heróis, itens, técnicas. A moldura é do CSS e a imagem é só o objeto.
- **Pergaminho** (nova): só os desafios. Aqui é o contrário: **a arte já é a carta**. O papel sépia, o título e a
  frase vêm na imagem, e o CSS não põe moldura, sombra pesada nem caixa em volta (regra 10, nada de caixa dentro de
  caixa). Como na art bible, a imagem é igual no tema claro e no escuro; só a superfície em volta muda.

**Onde aparece.** **[DECIDIDO]** A carta é uma peça única na tela da aventura, como o dado da Fase 0: uma por vez,
no palco acima do campo de ação, sem cobrir o registro. Duas etapas:
1. **Revelação:** a carta inteira, com a frase repetida em texto e um botão "Seguir". Com
   `prefers-reduced-motion`, aparece sem animação de virar.
2. **Faixa:** depois do "Seguir", a carta encolhe para uma linha no registro (miniatura, título, frase), que reabre a
   carta ao toque.

O resultado é carimbado sobre a carta em texto, não em imagem: "Superado", "Superado com custo", "Contornado".

**Tamanhos.** A proporção 2:3 é **[PROPOSTA]** até ver as cartas.

| Tela | Revelação | Faixa | Imagem servida |
| --- | --- | --- | --- |
| 360×640 | folha de baixo, largura cheia; carta 240×360, frase e "Seguir" sem rolar | 56 px de altura | `-480.webp` |
| 412×892 | carta 280×420 | 56 px | `-480.webp` (ou `-640.webp` em densidade 3) |
| desktop (≥1024) | carta 300×450 na coluna lateral, ao lado do registro | 56 px | `-640.webp` |

**Peso.** **[DECIDIDO]**
- Dois derivados WebP por carta: `<id>-480.webp` até 40.960 B (o teto do banner leve) e `<id>-640.webp` até
  65.536 B. A miniatura da faixa reusa o `-480` reduzido por CSS, sem terceiro arquivo.
- Nada da carta entra no `index.html`: a imagem usa `loading="lazy"` e só é pedida quando o desafio abre.
- O CSS e o JS da carta ficam em arquivos próprios (`static/desafio.css`, `static/desafio.js`), baixados sob demanda
  no primeiro desafio, como o `bestiario.js`. Assim nem a primeira tela (240 KB) nem o CSS tardio (10 KB) mudam.
- **[PROPOSTA]** Pré-carregar a imagem quando o marco anterior ao do desafio for creditado, para a revelação não
  esperar a rede.

**Acessibilidade.** **[DECIDIDO]** O `alt` traz o título e a frase. A frase também aparece em HTML abaixo da carta,
sempre, porque o texto impresso na arte pode ficar ilegível a 240 px. **[PROPOSTA]** Se as cartas tiverem texto
legível a 240 px, a frase em HTML pode virar só leitura de tela.

**Arte e licença.** **[PROPOSTA]** A art bible exige aval do Erick para toda arte nova e registro em
`LICENSES-ASSETS.md`. Falta confirmar a origem e a licença do pacote antes de implantar.

### 4. Regra de ouro: todo desafio é contornável

Três camadas, das quais duas já existem no motor:

1. **[DECIDIDO] Rota alternativa declarada.** Todo desafio traz `rota_alternativa` (texto, abordagem e custo). O
   importador recusa desafio sem ela, como já recusa ameaça sem `rota_alternativa`. A rota credita o marco por
   inteiro (estado `contornado`, XP cheio): é outra forma de resolver, com o seu custo.
2. **[DECIDIDO, já existe] Duas falhas e passa com custo.** Depois de 2 falhas no mesmo obstáculo, a ação passa sem
   nova rolagem e sem perder PV (`testes.FALHAS_PARA_PASSAR`). O estado vira `superado_com_custo`.
3. **[DECIDIDO, já existe] Fim liberado.** O marco do desafio é narrativo, então o fim liberado de `desfecho.py` pode
   marcá-lo como "pulado" se a história travar (corte de 25% no XP de `progressao.py`). O chefe nunca é pulado, e o
   desafio nunca mora no marco do chefe.

E mais três travas de desenho **[DECIDIDO]**:
- o crédito do desafio nunca passa por dano;
- dano de desafio nunca derruba (piso de 1 PV);
- nenhum outro marco depende do estado `superado`: `contornado`, `superado_com_custo` e `pulado` abrem o caminho do
  mesmo jeito.

### 5. Casamento inicial: lugares, famílias e missões

**Vocabulário de lugares.** **[DECIDIDO]** 18 tipos: `ponte`, `mina`, `cripta`, `floresta`, `masmorra`,
`mecanismo`, `labirinto`, `cidade`, `casa` (estalagem, solar, correio, orfanato), `arquivo`, `estrada`, `navio`,
`deserto`, `planar` (Rasgo, Véu, tempo torto), `ermo` (vale, campo, planície, trilha), `caverna` (gruta, poço,
ninho), `arena`, `muralha` (fortaleza, torres, cerco).

**Famílias de cartas.** **[PROPOSTA]** (D1). 13 famílias, pensadas para as 110 cartas caberem em grupos de 6 a 12:

| Família | O que tem | Categorias | Lugares que casam |
| --- | --- | --- | --- |
| Travessia | pontes, cordas, abismos, correnteza, gelo fino | desafio, armadilha | ponte, ermo, planar, estrada |
| Subterrâneo | desabamento, gás, túnel estreito, trilhos, escuro | desafio, armadilha | mina, caverna, masmorra |
| Jazigo | sarcófagos, selos, estátuas, ossos, inscrição de túmulo | enigma, armadilha | cripta, mina |
| Engrenagem | alavancas, pêndulos, trancas, placas de pressão | enigma, armadilha | mecanismo, masmorra, cidade, casa |
| Mata | espinhos, pântano, trilha falsa, laço de caçador, névoa | desafio, armadilha | floresta, ermo |
| Charada | charadas, palavras, nomes, regras de uma casa | enigma | casa, arquivo, mecanismo, cripta, masmorra, ermo |
| Reflexo | espelhos, ilusões, portas falsas, duplos, andares repetidos | enigma, armadilha | labirinto, caverna, arena, deserto |
| Estante | livros, cofres, cifras, tinta, selo de cera | enigma | arquivo, casa, cidade |
| Soleira | fechaduras, alçapões, agulha, sino de alarme, cão de guarda | armadilha, desafio | casa, cidade |
| Maré | convés, cordame, porão alagado, neblina | desafio, armadilha | navio, cidade (porto) |
| Brasa e areia | chão quente, vapor, areia movediça, tempestade | desafio, armadilha | deserto, estrada, ermo, caverna |
| Véu | runas, portais, gravidade torta, tempo que repete | enigma, armadilha | planar, cidade, casa, masmorra |
| Bastião | muralha, seteira, portão, sentinela, guindaste | desafio, armadilha | muralha, arena, navio |

**Missões atuais.** **[DECIDIDO]** o `lugar_tipo` de cada missão; **[PROPOSTA]** as famílias e o marco sugerido,
que dependem das cartas. Os marcos sugeridos saem dos passos do próprio roteiro.

| Missão | Rank | `lugar_tipo` | Famílias | Onde entra o desafio (sugestão) |
| --- | --- | --- | --- | --- |
| farol-de-vespera | — (E) | cidade, casa | Maré, Soleira | a subida do farol; 1 desafio fácil |
| livro-do-sal | E | cidade, casa | Estante, Soleira | o cofre aberto sem arrombamento; o armazém alagado |
| contrato-horto-borrado | E | ermo | Mata | os canteiros até a bica rachada |
| contrato-feira-horas-vagas | E | estrada, cidade | Engrenagem | o Viaduto das Engrenagens |
| travessia-livro-de-contas | E | navio | Maré | o porão com as caixas de Vasco |
| contrato-ninho-raso | D | caverna, masmorra | Subterrâneo, Véu | os degraus que descem enquanto o corpo sobe |
| contrato-estrada-de-brasa | D | estrada, arquivo | Brasa e areia, Estante | o campo de cinza quente; o arquivo desabado |
| missao-urna-da-companhia | D | ermo, ponte | Travessia, Mata | a ponte que o anão Bento escorou |
| missao-exame-dos-cartografos | D | ermo | Charada, Mata | as etapas do exame (as regras mudam): 2 desafios |
| cripta-de-khorval | D | mina, cripta | Jazigo, Subterrâneo | `tresEstatuas`, o enigma das três estátuas |
| labirinto-dos-espelhos-quebrados | D | labirinto | Reflexo | `caminhoDoReflexo` (já é enigma com `teste_do_motor`) |
| contrato-masmorra-contrapeso | C | masmorra, mecanismo | Engrenagem | o ritmo do pêndulo: 2 desafios |
| contrato-vale-desbotado | C | ermo, caverna | Mata, Subterrâneo | as trilhas até a gruta |
| contrato-pedagio-da-vila-seca | C | ponte, cidade | Travessia, Soleira | o casarão da ponte |
| missao-familia-de-rufino | C | ermo, casa | Mata, Soleira | o moinho abandonado |
| travessia-fruto-que-nao-apodrece | C | navio | Maré | o porão, fora dos dias de viagem |
| missao-estalagem-nomes-riscados | C | casa | Charada, Estante | o livro de hóspedes |
| contrato-poco-segundo | B | caverna, masmorra | Subterrâneo, Reflexo | os andares que se repetem |
| contrato-torres-de-cinza | B | muralha, ermo | Bastião, Brasa e areia | o campo de cinza até o acampamento dos cinzentos |
| contrato-lote-sem-mundo | B | casa, planar | Soleira, Véu | a caixa que tiquetaqueia no salão |
| contrato-caderno-de-cinzas | B | arquivo | Estante, Charada | as estantes de cinza; comparar a letra |
| missao-hora-que-se-repete | B | cidade, planar | Véu, Engrenagem | a volta da hora |
| travessia-imediato-partido | B | navio | Maré, Bastião | o guindaste das Docas |
| missao-torneio-da-taca-rachada | B | arena | Bastião, Reflexo | a areia da arena antes da final |
| contrato-fenda-rubra | A | caverna, planar | Brasa e areia, Véu | a pedra quente e o ar que treme |
| contrato-cartas-ao-ontem | A | casa, planar | Estante, Véu | as cartas com o carimbo de ontem |
| contrato-estalagem-sem-nome | A | casa | Charada, Soleira | a regra da casa e a porta sem chave |
| missao-correio-que-entrega-ontem | A | casa, planar | Estante, Véu | a caixa velha dos fundos |
| missao-casa-das-criancas-de-ferro | A | casa | Soleira, Engrenagem | o portão de ferro e o fole da forja |
| missao-menina-que-segura-a-tempestade | A | deserto | Brasa e areia | a tempestade e o telhado da vidraria |
| missao-homem-que-desfia-os-anos | A | ermo, casa | Mata, Soleira | a cela mais funda da Casa do Fuso |
| missao-casa-que-anda-sobre-a-tinta | A | casa, planar | Soleira, Véu | as rachaduras da casa |
| missao-palavra-que-o-comendador-levou | A | casa, cidade | Charada, Soleira | a última palavra; os sinos do solar |
| missao-tres-que-cavam-a-cinza | A | ermo | Brasa e areia, Mata | o caminho tatuado nas costas dos três |
| contrato-cacada-do-rasgo | S | planar, ponte | Travessia, Véu | a trilha que muda; a última ponte |
| missao-muralha-de-brumal | S | muralha, cidade | Bastião, Engrenagem | a alavanca do porão do conselho |
| missao-camaras-do-relogio-que-testa | S | mecanismo | Engrenagem, Charada | as câmaras de prova: 2 desafios |
| missao-escada-que-fura-o-teto-do-rasgo | S | masmorra, planar | Travessia, Véu, Charada | a prova de um dos andares: 2 desafios |
| missao-pedido-que-vira-vidro | S | deserto, casa | Reflexo, Brasa e areia | o vidro do Paço dos Ponteiros |

Contagem de uso por família nas 39 (para guiar a distribuição das 110): Soleira 10, Véu 9, Mata 7, Charada 7,
Estante 6, Engrenagem 6, Brasa e areia 6, Maré 4, Subterrâneo 4, Travessia 4, Reflexo 4, Bastião 4, Jazigo 1.
**[PROPOSTA]** As famílias muito usadas pedem mais cartas, para a mesma carta não se repetir entre missões vizinhas.
Jazigo tem 1 missão hoje e tende a crescer com os lotes do Caju.

**[DECIDIDO]** Nas travessias de navio, o desafio fica num marco de porto ou de porão, nunca num dia de viagem (os dias
são do motor, `viagem.py`). **[PROPOSTA]** Uma carta da família Maré pode virar encontro de viagem numa fase futura.

### 6. Validação no importador (quando implantar)

**[DECIDIDO]** O leitor da entrada recusa, falhando alto como já faz:
- `desafio` ausente, vazio ou com mais de 2 itens;
- carta que não existe em `data/desafios.json`, ou cuja família não casa com nenhum `lugar_tipo` da missão;
- marco que não existe, que não é `enigma` nem `exploracao`, ou cujo crédito não é `teste_do_motor`;
- dois desafios no mesmo marco, ou com a mesma família e a mesma categoria;
- `rota_alternativa` sem texto, sem abordagem (perícia de `SKILLS` ou `sem_teste`) ou sem custo;
- efeito de falha fora da lista da seção 2, dano ou condição em enigma, condição proibida ou fora do rank;
- qualquer número de CD, dano ou PE na entrada (sai da tabela do rank).

## Esqueleto `data/desafios.json`

Entregue neste PR. O formato de cada seção:
- `tabelas`: CD por rank, degraus, faixa de dano por rank, PE por rank e condições permitidas, com a origem de cada
  número no motor;
- `lugares`: o vocabulário de `lugar_tipo` e as famílias que casam com cada um;
- `familias`: as 13 famílias [PROPOSTA], com categorias e perícias aceitas;
- `cartas`: vazio de cartas do pacote; três exemplos de formato (`"exemplo": true`);
- `casamentos`: as 39 missões com `lugar_tipo` e famílias, sem carta escolhida ainda.

O `.gitignore` ganha `!data/desafios.json`, porque `data/*` é ignorado.

## Plano de implantação (depois da unificação de Aventuras)

Nada disto começa antes do merge da Fase 4.3 (fusão em trilha). Motivos: o desafio em mesa depende do motor de mesa da
4.2, e a trilha da 4.3 muda o molde da missão; implantar antes obrigaria a refazer o molde. Um PR por vez, cada um com
o seu documento de fase, como manda o protocolo.

1. **PR D1 — Motor.** Carregador e validador de `data/desafios.json` (`app/desafios.py`); abertura do desafio pelo
   servidor; CD fixa no contexto do teste; perícia aceita e abordagem fora da lista; os quatro efeitos com os limites
   da seção 2; `world["desafiosCarta"]`; crédito do marco; a frase em `perigosAvisados`; o que vai ao narrador.
   Testes: cada efeito, piso de 1 PV, enigma sem dano, 2 falhas, rota alternativa, fim liberado com desafio.
   Sem UI.
2. **PR D2 — Importador.** `lugar_tipo` e `desafio` na entrada, a validação da seção 6, a superfície no JSON da
   missão, o LEIA-ME e os testes de recusa. A Missão 02 regenerada com o seu desafio, sem mudar outro byte.
3. **PR D3 — Carta na mesa.** `static/desafio.css` e `static/desafio.js` sob demanda, revelação e faixa, carimbo do
   resultado, tema claro e escuro, movimento reduzido. Teste de tela novo, `scripts/ux/checar-desafio.mjs`, no CI,
   com prints em 360×640, 412×892 e 1366×768, e o teste de peso intocado.
4. **PR D4 — Cartas.** Depois do aval do Erick e da licença confirmada: as 110 cartas preparadas pelo pipeline de
   arte (`-480` e `-640`, com teste de teto de bytes), o manifesto, `LICENSES-ASSETS.md` e as fichas em
   `data/desafios.json` (família, categoria, perícias, efeito, degrau). Aqui as [PROPOSTA] de família e proporção
   viram [DECIDIDO] ou mudam.
5. **PR D5 — Casamento nas missões.** As cartas escolhidas para as 39 missões em `casamentos` (e no YAML das
   geradas), um playtest por rank e o ajuste dos degraus. `docs/mapa-do-que-falta.md` marcado no PR que entregar.

Cada PR atualiza `docs/mapa-do-que-falta.md` ao entregar, como pede o `CLAUDE.md`.

## Fora de escopo deste PR

- Qualquer código de motor, front, importador ou teste.
- Escolher as cartas de cada missão (depende do pacote).
- Gerar ou editar arte.
- Mexer em PRs abertos ou nas Fases 4.2 e 4.3.

## Checkpoint

- Feito: documento de desenho e esqueleto `data/desafios.json`, em PR rascunho.
- Próximo passo exato: revisão da Sasa e do Erick nas [PROPOSTA]; o pacote das 110 cartas no repositório (ou a lista
  delas) para fechar famílias e proporção; depois do merge da 4.3, abrir o PR D1.
