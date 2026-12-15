# Prompt de implantação: o SRD 5.2.1 no jogo, em etapas

> Cole este texto numa sessão nova do Claude Code, na pasta do repositório. É um plano para implementar em etapas.
> Nada aqui foi implementado ainda. Escrito em 15/12/2026, a pedido do Erick, a partir do filtro do SRD 5.2.1.

---

## Contexto

Projeto **RPG Multiverso**: RPG de texto em português (FastAPI, SQLite, JS puro), comercial (Diamantes e Pro pagos),
com narrador por IA, ranks de E a S, nível máximo 20 e técnicas até o círculo 5. Responda sempre em pt-BR. Commits em
pt-BR, num branch próprio por etapa, **nunca mesclar no `main` sem o Erick dizer "pode subir"**. Testes:
`.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp=<pasta temporária>` (no Linux,
`.venv/bin/python`). Preview local: configuração `rpg-pix` em `.claude/launch.json` (porta 8001, narrador falso).

Leia antes de tudo, nesta ordem:

1. `CLAUDE.md` e `docs/mapa-do-que-falta.md` (seção 5y é a deste plano; marque `[x]` e cite o PR a cada entrega).
2. `data/srd52/ATRIBUICAO.md`: a licença (CC BY 4.0), o texto de atribuição e as regras de uso do catálogo.
3. `data/srd52/filtro.json`: o filtro do catálogo inteiro (2029 registros). Cada registro tem `index`, `nome`
   (tradução comunitária, provisório), `nome_en`, `status` e `motivo`, e conforme o tipo `nivel`, `nd`, `tipo`,
   `raridade` ou `classe`. O texto completo de cada um sai de `app/srd.py`: `buscar(tipo, index)`.
4. `docs/srd52-comparacao.md`: o que o jogo já tem e onde muda em relação ao SRD.
5. `docs/regras.md`, `docs/poderes.md`, `docs/tecnicas.md`, `docs/equipamentos.md` e `docs/balanceamento-motor.md`.

### Os três status do filtro

| Status | Total | O que fazer |
| --- | --- | --- |
| `entra` | 919 | Entra como está, nas regras e fórmulas do jogo. Muitos já existem no jogo com outro nome: o `motivo` diz qual. Esses não se recriam. |
| `adaptado` | 695 | Entra com a mudança que o `motivo` descreve. |
| `fora` | 415 | **Não entra.** Fica guardado em `docs/srd52-fica-de-fora.md` para rever no futuro. Só volta se o Erick pedir. |

Contagem por tipo (entra / adaptado / fora): magias 179 / 113 / 47; itens mágicos 160 / 94 / 23; monstros
262 / 67 / 12; equipamento 125 / 54 / 3; venenos 13 / 1 / 0; propriedades de arma 7 / 3 / 0; maestrias 8 / 0 / 0;
talentos 8 / 9 / 0; traços de espécie 44 / 24 / 0; espécies 0 / 9 / 0; linhagens 0 / 24 / 0; antecedentes
0 / 4 / 0; classes 0 / 12 / 0; subclasses 0 / 12 / 0; características de classe 0 / 226 / 6; tabelas de nível
0 / 0 / 287; proficiências 37 / 37 / 0; condições 15 / 0 / 0; tipos de dano 13 / 0 / 0; perícias 18 / 0 / 0;
atributos 0 / 6 / 0; tendências, idiomas e escolas de magia ficam todas de fora.

## Regras que não se quebram

1. **O que se pede e o que não se pede.** Regra do Erick: "toda regra que vai ser ajustada tem que ser pedida, a não
   ser que seja alguma coisa referente a itens". Então:
   - **Itens** (itens mágicos, equipamento, venenos): o plano da etapa lista tudo, e a adaptação de cada item pode
     seguir o `motivo` sem pedir item por item. O plano da etapa ainda é aprovado antes de codar.
   - **Todo o resto** (magias, monstros com poder novo, talentos, traços, espécies, classes, subclasses,
     características e regras): cada mudança é pedida. Mostre ao Erick, em lotes pequenos, uma tabela com o nome no
     SRD, o nome proposto no jogo, como fica a regra e o que muda. Ele aprova o lote inteiro ou item por item. Só
     então codar.
