# Bot do Discord: `!narrar` aceita o código da sala

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/bot-narrar-codigo`, base `main` `8967736`.
QA do Erick (22/12): `!narrar <id-da-mesa>` exige o UUID interno, que não aparece em tela nenhuma.

## Divergência do plano (nomeada)

O pedido fala em "código de 6 letras no topo do saguão" e em `gerar_codigo`/`CODIGO_SEGUNDOS`. Isso saiu no
PR #360 (21/12): a sala agora se entra por **link** (`/?sala=<token>`, botão "Copiar link" do saguão). O token
mora nas mesmas colunas `grupos.codigo`/`grupos.codigo_expira`, gravadas por `_garantir_link`
(`app/grupo_mesa.py`), e vale 24 h (`LINK_SEGUNDOS`). Então o "código da sala" desta frente é o token do link:

- o serviço resolve pelo token, como pedido (`codigo = ?`, `codigo_expira > agora`, `state IN ('lobby','ativo')`);
- o bot aceita o token **ou o link inteiro colado** (tira o `sala=` do endereço), porque é o link que o
  anfitrião copia do saguão;
- a rota devolve também o `mesa` (id interno) e o bot passa a acompanhar por ele depois de ligar: assim uma
  partida que passe das 24 h do link não emudece no meio.

## Passos

- [x] 1. Serviço `GrupoService.resolver_mesa(identificador)` (perto de `narracao_desde`).
- [x] 2. Rota `GET /api/bot/mesas/{id}/narracao` resolve antes; sem match = mesmo 404 neutro; docstring.
- [x] 3. Bot: `!narrar <código-da-sala>` (token ou link), textos de ajuda/erro/status, docstring, README/.env.example.
- [x] 4. Testes: código em lobby, código em ativo, UUID, inexistente, expirado, sem segredo.
- [x] 5. Verificação local: testes focados, `ruff check`, `scripts/catraca.py`; `RESUMO.md`.

## Verificação local (22/12)

- `pytest tests/test_bot_discord.py tests/test_sala_espera.py tests/test_saguao.py tests/test_sala_fecha_pra_todos.py`:
  37 passaram.
- `ruff check` nos arquivos tocados: limpo. `python scripts/catraca.py`: limpo (54 acima de 12, igual à base; mypy 0).
- O teste antigo `test_narracao_so_do_narrador_em_ordem_e_com_cursor` comparava o corpo exato da resposta: ganhou o
  campo novo `mesa` (contrato ampliado, mesma exigência de igualdade — não foi afrouxado).

Estado: pronto para a mesa publicar (sem push/PR por esta sessão, conforme o pedido).
