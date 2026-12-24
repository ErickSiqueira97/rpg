# Fase: moldes de rotina — ESCOLTA ganha escolha de rota com consequência

Branch `caju/rotina-escolta-rota` (conta 2), base `fb3bfb7`. Mandato do Erick (20/12): o padrão raso
(entrar → pista → boss → matar) está extinto; um molde de `app/rotina.py` por PR. Este é o da **escolta**.

## Checkpoint (fonte da verdade)

- [x] 1. Diagnóstico: como a escolha dispara e onde a rotina entra (abaixo).
- [x] 2. Dados: bloco programático em `app/escolhas_dados.py` (30 escoltas) + ajuste mínimo de texto em `app/rotina.py`
  (commit `0c30f8f`).
- [x] 3. Testes `tests/test_rotina_escolta_mecanica.py`: 10 testes (dados ×5, motor ×2, API solo ×2, votação de mesa ×1),
  todos verdes (commit `0c30f8f`).
- [x] 4. Regressão: vizinhança (test_rotina, fase2 frentes A–G, ganchos, mapas, missões geradas, conclusão, carrossel,
  pinturas, teto de XP, bestiário) 194 passed; `ruff check app` limpo; `scripts/catraca.py` exit 0 (55 funções acima
  de 12, mypy 0 — sem subir teto). Suíte inteira: ver passo 4b.
- [x] 4b. Reconferido na sessão de fechamento (a anterior caiu durante a verificação), venv `.venv-caju`:
  `test_rotina_escolta_mecanica.py` 10 passed; `test_rotina.py` 7 passed; vizinhança ampliada (conclusão, Farol,
  missão solo, fase2 A–G, desfecho, ganchos, gerar/missões geradas, polimentos, referências, teto de XP, e todo
  arquivo que importa `escolhas`: criação, echo, grande contenção, sagas) 324 passed; `ruff check app` limpo;
  `scripts/catraca.py` exit 0 (55 funções acima de 12, mypy 0). Suíte inteira `-n 6`: 3617 passed, 22 skipped,
  1 failed — `test_carga.py::test_cem_jogadores_simultaneos` (p95 38,4 s > teto de 30 s, carga de 100 jogadores
  disputando CPU com 6 workers). Rodado sozinho: passed (31 s). Não toca escolhas/rotina; é contenção da máquina.
- [x] 5. Mensagem final.
- [x] 6. Correção do CI do PR #517 (4 vermelhos = `test_guilda_jornada.py::test_jornada_de_e_ate_s_pela_api`,
  escolta não concluía: `rotaEscolhida` False após 30 turnos). **Causa:** com `"marco": "rotaEscolhida"` na escolha,
  `marco_bloqueado` passa a recusar o crédito do narrador, e só `escolhas.registrar` cumpre o marco — mas só quando o
  texto tem o gatilho de uma saída. O jogador da jornada mira o marco ("…: rota escolhida") com teste vencido e
  nunca diz "curta"/"longa": o passo ficava preso para sempre (o mesmo vale para um jogador real que não usa os chips).
  **Correção (commit `bad4c6d4`):** a escolha presa a marco pode declarar `"padrao"` (escolta: `longa`, a volta
  segura). Com a escolha já oferecida, sem saída reconhecida e com teste vencido mirando o marco (`avanca`), o motor
  grava a saída padrão (registro `padrao: True`, evento do Diário, efeito e crédito do marco). `narrator.py` passa o
  `resolvido` do turno ao `registrar`. Testes novos em `test_rotina_escolta_mecanica.py` (padrão aplicado; sem teste,
  teste falho, antes da oferta ou ação de outro marco: nada).
  **Divergência a nomear no PR:** sem saída dita, a escolta segue a rota longa por decisão do motor (não do narrador).
  A Longa Geada (marco por `escolha_resolvida`) não declarou `padrao` e segue igual.

## 1. Diagnóstico — a escolha dispara de verdade na rotina? **Sim.**

O motor de escolhas é genérico, chaveado só pelo `roteiroId` do mundo:

