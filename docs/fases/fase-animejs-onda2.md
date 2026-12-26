# Fase — Anime.js, Onda 2: rolagem do dado em tela cheia (cartão 104)

Item 3 do Plano de Animação (Erick, 25/12 18:41). Branch `caju/animejs-onda2-rolagem`, empilhada sobre
`caju/animejs-onda1-recompensas` (head `3c76f8b1`, já rebaseada sobre a main `87acbda8`). A mesa publica (sem push, PR
nem merge daqui; a op `push+pr` vai para a fila de publicação).

Documentos que mandam: `brief-animejs-onda2.md`, `plano-animacao.md` (as 7 leis) e as fases do PR 1 e da Onda 1. O
ajudante `window.rpgAnimar` (`static/animar.js`) é a única porta de animação.

## O que entra

A rolagem do dado toma a tela inteira: o dado **do próprio jogo** (a mesma mesa 3D, ou o recuo 2D sem WebGL, com o
tabuleiro, a aparência e a animação que o jogador escolheu) ampliado, tela limpa e sem botões enquanto os dados rolam.

- **Rolagem comum:** o dado gira, assenta e o valor final do servidor aparece (o destaque de sempre), sem cerimônia extra.
- **Crítico (20 natural do seu d20):** anel dourado ao redor do dado e brasas saindo dele. Confete não (decisão fechada).
- **Falha crítica (1 natural):** peso próprio — a tela escurece e a mesa cai seca, sem festa e sem brilho.

## Onde a rolagem vive (mapa)

- `static/mesa/mesa-jogo.js` (`jogarPedido`): a cena da rolagem, contada como sequência de passos na ordem do servidor
  (iniciativa, quem começa, a ação, a de cada inimigo). É o caminho único de **missão solo** (`app.js`), **mesa em grupo**
  (`grupo.js`) e **duelo** (`duelo-tela.js`): os três chamam `jogarPedido`. Plugar a tela cheia ali cobre os três; o
  duelo não é caminho separado (sem pendência).
- `abrirLanceAvulso` (dado de vida da subida de nível, `vida-nivel.js`) fica fora: já é um momento próprio, em folha.

## Decisões de desenho

- **Módulo próprio:** `static/rolagem-tela-cheia.js` (ES module, importado pelo `mesa-jogo.js`) e
  `static/rolagem-tela-cheia.css` (o módulo liga a folha ao ser importado: zero byte na primeira tela). No
  `mesa-jogo.js`, só os ganchos: abrir no lance, fechar antes de esperar clique e no fim, avisar o momento.
- **A tela cheia é a moldura da sequência, não outra sequência.** O palco (`.rtc-palco`, camada fixa) recebe a faixa do
  passo e a área da mesa que já existem (os mesmos nós, o mesmo canvas, a mesma mesa); a sequência de passos não muda.
  Ao fechar, os dois voltam ao lugar no cartão. O redimensionamento do canvas é o `ResizeObserver` que a mesa 3D já tem.
- **Quando abre e fecha:** abre na hora do lance (no Normal, depois do clique no "Lançar o d20"); fica aberta pelos passos
  automáticos seguintes (dano, ataque do inimigo, veredito da iniciativa); fecha antes de qualquer espera de clique (o
  botão de lançar vive no cartão, nunca no palco) e no fim da cena. Fechar é instantâneo: o estado volta inteiro.
- **Toque pula:** qualquer toque no palco (ou Enter/Espaço/Esc) é o mesmo "Pular" da barra: todos os passos se resolvem,
  os números são os mesmos, o palco fecha e o cartão fica com a lista completa. O toque também encerra o anel e as brasas
  (o ajudante encerra toda animação em curso no `pointerdown`).
- **Dado ampliado sem animar tamanho:** o tamanho grande é estado (o palco é a tela inteira; a câmera da mesa enquadra a
  bandeja no espaço novo). A entrada do palco é só `opacity` (véu) e `transform` (a mesa assenta de `scale(0.94)`).
- **Anel e brasas:** nós próprios do palco, centrados no dado em destaque (posição projetada pela mesa:
  `mesa.posicao()`, um gancho de leitura no `mesa.js`/`render3d.js`; sem ela, o centro da mesa). O estado final do CSS é o
  anel parado e as brasas invisíveis; a animação (uma `rpgAnimar.sequencia`) parte daí e o revert devolve esse estado.
  Sem sombra nem blur animados: o brilho do anel é fixo; só escala e opacidade se movem.
- **Falha crítica:** véu escuro (`opacity`) e a mesa caindo curta e seca (`translateY` com desaceleração dura, sem
  quique). O selo sóbrio "FALHA CRÍTICA" do destaque continua o mesmo.
- **Movimento reduzido:** o palco nem abre — a rolagem fica inline, exatamente como hoje (Lei 4).
- **Sem Anime.js (falhou a carga):** o palco abre igual (é estado), sem entrada; no crítico o anel aparece parado.
- **Sem loop:** nada repete; cada lance anima uma vez e para.
- **Folha ainda não chegou:** se a CSS do palco não carregou no primeiro lance, aquele lance fica inline (nunca palco
  sem estilo).

## Checkpoint (fonte da verdade)

- [x] Worktree e branch criados sobre `3c76f8b1`.
- [x] Mapa da rolagem e desenho (este documento).
- [x] Módulo `rolagem-tela-cheia.js` + CSS (`e32dd067`).
- [x] Ganchos no `mesa-jogo.js` e `mesa.posicao()`; versões `?v=` subidas (`34612f21`).
- [x] Teste novo `tests/js/rolagem-tela-cheia.test.mjs` verde (13/13). Retomada (sessão caiu no limite): o teste
  importava o módulo sem `?v=1` (duas instâncias no Node, a da mesa sem folha) e lia só o texto dos filhos do item;
  os dois alinhados ao real, nenhuma asserção afrouxada. O comentário do módulo deixou de citar a palavra proibida.
- [ ] Focados dos arquivos tocados + suíte JS da frente.
- [ ] Stylelint/trava sem piora; peso da primeira tela medido.
- [ ] Prova do movimento nas 3 telas (comum, crítico, falha, toque no meio, reduzido).
- [ ] Relatório e op `push+pr` na fila.
