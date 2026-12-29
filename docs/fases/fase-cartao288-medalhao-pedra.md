# Cartão 288 — o medalhão da Árvore sem o círculo preto extra

Frente Conta 3. Branch `caju/cartao288-medalhao-pedra`, worktree `rpg-conta3-288`, **empilhada** sobre
`caju/cartao287-arvore-larga` (head `5ec98991`). PR em draft com base nessa branch.

## Pedido (Erick, 26/12 ~16:24)

A arte do ícone **já é um círculo com borda de pedra, e essa borda de pedra É a borda da imagem**. O defeito é o
**círculo preto extra que a interface põe em volta** (círculo dentro de círculo). Não é ícone sem fundo nem
transparente.

1. O nó da Árvore mostra o medalhão inteiro, recortado pela borda de pedra da própria arte, sem disco preto, sem anel
   e sem máscara da interface em volta. Vale para a Árvore e para a ficha onde o mesmo nó aparece.
2. Produto: a AMOSTRA para o Erick aprovar (antes/depois em 360×640, 412×892 e 1366×768, 3+ técnicas de Vias
   diferentes) em `~/workspace/orquestracao-claude/provas-cartao288/`. **O PR fica em draft e a mesa só mergeia depois
   do ok do Erick no chat.**

## Diagnóstico

- A arte (`static/img/tecnicas/<id>.webp`, 256×256, RGB) é o medalhão de pedra sobre um quadrado escuro.
- Depois do cartão 268 o nó recorta a arte no **círculo inscrito do quadrado** (`#arv-recorte-icone`, raio 0,5 da
  largura). A borda de fora da pedra fica bem mais para dentro: medida nas 83 artes da Árvore, raio **0,347 a 0,417**
  (mediana 0,374). Entre a pedra e o recorte sobra um anel do fundo escuro da pintura, ~25% do raio do nó: é o
  "círculo preto extra" em volta do medalhão.
- A carta (pergaminho do nó) tem o mesmo defeito: a `<img>` enche a caixa redonda (`.arv-carta-arte`), também no raio
  0,5.
- Como a pedra varia de 0,35 a 0,42 entre as artes, um raio único não serve: o menor come a pedra das maiores, o
  maior devolve o preto nas menores.

## O que foi feito

- **Medida por arte** (`scripts/arte/medir_borda_icones.py` → `static/img/tecnicas/bordas.json`, 83 ícones): `pedra`
  = borda de fora da pedra (maior queda de brilho do perfil radial nas diagonais, longe das gemas); `gemas` = ponta das
  4 gemas dos pontos cardeais (último raio mais claro que o fundo logo ali fora; fica a 2ª maior das 4). Pedra 0,347 a
  0,417 (mediana 0,374); gemas passam da pedra de 0 a 0,094. Conferida a olho nas 83:
  `provas-cartao288/AMOSTRA-todas-as-83-artes-recortadas.png`.
- **Servidor** (`app/arvore_tela.py`): cada nó leva `iconeBorda` (`{pedra, gemas}` ou `None`), ao lado do `icone`.
- **Nó** (`static/arvore.js`): `contornoMedalhao(borda)` desenha a forma (círculo da pedra + a ponta triangular de cada
  gema); `iconeNoNo` põe a arte na escala em que a pedra cai no raio `r+4,5` de sempre e a recorta com essa forma (um
  `clipPath` por nó, em coordenadas do nó). O anel da seleção/foco fica por fora das gemas. O `#arv-recorte-icone` fixo
  (raio 0,5) saiu.
- **Carta**: a mesma forma vira `clip-path: polygon()` na `<img>` (CSSOM), com `scale(0,5/gemas)` para as pontas das
  gemas tocarem a borda da caixa de 5,5rem; a caixa não recorta mais (`border-radius: 0; overflow: visible`).
- **Halo do aceso** (`.arv-brilho`, o disco na cor da Via atrás do nó): sai dos nós com pintura (ver divergência 1).
- Sem medida (arte nova): o nó recorta no círculo inscrito, exatamente como no 268. Um teste exige a medida de toda
  arte, então isso só acontece entre trocar a arte e rodar o script.
