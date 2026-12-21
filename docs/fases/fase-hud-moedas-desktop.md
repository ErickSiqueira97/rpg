# HUD: pílulas de moeda em todas as telas e um pouco maiores

Origem: relato do Erick (dono), 21/12 16:56, desktop em produção: os botões das moedas da barra superior (Diamantes e
Runas, `#abrir-loja.hud-moedas`) só aparecem no celular; no desktop não saem. E pede aumentar um pouco (estão pequenos).

Branch: `caju/hud-moedas-desktop`, a partir da main `77b593c1`. Frente separada da `caju/previa-mapa-nevoa` (prévia do mapa):
só `static/ux.css`, `static/app.js`, `scripts/ux/checar-hud.mjs` e `tests/test_hud_chips.py`.

## Passos (checkpoint vivo)

- [x] 0. Documento da fase (este arquivo)
- [x] 1. Reproduzir no desktop (1366×768) e nos celulares (360×640, 412×892)
- [x] 2. Corrigir o que deixa as moedas escondidas
- [x] 3. Chips maiores, com a barra simétrica (min-height 3.5rem, toque 44 px, nada sobreposto)
- [x] 4. `checar-hud.mjs` de volta a funcionar (semente desatualizada) e com 1366
- [x] 5. Verificação: pytest focado, node --test, ruff, catraca, telas
- [x] 6. Corpo do PR e fila de publicação

## Achados

### Reprodução: o sumiço no desktop não se repete no código atual

App local em modo falso, Chrome do Playwright, código byte a byte igual ao de produção (`index.html` de produção e o local
apontam para os mesmos `ux.css?v=a3d84b8e50`, `gravura.css?v=e6502c3474`, `celular.css?v=967254b5c6` e
`app.js?v=f19040eca7`). `#abrir-loja` saiu visível e clicável (`elementFromPoint` no centro = o próprio botão) em:

- 360×640, 412×892, 800×600, 1024×768, 1280×720, 1366×768 e 1920×1080;
- tema claro e escuro, as 4 tintas;
- todas as abas do lobby (Heróis, Aventuras, Duelos, Rankings, Amigos) e dentro da missão (`#jogo`);
- nenhuma regra de `gravura.css`/`ux.css`/`celular.css` (nem as de `:has()`) esconde ou corta o botão.

O único caminho do código que deixa as moedas escondidas com o jogador logado: o botão nasce `hidden` e só o
`mostrarJogador` (`static/app.js`) o mostra — e o fazia **depois** de cota, tinta, Diamantes, som e voz. Qualquer falha
numa dessas etapas (módulo à parte, preferência da conta, API de voz do navegador) parava a função antes e deixava
moedas, avatar e sino escondidos. Isso pode variar por aparelho (o celular e o desktop têm vozes e módulos diferentes),
mas **não foi provado** no aparelho do Erick: fica como endurecimento, nomeado como tal no PR.

### Correção

- `static/app.js`: `mostrarJogador` mostra o HUD (moedas, avatar, sino) logo no começo, antes das preferências.
- `static/ux.css` (só valores, nenhum seletor nem hex novo): chip do computador 1.75rem → 2.125rem, texto `--fs-sm` →
  `--fs-md`, ícone 0.95rem → 1.2rem, folga 0.5rem → 0.7rem; no celular (≤ 30rem) 1.5rem → 1.875rem, texto `--fs-xs` →
  `--fs-sm`, ícone 0.85rem → 1.05rem. O botão segue com o toque de 44 px e a barra com 3.5rem; só o nome do herói cede
  espaço (reticências), como já era.
- `scripts/ux/checar-hud.mjs`: a semente estava quebrada (cadastro sem o termo; a sala vinha de um `historias` que o
  `GET /api/grupos` não devolve mais e jogava a Prova, que o portão do #328 tranca). Agora abre a mesa do Farol, mede
  também 1366 e confere Diamantes e Runas à vista com o tamanho novo.
- `tests/test_hud_chips.py`: ordem do `mostrarJogador` (HUD antes das preferências) e os tamanhos novos.

### Placar das verificações (local, versões do CI)

- pytest da vizinhança (`test_hud_chips`, `test_ajustes_lobby_responsivo`, `test_design_d2`, `test_design_jogo`,
  `test_loja_tela`, `test_novato_fluxo`, `test_ux1_jogo`, `test_ux4_secundarias`, `test_ux5_celular`, `test_ux5_layout`,
  `test_cota_estaticos`, `test_peso_do_front`, `test_tela_jogo`, `test_tela_jogo_desktop`, `test_saguao_tela_estreita`):
  **153 passed**.
- `node --test tests/js/*.test.mjs`: **285/285** (node 24.22 nesta máquina; o CI usa 22).
- `ruff check app` (0.16.9): limpo. `python scripts/catraca.py`: **exit 0**.
- `checar-hud.mjs` (320, 360, 390, 412, 1366 e 1440 px × lobby, saguão e missão; nome de 40 letras, 9999 ◆, 99999 Runas,
  40/40): **132 OK / 0 falha**. Chip medido: 32 px no celular, 36 px no computador; nada sobreposto, uma linha só.
- `checar-ci.mjs` (o job de telas do CI, com axe): **227 OK / 0 falha**.

### Divergência do plano

- O plano pedia achar a causa do sumiço no desktop na cascata do CSS. A reprodução não achou nenhuma regra que esconda
  o botão no desktop, com o mesmo código de produção. A mudança no `mostrarJogador` fecha o único caminho do código que
  deixa as moedas escondidas, mas a causa no aparelho do Erick não foi provada (pode ser também uma aba aberta antes do
  deploy das 16:48). Pedido à mesa: se voltar a acontecer, um print do console do navegador (F12) do desktop.
- No celular (≤ 30rem) as moedas seguem sem o contorno de pílula (só ícone e número), decisão dos Rankings Fase 5 para o
  nome do herói caber; ficaram maiores, mas sem a borda. Se o Erick quiser a borda também no celular, é uma linha.
