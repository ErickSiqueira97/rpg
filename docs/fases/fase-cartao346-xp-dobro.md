# Cartão 346 — BLOQUEADOR: XP creditado em dobro no fim da missão

Branch `caju/cartao346-xp-dobro` · Conta 3 · PR em draft, sem merge.

## Causa (conferida no código)

Missão solo, turno que conclui (`app/narrator.py`):

1. `_atualizar_ficha` → `etapas.pagar_conclusao` soma o XP na ficha e marca `world["xpPago"] = True`
   (`app/turno_etapas.py:562-566`). A ficha é gravada na hora: `self.store.update_character_sheet(character)`
   (`app/narrator.py:620`) — escrita 1, com commit próprio.
2. O mundo com `xpPago` só grava bem depois, em `self.store.save_turn(...)` (`app/narrator.py:517`) — escrita 2.

Qualquer falha entre as duas (exceção no ECHO/memória, recusa, queda do processo) deixa o XP na ficha e o mundo
sem `xpPago`. A rolagem do turno fica salva (`save_roll`), então o reenvio refaz o mesmo desfecho,
`conclusao_pendente` volta a dar verdadeiro e o XP entra de novo. O guardião (`recompensaGuardiaoPaga`) e o
XP do Chamado na Prova (`app/narrator.py:857`) seguem o mesmo padrão de duas escritas.

Runas: `pagar_recompensa` tem chave idempotente por missão — não duplica. Item do guardião: `mutate_satchel` com
chave idempotente — não duplica. Mesa em grupo: o estado da mesa grava antes do pagamento — falha ali perde, não
duplica (fora deste cartão).

## Rota: escrita atômica

`save_turn` já grava mensagens, mundo, turno e memória numa transação só. Ela passa a gravar também a ficha
(`sheet_json`) quando recebe o personagem. O turno deixa de gravar a ficha antes: XP e `xpPago` entram juntos
ou nada entra.

## Passos

- [ ] 1. Teste de interrupção (falha na main)
- [ ] 2. Correção (ficha na transação do `save_turn`)
- [ ] 3. Gates: ruff + catraca + testes focados
- [ ] 4. Push + PR draft + relatório
