# Fase: Farol conclui (relato do Bambu, 22/12)

Frente urgente. Branch `caju/farol-conclusao`, worktree `rpg-farol-conclusao`. Sem push nem PR: a mesa publica.

## Relato

Conta nova `bambu1` / Luna Bambu, Via da Fé, produção: socorrer o guarda → seguir → passar pelo Guardião → falar com
Elói Varela → entregar a caixa (escolha final dita 3 vezes). Fica em "Falta: passar pelo Guardião", Etapas 1/3, sem
recompensa nem Diário final. Sem concluir o Farol, o jogador novo não abre Prova da Guilda, ES, rotinas, saga nem ranks.

## Reprodução (API em processo, narrador roteirizado, d20 fixo em 15)

Roteiro em `/tmp/farol-repro/repro.py` (fora do repo). Estado dos marcos a cada passo:

| passo | causa | guardião | escolha | status | o que o motor diz |
|---|---|---|---|---|---|
| abertura | – | – | – | ativa | Falta: investigar o farol, em Escadaria |
| socorro o guarda (Atletismo 15 vs 10) | – | – | – | ativa | idem |
| examino o símbolo (Investigação 15 vs 11, pista "selo" peso 2) | – | – | – | ativa | idem |
| Seguir: Escadaria · pegadas (Percepção 19 vs 12) | ✔ (revelado: Elói Varela) | – | – | ativa | Falta: passar pelo Guardião, em Galeria |
| Seguir: Galeria · "Tento passar pelo Guardião" (Intuição 19 vs 11) | ✔ | – | – | ativa | idem (Intuição não é teste contra o chefe) |
| "Falo com Elói Varela…" (narrador: sem teste) | ✔ | – | – | ativa | idem: **nenhum teste contra o chefe** |
| "Entrego a caixa a Elói Varela" ×3 | ✔ | – | – | ativa | decisão antes da hora (chefe de pé) |

Variante com o narrador pedindo Persuasão: Guardião superado (CD 13 pelo segredo), e então "Entrego a caixa…" com o
narrador marcando `escolhaFinal` deixa **3/3 cumpridos e `objetivoStatus: ativa` para sempre**, sem XP.

## Causa raiz (MOTOR, não dado do roteiro)

1. **Conversa com o chefe dependia só do narrador** (`app/engine/resolve.py::_testar` → `chefe.tentativa`): o motor só
   testava contra o chefe quando o narrador classificava a ação como Persuasão/Enganação/Intimidação/Atuação. "Sem
   teste" ou Intuição (o caso do Bambu: Intuição 24 vs CD 12) nunca chegam ao chefe; o marco `inimigo` só vira por
   PV 0 ou teste social contra ele. A dica não dizia como passar ("Falta: passar pelo Guardião, em Galeria").
2. **Escolha final marcada pelo narrador não concluía** (`app/story.py::validate_narrator_patch`, bloco do marco
   `final` vindo de `marcos`): o marco era aceito, mas `decisaoFinalDoMotor` só era ligado em `_decisao_do_jogador`,
   que filtra os finais já presentes em `progress` — que o bloco anterior acabara de preencher. Resultado: 3/3 e
   `ativa`; nos turnos seguintes nada mais fecha.

Os botões de viagem ("Ir: Passar pelo Guardião") são sintoma, não causa: viajar nunca credita o chefe (e não deve).
O rótulo do botão é o objetivo do ponto do mapa; o que faltava era o motor reconhecer a conversa feita lá.

## Conserto

- [x] `story.py`: o marco final aceito pelo caminho do narrador liga `decisaoFinalDoMotor` e usa a mesma regra do
  motor (outros marcos cumpridos ANTES do turno). Mundo já gravado com tudo cumprido e `ativa` fecha no próximo turno
  (`_preso_com_tudo_cumprido`, `conclusaoRecuperada`).
- [x] `engine/chefe.py::abordagem_ao_chefe` (chamado em `resolve._ler_intencao`, depois de `teste_do_marco`): com o
  chefe como o passo da vez, fora da luta, a fala cara a cara com ele pelo nome ("falo com", "convenço", "peço
  passagem"…) vira o teste social contra ele (regra de sempre: 20 natural, ou a CD do segredo). Pergunta, exame,
  esconderijo, ataque e fala com outra pessoa ficam como estão.
- [x] `desfecho.dica_do_marco`: marco do chefe sem `como` declarado ganha o como (`chefe.como_superar`).

## Alcance

Motor: vale para todo roteiro com marco `final` (escolha) e todo roteiro com chefe (`final_enemy`) — missões, mesas,
rotinas, contratos e atos de saga.

## Checkpoint

- [x] Reprodução e causa raiz
- [x] Consertos no motor
- [x] Testes novos: `tests/test_farol_conclusao_bambu.py` (25; sem o conserto do story.py caem 5, sem a ligação no resolve.py cai o ponta a ponta)
- [ ] Prova de aceite (herói novo joga o Farol do zero → concluída, recompensa, Diário, Prova da Guilda destrava)
- [ ] Vizinhança de missões/mesas, ruff, catraca
