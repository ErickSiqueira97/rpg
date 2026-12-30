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
- [x] Gates: testes focados 5/5 ✓; vizinhança (174 arquivos de teste que citam `grupo`, `-n 8`): 3225 passaram,
      103 pulados, 1 reprovado → era o contrato antigo da pausa (ver Divergências), ajustado e 22/22 ✓ no arquivo;
      `ruff check` ✓; `python scripts/catraca.py` ✓.
- [x] Push da branch. PR draft: a ferramenta do GitHub foi negada e o `gh` não está autenticado → a mesa abre
      (título e corpo no relatório `conta2-353-resultado.md`).
- [ ] Relatório `~/workspace/orquestracao-claude/conta2-353-resultado.md`.

## Divergências

- **Contrato da pausa por inatividade (fase 1d) trocado de propósito.** `test_trinta_minutos_sem_acao_pausa_e_devolve_a_cota`
  (`tests/test_ajustes_lobby_responsivo.py`) exigia que a pausa devolvesse o turno do pronto não narrado. O item 3 do
  diagnóstico é justamente isso: a pausa zerava o pronto e a retomada perdia a ação. Agora o pronto segue pronto e pago, e a
  retomada narra a rodada. O teste virou `..._pausa_e_guarda_o_pronto` e confere a linha (`pronto=1`, mesmo `turno_dia`)
  e a cota intacta, sem afrouxar nada. A mensagem da pausa já dizia "Tudo fica salvo". O encerramento por abandono
  (todos saíram) continua devolvendo os prontos.

## Checkpoint

Passo atual (30/12): correção + gates fechados, branch no ssh. Falta só a mesa abrir o PR draft (sem permissão daqui).
