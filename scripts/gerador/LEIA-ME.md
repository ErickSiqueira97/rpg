# Importador de missões: como rodar um lote

O importador transforma **uma missão já adaptada** (um YAML revisado) em todas as superfícies do jogo, e confere
tudo antes de devolver. A adaptação criativa (marcos, escolha, textos) continua sendo humana e aprovada pelo
Erick por lote ou arquétipo. O script cuida da parte mecânica.

## Por missão

1. Copie `entradas/labirinto-dos-espelhos-quebrados.yaml` para `entradas/<id>.yaml` e escreva a adaptação.
   Os comentários do arquivo explicam cada campo. A carta é só esqueleto: nada de texto corrido da carta,
   nem de XP, ouro ou números de mesa.
2. Confira as imagens com os próprios olhos, nunca pelo nome do arquivo:
   - a arte limpa da carta serve (sem o selo, rosto e sujeito dentro do quadro)?
   - o mapa casado mostra o lugar? Um casamento `aproximado` só passa com `conferido_visualmente: true`, e só
     marque isso depois de olhar a imagem nos 4 critérios do estudo do mapa: tipo de local, elemento
     central, paleta e nenhuma contradição.
3. Simule, sem escrever nada:

       python scripts/gerar_missao.py scripts/gerador/entradas/<id>.yaml --pacote <pasta do pacote> --dry-run

4. Gere de verdade. A validação embutida roda sozinha (autoconferência mais os testes amarrados, cerca de 10 s):

       python scripts/gerar_missao.py scripts/gerador/entradas/<id>.yaml --pacote <pasta do pacote> --relatorio /tmp/<id>.md

5. Cole o relatório no corpo do PR do lote.

A pasta do pacote nunca entra no repositório. Passe-a com `--pacote` ou com a variável `RPG_PACOTE`. Os caminhos
de `assets.*` na entrada são relativos a ela.

## Consumível na recompensa

Além do `recompensa.item` (equipamento novo, com efeitos do motor), a entrada pode dar um consumível que **já
existe** no catálogo do jogo:

    recompensa:
      xp_runas: tabela_do_rank
      consumivel: {catalogo: pocao_cura, quantidade: 2}

- `catalogo` é o id em `app/items.py` (`ITEMS`) e precisa ter `categoria: consumivel`. Id que não existe, ou que é
  arma, escudo, acessório ou pergaminho, reprova a entrada.
- `quantidade` vai de 1 a 3 (1 se omitida). Nome, efeito e raridade vêm do catálogo, e nenhum outro campo entra.
- O consumível vai para `entrega.itens` pelo nome do catálogo, repetido pela quantidade, depois do item de
  recompensa. Cai na mochila na conclusão, uma vez por herói, e não vira equipamento.
- Consumível novo (fora do catálogo) ainda não é gerável.

## Banner pintado (WebP de verdade)

Por padrão o banner sai na proporção da carta (2,28:1), em invólucro SVG. Para uma arte pintada no padrão de
`docs/arte/banners.md` (faixa 3:1, 1536×512 e 768×256 em WebP), declare na entrada:

    assets:
      banner_status: gerada
      arte_origem: "artes/<arte>.png"
      banner_formato: webp
      banner_faixa_topo: 16   # linha da arte onde começa a faixa 3:1 (largura toda)

O importador escreve `static/art/banners/<id>.webp` e `<id>-768.webp` (binários, a 768 até 40.960 B), o JSON
passa a `"banner": "<id>.webp"` e o `banner.js` pede a versão leve no cartão. Olhe as duas imagens antes do PR:
cabeça ou sujeito cortado = mude a faixa. Trocar o formato de uma missão já gerada pede `--force`; a linha antiga
da licença sai sozinha, e os arquivos `.svg` antigos se apagam à mão depois de conferir que nada os cita.

## O que o script faz e recusa

