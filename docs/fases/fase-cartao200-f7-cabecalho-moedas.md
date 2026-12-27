# Cartão 200 · F7: cabeçalho e moedas (R11, R12, R19, R20, R15 do mapa da varredura, cartão 272)

**Conta 3** · base `896c1a2a` · branch `caju/cartao200-f7-cabecalho-moedas` · 26/12/2026
Arquivos: `static/index.html` (diálogo da Loja), `static/ux.css` (linhas ~728 e ~1557–1690; a F1 mexe em ~2956, longe).

## Checkpoint

- [x] Documento da fase.
- [x] **R11** cada "?" mostra a arte da moeda que explica (a mesma do saldo do topo, pela mesma variável
  `--moeda-arte`: a URL de cada moeda segue declarada uma vez só). Continuam dois botões, 49×44 px.
- [x] **R12** a explicação abre depois das abas, sem borda própria (filete embaixo): as abas não descem mais
  (360: abas em y=168 antes e depois de tocar no "?"; antes desciam ~190 px).
- [x] **R19** "◆" em recuo pendente, sem o marcador nativo junto (antes lia "◆Concluindo").
- [x] **R20** a Loja abre com o foco no título (`tabindex="-1" autofocus`), na cidade e em janela; antes caía no
  primeiro "?" com o anel dourado. A tela de entrada (sem login) não perde o foco para ele.
- [x] **R15** com a Loja aberta, em qualquer modo, o "Licença SRD" do rodapé some (antes só na cidade).
- [x] Testes: 1054 (95 arquivos que leem `index.html`/`ux.css` + peso) verdes; trava anti-IA `ux.css` 0 → 0;
  `checar-loja-respiro` 83 OK, `checar-loja-nav` 281 OK, `checar-hud` 122 OK; primeira tela 245 453 B.
- [x] Prints e medidas (cidade, cidade com a explicação aberta, janela em missão; 3 réguas): `cartao200-tmp/f7-depois/`.

## Divergência nomeada

`tests/test_saldo_moeda.py` fixava a linha exata da variável da arte de cada moeda. A linha ganhou o seletor do "?"
(`.loja-moeda-ajuda[data-explica=…]`) e a fixação acompanhou; a regra que o teste protege (a URL de cada moeda
declarada uma vez só no CSS) continua conferida e passando.

## Rebase sobre a main 50535759 (26/12, Conta 3)

- [x] `static/index.html` e `static/ux.css` juntaram sem conflito com a F1 (#623, Loja em tela cheia também em
  missão/duelo); as linhas +/− da F7 contra a main são idênticas às do head original 4b3d5e98. A regra R15
  (crédito do rodapé some com a Loja aberta em qualquer modo) continua coerente com a F1.
- [x] Conflito só em `docs/mapa-do-que-falta.md`: união; a linha da F7 cita o PR #630.
- [x] Python que lê o cabeçalho/moedas/`ux.css` (43 arquivos) 365/365; JS 473/473; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: publicado por SSH em 26/12 depois da reinicialização da VM; o resultado fica na op
  de merge da fila.

## Segundo rebase, sobre a main 9d8d3803 (26/12, Conta 3)

- [x] Com o #625 (F2) e o #632 (273) na main, o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (cada fase
  da Loja põe a sua linha logo abaixo da F2). União; o código juntou sem conflito.
- [x] Python que lê a Loja/`ux.css`/`gravura.css` (93 arquivos) 1234/1234; JS 478/478; `ruff check` limpo; catraca rc=0.
- [ ] CI do head novo: resultado na op de merge da fila.

## Terceiro rebase, sobre a main d8395308 (27/12, Conta 3)

- [x] O #626 (F4) entrou e o PR voltou a conflitar só em `docs/mapa-do-que-falta.md` (linha da F4 no mesmo ponto).
  União, F4 antes da F7. O #626 só mexeu em `static/gravura.css`; a F7 mexe em `static/index.html`, `static/ux.css` e
  `tests/test_saldo_moeda.py`: nenhum arquivo de código em comum. Diff contra a main igual ao original (5 arquivos).
- [x] Python que lê a Loja/`ux.css`/`gravura.css`/Diamantes + peso (111 arquivos) 1395 ok + 1 skip; JS 478/478;
  `ruff check` limpo; catraca rc=0.
- [x] Primeira tela: 245 582 B (main 245 512 B; folga 178 B). A família inteira junta (F5+F6+F7+F8 sobre a main) dá
  245 748 B, folga de 12 B.
- [ ] CI do head novo: resultado na op de merge da fila.