2. **Nada da lista `fora` entra**, nem "só um pouco". Se uma etapa precisar de um item de fora, pergunte ao Erick.
   Se ele aprovar, mude o `status` para `adaptado` e o `motivo` no `filtro.json`, e tire o item de
   `docs/srd52-fica-de-fora.md`, no mesmo PR.
3. **Não duplicar.** Registro cujo `motivo` diz que o jogo já tem igual ou parecido (Folhear o Amanhã no lugar do
   Augúrio, Muralha de Gelo, as 15 condições, os 13 tipos de dano, as 8 maestrias) não vira conteúdo novo. No
   máximo, ganha a marca de origem (regra 6).
4. **Nomes originais.** O SRD permite usar os nomes, mas o jogo tem a regra dos nomes originais (`docs/referencias/
   prompt-poderes-habilidades-itens.md`, "Revisão de nomes"): nome que vem da origem do poder ou do mundo, curto, no
   máximo 1 em 5 com vocabulário de mar ou litoral, id neutro descrevendo a função, nada da lista de termos
   protegidos (`app/termos.py`; a tradução comunitária chama *Sanctuary* de "Santuário", que é proibido). Nunca usar
   "Dungeons & Dragons", "D&D", logotipos, cenários ou personagens da Wizards.
5. **O motor decide, o narrador conta.** Toda regra nova é resolvida no motor e chega ao narrador como fato travado.
   O teto é o círculo 5 e o nível 20. Os efeitos usam o registro que já existe (`app/engine/effects.py`,
   `app/engine/condicoes.py`, `EFEITO_MAX`), sem `if` espalhado. Raridade não multiplica poder. Diamantes continuam
   só para visuais.
6. **O catálogo continua só referência.** O motor não lê `data/srd52/` (o teste `test_motor_nao_le_o_catalogo`
   continua valendo). O conteúdo é escrito nos arquivos do próprio jogo, com um campo opcional `origem_srd` (o
   `index` do registro) para rastrear e para a atribuição.
7. **Atribuição antes do jogador ver.** Nada tirado do SRD chega ao jogador sem o texto de atribuição de
   `data/srd52/ATRIBUICAO.md` num lugar que ele possa ver. Ver a Etapa 0.
8. **Balanceamento.** As 15 classes e as 18 raças continuam entre 35% e 65% nos 6 ranks
   (`scripts/balanceamento.py` falha no CI fora da faixa), a régua do motor roda, a catraca de complexidade (12) não
   sobe e as fichas antigas continuam funcionando sem migração manual (campo novo sempre opcional, com padrão).
9. **Números do SRD são ponto de partida.** As fórmulas do jogo mandam (técnicas por círculo em
   `app/techniques.py`, dano e cura, PE por círculo em `app/catalog.py`). O desafio (ND) de um monstro ajuda a
   escolher o rank, mas a ficha final sai da régua do motor e do bestiário.

## As etapas (uma por PR, com plano aprovado antes de codar)

### Etapa 0: atribuição e rastreio
- Proponha ao Erick onde a atribuição aparece para o jogador (tela de créditos, rodapé da Loja ou do Perfil) e
  espere a escolha dele. A tela de créditos ainda não foi pedida: não faça sem ele escolher.
- O campo opcional `origem_srd` nos registros do jogo (itens, técnicas, bestiário, talentos).
- Um teste que confere: todo `origem_srd` existe no `filtro.json` com status `entra` ou `adaptado`, nunca `fora`; e
  que a atribuição aparece no lugar escolhido sempre que existir conteúdo com `origem_srd`.

### Etapa 1: itens mágicos (160 entram, 94 adaptados)
- Em `app/items.py` e nas tabelas de raridade, loja em Runas e tesouro que já existem (`docs/equipamentos.md`,
  `docs/inventario.md`, `docs/economia.md`).
- Tetos do jogo: CA +2, salvaguarda +2, perícia +5, bônus de ataque +3, mochila +10; raridades até Mítico.
- Itens que lançam magia: só os que apontam para uma técnica que já existe ou que entrou na Etapa 4; os outros
  esperam a Etapa 4.
