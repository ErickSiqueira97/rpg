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
- [ ] 6b. Item 9 — dons do herói: `dons` no estado da Árvore e no `/tecnicas`; selos em volta da foto; pergaminho do
      dom; botão "Dons" na faixa com a lista (missão e herói); lista na reserva sem flag.
- [ ] 6. Checadores: `checar-arvore-responsiva` (centragem medida, paleta, foto, selos/emblemas, peso), `checar-arvore`
      e `checar-herois-tecnicas` sem os filtros.
- [ ] 7. pytest focado + `test_csp_estilo`, `ruff`, `python scripts/catraca.py`; RESUMO.

## Andamento

(cada passo concluído entra aqui com o commit)

- `98ed705` emblemas WebP 256 (10 Vias, 8–13 KB cada).
- `5ec440e` servidor: `heroi` no estado (teste em `test_arvore_tela.py`).
- `d732973` app.js: tela cheia no computador nunca embutida + ESC do pergaminho respeitado.
- `dc9198e` arvore.js/css: itens 1–8 (sem filtros, faixa fina, foto, selos no começo com emblema, pergaminho).
- `555cd19` checador responsivo. 1ª rodada: 371 OK, 2 falhas no herói/computador — o checador apertava um ESC só com
  o pergaminho aberto (pela especificação, o 1º ESC recolhe o pergaminho). Checador corrigido para provar os 2 passos.
- PRÓXIMO: item 9 (dons), depois rodar checadores + pytest + ruff + catraca e o RESUMO.
