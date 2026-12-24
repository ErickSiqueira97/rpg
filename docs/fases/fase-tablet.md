# Fase: o jogo no tablet (item 20 do testador Samuel)

Base `main` `cfc57f9`. As telas eram conferidas em 360/412 e no computador; no tablet ninguém tinha olhado.
Regra da frente: só estouro, corte e toque, com o sistema responsivo que já existe. Nenhum layout novo de tablet.

## Como foi medido

`scripts/ux/checar-tablet.mjs` percorre lobby, herói (mochila e ficha), Árvore, Aventuras, Loja (7 abas), rankings,
perfil, duelos, treino e missão (cena, combate, menu, mochila, diário, mapa e Loja) em 768×1024 e 1024×768 com toque, e
em 360×640, 412×892 e 1366×768. Em cada tela: vazamento para o lado, rótulo cortado, toque < 44 px, botão coberto e
texto < 12 px. As capturas foram olhadas uma a uma. Contra a `main`, o mesmo checador acusa as quebras abaixo.

## Inventário

| Tela | Vista | Problema | Destino |
|---|---|---|---|
| Lobby (todas as abas) | em pé | "Loja" sozinha numa 2ª linha da navegação | corrigido |
| Ficha do herói | as duas | "Retrato e corpo" com 40 px de toque | corrigido |
| Árvore | as duas | chips de galho com 38 px de toque | corrigido |
| Missão, combate | em pé | a narração guardava 45% da altura; objetivo e abas (Mapa, Mochila...) saíam de vista | corrigido |
| Missão, painel | deitado | aba "Diário" caía para uma 2ª linha | corrigido |
| Mapa em tela cheia | em pé | a carta ficava com 58% da largura e um terço da altura | corrigido (carta em cima, painel embaixo) |
| Loja | em pé | "Equipamentos" vazava da própria aba e encostava na vizinha | corrigido |
| Loja, Equipamentos | as duas | filtros com 37 px de toque | corrigido |
| Loja, Equipamentos | deitado | selo do conjunto cortado ("Brigada do Fo…") | corrigido |
| Loja e Bestiário | as duas | "Regras: SRD" e "Coleção e prêmios" com 40 px de toque | corrigido |
| Duelos e treino | as duas | chip "5" com 37 px de largura | corrigido |
| Duelos | as duas | "Entrar na fila" e "Ver painel de rankings" colados, sem vão | corrigido |
| Treino (luta), perfil, rankings | as duas | nada quebrado (o perfil só tinha o toque do Bestiário, acima) | — |

## Para a mesa decidir (não forçado aqui)

1. **Duelos longo:** 2,2 telas em pé e 1,95 deitado, com três artes grandes empilhadas. O computador usa 3 colunas e o
   celular, abas por modo; o tablet não tem nem um nem outro.
2. **Mochila do herói em pé:** a coluna da direita só tem o aviso "Escolha um espaço..." e fica vazia ao lado do boneco.
3. **Mapa em pé:** a carta é deitada (10:7), então ainda sobra cerca de um terço da tela embaixo.
4. **Aventuras › Para jogar:** antes de escolher o rank, dois terços da tela ficam vazios.
5. **HUD da missão deitado:** o voltar e o ⋯ ficam a ~150 px das bordas, porque o HUD é preso em 760 px (HUD-04 aprovado);
   longe dos polegares de quem segura o tablet pelos lados.
6. **Ficha em pé:** os 6 atributos quebram em 5 + 1.
7. **Loja, Visuais:** as 8 sub-abas ocupam 2 linhas em pé (já registrado em `fase-loja-respiro.md`).

Fora do tablet, achados iguais na `main` e não mexidos:

- Celular: chips de galho da Árvore (38 px), filtros da Loja (37 px) e bolinhas do carrossel dos rankings (23–30 px)
  abaixo dos 44 px; em 360, dois rótulos do boneco na missão com reticências. O checador avisa, sem reprovar.
- Árvore: o × de fechar encosta 1,6 px no canto de um chip de Via, em 1366 e no tablet (2 falhas do
  `checar-arvore-responsiva` já na `main`).
- `checar-paineis`, `checar-jogo` e `checar-ux5-layout` já não passam na `main` (seletores do topo antigo).

## Onde está

- `static/ux.css`, última seção ("Tablet"): faixas de 40,01rem a 60/64/70rem e `pointer: coarse` para o toque. O celular
  em pé (≤ 40rem) e o computador de 1120 px para cima não recebem nenhuma regra. `ux.css` v22 nas 4 páginas.
- As vistas de tablet entraram em `checar-hud-missao`, `-mapa`, `-loja-nav`, `-loja-diamantes`, `-treino`,
  `-herois-tecnicas`, `-duelo-cabecalho` e `-combate-celular`. No `-mapa`, o mapa embutido passou a ser cobrado de 960 px
  para cima, onde o painel fica à vista.
- `checar-treino`: três esperas corrigidas (clique em "Treinar" perdido logo após a carga, "Reiniciar" na rodada 1, luta
  que acaba na primeira carta). Falhava de vez em quando também na `main`; nenhuma asserção mudou.

## Limite da prova

Chromium emulando toque e tamanho, sem iPad nem Android de verdade.