- `app/escolhas.py::da_missao(world)` devolve `ESCOLHAS.get(world["roteiroId"])`; só barra a Prova (`world["prova"]`)
  e o duelo (`world["pvp"]`). Nada filtra rotina — a rotina simplesmente não tinha dado registrado.
  (O docstring dizia "rotina não têm": era descrição dos dados, não um filtro.)
- **Solo:** `app/narrator.py` (depois do `resolve_action`) chama `escolhas.registrar(mundo, texto, abertura=...)` em
  todo turno. Na abertura a escolha é oferecida (linha `⚖️ Escolha: …` + `mundo.escolhaAberta` para os chips); depois
  o texto do jogador é reconhecido pelas `palavras` da opção e o efeito é aplicado. `app/roteamento.py` marca o turno
  da escolha como turno de cena.
- **Mesa:** "toda missão abre como mesa" (`app/mesa_missoes.py`, rotina incluída). `app/grupo_votos.py` usa o mesmo
  `escolhas.da_missao`/`aberta` e aplica o efeito via `escolhas._aplicar_efeito` (PV para cada herói de pé).
- **Efeitos** (`_aplicar_efeito`): `chefe` tira `fração × vidaMax` do inimigo com `final: True`; a rotina monta
  o mundo por `new_saga_world` e o bando da emboscada é exatamente esse inimigo final (conferido: rotina-escolta-
  vespera-e → `Salteadores da Estrada Velha`, vida 8/8, `final: True`). `vida` gasta PV do herói (mín. 1).
  `pista` entra em `world.pistas`. `runas` vira `runasDaEscolha`.
- **Recompensa:** `app/turno_etapas.py::_premio_da_conclusao` soma `runasDaEscolha` quando o prêmio ainda paga Runas —
  vale para a rotina (o ramo `e_rotina` só zera o prêmio quando passou de 3 pagas no dia; aí o bônus também não entra,
  sem farm). O eco "Porque você…" sai de `escolhas.eco(world)` na tela de recompensas (`turno_etapas.py:457`,
  `recompensa.py`) e o Diário recebe o evento `tipo: escolha`.
- **Timing:** a escolha fica aberta da abertura até o jogador escolher ou a luta começar (`aberta` fecha com inimigo
  ativo). Na escolta isso coincide com o marco `rotaEscolhida` (1º marco, antes da emboscada): a rota precisa ser
  decidida antes de o bando atacar — que é o certo. Os textos dos chips citam "rota", a raiz do rótulo do marco,
  então a mesma ação que escolhe a rota também cita o marco `rotaEscolhida` para o crédito narrativo.

Conclusão: não há bloqueio; não é preciso estender o motor. Basta alimentar `ESCOLHAS` com as 30 escoltas.

## 2. Desenho

### Tabela de efeitos (por rank)

| Rank (nível) | Runas da rotina (base) | Rota curta: `runas` | Rota curta: `pista` | Rota longa: `chefe` | Rota longa: `vida` |
|---|---|---|---|---|---|
| E (1)  | 25  | 5  | sim | 0,20 | 2 |
| D (3)  | 40  | 8  | sim | 0,20 | 3 |
| C (6)  | 75  | 10 | sim | 0,20 | 4 |
| B (9)  | 125 | 12 | sim | 0,20 | 6 |
| A (13) | 200 | 15 | sim | 0,20 | 8 |
| S (18) | 300 | 15 | sim | 0,20 | 10 |

Por quê:
- **Curta = luta cheia + pressa paga.** `chefe` ausente (emboscada inteira). Runas de bônus em ~20% do prêmio base nos
  ranks baixos e no teto do sistema (15) em A/S — o teto do `escolhas` (`RUNAS_MAX = 15`) manda. A `pista` diz por onde
  o bando vai sair no trecho estreito: chega ao narrador (bloco de pistas) e aparece no Diário. (A exploração prévia
  que libera o chefe sem custo em `app/engine/chefe.py` já vem de qualquer escolha feita, então ali as duas rotas
  empatam.)
- **Longa = luta menor + desgaste.** `chefe: 0.20` (o teste de catálogo limita a 0,25; 0,20 é o valor das escolhas
  escritas de maior peso). `vida` sobe com o rank para o desgaste ser sentido (o PV do herói cresce com o nível):
  2 PV no nível 1 (~1/6 da vida) até 10 PV no nível 18. Nunca derruba: o motor deixa no mínimo 1 PV.
