# Fase — Cartão 379 · Auditoria 108 · F5 Aventuras e Salas

Branch `caju/cartao379-aventuras-salas` · Conta 2 · base `0e1d3dd2` (ssh/main de 31/12).
Fonte: `auditoria-108-rodada-nova-30-12.md`, seção 3.4 e frente F5. **R21 não entra** (virou o cartão 389).

## Escopo

| # | achado | o que muda |
|---|---|---|
| R17 | herói novo no rank E vê 8 cartas iguais de cadeado | as aventuras trancadas pelo MESMO motivo viram um bloco só: cadeado, "Mais N aventuras abrem quando você…" e a lista compacta dos títulos. Uma trancada sozinha segue como carta |
| R18 | a grade E–S se repete em Em andamento, Histórico e Salas (5 de 6 dizem "0") | a grade fica só em "Para jogar"; nas outras vistas, a lista direta com o selo de rank em cada cartão |
| R19 | seletor das 4 vistas desigual no 360, "Salas" com 42 px, "Em andamento 3" + badge "1" | 4 colunas iguais com alvo ≥ 44 px; um número só na aba |
| R20 | a sala é uma linha de texto sem capa e oferece "Entrar" a quem não tem o rank | cartão com a capa da campanha, "Sala de espera · N de M", o nível, e a mesma trava de rank do catálogo, com o motivo |
| R22 | subtítulo muda de formato ("Taro · data" × "Taro, um herói · data"); linha solta "De 2 a 8 heróis…" no fim de Em andamento | um formato só ("herói · data"); a dica da mesa vai para Salas |

Arquivos: `static/aventuras.js`, `static/index.html` (bloco de Aventuras), `static/ux.css` (bloco de Aventuras).
Não mexe: sala de espera (`grupo.js`), `carrossel.js` (o 365 mexe nele).

## Conversa com o 365 (Sasa, ainda aberto)
O 365 troca o TEXTO do cadeado (`rpgCarrossel.motivoDaTrava`). Esta frente agrupa as cartas trancadas e usa o
`motivoDaTrava` quando existir (senão o `textoDaTrava` de hoje): depois do merge do 365 o bloco diz o motivo verdadeiro
sem outra mudança. Nenhuma linha do 365 é tocada aqui.

## Notas de desenho

- R17: o bloco não lista os títulos (o título trancado fica sob a névoa, cartão 131). Uma trancada sozinha no motivo segue como carta.
- R19: o contador urgente da mesa (`data-contador="grupo"`) continua no DOM (o agregado da aba Aventuras lê dele), mas não aparece na aba: o número de Em andamento fica em destaque quando uma mesa espera você.
- R20: a sala acha a aventura no catálogo do herói (`item.mesa === s.historiaId`); sem o item (catálogo de outro rank), o cartão sai sem capa e com o Entrar, como antes. O servidor segue conferindo o rank ao sentar.
- R22: "herói · data" nos dois; na mesa, "Taro e mais 1 · data".

## Checkpoint

- [x] documento da fase
- [x] R18 grade só em Para jogar
- [x] R19 seletor igual e um número só
- [x] R17 trancadas agrupadas
- [x] R20 cartão da sala
- [x] R22 subtítulo único e dica em Salas
- [~] testes/checadores: `checar-aventuras.mjs` adaptado (Histórico sem grade, 4 abas iguais, bloco das trancadas contado por `data-conteudos`, espera pelo painel fora de Para jogar); falta rodar
- [ ] gates · mapa · relatório
