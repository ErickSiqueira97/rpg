# Fase: pergaminhos da Loja viram uso único (decisão do Erick, 22/12/2026, opção 3)

Branch `claude/happy-allen-yzgiqb`, a partir da `main` com o #431. Um PR, commits pequenos. Não mergear: a mesa publica.

**Problema:** com a Árvore ligada, `aprendidas()` só lê os nós acesos. O pergaminho comprado e estudado parava em
"descoberta" e nunca virava técnica: o jogador pagava por nada.

## O que muda

| Parte | Antes | Agora |
|---|---|---|
| Item (`app/items.py`) | `mecanica: {ensina}` | `mecanica: {conjura}`, empilha, "Uso único em missão" |
| Missão (`app/engine/pergaminhos.py`) | nada | "Leio o Pergaminho: X" dispara a técnica pelo motor de sempre, 0 PE, e o item some |
| Reação | – | fica pronta em `pergaminhosProntos` e dispara uma vez |
| Cidade (`techniques.estudar`) | descobria a técnica | recusa e manda ler na missão; só o de herança se estuda |
| Tela | "Estudar" | "Ler" na missão e na mesa em grupo; aviso na cidade |
| Loja | 100/250 | 100/250 (igual) |

## Quem já aprendeu mantém (`arvore.acertar_pergaminhos_antigos`)

Uma vez por herói com Árvore, fora de missão, ao abrir a cidade, a Árvore ou uma missão nova:

1. técnica aprendida por pergaminho que não coube no teto da migração e voltou como "Pergaminho: X": o papel (mochila ou
   baú) vira "Pergaminho de herança: X", que ainda devolve a técnica;
2. aprendida, fora da Árvore e sem o papel: o nó acende como herança, sem gastar ponto.

A migração de herói sem Árvore já entrega o de herança direto.

## Decisão em aberto

Quem **estudou** um pergaminho no sistema antigo e parou em "descoberta" (nunca aprendeu) não ganha nada aqui: o
combinado protege técnica aprendida. Compensar é decisão do Erick.
