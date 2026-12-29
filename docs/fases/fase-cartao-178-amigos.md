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
- [x] Correção do vão (commit 29790f8d).
- [x] Correção do ◆ (mesmo commit).
- [x] Medição e prints depois nas 3 réguas (com e sem pedido recebido, e o estado vazio).
- [x] Trava do Padrão: `static/ux.css` 0 → 0 no stylelint de tokens.
- [x] Testes focados: 113 passaram (`test_amigos`, `test_ajustes_lobby_responsivo`, `test_design_d3`,
  `test_design_jogo`, `test_ux5_icones`, `test_ux5_celular`, `test_ux5_bugs`, `test_ux5_layout`,
  `test_pequenos_regressao`, `test_textos_cara_de_ia`, `test_paleta_fixa`).
- [x] `checar-ux5-icones.mjs`: as mesmas 7 falhas na base (origin/main) e na branch (barra de abas
  e avatar medidos com 0×0 neste ambiente); nenhuma nova.
- [ ] `checar-ux5-layout.mjs` e `checar-caixas-vazias.mjs` não terminaram: a navegação estourou o
  tempo com a máquina em carga 40 (4 núcleos). Ficam para o CI.
- [ ] Publicação pela fila da mesa e reteste jogado depois do merge.

## Fora do escopo (visto nos prints)

No celular (≤ 30rem), o ⋯ do cartão de amigo quebra para uma linha só dele, embaixo à esquerda
(`ux.css`: `.amigo-info` com `flex-basis: calc(100% - 3.5rem)`), e o cartão fica com uma faixa vazia.
Já era assim antes deste cartão. Fica como candidato a cartão próprio.

## Correção

- `static/index.html`: título, lista e vazio de "Seus amigos" dentro de `<div id="amigos-seus">`, sem
  borda nem fundo (Regra 10). No celular nada muda: é um bloco na mesma ordem.
- `static/ux.css` (bloco "Amigos no computador"): a grade ganha `grid-template-rows: repeat(6, auto)
  1fr` e `#amigos-seus` ocupa `grid-row: 1 / -1` na coluna 2. Como ele atravessa a linha flexível, a
  sobra de altura dele vai toda para a última linha: a coluna 1 (até 6 blocos) e a coluna 2 correm
  cada uma por conta própria.
- `static/ux.css`: `.gravura .amigo-mais > summary::before` entra na mesma regra que já tira a marca
  de `.menu-mais` e `.acao-ajuda`.

## Medição depois

| Régua | vão título→lista antes | depois | ◆ (`::before`) |
|---|---|---|---|
| 1366×768 | 116 px | **6 px** | `display: none` |
| 412×892 | 6 px | 6 px | `display: none` |
| 360×640 | 6 px | 6 px | `display: none` |

Com um pedido recebido visível: 116 → 6 px no computador. Estado vazio (0 amigos): mesmas alturas
antes e depois (`#amigos` 494/488/509 px; título→vazio 46 px), continua centrado.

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

Mesma causa, outra cara (deduzida do algoritmo da grade, não reproduzida): a lista ocupava as linhas
2 a 7 (`span 6`), e a altura que sobrava dela era dividida entre essas linhas. Com uma lista mais alta
que a coluna da esquerda e blocos visíveis ali (pedidos, "Jogaram com você"), esses blocos ficariam
espaçados entre si.

## O que é o ◆

A regra geral `.gravura details > summary::before` (`static/gravura.css`) põe a marca `--marca`
(losango carmim de 8 px, que gira ao abrir) em todo `<summary>`: é a seta de sanfona do jogo. O ⋯
do cartão de amigo é um `<details class="amigo-mais">`, então herdou a marca. Ali ela não diz nada (o
⋯ já é o botão "Mais opções") e o outro menu ⋯ do jogo, `.menu-mais`, já a tira. Decisão: remover.

## Retomada 29/12 (depois do reinício da VM)

- A branch estava intacta: 4 commits + merge da main (`35666669`), nada solto.
- **◆: já resolvido na main pelo #699 (cartão 183)**, que pôs `.amigo-mais` na regra de `ux.css:39`.
  Com o merge, essa parte do diff desta branch sumiu: o PR ficou só com o vão.
- **Vão: não resolvido na main.** Medido de novo na main `19f0c81e`: 1366×768 = **116 px**
  (360 e 412: 6 px). Na branch: **6 px nas 3 réguas**, e o ◆ ausente nas 3.
- Nenhuma branch remota mexe nessa grade (varridas as que tocam `#amigos` em `ux.css`).
- Gates locais: `ruff check` limpo; `catraca.py` ok; 1180 testes focados passando
  (tudo que cita amigos/ux.css/index.html).
