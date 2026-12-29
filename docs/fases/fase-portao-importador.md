# Fase — Portão do importador de missões (cartão 148)

Ordem do Erick (24/12): obra nova só entra pelo importador, e missão importada só **publica** quando passa na
conferência completa do portão, no molde do Padrão Anti-IA (`docs/padrao-anti-ia.md`): **lei escrita + detector
automático + prova jogada**. Nenhum lote novo entra antes do portão existir. As 76 missões atuais passam pelo
mesmo portão.

Branch `conta3/148-portao-importador`, da main `72ab226f`. Entrega desta frente: **desenho + esqueleto do
detector**. O importador (`scripts/gerar_missao.py`, `scripts/gerador/entrada.py`) não muda nesta frente.

Fontes: rascunho da mesa (`importador-148-desenho.md`, 25/12, na pasta da orquestração), o decreto de missões
de 20/12 (modo raso extinto), o Padrão Anti-IA e as recusas que o importador já faz (`scripts/gerador/LEIA-ME.md`).

> **Insumo que faltou:** o critério de aceite do Duet da Saya (24/12, link no cartão 148 do Painel) não está em
> texto em nenhuma pasta que esta sessão alcança. A lei abaixo cobre a lista mínima da ordem do cartão. O que o
> critério da Saya trouxer a mais entra como emenda numerada na seção 7, antes de plugar o detector.

## Checkpoint

- [x] Passo 1 — documento da fase com a lei, o veredito, a varredura das 76 e a prova jogada (este arquivo).
- [x] Passo 2 — esqueleto `scripts/gerador/portao.py` com as 7 verificações como funções nomeadas (`00251a4c`).
- [x] Passo 3 — testes de unidade `tests/test_portao_missao.py` (11 verdes): missão boa publica, missão ruim volta
      nomeando o defeito de cada regra, e a ruim de propósito volta com P1–P7 de uma vez (`7ef32982`).
- [x] Passo 4 — leitura do esqueleto sobre as 4 missões de `data/missoes/` (seção 3.3; nada corrigido).
- [x] Passo 5 — ruff e catraca limpos; PR #685 em draft; `docs/mapa-do-que-falta.md` marcado.

---

## 1. A LEI do portão

Cada regra tem um código, a função do detector que a confere e o que **reprova**. Reprovação nomeia sempre
`regra · onde · motivo` (ex.: `P4 · objetivo · nomeia o chefe "Madre Esporácia"`). Não há reprovação "no gosto":
o que não está escrito aqui não reprova.

### P1 — Mecânica de verdade (`mecanica_de_verdade`)

O caminho raso **entrar → pista → chefe → matar → fim** é proibido. A missão precisa de miolo.

Reprova se:
- tem menos de 5 marcos;
- tem menos de 3 tipos de marco (exploração, enigma, social, combate, decisão, fuga);
- tem menos de 2 **marcos de miolo**: marco que não é a chegada (`local_alcancado`), a pista do segredo
  (`pista_identificada`), o chefe (`inimigo_superado`) nem o fim (`desfecho_decidido`);
- não tem escolha com pelo menos 2 opções de efeito **diferente** entre si (escolha de enfeite);
- não tem desfecho com pelo menos 2 saídas;
- o único combate da missão é o chefe (sem capangas nem ameaça).

Os números (5 marcos, 3 tipos, 2 de miolo) são a régua proposta; a leitura das 4 missões geradas (seção 3.3)
mostra onde ela corta, e o Erick calibra antes de plugar.

### P2 — Marcos alcançáveis, sem trava de gatilho de texto (`marcos_alcancaveis`)

Todo marco é marcado **pelo motor**, nunca porque o narrador escreveu a frase certa (lição do A2 e do M11, 19/12).

Reprova se:
- marco sem `credito`, ou com crédito fora da lista do motor (`scripts/gerador/entrada.py::CREDITOS`);
- `pista_identificada` sem ator com `marcoAoIdentificar` naquele marco;
- `local_alcancado` sem ponto no mapa com aquele marco (não há onde chegar);
- `escolha_resolvida` sem a escolha apontando para o marco;
- o marco do desfecho não está entre os marcos.

### P3 — Recompensas pagando e itemizadas (`recompensas_itemizadas`)

O jogador vê o que vai ganhar item por item, e o que se vê é o que cai.

Reprova se:
- sem item de recompensa, ou item sem efeito (item de enfeite);
- o item não está em `entrega.itens` (o motor não entrega o que não está lá);
- número de XP, Runas, ouro ou Diamante declarado na missão: XP e Runas saem da tabela do rank
  (`app/progressao.py`), e **Diamante nunca sai de missão** (Diamantes = cosmético, só dinheiro real);
- missão de mesa sem `recompensa_mesa`.

"Pagando" de verdade (o saldo sobe o anunciado) é teste de conclusão (`tests/test_conclusao_missoes.py`) e
prova jogada (seção 4); o detector confere a declaração.

### P4 — Anti-spoiler no cartão e nos objetivos (`sem_spoiler`)

O pré-jogo não entrega o jogo (Padrão Anti-IA §4).

