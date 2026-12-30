# Cartão 318: tela da missão dividida pelo tempo (Cena · Missão · Diário)

Base: `main` `52c2222a` (#736). Branch `caju/cartao318-tela-tempo`. Conta 3. Sem merge.

Desenho fechado pelo Erick (playtest de 29/12; aceite = print das 18:01, combate com o Guardião do Segundo Fundo):

- **Cena (principal) = presente:** narração dona da tela + UMA linha de direção (Objetivo · Falta) + em combate a faixa
  do alvo (nome/PV/Def) e o PE com Ação/Bônus/Reação.
- **Missão = futuro:** mapa + o que dá pra fazer (caminhos, escolhas, decisões), 3–4 visíveis e o resto rola.
- **Diário = passado:** pistas, marcos e fatos consumados (o cartão 319 é o dono do Diário; aqui só entra o que sai da
  principal).
- Saem da principal: a caixa "Nova pista", a caixa "Falta:" separada, a caixa ◆ do evento de PV (repete o PV da faixa
  do alvo) e a linha divisória acima das caixas. Pista e evento aparecem uma vez na cena e moram no Diário.
- Substitui a pergunta do #714 (cartão 307) onde houver conflito.

## Checkpoint

- [ ] Doc da fase + PR draft.
- [ ] Antes medido nas 3 réguas (missão longa e combate), prints fora do tmpfs (`../318-tmp/prints`).
- [ ] Cena: linha única Objetivo · Falta.
- [ ] Cena: consequências sem pista/Falta/PV do alvo repetido; sem a linha divisória.
- [ ] Missão: escolhas/caminhos no painel (3–4 visíveis, resto rola).
- [ ] Diário: recebe pistas/marcos/fatos que saíram da principal.
- [ ] Depois medido nas 3 réguas (missão longa e combate).
- [ ] Testes focados + vizinhança, ruff, catraca, stylelint, checadores de tela.
- [ ] Push + CI do head + resultado em `conta3-318-resultado.md`.

## Notas
