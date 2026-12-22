# UX: caixas vazias na barra e Início × título no computador

Origem: ordem do Erick (21/12, 23:08) "coloca alguém nas correções de ux que eu mencionei". Fecha os dois itens dos
prints dele que a frente da tela da missão (#374/#378) não reproduziu — item 10 (caixa vazia ao lado das moedas) e
item 4 (Início por cima do título no computador) — e varre a classe "caixa/slot vazio" nas telas principais.
Só tela: nenhuma regra, rota, cota ou narração muda.

Base: `main` `b72d956` (#374). O #378 (`caju/tela-missao-desktop`, só `static/ux.css`, regras de desktop da missão)
está na fila; esta frente não edita as regiões dele.

## Passos

- [ ] Doc da fase e PR aberto antes de codar
- [ ] Servidor de teste e semente (conta grátis, conta Pro via `pro_ate`, herói, missão)
- [ ] Item 1 — reproduzir o estado sem teto em saguão, Aventuras, Rankings, Ficha e missão; achar o vazio
- [ ] Item 2 — Início × título: zoom 110/125/150 %, janelas 800/900/1024/1100 px, título longo, cache limpo
- [ ] Item 3 — sonda `scripts/ux/checar-caixas-vazias.mjs` nas telas × 360×640, 412×892, 1366×768; veredito por achado
- [ ] Correções dos defeitos achados
- [ ] Verificação: pytest focado + vizinhança, testes JS, ruff, catraca, checador novo verde
- [ ] Corpo do PR, fila de publicação, checkpoint final

## Checkpoint

(atualizado a cada passo)
