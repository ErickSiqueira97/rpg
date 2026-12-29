# Cartão 332: "Copiar link" na Sala de espera desde que a sala abre

Branch: `caju/cartao332-copiar-link`, base `9135c3a2` (main, #707). Família do cartão 147.

Print do Erick (29/12 19:40, Sala de espera de "O Naufrágio do Corvo-Marinho"): slots, "Convidar", "Chamar o grupo",
**sem "Copiar link"**. Decisão de 24/12: convidado também compartilha; o botão mora na sala e serve ao anfitrião e
aos convidados.

## Causa (com evidência)

- O botão já existe (`static/index.html` `#saguao-copiar-link`, `static/grupo.js` `linkDaSala`), mas fica
  escondido quando o servidor não manda `link`.
- Cartão 147: quem abre a sala nasce **convidado** do próprio convite (`app/grupo_convites.py`, `criar`) e o saguão só
  dá link a quem está `aceito` (`app/grupo_mesa.py` `_saguao`). O token do anfitrião já existe desde a criação
  (`grupos.codigo`), mas não era entregue nem valia (`_dono_pronto`) antes de ele sentar.
- Resultado: o anfitrião que ainda não tocou "Entrar com este herói" vê "Convidar" e "Chamar o grupo" e nenhum link.
  É o print. `scripts/ux/checar-saguao-link.mjs` e `tests/test_convite_propria_sala.py` fixavam esse "ainda sem link".

## Conserto

- Servidor: o anfitrião recebe o link da sala desde que a abre, e esse link vale enquanto ele está na própria sala
  (convidado ou pronto). **Sem formato novo:** é o token que já nasce com a sala, `/?sala=<token>`, 24 h.
- Convidado: quem está pronto já tinha o próprio link (147). Quem ainda não sentou vê o botão; o toque avisa que o
  link dele fica pronto quando ele entrar com o herói (a regra "só o pronto compartilha" segue para convidados).
- Confirmação: "Link da sala copiado" no aviso flutuante (`rpgAviso`), visível em qualquer ponto da tela.

## Checkpoint

- [x] 0. Doc da fase e PR draft.
- [ ] 1. Servidor + testes pytest.
- [ ] 2. Cliente + roteiro de tela nas 3 réguas.
- [ ] 3. ruff + catraca + suíte focada; push; resultado.
