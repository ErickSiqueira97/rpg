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
