# Checador de combate no celular de volta à vida

Fonte da verdade do andamento. Branch `caju/checador-combate`, base `59c3473` (main).

## Defeito

Achado da frente do narrador-status (Sasa): `scripts/ux/checar-combate-celular.mjs` não roda contra a main. O layout de
combate no celular (a tela mais crítica do jogo) ficou sem guarda automática.

## Onde quebrava (reproduzido em servidor local, `RPG_LLM_FAKE=1`)

1. **Termo de conduta:** o cadastro não mandava `termo: true`. Todo turno volta `403 termo`; o roteiro não via (o
   `api()` engolia o status) e seguia com sagas sem abertura.
2. **Portão de rank da Prova:** `POST /api/sagas {roteiroId: "prova-da-guilda"}` volta
   `409 rank_insuficiente` com `faltam: ["concluir a primeira missão"]` (`app/guilda.py::liberada_no_portao`): herói sem
   rank só joga a abertura (Farol) e, depois de concluí-la, a Prova. O roteiro pedia a Prova primeiro.
3. Sem `prova.id`, o estado "combate" chamava `abrirSaga(undefined)` → `Saga não encontrada.` e o script morria
   depois dos 5 OK do primeiro estado "fora" em 320×568.

## Fluxo novo (o do jogador novo)

cadastro com o aceite do termo → herói → **Farol** (abertura, fora de combate) → conclusão do Farol → **Prova da
Guilda** (chegada, teste de atributo) → luta com o Boneco de Aferição.

A conclusão do Farol segue o padrão de `checar-aventuras.mjs`: o narrador falso não fecha missão, então o contador que
o motor grava (`conclusoesXp`, lido por `guilda.descobriu_guilda`) entra direto no banco do servidor local. O portão
continua sendo do servidor: a Prova só abre porque o servidor viu a primeira missão concluída.

## Passos

- [x] 1. Reproduzir e mapear (acima).
- [ ] 2. Consertar o roteiro (termo, ordem Farol → Prova, conclusão do Farol, sementes conferidas).
- [ ] 3. Asserções de layout iguais ou mais fortes.
- [ ] 4. Duas corridas seguidas + vizinhança (`node --check`, testes que citam o checador).
- [ ] 5. `RESUMO.md` no worktree.
