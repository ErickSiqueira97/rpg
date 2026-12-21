# Diário fiel e identidade única do ator (playtest do Farol, 21/12)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/diario-fiel-identidade`, empilhada sobre
`caju/conclusao-escolha-final` (PR1, `7606ab4`). Push e PR ficam com o coordenador. Evidência: achados 2 e 3.

## Diagnóstico

### Defeito 1: o Diário inventa evento

"Elói Varela permite que você suba ao topo do farol junto" não existe em nenhum texto do conteúdo nem do motor. A seção
"Linha do tempo" da tela não lia o Diário do motor: lia o `resumo`, que é o `beat` do narrador, uma frase livre da IA
gravada sem conferência (`app/narrator.py` → `update_summary` → `static/app.js::linhasDoDiario`). O mesmo texto volta ao
narrador no turno seguinte como memória.

Outros pontos em que texto da IA virava fato no Diário:

- a decisão final aceitava a frase do narrador (`marcos.escolhaFinal` ou o `beat`) no lugar da frase do jogador;
- a pista do narrador podia afirmar passagem pacífica de um chefe que o motor não deu por superado.

E o marco dizia só "(cumprido)", sem o caminho. Os rótulos de marco de inimigo dos 366 roteiros são neutros
("superado", "contida"): nenhum conteúdo declara um caminho.

### Defeito 2: Guardião e Elói como duas pessoas

Depois da revelação, o motor entregava os dois nomes:

- `objetos.npcs_presentes` listava sempre o codinome, então o narrador lia "Guardião" presente e "Elói" como outro;
- quem caiu em combate continuava "em cena" e sumia da lista de inimigos: o contexto não dizia que Elói e o Guardião
  caído eram o mesmo. Daí "não parece ter notado o que aconteceu com Elói Varela";
- `world.npcs` guardava uma entrada por nome, e o Diário, uma linha para cada;
- a memória de NPC e o ECHO procuravam só pelo nome atual.

São 100 atores com segredo no jogo. Dois têm inimigo ligado: o Farol e `livro-do-sal`.

## Regra nova

1. A linha do tempo sai dos marcos e das decisões do motor, nunca do resumo da IA.
2. O marco registra o caminho real: em combate, na conversa, rendição, pistas, teste vencido.
3. A decisão final registrada é a frase do jogador.
4. Texto que afirma passagem pacífica de um chefe só é gravado se o motor o deu por superado ou rendido.
5. Ator revelado é uma pessoa: um nome na lista de presentes, no painel, no Diário e na memória. O codinome aparece só
   como "mesma pessoa que".
6. Quem caiu em combate não está "presente" para ouvir ou falar, e o contexto diz que caiu.
7. Antes da revelação nada muda: nome real e profissão seguem em segredo.

## Passos

1. [x] Diagnóstico e documento da fase.
2. [x] Testes de regressão (Farol, `livro-do-sal` e todos os atores com segredo), falhando antes da correção.
3. [x] Identidade única no motor.
4. [x] Diário fiel: caminho do marco, decisão, pista, resumo e linha do tempo da tela.
5. [x] Vizinhança, ruff e catraca.
6. [x] Checkpoint final.

## Placares

| Verificação | Resultado |
|---|---|
| Regressão antes da correção | 127 de 128 falhavam |
| `tests/test_diario_identidade.py` no código final | 133 testes, todos passam |
| Vizinhança, 164 arquivos, no código final (`db60fc9`) | 2.701 passaram, 20 pulados, 0 falhas |
| Testes de JS | 277 passaram, 0 falhas |
| Ruff em `app` e no teste novo | sem avisos |
| Catraca com mypy (venv de `~/.cache/rpg-verif`) | passou: 55 funções acima de 12, 0 erros do mypy no motor |

Parte das 127 falhas era função que ainda não existia, não o comportamento em si. Os 133 incluem 5 casos criados depois.
A suíte completa e os outros jobs do CI não rodaram aqui.

## Checkpoint final

O que mudou:

- `app/engine/identidade.py` (novo): diz de quem é um nome depois da revelação, o nome único da pessoa e como o motor
  resolveu o inimigo. Antes da revelação, não responde nada.
- `app/engine/npcs.py`, `app/engine/objetos.py`: uma entrada por pessoa em `world.npcs`, no painel, no mapa e na lista de
  presentes; quem caiu em combate sai dos presentes; o bloco do narrador diz que é uma pessoa só e que caiu.
- `app/memory.py`, `app/echo.py`, `app/engine/acao_fontes.py`: o que foi guardado com o codinome segue com a pessoa.
- `app/diario_guilda.py`: marco com o caminho real; entrada do codinome trocada pela da pessoa; passagem pacífica que o
  motor desmente não entra no resumo.
- `app/pista_texto.py`: a mesma regra para a pista escrita pelo narrador.
- `app/story.py`, `app/story_progresso.py`: a decisão gravada é a frase do jogador; o teste que creditou o marco fica
  em `marcosOrdem`.
- `static/pontos.js`, `static/app.js`: a linha do tempo da tela lê o Diário do motor.

Como fica o Farol do playtest:

- "Causa do farol descoberta (cumprido pelas pistas: Guardião do Farol de Véspera é Elói Varela)"
- "Guardião superado (cumprido em combate: Elói Varela caiu)"

Divergências:

- A suspeita era `sincronizar`. A frase falsa vinha do resumo da IA, que a tela mostrava como linha do tempo; por isso a
  frente tocou em `static/`.
- A linha do tempo fica mais curta: só marcos cumpridos e decisões, não mais uma linha por turno. As pistas seguem na
  seção própria.
- Além do Diário, a identidade única alcançou memória, ECHO e presença: sem isso o narrador seguia lendo duas pessoas.
- O PR não foi aberto antes do código: push e PR ficam com o coordenador.

Fora desta frente:

- O texto livre do narrador pode errar numa frase; o motor só garante o que entrega e o que grava.
- O filtro de passagem pacífica é por palavras: formulações fora da lista passam, e uma pista legítima do tipo "o
  Guardião deixa passar quem traz o selo" é barrada enquanto ele não for superado.
- Marcas de saga (`app/sagas.py::_marca_vale`): `inimigoCaido` trata chefe rendido (0 PV) como morto. Visto na leitura,
  não corrigido.
- Missão já encerrada não é reescrita; a que está em andamento se corrige no próximo turno. Save sem Diário da Guilda
  continua mostrando o resumo.
- A tela não foi conferida no navegador: a lista é a mesma, só muda o texto.
- `app/rotina.py` e `app/contratos.py` não foram tocados.