Reprova se:
- o nome do chefe aparece no título, no lugar ou no objetivo do cartão;
- o nome do chefe aparece no rótulo ou no texto de mapa de um marco **anterior** ao marco do chefe (esse
  texto aparece como próximo objetivo antes da luta);
- um termo do segredo de um ator (`termos`) aparece no cartão ou em objetivo anterior ao marco que o identifica.

"Por descobrir." no Diário para objetivo não alcançado já é trava da tela (testes do M31) e não muda por missão.

### P5 — Imagem presente e mapa com névoa (`imagem_e_nevoa`)

Reprova se:
- sem banner declarado;
- sem mapa, mapa sem fundo, ou com menos de 2 pontos além da partida (a névoa não tem o que esconder);
- mapa casado `aproximado` sem `conferido_visualmente`.

No plugue, a regra também roda `app/nevoa.py::conferir(roteiro_id)`, que percorre a névoa como um herói e já é a
checklist do importador.

### P6 — Texto sem jargão de motor (`texto_sem_jargao`)

Vale para todo texto que o jogador lê da missão: título, lugar, objetivo, rótulos de marco, textos de mapa,
pergunta e opções da escolha, opções do desfecho, nome e descrição do item. Abertura, cenas, identidade e segredo
são do narrador e ficam fora.

Reprova se aparece:
- jargão de máquina: "motor", "servidor" (`app/prosa_limpa.py::JARGAO_DO_MOTOR`), "o protagonista";
- molde de LLM: "decida/decidir o destino", rótulo terminado em "descoberto/descoberta", plural de molde "(s)";
- estrangeirismo da lista do padrão: "dungeon", "feedback", "status", "bug", "login";
- id cru (palavra com `_`).

### P7 — Nomes próprios (`nomes_proprios`)

Nada copiado de pacote ou concorrente. Confere o título, o chefe, os capangas, os atores, o item e o selo de mesa.

Reprova se:
- o nome tem termo protegido de obra alheia (`app/termos.py::termos_proibidos`);
- o nome repete um nome do pacote de origem (lista passada pelo lote: título e nomes da carta original).

A qualidade do nome original (soar do mundo, no máximo 1 em 5 com vocabulário de mar) continua na aprovação
humana do lote, que é do Erick.

### P8 — Prova jogada (fora do detector; seção 4)

O detector aprova a missão para a prova, não para o público.

## 2. Como o veredito sai

`conferir(missao, mapa, nomes_do_pacote)` roda P1–P7 sobre os dados da missão (o formato de
`data/missoes/<id>.json` + `data/mapas/missao-<id>.json`) e devolve um `Veredito`:

- **publica** — nenhuma regra reprovou. A missão segue para a prova jogada (P8). Só depois dela vai ao ar.
- **volta** — lista de defeitos nomeados, `P<n> · onde · motivo`, todos de uma vez (sem parar no primeiro), para a
  adaptação corrigir o YAML numa passada só.

Não há meio-termo nem nota: ou zero defeitos, ou volta. Exceção ao portão é nomeada, registrada na seção 7, com
prazo, e quem concede é o Erick.

Onde o veredito vai morar quando plugar (frente seguinte): no `--dry-run` e no relatório do `gerar_missao.py`
(missão que volta não é escrita), no CI sobre as entradas do PR, e na varredura do acervo (seção 3).

## 3. As 76 missões atuais pelo mesmo portão

As 76 jogáveis não nasceram sob o portão: 4 pelo importador (`data/missoes/*.json`) e o resto à mão em código
(`app/missions.py`, `missoes_c6/c10`, `missoes_pacote`, `missoes_topo`, sagas, histórias de grupo). O portão é
**o mesmo** para todas; o que muda é só de onde vêm os dados.

### 3.1 Varredura (leitura, nada corrigido)

1. Um adaptador lê cada missão do catálogo vivo (`app.missions.CATALOG` + roteiro + mapa) e monta o mesmo dicionário
   que o importador grava. Missão em código e missão em JSON caem no mesmo `conferir`.
2. `scripts/varrer_portao.py` (frente seguinte) roda `conferir` nas 76 e grava **um relatório por rank (E → S)**
   em `docs/portao/varredura-<data>.md`: missão, veredito, defeitos nomeados.
3. Nada sai do ar por reprovação da varredura. Recolher missão viva é decisão do Erick caso a caso (ex.: pagando
   Diamante de verdade).

### 3.2 Fila de correções (uma vez por missão)

- Cada missão reprovada vira **um** item na fila do portão (cartão por rank no Painel), com todos os defeitos dela
  de uma vez, para ser corrigida numa passada só e não voltar.
- Ordem: P3 (economia) e P4 (spoiler) primeiro, em qualquer rank; depois P1/P2 (mecânica) por rank crescente,
  porque o jogador novo encontra as de rank baixo primeiro; por fim P6/P7 (texto), que a frente da Voz já corrige
  em lote.
- Correção de missão em código **migra para o importador** (vira entrada YAML) em vez de remendar o Python, que é
  a regra da casa para missão nova. Missão que não cabe no molde do importador é nomeada no relatório e decidida
  pelo Erick.
