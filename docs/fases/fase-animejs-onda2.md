# Fase — Anime.js, Onda 2: rolagem do dado em tela cheia (cartão 104)

Item 3 do Plano de Animação (Erick, 25/12 18:41). Branch `caju/animejs-onda2-rolagem`. Nasceu empilhada sobre
`caju/animejs-onda1-recompensas` (head `3c76f8b1`); a Onda 1 mergeou na main como #597 (squash `c5be3000`) e a branch
foi rebaseada sobre ela em 26/12 (sem conflito, mesmo diff). **Base do PR: `main`.** A mesa publica (sem push, PR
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
- [x] Suíte JS inteira `node --test tests/js/*.test.mjs`: 431/431. Pytest dos estáticos e pins (`test_convite_mesa`,
  `test_cota_estaticos`, `test_lore_em_partes`, `test_mesa_entrega`, `test_sala_fecha_pra_todos`,
  `test_um_natural_psiquico`): 68 passed.
- [x] Catraca anti-IA `--base 3c76f8b1`: `rolagem-tela-cheia.css` 5 → 0 (nasce no padrão; tokens locais `--rtc-*`).
  Peso da primeira tela (gzip, minificado): base 245.802 B → onda 245.800 B (**−2 B**). A base já está em 240,04 KB,
  acima do teto de 240 (`test_peso_do_front` falha igual na base; vem da main; é da frente da dieta). Sob demanda:
  `rolagem-tela-cheia.js` 1.749 B + `.css` 869 B; `mesa-jogo.js` +136 B, `mesa.js` +152 B, `render3d.js` +66 B.
- [~] Prova do movimento nas 3 telas (comum, crítico, falha, toque no meio, reduzido): roteiro
  `~/workspace/orquestracao-claude/animejs-onda2-provas/provas-onda2.mjs` (app real em modo falso, porta 8791, tela da
  missão, `jogarPedido` real com pedidos no formato do servidor e o d20 fixo). Prints por quadro congelado e câmera
  lenta 6× (timers e motor juntos): o Chromium por software desta máquina pinta a tela cheia de 1366 a ~280 ms por
  quadro (controle sem a onda: camada lisa animando transform, mesmo número), e o brilho das brasas dura menos que isso.
- [x] Prova do movimento concluída (26/12, pós-reboot, código idêntico ao de `cb898d26`): 360×640 e 412×892 com
  TUDO OK (25/25 cada); 1366×768 TUDO OK (25/25) no Chromium headless 1243. Com o headless padrão
  do playwright-core o `page.screenshot` do desktop travou 60 s três vezes sob carga 6–9 em 4 núcleos (outra sessão
  rodando checadores); falha do print, não da cena. Prints em `animejs-onda2-provas/movimento-retomada/`
  (+ `desktop-r4/`); a corrida das 03:34–03:40 (`movimento/`) também tinha dado TUDO OK nas 3 telas.
- [x] Rebase sobre a main `c5be3000` (Onda 1 mergeada). Gates de novo no head rebaseado: JS 431/431; pytest dos
  estáticos e pins + `test_peso_do_front` 72 passed; trava anti-IA `--base ssh/main` `rolagem-tela-cheia.css` 0 → 0;
  peso da primeira tela 245.665 B → 245.665 B (**0 B**; folga de 95 B sob o teto de 245.760 B; os `?v=` viram hash ao
  servir). `docs/mapa-do-que-falta.md` não tem item do Plano de Animação: nada a marcar.
- [x] Relatório (`animejs-onda2-resultado.md`) e op `push-pr-animejs-onda2` na fila, base `main`.
