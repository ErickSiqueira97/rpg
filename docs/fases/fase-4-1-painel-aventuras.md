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
2. [ ] Estrutura HTML nova e mudança de lugar da preparação e das sagas; saem as abas antigas.
3. [ ] Portas-filtro e vistas no `app.js`; atalhos redirecionados; Em andamento e Histórico separados.
4. [ ] CSS das portas, das vistas e da linha do herói nos três tamanhos, sem caixa aninhada.
5. [ ] Testes existentes adaptados ao caminho novo; teste de tela novo no CI.
6. [ ] Conferência em 360×640, 412×892 e 1366×768 com prints anexados ao PR; primeira tela ≤ 240 KB.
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

## Checkpoint

- Feito: passo 1.
- Falta: passos 2 a 7.
- Próximo passo exato: passo 2, a estrutura de `#tela-aventuras` em `static/index.html`.
