# Fase: tela da mesa com o mesmo topo da missão (espelho único)

Branch `caju/mesa-espelho-topo`. Origem: QA do dono jogando (22/12 04:09) — "olha a diferença das telas".

## Diagnóstico (antes)

Prints locais (servidor em modo falso, mesma conta, missão solo e mesa ativa com 2 heróis) em 360×640, 412×892 e 1366×768:

- A barra global (foto do herói, Diamantes/Runas, sininho) é a MESMA nas duas telas (`body > .barra-superior`), mas:
  - a missão é um app de 100dvh (só a narração rola), então a barra fica sempre à vista;
  - a mesa rola a página inteira e, ao abrir com a partida rolando, `#grupo-log.focus()` rola a página até a crônica:
    a barra (foto, moedas, sino) sai da tela — é o "a mesa não tem foto, moedas nem sininho" do print do dono.
  - o círculo do topo mostra o herói ATIVO do lobby, não o herói que o jogador levou para a mesa.
- Cabeçalho da mesa num padrão próprio: título numa linha, "← Início" como link de ícone, som sozinho, "ao vivo",
  rodada e "Ficha" cada um numa linha (flex com `flex: 1 1 100%` no celular). Sem ⋯.
- Vida/PE/XP do herói não aparecem no topo (só dentro da aba Missão do painel).

## Plano

1. Cabeçalho da mesa com a mesma grade e os mesmos estilos da missão: Início | título | som | Ficha | ⋯
   (seletores `#jogo .topo …` alargados para `:is(#jogo, #grupo-mesa)`; nada de padrão novo). "ao vivo" e a rodada
   numa linha fina embaixo, no lugar do subtítulo do plano da missão.
2. HUD Vida/PE/XP do herói do jogador logado logo abaixo do objetivo, com o mesmo `medidorHud` da missão
   (app.js expõe; mesmos estilos `.cena-estado`/`.hud-medidor`, alargados para a mesa).
3. Foto do topo = herói que o jogador levou para a mesa enquanto a mesa está aberta; ao sair volta ao herói ativo.
4. Abrir a mesa não rola a página para baixo (o topo fica à vista).
5. ⋯ da mesa com "Silenciar os sons" (o mesmo botão de som da missão).
6. Testes: test_grupo / test_ux5_visual / teste novo do topo espelho; checador de tela `checar-mesa-topo.mjs`.
7. `?v=` de cada estático mexido em todas as páginas.

## Checkpoint

- [x] Diagnóstico com prints (antes) — `/tmp/mesa-espelho/antes/`
- [x] HTML do topo — commit b917e82
- [x] CSS (seletores alargados; mesa ativa sem o limite de 64rem) — b917e82
- [x] JS (HUD, foto, ⋯ som, sem rolar ao abrir) — b917e82
- [x] Testes pytest (test_mesa_espelho_topo.py novo; âncoras de test_ux5_visual/test_ux5_celular e pinos de ?v=) — b917e82
- [x] Barra de cima (foto, moedas, sino) com as regras da missão também na mesa — commit 7cca1c5
  (sem ela a barra da mesa fica 22 px mais baixa e o Início 3 px mais largo: 21 falhas no checador)
- [x] Âncora de test_design_d3 no seletor alargado — 7cca1c5
- [x] Checador de tela scripts/ux/checar-mesa-topo.mjs — 79/79 OK
- [x] Verificação 360×640, 412×892, 1366×768 — topo e botões idênticos à missão (±0 px), HUD sem rolar
- [x] Testes da área + vizinhança: 1041 passaram; ruff e catraca limpos
- [x] RESUMO.md (na raiz do worktree, fora do commit)

## Observação fora do escopo

- 360×640: o link fixo "Licença SRD" (rodapé fixo de 21/12, não mexido aqui) fica por cima do botão "Pausar"
  na barra de ação da mesa. Pede decisão de design (subir o link acima da barra da mesa ou escondê-lo como na missão).

## Rebase sobre a cura dos checadores (conta 2, 22/12 23:30 UTC)

- Branch `conta2/mesa-espelho-sobre-cura` = os 4 commits do #403 (`caju/mesa-espelho-topo` no GitHub, head `5c45f72`)
  rebaseados sobre a ponta de `caju/checadores-espera` (cura com o RESUMO). **Sem conflito**: o #403 mexe no topo da mesa (static/,
  tests/, `checar-mesa-topo.mjs`) e a cura só nos checadores do job de telas; nenhum arquivo em comum.
- Provas: testes focados da mesa e vizinhos (13 arquivos, `test_csp_estilo` incluso) **172 passaram**; `ruff check .`
  limpo; `scripts/catraca.py` rc 0. `checar-mesa-topo` com banco fresco: **87 OK / 0 FALHA**, duas vezes.
- Sem push. Base continua `1841c52`: a main andou até `18c7a34` e o #403 conflita com ela (ver
  `docs/fases/fase-checadores-espera.md`, RESUMO, e a branch `conta2/mesa-espelho-sobre-main`).
