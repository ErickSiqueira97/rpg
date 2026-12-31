# Cartão 392: a Torre sem narrador (só log mecânico)

Defeito confirmado jogando (31/12, sonda do Quati e Erick às 18:24): na Torre o turno devolve só as linhas do
motor; na missão solo o narrador narra normal.

## Causa raiz

A Torre nasceu sem narrador, por desenho: `app/torre_motor.py` ("O narrador não entra (0 turno de LLM por
andar)") e `app/torre_servico.py` (`TEXTO_MAX`: "não há narrador"). `TorreService.agir` chama
`torre_motor.agir` (que roda `resolve_action`, o motor das missões) e devolve só `linhas`; a tela
(`static/torre.js`) desenha essas linhas como o relato. Não havia narração descartada: a chamada ao narrador
nunca existiu no caminho da Torre. A rota `/api/torre/subidas/{id}/agir` é o único caminho de turno da Torre
(o motor de grupo, `app/torre_grupo.py`, não tem rota).

## Plano

1. [x] Documento da fase + PR draft.
2. [x] `app/torre_narracao.py`: depois que o motor grava o turno, o mesmo narrador das missões narra
   (`Narrator._gather`, `story.SYSTEM_PROMPT`, `format_locked`, `parse_narration`, `limpar_prosa`, moderação de
   saída). Turno cobrado pelo contador único; teto, vaga cheia ou provedor fora → narração de reserva do solo
   (`memory.narrativa_de_reserva`), sem cobrar. O narrador não muda o mundo da Torre (sem patch).
3. [x] `TorreService.agir` assíncrono: o motor dentro da trava, a narração fora dela; o relato do motor
   segue como era e a cena vai numa ação `narracao` à parte; a resposta e a vista levam `narracao`.
4. [x] `static/torre.js`: a narração na tela; as linhas do motor seguem embaixo, como registro.
5. [x] Testes (API com narrador falso, reserva no teto) + gates (ruff, catraca, pytest Torre, node).

## Divergências

- Sem streaming nesta entrega: a resposta da Torre é JSON (como a mesa em grupo, que também usa `_gather`).
- Intenção: segue o `parse_intent` do texto (sem árbitro LLM), para não mudar a mecânica dos andares.
- Cobrança: a Torre antes não gastava turno nenhum; agora o turno narrado cobra 1 do contador único, como a missão.
  No teto a Torre segue (válvula 1: o teto barra começar, não continuar), com a reserva, sem cobrar.
- A narração é gravada à parte (ação `narracao` na trilha) e não no `relato`: o relato do motor continua gravado
  dentro da trava, como antes; a narração sai depois, fora dela (a trava é de thread e não pode atravessar `await`).

## Gates (31/12)

- `ruff check app tests`: ok. `python scripts/catraca.py`: rc 0 (54 acima de 12, igual à base; mypy 0).
- `node --test tests/js/*.test.mjs`: 714/714.
- pytest: `tests/test_torre_narrador_392.py` (3 novos) + 88 arquivos da vizinhança (Torre, limite de IA, válvula 2,
  peso, anti-IA): 1874 passed, 104 skipped, 0 falhas.

## Checkpoint

Passos 1 a 5 feitos, PR #836 (draft). Falta: CI 16/16 e a conferência da mesa.
