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
- [x] L1: `#loja-dialog > .loja-painel { margin-inline: 0; padding-inline: var(--loja-respiro) }` no `ux.css`.
  Vale nos dois modos: a Loja-janela do celular tinha o mesmo recuo duplo (título a 16 px, conteúdo a 32 px).
- [x] L3: `#loja-dialog:not([data-modo="tela"])[open]` em tela cheia acima de 40rem; saiu a regra
  `dialog#loja-dialog { width: min(66rem, …) }`, que ficou sem efeito.
- [x] Prints antes/depois (cidade nas 3 réguas + janela em missão e em duelo nas 3 réguas):
  `~/workspace/orquestracao-claude/cartao200-tmp/f1-antes/` e `f1-depois/` (script `cartao200-ferr/f1.mjs`).
- [x] `checar-loja-nav.mjs` 281 OK; `checar-loja-respiro.mjs` verde (uma rodada caiu na corrida R21, ver abaixo).
- [x] 353 testes (todos os que leem o `ux.css` + `test_loja_tela` + `test_peso_do_front`); trava anti-IA igual (0 → 0);
  primeira tela 245 372 B (folga 388 B).

## Medidas (borda esquerda do título / das abas / do 1º elemento do conteúdo, em px)

| Vista | Antes | Depois |
|---|---|---|
| 360×640 cidade | 16 / 16 / **32** | 16 / 16 / 16 |
| 412×892 cidade | 16 / 16 / **32** | 16 / 16 / 16 |
| 1366×768 cidade | 23 / 23 / 23 | igual |
| 360 e 412, janela (missão/duelo) | 16 / 16 / **32** | 16 / 16 / 16 |
| 1366×768, janela (missão/duelo) | caixa 155→1211 × 32→736 | tela inteira 0→1366 × 0→768, recuo 24 |

## R21 (só investigação)

`mostrarJogador` (`static/app.js:1314`) mostra o `#abrir-loja` do topo antes de o lobby aparecer, e
`abrirJanelaLoja` decide o modo por `!lobbyEl.hidden` no instante do clique. Quem toca nas moedas do topo
durante o carregamento cai na Loja-janela com o aviso "Você está numa aventura" e só Visuais/Diamantes. O
`checar-loja-respiro.mjs` clica 1,5 s depois do `goto` e às vezes cai nesse estado (aviso entre cabeçalho e
abas = FALHA intermitente; essa lógica é a mesma da base, a F1 não toca no JS). A correção mexe no fluxo de carregamento e passa de uma linha:
**nota para a mesa**, não corrigido aqui.

Corrigido depois, no cartão 272 (`docs/fases/fase-cartao272-loja-tela-cheia.md`): o pedido de Loja espera o saguão abrir.
