# Cartão 272: a Loja na tela cheia (fecho da varredura)

Base `f37f6c4` (#794) · branch `claude/cartao272-loja-tela-cheia` · 31/12/2026

A varredura do cartão 272 virou as fases F1 a F8 do cartão 200 (`docs/fases/fase-cartao200-*.md`), todas na main.
Ficaram de fora L2 (teto de 1600 px do saguão) e L4 (Visuais em 4 colunas), por decisão do Erick, e o R21, que a F1
deixou como nota para a mesa. Esta fase fecha o R21 e trava em CI o que a varredura consertou.

## Escopo

- **R21:** as moedas do topo (`#abrir-loja`) aparecem em `mostrarJogador`, antes do saguão. `abrirJanelaLoja` decide o
  modo por `!lobbyEl.hidden`, então o toque durante o carregamento abria a Loja-janela de aventura ("Você está numa
  aventura", só Visuais e Diamantes). Como a entrada sempre pousa no saguão (`abrirJogo` → `mostrarLobby`), o pedido de
  Loja feito antes disso espera o saguão abrir (`saguaoAbriu` / `esperandoSaguao`) e abre como tela da cidade.
  `mostrarJogador` zera a marca a cada entrada; `mostrarLobby` libera quem espera. Na missão e no duelo nada muda.
- **Trava de tela:** `scripts/ux/checar-loja-tela-cheia.mjs`, no grupo `paineis` do CI, em 360×640, 412×892 e 1366×768:
  1. toque nas moedas assim que elas aparecem → Loja da cidade, sem modal, aba Loja marcada, abas de Runas e sem aviso;
  2. cidade: bordas da Loja iguais às de Heróis; título, abas e conteúdo no mesmo recuo (Visuais e Equipamentos);
  3. missão: a Loja-janela cobre a tela inteira, com o mesmo recuo;
  4. sem transbordo lateral e sem erro de JavaScript.
- **Teste estático:** `tests/test_loja_tela.py::test_moedas_tocadas_no_carregamento_esperam_o_saguao`.

Fora: L2 e L4 (decisão do Erick, 26/12), resíduo da Auditoria 108 na Loja (cartão 388).
