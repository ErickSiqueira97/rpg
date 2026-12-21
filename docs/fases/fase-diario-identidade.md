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
5. [ ] Vizinhança rodando no código final; ruff e catraca limpos.
6. [ ] Checkpoint final.
