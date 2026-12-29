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

## Verificação

- pytest focado (fora do tmpfs, `--basetemp` em disco): `test_link_convidado` (novo
  `test_anfitriao_compartilha_antes_de_sentar`), `test_convite_propria_sala`, `test_saguao`, `test_sala_espera`: 44
  passaram; vizinhos do link (amigos, convite_mesa, krampus, mesa_unica, fase1d, fase2_frente_e, discord*, ux5_visual,
  ajustes_lobby_responsivo): 112 passaram; ux5_visual/ux5_icones/peso_do_front/mesa_entrega: 27 passaram.
- `node --test tests/js/*.test.mjs`: 550/550. `ruff check .` limpo; `scripts/catraca.py` saída 0.
- `scripts/ux/checar-saguao-link.mjs` (servidor próprio, porta 8832): 120 OK nas 3 réguas, com o passo novo "com o
  próprio convite aberto, Copiar link já copia e avisa" e a captura `anfitriao-antes-de-sentar-<tela>.png`. Uma rodada
  teve 1 falha instável no 360 ("o convite da vaga leva o foco"): o polling redesenha a lista de amigos entre o foco e
  a conferência; a rodada seguinte passou inteira. O caminho do foco não mudou neste diff (não conferido na main).
- **Achado fora da frente:** `scripts/ux/checar-sala-espera.mjs` tem 24 falhas ("o toque em X abre a ficha") **iguais
  na main limpa** `9135c3a2` (rodado num worktree à parte, porta 8833). Não é deste diff; fica para outra frente.

## Checkpoint

- [x] 0. Doc da fase (o PR draft fica com a mesa: o push daqui não passou, ver o resultado).
- [x] 1. Servidor + testes pytest.
- [x] 2. Cliente + roteiro de tela nas 3 réguas.
- [x] 3. ruff + catraca + suíte focada; resultado em `~/workspace/orquestracao-claude/sasa-332-resultado.md`.
