# Fase — Cartão 128: Diamante só vem de compra

Regra do Erick (decisão fechada): **Diamante só vem de dinheiro real** (compra na Loja via Mercado Pago).
Defeito provado jogando: concluir missão paga **+5 Diamantes** (Escoltas; Farol do Quati em 24/12; Prova da Guilda
5 → 10 e Feira das Horas Vagas 10 → 15 em produção, 25/12, prova da Sol). Branch `caju/diamantes-128-fontes`,
criada da main `74034f48`. A mesa publica (sem push nem PR daqui).

## Inventário das fontes (main `74034f48`)

Busca: todo `_wallet_apply`/`wallet_apply` com `"diamantes"` e valor positivo, todo `INSERT`/`UPDATE` em
`wallets`/`wallet_transactions`, e todo chamador de `pagar_recompensa` em `app/` e `scripts/`.

### Fonte única do fechamento de missão (FECHADA)

| # | Arquivo/linha | Valor | Gatilho | Destino |
|---|---|---|---|---|
| F1 | `app/wallet.py:20-23` `RECOMPENSAS` + `:44-46` `pagar_recompensa()` (chave `recompensa:diamantes:{missao_id}`) | +5 (missão) / +10 (saga) | qualquer conclusão que chame `pagar_recompensa` | **fechada** (crédito de Diamantes sai; Runas e a chave `recompensa:missao:{id}` iguais) |

Vias que passam por F1 (todas fechadas junto):

| Via | Arquivo/linha | Gatilho | Evidência |
|---|---|---|---|
| V1 missão solo (contrato, escolta, rotina paga, Feira, Farol…) | `app/turno_etapas.py:405-414` `pagar_conclusao` | concluir missão solo | Feira 10 → 15, Escoltas, Farol do Quati |
| V2 Prova da Guilda | mesma via V1 (`app/narrator.py:605` → `pagar_conclusao`) | concluir a Prova | Prova 5 → 10 |
| V3 ato de saga | V1 com `memory.tipo == "saga"` (+10) | concluir ato de saga | código |
| V4 noite de campanha em grupo | `app/grupo_narracao.py:524-531` `_recompensar` (`origem="grupo"`) | fim de ato da noite | `tests/test_fase1d_campanha_frente_a.py:144` pinava "+5 Diamantes (conclusão da noite)" |
| V5 missão de mesa (grupo nas missões) | `app/mesa_missoes.py:151` → `pagar_conclusao` | conclusão da missão em mesa | código |

Exibição ligada a F1 (sai junto):

- `app/turno_etapas.py:413-414` `world["diamantesGanhos"]`, `:429-435` `ORIGEM_DIAMANTES`/`linha_diamantes`,
  `:479-481` linha "+N Diamantes (…)" no fim.
- `app/grupo_narracao.py:529-531` linha "+5 Diamantes (conclusão da noite)" na mensagem da mesa.
- `app/recompensa.py:83-89` contador de Diamantes na tela de recompensas.
- `static/app.js:6474-6477` comemoração "+N Diamantes"; `static/recompensa.js:80-85` contador.
- "Como ganhar" da Loja: `app/shop.py:264-272` manda `RECOMPENSAS`; `static/loja.js:83-85` e
  `static/index.html:1114` dizem "Também vêm jogando…" → texto novo: Diamantes só de compra.
- `static/diamantes.js:148` "Por enquanto, eles vêm só jogando." e `:155` / `app/carteira_store.py:127`
  "o que você ganhar jogando abate a dívida" — promessas que deixam de valer.

### Conferidas e sem Diamante (nada a fazer)

