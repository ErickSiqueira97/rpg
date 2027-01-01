# Cartão 272: a Loja na tela cheia (fecho da varredura)

Base `f37f6c4` (#794) · PR #808 · 31/12/2026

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

## Cura do CI (cartão 389, 01/01/2027)

O CI do #808 (head `0c6e33a`) ficou vermelho em `testes de tela (paineis)`, no passo **Loja → Visuais**
(`checar-loja-visuais.mjs`). Por ser o primeiro a falhar, ele escondeu o "Loja na tela cheia". Reproduzido no local
com 20 FALHAs "toque não chega no cartão" nas três réguas.

- **Causa:** o checador abre a Loja tocando nas moedas assim que elas aparecem. Antes do R21, a corrida abria a
  Loja-janela, que rola por dentro. Com a correção, abre a Loja da cidade em tela cheia, e ali o `#loja-dialog` é
  estático e rola com a página (vai até 1015 px numa janela de 640). O checador usava o retângulo do diálogo como
  "a vista" e tocava em cartões abaixo da dobra, onde `elementFromPoint` dá `null`. O defeito é da régua do
  checador, que a correção do PR só expôs; não há regressão de tela (as capturas mostram a grade inteira e tocável).
- **Correção (`d228a19`):** `medirGrade` rola cada cartão até o meio da vista (o diálogo recortado pela janela e
  pela `nav.lobby-nav` fixa do celular), exige que o cartão caiba inteiro e que receba o toque no meio da prévia.
  Antes só os cartões "à vista" eram tocados; agora todos são.
- **Prova de que a régua não ficou mais frouxa:** com uma faixa fixa sobre a grade (mutação temporária no CSS),
  aparecem 21 FALHAs.
- **Grupo paineis no local:** Aventuras 321 OK, sala por link 120, Heróis e Técnicas 113, Loja → Visuais 49, Loja
  na tela cheia 42 (a corrida R21 aconteceu nas três réguas e abriu a Loja da cidade). Todos com rc=0.
