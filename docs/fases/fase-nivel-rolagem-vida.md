# Subida de nível com rolagem de vida do jogador

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/nivel-rolagem-vida`, base `main` `cfc57f97`.
Conta 2. **Sem push**: a mesa publica e abre o PR (título e corpo no fim deste documento).

## Origem

Jogador real subiu para o nível 2 no meio do jogo: PV máximo 11 → 18 (+7), PV atual continuou 5. O dono (23/12)
transformou a subida de vida em mecânica: o momento "Você subiu para o nível N — rode o dado para subir sua vida",
o jogador rola o dado de vida, o valor entra na hora no PV máximo **e** no PV atual (sem passar do máximo), em
qualquer lugar, inclusive no meio da batalha.

## Como o sistema fazia antes (conferido no código, `cfc57f97`)

- **Onde:** `app/engine/sheet.py::grant_xp`, chamado em 6 lugares (conclusão solo e guardião em
  `app/turno_etapas.py`, Chamado do Poço em `app/narrator.py` e `app/rotas_sagas.py`, ato da mesa em
  `app/grupo_narracao.py`).
- **Qual dado:** `hit_die(classe)` = `CLASSES[classe]["dv"]` (d6 a d12, pela classe; a Via não muda o dado).
- **Conta:** `hp_per_level` = **média fixa** `dv // 2 + 1` + modificador de Vigor + Robustez do rochoso (+1 até o
  nível 10), mínimo 1. **Nada era rolado**: o d10 do Espadachim dava sempre 6 + Vigor.
- **Onde aplicava:** só em `sheet["vidaMax"]`. O PV atual vive no mundo de cada missão (`world["vida"]`); o próximo
  turno só copiava o máximo novo (`sincronizar_vida_max`) e cortava a vida nele — por isso o 5/18 do relato.
- Fora da missão não existe PV atual: a missão nova começa cheia com o `vidaMax` da ficha.

## Divergência do plano (nomeada)

O desenho supõe que o sistema já rolava o dado ("se hoje o sistema já rola o dado automaticamente..."). **Não
rolava: era média fixa.** Não dá para ter as duas coisas ao pé da letra (rolagem do jogador e conta igual).
Escolha desta frente: **a conta continua peça por peça** — o mesmo dado da classe, o mesmo modificador de Vigor, a
mesma Robustez, o mesmo mínimo 1 — e **só a parte do dado deixa de ser a média fixa e passa a ser a face rolada**.
Consequência: o valor esperado por nível cai 0,5 PV (d10: média fixa 6, média da rolagem 5,5) e aparece variação
entre heróis. Se o dono preferir manter a média fixa, a troca é uma linha (`ganho_de_vida` em `sheet.py`) e o
momento continua igual. **Gate do dono.**

## Desenho técnico

- Ficha ganha `vidaPendente` (níveis esperando a rolagem, em ordem) e `vidaRolada` (`{"nível": face}`).
- `grant_xp` não soma mais PV: anota o nível em `vidaPendente`. Nada se perde se a tela fechar: a pendência é da
  ficha, no banco.
- `POST /api/personagens/{id}/vida-nivel`: rola **um** nível (o menor pendente), soma no `vidaMax` e no PV atual de
  cada missão solo em andamento do herói (sem passar do novo máximo; herói caído a 0 PV não levanta). Devolve dado,
  face, conta e PV antes/depois. Várias subidas = várias chamadas, uma por nível.
- O dado é **determinístico por herói e nível** (`roller("vida|<herói>|<nível>")`, com o segredo do servidor):
  repetir o pedido (outra aba, turno que regravou a ficha velha) dá a mesma face — não há rerrolagem.
- Recontas da ficha (`apply_sheet_traits`) usam a face guardada; nível sem face (fichas antigas) segue com a média.
- Tela: módulo tardio `static/vida-nivel.js` (+ `.css`), fora da primeira tela. Abre depois do turno, ao entrar na
  missão e no saguão quando a ficha tem pendência. Não trava o turno: o turno não espera a rolagem.

