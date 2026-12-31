# Cartão 346 — BLOQUEADOR: XP creditado em dobro no fim da missão

Branch `caju/cartao346-xp-dobro` · Conta 3 · PR em draft, sem merge.

## Causa (conferida no código)

Missão solo, turno que conclui (`app/narrator.py`):

1. `_atualizar_ficha` → `etapas.pagar_conclusao` soma o XP na ficha e marca `world["xpPago"] = True`
   (`app/turno_etapas.py:562-566`). A ficha é gravada na hora: `self.store.update_character_sheet(character)`
   (`app/narrator.py:620`) — escrita 1, com commit próprio.
2. O mundo com `xpPago` só grava bem depois, em `self.store.save_turn(...)` (`app/narrator.py:517`) — escrita 2.

Qualquer falha entre as duas (exceção no ECHO/memória, conexão que cai num `yield`, erro do banco) deixa o XP na
ficha e o mundo sem `xpPago`. Como o dobro aparece: reenviar a MESMA frase refaz a rolagem salva, que traz a ficha
de antes (`resolved["sheet"]`), e aí não dobra. Mas a decisão do desfecho (e o botão de encerrar) não rola dado,
então não fica turno pendente (`lock_roll` só com `mesa`). Quando o jogador decide com OUTRAS palavras, a chave do
turno é nova, o motor resolve a partir da ficha gravada (que já tem o XP), `conclusao_pendente` dá verdadeiro e o
XP entra de novo. O guardião (`recompensaGuardiaoPaga`) e o
XP do Chamado na Prova (`app/narrator.py:857`) seguem o mesmo padrão de duas escritas.

Runas: `pagar_recompensa` tem chave idempotente por missão — não duplica. Item do guardião: `mutate_satchel` com
chave idempotente — não duplica. Mesa em grupo: o estado da mesa grava antes do pagamento — falha ali perde, não
duplica (fora deste cartão).

## Rota: escrita atômica

`save_turn` já grava mensagens, mundo, turno e memória numa transação só. Ela passa a gravar também a ficha
(`sheet_json`) quando recebe o personagem. O turno deixa de gravar a ficha antes: XP e `xpPago` entram juntos
ou nada entra.

## Passos

- [x] 1. Teste de interrupção `tests/test_cartao346_xp_dobro.py` (e8dae40b, d738edc9): o botão de encerrar cai ao
  gravar e o jogador decide por texto. Na main: depois da queda, a ficha já tem 70 XP sem `xpPago` (vermelho 3/3).
  Sem essa checagem do meio, o reenvio termina com **117 XP, contra 70** de uma conclusão limpa. O Chamado do dia
  é sorteado por herói, então o teste fixa a semente para as duas contas serem comparáveis.
- [x] 2. Correção (c32b86a1): `Store.save_turn(..., character=)` grava `sheet_json` na transação do turno; o
  `narrator.py` deixou de gravar a ficha antes (conclusão/guardião em `_atualizar_ficha`, reputação do ECHO em
  `_registro_do_turno`, rank da Prova em `_aplicar_fatos_do_motor`). Teste verde 3/3.
- [x] 3. Gates: ruff ✅ · catraca ✅ (rc 0, "3 itens melhoraram", não gravei a linha de base) · focados: 68 arquivos,
  1385 passed / 20 skipped em 6 min 37 s (`-n 4`) · teste novo verde 3/3 na branch
- [x] 4. PR #754 aberto (draft). Relatório em `conta3-346-resultado.md` no fim.

## Fora deste cartão (nomeado)

- Mesa em grupo (`app/mesa_missoes.pagar`): o estado da mesa grava antes, e o pagamento vem depois, uma ficha por
  herói. Uma queda ali faz perder o pagamento, não dobrar. Fica para outro cartão.
- Escritas da ficha fora do turno (`spend_runas_on_character`, `mutate_character`) seguem como estavam.
