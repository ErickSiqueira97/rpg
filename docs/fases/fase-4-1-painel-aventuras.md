# Fase 4.1 — Painel Aventuras (leitura)

Documento da subfase (protocolo de continuidade do Plano Master, regras 2, 2a e 7). Quem continuar lê este
arquivo e o último comentário "ONDE PAREI" do PR, confere o branch `fase-4-1-painel-aventuras` e segue do
próximo passo. Não abrir PR paralelo.

## Objetivo

Aventuras vira o painel único de todo o conteúdo do jogo, a primeira subfase da Unificação (Missão × Trilha).
Ela tem três vistas sobre os dados que já existem, **sem mudar o motor**:

- **Para jogar:** o catálogo único. Três portas-filtro, Missões, Guilda e Sagas, mais "Tudo".
- **Em andamento:** tudo o que dá para continuar.
- **Histórico:** o que já foi concluído.

O caminho Heróis › Missão some, e a aba Saga também: os dois conteúdos passam a morar em Aventuras.

Prioridade do Erick (19/12, 11:16): "centralizar tudo em Aventuras — todas as missões, campanhas e sagas do jogo".

## Entradas lidas

1. A Fase 4 do Plano Master, com a priorização de 19/12 (ordem 0 → 1 → 4 → 2 …).
2. O estudo funcional da unificação: §1.5 (as três vistas), §4.2 (o painel por tamanho de tela), §8.3 (as
   portas-filtro) e §8.2 (campanha vira selo dentro de Sagas).
3. O prompt de continuação de 19/12. A tela de Heróis quebrada no desktop não é consertada: ela é absorvida.
   Vale a regra 10 (nada de caixa dentro de caixa).

## Decisões de abertura

O Erick não se manifestou ao colar o prompt, então valem as recomendações do estudo:

- (a) escolha em mesa por votação, com desempate do anfitrião;
- (b) o exclusivo de mesa é cosmético, título ou selo;
- (c) a missão piloto da 4.2 é A Cripta de Khorval.

Nenhuma das três afeta a 4.1. Elas ficam registradas aqui para a 4.2.

## O que muda na tela (desenho)

- **A aba Aventuras** abre com uma linha de três vistas: "Para jogar", "Em andamento" e "Histórico". Usa o
  segmentado que o jogo já tem, sem caixa em volta.
- **Para jogar:**
  - A linha "Jogando com <herói> · Trocar".
  - As três portas: cartões largos com o banner, a contagem e o selo "há algo em andamento". Empilham no
    celular e formam uma linha de três no desktop.
  - Abaixo, o catálogo filtrado pela porta ativa, com o chip "Vendo: Guilda ×" e a opção Tudo a um toque.
  - Missões: as missões avulsas sem selo da Guilda.
  - Guilda: os contratos da Guilda, os de rotina e a Prova.
  - Sagas: as sagas do herói, com as campanhas em grupo listadas com o selo "Campanha". Abri-las ainda leva à
    mesa de grupo de hoje; a fusão em trilha é da 4.3.
  - A preparação da missão (objetivo, prévia do mapa, dificuldade, "Preparar e iniciar") muda de lugar: sai
    do herói e fica embaixo do catálogo, sempre seguindo o cartão à vista.
- **Em andamento:** o carrossel de aventuras de hoje, só com o que não foi concluído (missões e atos de saga em
  andamento ou abandonados), mais a campanha em grupo rolando.
- **Histórico:** as aventuras concluídas, com o selo do modo e o herói, mais as "missões vazias".
- **Heróis:** perde a aba "Missão". O hub fica com Mochila e Técnicas, e a faixa da Guilda continua.
- **A aba Saga** some do lobby. Todo atalho que levava a ela, ou à aba Missão do herói, passa a abrir Aventuras
  na porta certa.

## Mapa de arquivos

- `static/index.html`: a estrutura nova de `#tela-aventuras`. `#cidade-preparacao` e `#saga-campanha` mudam
  para dentro dela, e saem `#tela-tab-saga`, `#tela-saga`, `#hub-tab-missao` e `#hub-painel-missao`.
