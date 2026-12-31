# Fase — Cartão 379 · Auditoria 108 · F5 Aventuras e Salas

Branch `caju/cartao379-aventuras-salas` · Conta 2 · base `0e1d3dd2` (ssh/main de 31/12).
Fonte: `auditoria-108-rodada-nova-30-12.md`, seção 3.4 e frente F5. **R21 não entra** (virou o cartão 389).

## Escopo

| # | achado | o que muda |
|---|---|---|
| ~~R17~~ | herói novo no rank E vê 8 cartas iguais de cadeado | **saiu desta frente** (ver "R17 fica para depois do 365") |
| R18 | a grade E–S se repete em Em andamento, Histórico e Salas (5 de 6 dizem "0") | a grade fica só em "Para jogar"; nas outras vistas, a lista direta com o selo de rank em cada cartão |
| R19 | seletor das 4 vistas desigual no 360, "Salas" com 42 px, "Em andamento 3" + badge "1" | 4 colunas iguais com alvo ≥ 44 px; um número só na aba |
| R20 | a sala é uma linha de texto sem capa e oferece "Entrar" a quem não tem o rank | cartão com a capa da campanha, "Sala de espera · N de M", o nível, e a mesma trava de rank do catálogo, com o motivo |
| R22 | subtítulo muda de formato ("Taro · data" × "Taro, um herói · data"); linha solta "De 2 a 8 heróis…" no fim de Em andamento | um formato só ("herói · data"); a dica da mesa vai para Salas |

Arquivos: `static/aventuras.js`, `static/index.html` (bloco de Aventuras), `static/ux.css` (bloco de Aventuras).
Não mexe: sala de espera (`grupo.js`), `carrossel.js` (o 365 mexe nele).

## R17 fica para depois do 365 (divergência)
Foi feito (commit `58defde0`) e tirado (commit `29762413`); o código está no histórico da branch para o PR seguinte. Com as trancadas pelo mesmo motivo num bloco só, quatro
checadores que conferem a trava CARTA POR CARTA caíram: `checar-campanha-rank` (0/22 campanhas: o motivo de cada
campanha trancada), `checar-sobras` (1/9 cartões no rank E; o Corvo-Marinho como cartão), `checar-prova-aviso`
("Jogar solo" de outra missão) e `checar-aventuras` (contagem depois do Farol). O 365 (Sasa, aberto) reescreve
justamente essa trava (`rpgCarrossel.motivoDaTrava`: o motivo verdadeiro em cada carta). Fazer o bloco agora é mexer
nos mesmos checadores em paralelo com o 365 e trocar a regra deles antes de o motivo novo existir. Proposta: R17 entra
num PR próprio logo depois do merge do 365, já com o motivo verdadeiro no bloco. O `motivoDaTrava` local desta frente
(usado no cartão da sala) já chama o do 365 quando ele existir.

## Notas de desenho

- R19: o contador urgente da mesa (`data-contador="grupo"`) continua no DOM (o agregado da aba Aventuras lê dele), mas não aparece na aba: o número de Em andamento fica em destaque quando uma mesa espera você.
- R20: a sala acha a aventura no catálogo do herói (`item.mesa === s.historiaId`); sem o item (catálogo de outro rank), o cartão sai sem capa e com o Entrar, como antes. O servidor segue conferindo o rank ao sentar.
- R22: "herói · data" nos dois; na mesa, "Taro e mais 1 · data".

## Checkpoint

- [x] documento da fase
- [x] R18 grade só em Para jogar
- [x] R19 seletor igual e um número só
- [—] R17 trancadas agrupadas: feito e tirado (depois do 365)
- [x] R20 cartão da sala
- [x] R22 subtítulo único e dica em Salas
- [~] testes/checadores: `checar-aventuras.mjs` adaptado (Histórico sem grade, 4 abas iguais e 44 px, espera pelo painel fora de Para jogar); pytest (fase41, design_d3, grupo) segue R20/R22; rodando os 4 checadores de Aventuras sem o R17
- [ ] gates · mapa · relatório
