# Espadachim e Furioso: reserva curta de PE (decisão do Erick, 23/12/2026)

Fonte da verdade do andamento. Branch `caju/reserva-curta-espadachim`, base `cfc57f9` (main).
Origem: investigação do PR #464 (caso do Rizzo). Plano "reserva curta" aprovado pelo Erick em 23/12 14:16;
regra "sem Via também joga" em 23/12 14:17.

## Defeito

Espadachim e Furioso COM Via aprendem técnicas na Árvore, mas o PE é 0/0: `pe_max` (`app/engine/sheet.py`)
devolve 0 para a reserva `"nenhuma"` sem olhar a Via. Eles só pagam truques. A criação ainda diz
"Classes marciais podem escolher uma Via para ganhar Pontos de Energia".

## Onde mora

- `app/engine/sheet.py::pe_max` / `recompute_pe`: a conta do PE. Meia reserva = `MEIA_PE[nível-1]`
  (`app/engine/math.py`).
- `app/rotas_comum.py` (criação): `recompute_pe` roda ANTES de gravar `viaId`/traço.
- `app/db.py`: migração de abertura (molde: `_migrate_robustez_rochoso`) para as fichas já gravadas (Rizzo).
- `app/herois_prontos.py`: o Bram (Jogar agora).
- `static/app.js::atualizarDicaVia`: a dica da Via na criação.
- O tier (círculo 1), o custo (C1 = 2 PE) e as taxas dos Mestres leem `sheet["reserva"]`, que continua `"nenhuma"`:
  nada disso muda.

## Plano

1. [x] Mapear o PE e o kit de classe (habilidades da Ficha) com e sem Via — resultado abaixo.
2. [x] `pe_max(..., via_id)`: reserva `"nenhuma"` + Via (sem traço Nulo) = `MEIA_PE`; rótulo `"nenhuma"` mantido.
3. [x] `recompute_pe` passa a Via; criação recalcula depois de gravar Via/traço; migração das fichas antigas.
4. [x] Bram nasce com Via (`aura`, ver decisão).
5. [x] Criação diz a verdade: dica da reserva curta para Espadachim/Furioso.
6. [x] Testes (PE com/sem Via, Bram, regressão plena/pacto/meia/marcial, kit sem Via, texto da criação).
7. [x] Testes focados + vizinhança, ruff, catraca; corpo do PR (`docs/fases/pr-espadachim-reserva-curta.md`).

## Mapa do kit de classe (passo 1)

Sonda: cada classe, sem Via e com traço Nulo, nível 1, em combate, usando cada habilidade de nível 1 da Ficha
(`LEVEL_ONE_MARKS`) pelo motor (`resolve_action`).

| Classe | Sem Via | Traço Nulo |
|---|---|---|
| Espadachim | Retomar Fôlego (cura, mecânico); Surto no nv 2 | igual |
| Furioso | Fúria (mecânica) | igual |
| Punho de Aura | Artes Marciais (ataque) + PE marcial | igual |
| Sombra | Golpe Oculto (ataque) + Selos (técnica de Energia) | Golpe Oculto |
| Caçador | Presa Marcada (mecânica) + técnicas de Energia | Presa Marcada |
| Cozinheiro de Batalha | Golpe de Utensílio (ataque) | igual |
| Sentinela, Exorcista, Grimorista, Alquimista, Desperto, Invocador, Devoto, Ídolo, Artífice | técnicas de Energia (a reserva delas não depende de Via) | **só o ataque básico**: a habilidade própria é técnica (bloqueada pelo Nulo), passiva sem efeito sozinha, pendente ou "efeito narrativo" |

Conclusão: o kit do Espadachim e do Furioso **existe e não está travado** (nem por Via, nem por PE, nem pela
Árvore) — nada a destravar; entra um teste que segura isso (o aviso do #464 continua verdade para eles).
**Parada da regra 14:17:** 9 classes com traço Nulo ficam sem habilidade própria mecânica. Criar habilidade é
desenho do Erick; lista no corpo do PR. Os candidatos do Rizzo (cartão 101) para o Espadachim vão para a mesma lista.

## Decisões

- Bram: os arquétipos (`data/arquetipos.json`) não associam Via ao Espadachim (os 4 são "sem Via") e
  `CLASS_DEFAULT_VIA` não o cita. Escolha: **Aura** (atributo Força, o do Espadachim e o maior do Bram, 15).
  Fôlego Interior usa Agilidade (12 no Bram). Para a mesa conferir.

## Achados fora do desenho (registrados, não mexidos)

- `app/engine/duel.py` (Arena/treino): calcula o PE sem a Via → Espadachim com Via segue 0 PE no duelo.
- `app/engine/acao_vida.py` (descanso curto): reserva `"nenhuma"` não recupera PE no descanso curto.
- `app/engine/fontes.py`: a fonte "Fôlego" só aparece para reserva diferente de `"nenhuma"`.
- `static/app.js`: a dica genérica da Via ("Classes marciais podem escolher uma Via para ganhar PE") é imprecisa
  também para Punho de Aura/Sombra/Cozinheiro (já têm PE sem Via). Só a do Espadachim/Furioso foi corrigida.
- Missão em andamento guarda `peMax` no mundo: a ficha migrada vale a partir da próxima missão.
- Ficha/detalhe do herói (`app/rotas_comum.py`, `recursos.reserva` e `poderes.energia.reserva`): mostra
  "reserva nenhuma" ao lado do PE novo (ex.: "PE: 4/4 · reserva nenhuma"). Só a criação estava no desenho.
- Balanço: a régua da meia reserva com só o 1º círculo (2 PE por técnica) dá 2 técnicas no nv 1 e 32 no nv 20.
  É a régua aprovada; fica o número para a mesa olhar no playtest.

## Verificação (23/12)

- `tests/test_reserva_curta.py`: 15 passaram. `tests/js/criacao-reserva-curta.test.mjs` + todos os JS: 335 passaram.
- Vizinhança (37 arquivos: árvore, técnicas, criação, heróis prontos, habilidades, raças, duelo, PvP, balanceamento,
  Mestres): 466 passaram, 2 pulados.
- `ruff check app tests scripts`: limpo. `python scripts/catraca.py`: verde (a catraca acusa "1 item melhorou": `_build_sheet` ficou mais simples com o
  ajudante `_via_e_traco`; a linha de base NÃO foi regravada, para não disputar o arquivo com outros PRs).
- Tela da criação (Espadachim, sem Via e com Aura) em 360×640, 412×892 e 1366×768: a dica aparece, texto plano no
  `<p id="via-dica">` que já existia (sem caixa nova), sem rolagem lateral, sem erro de JS.
- PE antes/depois (15 classes × com/sem Via × nv 1–20): 28 de 30 séries iguais; só Espadachim e Furioso com Via
  mudaram (0 → `MEIA_PE`).
