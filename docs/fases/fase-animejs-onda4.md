# Fase — Anime.js, Onda 4: mapa/névoa, Árvore e Mesa Viva

Plano de Animação, itens 5, 6 e 7 (ordem do Erick, 25/12 18:41), e a pendência nº 4 da Onda 3 (narração da mesa em
grupo). Branch `caju/animejs-onda4-mapa-arvore-mesa`, empilhada sobre `caju/animejs-onda3-narracao` (head `f040eab0`).
A mesa publica (sem push, PR nem merge daqui).

Documentos que mandam: `brief-sasa-onda4-mapa-arvore-mesa.md`, `plano-animacao.md` (as 7 leis),
`animejs-onda3-resultado.md`. O ajudante `window.rpgAnimar` (`static/animar.js`, fora da primeira tela) é a única porta
de animação: a Onda 4 entra nele, sem motor novo.

## Escopo

5. **Mapa e névoa** (`static/mapa.js`, a cada desenho): o ajudante lembra o último estado de cada mapa que esteve à
   vista; o ponto que saiu da névoa desde então (ou a clareira nova de revelação) é a descoberta: um tufo de bruma da
   cor do véu se desfaz por cima da clareira (opacity + scale) e o ponto novo acende (opacity + scale). A clareira de
   verdade (máscara do véu) e o ponto já estão no estado final desde o primeiro quadro: a bruma é uma camada temporária
   por cima, `aria-hidden`, que sai no fim. No computador acontece no mapa ao lado, logo depois do turno; no celular,
   onde a miniatura fica abaixo da dobra durante o turno, quando o jogador abre o mapa (tela cheia). Mapa fora da tela
   (escondido ou abaixo da dobra) e a prévia parada de Aventuras não animam nem gastam a descoberta.
6. **Árvore de Habilidades** (`static/arvore.js`, baixado sob demanda): ao aprender um nó, uma luz percorre só o ramo
   tocado — os fios do selo da Via até o nó, em ordem — e o nó desbloqueado assenta (opacity + scale). A luz são cópias
   dos fios numa camada de efeito, por cima dos fios reais (que já estão acesos no estado do servidor).
7. **Mesa Viva** (`static/grupo.js`): a carta de quem a mesa espera (aceito, sem ação pronta, vivo, com turnos; fora da
   narração) ganha a borda de vez (estado, CSS, vale com movimento reduzido). Quando a vez muda (alguém fica pronto, a
   rodada nova abre), a borda da carta passa da cor de antes à de agora (só `border-color`) e o lacre de quem ficou
   pronto surge por opacity.
4b. **Narração da mesa em grupo** (pendência nº 4 da Onda 3): a cena do narrador na crônica da mesa se revela frase a
   frase pelo mesmo `rpgAnimar.revelar` (só opacity, toque/tecla pula). Duelo segue fora (pendência nomeada).

## Leis aplicadas

- Estado primeiro: todo estado final está no DOM/CSS sem a animação; a animação só parte de um "from" e reverte.
- Só transform/opacity (no item 7, borda/opacidade). Nada de layout, blur ou sombra animados.
- Toque (e tecla) pula: o ajudante já encerra tudo no `pointerdown`/`keydown`.
- `prefers-reduced-motion`: o ajudante não anima nada (e o mapa também respeita o `data-movimento="reduzido"`).
- Sem loop: cada movimento acontece uma vez, em resposta a uma mudança do servidor.
- Peso: os ganchos na primeira tela (`mapa.js`, `grupo.js`, CSS da vez) são pagos com enxugamento de CSS morto da
  própria primeira tela. Saldo líquido ≤ 0.

## Divergências do plano (nomeadas)

1. **Mapa: a descoberta é "desde a última vez que o mapa esteve à vista"**, não "entre dois desenhos". No celular a
   miniatura do mapa fica abaixo da dobra durante o turno; animar ali seria animar no escuro. O ajudante guarda o
   último estado visto (por mapa, só na memória da página: recarregar zera, e a primeira vista depois não anima).