- `static/app.js`:
  - portas e vistas (estado, contagens, filtro do catálogo por porta);
  - `irParaTela("saga")` e os atalhos para a aba Missão redirecionados;
  - `renderizarAventuras` dividido em Em andamento e Histórico.
- `static/gravura.css` / `static/ux.css`: as portas, as vistas e a linha do herói, sem caixa dentro de caixa.
- Testes Python e scripts de tela que usavam a aba Saga ou a aba Missão (`checar-ci.mjs` e os testes
  `test_*` que fixam esses ids): reescritos para o caminho novo, sem enfraquecer o que conferem.
- Teste de tela novo, `scripts/ux/checar-aventuras.mjs`, no CI:
  - as três vistas;
  - as portas filtrando;
  - "Preparar e iniciar" a partir de Aventuras;
  - nenhuma caixa dentro de caixa no painel;
  - prints em 360×640, 412×892 e 1366×768.
- `docs/mapa-do-que-falta.md`.

## Passos

1. [x] Ler as entradas; abrir este PR em rascunho com este documento.
2. [x] Estrutura HTML nova e mudança de lugar da preparação e das sagas; saem as abas antigas.
3. [x] Portas-filtro e vistas no `app.js`; atalhos redirecionados; Em andamento e Histórico separados.
4. [x] CSS das portas, das vistas e da linha do herói nos três tamanhos, sem caixa aninhada.
5. [x] Testes existentes adaptados ao caminho novo; teste de tela novo no CI.
6. [x] Conferência em 360×640, 412×892 e 1366×768 (o teste de tela guarda as capturas no artefato do CI); primeira tela ≤ 240 KB.
7. [ ] CI 16/16, merge, `/api/saude`, painel e doc atualizados.

## Critérios de pronto

- Um jogador novo acha o que jogar sem tutorial: Aventuras › Para jogar mostra as portas e o catálogo.
- Missões, contratos, sagas e campanhas aparecem todos a partir de Aventuras; a contagem das portas bate com o
  catálogo.
- Em andamento e Histórico mostram o mesmo conteúdo em qualquer porta.
- Não existe mais aba Saga nem aba Missão no herói.
- Nenhuma caixa dentro de caixa no painel novo.
- O peso da primeira tela continua ≤ 240 KB (`tests/test_peso_do_front.py`).
- CI 16/16.

## Fora de escopo

- Mudar o motor ou as rotas da API.
- Mesa a partir de qualquer missão (4.2).
- Trilha única e trava de trilha (4.3).
- Migração de saves e remoção de módulos do servidor (4.4).
- A tela de grupo (`#tela-grupo`) continua sendo a mesa até a 4.2.
- O mapa em tela cheia (Fase 5) e o resto da tela de Heróis (absorvido aqui, refinado na 4.4).

## O que foi feito (passos 2 a 6)

- `static/index.html`:
  - Aventuras ganha as três vistas e Para jogar ganha a linha "Jogando com", as portas, o chip do filtro, a
    preparação (`#cidade-preparacao`, que saiu do herói) e as sagas (`#saga-lista`, que saiu da aba Saga).
  - As campanhas em grupo entram na porta Sagas (pedido da Sasa em 19/12, 11:41: "campanhas também").
  - Saem `#tela-tab-saga`, `#tela-saga`, `#hub-tab-missao`, `#hub-painel-missao`, o "Enquanto isso" (`#saga-mais`)
    e o vazio da Saga (`#saga-vazia`, coberto por um vazio só, `#jogar-vazio`).
- `static/app.js`:
  - A porta (`aventurasPorta`, `portaDaMissao`) filtra o catálogo de missões.
  - `irParaAventuras` / `irParaPreparacao` substituem os caminhos para a aba Missão: "Jogar", a Loja, a Guilda, a
    Prova e os vazios.
  - `renderizarAventuras` separa Em andamento e Histórico (`montarCarrosselAventuras`).
  - Sagas e campanhas mostram uma linha no computador, com "Ver todas (N)" (`rpgCarrossel.umaLinha`, o mesmo da aba
    Campanha).
  - O aviso da Prova das missões leva o próprio "Ir à Prova", porque em Aventuras não há a faixa da Guilda em cima.