- Sem bônus de Runas na longa: o preço da segurança é não ganhar a gorjeta da pressa.

### Textos (por lugar, com `{por}`, `{em}`, `{de}` e o bando `LUGARES[*]["inimigos"]["escolta"]`)

Os nomes de bando variam em gênero e número ("Salteadores…", "Bando dos…"), então os textos nunca põem o bando como
sujeito de verbo: o sujeito é sempre "a emboscada de {bando}". Os textos finais estão em `app/escolhas_dados.py`
(`_ESCOLTA_*`); resumo:

- Pergunta: o carregador aponta os dois caminhos {por}: o atalho pelo trecho estreito (território de {bando}) ou a
  volta longa e segura, que cansa e atrasa. Qual rota a escolta pega?
- Curta (`curta`): diário "pegou a rota curta pelo trecho estreito {de}"; eco "chegou cedo e o destinatário pagou
  a pressa em Runas, mas a emboscada de {bando} esperava inteira no atalho"; pista de onde a emboscada sai.
- Longa (`longa`): diário "pegou a rota longa e segura {por} e sentiu o desgaste"; eco "a emboscada de {bando}
  se cansou de esperar e chegou pela metade, mas a volta custou fôlego e a gorjeta da pressa".

### Ajuste mínimo em `app/rotina.py`
- O rótulo do marco era "Rota segura escolhida" — falso quando o jogador pega o atalho. Vira "Rota escolhida".
- O beat 2 passa a dizer o preço de cada caminho (o atalho estreito e a volta longa), para o narrador apresentar a
  escolha com o mesmo peso que o motor aplica.

## Ressalva honesta (registrada por ordem do wrapper)

A auditoria julgou `escolhas_dados` FINO quando era o único tempero das missões escritas. Aqui ele é a
mecânica-assinatura do molde porque muda a vida da emboscada (luta) e a recompensa (Runas) — mas continua sendo uma
escolha binária, aplicada uma vez. A `pista` da rota curta é informação para o narrador e conta como exploração
prévia; ela não dá bônus numérico na luta (o motor de escolhas não tem esse efeito e o wrapper proíbe estendê-lo).

## Desvios

- `app/escolhas.py` foi tocado só no docstring de `da_missao` (dizia "rotina não têm", agora falso). Nenhuma linha de
  lógica do motor mudou.
- `app/rotina.py` foi tocado no mínimo: rótulo do marco `rotaEscolhida` ("Rota segura escolhida" → "Rota escolhida",
  porque o atalho também é uma rota válida) e o texto do beat 2 (o preço de cada caminho). Ids, marcos e números do
  inimigo não mudaram. Pode conflitar textualmente com os PRs irmãos que reescrevem outros moldes no mesmo `_modelos()`.
- O bloco da escolta fica no fim de `app/escolhas_dados.py`, depois do `update` das missões geradas; se outro molde
  de rotina também alimentar `ESCOLHAS`, o conflito é só de linhas adjacentes no fim do arquivo.
- A escolha é oferecida na abertura (como em toda missão do motor), não ao "chegar" no marco; ela fica aberta até a
  emboscada começar, que é o limite natural da rota.
- `scripts/catraca.py` chama `ruff` pelo PATH: foi rodado com o venv no PATH.
- Além do fluxo solo pedido, há um teste da votação de mesa (`grupo_votos.aplicar`), porque toda rotina também abre
  como mesa.
- Nos testes de API, a escolha passa pelo fluxo real (`POST /api/sagas` → turno de abertura → turno com o texto da
  rota, narrador falso); para chegar à conclusão e medir as Runas, o teste marca os 2 primeiros marcos e zera o bando
  direto no mundo salvo (atalho de teste, não do jogo) e só então manda o turno final pela API.
- `test_carga.py::test_cem_jogadores_simultaneos` falhou por tempo na suíte inteira em paralelo e passou sozinho
  (passo 4b); não foi alterado nem enfraquecido.
- `docs/mapa-do-que-falta.md` não foi tocado: não há item da escolta lá e o PR ainda não tem número (quem abre é o
  Caju). Ao abrir, vale acrescentar a linha `[x]` com o número.
