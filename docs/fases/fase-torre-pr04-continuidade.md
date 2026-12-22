# Torre Infinita — PR 04: continuidade de recursos e descanso

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr04-continuidade`, empilhada no head
do PR 03 (`e4a0134`: PR 01 catálogo + PR 02 persistência + PR 03 combate solo). Passo 4 do checklist do Astra
(Missão 9), complexidade alta. Sem interface e sem rota pública (a entrada é o PR 11). Sem push e sem PR: a
publicação é da mesa.

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`), checklist do Astra (`checklist-implantacao-astra-missao9.md`) e
  RESUMOs dos PRs 01–03.
- Riscos que valem aqui: **R01** (recuperação total entre andares), **R03** (duplicação de poções), **R07**
  (recuperação gratuita por texto), R05 (retomada depois de reiniciar).

## Plano

1. **O que atravessa de um andar para o outro** (`_fechar` → `abrir_andar`): PV, PE, a ficha da luta e a exaustão
   (já do PR 03) e, agora, o estado do herói que só um descanso longo devolveria no motor das missões: condições
   (com prazos, salvaguardas e fontes), usos limitados do mundo (`usos`, menos os de período `rodada`), dados de
   vida e as marcas de "já usei" (`retomarFolegoUsado`, `surtoUsado`, `maiorUsada`, `recuperacaoArcana`...).
   Não atravessam (combate do andar): vida temporária, formas, elixir, efeitos temporários de poção, condições que
   favorecem o herói (invisível, escondido), zona, turno.
2. **Consumíveis de verdade (R03)**: `abrir_subida_solo` registra na entrada os consumíveis da mochila do herói
   (o retrato de entrada do Store, que não muda). Cada andar entra com os consumíveis **restantes do registro**
   (nunca da mochila real: sem kit novo, sem reposição de fora). Usar poção na luta consome do registro, e o
   consumo é gravado na mesma transação da subida (o participante passa a ser gravado junto, não depois).
3. **Reconciliação da mochila no encerramento**: quando o herói sai (subida encerrada ou saída individual), na
   mesma transação, o que foi gasto (entrada − restantes) sai da mochila real; o resto continua dele. Uma vez só.
4. **Descanso enxuto** (`descansar`): só na etapa `intervalo` depois de uma vitória, uma vez por intervalo,
   +25% do PV máximo (piso: provisório) e +2 PE, com tetos. Registrado na trilha (`descanso`).
5. **Sem cura sem recurso (R07)**: descanso curto/longo por texto é recusado na luta da Torre, e o mundo da luta
   entra com o descanso curto já gasto (o motor também recusa, se o texto escapar do filtro).
6. Testes em `tests/test_torre_continuidade.py`.

## Andamento

- [x] Leitura: CLAUDE.local, RESUMOs 01–03, desenho, checklist; `inventory.py`, `merge_satchel`, `fresh_world`,
  descansos do motor (`_short_rest`/`_long_rest`), `usos.py`, `condicoes.py`, `pocao_texto.py`.
- [x] Estado que atravessa os andares + bloqueio do descanso por texto (`0548561`).
- [x] Consumíveis: registro na entrada, consumo gravado junto, sem kit novo (`249150f`, `0548561`).
- [x] Reconciliação da mochila no encerramento (store, transação única) (`249150f`).
- [x] Descanso enxuto (`0548561`).
- [x] Testes: `tests/test_torre_continuidade.py`, 14 verdes; 5 mutações do código (reconciliação desligada, kit
  novo por andar, filtro de descanso por texto desligado, estado sem atravessar, participante gravado fora da
  transação) derrubam pelo menos 1 teste cada (`2a55a1c`).
- [ ] Vizinhança, `ruff`, `scripts/catraca.py`.
- [ ] RESUMO.md e checkpoint final.
