# Fase — cartão 178: Amigos sem vão no topo da lista e sem losango mudo

Relato do Erick com print (25/12/2026 18:53), feedback de jogador na frente da fila. Branch
`caju/amigos-vao-losango`, base `origin/main` 87f29e2f. Cadeira: Sasa.

## Os dois pontos

1. Vão vazio grande acima do primeiro cartão de "Seus amigos".
2. Um losango ◆ sem rótulo ao lado do menu ⋯ de cada cartão de amigo.

## Checkpoint

- [x] Medição antes (servidor falso na porta 8767, Chromium sem tela, 3 amigos, nenhum pedido).
- [x] Causa do vão provada (ver abaixo).
- [x] Origem do ◆ identificada (ver abaixo).
- [ ] Correção do vão.
- [ ] Correção do ◆.
- [ ] Medição e prints depois nas 3 réguas.
- [ ] Gates (testes focados, stylelint, checadores de tela).

## Causa do vão (medida)

Só no computador (≥ 64rem). `#amigos` vira uma grade de duas colunas (`static/ux.css`, bloco "Amigos
no computador"): o título "Seus amigos" vai para a linha 1 da coluna 2 e a lista para a linha 2. A
coluna 1 é preenchida automaticamente, e o cartão "Adicionar amigo" cai na mesma linha 1 do título.
A linha 1 fica com a altura do formulário (140 px), e a lista só começa depois dela.

| Régua | linhas da grade | título | topo da lista | vão título→lista |
|---|---|---|---|---|
| 1366×768 | 140 · 30,7 ×6 | 162–186 | 303 | **116 px** |
| 412×892 | (bloco, sem grade) | 328–352 | 358 | 6 px |
| 360×640 | (bloco, sem grade) | 328–352 | 358 | 6 px |

A caixa de pedidos recebidos não tem culpa: está escondida (`hidden`) e fora da grade.

Mesmo defeito, versão escondida: a lista ocupa as linhas 2 a 7 (`span 6`) e a sobra da altura dela é
dividida entre essas linhas, então, com pedidos ou "Jogaram com você" visíveis na coluna 1, os
blocos da esquerda também ficariam espaçados.

## O que é o ◆

A regra geral `.gravura details > summary::before` (`static/gravura.css`) põe a marca `--marca`
(losango carmim de 8 px, que gira ao abrir) em todo `<summary>`: é a seta de sanfona do jogo. O ⋯
do cartão de amigo é um `<details class="amigo-mais">`, então herdou a marca. Ali ela não diz nada (o
⋯ já é o botão "Mais opções") e o outro menu ⋯ do jogo, `.menu-mais`, já a tira. Decisão: remover.
