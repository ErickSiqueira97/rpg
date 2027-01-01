# Cartão 398 — marco/objetivo travado em 0/1 e recompensa não paga

Defeito do QA de 31/12. O cartão trazia só o título; o relato do QA não estava em arquivo acessível. A causa foi
achada pelo código e reproduzida pela API com o narrador roteirizado do Farol.

## O que acontecia

1. O herói vence o Guardião do Farol na luta. Desde o cartão 365 (#835, 31/12), a queda revela quem ele é, mas
   "Investigar o farol" (`causaDescoberta`) fica **pulado**: lutar não é descobrir a causa.
2. O herói volta à escadaria e examina o símbolo. As duas pistas do Guardião saem, mas o marco segue pulado.
3. No fim: o nó do mapa fica em **0/1** ("Pulado · 0/1 objetivos"), o Diário diz "(pulado)" e a conclusão paga 75%
   da XP da missão ("reduzido por passos pulados").

A mesma trava vale para qualquer passo narrativo aberto quando o chefe cai antes dele (Fase 2, item 3,
`story_progresso.registrar_ordem`): o pulado era para sempre, mesmo com o passo jogado depois.

## Causa

O pulado (`desfecho.CONTORNADO`) é um valor "verdadeiro" no `progressoConclusao`. Todos os caminhos que creditam
um marco pulam o que já tem valor, e o de identidade ainda parava em `_revelar`, que não faz nada com o NPC já
revelado pela queda.

## Correção

- `desfecho.pode_cumprir_pulado`: um passo narrativo pulado se cumpre jogando enquanto a missão está "ativa".
- Identidade (`npcs._liberar_pista`): com o NPC já revelado pela queda, as pistas que somam o que a identidade pede
  cumprem o passo pulado (`_cumprir_identidade_pulada`). O narrador sozinho não fecha a identidade, como antes.
- Passo narrativo comum (`story.validate_narrator_patch`): o marco do narrador vale para o passo pulado pelas
  regras de sempre (teste vencido, ação que cita o passo, nada trivial).
- `registrar_ordem`: o passo que sai do pulado entra na ordem agora, como cumprido (Diário e linha do tempo).
- Nada muda para quem nunca volta ao passo: ele segue pulado e com o corte de XP (régua do Erick, 15/12). Missão
  concluída não reabre nada.

## Provas

- `tests/test_cartao398_marco_pulado.py`: 7 testes; 3 reprovam na main (pistas depois da queda, teste vencido no
  passo pulado, ponta a ponta do Farol com mapa 1/1 e XP cheia).
- Mesa em grupo passa pelo mesmo `validate_narrator_patch` e pelo mesmo motor de pistas; não foi jogada aqui.
- Ninguém viu num navegador.