2. **Mesa Viva: "quem está na vez" = quem a mesa espera.** A mesa em grupo não tem turno individual (todos escrevem e
   marcam pronto na mesma rodada; a ordem de combate é fixa por assento). A vez é de quem está aceito, sem ação pronta,
   com turnos e de pé, fora da narração — a mesma regra do "Faltam:" (agora uma função só, `falta`). A borda da vez é
   dourada (`--ouro`); a sua carta segue com 2 px.
3. **Enxugamento** de CSS morto da primeira tela para pagar os ganchos (lista no commit `a1f3e5f8`). Três trechos de
   CSS morto ficam porque testes fixam o texto deles (`test_design_d2`, `test_ux5_celular`): não mexi em teste.
4. **Achados da prova real** (corrigidos no código, com teste): (a) o ajudante `animar.js` chega depois do primeiro
   desenho do mapa, então a base da comparação vem do próprio `mapa.js` (`inst.antes`) e não só da memória do ajudante
   (`38a3da2d`); (b) o turno redesenha o mapa 2× em sequência: a descoberta tem relógio próprio e o redesenho no meio
   continua de onde estava (`seek`), sem recomeçar nem perder (`38a3da2d`); (c) "à vista" = o mapa cruza a tela
   (`getBoundingClientRect`), não só "não está escondido": a miniatura abaixo da dobra no 360×640 gastava a descoberta
   antes do jogador abrir o mapa (`414917fa`).
5. **Duelo** segue fora da revelação da narração (pendência da Onda 3 que continua): o duelo tem desenho próprio da
   narração e não é Mesa Viva.

## Checkpoint

- [x] Documento da fase
- [x] Peso da base medido: **245.740 B = 239,98 KB gzip** (head da Onda 3, `f040eab0`; teto 245.760, folga 20 B). CSS tardio: 9.968 B (teto 10.240).
- [x] Enxugamento (CSS morto da primeira tela): `a1f3e5f8` + gravura.css em `952ee676`. Primeira tela 245.740 → 245.097 B (−643) antes dos ganchos; CSS tardio 9.968 → 9.863 B (−105).
- [x] Item 5 — mapa/névoa: `rpgAnimar.descobrir` + gancho no `desenhar` do `mapa.js` (`952ee676`, `c76eef05`)
- [x] Item 6 — Árvore: `rpgAnimar.acenderRamo` + `Teia.acenderRamo` no Aprender, `.arv-fio-luz` no arvore.css (`952ee676`)
- [x] Item 7 — Mesa Viva: `.grupo-heroi.vez` (CSS) + `rpgAnimar.vez`; 4b: `revelarCena` no grupo.js (`952ee676`)
- [x] Testes focados `tests/js/onda4-mapa-arvore-mesa.test.mjs` 19/19; suíte JS **447/447** (head `414917fa`)
- [x] `ruff check .` limpo; `python scripts/catraca.py` exit 0 (54 acima de 12, mypy 0) no head `414917fa`
- [x] pytest da vizinhança (70 arquivos que citam os estáticos mexidos): **680 passed**; `test_peso_do_front` 4/4
- [x] Peso no head `414917fa`: primeira tela **245.310 B** (−430 B contra a base 245.740; teto 245.760, folga 450 B).
  CSS tardio **9.863 B** (−105; teto 10.240). Saldo líquido **≤ 0** ✔
- [x] Prova nas 3 telas (servidor real, modo falso, banco novo por tela): 360×640 **40/40**, 412×892 **40/40**,
  1366×768 **40/40** — mapa, Árvore e mesa, cada um com movimento, toque que pula e movimento reduzido
  (logs e quadros em `animejs-onda4-provas/`, fora do repo)
- [x] Op `push-pr-animejs-onda4` (push+pr) na fila da mesa, base `caju/animejs-onda3-narracao` (Onda 3 ainda não
  publicada); relatório `animejs-onda4-resultado.md`
