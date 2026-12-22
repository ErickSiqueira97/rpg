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

- [ ] 1. Serviço `GrupoService.resolver_mesa(identificador)` (perto de `narracao_desde`).
- [ ] 2. Rota `GET /api/bot/mesas/{id}/narracao` resolve antes; sem match = mesmo 404 neutro; docstring.
- [ ] 3. Bot: `!narrar <código-da-sala>` (token ou link), textos de ajuda/erro/status, docstring, README/.env.example.
- [ ] 4. Testes: código em lobby, código em ativo, UUID, inexistente, expirado, sem segredo.
- [ ] 5. Verificação local: testes focados, `ruff check`, `scripts/catraca.py`; `RESUMO.md`.