## Passos

- [x] 1. Mapear o sistema de hoje e registrar (acima).
- [x] 2. Motor: `grant_xp` com pendência, rolagem, recontas com face; testes focados (`95099f52`).
- [x] 3. Rota de rolagem + aplicação no PV atual das missões solo e da mesa ativa; testes (`95099f52`).
- [x] 4. Textos (linha de nível, recompensa, ficha) coerentes com a rolagem (`95099f52`, `3611086e`).
- [x] 5. Tela: momento da rolagem (turno, volta à missão, saguão, mesa), 360×640, 412×892, 1366×768 (`1011369e`,
  `3611086e`).
- [x] 6. Provas: ruff, catraca, testes focados, playtest com prints (abaixo).
- [x] 7. Mapa do que falta, resumo e corpo do PR.

## O que mudou

| Arquivo | Mudança |
|---|---|
| `app/engine/sheet.py` | `grant_xp` anota o nível em `vidaPendente`; `rolar_vida_pendente`, `niveis_pendentes`, `vida_max_da_ficha`, `semente_da_vida`; `hp_per_level(..., face=None)` (sem face = média de antes); `apply_sheet_traits` reconta com as faces |
| `app/rotas_personagens.py` | `POST /api/personagens/{id}/vida-nivel`; `aplicar_vida_nas_missoes` (sagas solo + mesa ativa); o respec mantém a pendência e, na mesma classe, as faces |
| `app/engine/explicar.py` | a linha "▲ Nível N!" chama para o dado em vez de anunciar um ganho que ainda não houve |
| `app/recompensa.py` | o cartão de nível da tela de fim lista "Dado de vida para rolar: d10 + Vigor" |
| `app/rotas_comum.py` | texto da ficha: "d10 rolado ao subir de nível + Vigor (na média, +N PV por nível)" |
| `app/grupo_mesa.py` | o topo da mesa leva `personagemId` e `vidaPendente` |
| `static/vida-nivel.js` + `.css` (novos, tardios) | o momento: título, dado (silhueta por faces), rolagem encenada, conta do servidor, PV antes/depois, sequência por nível; Esc adia; movimento reduzido sem giro |
| `static/app.js` | `momentoDaVida` depois do turno (forçado), ao voltar à missão, no saguão e pela mesa; HUD e painel sobem o PV na hora; o selo "Nível N!" cede ao momento quando há rolagem |
| `static/grupo.js` | a mesa abre o momento quando o topo traz pendência |
| `static/vida-nivel.css` | no celular, o momento é folha que sobe de baixo (como as confirmações), não tela cheia; a regra mora no módulo tardio e vence a de `ux.css` por especificidade (primeira tela intocada) |
| `scripts/ux/checar-vida-nivel.mjs` (novo) | o playtest de tela |
| testes | `tests/test_nivel_rolagem_vida.py` (novo); `test_racas_na_faixa`, `test_playtest_1512` e o stub de `tests/js/entrada-saguao` acompanham a regra nova (nenhuma asserção enfraquecida: a de "valor fixo" virou a do dado, e a de PV igual ao `blank_sheet` virou "reconta = soma das rolagens") |

## Casos cobertos

- **Fora da missão:** o saguão abre o momento já na entrada do jogo; a pendência vem em `/api/personagens`.
- **PV cheio:** o atual acompanha o ganho e não passa do novo máximo (teste de API).
- **Subidas múltiplas:** uma rolagem por nível, do menor ao maior, sem perder nenhuma (motor, API e tela).
- **Fechou no meio:** a pendência é da ficha, no banco; Esc fecha, recarregar reabre (tela). O fim do turno reabre
  sempre; saguão/entrada não insistem na mesma visita.
