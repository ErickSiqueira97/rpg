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

## Corrida achada no caminho

Com a entrada consertada, a 2ª corrida falhou em 1440×900 "combate": `#acao` ausente. `app.js::abrirJogo` termina com
`mostrarLobby()` depois de várias chamadas à API; o roteiro esperava 1,5 s fixo e chamava `abrirSaga` antes, então o
saguão cobria a mesa logo depois. E "em combate" passou mesmo assim, porque `#cena-combate:not([hidden])` só olhava o
DOM. Conserto: esperar `#lobby` à vista (padrão de `checar-termo-a1.mjs`) antes de abrir a missão, e esperar `#jogo`
à vista depois.

## Asserções (nenhuma saiu; o que mudou)

- Novas: 9 de semente (cada passo da entrada conferido contra o servidor, com o portão da Prova visto fechado antes do
  Farol e aberto depois; semente que falha para o roteiro), "a mesa da missão está aberta (não o saguão)" em todo
  estado, "o jogo percebeu o teclado aberto" em `fora-teclado`.
- `combate`: de "caixa no DOM sem `[hidden]`" para "caixa sem `[hidden]` **e à vista**".
- `combate-teclado` (repinada): com o teclado aberto o jogo esconde a caixa de combate de propósito (`ux.css`,
  `body[data-teclado] … .cena-combate { display: none }`). Vale "combate ativo **e** teclado percebido"; continua
  mais forte que o original, que só olhava o atributo.
- Layout (`#acao`, `#texto`, "Agir" inteiros; última narração à vista; sugestões em 2+ linhas; caixa compacta no
  notebook): sem mudança, nos mesmos 7 tamanhos.

## Passos

- [x] 1. Reproduzir e mapear (acima).
- [x] 2. Consertar o roteiro (termo, ordem Farol → Prova, conclusão do Farol, sementes conferidas).
- [x] 3. Asserções de layout iguais ou mais fortes (acima).
- [x] 4. Duas corridas seguidas, mesmo servidor e mesmo banco: 152 OK / 0 FALHA nas duas. `node --check` ok;
  `tests/test_combate_celular_campo.py` + `tests/test_fase2_frente_a.py`: 46 passed. Nenhum `.py` tocado.
- [x] 5. `RESUMO.md` no worktree.

## Fora do escopo (achado)

Os irmãos `checar-celular.mjs` (estado `jogo-combate`), `checar-campanha-rank.mjs`, `checar-caixas-vazias.mjs`,
`checar-prova-aviso.mjs` e `checar-sobras.mjs` também cadastram sem `termo: true` e/ou pedem a Prova sem o Farol
concluído: devem ter a mesma quebra. Ficam para outra frente (um PR por frente).
