# Cartão 327 — D11: o campo da jogada e as ideias (tela da missão)

Origem: playtest do Quati, fatia A–S, corrida de 29/12 11:12–11:31. Branch `caju/cartao327-d11-jogada`. Draft, sem merge.

## Defeitos

1. Ação livre enviada continua no campo até a narração inteira terminar (dado + IA): parece que não foi.
2. Tocar numa ideia envia na hora, sem o jogador ler/editar.
3. "Tentar de outro jeito" virava jogada (o árbitro escolhia Persuasão −1) sem o jogador dizer a abordagem.

## Plano (menor mudança)

- `static/acao.js` `enviar`: envio que veio do campo limpa o campo na hora; o placeholder vira "Jogada enviada…"
  durante o turno; em falha o texto volta ao campo (se o jogador não escreveu outra coisa). O rascunho guardado só
  sai depois do turno confirmado (recarregar no meio não perde a jogada).
- `static/acao.js` `enviarDoCampo`: texto que termina em `:` (o molde "Tento de outro jeito: " ou "Falo com X: " sem
  completar) não sai; aviso pede para completar. Sem mecânica nova no servidor.
- `static/app.js` `atualizarAtalhos`: ideia com texto preenche o campo (`envioDeAcao.preencher` + foco no fim), não
  envia. "Encerrar a missão", "Pedir um rumo" e "abrir a Mochila" continuam como estão (não são jogada escrita).
- Testes: `tests/js/acao.test.mjs`, `tests/js/sugestao-um-clique.test.mjs`, `tests/test_aventura_tela.py`.

## Divergências nomeadas

- Os testes que exigiam "o campo não limpa antes da resposta" e "sugestão envia na hora (solo)" mudaram: o cartão
  inverte exatamente essas regras.
- A **mesa em grupo** (`static/grupo-ferramentas.js`) continua enviando a ideia num toque — o cartão fala da tela da
  missão; a mesa tem o fluxo "marcar pronto". Fica para outro cartão, se a mesa quiser.
- Chips de mecânica (desfecho, sombras, Restauração do Poço, Rerrolar/Manter com Inspiração) também passam a
  preencher: o cartão diz "nunca envia sozinha". Custa um toque a mais ("Agir").
- Enter com o campo vazio durante o turno (o campo já esvaziou com a jogada) fica calado, sem "Escreva o que você faz".
- Servidor intocado: a opção "Tentar de outro jeito" (`opcoes_de_repeticao`) já tem o texto-molde "Tento de outro
  jeito: "; o defeito era o toque mandar o molde sem completar.

## Checkpoint

- [x] Branch publicada (push por SSH). PR draft: o conector recusou abrir; título e corpo no resultado, a mesa abre.
- [x] acao.js: limpa no envio + "Jogada enviada." + volta na falha + molde incompleto não sai
- [x] app.js: ideia preenche (foco e cursor no fim)
- [x] testes JS (554/554) e py da tela; ruff limpo; catraca ok
- [x] 3 réguas no app real: `~/workspace/orquestracao-claude/provas-cartao327/` (39 OK, capturas c327-*.png)
- [x] pytest completo (-n 4, fora do tmpfs): 7616 passed, 126 skipped, 1 failed (`test_carga::test_cem_jogadores_simultaneos`, p95 por tempo; falha igual na main, sozinho: 32 s na main, 36 s aqui)
- [x] resultado em `~/workspace/orquestracao-claude/sasa-327-resultado.md`
