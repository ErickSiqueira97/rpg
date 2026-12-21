# Wendel — aviso pós-derrota "Ver ficha" compacto

Fonte da verdade do andamento. Branch `caju/wendel-ficha-compacta`, base `25bb357` (main).

## Defeito

Relato do Wendel (jogador), com print: ao derrotar um inimigo, a tela da missão mostra o aviso de novidade do
bestiário, "Eco de Escombro no bestiário: vencida. Ver ficha", numa faixa larga e quase vazia. Ela empurra o texto
da cena para baixo e espreme a narração: "isso ocupa um espaço bem grande; o texto cai, fica menor".

## Onde mora

- `static/index.html`: `#bestiario-novidade`, entre `#cena-combate` e a narração (`.log-moldura`).
- `static/bestiario.js::verificarNovas`: monta `p.bestiario-aviso` (texto + botão "Ver ficha").
- `static/app.js`: chama `verificarNovas` ao fim do combate. Não muda.
- `static/ux.css`: `#jogo .bestiario-novidade p`.

## Plano

1. Medir o aviso de hoje em 360×640, 412×892 e 1366×768 (altura, largura e narração que sobra).
2. Compactar só por CSS: uma linha, largura do conteúdo, fonte e respiro menores, sem caixa dentro de caixa (Regra 10).
3. Conferir que "Ver ficha" abre a mesma folha e que o alvo de toque continua confortável.
4. Conferência de tela com prints, testes JS, peso do front, paleta, ruff e catraca.

Fora do escopo: painel do Bestiário, textos, e quando o aviso aparece.

## Causa

- O botão "Ver ficha" herda a altura mínima de 44 px e a margem de todo botão, dentro de um parágrafo com a largura
  toda da coluna. Resultado: 66 px de faixa mais margens, **79 px** tirados da narração no computador ou empurrados
  para baixo no celular.
- **Achado extra:** no 360×640, o toque em "Ver ficha" se perdia. O foco no botão chama `colunaAteOFim` (app.js), a
  coluna rolava os mesmos 79 px entre apertar e soltar, e o botão fugia do dedo. Sem altura no fluxo, nada rola.

## O que mudou

- `static/ux.css`: o aviso virou um selo de uma linha (24 px), centrado e com a largura do conteúdo, assentado no fio
  de cima da moldura da narração. Altura 0 no fluxo, sem borda própria (Regra 10). Alvo de toque de 44 px por `::after`.
- `static/bestiario.js`: o texto do aviso passou de nó de texto para `span` (1 linha), só para cortar nome comprido
  com reticências; o nome inteiro está na ficha. `?v=` é hash automático (`app/estaticos.py`), nada a subir à mão.
- `scripts/ux/checar-bestiario-aviso.mjs`: conferência nova (não entrou no workflow do CI).

| Medida | Antes | Depois |
|---|---|---|
| Altura do aviso | 66 px (91 px com nome comprido no celular) | 24 px |
| Narração empurrada ou espremida | 79 px | 0 px |
| Largura em 360 / 412 / 1366 | 328 / 380 / 886 (faixa inteira) | 261 / 261 / 281 |
| Alvo de toque | 44 px | 44 px |

Limite conhecido: com a narração rolada no meio, o selo cobre a faixa de cima dela, que já é esmaecida pela moldura.
O aviso some ao abrir a ficha ou no próximo combate, como antes.

## Prints

Em `docs/ux/capturas/wendel-ficha-compacta/`: `antes-*`, `vencida-*` (o caso do Wendel) e `comprido-*` (nome comprido)
em 360×640, 412×892 e 1366×768; `vencida-360x640-escuro.jpg`; `folha-360x640.jpg` ("Ver ficha" aberta).
Os dados do bestiário nos prints são de mentira (resposta simulada); o aviso sai do `verificarNovas` de verdade.
Um combate inteiro até a derrota não foi jogado na conferência: o gatilho em `app.js` não mudou.

## Verificações

- `checar-bestiario-aviso.mjs`: 91 conferências OK (3 tamanhos, claro e escuro).
- `checar-ci.mjs` com axe: 175 OK, 0 falha.
- `node --test tests/js/*.test.mjs`: 258 de 258.
- `test_peso_do_front.py` e `test_paleta_fixa.py`: verdes; primeira tela 236,9 KB (teto 240), nenhum hex novo.
- 41 arquivos de teste que leem o front: 374 de 374.
- `ruff check app`: limpo. `scripts/catraca.py`: exit 0, `docs/catraca.json` intocado. Ela avisa que 1 item melhorou;
  este PR não mexe em Python, então o ganho já vinha do main.
- Suíte Python completa: em andamento.

## Checkpoint

- [x] Documento da fase — `451f4d2`.
- [x] Medida de antes.
- [x] CSS compacto — `31fd6be`.
- [x] Conferência de tela e prints — `0c7ae95`.
- [x] Verificações da casa.

Próximo passo: o Caju revisa, sobe e abre o PR (nada foi enviado). Divergência do protocolo: o PR não foi aberto antes
de codar, por ordem da tarefa (só commits locais).
