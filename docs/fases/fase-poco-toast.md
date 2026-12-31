# Fase — Contador do Poço e aviso da poção (rejogada do Caju, 28/12)

**Frente:** Sasa (perfil padrão), worktree `sasa-poco-toast-wt`, branch `sasa/poco-toast`, base `af51209f`.
**Origem:** rejogada do Caju no computador, missão do Horto Borrado. Dois defeitos da tela da missão, um PR.

## Defeitos e causas

1. **"Poço 1/3" não sobe depois de beber a poção.** O botão Poço da fileira lê `mundo.chamado`, que só o turno
   recalcula (`app/engine/resolve.py`). A poção da Mochila (`POST /api/sagas/{id}/usar`) cumpre "Use uma poção" na
   ficha, mas devolvia o `mundo.chamado` antigo, e o mundo salvo também (recarregar mostrava o número velho).
2. **O aviso da poção cobre as abas Missão · Mochila · Árvore · Diário.** No computador as abas ficam no topo da
   coluna da direita, bem onde o aviso aparece; o `aviso.js` só descia o aviso abaixo da `.barra-superior`. No
   celular, quando o aviso vai para cima (lado oposto, fugindo de um botão de ação), cobria a fileira também e, em
   360 px, saía da tela pela esquerda (`gravura.css`: a regra tardia `inset: auto 1rem … auto` zerava o `left: 50%`
   e o `translateX(-50%)` empurrava para fora).

## Correção

1. `app/rotas_sagas.py` (`_acao_de_mochila_na_missao`): depois da ação, recalcula `chamado.publico` e, se mudou,
   devolve e grava no mundo. Não mexe no motor nem no turno.
2. `static/aviso.js`: as barras do topo passam a incluir a fileira de abas da missão (`.jogo-folhas` e a lista de
   abas com `#tab-missao`); o aviso desce abaixo da mais baixa delas (só as da metade de cima da tela).
   `static/gravura.css`: no celular, o lado oposto volta a centrar (`left: 50%; right: auto`).

## Provas

- `tests/test_chamado_do_poco.py::test_api_card_da_aba_tecnicas_e_pocao_conta`: duas asserções novas (resposta e
  mundo salvo com `feitos == 1`). Na main: `assert 0 == 1`.
- `scripts/ux/checar-poco-aviso.mjs` (novo; semente `semear_chamado.py` com `SEMEAR_POCAO=1`), 360×640, 412×892 e
  1366×768: na main, 7 falhas (Poço fica 1/3 nas 3 vistas; no computador o aviso cobre as 4 abas; no celular, do
  lado de cima, cobre a fileira e em 360 sai da tela). Na branch: 24/24.

## Checkpoint

- [x] Causa dos dois defeitos achada e provada na main.
- [x] Correção e provas verdes (checador 24/24, pytest focado 189, node 2/2, ruff, catraca).
- [x] Push, PR em rascunho e op na fila (`aguardando_ci`).
