# Cartão 300: a Prova da Guilda sem banner em Aventuras

Branch `conta3/300-prova-banner`, base `main` f7333ffb.

## Causa

O cartão da Prova já feita não vem do quadro. Ele nasce por outro caminho:

1. `app/rotas_sagas.py` (`_roteiros_e_sugerida`, linhas 277-279 na base): com a Prova feita ou com rank, `/api/missoes`
   devolve só o catálogo, sem a Prova. Isso está certo, porque ela não se refaz (`_roteiro_liberado`, linha 88).
2. `static/aventuras.js` (`conteudos`, linhas 254-258 na base): a partida da Prova não acha dono no catálogo e vira um
   cartão improvisado `{id, titulo, rank, etapas: [], fatos: []}`, **sem `banner`, `nivel` nem `recompensa`**.
3. `static/carrossel.js:293`: sem `o.banner`, a capa não desenha nada, nem a pintura nem a gravura de reserva. Sem `nivel`,
   `etapas` e `recompensa`, as linhas `numeros`/`linhas` (aventuras.js:428-430) saem vazias.

As duas ausências têm a mesma causa: o cartão improvisado não tem os dados.

## Quem mais passa pelo mesmo caminho

Toda partida cujo roteiro não está no quadro de hoje do herói:
- a Prova feita (o caso do cartão);
- o contrato de rotina de outro dia (`rotina-*`, que só fica no quadro no dia da oferta);
- a Prova em andamento de um herói que já ganhou rank.

Os atos de campanha não passam por aqui: o dono deles é a saga (`indice`), que tem cartão próprio.
Um roteiro que saiu do jogo (`mission_by_id` devolve `None`) continua com o cartão improvisado, porque não há de onde
tirar os dados.

## Correção

- Servidor: o corpo do cartão de `/api/missoes` virou `cartao(script)`, sem mudar nenhum campo. Ganhou a chave nova
  `foraDoQuadro`, com o mesmo cartão para cada roteiro que o herói já jogou e não está em `missoes`. Os atos (`kind == "saga"`)
  ficam de fora.
- Front: `app.js` guarda `missoesForaDoQuadro`, e `conteudos()` usa esse cartão no lugar do improvisado, com
  `iniciar: null` e `mesa: null` (como antes, sem "Iniciar" nem "Jogar de novo") e `catalogo: false` (como antes, só em Todas,
  Em andamento e Histórico).

## Checkpoint

- [x] Causa rastreada (servidor × front × carrossel)
- [x] Reprodução: `tests/test_cartao_300_fora_do_quadro.py` falhava na base (`KeyError: 'foraDoQuadro'`)
- [x] Correção: servidor e front
- [x] Gates locais: ruff, catraca, `node --check`, 46 testes focados (banners, peso do front, prova, carrossel, aventuras)
- [x] PR #703 (draft), head 28281bf5
- [ ] CI 16/16
- [ ] Conferir na tela de celular (Todas, rank E, herói que já fez a Prova)
