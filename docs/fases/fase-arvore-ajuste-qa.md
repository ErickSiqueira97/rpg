# Árvore de Habilidades — ajuste do QA do Erick em produção (22/12, prints sobre o #418)

Documento vivo da frente (fonte da verdade). Branch local `caju/arvore-ajuste-qa`, nascida da `main` em `e880623`
(#421). Sem push e sem PR nesta frente: a publicação é da mesa.

## Pedidos (palavras do Erick, 22/12)

1. "ELA NÃO NASCEU CENTRALIZADA" — abrir centrada no começo da Via do herói (nós do círculo inicial), nas duas telas
   e nas três vistas; o checador mede a posição do começo na tela.
2. "A CAIXA DE TEXTO TEM QUE SEGUIR A PALETA, ELA ESTÁ BRANCA" — o painel da técnica sai do creme.
3. "AS VIAS FICAM PRIMEIRO COM OS ÍCONES PERTO DO PERSONAGEM, NÃO NO FINAL" — selo da Via no começo do galho.
4. "ESTÁ SEM FOTO DO PERSONAGEM NO CENTRO" — o medalhão "GUILDA" vira a foto do herói ativo (reserva: inicial).
5. Paisagem no celular: teia na largura toda, controles numa faixa fina no topo, painel por cima.
6. Tirar os filtros (chips de Via, chips de galho, busca) das duas telas, com o JS/CSS morto.
7. Painel só no toque, deslizando da lateral com animação, recolhendo ao fechar.
8. Plugar os 10 emblemas ilustrados das Vias (WebP do jogo, reserva desenhada se a imagem falhar).
9. Dons do herói visíveis (Erick aprovou às 19:00, relato do Wendel com "Golpe Pleno"): as habilidades
   (`app/engine/habilidades.py`, `sheet["habilidades"]`, sem PE) aparecem como selos fixos em volta da foto, só leitura,
   e abrem o mesmo pergaminho (nome, origem, `regra`, `comoUsar`, sem Aprender nem custo); na missão, listadas com o
   mesmo detalhe. Motor intocado.
- Conferência: no computador, Heróis→Técnicas apareceu embutida (sem tela cheia).
- Especificação do pergaminho (Caju, aprovada): teia = tela; tocar no nó acende o nó e o caminho até ele e desenrola
  o pergaminho escuro; fechar por ×, ESC ou toque fora; a vista desliza para o nó não ficar atrás dele; trocar de nó
  troca o conteúdo com animação curta.

## Plano

- [x] 1. Doc da fase (este arquivo). `531088b`
- [x] 2. Emblemas: WebP 256×256 em `static/img/vias/`, registro no `LICENSES-ASSETS.md`.
- [x] 3. Servidor: o estado da Árvore traz o herói (`heroi`: nome, retrato, raça, corpo) para a foto do centro.
- [x] 4. `arvore.js`/`arvore.css`: sem filtros; faixa fina; teia em tela inteira; selos no começo dos galhos com
      emblema; foto no centro; pergaminho lateral animado; caminho aceso até o nó; vista que desvia do pergaminho.
- [x] 5. Conferência do computador (tela cheia nas duas telas) e correção do que faltar.
- [x] 6b. Item 9 — dons do herói: `dons` no estado da Árvore e no `/tecnicas`; selos em volta da foto; pergaminho do
      dom; botão "Dons" na faixa com a lista (missão e herói); lista na reserva sem flag.
- [x] 6. Checadores: `checar-arvore-responsiva` (centragem medida, paleta, foto, selos/emblemas, peso), `checar-arvore`
      e `checar-herois-tecnicas` sem os filtros.
- [x] 7. pytest focado + `test_csp_estilo`, `ruff`, `python scripts/catraca.py`; RESUMO.

## Andamento

(cada passo concluído entra aqui com o commit)

- `98ed705` emblemas WebP 256 (10 Vias, 8–13 KB cada).
- `5ec440e` servidor: `heroi` no estado (teste em `test_arvore_tela.py`).
- `d732973` app.js: tela cheia no computador nunca embutida + ESC do pergaminho respeitado.
- `dc9198e` arvore.js/css: itens 1–8 (sem filtros, faixa fina, foto, selos no começo com emblema, pergaminho).
- `555cd19` checador responsivo. 1ª rodada: 371 OK, 2 falhas no herói/computador — o checador apertava um ESC só com
  o pergaminho aberto (pela especificação, o 1º ESC recolhe o pergaminho). Checador corrigido para provar os 2 passos.
- `ebebf95` servidor: `dons` (= `habilidades.publicas`) no estado da Árvore e no `/tecnicas`; teste com o Golpe Pleno.
- `ac29cd4` teia: selos dos dons em volta da foto, pergaminho do dom, botão "Dons do herói" com a lista; lista na
  reserva sem flag (`tela-jogo.js`); "Refazer" volta a ter toque de 44 px (a faixa fina o tinha deixado com 36 px).
- `6008e52` versões: `app.js?v=119` (pin do teste acompanha), `tela-jogo.js?v=3`, `grupo-ferramentas.js?v=8`.
- `74a6651` checadores: responsivo com os dons; `checar-arvore` sem busca/chips (Enter no nó); Heróis e Técnicas
  (CI) prova "teia cobre a janela, sem filtros" no lugar de "filtros inteiros"; semente com o Golpe Pleno.

## RESUMO (fechamento, 22/12)

Branch local `caju/arvore-ajuste-qa` (sem push, sem PR: a mesa publica). Base `e880623` (#421).

| Item | O que foi feito |
|---|---|
| 1. Centralizada | A vista nasce no meio dos nós do círculo inicial da Via do herói (centro geométrico dos nós, não da caixa com rótulos); refeita quando o palco muda de tamanho sem o jogador ter mexido. O checador MEDE: 0 px, 0 px do meio do palco nas 2 telas × 360×640, 412×892 (em pé e virado), paisagem e 1366×768. |
| 2. Paleta | Pergaminho escuro (sépia/couro com bordas de ouro, rolos dourados), texto claro, acentos da Via. Checador mede a luminância do fundo (< 0,20) e do texto (> 0,60). |
| 3. Selos no começo | Selo de cada Via no começo do galho, entre a foto e o 1º anel; as raízes saem do selo. Checador: cada selo mais perto do centro que qualquer nó da Via. |
| 4. Foto no centro | Medalhão "GUILDA" virou a foto do herói (envio dele → gravura da raça → inicial), aro de ouro, acompanha a troca de foto (evento `rpg-retrato`). Servidor manda `heroi` no estado. |
| 5. Paisagem | Faixa fina no topo (≤ 60 px: título, Pontos/Círculo/PE/Runas, Refazer, ×); teia de borda a borda até o pé; pergaminho por cima. |
| 6. Sem filtros | Chips de Via, de galho e busca removidos das duas telas, com o JS/CSS morto. Checadores atualizados (exigência nova: nenhum filtro). |
| 7. Pergaminho no toque | Fechado por padrão; desliza da lateral (de baixo no celular em pé) com animação; × / ESC / toque fora recolhem; trocar de nó troca o conteúdo sem fechar; a vista desliza para o nó não ficar atrás; caminho até o nó aceso. |
| 8. Emblemas | 10 WebP 256×256 (8–13 KB) em `static/img/vias/`; reserva desenhada se a imagem falhar; "Qualquer Via" sem emblema. Peso servido da Árvore: 137 KB (emblemas 112 KB). |
| 9. Dons | Habilidades sem PE como selos em volta da foto (só leitura), pergaminho com nome, origem, o que faz, como usar, sem Aprender nem custo; botão "Dons do herói" lista todos (herói e missão); lista também na reserva sem flag. Motor intocado. Caso do Wendel (Golpe Pleno) provado no checador nas 10 vistas. |
| Conferência desktop | Achado: dois caminhos deixavam a Árvore EMBUTIDA no computador — (a) outra tela tomava o lugar por código com a Árvore aberta e Técnicas ficava escolhida por baixo; (b) Técnicas tocada antes do `/api/saude` ligar a flag. Corrigido nos dois (`static/app.js`); checador `semEmbutir` prova. |

Provas (local, 22/12):
- `checar-arvore-responsiva`: **429/429** (10 vistas + não roubar + nunca embutida).
- `checar-arvore`: **93/93**. `checar-herois-tecnicas` (CI): **65/65**. `checar-ci` com axe (CI): **239/239** (o aviso
  "já não aparece, tire de docs/acessibilidade.json" é da base antiga de contraste, de fora desta frente).
- pytest focado (Árvore, técnicas, tela de jogo, CSP, cota de estáticos, retrato, pins): **363 passed, 3 skipped**.
- `ruff check .`: limpo. `python scripts/catraca.py`: rc 0.

Divergências do plano (para o corpo do PR):
- `/api/personagens/{id}/tecnicas` com a flag DESLIGADA ganhou a chave `dons`. O teste
  `test_flag_desligada_rotas_nao_existem_e_saude_e_tecnicas_iguais` continua exigindo as técnicas idênticas às de antes
  e nada da Árvore (`arvore`, `heroi`); só aceita a chave nova `dons`, conferida contra `habilidades.publicas`.
- Checadores mudaram de exigência (não enfraqueceram): saldo da faixa "5/8" (antes "5 de 8"); o 1º ESC com o
  pergaminho aberto recolhe só ele e o 2º fecha a tela cheia; Heróis e Técnicas troca "filtros inteiros" por "teia
  cobre a janela, sem filtros"; `checar-arvore` abre nós por Enter no lugar da busca.
- O botão "Dons do herói" fica flutuando no canto de baixo à direita da teia (a faixa de 360 px não comportava mais
  um botão); no celular estreito a legenda "Arraste…" cede o lugar.
- `docs/mapa-do-que-falta.md` não tem item da Árvore para marcar.

O que fica: prova em aparelho real (giro físico e Safari) — o Chromium do checador simula; escolha de gravura de cada
dom é por regra simples (reação, cura, campanha, corpo/arma, estrela) e pode ganhar arte própria depois.

## Checkpoint — atualização contra a main cfc57f97 (23/12, frente Sasa)

Merge (sem rebase: a branch já é publicada e usa merges) da main `cfc57f97` (#401 Krampus, #449 sugestão de um
clique, #444, #417, #447, #380, #437, #446, #440, #445, #442) sobre o head `c8f26c9f`. Conflitos (2), os dois lados
preservados:
- `scripts/ux/checar-arvore-responsiva.mjs` (cabeçalho): fica a descrição do QA (itens a–g, dons); a receita fica na
  ordem da main/#417 (`PORT=8765 CADASTRO_MAX_POR_IP=100`) — o teto de cadastros já estava do lado da Árvore.
- `static/grupo.js` (`ferramentas()`): `ligar()` com os ganchos do #449 (`enviarAcao`, `enviando`, `estadoDoPronto`) e
  o import `grupo-ferramentas.js?v=8` da Árvore.
- Versões `?v=`: os dois lados subiram `app.js` 119→120; não precisa subir de novo — o servidor troca o `?v=` pelo hash
  do conteúdo (`app/estaticos.py`, `tests/test_cota_estaticos.py`).

Provas (local, 23/12, head do merge):
- pytest focado (Árvore, técnicas, grupo, retrato, cota de estáticos + os 14 testes Python que a main mexeu):
  **408 passed**. `node --test tests/js/*.test.mjs`: **329/329**.
- `ruff check .`: limpo. `python scripts/catraca.py`: rc 0.
- `checar-arvore-responsiva`: **429/429**.
- `checar-arvore`: **93/93 em 2 de 4 rodadas**; nas outras 2 cai no passo do respec (360×640), em
  `(await botao.boundingBox()).height` com `boundingBox()` nulo (o botão `.arv-refazer` existe, mas o handle sai sem
  caixa). **Já acontece no head antigo `c8f26c9f`** (1 de 1 rodada), então não veio do merge. Sonda isolada no mesmo
  servidor acha o botão inteiro (79×44 px). Suspeita: a teia do hub se redesenha entre o `p.$` e o `boundingBox()`
  (handle solto). Fica para quem cuida do checador — não mexido aqui.