- Pode ser dividida em partes por raridade (Comum e Incomum, Raro, Muito raro, Lendário e Artefato).

### Etapa 2: equipamento, venenos e propriedades de arma (125 + 54, 13 + 1, 7 + 3)
- Armas e armaduras do SRD já existem com maestria (`app/engine/maestria.py`): conferir e não duplicar.
- O que falta (ferramentas, kits, munição, venenos) entra na loja em Runas e no inventário.

### Etapa 3: bestiário (262 entram, 67 adaptados)
- Em `data/bestiario.json` e `app/bestiario.py`, no mundo e no rank certos. Proponha onde cada grupo aparece
  (contratos de rotina, contratos da Guilda, encontros), sem mexer em história que já existe.
- Os 29 corruptores (demônios e diabos do SRD) entram como tipo corruptor. Quem tem ação lendária vira chefe pelas
  regras de `app/engine/chefe.py` (sem ação lendária; convencer só no 20 natural). Quem lança magia usa técnicas
  que já existem ou as da Etapa 4.
- É regra nova quando o monstro traz um poder que o motor não tem: aí vale a regra 1 e se pede.

### Etapa 4: magias como técnicas (179 entram, 113 adaptadas), lote por lote, com o ok do Erick
- Viram técnicas das Vias que já existem (`app/techniques.py`), no círculo que o `motivo` aponta, nunca acima do 5.
- Mostre um lote por vez (por círculo ou por Via), com a tabela da regra 1, e espere o ok.
- Não recriar o que o jogo já tem (o `motivo` diz qual técnica faz o mesmo papel).

### Etapa 5: talentos, traços e linhagens (com o ok do Erick)
- Talentos (8 entram, 9 adaptados) e traços de espécie (44 entram, 24 adaptados), no formato de `RACE_EFFECTS`,
  `TRAITS` e dos marcos de `app/catalog.py`. Traço que "dá uma magia" segue a decisão da magia na Etapa 4.
- As 24 linhagens viram variações das raças que o jogo já tem (as cores de dragão no Sangue de Dragão, os ancestrais
  gigantes no Meio-Gigante, as heranças de corruptor no Marcado Abissal, e assim por diante, como diz o `motivo`).
  Nenhuma raça nova sem pedido.
- As 9 espécies e os 4 antecedentes do SRD já entraram adaptados (Anão é o Rochoso, Elfo é o Longevo etc.): só
  consulta.

### Etapa 6: características de classe (226 adaptadas, com o ok do Erick)
- Nenhuma classe nova. As 12 classes e as 12 subclasses do SRD já entraram adaptadas nos 15 arquétipos do jogo
  (Bárbaro é o Furioso, Bardo é o Ídolo etc.): só consulta.
- Cada característica é referência para os traços de uma classe do jogo; o efeito entra com os números do motor,
  como marco (`app/marcos_classe.py`, níveis 3, 5, 7, 9, 11, 14 e 20) ou habilidade. Só as que o Erick aprovar,
  em lotes por classe. As 6 que ficam de fora (desejo, milagre livre, montaria, idioma secreto) não entram.
- Depois de cada lote, rode o balanceamento (regra 8) e mostre o resultado antes de pedir "pode subir".

### Só consulta, nada a implantar
Condições, tipos de dano, perícias, maestrias, categorias de equipamento, salvaguardas e treino em armas e
armaduras já batem com o jogo. Os 6 atributos do SRD já entraram renomeados (Destreza é Agilidade, Constituição é
Vigor e assim por diante). As 35 ferramentas e instrumentos viram, quando aparecerem numa história, vantagem num
teste ligado ao ofício, sem regra de ofício nova. Tabelas de nível, tendências, idiomas e escolas de magia ficam de
fora.

## Ao fim de cada etapa

- Marque o item na seção 5y do `docs/mapa-do-que-falta.md` com o número do PR.
- Atualize `docs/srd52-comparacao.md` com o que entrou.
- Diga ao Erick o que entrou, o que ficou para a próxima etapa e o que você não conseguiu conferir.