- Ele escreve `data/missoes/<id>.json` (roteiro, escolha, item, entrega, banner e campos do molde unificado),
  `data/mapas/missao-<id>.json`, o fundo do mapa e os dois banners em invólucro SVG, e as entradas em
  `data/bestiario.json`, `data/ganchos.json`, `docs/referencias/mapeamento.json` (contagens calculadas),
  `LICENSES-ASSETS.md` e `static/arte-ia.js`. Nenhum arquivo Python muda por missão.
- Rodar de novo com a mesma entrada não muda nenhum byte.
- A idempotência é pela entrada e pela imagem de origem: sem `--force`, um banner ou mapa já preparado da mesma
  origem é reaproveitado do disco. Depois de mudar o próprio gerador (um teto de peso, por exemplo), rode com
  `--force` para preparar as imagens de novo.
- Um id já gerado com outro conteúdo **falha** e pede `--force`. Use `--force` só para regravar uma missão que o
  próprio importador gerou. Um id de conteúdo feito à mão nunca é sobrescrito, nem com `--force`.
- A névoa de exploração já sai pronta, sem passo manual: o mapa leva `"nevoa": {"raio": N}`, o tamanho da clareira de
  cada ponto, calculado da distância entre eles. No jogo, o ponto não explorado aparece como "Terra incógnita N" e
  revela quando o herói chega, ou quando vira o próximo objetivo (`app/nevoa.py`).
- Ele também recusa:
  - besta fora da faixa do nível;
  - vulnerabilidade a dano de arma;
  - missão sem escolha consequente;
  - escolha sem `encontro` (a lista de quem ela põe em cena, que entra nos NPCs conhecidos; `[]` quando não há ninguém);
  - marco sem crédito pelo motor;
  - `tipo: campanha`;
  - mesa acima de 8;
  - falta de `selo_origem`;
  - número de recompensa na entrada;
  - consumível que não é consumível do catálogo (`app/items.py`), ou quantidade fora de 1 a 3;
  - banner com o selo da carta (a proporção denuncia);
  - mapa aproximado sem conferência visual;
  - marco com o mesmo lugar da partida ou da região inteira (a névoa não teria o que revelar);
  - forma de gancho repetindo a do vizinho no rank.
- `--sem-testes` existe só para desenvolvimento. O relatório diz quando a validação não rodou.

## Checklist do padrão completo

A validação embutida só aprova a missão com tudo isto de pé. Cada item tem o seu teste amarrado:

- roteiro, escolha, item, entrega, besta, gancho e mapeamento no jogo (`tests/test_missoes_geradas.py`);
- banner e mapa dentro dos pesos e fora da primeira tela (`tests/test_arte_ia.py`, `tests/test_peso_do_front.py`);
- **névoa funcionando**: no começo só a partida e o próximo objetivo estão à vista, cada chegada revela o ponto e ele
  continua revelado depois que o herói sai (`app/nevoa.py::conferir`, na autoconferência e em
  `tests/test_missoes_geradas.py`). Missão importada sem isso é reprovada.

Missão antiga, sem o campo `nevoa` no mapa, não é reprovada: o jogo calcula a clareira com a mesma conta.

## Cronômetro do lote

Registre por missão, no formato do teste de tempo do #289:
- adaptação (escrever o YAML);
- geração (o tempo que o relatório mostra);
- CI;
- merge e deploy.

Separe trabalho efetivo de espera.

## Regressões do QA (409)

A validação da entrada executa `portao.regressoes_da_entrada` antes de planejar arquivos.
P1 lê o texto das opções de cada marco com o reconhecedor do jogo (406).
P6 procura vazamentos de instruções e formatação (399, 408 e 428), inclusive na abertura e nas cenas.
Direções podem mencionar NPC e protagonista. Sugestões editoriais sobre moldes ficam no relatório completo.

Para incorporar outra correção, reproduza o defeito em uma cópia da entrada no
`tests/test_gerar_missao.py`, reutilize a regra do motor ou de `portao.py` e confira o campo apontado.
Rode `python -m pytest tests/test_gerar_missao.py tests/test_portao_missao.py`.
O importador reaplica as regras cadastradas a cada lote. Ele não deduz regras de commits ou relatos.