- `static/aventuras.js` (novo, baixa só quando Aventuras abre): as portas, a contagem e o selo "Em andamento", a
  linha do herói e o carrossel das campanhas.
- `static/grupo.js`: avisa o catálogo de campanhas com o status de cada uma (evento `rpg:campanhas`) e ganha
  `rpgGrupo.focar(id)`. "Abrir sala" ou "Entrar na mesa" a partir de Aventuras abre a aba Campanha naquela
  história. A aba Campanha continua sendo a mesa até a 4.2.
- `static/ux.css`:
  - Portas, vistas e seções sem caixa (filete em cima).
  - A dificuldade sem caixa em volta dos chips.
  - No computador o "Preparar e iniciar" fica no fluxo (não flutua mais sobre os cartões).
  - As regras da aba Missão e do "Enquanto isso" saíram, e as de Em andamento foram reapontadas.
- Testes:
  - `tests/test_fase41_aventuras.py` (novo).
  - `scripts/ux/checar-aventuras.mjs` (novo, no CI): vistas, contagem das portas = cartões, campanhas com o selo,
    "Tudo ×", "Preparar e iniciar" criando a aventura, nenhuma caixa dentro de caixa, nada vazando, em 360×640,
    412×892 e 1366×768.
  - `scripts/ux/checar-ci.mjs`: a tela "saga" virou "aventuras"; a base de acessibilidade foi renomeada sem ganhar
    item.

## Divergências nomeadas

- D1. **Testes reescritos para o caminho novo (16).** Cada um ainda confere o mesmo comportamento no lugar novo, ou
  confere que o bloco removido não volta:
  - `test_design_d1`, `test_design_d3`, `test_design_jogo` e `test_duelos_treino`. Neste último, o teste de "sem
    `order:`" passou a casar a propriedade e não o "order:" dentro de "border:".
  - `test_missao_polimentos`, `test_novato_fluxo`, `test_prova_um_aviso`, `test_sobras_reteste` e `test_ux5_bugs`.
  - `test_ux5_icones`, `test_ux5_layout`, `test_ux5_redundancias`, `test_ux5_visual` e `test_ajustes_turno_v98`
    (versão do `app.js`).
  - Nenhum teste foi pulado nem apagado.
- D2. **Peso da primeira tela.** Com tudo no `app.js` ela ia a 242 KB (teto 240). A parte que só serve com o painel
  aberto foi para `static/aventuras.js`, que baixa sob demanda, como os Achados. Também saíram regras e blocos mortos.
  Resultado: 239,95 KB. A folga é pequena e a próxima fase de frontend vai precisar de espaço.
- D3. **A checagem de caixas aninhadas não entra no miolo do cartão do carrossel.** O quadro tracejado "Rank X
  exigido" dentro do cartão é do componente comum, usado em todas as telas, e não foi tocado aqui. Fica registrado
  para a Fase 2 (auditoria de caixas). Os controles (botões, campos) contam como folhas.
- D4. **A tela de Heróis no computador** perdeu a coluna da missão (era o "conserto pela unificação"). A estrutura em
  duas colunas que sobrou (lista + herói) é refinada na 4.4, como diz o prompt.
- D5. **Os scripts de tela antigos fora do CI** (`checar-c4`, `checar-d1`, `checar-d3`, `checar-sobras` e outros)
  ainda abrem a aba Saga ou a aba Missão. São registros de playtests passados, não rodam no CI e não foram
  reescritos.

## Checkpoint

- Feito: passos 1 a 6.
- Falta: passo 7 (CI 16/16 → merge → `/api/saude` → painel).
- Próximo passo exato: conferir o CI do último push do PR 296 e mergear com 16/16.