| Lugar | O que credita | Nota |
|---|---|---|
| `app/memory_store.py:256` retorno diário | Runas + cosmético | cumpre "retorno é Runas, nunca Diamantes" |
| `app/retorno.py:75` convite | conjunto cosmético | não é moeda |
| `app/rotas_arvore.py:64` | Runas (troca de técnica) | — |
| rotina sem pagamento (`turno_etapas.py:539-543`) | nada | já não chamava `pagar_recompensa` |
| Torre, ligas/ranqueada, caçadas, votos, Krampus/eventos, contratos, conquistas/bestiário | nenhum `wallet_apply` | Fragmentos/Gemas são moedas próprias; nenhum caminho toca `diamantes` |
| `scripts/gerador/entrada.py:369` | — | o importador já proíbe `diamantes` em missão nova |

### Mantidas (compra ou admin)

| # | Arquivo/linha | Valor | Gatilho | Destino |
|---|---|---|---|---|
| M1 | `app/pagamentos_store.py:307-310` (chave `compra:{pedido}:credito`) | `diamonds` do pacote (100/250/550/1200; Pro 300; Inicial 200) | pagamento aprovado no Mercado Pago | **mantida (compra)** |
| M2 | `app/pagamentos_store.py:407-408` (chave `compra:{pedido}:devolucao:{n}`) | o que o estorno tirou | contestação ganha: compra mantida | **mantida (devolve compra)** |
| M3 | `app/carteira_admin.py:29-31` (`source_type="admin"`) | livre | terminal do servidor | **mantida (admin)** |
| — | `pagamentos.py:26-35` campo `bonus` | % só exibido | pacote pago | é compra; tabela de pacotes intocada |

### Para a mesa (não fechadas)

- **A1. Dívida de estorno sem caminho de quitação pelo jogador.** O desenho do PR #145 dizia "o que ganha jogando
  abate a dívida". Sem Diamante de missão, e com a conta endividada bloqueada para comprar pacote, a dívida só cai
  por contestação ganha ou concessão admin. O mecanismo (`_quitar_divida`) fica como está; só o texto ao jogador
  deixa de prometer "jogando". A mesa decide com o Erick se a conta endividada pode comprar para quitar.

## O que mudou

- `app/wallet.py`: `RECOMPENSAS` só com Runas (50/80); `pagar_recompensa` credita só as Runas (chave
  `recompensa:missao:{id}` igual) e perdeu o parâmetro `user_id`, que só servia ao crédito de Diamantes.
- `app/turno_etapas.py`: sem `diamantesGanhos` (e o campo antigo de um mundo salvo é descartado na conclusão), sem
  `ORIGEM_DIAMANTES`/`linha_diamantes`, sem a linha "+N Diamantes" no fim.
- `app/grupo_narracao.py`: a mensagem "Recompensa de X" da noite não tem mais Diamantes.
- `app/recompensa.py`: `recompensa["diamantes"]` sempre `None` (o `static/recompensa.js` já não desenha nulo).
- `static/app.js`: sai a comemoração "+N Diamantes"; `loja.js` v14 e `diamantes.js` v10 (cache do celular).
- Textos: "Como ganhar" (`index.html`) = "Só se compram, na aba Diamantes, e valem para a conta toda. Jogar não dá
  Diamantes."; aba Diamantes fechada = "A compra de Diamantes ainda não abriu."; aviso de dívida (`diamantes.js` e
  `carteira_store.py`) sem a promessa de abater jogando. Vale da casa: 0 achados.

## Checkpoint

- [x] Inventário (este documento, primeiro commit).
- [x] F1 fechada no `wallet.py` + vias V1–V5 e a exibição no servidor.
- [x] Textos ao jogador ("Como ganhar", aba Diamantes, dívida) e cliente.
- [x] Testes antigos atualizados para a regra nova (5 arquivos, nomeados no relatório).
- [x] Teste-trava `tests/test_diamantes_so_compra.py` (9 testes; os 9 caem contra o código da main).
- [x] ruff limpo, catraca exit 0, varredura final.
- [x] Suíte focada (86 arquivos): 1712 passaram, 1 pulado (`test_postgresql_migration`, pede PostgreSQL; o CI roda).
  JS do CI (`node --test tests/js/*.test.mjs`): 360/360.
- [x] Relatório `~/workspace/orquestracao-claude/diamantes-128-resultado.md`.
