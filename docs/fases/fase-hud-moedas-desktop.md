# HUD: moedas em todas as telas, maiores e com cara de moeda de jogo

Origem: relato do Erick (dono), 21/12 16:56, desktop em produção: os botões das moedas da barra superior (Diamantes e
Runas, `#abrir-loja.hud-moedas`) só aparecem no celular; no desktop não saem. E pede aumentar um pouco (estão pequenos).

Requisito novo do mesmo dia, 23:19, no QA dele do desktop já com a tela no ar: "as moedas ainda estão em botões no
desktop, e pequenas, elas levam o jogador a loja". Ou seja: não basta crescer um pouco — como as moedas são a porta da
Loja, elas precisam se apresentar como moeda de jogo (placa com presença de HUD), não como botãozinhos de formulário.
O clique pra Loja se mantém.

Branch: `caju/hud-moedas-desktop`, rebaseada na main `b72d956` (#374). Frente separada da `caju/previa-mapa-nevoa`
(prévia do mapa): só `static/ux.css`, `static/app.js`, `scripts/ux/checar-hud.mjs` e `tests/test_hud_chips.py`.
Coordenação com a frente irmã das caixas vazias (#381, `caju/ux-caixas-vazias`, que caça o chip de turnos vazio): esta
frente não muda a lógica nem o HTML do chip de turnos — só o tamanho/tipo que ele divide com as moedas via `.hud-chip`.
Se o #381 editar as mesmas regras do `ux.css`, quem mergear depois rebaseia; a ordem sugerida é este PR primeiro.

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

### Requisito das 23:19 — a placa de HUD (por cima do aumento anterior)

O aumento da primeira leva (chip de 34 px, pílula 999px com borda cinza) não bastava: a pílula continuava lendo como
botão de formulário. A placa nova, só no computador/tablet (acima de 30rem):

- chip de 2.125rem → **2.625rem** (medido 44 px na barra, dentro do toque de 44 px), número em **700 --fs-lg**
  (~17,6 px), ícone de 1.2rem → **1.5rem** (medido 24 px);
- o raio cai de 999px (pílula de botão) para **0.55rem** (placa);
- cada moeda ganha a placa **na sua cor**: Diamantes com fundo e borda em violeta (`--mitico`), Runas em ouro
  (`--ouro`/`--ouro-texto`) — misturas com `--papel`/`--filete`, então vale nos temas claro e escuro e nas tintas;
- o ícone dos Diamantes sai do hex solto `#6f4aa8` e passa a `var(--mitico)`, que no tema escuro é o violeta claro
  (`#b99be6`) — antes o ícone ficava escuro demais sobre o fundo escuro;
- os **Turnos** usam o mesmo `.hud-chip`, então dividem altura, raio e tipo com as moedas (placa neutra, ampulheta em
  `--tinta-suave`): o conjunto do topo é um HUD só, sem chip miúdo ao lado de chip grande. O `∞` dos turnos ilimitados
  segue legível no tamanho novo (print com 125/320/∞).
- no celular (≤ 30rem) **nada muda**: a placa por moeda é desligada com a mesma especificidade
  (`.hud-chip[data-moeda] { border-color: transparent; background: none; }`), o peso volta a 600 e valem os tamanhos
  da primeira leva (chip medido 32 px, ícone 17 px, texto 14 px) — só ícone e número, como decidido nos Rankings
  Fase 5. Medido nos prints de 360×640 e 412×892: idêntico ao comportamento anterior.

### Placar das verificações (local, versões do CI)

Primeira leva (base `77b593c`): pytest da vizinhança **153 passed**; `node --test` **285/285**; ruff limpo; catraca
exit 0; `checar-hud.mjs` **132 OK / 0 falha** (chip 32 px no celular, 36 px no computador); `checar-ci.mjs`
**227 OK / 0 falha**.

Leva do requisito das 23:19 (base `b72d956`, após o rebase):

- pytest da vizinhança (a lista da primeira leva + `test_ux5_visual` e `test_ux5_icones`): **168 passed**.
- `node --test tests/js/*.test.mjs`: **299/299** (node 24.22 nesta máquina; o CI usa 22).
- `ruff check app` (0.16.9): limpo. `python scripts/catraca.py`: **exit 0**.
- `checar-hud.mjs` (320, 360, 390, 412, 1366 e 1440 px × lobby, saguão e missão; nome de 40 letras, 9999 ◆, 99999
  Runas, 40/40): **tudo certo, 0 falha** — com a régua nova (chip ≥ 42 px e ícone ≥ 22 px fora do celular).
  Medido: chip de 44 px e ícone de 24 px no computador; 32/17 px no celular.
- Prints com os valores reais do QA (125 ◆, 320 Runas, turnos ∞) em `~/workspace/orquestracao-claude/prints-hud-moedas/`:
  360×640, 412×892 e 1366×768 (escuro) e 1366×768 (claro). No computador as três placas têm a mesma altura (44 px):
  Diamantes violeta, Runas ouro, Turnos neutra; no celular segue só ícone e número, sem placa.
- Clique nas moedas abre a Loja, provado por script nos três tamanhos (1366×768, 412×892, 360×640).

### Divergência do plano

- O plano pedia achar a causa do sumiço no desktop na cascata do CSS. A reprodução não achou nenhuma regra que esconda
  o botão no desktop, com o mesmo código de produção. A mudança no `mostrarJogador` fecha o único caminho do código que
  deixa as moedas escondidas, mas a causa no aparelho do Erick não foi provada (pode ser também uma aba aberta antes do
  deploy das 16:48). Pedido à mesa: se voltar a acontecer, um print do console do navegador (F12) do desktop.
- No celular (≤ 30rem) as moedas seguem sem o contorno de pílula (só ícone e número), decisão dos Rankings Fase 5 para o
  nome do herói caber; ficaram maiores, mas sem a borda. Se o Erick quiser a borda também no celular, é uma linha.
