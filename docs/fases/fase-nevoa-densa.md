# Fase Névoa densa: o inexplorado fica escondido, não só velado

Documento vivo desta frente (fonte da verdade). Quem continuar lê este arquivo e segue do **Checkpoint**.

- Branch: `caju/nevoa-densa`. Base: `2a14344` (main do remoto em 21/12/2026, conferida com `git fetch` via SSH).
- Pedido: Erick, 21/12 17:36, print do mapa em missão com fundo claro (templo/água): pela névoa lê-se o mapa
  inteiro, salas, corredores, estátuas e o traçado das rotas futuras.

## Causa (conferida no código)

1. **Véu ralo:** `.mp-veu` em `static/mapa.css` é `fill: var(--mp-papel)` com `opacity: 0.88`. 12% da arte
   atravessa; num fundo claro o contraste do traço basta para ler o layout.
2. **Rota futura por cima do véu:** `desenhar()` em `static/mapa.js` põe as camadas na ordem
   fundo → regiao (véu) → aresta → no. A aresta `fechada` (tracejada, opacity 0.55) é desenhada acima do véu e
   aponta para os pontos cobertos: o traçado do caminho ainda não explorado fica legível.

## Plano

1. Véu denso: `opacity` do `.mp-veu` perto de 1, mesma cor de papel (nada de cor nova; catraca de paleta).
   Clareira e degradê da máscara (`veu()`) intocados.
2. Aresta que leva a ponto sob a névoa, num mapa **com véu** (missão), não é desenhada. Limites:
   - só quando `dados.nevoa` existe (a saga e o mapa-múndi não têm véu: rumor/pista/fechada seguem como hoje);
   - só aresta `fechada` com uma ponta sob a névoa (`icone === "nevoa"`): aresta entre pontos já revelados segue.
   - Vale igual para a missão e a prévia (mesmo `rpgMapa.montar`).
3. Teste JS em `tests/js/mapa-nevoa.test.mjs` (aresta escondida na missão, mantida na saga, mantida entre
   revelados) e teste de densidade do véu.
4. Evidência de tela antes/depois nas 3 telas, com o mapa das Minas do Rei Sem Sombra (fundo claro).

## Checkpoint

- [x] Diagnóstico e doc da fase.
- [x] PR aberto: #354 (rascunho, conector GitHub). Servidor de telas desta frente: porta 8793, banco `/tmp/rpg-nevoa-densa/rpg.sqlite`.
- [x] Captura ANTES (código da main, porta 8793, Minas do Rei Sem Sombra): reproduzido — sob o véu 0.88 lê-se o
  traçado das galerias e o tracejado da rota até os 5 pontos cobertos; a prévia (O sinal do farol) mostra o mesmo
  tracejado. Placar ANTES: `checar-nevoa` 1 falha **pré-existente** (360×640, missão toda explorada, cartão do painel —
  sem véu, fora do escopo); `checar-mapa` 3 falhas **pré-existentes** ("Abrir mapa" no detalhe da missão, botão que saiu
  da tela em PR anterior; o script não está no CI); `checar-aventuras` 321 OK, 0 falha.
  `scripts/ux/checar-nevoa.mjs` passa a ler `BASE` do ambiente (como `checar-mapa`/`checar-aventuras`) para rodar
  numa porta própria sem derrubar as sessões paralelas.
- [x] Correção CSS/JS + testes: `.mp-veu` 0.88 → 0.99 (mesmo `var(--mp-papel)`, nenhuma cor nova); em `desenhar()` a
  aresta `fechada` com uma ponta sob a névoa não se desenha quando `dados.nevoa` existe. 4 testes novos em
  `tests/js/mapa-nevoa.test.mjs` (3 deles falham no código antigo — conferido revertendo `static/`).
  Ajuste com evidência: 0.97 ainda deixava o contorno das salas legível no desktop. Desvio-padrão da luminância numa
  área sob a névoa (desktop, tela cheia, começo, canto superior esquerdo da carta): 0.88 → 4,81 (faixa 203–224);
  0.97 → 1,26 (223–229); **0.99 → 0,50 (228–230)**. Ficou 0.99; o teste cobra 0.98–1.
- [x] Captura DEPOIS + verificações (pytest focado, node --test, ruff, catraca).
  - pytest (venv-verif, TMPDIR=tmp-testes) `test_nevoa`, `test_mapas` + vizinhança que lê `mapa.js`/`mapa.css`
    (balanceamento, design_d3, fase2_frente_f, gerar_missao, peso_do_front, tela_jogo_desktop, ux1_jogo,
    ux5_celular, ux5_icones, ux5_visual): **573 passed**.
  - `node --test tests/js/*.test.mjs`: **289/289**.
  - `ruff check app`: exit 0. `python scripts/catraca.py`: exit 0 (avisa "1 item melhorou"; não gravei a base —
    não é desta frente).
  - `checar-nevoa` (Minas, 0.99): 86 OK, 1 falha — a mesma pré-existente do ANTES (360×640, explorado, painel: o
    rótulo do próximo objetivo divide o ponto da câmara do trono com "Rei Aldrek superado"; sem véu, fora do escopo).
  - `checar-mapa`: 36 OK, 3 falhas — as mesmas pré-existentes do ANTES ("Abrir mapa"). `checar-aventuras`: 321 OK, 0.
  - Visual: sob a névoa não se lê sala, corredor nem estátua nas 3 telas; clareira, degradê, bruma e losangos
    numerados iguais; a aresta aberta até o próximo objetivo segue; na prévia (O sinal do farol) o tracejado sumiu.
  - Capturas antes/depois e logs: `~/workspace/orquestracao-claude/telas-diag/nevoa-densa/`.
- [x] Push (SSH), corpo do PR #354 (`~/workspace/orquestracao-claude/pr-nevoa-densa-corpo.md`) e operação
  `merge-354-nevoa-densa` na fila de publicação (`aguardando_ci`). **Não mergear daqui: quem mergeia é o vigia, com CI verde.**
- Mapa do que falta: não há item de névoa em `docs/mapa-do-que-falta.md`; nada a marcar.

## Divergências do plano

- `scripts/ux/checar-nevoa.mjs` ganhou `BASE` do ambiente (não estava no plano): necessário para rodar numa porta
  própria sem derrubar as sessões paralelas. Sem mudança de comportamento na porta padrão.
- Opacidade final 0.99 (o plano dizia "perto de 1"; 0.97 foi testado e reprovado na captura do desktop).