- **Turno não trava:** o turno não espera a rolagem; o turno seguinte joga e mantém o máximo novo (API e tela).
- **Herói caído (0 PV):** o nível não o levanta; o ganho fica no máximo. Duelo e treino (PV nivelado) ficam de fora.
- **Sem rerrolagem:** a face é determinística por herói e nível (com o segredo do servidor); ficha regravada por um
  turno em voo rola o mesmo número de novo.

## Provas

- `pytest tests/test_nivel_rolagem_vida.py tests/test_racas_na_faixa.py tests/test_playtest_1512.py
  tests/test_fase2_frente_c.py tests/test_progressao.py`: verdes (9 novos).
- `node --test tests/js/*.test.mjs`: 329/329.
- `ruff check app` limpo; `python scripts/catraca.py`: complexidade 54 (igual), mypy no motor 0.
- Playtest `checar-vida-nivel.mjs` (servidor falso, 8793): **53/53 OK**. Prints em
  `tmp-testes/vida-nivel/`: `vida-missao-{antes,depois,segue}-{360x640,412x892}.png`,
  `vida-saguao-{antes,nivel2,fim}-{412x892,1366x768}.png`.
- Suíte completa (`pytest -n 10 --dist loadfile tests/`, head `0ae3983d`): **6380 passed, 42 skipped, 2 failed**.
  `test_ux5_celular::test_modais_em_tela_cheia...` pegou o seletor do `ux.css` que eu tinha mudado: corrigido na
  causa (a regra saiu do `ux.css` e foi para o `vida-nivel.css`), teste verde sem alteração.
  `test_carga::test_cem_jogadores_simultaneos` (p95 48 s sob a suíte paralela): flake de carga conhecido desta máquina;
  sozinho passa (31 s). Rodados de novo depois da correção: `test_ux5_celular`, `test_peso_do_front`, `test_csp_estilo`,
  `test_cota_estaticos`, `test_carga` verdes; checador 53/53 de novo.

## Fora desta frente (nomeado)

- Respec de classe: as faces de outro dado não valem; esses níveis voltam à média.
- Duelo nivelado e heróis prontos seguem a média fixa (não há rolagem para eles).

## Andamento

- 23/12: passos 1 a 7 concluídos; suíte completa e checador verdes (ver Provas). **Sem push**: a mesa publica.

## PR (pronto para a mesa abrir)

**Título:** Subida de nível com rolagem de vida: o jogador rola o dado e o ganho entra no PV máximo e no atual

**Corpo:**

Pedido do Erick (23/12), a partir do relato de jogador (nível 2 no meio do jogo: PV máximo 11 → 18, atual parado em 5).

- Ao subir de nível, em qualquer lugar, abre "Você subiu para o nível N — rode o dado para subir sua vida"; o jogador
  rola o dado da classe; o ganho entra **na hora** no PV máximo e no PV atual das missões em andamento (sem passar do
  máximo), inclusive no meio da batalha. Várias subidas: uma rolagem por nível. Fechou no meio: a pendência fica na
  ficha e o momento volta. O turno não espera a rolagem.
- Documento da fase: `docs/fases/fase-nivel-rolagem-vida.md`.

**Divergência do plano (gate do Erick):** o desenho supunha que o sistema já rolava o dado. Não rolava: o ganho era
**média fixa** (`dv // 2 + 1` + Vigor + Robustez, mínimo 1). Mantive a conta peça por peça e troquei só a média pela
face rolada. Efeito: o valor esperado cai 0,5 PV por nível (d10: 6 → 5,5) e há variação entre heróis. Voltar à média
com o momento intacto é trocar uma linha em `hp_per_level`.

Provas: testes focados novos (`tests/test_nivel_rolagem_vida.py`), suíte completa, `ruff`, catraca, node 329/329 e o
checador `scripts/ux/checar-vida-nivel.mjs` 53/53 em 360×640, 412×892 e 1366×768.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
