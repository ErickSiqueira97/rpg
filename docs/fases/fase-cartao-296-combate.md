# Cartão 296 — bônus de ataque estável entre rodadas + reforço narrado sem virar alvo

Fonte da verdade da frente (regra 2 do protocolo). Quem continuar lê daqui e do último checkpoint.

## Entradas

Prova do lote do Caju (27/12, produção, contrato "Os coelhos-de-tinta do Horto Borrado"):

1. **Bônus de ataque mudou no mesmo combate:** rodada 1 com +5; rodadas 2 e 3 com +6. Mesma arma, mesmo alvo,
   sem buff narrado.
2. **"Ninhada de tinta surge" narrada sem virar alvo:** o narrador fez surgir uma ninhada no meio da luta; o
   motor não criou inimigo (sem PV, sem CA, não dava para atacar).

## Diagnóstico

### 2. Reforço narrado

- O narrador só **ativa** inimigos que já existem no mundo (`story.validate_narrator_patch` → `ativarInimigos`
  → `_ativar_inimigos`); ele não cria inimigo. O contrato do Horto tem um só: a Lebre Borrão.
- A guarda de "monstro inventado" (`memory.inimigo_fantasma`) só roda **sem inimigo de pé** e **sem luta no
  turno** (`memory.validar`, `luta_no_turno`). Com a Lebre em combate, "a ninhada surge" passava direto.
- Correção (servidor é o juiz; a narração se subordina ao estado): na luta, frase que faz surgir criatura/grupo
  novo (ninhada, enxame, bando, reforços...) que não é um inimigo do motor vira problema de validação → o
  narrador reescreve (ou cai na narrativa segura), como as outras guardas. Regra também no prompt.

### 1. Bônus de ataque

- Suspeitos do brief descartados: proficiência é somada uma vez (`acao_comum._bonus_fixo`), não há bônus de
  flanco/posição nem estado de "primeiro ataque", e não há arredondamento no bônus.
- Varredura: 3.000 heróis aleatórios (classe × raça × traço × nível 1–6 × rótulo da intenção), 4 rodadas no
  mundo real do Horto (kit inicial, ambiente com cobertura parcial). **Nenhuma** mudança de bônus sem nota
  que a explique. O que muda o bônus entre rodadas é estado que passa de uma rodada à outra: Forjado na Luta,
  corrente (combo) e o d4 de Bênção/Bicho.
- **Causa achada (Forjado na Luta):** o acúmulo (+1 por falha, até +3, zera no acerto) era atualizado em
  `acao_vida._finish` só quando o **rótulo do árbitro** dizia `tipo: "ataque"`. O ataque de arma também roda
  com `intencao: "atacar"` e outro tipo (o árbitro erra o rótulo). Nesse caso o acerto não zerava o acúmulo:
  falha na rodada 1 (+5), acerto na 2 (+6) e **+6 de novo na 3** — exatamente a prova. Agora vale o que o motor
  rolou (`rolagem.tipo == "ataque"`).
- **Segunda brecha (rótulo na mesa):** o d4 da Bênção do Lume/Bicho Companheiro entrava no bônus (`mod`), mas
  não nas `notas` da rolagem; a mesa mostrava "Outros bônus +N" sem nome, um número diferente a cada rodada.
  Agora a nota vai junto ("bênção +3").
- Limite honesto: sem acesso ao registro da partida de produção, não dá para provar que o herói do Caju tinha
  Forjado na Luta. É o único caminho do motor que reproduz +5, +6, +6 com a mesma arma e o mesmo alvo.

## Passos

1. [x] Ler o código do ataque e da validação da narração; abrir o PR com esta doc (rascunho) — #658.
2. [x] Bônus: causa (Forjado pelo rótulo do árbitro + d4 sem nota), correção e teste
   (`tests/test_cartao296_bonus_ataque.py`: bônus igual nas 3 rodadas do Horto; +5, +6, +5 com o acerto mal
   rotulado; Bênção com nome na mesa).
3. [x] Reforço: `memory.reforco_inventado` (chamado em `memory.validar` em todo turno com inimigo de pé),
   `REGRA_INIMIGOS` reescrita no mesmo tamanho (o teto de 2.800 tokens do contexto segue valendo) e
   `tests/test_cartao296_reforco_narrado.py`.
4. [x] ruff + `scripts/catraca.py` verdes; vizinhança (86 arquivos de teste: combate, memória, narrador, story, motor,
   bugs, ajustes, fases) 3.406 passaram, 22 pulados. `test_carga.py::test_cem_jogadores_simultaneos` (p95 por
   tempo) falhou só em paralelo com a máquina cheia; sozinho passa.
5. [ ] CI 16/16 → pronto para revisão.

## Checkpoint

- 27/12: PR #658 aberto (draft). Itens 1 e 2 corrigidos com teste; ruff, catraca e vizinhança verdes. Falta: CI 16/16
  no head e tirar de draft.
