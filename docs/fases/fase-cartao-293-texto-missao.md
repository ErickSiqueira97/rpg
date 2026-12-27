# Cartão 293 — polimento de texto da missão (frente Conta 3)

Branch `caju/texto-293`, base `origin/main` 2c9c0c40. Checkpoint vivo da frente.
Achados do Caju jogando "Os coelhos-de-tinta do Horto Borrado" em produção (27/12).

## Defeitos e causa

| # | Na tela | Causa |
|---|---------|-------|
| 1 | "verDalvaGamboge", "Lebre Borrãovai" | `app/story.py::nomes_da_cena` só junta NPCs/inimigos/lugar do mundo. A Dalva Gamboge não está em `npcs` (só no rótulo do ponto "Dalva Gamboge: uma conversa"), então `separar_nomes_colados` não a conhece. E as pistas do narrador (`_pistas_do_turno`, Diário "Pistas achadas" e "Nova pista: …") não passam pelo separador. |
| 2 | "Você perdeu 3 PV" quando quem perdeu foi o inimigo | `static/hud-missao.js::atualizar`: o anúncio `#hud-anuncio` só é escrito quando o PV/XP do herói muda e nunca é limpo. O turno seguinte, que só fere o inimigo, deixa à vista o "Você perdeu 3 PV." de um turno antigo. |
| 3 | "O narrador perdeu o fio e recomeça", "A voz do servidor não respondeu" | `static/app.js` (evento `troca` com rascunho) escreve o reset do gateway como texto. `static/voz.js::naReserva` avisa a falha do servidor mesmo quando a voz do aparelho leu no lugar. |
| 4 | "Objetivos da história3 feitos"; borda da folha sobre a fileira de botões | O "3 feitos" é um `<span>` com `margin-left` e sem espaço no texto. A borda: em investigação. |

## Passos

- [x] Passo 0 — causa de 1, 2, 3 e da primeira metade do 4 (acima); este documento e o PR em draft.
- [ ] Passo 1 — nomes: o elenco da missão em `nomes_da_cena`; as pistas pelo separador. Teste.
- [ ] Passo 2 — anúncio de PV vale só para o turno em que mudou. Teste.
- [ ] Passo 3 — bastidor fora da tela (troca e voz). Testes.
- [ ] Passo 4 — Diário: espaço no título; borda da folha (causa + correção). Testes.
- [ ] Passo 5 — gates: focados + vizinhança, `ruff check`, `scripts/catraca.py`, peso no merge simulado com a main.

## Divergências

- Item 3, "perdeu o fio": o PR #636 (cartão 290 parte 2, draft, `dirty`) troca a mesma linha por um estado de
  recuperação próprio. Aqui a mudança é de uma linha (o mesmo "O narrador está pensando" da espera comum) para a
  main não esperar o #636; no rebase do #636 vale a versão dele.
