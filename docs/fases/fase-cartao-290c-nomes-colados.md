# Cartão 290c — palavras coladas em volta de nomes (sintoma 1 do reteste do Bambu)

Branch `conta3/290c-nomes-colados` (base `ssh/main` af51209f). Checkpoint vivo da frente.

## O defeito

Reteste do Bambu (solo, Cinzário): "OEscavador de Ácidoemerge", "Maírasuspira", "relata aMaíracomo oEscavador",
"Seu golpe acerta:Escavador de Ácidosofre 2 de dano".

## Onde o espaço morre (o que foi provado)

- **Não é o servidor nem o front que apagam espaço.** Com o texto espaçado, nenhuma etapa o tira: `parse_narration`
  (`sem_lacunas`, `_sem_metadados`), `limpar_prosa` (`sem_emoji`, `sem_jargao_do_motor`, parêntese de escolha),
  `ajustar` (gênero), `use_character_name`, `separar_nomes_colados`, `preencher_cd_vazia`, `fade_to_black` e
  `ocultar`. No navegador real (`renderizarNarracao` + `textComRealce` + a revelação do `animar.js`), o `textContent`,
  o `innerText` depois da revelação e o `ariaSnapshot` mantêm os espaços.
- Quem cola é a saída do modelo, como nos playtests de 15/12, 21/12 e 27/12 ("oSalão", "aGuilda", "verDalva"); a
  rede é `app/story.py::separar_nomes_colados`. Com os nomes da cena conhecidos (mundo real da caçada), ela
  deixava passar duas das formas do relato:
  1. artigo maiúsculo no começo da frase ("OEscavador"): a borda esquerda só via minúscula;
  2. nome colado dos dois lados fora de verbo de fala ("aMaíracomo"): cada regra exigia a outra borda livre.

## Correção

- `separar_nomes_colados`: para nome com maiúscula, "O/A/Os/As" colado antes dele e o nome colado entre duas
  minúsculas ganham os espaços.

## Passos

- [x] Passo 0 — diagnóstico e este documento.
- [x] Passo 1 — `tests/test_cartao290c_nomes_colados.py`: as 4 frases do relato com os nomes do mundo real;
  falha na main ("OEscavador", "aMaíracomo").
- [x] Passo 2 — correção; 115 testes dos arquivos de nomes colados/texto passam.
- [x] Passo 3 — gates: `ruff check` ok; `python scripts/catraca.py` exit 0 (3 itens melhoraram, sem `--gravar`).
- [x] Passo 4 — branch `conta3/290c-nomes-colados` no remoto (push SSH); PR em draft pela op `pr-merge-conta3-290c-nomes-colados` da fila de publicação (corpo em `~/workspace/orquestracao-claude/`), merge depois do CI 16/16. Resultado das três frentes em `conta3-290c-resultado.md`.

## Fora desta frente (não provado)

- Com os nomes conhecidos, a rede de antes já separava "Maírasuspira", "Ácidoemerge" e "Ácidosofre"; o relato
  mostra os três colados. Sem a saída bruta daquele turno (log de produção) não dá para provar por que a rede não
  os pegou ali. Em especial, "Seu golpe acerta: … sofre 2 de dano" é a frase da narração de reserva, que o
  servidor escreve COM espaços: ou o modelo a copiou do resumo num turno seguinte (a reserva vira `beat`), ou a
  leitura do texto foi feita no meio da revelação (o `innerText` dá "OEscavador" durante a animação por causa da
  capitular). Pedir ao Bambu como copiou o texto, ou o turno pelo `/admin`.
