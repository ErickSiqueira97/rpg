# SRD 5.2.1: passagem para quem continuar

> Escrito em 16/12/2026 e atualizado em 20/12, a pedido do Erick, para outra sessão (ou outra IA) continuar a implantação do SRD 5.2.1
> de onde parou. Leia junto com `docs/referencias/prompt-implantar-srd52.md` (o plano e as regras que não se
> quebram) e `docs/mapa-do-que-falta.md`, seção 5y (o que já entrou, com o PR de cada parte).

## 1. Onde parou

| Etapa | Estado |
| --- | --- |
| 0. Atribuição e `origem_srd` | No `main` (PR #257). |
| 1. Itens mágicos | No `main` (PRs #258 a #262). |
| 2. Equipamento, venenos e propriedades de arma | No `main` (PRs #268, #269 e #270). |
| 3. Bestiário | PR inicial (#271), Lote 1 (#272) e Lote 2 (#276) no `main`. Lote 3 no PR deste documento. Lotes 4 a 8 por fazer. |
| 4. Magias como técnicas | Em andamento em outra sessão: M1 a M3 no `main` (#277, #278, #279) e M4 em PR. Siga o mapa (seção 5y) e os PRs dela; a lista em `docs/referencias/srd52-magias-por-lote.md` é a divisão original. |
| 5. Talentos, traços e linhagens | Por fazer. |
| 6. Características de classe | Por fazer. |


## 2. Como trabalhar (o que o Erick já combinou)

- Tudo em pt-BR: respostas, commits, textos do jogo.
- **Um PR por parte**, com o plano ou a tabela aprovada antes de codar. **Nunca mesclar no `main` sem o Erick dizer
  "pode subir".** Quando ele disser, espere o CI ficar verde (14 checagens) e mescle com merge commit.
- O Erick aprova cada lote numa tabela (nome no SRD, nome no jogo, como fica a regra, o que muda). Ele costuma
  responder num cartão de decisão com 2 ou 3 opções e uma recomendada. Item mágico e equipamento podem seguir o
  `motivo` do filtro sem pedir item por item; o resto (monstros, magias, talentos, traços, características) é
  sempre pedido.
- Ao fim de cada PR: marque `[x]` com o número do PR na seção 5y do mapa, atualize `docs/srd52-comparacao.md`, e
  diga ao Erick o que entrou, o que ficou de fora e o que não deu para conferir (a tela no celular, por exemplo).
- Portões que precisam passar antes do PR:
  - `.venv/bin/python -m pytest -q -p no:cacheprovider --basetemp=/tmp/x` (cerca de 3 minutos, uns 2900 testes);
  - `node --test tests/js/*.test.mjs`;
  - `.venv/bin/ruff check app`;
  - `.venv/bin/python scripts/catraca.py` (a complexidade não pode subir; hoje são 56 funções acima de 12 e 0 erros
    de mypy no motor);
  - `.venv/bin/python scripts/balanceamento.py` (as 15 classes e as 18 raças entre 35% e 65%);
  - no bestiário, também `.venv/bin/python scripts/srd52_bestiario.py --conferir`.
- O motor (`app/`) nunca lê `data/srd52/` (teste `test_motor_nao_le_o_catalogo`). Os scripts podem ler. Todo
  registro que vem do SRD leva `origem_srd` no formato `<tipo>:<index>`.
- Nomes: nada de D&D, Wizards ou dos termos protegidos de `app/termos.py`; no máximo 1 em 5 com vocabulário de mar
  ou litoral. Monstro de mitologia pode manter o nome (Grifo, Medusa); monstro inventado pelo D&D ganha nome nosso.

## 3. Etapa 3: como fazer um lote do bestiário

### O caminho das fichas

1. `scripts/srd52_bestiario_textos.json`: os textos escritos à mão, por `index` do SRD. Campos: `id` (snake_case,
   único), `nome`, `lore`, `pergunta` (termina em "?"), `pista`, e os opcionais `lugar`, `especial` ("auto", `null`
   ou a ação escrita à mão), `especialNome` (nome em português da ação automática), `nota` e `ajuste` (campos da
   ficha trocados à mão, aprovados no lote).
2. `.venv/bin/python scripts/srd52_bestiario.py` converte com as fórmulas do jogo e grava `data/bestiario.json`,
   seção `srd`. Só entram as criaturas que têm texto.
3. `app/cacada.py` lê essa seção; `app/rotina.py` monta uma Caçada por criatura
   (`rotina-caca-<lugar>-<rank>-<id>`), e o quadro só oferece a Caçada se o nível da criatura for no máximo o do
   herói.

As fórmulas: o desafio dá o nível (arredondado, de 1 a 20) e o rank (1–2 E, 3–4 D, 5–7 C, 8–10 B, 11–16 A, 17–20 S).
Vida, CA, ataque e dano ficam na faixa do nível; o SRD só diz a posição da criatura entre as do mesmo nível. O
multiataque vira um golpe só. A primeira ação com salvaguarda (ou o sopro) vira a ação especial: CD até 17, até 6
dados, recarga de 3 rodadas, condição por 2 rodadas (1 para atordoado, paralisado e petrificado).

### Lugares da rotina

`vespera` (Arredores de Véspera: campos e matas), `metronomo` (Engrenagens do Metrônomo: máquinas e oficinas),
`aquarela` (Ladeiras da Aquarela: encostas, charcos, tinta), `cinzario` (Ruínas de Cinzário: cinza, calor,
ruínas), `avesso` (Galerias do Avesso: subterrâneo). Nenhum tem mar.

### Para montar a tabela do lote

Um script descartável chama `converter()` de `scripts/srd52_bestiario.py` para cada criatura do lote (com
`mesmo_nivel` = todas as `entra`/`adaptado` do mesmo nível, como faz `montar()`), e `cacada_lutas.taxa(classe,
nivel, ficha, 20)` para as 15 classes com o herói no nível da criatura. A tabela mostra: SRD (CR), nome no jogo,
rank e nível, vida/CA do SRD e do jogo, golpe, ação especial, lugar, observações e a pior classe. Publique como
Claude Doc e peça o ok num cartão.

### Lições dos lotes 1 a 3 (evitam retrabalho)

- **No máximo uma imunidade a dano por criatura** (`tests/test_bestiario2.py`). Se o SRD der duas, uma vira
  resistência pelo campo `ajuste`, e isso aparece na tabela ou na resposta ao Erick.
- **Pior classe abaixo de 50%:** quando a fórmula põe a criatura no topo de vida, CA, ataque e dano ao mesmo tempo
  (aconteceu com o Verme Colossal), proponha um `ajuste` à mão na tabela.
- **Sem lugar que caiba, não entra:** CR 0, montarias e marinhas ficaram adiadas no Lote 1, e gente comum ou da lei
  no Lote 2 (decisões do Erick). O Merrow, marinho, também ficou adiado.
- **Formas do mesmo bicho viram uma criatura** (licantropos: só a forma híbrida). O mesmo vale para o vampiro
  (três fichas: `vampire-vampire`, `vampire-bat`, `vampire-mist`) no Lote 8.
- **Quem conjura:** a lista de magias some, e uma magia vira a ação especial escrita à mão no campo `especial`.
- **Ação passiva do SRD** (olhar que petrifica) pode virar a ação especial escrita à mão.
- **Testes:** cada lote ganha `tests/test_srd52_bestiario_loteN.py` (quem entra, quem fica fora, regra adaptada e
  `cacada_lutas.taxa(...) >= MINIMO` para cada classe). Os testes antigos já ignoram o grupo `cacadas` onde
  precisam (`test_bestiario2`, `test_mapeamento_referencias`).
- O banner da Caçada é o da praga do mesmo lugar (`app/banners.py`), até ter pintura própria.

### Os lotes que faltam

| Lote | Grupo | O que há no filtro (sem os já feitos) | Atenção |
| --- | --- | --- | --- |
| 4 | Mortos-vivos, limos, plantas e constructos | 16 mortos-vivos (com o enxame de garras rastejantes e o esqueleto de cavalo de guerra), 4 limos, 6 plantas, 10 constructos | Ghoul e afins paralisam: CD até 17, 1 rodada. Planta CR 0 (arbusto desperto, fungo que grita) pode cair na regra do CR 0. |
| 5 | Fadas, elementais e gigantes | 15 do tipo fada (goblins, bugbears, hobgoblins e worg contam como fada no SRD 5.2.1), 17 elementais (o tritão `merfolk-skirmisher` é marinho), 10 gigantes (o `troll-limb` é parte do troll, não criatura) | Goblin, bugbear e hobgoblin são nomes genéricos? Proponha nomes nossos. Elementais de água e tritão: sem lugar com água. |
| 6 | Celestiais e corruptores | 9 celestiais (águia, alce e coruja gigantes são celestiais no SRD), 29 corruptores | Os corruptores entram com o tipo `corruptor`. Sahuagin é marinho. Nomes de demônio e diabo do D&D (balor, marilith, erinyes etc.) precisam de nome nosso. |
| 7 | Dragões | 25: filhotes e jovens das 10 cores, tartaruga-dragão (marinha), meio-dragão, guerreiro kobold, pseudodragão e wyvern | Sopro vira a ação especial automática. |
| 8 | Chefes com ação lendária | 20 fichas: aboleth, 10 dragões adultos, 2 anciões, senhor das múmias, 2 esfinges, unicórnio e o vampiro (3 fichas, uma criatura) | Viram chefe pelas regras de `app/engine/chefe.py` (vida no topo, `chefe: true`, convencer só no 20 natural). O conversor já faz isso quando há `legendary_actions`. |

## 4. Etapa 4: magias como técnicas

> Os lotes M1 a M3 já entraram (PRs #277 a #279) e decidiram na prática quantas técnicas vão para as Vias e quantas
> viram pergaminho. Siga o que eles fizeram; o que está abaixo é o plano original, útil como referência.

### O que o jogo já tem

- `app/techniques.py`: 93 técnicas das Vias (`_TABELA`), 21 magias em pergaminho (`MAGIAS`) e 30 dos círculos 3 a 5
  (`CIRCULOS_ALTOS`). As 9 Vias: `folego_interior`, `aura`, `grimorio`, `transmutacao`, `rancor`, `fe`, `engenho`,
  `sangue`, `culinaria`, mais a Energia sem Via (`""`) e o pergaminho geral (`"*"`).
- Os modos (`MODOS`): `ataque`, `cura`, `vigor` (PV temporários), `condicao`, `area`, `reacao` e `utilidade`. Cada
  técnica nova passa por `validar_tecnica()`. Os campos extras são `efeito` e `usos`, descritos no comentário logo
  abaixo de `MODOS`.
- O motor decide os números pelo círculo (`docs/tecnicas.md`): ataque de (círculo + 2 + círculo ÷ 2)d6 + mod, truque
  de 2d6 (3d6 no 5, 4d6 no 11, 5d6 no 17), cura de (círculo + 1)d6 + mod, PV temporários de 2d4 + 4 mais 5 por
  círculo. O custo em PE vem de `custo_pe()`. O teto é o círculo 5.
- As 15 magias da Etapa 2 do plano de poderes e as 6 da Fase C7 estão em `docs/poderes.md`, com os nomes aprovados.

### A lista

`docs/referencias/srd52-magias-por-lote.md` tem as 292 magias que entram (179 `entra`, 113 `adaptado`), em 7 lotes:

| Lote | Círculo no jogo | Magias |
| --- | --- | --- |
| M1 | Truques | 27 |
| M2 | 1 | 56 |
| M3 | 2 | 55 |
| M4 | 3 | 39 |
| M5 | 4 | 34 |
| M6 | 5 (nível 5 no SRD) | 33 |
| M7 | 5 (níveis 6 a 8 no SRD, que descem ao teto) | 48 |

Cada linha traz o `motivo` do filtro e um palpite do papel (já existe, ataque, área, condição, cura/defesa/reação,
invocação, utilidade, só cena). M2 e M3 são grandes: divida cada um em duas tabelas (combate primeiro, utilidade
depois). As 47 que ficam de fora estão no fim do arquivo e em `docs/srd52-fica-de-fora.md`.

### Como montar a tabela de cada lote (para o ok do Erick)

Colunas: SRD (index), nome proposto no jogo, Via, círculo, modo, efeito no motor (dano, condição, salvaguarda,
rodadas, alvos), de onde se aprende (trilha da Via ou pergaminho) e o que muda em relação ao SRD.

Regras para propor:

1. **Não duplicar.** Se o `motivo` diz que o jogo já tem (Cadeia de Relâmpagos, Dissolução, Folhear o Amanhã,
   Muralha de Gelo, Aquarela Falsa, Voz de Bronze, Passo do Rasgo e outras), a linha só ganha `origem_srd` na
   técnica que existe.
2. **Via pelo sabor:** fogo, gelo e raio no Grimório; luz, cura e proteção na Fé; maldição, medo e necrótico no
   Rancor; ácido, pedra e corpo na Transmutação; vento e movimento no Fôlego; força e impacto na Aura; máquinas no
   Engenho; vida e forma no Sangue; comida e porções na Culinária. Uma magia que serve a várias Vias pode ir para o
   pergaminho geral (`"*"`).
3. **Números do motor, nunca do SRD.** O círculo define o dano, a cura e o custo. Condições só as de
   `app/engine/condicoes.py`, com salvaguarda e rodadas. Área até 3 alvos (4 no círculo 5).
4. **Só cena:** o narrador conta e o motor não muda. Pergunte ao Erick se essas viram técnica de utilidade ou ficam
   só como referência para o narrador.
5. **Nomes originais**, como no bestiário. A tradução do filtro é provisória.
6. **Balanceamento:** depois de cada lote, rode `scripts/balanceamento.py` e mostre o resultado.

### Decisões para pedir ao Erick antes do primeiro lote de magias

- Quantas técnicas novas por Via e por círculo entram na trilha (desbloqueadas pelo nível) e quantas vão para
  pergaminho na loja. Hoje cada Via tem cerca de 10 a 24 técnicas; 292 a mais pesam no deck e na tela.
- Se as de "só cena" viram técnica de utilidade ou ficam de fora do motor.
- Invocações (10): viram Eco Invocado do Invocador com os números do motor, como diz o `motivo`?
- O plano da Etapa 1 dizia que item que lança magia sem técnica no jogo esperaria a Etapa 4. Confira nos arquivos
  `app/engine/itens_srd*.py` e no filtro (`magic-items`) quais ficaram assim, e pergunte se passam a apontar para a
  técnica nova no mesmo PR do lote ou num PR à parte.

## 5. Etapas 5 e 6

- **Etapa 5:** 17 talentos (8 entram, 9 adaptados) e 68 traços de espécie (44 entram, 24 adaptados), no formato de
  `RACE_EFFECTS`, `TRAITS` e dos marcos de `app/catalog.py`; as 24 linhagens viram variações das raças que já
  existem (o `motivo` diz qual). Traço que "dá uma magia" segue a decisão da Etapa 4, então faça depois dela.
- **Etapa 6:** 226 características de classe adaptadas, em lotes por classe, como marcos (`app/marcos_classe.py`,
  níveis 3, 5, 7, 9, 11, 14 e 20) ou habilidades. Nenhuma classe nova. Rode o balanceamento a cada lote.

## 6. Prompt para colar numa sessão nova

> Continue a implantação do SRD 5.2.1 no repositório ErickSiqueira97/rpg. Leia `CLAUDE.md`,
> `docs/referencias/prompt-implantar-srd52.md`, `docs/referencias/srd52-passagem.md` e a seção 5y de
> `docs/mapa-do-que-falta.md`. Veja quais PRs da seção 5y ainda estão abertos e não mescle nada sem o Erick dizer
> "pode subir". Depois, monte a tabela do próximo lote (do bestiário ou, se ele pedir, o primeiro lote de magias,
> com as decisões da seção 4 antes) e peça o ok antes de codar.
