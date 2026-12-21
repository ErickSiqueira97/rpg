# Fase — Rotina praga: caça com rastros (molde praga, 30 instâncias)

Branch `caju/rotina-praga-rastros` (conta 2), base `fb3bfb7`. Frente da onda de retrofit das missões
(mandato do Erick, 20/12: o padrão raso está extinto). Um molde por PR; este é o da **praga**.

## Checkpoint

- [x] Passo 0 — leitura: `CLAUDE.local.md`, `padrao.md`, auditoria §4, `app/rotina.py`, `app/caca.py`,
      `app/bestiario.py` (espécies comuns da rotina), validador de `caca` do importador
      (`scripts/gerador/entrada.py::_caca`) e o encanamento de extras do achado (branch irmã, PR #333).
- [x] Passo 1 — este doc (diagnóstico + desenho), commit antes de codar.
- [x] Passo 2 — encanamento genérico de extras no `_montar` (mesmo formato do #333) + `caca` da praga — `52cdca9`.
      Conferido contra a base: das 170 rotinas só as 30 da praga mudam, e só em `objective`, `beats` e `caca`.
- [x] Passo 3 — testes novos `tests/test_rotina_praga_mecanica.py` (10 testes) — `7f0764e`. No caminho, a pista passou
      a declarar a espécie comum `rotina_praga_<lugar>` (ver Desvios).
- [x] Passo 4 — regressão, rodada na retomada (a sessão anterior caiu com os testes rodando):
      - `test_rotina_praga_mecanica.py` + `test_rotina.py` + `test_bestiario.py` + `test_bestiario2.py` +
        `test_srd52_bestiario_{base,lote1,lote2,lote3}.py`: **62 passed**;
      - vizinhança que usa `app.caca`/`do_roteiro`/`bestiario_avistadas`/`_montar` (`test_fase2_frente_a`,
        `test_fim_liberado`, `test_ganchos`, `test_grande_contencao`, `test_guilda_contratos`,
        `test_mapeamento_referencias`, `test_progressao`, `test_xp_teto_recompensa`, + a mecânica): **169 passed**;
      - `ruff check app`: limpo; `python scripts/catraca.py`: exit 0 (55 funções acima de 12, mypy 0), teto não mexido.
      Nenhuma correção foi necessária.
- [x] Passo 5 — este checkpoint final. Sem push e sem PR (a mesa sobe e abre).

## Diagnóstico

O molde praga é o padrão raso puro: `[origemAchada (narrativo), pragaVencida (inimigo), destinoDoNinho (final)]`,
e "seguir os rastros" é só texto do beat 2 ("um teste de busca ou de conhecimento acha o ninho"). Nenhum sistema
do motor é acionado. O motor já tem a camada de caça simplificada em `app/caca.py`, usada hoje só pela Missão 02
(importador): o roteiro declara `caca` (espécie do bestiário + pista ancorada em marco), o motor confere a
Percepção passiva do herói contra `LIMIAR[rank]`; abaixo do limiar a pista fica "oferecida" e investigar com
teste bem-sucedido a percebe. Perceber marca a espécie como **avistada** (`bestiario_avistadas`) e escreve
o evento no Diário.

## Desenho

### A espécie

A espécie declarada é a **espécie comum do lugar**, `rotina_praga_<lugar>` — a mesma ficha a que o inimigo final de
todos os ranks (`rotina_praga_<lugar>_<rank>`) resolve via `criatura_do_inimigo` (`_especies_da_rotina`). É esse id
que o bestiário grava como avistada e devolve como "conhecida". (O passo 1 previa `{inimigoId}`; ver Desvios.)

### As duas pistas (formato real de `app/caca.py`)

Cada instância declara **uma espécie com duas pistas** (dois itens de `caca`, mesma `especie`):

| ordem | pista | `onde` | `condicao` | papel |
|---|---|---|---|---|
| 1º | o ninho aberto | `pragaVencida` | `apos_marco:origemAchada` | segunda chance, depois do maior da praga |
| 2º | sinais da praga (pegadas/restos/estrago) | `origemAchada` | `qualquer` | a pista principal, antes do confronto |

**Achado na implementação (muda o desenho do passo 1):** o mapa da rotina (`rotina.mapa`) não dá nome próprio aos
pontos — todos têm o nome do lugar (`pontos_da_missao` devolve "Arredores de Véspera" para os 3 objetivos), e o
nome do lugar casa com a entrada. Então `_no_lugar` só vale pelo **marco cumprido**, nunca por "estar no ponto".
Consequências:

- os sinais valem a partir do turno seguinte ao crédito de `origemAchada` (o crédito do marco vem depois do
  gancho de caça no turno) e até o fim; o maior da praga é `pragaVencida`, então o registro vem **antes do
  confronto do ninho**, como pedido;
- um "rastro quente perto do ninho" ancorado em `pragaVencida` só valeria depois da luta — ia contradizer o texto.
  Em vez de forçar, a 2ª pista virou **o ninho aberto** (a ninhada, os ovos, os casulos), lida depois do maior da
  praga e ligada à decisão final ("levar os ovos para a Guilda estudar"). A condição `apos_marco:origemAchada`
  fica: quem pulou o rastro e foi direto ao chefe não ganha a pista do ninho de brinde.

Ordem na tupla: o motor registra **uma vez por espécie** (`especie in vistas` pula) e percorre as pistas em ordem;
os sinais seguem "no lugar" depois de `origemAchada`, então a do ninho vem primeiro para o texto dela valer no
ninho. Antes de `pragaVencida` ela não está no lugar e só os sinais contam. Nada forçado no motor — só a ordem.

Tipos de pista do importador (`PISTAS_CACA`), textos sem nomear o id da espécie (mesmas regras do validador).

| lugar | sinais (`origemAchada`) | ninho (`pragaVencida`) |
|---|---|---|
| Véspera (ratos-de-lanterna) | pegadas: pegadinhas em fila e fio de cera derretida | marca: ninhada enrolada em pavios, chama na cauda |
| Metrônomo (traças-de-engrenagem) | marca: correias roídas em renda, pó de latão | marca: casulos presos com latão mastigado, asas cor de cobre |
| Aquarela (coelhos-de-tinta) | pegadas: pares compridos de tinta fresca, hortas desbotadas | pegadas: toca forrada de tinta em camadas, pegadinhas de filhote |
| Cinzário (besouros-de-brasa) | marca: vigas furadas de borda chamuscada, casca morna | marca: ovos que brilham como brasa, cascas iguais às das vigas |
| Avesso (aranhas-de-avesso) | marca: teia costurada do avesso, casulos vazios | som: casulos batendo num tique miúdo, ninhada se mexendo |

Os textos ficam em `LUGARES[*]["porModelo"]["praga"]` (`_RASTROS_DA_PRAGA`) e usam `{praga}`/`{aPraga}`.

### Beats e objetivo

- Objetivo: "Seguir os rastros de {aPraga} … até o ninho, enfrentar o maior da praga e decidir o destino do ninho."
- Objetivo final: "Seguir os rastros que {aPraga} deixam {em} até o ninho, enfrentar o maior da praga e decidir
  o destino do ninho."
- Beat 2 vira o caminho: os sinais do lugar (`{sinaisDaPraga}`), quem percebe é o motor (Percepção passiva ou
  investigar com teste), a espécie vai ao bestiário e ao Diário antes do ninho.
- Beat 3: o ninho é onde o rastro termina. Beat 4: o ninho mostra a ninhada a quem não leu os sinais. Marcos, ids, inimigo, números, mapa e pendentes **não mudam**.

### Como o `_montar` monta o `caca`

Extensão mínima e aditiva, no **mesmo formato do PR #333 (achado)**, recriada aqui porque a base não a tem
(a mesa resolve a convergência no merge em comboio):

- `LUGARES[*]["porModelo"][mid]`: textos que só um molde usa; entram nos `campos` só do molde dono.
- 7º item opcional do molde (`extras`): campos do MissionScript com os mesmos `{campos}` + `{inimigoId}`.
- `_resolver` (format recursivo com cópia nova), `_extras` (molde sem extras → `{}`), `_degrau_de_cd` (do achado;
  só mexe em `atores`, inerte na praga) — copiados sem mudança do #333.
- Única diferença do #333: os valores de `porModelo` passam por um `.format(**campos)` antes de entrar nos campos,
  para os textos do lugar poderem usar `{praga}`/`{aPraga}`. Os textos do achado não têm chaves, então o achado
  monta igual com essa linha.
- A praga declara `extras = {"caca": ({"especie": "rotina_praga_{id}", "pista": {...ninho}},
  {"especie": "rotina_praga_{id}", "pista": {...sinais}})}`. Escolta, achado e recado montam **exatamente** como hoje (sem `caca`); a caçada SRD
  (`_montar_cacada`) não é tocada.

## Limite declarado (não resolvido aqui)

A camada completa de caça — rastros acumulados → toca no mapa → registrar/enfrentar/adestrar — é item de
lapidação do motor que ainda não existe. Este PR entrega a caça simplificada que o `app/caca.py` faz hoje:
perceber os sinais registra a espécie como avistada no bestiário e no Diário antes do confronto do ninho.
Perceber não paga XP/Runas, não trava a missão e não credita marco (regra do `app/caca.py`).

## Desvios

1. **Espécie comum em vez do id do rank.** O wrapper pedia a espécie = id do inimigo final (`rotina_praga_<lugar>_<rank>`).
   Com esse id a avistada era gravada pela espécie comum, mas a checagem de "já avistada" comparava com o id do rank,
   então a linha curta de quem já conhece a espécie nunca valia. A pista agora declara `rotina_praga_<lugar>`, a mesma
   ficha que o id do rank resolve no bestiário (`7f0764e`; coberto por `test_especie_ja_avistada_usa_a_linha_curta`).
2. **2ª pista = o ninho aberto, não "rastro quente".** O mapa da rotina não nomeia pontos, então a pista só vale por
   marco cumprido; um rastro quente em `pragaVencida` só valeria depois da luta. Virou a pista do ninho
   (`apos_marco:origemAchada`), posta primeiro na tupla para o texto dela valer no ninho (ver Desenho).
3. **Encanamento de extras recriado aqui.** A base não tem o do PR #333 (achado); foi recriado no mesmo formato, com
   uma diferença: os textos de `porModelo` passam por `.format(**campos)`. Convergência no merge em comboio fica com a mesa.
4. **Limite declarado da camada de caça** (ver seção acima): rastros → avistada é o que o motor sustenta hoje;
   toca no mapa, registrar, enfrentar como caça e adestrar não existem e não foram tentados.

## Checkpoint — reparo contra a main 3356093 (#335–#343)

- Base: head remoto `8a26c56` (linha canônica). A linha local antiga (`b669ee0`, backup em
  `caju/praga-linha-local-backup`) é subconjunto dela: doc e `tests/test_rotina_praga_mecanica.py` idênticos e o
  `app/rotina.py` remoto = o local + o achado do #333. Nada portado.
- Conflitos: `app/rotina.py` (os `_RASTROS_DA_PRAGA` ficam ao lado de `_GUARDIOES_DO_ACHADO`; `porModelo` de cada
  lugar com `praga` e `achado`, indentação corrigida; `_montar` mantém o `.format` dos textos do molde) e
  `tests/test_rotina_achado_mecanica.py` (o teste do molde sem extras pula todo molde COM extras, achado e praga).
- Verificação local: família `test_rotina*`, bestiário SRD (usa `app.caca`), contratos, guilda, npcs/farol/pista:
  687 passed. `ruff check app` limpo; `scripts/catraca.py` exit 0. Push e PR ficam com a mesa.

## Checkpoint — repreparo contra a main 54be14e (#346)

- Base: `9732499` (árvore idêntica ao head remoto `badca72d`). `git merge origin/main` sem conflitos: o #346 só
  tocou `app/marco_acao.py`, `app/story_progresso.py`, `app/desfecho.py`, `app/story.py`, `app/grupo_narracao.py`,
  doc e `tests/test_conclusao_escolha_final.py`, nenhum arquivo deste PR. Praga e achado intactos em `app/rotina.py`.
- Verificação local: focados (`test_rotina*`, `test_livro_dos_achados`) 380 passed; vizinhança (conclusão/escolha
  final, contratos, guilda) 214 passed. Ruff limpo nos arquivos tocados; `scripts/catraca.py` exit 0. Push fica com a mesa.
