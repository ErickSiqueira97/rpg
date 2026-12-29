# Cartão 293 — polimento de texto da missão (frente Conta 3)

Branch `caju/texto-293`, base `origin/main` 2c9c0c40. Checkpoint vivo da frente.
Achados do Caju jogando "Os coelhos-de-tinta do Horto Borrado" em produção (27/12).

## Defeitos e causa

| # | Na tela | Causa |
|---|---------|-------|
| 1 | "verDalvaGamboge", "Lebre Borrãovai" | `app/story.py::nomes_da_cena` só junta NPCs/inimigos/lugar do mundo. A Dalva Gamboge não está em `npcs` (só no rótulo do ponto "Dalva Gamboge: uma conversa"), então `separar_nomes_colados` não a conhece. E as pistas do narrador (`_pistas_do_turno`, Diário "Pistas achadas" e "Nova pista: …") não passam pelo separador. |
| 2 | "Você perdeu 3 PV" quando quem perdeu foi o inimigo | `static/hud-missao.js::atualizar`: o anúncio `#hud-anuncio` só é escrito quando o PV/XP do herói muda e nunca é limpo. O turno seguinte, que só fere o inimigo, deixa à vista o "Você perdeu 3 PV." de um turno antigo. |
| 3 | "O narrador perdeu o fio e recomeça", "A voz do servidor não respondeu" | `static/app.js` (evento `troca` com rascunho) escreve o reset do gateway como texto. `static/voz.js::naReserva` avisa a falha do servidor mesmo quando a voz do aparelho leu no lugar. |
| 4 | "Objetivos da história3 feitos"; borda da folha sobre a fileira de botões | O "3 feitos" é um `<span>` com `margin-left` e sem espaço no texto. A borda: no celular a folha de baixo (`.tela-jogo .coluna-painel`, `static/ux.css`) tinha `max-height: 85dvh` em content-box (o padding ficava fora da conta); em 360×640 ela subia até 71 px e cobria a fileira Poço · Missão · Mochila · Árvore · Diário (64–118 px). Em 412×700 também (102 < 126). |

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
- [x] Passo 4 — Diário: espaço no título no texto (`append(" ", span)`; a `margin-left` saiu), commit 908c1d06. Folha:
  `hud-missao.js` (o `medirRolagem` que já mede a fileira) grava `--folhas-fim` (fundo da fileira) na `.mesa` do
  `#jogo`; a folha usa `box-sizing: border-box; max-height: calc(100dvh - var(--folhas-fim, 15dvh))`. Sem a
  variável (mesa em grupo, duelo) vale o 85dvh de antes. Medido: 360×640 folha em 118 px (= fim da fileira);
  412×892 igual a antes (294 px); 1366×768 sem folha (aba lateral), igual. Prints em
  `~/workspace/orquestracao-claude/texto-293-tmp/provas/` (antes e depois). Teste em
  `tests/js/cartao293-texto.test.mjs`. Commit 71d6ccb7.
- [x] Passo 5 — gates (27/12, base = main 2c9c0c40): `ruff check app tests scripts` ok; `python scripts/catraca.py`
  exit 0 (3 itens melhoraram; sem `--gravar`); peso 240 085 B (folga 5 675 B); JS 504/504; pytest da vizinhança
  (107 arquivos, `-n 4`) 2515 passaram; `test_peso_do_front`/`test_hud_missao`/`test_tela_jogo_desktop`/`test_ux1_jogo`
  40 passaram.
- [x] Passo 6 — push por SSH (head conferido no remoto); a op `push-pr-293-texto` (draft) da fila aponta o corpo
  final `~/workspace/orquestracao-claude/pr-texto-293-corpo-final.md`. Sem `gh` nesta sessão: a mesa abre o PR.
  NÃO mergear.

## Divergências

- `tests/js/voz.test.mjs` fixava o aviso de bastidor ("avisa uma vez"): era o defeito; passou a fixar o contrário.
- "Lebre Borrãovai" não se reproduziu na narração (a Lebre já está em `inimigos`; o separador a pega). O caminho sem
  separador era a pista do narrador, e foi ele que recebeu a correção.
- Item 3, "perdeu o fio": o PR #636 (cartão 290 parte 2, draft, `dirty`) troca a mesma linha por um estado de
  recuperação próprio. Aqui a mudança é de uma linha (o mesmo "O narrador está pensando" da espera comum) para a
  main não esperar o #636; no rebase do #636 vale a versão dele.
