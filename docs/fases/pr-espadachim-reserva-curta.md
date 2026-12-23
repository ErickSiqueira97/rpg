# Espadachim e Furioso: reserva curta de PE (rascunho, contra a main — SEM merge)

Decisão do Erick de 23/12/2026 (14:16 e 14:17). Origem: investigação do #464 (caso do Rizzo).
Checkpoint: `docs/fases/fase-espadachim-reserva-curta.md`.

## O que muda

- **Reserva curta:** `pe_max` (`app/engine/sheet.py`) recebe a Via. Classe sem reserva (Espadachim, Furioso) com Via
  (e sem traço Nulo) tem PE = `MEIA_PE[nível-1]`, a mesma régua da meia reserva. Sem Via ou com Nulo: 0, como antes.
- **O rótulo continua `"nenhuma"`** — divergência nomeada: não criei uma reserva `"curta"` no motor. Tier (só o 1º
  círculo), custo (C1 = 2 PE) e as taxas dos Mestres (só o 1º, 75 Runas) leem o rótulo e ficam exatamente iguais.
- **Marcial (Punho de Aura, Sombra, Cozinheiro) fica de fora** — divergência nomeada: a reserva marcial já tem PE sem
  Via (nível + mod). O problema do 0/0 era só da reserva `"nenhuma"`.
- **Criação:** o PE é refeito depois de gravar Via e traço (antes a conta vinha antes da Via). Ajudante novo
  `_via_e_traco` em `app/rotas_comum.py`.
- **Fichas antigas (Rizzo):** migração de abertura `_migrate_reserva_curta` (`app/db.py`, molde da Robustez do
  rochoso), idempotente.
- **Bram com Via: `aura`.** PARA A MESA CONFERIR: nenhum arquétipo associa Via ao Espadachim (os 4 em
  `data/arquetipos.json` são sem Via) e `CLASS_DEFAULT_VIA` não o cita. Aura usa Força, o atributo da classe e o maior
  do Bram (15); Fôlego Interior usaria Agilidade (12).
- **A criação diz a verdade:** para Espadachim/Furioso, a dica da Via diz que a reserva é curta (só 1º círculo), com
  e sem Via; sem Via, aponta as habilidades da classe na Ficha. Outras classes: dica igual à de antes.

## PE antes/depois (regressão)

| Série (nv 1→20) | Antes | Depois |
|---|---|---|
| Espadachim/Furioso com Via | 0 em todos | 4, 4, 6, 6, 14, 14, 17, 17, 27, 27, 32, 32, 38, 38, 44, 44, 57, 57, 64, 64 |
| Espadachim/Furioso sem Via ou Nulo | 0 | 0 |
| Plena, plena+nível, pacto, meia, marcial (com e sem Via) | tabela | **igual** (28 de 30 séries idênticas) |

## Sem Via também joga — mapa do kit de classe

O kit do **Espadachim** (Retomar Fôlego; Surto no nv 2) e do **Furioso** (Fúria) já existe e **não está travado** —
nem por Via, nem por PE, nem pela Árvore. Nada a destravar; entra teste que segura isso, e o aviso do #464 ("Os golpes
da classe e as habilidades estão na Ficha") continua verdade para eles.

**PARADA (regra de 14:17):** com **traço Nulo**, 9 classes ficam só com o ataque básico — a habilidade própria delas é
técnica (o Nulo bloqueia), passiva sem efeito sozinha, pendente de escolha, ou "efeito narrativo":

| Classe | Habilidades de nível 1 na Ficha | Com Nulo |
|---|---|---|
| Sentinela | Imposição de Mãos (narrativa), Conjuração (técnica), Maestria | só ataque |
| Exorcista | Selos Malditos, Magia de Pacto (técnicas) | só ataque |
| Grimorista | Conjuração (técnica), Rituais, Recuperação Arcana (passivas) | só ataque |
| Alquimista | Transmutação (narrativa), Recuperação (passiva) | só ataque |
| Desperto | Conjuração (técnica), Feitiçaria Inata (pendente) | só ataque |
| Invocador | Conjuração (técnica), Ordem Primal (narrativa) | só ataque |
| Devoto | Conjuração (técnica) | só ataque |
| Ídolo | Inspiração (narrativa) | só ataque |
| Artífice | Engenhos (pendente), Consertar (narrativa) | só ataque |

Sem Nulo, essas classes têm reserva própria e usam as técnicas de Energia mesmo sem Via. Criar ou dar efeito a essas
habilidades é desenho do Erick (como a tabela de nomes) — não foi inventado aqui.

**Candidatos do Rizzo (cartão 101)** para o kit do Espadachim, para a lista de aprovação: um avanço cortante que
atravessa o inimigo, e dano que cai quando a espada volta à bainha. Só o mecanismo; nome e identidade, nada da obra
de referência.

## Achados fora do desenho (registrados, NÃO mexidos)

- `app/engine/duel.py` (Arena/treino): a conta do PE não passa a Via → Espadachim com Via segue com 0 PE no duelo.
- `app/engine/acao_vida.py` (descanso curto): a reserva `"nenhuma"` não recupera PE no descanso curto.
- `app/engine/fontes.py`: a fonte "Fôlego" só aparece para reserva diferente de `"nenhuma"`.
- Ficha do herói (`app/rotas_comum.py`, `recursos.reserva`): mostra "PE: 4/4 · reserva nenhuma".
- Dica genérica da Via ("Classes marciais podem escolher uma Via para ganhar PE"): também imprecisa para a reserva
  marcial, que já tem PE sem Via.
- Missão em andamento guarda o `peMax` no mundo: a ficha migrada vale a partir da próxima missão.
- Balanço: 2 técnicas de 1º círculo no nv 1, 32 no nv 20 (régua aprovada; para o playtest).
- `docs/mapa-do-que-falta.md` não tem item desta frente: nada marcado.

Não toquei nas taxas dos Mestres, nos nós da Árvore nem nos arquivos do #464 (`static/tela-jogo.js` só é lido pelo
teste).

## Provas

- `tests/test_reserva_curta.py` (15): PE com/sem Via/Nulo; tier, custo e Mestres iguais; regressão das outras
  reservas; ficha antiga e migração no banco; criação pela API; Bram com Via e PE; Retomar Fôlego e Fúria sem Via
  (também com Nulo); o texto do aviso do #464.
- `tests/js/criacao-reserva-curta.test.mjs` (5): a dica com e sem Via e a troca de classe atualizando a dica.
- Vizinhança: 466 passaram, 2 pulados. Todos os JS: 335 passaram. Ruff limpo. Catraca verde. Tela em 360×640,
  412×892 e 1366×768 conferida. A suíte completa fica para o CI.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
