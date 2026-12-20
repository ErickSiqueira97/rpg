# Pista "validada" não completa o marco (Wendel, 20/12)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/pista-marco-comunicacao`, base equivalente à
`main` `a2b8a7a9`. Push e PR ficam com o coordenador.

## Diagnóstico

O motor está certo: `pistaSeguida` só fecha com ação jogada e teste vencido mirando o marco (`app/marco_acao.py`).
O defeito é de comunicação: a IA chamou a pista de "(validada)", a tela a mostrou como sucesso e nada dizia o que faltava.

## Plano

1. `app/story.py`: pista é fato descoberto. Tirar selos de conclusão ("(validada)"); barrar a que repete o rótulo ou o
   objetivo de um marco e a que ainda afirma conclusão. O crédito do marco pelo motor não muda.
2. Prompt: regra de pistas em `SYSTEM_PROMPT` e nas `_NOTAS` de `app/marco_acao.py`: não marcar e não dizer que marcou.
3. Dica do marco pendente no estado servido (`dicaPendente` e no objetivo do mapa), fora do fim travado também; a tela a
   mostra no painel Missão e no cartão do ponto do mapa.
4. `consequenciasDoTurno`: pista nova sem crédito de marco entra como "neutro", seguida da dica; com crédito, "bom".

## Aceite

- Pista aceita nunca afirma conclusão nem repete o rótulo do marco; pista normal passa intacta; "Parcial: " intacto.
- Dica servida com marco do meio pendente, sem esperar o fim travado; sem marco pendente, sem dica.
- Testes focados, testes JS, peso (até 240 KB), `ruff` e catraca verdes, sem subir tetos.

## Passos

1. [x] Documento da fase.
2. [x] Testes de regressão, falhando pelo motivo certo (25 de 37 em Python e 3 de 4 em JS antes da correção).
3. [x] Pontos 1 e 2 (texto da pista e prompt).
4. [x] Pontos 3 e 4 (dica e banner).
5. [x] Verificações e checkpoint final.

## Checkpoint final

Commits: `abd9f75` (doc), `c161b59` (pista e prompt), `282ba23` (dica e banner), `27c9a4a` (prompt no orçamento de
tokens e mapa do que falta), mais o deste checkpoint. Sem push e sem PR.

| Arquivo | Mudança |
|---|---|
| `app/pista_texto.py` (novo) | tira selos ("(validada)", "— cumprida", "Pista validada: ...") e barra rótulo ou objetivo de marco aberto e afirmação de conclusão |
| `app/story.py` | usa a regra em `_pistas_do_turno` e no fim de `validate_narrator_patch`; prompt |
| `app/marco_acao.py` | `_NOTAS` proíbem também dizer que o passo foi cumprido |
| `app/desfecho.py`, `app/engine/npcs.py` | `expor_dica`: `dicaPendente = {marco, texto}` e `dica` no objetivo do mapa |
| `static/app.js` | dica sob o mapa no painel Missão (ou no próprio marco, sem mapa); banner neutro sem crédito de marco |
| `static/mapa.js` | dica no cartão do ponto |
| `tests/test_pista_nao_e_marco.py`, `tests/js/pista-marco.test.mjs` (novos) | 37 e 4 testes |
| `docs/mapa-do-que-falta.md` | item marcado; trocar a branch pelo número do PR |

| Verificação (código final) | Resultado |
|---|---|
| Suíte completa | 3494 passaram, 22 pulados, 1 falha e 1 erro de coleta, ambos de fora da frente (abaixo) |
| Testes JS | 266 passaram, 0 falhas |
| `ruff check app` e `scripts/catraca.py` | limpo; exit 0, `docs/catraca.json` intocado |
| Primeira tela | 234,5 KB (antes 234,3; teto 240) |
| Chromium em 360×640, 412×892 e 1366×768 (modo falso, missão do Mercado de Sal) | dica no painel e banner neutro, sem rolagem horizontal; cartão do mapa conferido só em 1366 |
| 462 textos dos roteiros do repositório pela regra da pista | nenhum alterado ou barrado |

Vermelhos que não são desta frente:

- `test_livro_dos_achados.py::test_tela_so_baixa_ao_abrir`: o commit de base `1b96736` trouxe o `app.js` com
  `achados.js?v=3`, mas o teste daqui ainda espera `?v=2`. **Conferir no PR** se a `main` já tem o teste com `?v=3`.
- `test_gerar_missao.py` não é coletado: falta o Pillow (`PIL`) no venv da casa. O CI instala.
- PostgreSQL e as conferências de tela do CI não rodaram aqui.

## Desvios e limites (para o corpo do PR)

- A regra do texto ficou em módulo próprio, não dentro de `story.py`.
- O prompt já estava no limite de tokens que `test_memoria.py` cobra. Para a regra caber, saiu uma frase redundante do
  `SYSTEM_PROMPT` ("Use cada um para sua finalidade e não substitua fatos canônicos por invenções"); a linha seguinte já
  manda não contradizer o cânone.
- A pista barrada ainda vale para o motor creditar o marco com teste vencido, como antes: só o texto não entra.
- A dica entra no banner só quando há pista nova sem crédito de marco, para não se repetir em todo turno.
- `world["dicaDoMarco"]` (fim travado) não mudou. Com o fim liberado, a dica pula os passos já contornados.
- A mesa em grupo recebe a dica no cartão do mapa; a lista de marcos dela já tinha o seu "falta: ...".
- "validada", "cumprida", "concluída", "completada" e "finalizada" barram a pista em qualquer posição: um fato legítimo
  como "o pacto foi cumprido em 1802" também cai.
- Pistas "(validada)" já gravadas em missões salvas continuam no Diário; não houve migração.
