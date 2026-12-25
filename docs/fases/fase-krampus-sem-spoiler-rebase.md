# Fase — Krampus sem spoiler, atualizado para a main atual (e o Diário vazio)

Branch: `conta3/krampus-sem-spoiler-rebase` (worktree `rpg-conta3`), a partir de `origin/main` **1706f29**
(#430, Créditos). Sem push, sem PR, sem merge: a mesa publica.

Régua do Erick (22/12): o objetivo e o método de um chefe **só se descobrem durante a Caçada, por observação**.
Nenhum texto público (cartão da missão, sininho, Diário antes da hora) entrega o método; só clima e rumor.

## Checkpoint

- [x] 1. Branch criada de `origin/main` (1706f29) e cherry-pick do 8967736 → **vazio**, pulado (ver abaixo).
- [x] 2. Cobertura conferida nos textos públicos: cartão, sininho/eventos, marcos, mapa, Diário.
- [x] 3. Vazamento do Diário ainda existia → corrigido (6f1fb22) com testes (a68e6f6).
- [x] 4. Verificação da casa (resultados abaixo).
- [x] 5. Este resumo e o item no `docs/mapa-do-que-falta.md`.
- [x] 6. Rebase sobre a main `e7dc2172` (com o portão de apresentação, 23/12): testes adaptados ao portão (21b03734).
- [x] 7. Gates no head final (resultados na seção "Adaptação ao portão").

## O que o commit antigo fazia (8967736, "objetivo profundo só se descobre na Caçada")

- Reescrevia o objetivo público da campanha e do roteiro (`app/grupo_krampus.py`): sem "atos que forjaram a
  corrente", "couraça" e "Saco"; ficaram os sinos que dobram sozinhos, as crianças, o rumor de que ferro não o fere.
- Revelação progressiva nos nós do mapa e nos marcos (`app/mapas.py::pendente_visivel`, campos
  `pendenteRevelado`/`revelaQuando` em `data/mapas/missao-grupo-krampus.json`): o nó da corrente mostra um lugar
  até `correnteRevelada`; o destino do Krampus mostra um lugar até `couracaRompida`.
- A cena de observação (`app/mesa_couraca.py::_observar_primeira_partida`): a primeira partida de um elo da vila
  faz o Krampus cambalear, liga `correnteRevelada` e dá ao narrador o beat da cena só naquela rodada.
- Testes em `tests/test_krampus_sem_spoiler.py`.

## O que mudou no rebase

**Nada do 8967736 precisou entrar: ele já está na main como #399 (59c3473), idêntico.** O cherry-pick
conflitou em 4 arquivos só porque os Elos (#429/#436) cresceram por cima do mesmo código: o contador
"(faltam N de M elos)" em `pendente_visivel`, `_quebrar_da_vila` separado de `_julgar`, o campo `contador`
no JSON do mapa e o teste com a contagem. Resolvido com a versão da main nos 4 arquivos (a main é superconjunto
do commit antigo); o resultado ficou sem diferença → `git cherry-pick --skip`. Nada do #399, #429 ou #436
regrediu.

Divergência do brief, nomeada: o brief pedia a base `ssh/main`; o ref local `ssh/main` estava parado em
412f891 (#436) e a main real já tinha 1706f29 (#430, Créditos), então a base é `origin/main` 1706f29 (via
`git fetch` HTTPS; o remoto ssh segue cortado pelo proxy).

## Cobertura da régua nos textos públicos (sondagem do payload real da 1ª rodada, 2 jogadores, modo fake)

| Superfície | Estado |
|---|---|
| Cartão da campanha (`historias_publicas`: objetivo, resumo dos atos) | limpo (#399, teste já existente) |
| Sininho / chamada do evento (`app/eventos.py::chamada`, `data/eventos/grimdale-natal.json`) | limpo: só título do evento e das missões |
| Objetivo da mesa e marcos no painel Missão | limpos: textos neutros ("Chegar à orla do Círculo de Correntes", "A Pedra do Sino, no fim da noite") |
| Mapa (títulos dos nós) | limpo (#399) |
| **Diário da mesa — Pessoas** | **vazava**: a 1ª rodada abria com os cinco portadores dos elos ("Dona Celeste, a viúva do sineiro", "Bento Mó, o herdeiro do moleiro", "Rui Tranca, o herdeiro do porteiro", "a anciã Benedita das Candeias", "os velhos Abílio e Dorvalino"), todos "na cena": uma pessoa por elo, a estrutura do enigma antes de conhecer alguém |
| Diário da mesa — Pistas | vazio na abertura (ok) |

### A causa e a correção do Diário

`app/engine/npcs.py::_atores_presentes_no_painel` (Fase 1d) põe no painel todo ator **presente** na cena, para o
"Falar com". O Diário da mesa (`static/grupo-ferramentas.js::diarioDaMesa`) lia essa mesma lista como "quem você
conhece". Na mesa do Krampus os cinco atores dos elos estão na vila desde o começo → Diário pré-preenchido.

Correção (6f1fb22): quem entra no painel **só por presença**, sem pista dele achada e sem revelação, leva
`conhecido: false`; o `diarioDaMesa` deixa essa pessoa de fora. A marca cai assim que a mesa acha uma pista da
pessoa ou a revela; NPC que o narrador registrou no mundo nunca leva a marca. O painel da cena e o chip
"Falar com" não mudam. **Estado do Diário agora: nasce vazio e só registra quem a mesa já conheceu e as pistas
já achadas.**

Testes (a68e6f6): `tests/test_krampus_diario_vazio.py` (unidade pela visão do herói + payload real da 1ª rodada
pela API) e `tests/js/diario-mesa-vazio.test.mjs` (a função da tela, tirada do próprio arquivo). Provado que os
4 testes de Python **falham sem a correção** e passam com ela.

### Resíduos (fora do escopo, para o Caju decidir)

Só no JSON, nunca pintados na tela: `historias_publicas()["marcos"]` e `meuMundo.marcosConclusao` levam o rótulo
"A couraça de elos do Krampus rompida" (a tela só mostra rótulo de marco cumprido), e
`meuMundo.pontosDeInteresse.abertos` leva ids `elo_*-conversar` (a mesa não pinta; a missão solo só pinta essa
lista quando não há objetivos, e o Krampus tem). Quem abrir o devtools vê; mexer nisso toca o contrato de outras
missões.

## Verificação (venv `venv-verif`, `TMPDIR=tmp-testes`)

- `ruff check .` → All checks passed.
- `python scripts/catraca.py` → saída 0 (complexidade: 54 funções acima de 12, no teto; mypy no motor: 0 erros).
- `node --test tests/js/*.test.mjs` → 322/322.
- pytest focado + vizinhança (68 arquivos: krampus, grimdale, eventos, diário, grupo, npcs, presença, painel,
  pontos, mapa, identidade e todo teste que usa `mundo_publico`), `-n 4`: **2286 passed, 2 skipped** em 5 min 24 s, saída 0.

## Adaptação ao portão de apresentação (cartão 14, 25/12)

Na main de 23/12, `_atores_presentes_no_painel` só põe no painel quem a narração exibida já citou
(`app/engine/apresentacao.py`, `world["apresentados"]`). Os 3 testes Python desta frente eram de antes do
portão e quebraram: o mundo fabricado não registrava apresentados, e o narrador falso nunca cita ninguém.

**O fluxo real está íntegro**: a abertura e cada rodada da mesa passam pelo mesmo `_narrar`
(`app/grupo_narracao.py`), que chama `apresentacao.recuperar` + `apresentacao.registrar(mundo, texto)` antes
de gravar o mundo; o solo faz o mesmo em `app/narrator.py` e a recarga em `app/db.py`. Só os testes mudaram:

- Unidade: o mundo passa por `registrar` com uma narração que cita os cinco pelos nomes públicos. A premissa
  agora é "a narração já apresentou os cinco; ninguém é conhecido; o Diário nasce vazio". As asserções seguem
  as mesmas (os 5 no painel com `presente` e `conhecido is False`, Diário `[]`, sem pistas; uma pista torna
  conhecida só Dona Celeste).
- Payload da 1ª rodada: Diário vazio, sem pistas e sem termos do método nos marcos. Saiu a asserção "a cena
  tem gente", que dependia de o narrador falso citar alguém.
- Teste novo pelo caminho de verdade: o narrador falso, roteirizado, abre a mesa citando Dona Celeste; o
  `_narrar` real registra a apresentação; o GET `/api/grupos/{gid}` a mostra no painel com `conhecido is False`
  e fora do Diário. Esse caminho foi preferido a gravar `world_json` direto na store.
- Mutações: sem o roteiro, o teste novo falha; sem a marca `conhecido` em `npcs.py`, 3 dos 5 falham.

Gates (venv `venv-verif`, `TMPDIR=~/workspace/tmp-c14`):

- pytest, 18 arquivos (`test_krampus*`, `test_npc_apresentado`, `test_grupo*`, `test_grimdale_natal`; todos os que
  testam `mesa_couraca` estão nesse conjunto), `-n 6`: **266 passed**, saída 0. `test_csp_estilo`: 1 passed.
- `node --test tests/js/diario-mesa-vazio.test.mjs`: 2/2; `tests/js/*.test.mjs`: 368/368.
- `ruff check .`: limpo. `python scripts/catraca.py`: saída 0 (54 acima de 12, no teto; mypy 0).
- `python scripts/anti-ia/trava_padrao.py --base e7dc2172`: saída 0 (nenhum CSS nem texto do Vale mudou).
