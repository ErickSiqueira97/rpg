# Hub de Técnicas (Heróis › Técnicas)

Plano e registro do hub de Técnicas em cartas, mobile primeiro. Referência visual: `hub-tecnicas-v1.zip`
(mockups 390×844 e 1440×900). Nada aqui muda regra de jogo, banco ou preço: só o que a tela mostra.

## Como era

- `static/index.html` (`#hub-painel-tecnicas`): um parágrafo de ajuda, `#tecnicas-fontes`, o resumo do
  deck, `#tecnicas-lista` e o botão "Salvar deck".
- `static/app.js` (`renderizarTecnicas`, `renderizarFontes`, `renderizarKitEInstrutores`): uma lista de
  texto corrido com Fontes de Poder, Habilidades, trilha do arquétipo, instrutores e técnicas no mesmo
  fluxo. O deck era uma caixa de seleção por técnica e só valia depois de "Salvar deck".
- API: `GET /api/personagens/{id}/tecnicas` devolve `estado_tecnicas(sheet, attributes)`
  (`app/techniques.py`). Ações: `POST …/tecnicas/estudar` (só pergaminho de herança e livro de atributo), `…/tecnicas/aprender`, `…/deck`
  (lista inteira do deck), `…/tecnicas/voto`, `…/instrutor` (gasta Runas pela regra atual) e
  `…/kit-poderes`. Todas devolvem o estado novo em `tecnicas`.

## O que muda na API (só acréscimos)

Cada linha de `tecnicas` ganha campos novos; os antigos (`estado`, `efeito`, `custo`, `requisito`…)
continuam iguais, então o cliente antigo não quebra.

| Campo | De onde vem |
| --- | --- |
| `raridade`, `raridadeNome` | Peso da técnica: truque = comum; círculo 1 da Via = incomum; círculo 1 de pergaminho = raro; círculo 2 = épico; círculo 3+ = lendário. |
| `naipe`, `tipo` | Do modo: ataque e área = Espadas (Ataque); reação = Paus (Defesa); condição e utilidade = Ouros (Magia); cura e PV temporários = Copas (Suporte). |
| `tempo` | "Reação" no modo reação; "Ação" nos outros (o motor resolve assim). |
| `custoPe` | Número do `PE_COST` (0 no truque); o texto `custo` continua. |
| `alcance` | `null`. O catálogo não tem alcance e o motor não limita técnica por zona. Decisão de 02/12: esconder até existir no catálogo; a tela só mostra o ícone quando o campo vier preenchido. |
| `arte` | `{url, todo, provisorio}` lido de `static/img/tecnicas/manifesto.json`: ícone gravado, pergaminho do site ou ícone provisório do naipe. |
| `situacao` | Estado calculado: `feito` (aprendida ou no deck), `pronto` (descoberta e pode aprender agora), `bloqueado` (com `nivelLiberado`, o nível em que o círculo abre) ou `sem_pergaminho`. |
| `descricao` | Texto do catálogo quando existe (as magias); vazio nas técnicas da `_TABELA`, cujo detalhe é o quadro de regra. |
| `regra` | Números do motor para o quadro "Regra · SRD 5.2": tipo de rolagem (ataque contra a CA ou salvaguarda com CD), atributo e modificador, proficiência, dados, fixo, média e alvos. Mesmas contas de `_technique` em `app/engine/resolve.py` (bônus com teto, CD com teto, `(círculo + 2)d6`, `2d4 + 4 + 5 × (círculo − 1)`). |

Chaves novas no topo da resposta:

- `semPergaminho`: pergaminhos da Via (ou de qualquer Via) ainda não descobertos, no mesmo formato das
  linhas, com `estado: "sem_pergaminho"`. Fica fora de `tecnicas` para não mudar a lista antiga.
