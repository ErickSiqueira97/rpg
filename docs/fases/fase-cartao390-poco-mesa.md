# Fase — cartão 390: o Poço na mesa

Branch: `caju/cartao390-poco-mesa` (a partir da main `0e29ede2`). PR: aberto pela mesa.

## Defeito

Print do Erick (Praia dos Ossos, 31/12): o botão "Poço 0/3" não aparece na mesa; no solo aparece.

## Causa (três furos, todos no caminho de grupo)

1. **Tela:** só `hudSolo` (`static/app.js`) chama `hud.poco`; `hudMesa` (`static/grupo.js`) nunca chama, e `hud.poco`
   procurava a fileira só em `#jogo`.
2. **Servidor, exibição:** `resolve_action` põe `mundo.chamado` (via `chamado.publico`), mas na mesa `_devolver` joga
   esse campo no mundo COMUM (o último a agir) e `_meu_mundo` não recalcula pela ficha de quem olha.
3. **Servidor, progresso:** depois de cada ação a mesa só gravava as chaves da Inspiração na ficha. O que o motor
   marcou no Chamado (`chamadoDia`, `xpChamadoPendente`, `cargaPoco`, `exaustaoSistemaPendente`) se perdia: na mesa o
   Poço nunca andava e o XP do objetivo não era pago.

## Correção (no mecanismo, nada por missão nem por tela)

- [ ] `app/engine/chamado.py`: `pagar_pendente` (XP do Chamado na ficha) usado pelo solo (`narrator.py`) e pela mesa.
- [ ] `app/grupo_narracao.py`: a ficha da ação guarda Inspiração **e** Chamado (`_guardar_ficha_da_acao`), e paga o XP.
- [ ] `app/grupo_comum.py`: `chamado` é só do herói (`SO_DO_HEROI`), nunca do mundo comum.
- [ ] `app/grupo_mesa.py`: `_meu_mundo` calcula `chamado.publico` pela ficha de quem olha.
- [ ] `static/hud-missao.js` + `static/grupo.js`: `hud.poco(chamado, heroi, tela)`; a mesa chama com `#grupo-partida`.
- [ ] `static/hud-missao.css`: a regra do computador vale para `#grupo-partida` também.
- [ ] Verificador/varredura: teste que percorre TODA missão/campanha de mesa do catálogo e exige `meuMundo.chamado`
      (classe do erro: "modo mesa sem Poço"). Missão nova entra pelo importador e cai nessa varredura sem código novo.
- [ ] Gates: ruff, catraca, `node --test`, pytest da vizinhança.

## Fora do escopo (nomeado)

- Campanha de várias noites (`_recompensar`) não registra o objetivo "Conclua uma missão" — a missão de mesa
  (`mesa_missoes.pagar` → `pagar_conclusao`) já registra. Se o Erick quiser, cartão próprio.
- Restauração do Poço segue bloqueada na mesa (regra do jogo, `chamado.bloqueio`); o botão mostra o progresso.

## Checkpoint

- Passo atual: documento aberto; próximo é o servidor.
