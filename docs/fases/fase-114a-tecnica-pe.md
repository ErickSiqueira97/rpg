# Fase: cartão 114, fatia A — técnica dos botões falha em combate e não cobra PE

Branch `conta2/114a-tecnica-pe` (conta 2), base `72ab226f`. Fatia A só: punhos dano 0, toast residual e turno
cobrado em falha são outras fatias do 114 e não são tocadas aqui.

## Achado

- O caso da bateria de 23/12 (texto do botão sem nome de técnica nunca virava técnica) já foi corrigido pelo #527
  (frente Bambu A3, `app/engine/acao_fontes.py`, `_sanity_intent` + `PEDIDO_DE_TECNICA`). Na main de hoje, os 26
  testes dele passam e uma sonda com herói recém-criado de toda classe e toda Via sai certa (rola, cobra, fere).
- **O que ainda quebra no mesmo caminho:** `app/techniques.py`, `escolher` (linhas 1271-1274). Sem técnica citada pelo
  nome, o motor só procura a técnica de ataque no **deck** antigo. Com a Árvore ligada (padrão desde o PR6), o deck não
  aparece mais para o jogador ("na missão vale tudo que está aceso") e quem tem o deck sem técnica de ataque, mas ataque
  aceso na Árvore, recebe "Nenhuma técnica preparada serve para isso (veja o deck na ficha)": sem rolagem, sem PE.
  Sonda: Fé, Rancor, Engenho, Transmutação e Culinária, em toda classificação do árbitro.

## Plano

Correção na causa, uma linha de regra: sem técnica do modo pedido no deck, procurar nas demais `citaveis(sheet)` (deck
primeiro, depois o que está aceso na Árvore) antes de recusar. Deck vazio e Árvore desligada seguem iguais. Sem mudar
custo, balanceamento nem tela.

## Checkpoint

- [x] Reprodução: sonda + leitura do caminho (botão → `opcoes_de_combate` → `_sanity_intent` → `_technique` →
      `escolher`).
- [ ] Teste de regressão (falha na base).
- [ ] Correção em `escolher`.
- [ ] Gates: `ruff check .`, `python scripts/catraca.py`, testes focados + vizinhança.
- [ ] Push + PR draft.
- [ ] Reteste jogado (mesa).
