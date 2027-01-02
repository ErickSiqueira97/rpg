# Cartão 299 — Torre-dungeon no Componente Master de Missão (piloto dos andares 1–3)

Branch `caju/cartao299-torre-componente` · Conta 3 · base `ssh/main` `c7fee610` (rebase de 02/01 ~01:10; antes `76b57916`).
Brief: `briefs-fila-01-01/brief-conta3-299-torre-componente.md` + `prompt-conta3-299-retomada-vigia-2226.md`.
NÃO mexe no PR #679 (piloto de botões reprovado). A mesa abre o PR.

## Desenho do Erick (31/12 13:30–13:35, é o que vale)

A Torre é uma campanha infinita DENTRO do componente master de missão (cartão 375): mesma Cena (narrador, PV/PE,
chips, barra de técnicas, Agir); o painel Missão vira a vista da Torre; o Diário guarda os andares vencidos. Cada andar
é uma mini-missão com mecânica própria antes/junto do chefe; o narrador costura a subida.

## Escopo desta entrega (um passo)

1. **Andares 1–3 com mecânica** (dados em `data/torre/provas-piloto.json`, motor em `app/torre_provas.py`):
   - 1º **furtividade**: passar pelas sentinelas sem ser visto. Chegar escondido = o guardião começa desprevenido
     (o herói age primeiro); ser visto = o guardião desperta e rola iniciativa.
   - 2º **rastro/porta**: seguir o rastro e achar a porta escondida do guardião; cada pista falsa custa PV.
   - 3º **chefe com mecânica**: o guardião luta protegido por um selo (+Defesa); um teste para quebrar o selo tira a
     proteção, no meio da luta.
   - Os testes são do motor compartilhado (`resolve_action`, desafios com repetição e "passa com custo" depois de 2
     falhas); o servidor monta a intenção do teste a partir do andar (a IA só narra).
2. **Costura da subida**: abrir o andar grava a cena de chegada (porta, escada, o andar novo) na trilha da narração;
   cumprir a prova grava a passagem para o guardião; o narrador recebe o andar e a etapa a cada turno.
3. **Recompensa por andar vencido** (QA Bambu 01/01 15:35/16:05: andares vencidos sem crédito): cada andar do piloto
   paga Runas na vitória, uma vez por temporada e herói (chave de idempotência na carteira). O caminho marco/recuo
   (pós-#864) continua pagando. Testes nos dois caminhos.
4. **Tela**: a subida monta o componente (`static/missao-tela.js`) em `#torre` (prefixo `torre-`); o painel Missão
   mostra a vista da Torre (andar, etapa, próximos andares, recorde); o Diário guarda os andares vencidos; Seguir /
   Descansar / Recuar entram como opções do painel.

Fora (frente seguinte): andares 4+ com mecânica, ranqueada da Torre, painel público, Torre em grupo no componente,
andar raro de adestrar o guardião.

## Checkpoint (fonte da verdade)

- [x] Rebase na `ssh/main` fresca (76b57916), worktree limpo.
- [x] Leitura: Torre atual (motor/serviço/narração/tela) e componente 375.
- [x] Pausa da mesa 01/01 22:52 (prioridade 438); retomada 02/01 00:56. Checkpoint commitado (`data/torre/` liberado
      no `.gitignore`), repro `test_zz_299_local.py` descartado (era só print de depuração), rebase em `c7fee610`
      (conflito em `gravura.css`: lado da main com o `.acao-motivo` do 161, mais `#torre`).
- [x] CSS do componente vale para `#torre` (`:is(#jogo, #grupo-partida)` → `+ #torre`; ids `+ #torre-X`) e os pins dos
      testes acompanham (mesmo contrato, um prefixo a mais). Peso da 1ª tela: 245 623 B de 245 760 (folga 137 B).
- [x] Dados + `app/torre_provas.py` + motor (abrir_andar/agir) + testes do motor (11 em `test_torre_provas_299.py`).
- [x] Recompensa por andar no motor + teste (vitória paga; recuo segue; não paga duas vezes na temporada).
      Pela API: `tests/test_torre_provas_api_299.py` (andar a andar 3/4/5 Runas; marco do 5º + recuo = +25).
- [x] Serviço/vista + narração com a etapa + testes da API (`subir` liga as provas, `seguir` herda; chegada
      gravada como narração do andar; vista com `prova`, `premios`, guardião `espera`; `agir` devolve `premio`).
- [x] Tela: `torre.js` monta o componente em `#torre` (vista manda `mundo` = `npcs.mundo_publico` da luta); teste JS
      `tests/js/cartao299-torre-componente.test.mjs`; `scripts/ux/checar-torre.mjs` reescrito para o componente:
      "tudo certo" em 360×640, 412×892 e 1366×768 (andar 1, luta, intervalo, descanso, voltar/continuar, andar 2, recuo).
- [x] Gates: ruff 0.16.9 ok; catraca ok (54 acima de 12, nenhuma nova); pytest vizinhança 475 passed / 102 skipped (PG);
      JS 773/773.
- [x] Push + relatório `comentarios/299-conta3-20270102.md`. A mesa abre o PR.

## Divergências (nomeadas)

- **Furtividade: passo falho é atravessado com ruído.** O plano dizia "duas falhas = visto" sem dizer o que a falha
  faz com o passo. O motor compartilhado não rerrola a mesma Furtividade no mesmo alvo (regra de repetição), então
  ficar no passo tornava a 2ª falha impossível. A falha atravessa o passo e soma 1; duas = visto.
- **Obstáculos do andar em `mundo["perigosAvisados"]`.** Sem isso, "sigo as pegadas" era dispensado como ação
  trivial (`testes.dispensar_trivial`) e o andar 2 não rolava. É o mecanismo que o componente já tem (perigo
  anunciado não é trivial), não um atalho da Torre.
- **Inspiração Heroica na prova:** a rerrolagem troca a falha (sai da conta; a pista fica achada), não é tentativa
  nova. O PV da pista falsa não volta (a armadilha já disparou). Rerrolar a falha que já deixou o herói visto não
  desfaz o "visto" (a prova já fechou): fica para a frente seguinte, se o Erick quiser.
- **Guardião desprevenido = "Atacar de surpresa" na Cena.** O componente não conta inimigo `ativo: false` de vida
  cheia como luta (critério do servidor, o guardião que dorme no farol); o critério não mudou. A Torre põe a opção.
- **Rastro: "procuro" não escolhe a perícia.** O fail-forward do motor (3ª abordagem diferente passa com custo)
  só chega se as três perícias forem alcançáveis; "Procuro rastros" é Sobrevivência.
- **Fora desta entrega, na tela:** barra de técnicas na Torre (o `eventos.tecnicas` pede o módulo de ferramentas da
  mesa), o botão Ficha do herói (escondido na Torre), o espaço reservado do Mapa (decisão do componente) e os emojis
  das linhas do motor (o solo os troca por glifos em `app.js`; a Torre ainda não).
