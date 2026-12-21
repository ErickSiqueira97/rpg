# Fase — Moldes de rotina: a CAÇADA ganha rastros em dois tempos

Branch `caju/rotina-cacada-rastros` (conta 2), base local `fb3bfb7`. Frente: um molde de rotina por PR
(mandato do Erick, 20/12: o padrão raso entrar → pista → boss → matar está extinto). Este PR mexe só no
molde da **caçada SRD** (`MODELO_CACADA` + `_montar_cacada` em `app/rotina.py`).

## Diagnóstico (antes)

- `ROTINAS` tem 231 contratos: 4 moldes × 5 lugares × 6 ranks (120) + **111 caçadas** (uma por criatura SRD
  de `data/bestiario.json`, seção `srd`, no rank e no lugar dela). A auditoria contou 50; a base atual tem 111.
- A caçada era o esqueleto raso `[narrativo, inimigo, final]`: "rastro → criatura → destino do covil". O beat
  do rastreio era instrução narrativa ("um teste de rastreio ou de conhecimento diz o que esperar") e nenhum
  sistema era acionado. Nenhuma das 231 rotinas declarava `caca`.
- O motor já sustenta uma camada de caça simplificada (`app/caca.py`): o roteiro declara em `caca` a espécie
  e uma pista ancorada num marco (com condição); a Percepção passiva do herói contra o limiar do rank (ou um
  teste investigando) faz perceber; perceber marca a espécie como **avistada** no bestiário e escreve no Diário.

## Desenho — as duas pistas

Montadas em `_montar_cacada`, por uma função nova `_pistas_da_cacada(cid, ficha, lugar)`, com a **própria
criatura do contrato** como espécie (`especie = cacada.inimigo_id(cid)`, que resolve no bestiário):

| Ordem | Pista | `onde` | `condicao` | Texto (montado da ficha e do lugar) |
|---|---|---|---|---|
| 1ª | **o rastro esquenta** | `rastroAchado` | `apos_marco:rastroAchado` | perto do covil, sinais inequívocos por tipo de criatura (besta, monstruosidade, humanoide, aberração) + o lugar |
| 2ª | **sinais frescos** | `rastroAchado` | `qualquer` | o campo `pista` da ficha + um detalhe de frescor por tipo de criatura |

Nenhum texto nomeia a criatura (mesma regra do importador: a pista é o sinal, não o nome).

### Por que a ordem é "esquenta" antes de "frescos" (achado do motor)

`app/caca.py::depois_da_acao` pula a espécie que já está em `vistas`, e as duas pistas são da mesma espécie.
Na ordem ingênua (frescos, esquenta), depois do marco os sinais frescos continuam valendo (o marco cumprido
conta como "no lugar") e venceriam sempre — o texto do rastro que esquenta nunca apareceria. Com a ordem
(esquenta, frescos), as duas ficam vivas sem tocar no motor:

- **antes** de achar o rastro (no ponto `rastroAchado` do mapa): a condição da 1ª é falsa → valem os sinais
  frescos (percebe sozinho pela passiva, ou fica "algo a investigar" e um teste de procura com sucesso revela);
- **depois** do rastro achado, se a criatura ainda não foi avistada: vale o rastro que esquenta.

Em qualquer dos dois tempos, perceber marca a criatura como avistada **antes do encontro** (o próximo marco é
`criaturaVencida`, o combate).

## Beats e objetivo

O texto do molde passa a tratar rastrear como o jogo: o objetivo fala em seguir os rastros até o covil; o
beat 2 explica os dois caminhos (olho bom lê sozinho; senão investiga com teste); o beat 3 é o rastro que
esquenta e quem leu os sinais escolhe o terreno do encontro. Marcos, pendentes do mapa, títulos e ids
**não mudam** (banners, quadro e progresso dependem deles).

## Limite declarado (fora deste PR)

- A camada completa da caça — rastros acumulados revelando a toca no mapa; no encontro, registrar / enfrentar /
  **adestrar** — é lapidação do motor que ainda não existe (itens 4 e 5 da auditoria do Duet 2704). Este PR
  entrega a caça simplificada que `app/caca.py` já sustenta.
- O motor usa um limiar por rank para a espécie, não por pista: "inequívocos" é o texto do segundo tempo, não
  um teste mais fácil. Pista com limiar próprio seria mudança no motor (fora do caminho da caçada).
- A espécie é percebida uma vez por missão: quem leu os sinais frescos não recebe o segundo texto.

## Checkpoint

- [x] Passo 0 — leitura (wrapper, padrão, auditoria §4, `app/rotina.py`, `app/cacada.py`, `app/caca.py`) e
  diagnóstico; este doc.
- [x] Passo 1 — `MODELO_CACADA` (objetivo/beats), `SINAIS_POR_TIPO`, `_pistas_da_cacada` e `caca=` em
  `_montar_cacada` (commit `b06b06e`). Os 4 outros moldes montam como antes.
- [x] Passo 2 — `tests/test_rotina_cacada_mecanica.py` (7 testes): as 111 caçadas têm 2 pistas da própria
  criatura (resolve no bestiário), ordem e condições dos dois tempos, texto sem nomear a criatura, nenhuma das
  120 outras rotinas com `caca`, e o motor (`caca.depois_da_acao`) percebendo nos dois tempos.
- [x] Passo 3 — regressão: `tests/test_rotina.py` + bestiário/SRD/banners/narrador (110 passaram);
  `ruff check app` limpo; `scripts/catraca.py` exit 0 (55 funções acima de 12, mypy 0, teto não subiu — a
  catraca precisa do `ruff` do venv no PATH).
- [x] Passo 4 — item no `docs/mapa-do-que-falta.md` (Etapa 3 do SRD, sob a Caçada), com a branch no lugar do
  número do PR (o Caju abre).
