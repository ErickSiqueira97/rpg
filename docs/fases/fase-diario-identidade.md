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

## Auditoria do Duet — cruzamento

A auditoria de 21/12 achou furos que a primeira rodada não nomeou. Testes em `tests/test_diario_identidade_auditoria.py`.

| Item | Situação | Desfecho |
|---|---|---|
| 1. "None" depois da revelação | corrigido aqui | `npcs.identidade_conhecida`: ator sem `nomeReal` atende pelo `nomePublico` no contexto do narrador, na linha de revelação, no painel, no mapa e no Diário. Cripta de Khorval, Labirinto dos Espelhos e `grupo-contencao-2` têm teste próprio. |
| 2. Cinco casos só do Diário | mesmo ato: já coberto; ato seguinte: corrigido aqui | Na saga, a pessoa volta no ato seguinte sem o ator, e o Diário abria outra linha. Agora a entrada revelada tem a chave do ID do ator, reconhecida nos outros atos. Diário já gravado com a chave antiga não duplica. |
| 2. Junção pelo ID | corrigido aqui | Painel, presentes, Diário e patch do narrador juntam pelo `atorId`; o codinome fica em `aka`. O nome só decide quando a entrada ainda não tem ID. "Tácito Rubrica" não se funde com o "de outra linha do tempo". |
| 2. Contagem | corrigido aqui | A matriz enumera todos os atores com segredo, 120 (100 em solo e sagas, 20 nas campanhas de grupo), e cobre os 118 da auditoria. Os 100 da primeira rodada deixavam as campanhas de grupo de fora. |
| 3. `chefe.citado` com os dois nomes | corrigido aqui | Depois da revelação valem o codinome e o nome real; antes, só o codinome. Farol e `livro-do-sal`. |
| 4. Disposição narrada | corrigido aqui | `app/disposicao.py`: só o motor grava `npc["confirmado"]` (reputação, elenco da saga, tripulação). O Diário registra só o confirmado; a memória usa a mesma marca. Papel que afirma relação ou estado ("aliado", "vigia rendido") perde essa parte. |

O teste `test_item22` (`tests/test_fase2_frente_d.py`) teve o cenário alterado, não a asserção: "aliada" passou a vir confirmada
pelo motor, que é a regra nova.

Limites do item 4:

- Na saga, a disposição narrada no fim do ato ainda move a relação do elenco em até 1 ponto (`app/sagas.py::registrar_conclusao`),
  e o rótulo dessa relação entra como confirmado no ato seguinte. É mecânica de campanha que já existia; mudar é decisão da mesa.
- A limpeza do papel é por palavras: um estado fora da lista passa.
- Save anterior perde do Diário a disposição sem marca até o motor confirmar de novo.

Fora desta continuação, registrado para frente própria:

- Ilda Gaveta: "o Sem-Rosto" do `areal-ato-4` volta como ator novo no `areal-ato-5` com o mesmo ID. É correção de conteúdo.
- Negação nas escolhas consequentes (`escolhas_dados.py`: "Não vou pegar o atalho" gravou "Cortou caminho..."): é da frente
  de negação em `escolhas.py`.

### Checkpoint da continuação

A sessão anterior caiu sem commitar. O diff que ela deixou foi conferido contra os 4 itens; nada precisou ser revertido.

| Verificação, no código de `e51a246` | Resultado |
|---|---|
| Teste da auditoria no motor anterior (`f2efe99`) | 143 de 264 falham |
| Focados: auditoria, `test_diario_identidade.py` e `test_fase2_frente_d.py` | 411 passaram, 0 falhas |
| Vizinhança, 205 arquivos | 3.328 passaram, 22 pulados, 0 falhas |
| Ruff em `app` e nos três testes | sem avisos |
| Catraca com mypy | passou: 55 funções acima de 12, 0 erros do mypy no motor |

Das 143 falhas, 120 são a matriz, que também cobra os campos novos `atorId` e `aka`: elas não provam 120 duplicações.
Os testes de JS não rodaram de novo, porque esta continuação não mexe em `static/`. A suíte completa fica para o CI.

Commits: `7ed62e9` (item 1), `c6135c1` (item 3), `c315198` (item 2), `e51a246` (item 4). Head do código: `e51a246`; depois
dele só há documentação. Push e PR ficam com o coordenador.

### Publicação (21/12)

- Branch rebaseada sobre a main `2a14344`; ajuste de auditoria `30aa62e` (Rosália, #347, já em cena no painel).
- Verificação no head `30aa62e`: focados (`test_diario_identidade.py`, `test_diario_identidade_auditoria.py`,
  `test_mapas.py`, `test_painel_provedores.py`) 444 passaram, 0 falhas; `ruff check app` (0.16.9) sem avisos; catraca
  passou (54 funções acima de 12, 0 erros do mypy no motor).
- PR #351 aberto; merge em squash fica com o vigia depois do CI verde.
