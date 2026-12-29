# Cartão 187: enquadramento da teia e pergaminho mais alto que a tela

Origem: varredura visual (`varredura-visual-resultado.md` → Cartão 187). Base: main `f7333ffb`.

## Checkpoint

- [x] O diff herdado da sessão anterior (morta sem commit) foi revisado e mantido: o pergaminho perde o `bottom` e
      ganha a altura do conteúdo, com o palco como teto; `areaVisivel()` e o checador passam a decidir "de lado ×
      embaixo" pela largura (a carta de lado deixou de ter a altura toda).
- [x] Faltava: `.arv-carta` é `content-box`, e o padding dos rolos somava por fora do `max-height`. Na missão a
      640×360 o pergaminho media 308 px (o palco inteiro) e passava 10 px do pé da tela. `box-sizing: border-box`.
- [x] Guarda nova no `checar-arvore-responsiva.mjs`: "o pergaminho tem a altura do conteúdo, sem papel vazio
      embaixo". Na base acusa 4 vistas (411 px de papel vazio no computador); com a correção, 10/10.
- [x] Os outros sintomas da varredura (teia deslocada na tela cheia, "PE" cortado pelo ×, "Dons do herói" esticado)
      já estão resolvidos na main: conferidos nas capturas de 892×412 e 1366×768.
- [x] Gates: ruff, catraca, trava anti-IA (`arvore.css` 29 → 29), pytest da Árvore (221), JS da onda 4 (18).

## Fora do escopo

- O checador local dá FALHA em "as 10 Vias com o emblema ilustrado" e no peso dos emblemas também na base (9 a 14
  conforme a carga da máquina): carregamento dos WebP, não tocado aqui.
