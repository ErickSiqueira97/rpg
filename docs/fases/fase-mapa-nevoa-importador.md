# Fase Mapa: névoa de exploração e padrão do importador

PR 6, "Explorar a Névoa". Documento vivo: é a fonte da verdade desta frente. Quem continuar lê este arquivo e
segue do **Checkpoint**.

- Branch: `caju/mapa-nevoa-importador`. Base: `d0783e4` (main mais recente em 20/12/2026, conferida com `git fetch`).
- Sem push e sem PR daqui: o Caju revisa, sobe e abre o PR.

## Decisão (Erick, 20/12)

A névoa que revela conforme o herói explora é do desenho aprovado da "Carta que se desenha" e faz parte do
**padrão completo da missão**: toda missão importada já nasce com ela funcionando.

## Estado atual (conferido no código)

- `app/mapas.py::mapa_da_missao` manda **todos** os objetivos com nome, lugar e tarefa, desde o primeiro turno.
- O mapa da saga já tem névoa: lugar não revelado vira "Terra incógnita N", "Sob a névoa", ícone `nevoa`, losango
  tracejado com o número e um item só na lista em texto.
- O save já guarda a exploração: `world["locaisVisitados"]` (`registrar_visita`, ao fim de cada turno e em cada
  viagem do motor) e `world["progressoConclusao"]`.
- O importador escreve `data/mapas/missao-<id>.json` com entrada e objetivos, sem nada sobre névoa.
- Folga de peso antes de mexer: primeira tela 236,8 de 240 KB; CSS tardio (onde está o `mapa.css`) 9,98 de 10 KB.

## Desenho da revelação

**Um ponto está revelado quando:** é a partida; é onde o herói está; já foi visitado; o objetivo dele foi cumprido ou
pulado; é o **próximo objetivo** (o rumo); ou fica no mesmo lugar (mesmo nome) de um ponto já visitado. Todo o resto
fica sob a névoa. Nenhuma dessas condições volta atrás, então recarregar não "desvê" nada.

- **Sem estado novo no mundo.** A revelação sai de `locaisVisitados` e `progressoConclusao`, que já persistem. Um
  terceiro registro poderia discordar dos dois, e saves abertos ganham a névoa certa sem migração.
- **Ponto sob a névoa** usa a linguagem da saga: "Terra incógnita N", "Sob a névoa", ícone `nevoa`, sem objetivos
  nem contador. Continua contando no "N de M objetivos".
- **Gente e objetos:** aparece o que a história já contou (NPC visto, objeto largado). Objeto que segue onde o
  roteiro o pôs, num ponto ainda sob a névoa, não aparece.
- **Na carta:** um véu com a cor do papel cobre o desenho, com clareiras de borda suave nos pontos revelados (menor
  no próximo objetivo). O véu fica **abaixo** de caminhos, marcos, rótulos e "Você está aqui", e tem o tamanho da
  carta: não mexe no enquadramento. Mapa todo explorado fica sem véu.
- **Dado da névoa:** `"nevoa": {"raio": N}` no arquivo do mapa, o tamanho da clareira, calculado da distância entre os
  pontos. O importador emite; mapa sem o campo usa a mesma conta na hora. Assim nenhuma missão antiga é reprovada.

## Plano

1. Este documento (primeiro commit).
2. `app/nevoa.py` e a ligação em `app/mapas.py`, com testes.
3. Desenho em `static/mapa.js` e `static/mapa.css`, com teste JS, compensando o peso.
4. Importador: campo `nevoa`, autoconferência, checklist, `LEIA-ME.md` e o mapa da Missão 02 igual ao que ele gera.
5. Prints em 360×640, 412×892 e 1366×768 e verificações completas.

## Checkpoint

- [x] Passo 1: documento da fase.
- [x] Passo 2: `app/nevoa.py` + ligação em `app/mapas.py` (`fd96878`).
- [x] Passo 3: véu com clareiras em `static/mapa.js`/`static/mapa.css` (`c0d6d5b`).
- [x] Passo 4: importador emite `nevoa`, checklist confere, `LEIA-ME.md` e mapa da Missão 02 (`a4439da`).
- [x] Passo 5: prints nos três tamanhos (`95268a7`, `scripts/ux/checar-nevoa.mjs`) e verificações.

## Fechamento (revisão do Caju, 20/12)

A sessão da conta 3 caiu no fim por **401 (token OAuth da conta expirado)** depois do
commit 4/5; o fechamento abaixo é da revisão do Caju sobre a branch pronta:

- Focados da névoa/importador/peso/paleta: **432 verdes** (`test_nevoa.py`,
  `test_gerar_missao.py`, `test_missoes_geradas.py`, `test_peso_do_front.py`,
  `test_paleta_fixa.py`).
- Varredura ampla de mapa/saga/pontos/viagem/missões: **382 verdes**.
- Testes JS: **261/261**. `ruff check app` limpo. Catraca exit 0, `docs/catraca.json`
  intocado. Primeira tela dentro do teto de 240 KB (peso verde na suíte focada).
- Suíte Python completa e job de PostgreSQL: ficam para o CI.
- Push e abertura do PR: pelo Caju, via conector GitHub (a sessão não sobe nada).

## Atualização com a main e o CI vermelho (20/12, revisão do Caju)

O job `python 3.12` do head `9c17eb9a` falhou uma vez. Investigação:

- **A falha era o `test_carga::test_cem_jogadores_simultaneos`** (p95 acima do teto de 30s),
  que é sensível à carga da máquina: no MESMO head, a outra execução do job passou
  (17:14:01Z sucesso × 17:14:06Z falha). Localmente, ele falha na branch (42s/47s) e falha
  PIOR na main atual (50s), com a VM em load 9–10 — o número segue a máquina, não o código.
  A única mudança da névoa em `app/db.py` é um campo a mais num dicionário.
- A branch foi **atualizada com a main atual** (merge limpo, sem conflitos) e a suíte focada
  + vizinhança rodou de novo: **453 verdes**.
- A atualização achou UMA falha real de interação: `test_chegar_revela_e_continua_revelado...`
  comparava o mapa público com o mapa puro, e a main passou a enriquecer os objetivos do
  mundo público com a "dica" do desfecho (`app/desfecho.py`). O teste agora tira a `dica`
  dos dois lados antes de comparar — a garantia da névoa (o mapa e o que está coberto)
  segue cobrada inteira.
