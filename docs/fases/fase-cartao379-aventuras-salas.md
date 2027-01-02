# Fase — Cartão 379 · Auditoria 108 · F5 Aventuras e Salas

Branch `caju/cartao379-aventuras-salas` · Conta 2 · base `0e1d3dd2` (ssh/main de 31/12), rebaseada em 01/01 sobre `9caad8c5` (o 365 já na main).
Fonte: `auditoria-108-rodada-nova-30-12.md`, seção 3.4 e frente F5. **R21 não entra** (virou o cartão 389).

## Escopo

| # | achado | o que muda |
|---|---|---|
| R17 | herói novo no rank E vê 8 cartas iguais de cadeado | as trancadas pelo MESMO motivo viram um bloco só ("Mais 8 aventuras do rank E" · "Abrem quando você concluir a primeira missão."); a que fica sozinha no motivo segue carta (volta em 01/01, ver abaixo) |
| R18 | a grade E–S se repete em Em andamento, Histórico e Salas (5 de 6 dizem "0") | a grade fica só em "Para jogar"; nas outras vistas, a lista direta com o selo de rank em cada cartão |
| R19 | seletor das 4 vistas desigual no 360, "Salas" com 42 px, "Em andamento 3" + badge "1" | 4 colunas iguais com alvo ≥ 44 px; um número só na aba |
| R20 | a sala é uma linha de texto sem capa e oferece "Entrar" a quem não tem o rank | cartão com a capa da campanha, "Sala de espera · N de M", o nível, e a mesma trava de rank do catálogo, com o motivo |
| R22 | subtítulo muda de formato ("Taro · data" × "Taro, um herói · data"); linha solta "De 2 a 8 heróis…" no fim de Em andamento | um formato só ("herói · data"); a dica da mesa vai para Salas |

Arquivos: `static/aventuras.js`, `static/index.html` (bloco de Aventuras), `static/ux.css` (bloco de Aventuras).
Não mexe: sala de espera (`grupo.js`), `carrossel.js` (o 365 mexe nele).

## R17 ficou para depois do 365 (divergência de 31/12, resolvida em 01/01)
Foi feito (commit `58defde0`) e tirado (commit `29762413`); o código está no histórico da branch para o PR seguinte. Com as trancadas pelo mesmo motivo num bloco só, quatro
checadores que conferem a trava CARTA POR CARTA caíram: `checar-campanha-rank` (0/22 campanhas: o motivo de cada
campanha trancada), `checar-sobras` (1/9 cartões no rank E; o Corvo-Marinho como cartão), `checar-prova-aviso`
("Jogar solo" de outra missão) e `checar-aventuras` (contagem depois do Farol). O 365 (Sasa, aberto) reescreve
justamente essa trava (`rpgCarrossel.motivoDaTrava`: o motivo verdadeiro em cada carta). Fazer o bloco agora é mexer
nos mesmos checadores em paralelo com o 365 e trocar a regra deles antes de o motivo novo existir. Proposta: R17 entra
num PR próprio logo depois do merge do 365, já com o motivo verdadeiro no bloco. O `motivoDaTrava` local desta frente
(usado no cartão da sala) já chama o do 365 quando ele existir.

### R17 de volta (01/01/2027, brief conta2-379-r17)
O 365 entrou na main (#835). A branch foi rebaseada sobre `9caad8c5` (conflito só no `mapa-do-que-falta`, as duas linhas
mantidas) e o R17 voltou pelo revert do `29762413`. O bloco usa o `faltam` do servidor ("Abrem quando você …") e agrupa
pelo `rpgCarrossel.motivoDaTrava` do 365.
Checadores, rodados lado a lado na main `9caad8c5` e na branch, banco novo:
- `checar-campanha-rank`: na main morria com TypeError (a carta travada não tem "Detalhes" desde o cartão 131) e ainda
  pedia "Rank X exigido" (o 365 trocou pelo motivo verdadeiro). Agora confere cada campanha uma vez (carta ou bloco),
  travada × liberada pelo servidor, a trava igual ao `faltam` do servidor (regra do 365 na carta, frase inteira no
  bloco) e que tocar a travada não abre a janela. Branch: 74 OK / 0 FALHA; na main também passa (a carta segue a regra).
- `checar-sobras`: a lista conta carta + ids do bloco; o bloco fecha (≥ 2, "N aventuras do rank X") e nenhuma carta
  trancada repete o motivo de outra. O Corvo-Marinho: liberado, cartão com "Detalhes"; travado, na lista com o caminho
  do servidor. Branch: só as 2 de Técnicas ("0 técnicas"), que a main também tem. Na main, o novo reprova as 8 cartas
  iguais (3 falhas de bloco), como deve.