- Missão corrigida passa pelo `conferir` e pela prova jogada (P8) como uma nova, e ganha "aprovada no portão" no
  mapeamento.
- **Lote novo de obras só depois do portão plugado** no importador; a fila das 76 anda em paralelo e não segura
  o lote.

### 3.3 Primeira leitura (as 4 do importador)

`conferir` sobre `data/missoes/*.json` + o mapa de cada uma (29/12, main `72ab226f`). **As 4 voltam**; é o
retrato que a fila da seção 3.2 vai corrigir, não reprovação de quem as fez (a lei não existia).

| Missão | Defeitos |
|---|---|
| Caverna dos Cogumelos Cantores | P4 objetivo nomeia o chefe (Madre Esporácia) · P6 objetivo "decidir o destino" · P6 rótulo "A nota certa descoberta" |
| Labirinto dos Espelhos Quebrados | P1 1 marco de miolo (caminho raso) · P6 "decidir o destino" no objetivo e no mapa · P6 rótulo "…descoberta" |
| Longa Geada de Vau das Candeias | P1 o único combate é o chefe · P6 objetivo "decidir o destino" |
| Minas do Rei Sem Sombra | P4 título e objetivo trazem o termo do segredo "rei sem sombra" · P6 "decidir o destino" no objetivo e no mapa |

Leitura: o molde "decidir o destino" está escrito nas 4 entradas YAML (`scripts/gerador/entradas/`), copiado do
modelo de entrada; a correção é no YAML de cada uma e no modelo, para o próximo lote não herdar. O P4 da Minas pode ser falso positivo (o termo é o apelido público do chefe, não a identidade de
Brás): fica nomeado para a fila decidir, e se for, o termo sai da lista `termos` do ator, não da regra.

## 4. Onde a prova jogada entra (P8)

O portão automático não substitui a jogada. Ordem fixa: **detector publica → merge e deploy → prova jogada →
missão aberta ao jogador**.

- **Quem joga:** o trio de QA (Sol, Bambu e Quati), nas contas de teste, herói no nível e rank da missão que
  nunca a jogou. Veredito consolidado do trio; a mesa (Caju) registra no mapeamento.
- **Telas:** 360×640, 412×892 e desktop 1366×768. Prints em cada uma da carta (pré-jogo), de um turno do miolo e
  do painel de recompensas. Uma tela não compensa a outra.
- **Roteiro:** entrar pela porta normal (Guilda ou Missões → carta); ler o pré-jogo como jogador (P4 a olho);
  jogar pela mecânica declarada até o fim, passando pela escolha; ver os marcos creditando, o Diário com "Por
  descobrir." no que falta e o mapa revelando com a névoa; concluir.
- **Conta como aprovado** quando, nas três telas: a missão abre, joga e conclui sem travar e sem quebra de layout;
  todo marco credita jogando (nenhum preso esperando frase do narrador); o saldo depois da conclusão sobe o que o
  painel anunciou e os Diamantes ficam iguais; nenhum spoiler no pré-jogo; o mapa revela andando.
- **Reprovado** volta com o código da regra (`P1`…`P7`, ou `P8 · tela · o que travou`) para a fila da seção 3.2.
- **Amostragem:** lote novo passa inteiro pela prova nas duas primeiras levas do portão. Depois de duas levas sem
  reprovação de prova, o lote prova por amostra de 3 (maior rank, menor rank e uma do meio); qualquer reprovação
  na amostra devolve o lote inteiro à prova completa. Mudar a amostragem é decisão registrada do Erick.

## 5. Esqueleto do detector (esta frente)

- `scripts/gerador/portao.py`: as 7 funções acima, cada uma devolvendo a lista de defeitos da sua regra, e
  `conferir` juntando tudo no `Veredito`. Reaproveita o que o jogo já tem (`CREDITOS`, `JARGAO_DO_MOTOR`,
  `termos_proibidos`); nenhuma régua nova duplicada.
- `tests/test_portao_missao.py`: uma missão boa (publica) e uma ruim de propósito, que volta com o defeito de
  cada uma das 7 regras nomeado.
- **Não pluga** no importador, no CI nem na varredura: isso é a frente seguinte.

## 6. Frente seguinte (plugar)

1. Chamar `conferir` no `gerar_missao.py` (dry-run e geração; missão que volta não é escrita) e colar o veredito no
   relatório.
2. P5 chama `app/nevoa.py::conferir`; P7 recebe os nomes do pacote pela entrada do lote.
3. Adaptador do catálogo vivo e `scripts/varrer_portao.py` para as 76, com o relatório por rank.
4. Emendas do critério da Saya (seção 7) e calibragem dos números de P1 com o Erick.

## 7. Emendas e exceções

Nenhuma ainda. Emenda nova entra aqui numerada, com data e fonte.

Candidatas do rascunho da mesa, fora desta lei até decisão: duração anunciada × estrutura (E6), tamanho de beat
(T4), abertura que decide pelo herói (T6), peso e licença do asset (M3), banner repetido entre missões (M1).
