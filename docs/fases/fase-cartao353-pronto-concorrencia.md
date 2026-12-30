# Cartão 353 · Mesa em grupo: o "pronto" se perde (concorrência)

Branch: `caju/cartao353-pronto-concorrencia` · cadeira: conta2 · base: `1f0c3e83`

## Diagnóstico (leva 16 do Codex + leitura do código)

Evidência viva: mesa do duo (30/12), a ação da Sol na rodada 11 ficou `pronto=0`, nunca processou e a mesa
pausou por inatividade. Três caminhos no código levam a isso:

1. **`acao` lê antes do `await` e grava depois, sem conferir** (`app/grupo_rodada.py`). Rodada, `ja_pronto` e
   `_ocupado` são lidos antes de `await _entrar_na_rodada` (moderação). Se nesse meio a rodada anda (o anfitrião
   narra, alguém sai) ou a narração começa, o UPSERT grava na rodada velha: turno gasto, ação perdida. Dois
   envios do mesmo herói (duas abas) gastam dois turnos.
2. **A narração que falha zera o pronto da rodada inteira** (`app/grupo_narracao.py`, `finally` do `_narrar`).
   O último a confirmar dispara a narração; se ela cai (vagas cheias, 409), o `UPDATE ... SET pronto = 0 WHERE
   round = ?` apaga também o pronto de quem já tinha confirmado. Só quem disparou recebe o erro; o outro não fica
   sabendo e a mesa espera por ele até pausar. É o caso da Sol.
3. **A pausa por inatividade devolve e zera os prontos** (`_fechar_paradas` → `_devolver_prontos`): a retomada
   perde a ação pendente.

## Plano

- [x] PR/doc da fase (este arquivo).
- [x] Testes que reprovam na base: `tests/test_cartao353_pronto_concorrencia.py` (4 reprovam na base, `33be1c1a`).
- [x] `acao` atômica por herói: depois do `await`, conferir rodada/estado/narração/pausa e a linha do herói sob a
      trava; mudou → devolve o turno e responde 409 (nada gravado em rodada velha); outro envio do mesmo herói já
      pagou → devolve o turno a mais.
- [x] `_narrar` que falha só devolve a ação de quem disparou (que recebe o erro); as dos outros seguem prontas e
      pagas.
- [x] Pausa por inatividade guarda a ação pendente; a retomada narra a rodada se todos estão prontos.
- [x] Refatoração para a catraca: `_gravar_acao` (rodada) e `_devolver_quem_disparou` (narração); `_narrar` 34→33.
- [ ] Gates: testes focados (5/5 ✓) + vizinhança (rodando), `ruff check` ✓, `python scripts/catraca.py` ✓.
- [ ] Relatório `~/workspace/orquestracao-claude/conta2-353-resultado.md`.

## Divergências

(nenhuma ainda)

## Checkpoint

Passo atual (30/12, sessão de relançamento): correção completa e commitada; rodando a vizinhança (testes que citam `grupo`). Falta: push, PR draft, relatório.
