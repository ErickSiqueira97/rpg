# Cartão 274: latência da voz do narrador no Discord (refação, Conta 3)

Especificação: o desenho original (`cartao274-resultado.md`, 26/12). A branch original
(`caju/cartao274-voz-latencia`) nunca foi empurrada e se perdeu; esta é a refação, 29/12.

## Causa (do desenho original)

1. A pré-síntese do #579 quase não adianta o 1º pedaço: o bot pede ~0,1–0,45 s depois e cai na síntese em andamento.
2. Os 2 pedaços sintetizavam juntos e disputavam a CPU (1º pedaço +12% a +95% mais tarde, 8 de 8 pares).
3. O modelo Kokoro fica frio a cada deploy (o bot com AUTO_LIGAR não reinicia junto).

## Passos

- [x] 1. PR em draft com este documento.
- [x] 2. `Vozes.presintetizar` em sequência; cada pedaço já entra em `_em_andamento` no agendamento.
- [x] 3. `Vozes.aquecer` + chamada no boot em função à parte (não engordar o `create_app`).
- [x] 4. Trava de carga do modelo Kokoro + log de tempo.
- [x] 5. `tests/test_voz_latencia_274.py` + vizinhança, ruff, catraca.
- [x] 6. Push do código, corpo do PR atualizado.

## Gates (29/12)

- `tests/test_voz_latencia_274.py`: 9/9. 8 deles ficam vermelhos no código de antes (o que segue verde é a guarda
  "o 1º falhando não prende o 2º").
- Vizinhança (bot ×4, voz ×4 + o 274, grupo ×4, abertura, ux5_bugs; 14 arquivos): 162/162.
- `ruff check .`: limpo. `scripts/catraca.py`: sem piora (3 itens melhoraram; o `create_app` não ganhou ramo).

## O que mudou (arquivo a arquivo)

- `app/voz_servidor.py`: `_agendar` registra a síntese em `_em_andamento` no ato; `_produzir(..., depois=)` espera a
  tarefa anterior (bem ou mal) antes de sintetizar; `presintetizar` encadeia os pedaços e entrega à vigia
  (`_vigiar_presintese`, nunca levanta); `aquecer` (sem cota, sem cache, sem download); trava de carga do Kokoro com
  log `voz kokoro: modelo carregado em Xs`.
- `app/rotas_voz.py`: `aquecer_no_boot` (função à parte, só com `RPG_BOT_SEGREDO`).
- `app/factory.py`: uma linha no lifespan chamando `aquecer_no_boot`.

## Medição local (29/12)

Não coube: com a máquina em carga ~9, a 1ª síntese fria da instância "antes" passou do teto de 40 s e o script
(`tmp-274/scripts/antes_depois.py`) abortou. O `aquecer` novo rodou (25,9 s frio nessa carga). Valem os números da
sessão original (26/12) citados no PR; o número que fecha é o de produção.

## Checkpoint

Passos 1–6 feitos. PR #691 (draft). Falta, fora desta sessão: CI 16/16, merge pelo vigia, deploy; contar no log
`aquecida no boot em Xs` (servidor) e `primeira frase da narração na fila em Xs` (bot, cauda > 1 s / > 2 s antes e
depois); prova ao vivo do Erick.