- `trilha`: a constelação da Via (`via`, `viaNome`, `arte`, `nivel`, `circuloMax` e `nos`). Cada nó é
  uma técnica da Via, por círculo, com a `situacao` dela; os círculos acima do catálogo entram como
  marcos "Círculo N · nível X" (até dois), para mostrar o que vem pela frente.
- `nivel`, `circuloMax`: para o cabeçalho (Deck 2/4 · Círculo 2).
- `instrutores[].retrato`: retrato provisório (busto de raça já existente) até os retratos próprios.

Nenhuma rota nova. O deck continua sendo salvo por `POST …/deck` com a lista inteira; a tela chama a
rota a cada toque (salva sozinho) e volta ao estado anterior se a rede falhar.

## Tela

- **Cabeçalho do hub:** Deck 2/4 · Círculo 2 · nível 4 e "salvo sozinho".
- **Abas internas (celular):** Técnicas N · Trilha · Mestres N. No desktop as três aparecem juntas em
  três colunas (mão e mestres · trilha e grade · detalhe) e a lista de heróis vira uma fileira no topo.
- **Mão:** cartas do deck em destaque e vagas tracejadas ("Vaga livre"). Tocar uma vaga leva às
  técnicas aprendidas; arrastar uma carta da grade para a mão também põe no deck (desktop).
- **Grade:** filtros Todas/Ataque/Defesa/Magia/Suporte com contagem e busca por nome, efeito ou dado.
- **Carta:** medalha do inventário (`P.medalha`, aro, losangos e naipe), selo de cera do custo (carmim =
  PE, ouro = grátis), ação/reação em ícone, resumo com o número em negrito e o selo de estado.
- **Detalhe:** folha inferior no celular (foco preso, Esc e arrastar para baixo fecham), painel fixo à
  direita no desktop. Descrição, quadro de regra com os dados desenhados e a média, requisitos com ✓,
  tipo de dano, fonte, voto (se houver) e os botões Aprender e Pôr no deck / Tirar do deck.
- **Mestres:** retrato, fala, local, aulas com "Treinar · preço" (chama `…/instrutor`, regra igual).
  Fontes de Poder, Habilidades e a trilha do arquétipo saem da lista de técnicas e vão para esta aba,
  em "Seus poderes", sem perder texto.
- **Estados:** deck vazio, nenhuma técnica, falha de rede ao equipar (mensagem e reversão), herói sem
  Via (só técnicas e uma explicação curta de como ganhar uma Via), ficha que não usa técnicas.
- **Rodapé:** "Regras: SRD 5.2 · CC BY 4.0 · créditos" fixo logo acima da barra de navegação no celular.

## Arte

`static/img/tecnicas/manifesto.json` lista as 53 técnicas (38 da `_TABELA` e 15 magias):

- 3 ícones gravados do mockup (Centelha, Raio de Gelo, Vida Falsa), em WebP 64/128/256.
- Técnicas de pergaminho: o pergaminho que o site já tem (`static/img/itens/pergaminhos/`).
- As demais: ícone SVG do inventário por naipe (espada, escudo, runa, poção) e `todo: true`.

Se a imagem não carregar, a medalha fica com o aro de raridade, os losangos e o naipe, sem ícone quebrado.
Na folha do celular a imagem carrega na hora (sem observador), para não repetir o bug do detalhe da loja.

## O que falta (fora deste trabalho)

- Ícones gravados para as técnicas marcadas `todo` no manifesto.
- `alcance` oficial no catálogo (e no motor, se for regra).
- Animação ao equipar carta.
- Retratos próprios dos instrutores.

## Redesenho de 19/12

No computador o detalhe virou uma coluna sem caixa (filete à esquerda), a busca ganhou a linha dela e os filtros quebram
linha. No celular a aba deixou de ser uma tela própria: fica o topo do herói com as abas Mochila e Técnicas, e o
cabeçalho das Técnicas (o "‹ nome do herói") sai. Ver "Redesenho de Heróis e Técnicas" em `docs/ux/sistema-de-design.md`.
