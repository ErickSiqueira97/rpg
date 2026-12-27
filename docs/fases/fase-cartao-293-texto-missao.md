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
- [x] Passo 1 — nomes: `nomes_da_cena` soma `apresentacao._pessoas` (atores, quem a escolha e os pontos nomeiam);
  `_pistas_do_turno` passa cada pista por `separar_nomes_colados`. `tests/test_cartao293_texto_missao.py` (2). Commit acd4d2d7.
- [x] Passo 2 — `#hud-anuncio` se apaga 5 s depois de escrito (o mesmo turno redesenha sem apagar).
  `tests/js/cartao293-texto.test.mjs` (falha na base: segue "Você perdeu 3 PV."). Commit 908c1d06.
- [x] Passo 3 — `troca` com rascunho volta à espera comum ("O narrador está pensando"); `naReserva` não avisa quando a
  voz do aparelho lê, e sem ela diz "A voz não leu esta cena. A narração segue em texto." (nunca a mensagem do
  servidor). O teste antigo do voz.test.mjs que fixava o aviso de bastidor passou a fixar o contrário. Checadores
  `checar-narrador-status`/`checar-pontos` (fora do CI) acompanham os textos novos. Commit 908c1d06.
- [ ] Passo 4 — Diário: espaço no título no texto (`append(" ", span)`; a `margin-left` saiu) — feito em 908c1d06;
  borda da folha sobre a fileira de botões: em investigação (tela).
- [ ] Passo 5 — gates: focados + vizinhança, `ruff check`, `scripts/catraca.py`, peso no merge simulado com a main.

## Divergências

- Item 3, "perdeu o fio": o PR #636 (cartão 290 parte 2, draft, `dirty`) troca a mesma linha por um estado de
  recuperação próprio. Aqui a mudança é de uma linha (o mesmo "O narrador está pensando" da espera comum) para a
  main não esperar o #636; no rebase do #636 vale a versão dele.
