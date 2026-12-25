# Fase — Voz dos Objetivos, Lote 2

Ordem do Erick repassada pelo Caju (25/12), continuação do Lote 1 (`docs/fases/fase-voz-objetivos-lote1.md`).
Branch `caju/voz-objetivos-lote2`, criada do head do Lote 1 (`3104ed09`), que ainda não mergeou na main.
A base é o Lote 1, não a main. A mesa publica (sem push nem PR daqui).

## Escopo

- As 10 `saga_*` de conteúdo que sobraram do Lote 1 (seção 5 do relatório dele): `saga_lanternas`, `saga_areal`,
  `saga_colmeia`, `saga_descida`, `saga_ferrugem`, `saga_legiao`, `saga_queda`, `saga_urdume`, `saga_herdeiros`,
  `saga_seiva`. São 60 atos (6 por saga).
- `saga_base.py` conferido pelo inventário por campo: é infraestrutura (classe `Saga`, sem roteiro), 0 molde.
  Fica fora. As outras 5 `saga_*` já estão no Lote 1. Fora deste lote: `missoes_c10`, `missoes_c6`, `missions`,
  `grupo_*` (Lote 3) e `sagas.py` (trava F2c).
- Muda só texto: o `objective` de cada ato e os beats do meio com molde ("o protagonista", "(NPC com segredo)",
  "fica a cargo do motor"). Troca pelo AST (`voz-objetivos-tmp/aplicar.py` + `trocas_<modulo>.py`).
- Regras novas deste lote: (1) nenhuma família de fecho repetida nos objetivos (proibido "a escolha é sua" e
  primos); (2) objetivo em 2–3 frases, mira de ~200 caracteres, exceção registrada aqui.

## Travas (não mexer)

Beat final (`desfecho.opcoes_do_roteiro`), rótulos de marco (`desfecho._objeto_do_rotulo`, `validar_historias`,
`mapas.objetivo_do_marco`), campo `abertura`, Bíblia (`LORE`), ids/marcos/marcas/atores/pistas/gatilhos/recompensas
e `app/sagas.py`. A impressão digital (`voz-objetivos-tmp/impressao.py` com `VOZ_MODS` dos 10 módulos +
`saga_base`, conferida por `conferir-lote2.sh`) prova que só objetivo e beats do meio mudaram.

## Inventário antes (por campo, `inventario2.py`)

Em todas as 10 sagas: o objetivo tem "decida o destino" em 6 de 6 atos e "Descubra… e decida" em 5 de 6;
os beats do meio têm "(NPC com segredo)" 5 vezes por saga.

| Módulo | objetivo: decida o destino | objetivo: Descubra… e decida | meio: o protagonista | meio: (NPC com segredo) | meio: fica a cargo do motor |
|---|---|---|---|---|---|
| `saga_lanternas.py` | 6 | 5 | 5 | 5 | 0 |
| `saga_areal.py` | 6 | 5 | 4 | 5 | 0 |
| `saga_colmeia.py` | 5 | 5 | 3 | 5 | 1 |
| `saga_descida.py` | 6 | 5 | 3 | 5 | 0 |
| `saga_ferrugem.py` | 6 | 5 | 3 | 5 | 0 |
| `saga_legiao.py` | 6 | 5 | 2 | 5 | 0 |
| `saga_queda.py` | 6 | 5 | 2 | 5 | 0 |
| `saga_urdume.py` | 6 | 5 | 2 | 5 | 0 |
| `saga_herdeiros.py` | 6 | 5 | 1 | 5 | 0 |
| `saga_seiva.py` | 6 | 5 | 1 | 5 | 0 |
| **Lote** | **59** | **50** | **26** | **50** | **1** |

Vale antes (objetivos + todos os beats do meio dos 60 atos): 27 erros, 76 avisos.
Artefatos: `voz-objetivos-tmp/textos-lote2-antes.json`, `impressao-lote2-antes.json`,
`inventario-lote2-antes.json`, `vale-lote2-antes/`.

## Checkpoint

- [x] Inventário por campo, textos e impressão digital antes (309 objetos; conferência de controle IGUAL).
- [x] `saga_lanternas.py` — 6 objetivos + 10 beats do meio (o protagonista 5→0 no meio; NPC com segredo 5→0)
- [x] `saga_areal.py` — 6 objetivos + 8 beats do meio (o protagonista 4→0; NPC com segredo 5→0)
- [x] `saga_colmeia.py` — 6 objetivos + 7 beats do meio (o protagonista 3→0; NPC com segredo 5→0; fica a cargo do motor 1→0)
- [x] `saga_descida.py` — 6 objetivos + 8 beats do meio (o protagonista 3→0; NPC com segredo 5→0)
- [x] `saga_ferrugem.py` — 6 objetivos + 8 beats do meio (o protagonista 3→0; NPC com segredo 5→0)
- [x] `saga_legiao.py` — 6 objetivos + 8 beats do meio (o protagonista 2→0; NPC com segredo 5→0; 1 beat sem molde reescrito pelo falso positivo do Vale "ia acabar" → "acabaria")
- [x] `saga_queda.py` — 6 objetivos + 7 beats do meio (o protagonista 2→0; NPC com segredo 5→0)
- [x] `saga_urdume.py` — 6 objetivos + 7 beats do meio (o protagonista 2→0; NPC com segredo 5→0)
- [x] `saga_herdeiros.py` — 6 objetivos + 7 beats do meio (o protagonista 1→0; NPC com segredo 5→0; 1 beat sem molde reescrito pelo falso positivo do Vale "ia esfriar" → "esfriaria")
- [x] `saga_seiva.py` — 6 objetivos + 6 beats do meio (o protagonista 1→0; NPC com segredo 5→0)
- [ ] Verificação final (grep, Vale, ruff, catraca, pytest vizinhança, impressão digital)
