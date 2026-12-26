# Cartão 200 · F1: a Loja em tela cheia (L1 + L3 do mapa da varredura, cartão 272)

**Conta 3** · base `896c1a2a` · branch `caju/cartao200-f1-loja-tela-cheia` · 26/12/2026

Fonte: `varredura-loja-mapa.md` (cartão 272), itens L1 e L3. Nota do Erick (26/12 ~12:03): *"na loja ele
ainda não aparece em tela cheia"*.

## Escopo

- **L1 (celular, Loja da cidade):** a margem do `.loja-painel` vem dobrada (16 px do `body` + 16 px da regra da
  Loja-janela do `gravura.css`). Zerar a `margin-inline` do painel no bloco `data-modo="tela"` do `ux.css`:
  busca, filtros e grade passam a começar no mesmo recuo do título e das abas.
- **L3 (computador e tablet, Loja-janela em missão ou duelo):** a caixa de 1056×704 centrada vira tela cheia,
  como já é no celular; cabeçalho fixo, o painel rola por dentro.

Fora do escopo (decisão do Erick): L2 (teto de 1600 px do lobby) e L4 (Visuais em 4 colunas).

## Checkpoint

- [x] Documento da fase aberto.
- [ ] L1: zeramento da margem do painel no modo tela.
- [ ] L3: Loja-janela em tela cheia acima de 40rem.
- [ ] Prints antes/depois: 360×640, 412×892, 1366×768 (cidade) + Loja-janela em missão e em duelo no computador.
- [ ] Checadores `checar-loja-respiro.mjs` e `checar-loja-nav.mjs` verdes.
- [ ] Testes focados + peso da primeira tela.