- Pins: `arvore.css?v=8 → 9` (em `arvore.js`), `arvore.js?v=9 → 10` (em `app.js` e `tela-jogo.js`) e
  `tests/test_arvore_cor_sangue.py`.

## Medidas na tela (px CSS; `provas-cartao288/{antes,depois}/medidas.json`)

| régua | nó antes: pedra / faixa escura em volta | nó depois: pedra = borda / gemas | carta antes: pedra / faixa | carta depois: pedra / gemas |
|---|---|---|---|---|
| 360×640 (Centelha) | 9,3 / 3,4 | 12,7 / 14,1 | 32,2 / 11,8 | 39,4 / 44 |
| 412×892 (Centelha) | 10,7 / 3,9 | 14,7 / 16,4 | 32,2 / 11,8 | 39,4 / 44 |
| 1366×768 (Centelha) | 13,4 / 4,9 | 18,2 / 20,4 | 32,2 / 11,8 | 39,4 / 44 |
| 1366×768 (Chama Sagrada) | 14,2 / 4,0 | 18,2 / 21,0 | 34,3 / 9,7 | 38,3 / 44 |

O tamanho do nó não muda: a pedra agora fica onde antes ficava a borda do disco escuro.

## A amostra (para o Erick aprovar)

`~/workspace/orquestracao-claude/provas-cartao288/`:
- `AMOSTRA-360x640.png`, `AMOSTRA-412x892.png`, `AMOSTRA-1366x768.png`: antes (esquerda) × depois (direita) de
  4 técnicas de 4 Vias (Centelha · Grimório, Chama Sagrada · Fé, Toque do Rancor · Rancor, Lâmina de Vento · Fôlego):
  nó solto, nó escolhido e carta.
- `AMOSTRA-<régua>-tela.png`: a tela inteira com a carta da Centelha aberta, antes × depois.
- `AMOSTRA-todas-as-83-artes-recortadas.png`: o recorte de cada arte sobre um fundo claro (onde sobraria preto, apareceria).
- `antes/` e `depois/`: as capturas cruas (deviceScaleFactor 3) e `capturar.mjs`/`prancha.py` para refazer.
  Antes = head do 287 (`5ec98991`), depois = esta branch, mesmo banco e mesma conta.

## Checkpoint

- [x] Diagnóstico, medida das 83 artes e plano (este documento)
- [x] PR em draft na fila (op `push-pr-cartao288-medalhao-pedra`, base `caju/cartao287-arvore-larga`)
- [x] Capturas "antes" (head do 287 numa worktree temporária, mesmo banco)
- [x] Implementação (dado + servidor + nó + carta + halo) e pins
- [x] Testes focados: `tests/js/arvore-medalhao-pedra.test.mjs` (5; falha na base, passa aqui) e 2 novos em
  `tests/test_arvore_icones.py` (toda arte medida e igual à medida refeita; o servidor manda a borda certa)
- [x] Capturas "depois" e a amostra montada para o Erick
- [x] Gates (fora do tmpfs): `ruff check` limpo; `scripts/catraca.py` exit 0 (nenhuma piora); `node --test
  tests/js/*.test.mjs` 488/488; vizinhança pytest (137 arquivos: Árvore, `app.js`, `tela-jogo.js`, peso, catraca)
  **2734 passed, 18 skipped**; trava anti-IA (`trava_padrao.py --base 5ec98991`) `arvore.css` 29 → 29.
- [x] `scripts/ux/checar-arvore.mjs` (servidor próprio na 8881, base `5ec98991` na 8882, conta nova a cada rodada):
  branch **102 OK, "Tudo certo"**, base 102 OK. As rodadas que caíram (nas duas) foram a intermitência conhecida do
  hub ficar na Mochila (captura `arvore-360x640.png` mostra a aba Mochila) com a máquina carregada pelo pytest.
- [x] Op push+pr atualizada na fila com o head entregue

## Entregue

Empurrada por SSH, sem merge. **PR em DRAFT: a mesa só mergeia depois do ok do Erick no chat sobre a amostra.**
Quando o 287 entrar na main, retargetar para `main`.

## Rebase pra main (27/12, após o ok do Erick)

