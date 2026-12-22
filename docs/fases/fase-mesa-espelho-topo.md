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
- [ ] HTML do topo
- [ ] CSS (seletores alargados)
- [ ] JS (HUD, foto, ⋯ som, sem rolar ao abrir)
- [ ] Testes
- [ ] Verificação 360×640, 412×892, 1366×768
- [ ] RESUMO.md
