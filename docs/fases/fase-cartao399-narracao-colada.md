# Cartão 399: narração colada e markdown cru no histórico

Branch `caju/cartao399-narracao-streaming`, base `0e29ede2` (main, #836). Frente da Narração (Conta 2).

## Defeitos (QA de 31/12: Quati, Sol, Bambu)

1. A narração chega colada no streaming: palavras sem espaço entre elas.
2. Markdown cru (asteriscos e outras marcações) aparece no histórico da conversa.

## Investigação (checkpoint vivo)

- [x] **Streaming no servidor:** desde a Nota 91, a prosa sai em UM evento `token`, já conferida
  (`app/narrator.py`, `yield GameEvent("token", {"texto": narrative})`). O SSE (`app/rotas_comum.py::_sse`) usa
  `json.dumps`, e o leitor do cliente (`static/app.js::lerEventos`) faz `JSON.parse`. Nenhum espaço se perde no transporte.
- [x] **Gateway e provedores:** `chunk_text` devolve o `delta.content` sem aparar; o `"".join(raw)` junta sem cortar.
- [x] **Revelação palavra a palavra** (`static/animar.js::revelar`, usada por solo, mesa e Torre): cada `<span>`
  carrega o espaço que vem depois da palavra. Medido no navegador (360×640) com SSE controlado e com o narrador falso:
  `innerText` e captura no meio da revelação têm todos os espaços.
- [x] **Causa encontrada no texto que o modelo manda.** O narrador às vezes escreve o nome em destaque com markdown e
  sem os espaços: `a**Maíra**responde`. `separar_nomes_colados` (`app/story.py`) já corrige `aMaíraresponde` →
  `a Maíra responde` (playtest de 15/12, "nome em destaque"). Mas as âncoras dele (`(?<=[a-z])Maíra`) não casam quando
  há um `*` no meio, e nenhuma etapa do cano (`parse_narration`, `limpar_prosa`, `separar_nomes_colados`, cliente) tira
  markdown. Resultado: `a**Maíra**responde` chega à tela e ao banco colado e com os asteriscos. Os dois sintomas do
  cartão vêm do mesmo texto.

  Provado:
  `separar_nomes_colados('Você vê a**Maíra**responde no**Salão**.', ['Maíra','Salão'])` devolve o texto intacto;
  sem os `**`, devolve `'Você vê a Maíra responde no Salão.'`.

## Correção (no cano compartilhado)

- `app/prosa_limpa.py::sem_markdown` e chamada no começo de `limpar_prosa`, o funil comum de solo
  (`turno_etapas.texto_da_cena`), mesa (`grupo_narracao`) e Torre (`torre_narracao`). O duelo (`pvp.py`) monta a
  própria cadeia e também passa a chamar `sem_markdown`.
  - ênfase (`**x**`, `*x*`, `__x__`, `_x_`): fica o texto. Marcador grudado numa letra vira espaço
    (`o**cais**ao` → `o cais ao`), porque ninguém escreve ênfase no meio de uma palavra em português;
  - título (`## `), marcador de lista (`* `, `+ `), citação (`> `), régua (`---`, `***`) e crase de código saem;
  - a lista com hífen (`- `) fica: em pt-BR é também travessão de fala.
  Como `sem_markdown` roda antes de `separar_nomes_colados`, o nome colado volta a ser separado.
- Histórico já gravado: `db.get_saga` devolve as mensagens do narrador passadas por `sem_markdown`. O que foi gravado
  antes da correção também aparece limpo, sem migração.

## Régua do cartão 409 (importador/verificador)

Este é um **defeito de cano**, não de dado: o markdown vem da resposta do modelo em tempo de jogo, não do arquivo da
missão. Por isso:
- o filtro fica no cano (acima), e o teste de regressão trava a classe;
- o verificador do importador (`scripts/gerador/`) ganha a checagem "texto da missão sem markdown", e a varredura do
  catálogo é rodada nessa classe (resultado abaixo).

## Testes

- [x] `tests/test_cartao399_narracao_limpa.py` (18 verdes): `sem_markdown` (casos), nome colado com `**` separado, turno solo por
  SSE com narrador que manda markdown colado: o texto do `token`, o `done` e o histórico gravado (`GET /api/sagas/{id}`)
  são idênticos e sem marcação; streaming em pedaços (o leitor do cliente) rende o texto idêntico ao final.
  Retomada pós-reboot: o teste de turno punha a prosa com markdown já na abertura, e o turno igual à abertura caía
  na reserva (validador "repete a abertura", cartão 290). A prosa entra só depois da abertura, e o teste confere
  `narracaoReserva is False`.
- [ ] Gates: ruff, catraca, `node --test tests/js/*.test.mjs`, pytest da vizinhança.

## Divergências do plano

- Não houve perda de espaço no transporte do streaming: a causa é o texto do modelo com markdown, que trava o
  separador de nomes colados. A correção é no texto (servidor), não no leitor SSE.