- [x] Amostra aprovada pelo Erick em 27/12 02:19 ("A amostra tá certa, libera o merge do 288"); mapa em `[x]` (PR #645)
- [x] `rebase --onto` da main `9536ecdf` (o 287 entrou por squash no #637), só os 4 commits do 288, sem conflito;
  o diff contra a main tem só os 12 arquivos do 288 (pins `arvore.js` v=9→10 e `arvore.css` v=8→9)
- [x] Peso da 1ª tela: main 245 699 B (folga 61) → aqui 245 692 B (folga 68; o 288 tira 7 B)
- [x] Gates no head rebaseado (fora do tmpfs): `ruff check` limpo; `scripts/catraca.py` exit 0 (3 melhoraram,
  nenhuma piora); JS 488/488; vizinhança pytest (os mesmos 137 arquivos) **2734 passed, 18 skipped**
- [x] Push por SSH (main conferida de novo antes do push: `9536ecdf`) e op `merge-645-cartao288-medalhao` em
  `pronto_para_merge`. Sem merge: é do vigia

## Diagnóstico do CI vermelho (27/12, Sasa)

- [x] CI do head `34af7be2` (run 52065950912, 06:00Z, merge com a main `9536ecdf`): vermelhos `python 3.13` (passo
  pytest) e `testes de tela (paineis)` (passo "painel Aventuras (4.1)", 5 min); o "portão do CI" só agrega. A 3.12
  (g1 e g2) passou. Os logs pedem login (API 403), então a causa se buscou reproduzindo
- [x] Reprodução local no mesmo head, fora do tmpfs: `checar-aventuras` 345 OK (rc 0); suíte inteira 3.12 7093 passed
  (só o `test_carga` de tempo, padrão conhecido da máquina dividida); suíte inteira 3.13 com a receita do CI verde.
  Nada no diff do 288 toca o painel Aventuras: sem defeito reproduzível no código do 288
- [x] Achado real: depois do run, a main andou (`032b8ece` #646 e `57a8a88b` #638) e o PR ficou **em conflito** nos
  pins do `arvore.js` (v=10 aqui × v=11 do #646) em `app.js`, `tela-jogo.js` e `tests/test_arvore_cor_sangue.py`
- [x] Correção: a main entrou por merge (commits novos em cima, sem reescrever os da Conta 3): `a0965be3` (pin do
  `arvore.js` em **v=12**, os dois lados mudaram o arquivo; `arvore.css` segue v=9) e `538a0e6a` (#638, sem conflito)
- [x] Gates no merge final: `ruff check` limpo; `catraca` exit 0; JS 485/485; peso da 1ª tela **245 730 B (folga 30)**;
  vizinhança (158 arquivos) **2538 passed**; `checar-aventuras` 345 OK, `checar-saguao-link` 99 OK,
  `checar-herois-tecnicas` 108 OK (no merge com `032b8ece`)
- [ ] CI do head novo verde → merge pelo vigia (PR segue draft)

## Divergências e observações

1. **Halo do aceso tirado dos nós com pintura.** O 268 manteve o `.arv-brilho` (disco na cor da Via a 22%, raio r+11)
   como "estado, não borda". Na tela ele é mais um círculo em volta do medalhão, e o pedido é "sem disco, sem anel e
   sem máscara em volta". O aceso continua legível pela arte em opacidade cheia (disponível 0,82, travado 0,5) e pelo
   fio aceso. Se o Erick quiser o halo de volta, é uma linha de CSS.
2. **As gemas passam da pedra e ficam inteiras.** "Recortado pela borda de pedra" ao pé da letra cortaria as 4 gemas
   ao meio. O recorte é a pedra + a ponta de cada gema (um triângulo); ao lado das gemas pode sobrar um fio de 1–2 px
   do fundo da pintura, que só aparece de muito perto.
3. **O anel da seleção e do foco continua**, por fora das gemas (cartão 268): é retorno do toque e do teclado, não
   moldura. Aparece só com o nó escolhido, no caminho tocado e no foco.
4. Não é ícone transparente: a arte segue a mesma (RGB, sem mexer em nenhum `.webp`). Só a interface mudou onde recorta.
