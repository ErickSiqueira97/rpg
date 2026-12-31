# Cartão 335: poção consumida sem curar (+ bônus sem parcelas, PV sem antes→depois)

Checkpoint vivo da frente. Conta 3, branch `caju/cartao335-pocao-cura`, base `d5174d94` (main, #780).

## O defeito (prova jogada do Bambu, produção, desktop, 30/12, sobre o #720)

1. Poção consumida sem curar: a poção sai da mochila e o PV não muda (Caverna, 13/26 duas rodadas depois).
2. O bônus aparece no resultado sem as parcelas.
3. A cura não mostra o PV antes→depois, como a ação principal mostra.

## Causa raiz (item 1)

- A rota `POST /api/sagas/{id}/usar` (botão Usar da mochila) roda `inventory.usar` sobre o mundo GRAVADO da missão.
  O `vidaMax` desse mundo só aprende o máximo da ficha no início do próximo turno (`turno_etapas.sincronizar_vida_max`,
  bug 11). A tela (`GET /api/sagas/{id}`) já mostra o máximo novo. Quem rolou a vida do nível no meio da missão
  (`static/vida-nivel.js`) vê, por exemplo, 8/26, mas o mundo gravado ainda diz 8/9.
- `world.consumable_effect` corta a cura no máximo velho: gasta a poção, o PV sobe 1 e não os 6 rolados, e o turno
  seguinte mostra 9/26. Repro pela API: "Poção de Cura usada. Cura 6. Vida 9/9." → turno → 9/26.
- A linha mente: diz "Cura 6" (o rolado) quando aplicou 1. E com Amaldiçoado (`curaBloqueada`) a poção curava do mesmo
  jeito (o item de uso por missão, `itens_uso._curar`, já respeitava a condição).
- Descartado (testado pela API e pelo motor): botão + turno seguinte, "bebo a poção" no texto dentro e fora da luta,
  "bebo e ataco", rodada pendente. Em todos esses o motor cura e só depois o inimigo bate (5 → 11 → 3): o PV final
  parece igual ao de antes porque a linha da cura não tem glifo (item 3).

## Passos

- [x] 1. Investigação e repro (teste local descartável, fora do commit).
- [x] 2. Correção no servidor (475390e6): `_acao_de_mochila_na_missao` (`app/rotas_sagas.py`) sincroniza o máximo
  da ficha antes do item; `world._curar_com_pocao` diz a cura aplicada, o corte no máximo ("rolou N; parou no
  máximo"), as parcelas ("2d4 + 2: 3 + 1 + 2") e "Vida antes → depois/máx"; `inventory._cura_que_nao_pega`: poção
  que só cura não é gasta em quem está Amaldiçoado.
- [x] 3. `tests/test_cartao335_pocao_cura.py` (dacd3999): 4 testes, os 4 vermelhos na main e verdes aqui.
- [x] 4. Exibição: a poção pelo texto sai numa linha só com glifo (`🧪`, entra no bloco de mecânica do
  `renderizarNarracao`) e "Ação bônus ·" na luta (`app/engine/pocao_texto.beber`).
- [x] 5. Gates: ruff ✅; catraca exit 0 (54 acima de 12, uma a menos); JS 594/594; vizinhança 177 arquivos: 3160 passed, 83 skipped, 0 failed.
- [x] 6. Push da branch e relatório `~/workspace/orquestracao-claude/conta3-335-resultado.md`. Sem PR (a mesa abre).

## Fora do escopo

Outros cartões; `app/narrator.py` fica como está (a sincronização do turno já existe).