- `checar-prova-aviso`: 6 falhas IGUAIS na main e na branch ("Jogar solo" × "Iniciar", "Próximo passo"): pré-existentes,
  não leem a trava. Não mexi.
- `checar-aventuras`: 0 falhas nos dois lados (já contava o bloco desde o `d8c7dd09`). Ganhou a conferência de que o
  motivo do bloco fica ABAIXO do título: a prova de tela pegou os dois lado a lado (o `li` da lista é `display: flex`
  em linha, regra de `aventuras.js` mais específica que a do bloco); o `ux.css` empilha (`f8f5c47a`).

## Notas de desenho

- R19: o contador urgente da mesa (`data-contador="grupo"`) continua no DOM (o agregado da aba Aventuras lê dele), mas não aparece na aba: o número de Em andamento fica em destaque quando uma mesa espera você.
- R20: a sala acha a aventura no catálogo do herói (`item.mesa === s.historiaId`); sem o item (catálogo de outro rank), o cartão sai sem capa e com o Entrar, como antes. O servidor segue conferindo o rank ao sentar.
- R22: "herói · data" nos dois; na mesa, "Taro e mais 1 · data".

## Checkpoint

- [x] documento da fase
- [x] R18 grade só em Para jogar
- [x] R19 seletor igual e um número só
- [x] R17 trancadas agrupadas: feito, tirado (31/12) e de volta depois do 365 (01/01)
- [x] rebase sobre `9caad8c5` (01/01)
- [x] rebase sobre `c7fee610` (02/01): só a578cbf6 conflitou, 4 trechos de `aventuras.js` contra o #856 (QA 403/419).
  Fica da main: `legendaDaContagem` (também em Em andamento/Histórico, agora sem grade), a contagem "N de M" da busca no
  título, `andamento`/`atual` na foto de Salas e o "Voltar à minha mesa" no vazio. Fica do R18: Salas sem rank e sem
  grade, todas as salas com losango; a dica da mesa aparece antes do `return` do vazio com mesa atual. O
  `rankDaVista.salas` do `carregarSalas` fica (teste 403 o fixa), sem efeito fora da grade
- [x] checadores do bloco: `checar-campanha-rank` e `checar-sobras` (01/01)
- [x] gates de 01/01: ruff ok · catraca ok · JS 732/732 · anti-IA `ux.css` 0→0 · pytest da vizinhança (117 arquivos)
  1231 passed + os 52 que leem `ux.css`/CSP depois do ajuste do bloco: 416 passed · checadores na branch (banco novo):
  `aventuras` 324 OK/0, `campanha-rank` 74 OK/0, `saguao-link` 0, `ci` 0, `sobras` 2 (Técnicas "0 técnicas", iguais
  na main), `prova-aviso` 6 (iguais na main), `sala-espera` 3 (iguais na main, banco zerado dos dois lados),
  `celular` 12 (subconjunto das 14 da main). Prova de tela do bloco em 360×640, 412×892 e 1366×768: título e motivo
  empilhados, largura da lista, borda só no bloco, 0 erro de JS
- [x] push e relatório (`comentarios/379-conta2-20270101-1430.md`)
- [x] R20 cartão da sala
- [x] R22 subtítulo único e dica em Salas
- [x] testes/checadores: `checar-aventuras.mjs` 324 OK / 0 FALHA (360, 412, 1366; Histórico sem grade, 4 abas iguais de 44 px, espera pelo painel fora de Para jogar). `checar-campanha-rank` (quebra com TypeError), `checar-sobras` (3) e `checar-prova-aviso` (5) falham IGUAL na base `0e1d3dd2` (rodados lado a lado, banco novo): pré-existentes, não desta frente. Prova local de Salas (script fora do repo): cartão com capa, "Sala de espera", "1 de 8 na mesa", "Nível 1", Entrar, sem grade, dica à mostra, sem erro de JS nos 3 tamanhos. pytest: `test_fase41_aventuras` (volta ao texto de antes, sem o R17), `test_design_d3` (2 `rpgCarrossel.carta(`: a sala é o mesmo cartão) e `test_grupo` (dica em Salas) seguem o requisito novo
- [x] gates (31/12): ruff ok · catraca ok · JS 656/656 · anti-IA sem piora · pytest da área 1216 passed + os 3 atualizados (rodada com o R17; depois de tirá-lo, os 10 arquivos de Aventuras/CSP/peso: 88 passed) · mapa marcado · relatório em comentarios/
