# Fase: cluster do Farol (reteste do Bambu, 22/12 15:11–15:22, NO-GO)

Frente nº 1. Branch `caju/farol-cluster`, worktree `rpg-farol-cluster`, a partir da `main` com o #421. Um PR, commits
pequenos por item. Não mergear: a mesa publica.

Relatório: `side-chats/464eab44…/shared/relatorio-reteste-rpg-multiverso-2026-12-22-1511.md` (conta `bambu1`, Luna
Bambu, Via da Fé, nv 1). O #421 cobriu os 2 defeitos do roteiro roteirizado; a jogada real expõe o cluster abaixo, na
fronteira motor × classificação do narrador × combate.

Aceite: suíte nova cobre os 7 itens com o narrador classificando de jeitos variados (social, intuição, combate, sem
teste) + os 25 testes do #421 verdes; ruff + catraca. **O Farol NÃO é declarado concluído**: o playtest é do
Caju/Bambu. Aqui se declara o cluster coberto por teste.

## Itens

| # | defeito (relato) | causa raiz | conserto | teste |
|---|---|---|---|---|
| 1 | Marcos não avançam no recomeço (socorro + investigação, Mapa 0/3; passagem narrada e o marco não vira) | (a) a pista saía pela perícia do narrador, não pelo ponto citado: "Investigo o símbolo do poste" classificado Percepção/Intuição virava método "observar" e soltava pistas de outros pontos (até as pegadas da escadaria, no cais); o selo nunca saía. (b) "sem teste" num ponto não rolava nada. (c) "Tento passar pelo Guardião" não tinha resposta do motor e o narrador narrava a passagem | `pontos.ponto_citado`/`teste_do_ponto` (verbo de exame + ponto no lugar + pista existente); `npcs.metodo_principal` deixa o verbo do jogador vencer a perícia de olhar; `npcs._pista_do_ponto`; `chefe.passagem_barrada` (linha 🚧 na tela) + `PASSAGEM BARRADA` nas linhas do narrador; `termos` nos pontos do Farol | `test_farol_cluster_bambu.py` item 1 (4 classificações × poste/pegadas, API ponta a ponta) |
| 2 | Conversa vira luta: iniciativa empatada dá o 1º ataque ao Elói; "Seu ataque" aplica o dano do Elói na heroína | (a) `chefe._puxa_a_luta` fazia o chefe atacar sempre, qualquer que fosse a iniciativa rolada (regra do #227), e a mesa mostrava "no empate, você começa"; mesmo sem esse golpe, `_testar` marcava `vezDoInimigo` e `combate_vivo.pressao_do_inimigo` atacava logo depois. (b) A semente do golpe do chefe terminava em `\|chefe\|ataque` e `dados._origem` lia "ataque" = "Seu ataque"; a da pressão (`\|pressao`) saía "Rolagem" do jogador | Quem vence a iniciativa age primeiro (empate = herói): herói na frente, o chefe só entra na luta, `vezDoHeroi` corta a pressão neste turno e a linha diz "A próxima ação é sua."; chefe na frente, ataca. Semente `\|chefe\|inimigos`; `pressao` vira origem de inimigo na mesa | item 2 (empate/chefe na frente × persuasão/intuição/sem teste; pressão na luta). **Divergência**: `test_chefe_cara_a_cara` e `test_farol_pr4` fixavam "o chefe sempre ataca primeiro"; viraram 3 ramos (chefe na frente, empate, herói na frente) com asserções de vida, `inimigosAgiram` e linha |
| 3 | Rerrolagem com Inspiração sem efeito; inconsciente segue em combate, salvaguarda falha, Elói ataca → "Missão falhou" | A rerrolagem (`acao_testes._maybe_bonus_die`) só trocava `ultimaRolagem`; a consequência da falha contra o chefe (luta puxada, golpe que levou a Luna a 0) já estava aplicada e ninguém a desfazia. Além disso, contra o chefe sem o segredo a rerrolagem usava total ≥ CD em vez do 20 natural | `chefe.guardar_antes_da_luta`: com Inspiração para rerrolar, o mundo de antes da luta fica em `antesDaLutaComOChefe` (fora do `mundo_publico`: leva os segredos) só enquanto a oferta está aberta; `oferta_inspiracao.responder` sempre o tira; a rerrolagem que vence devolve o mundo, convence o chefe e marca o marco (linha "↩️ … a luta não chega a começar"). Sem o segredo, a rerrolagem pede o 20 natural. A queda/salvaguarda/morte depois era consequência: com a rerrolagem valendo, a cadeia não começa | item 3 (vence × 3 classificações; sem segredo pede 20; recusar descarta; sem Inspiração nada guardado; segredos fora da tela) |
| 4 | Persuasão 17×CD 13 rotulada "Falha" + regra oculta "só se rende com 20 natural" | A regra do #227 (chefe sem o segredo só com 20 natural) era aplicada depois de montar a linha "17 vs CD 13" e a mesa/voz liam a `cd` da rolagem; a sugestão "Negociar" dizia "teste com CD" | Decisão: a regra do 20 natural fica (é do Erick, #227) e passa a ser o que a tela mostra **antes e depois**: `chefe.so_natural` reescreve a linha ("d20 15 · Elói só se rende com um 20 natural (bônus e CD não contam) — falha"), a rolagem leva `soNatural`/`cd: 20`, `dados.resumo_mecanico` manda o d20 contra 20, a mesa escreve "Precisa: 20 natural", a voz não lê CD, e a sugestão "Negociar" com o chefe traz a nota da regra (20 natural, ou a CD do segredo). Com o segredo, a CD mostrada é a que decide | item 4 (negociação na luta × 4 classificações com e sem segredo; conversa fora da luta × 3) + `tests/js/chefe-so-natural.test.mjs` |
| 4 | Persuasão 17×CD 13 rotulada "Falha" + regra oculta "só se rende com 20 natural" | – | – | – |
| 5 | Entregar "sem abrir" narrado como "abre a caixa"; caixa fica na Escadaria e começa combate | (a) `objetos.processar` só reconhecia a entrega com **uma** palavra entre o verbo e quem recebe ("entrego caixa ao X"); "Entrego a caixa ao Elói" caía no ramo de largar e a caixa ficava no chão (reproduzido nas 4 classificações). (b) O narrador marcava `caixaAberta` e o motor aceitava sem olhar o texto do jogador. (c) O combate vem da classificação social contra o chefe (regra do #227, agora com a iniciativa do item 2) | `objetos._entregar`: quem recebe sai do texto em qualquer ordem ("entrego a caixa ao Elói", "entrego ao Elói a caixa"); presente recebe (linha diz "sem abrir" quando o jogador disse); ausente ou sem nome, a caixa **segue com você**; o chefe ainda obstáculo não recebe (depois de superado, recebe: é a escolha final). Só verbo de largar deixa no chão. `story._jogador_abriu` + `objetos.abriu`: `caixaAberta` só com o jogador abrindo ("sem abrir", "lacrada", "não abro" não abrem) | item 5 (2 lugares × 4 classificações; 3 frases com o Elói superado; ausente/sem nome; largar; 5 frases para `caixaAberta`) |
| 6 | Fagulha da Vigília em combate não rola ataque nem dano | A Fagulha estava acesa na Árvore e fora do deck. O motor só reconhece a técnica citada pelo nome se ela estiver no **deck** (`acao_fontes`, `intencao.tecnica_citada`, `techniques.escolher`); fora dele, sem a palavra "técnica" no texto, a intenção virava "nenhum" e a vez passava ("falar não é uma ação de luta") com o Elói atacando. A aba Técnicas não mostra mais deck desde o PR6, então o jogador não tinha como prepará-la (reproduzido nas 4 classificações) | `techniques.citaveis`: com a Árvore ligada **e** a ficha já na Árvore, técnica acesa citada pelo nome conjura mesmo fora do deck (decisão do Erick registrada em `app/arvore.py`: "Loadout nenhum: na missão vale tudo que está aceso"). **Divergência**: é a fatia do A18 (motor sem deck) só para a técnica citada; sem citar, o motor segue escolhendo do deck. Ficha legada (sem Árvore) mantém "não está preparada no deck" (Fase 2, item 7, testes intactos) | item 6 (técnica/ataque/sem teste/Crenças: rola, fere o Guardião, PE intacto, mesa; não aprendida segue recusada sem gastar a vez) |
| 7 | Gênero da heroína ("Devoto" na mochila, frases no masculino) | O corpo feminino só chegava ao narrador como uma linha de instrução; três coisas puxavam para o masculino: (a) a classe ("Arquétipo: Devoto") na ficha pública e no bloco do narrador; (b) o roteiro e o comando de abertura escritos para "o protagonista… ele"; (c) as linhas fixas do motor ("ataca você caído", "você segue caído", "deixa de estar escondido", "1 PV, ferido") | `app/genero.py`: `classe_no_genero` ("Devota", "Caçadora"…) na ficha pública (`rotas_comum._public_character`) e em `story.format_sheet`; `ajustar` aplica a concordância só no que é da heroína (adjetivo ligado a "você" por verbo de estado, conjunção ou vírgula, sem outro sujeito no meio; "o herói/o protagonista" → "a heroína/a protagonista") nas linhas do motor (`resolve._no_genero`), na prosa (`turno_etapas.texto_da_cena`, com troca na tela), no roteiro e na abertura entregues ao narrador. "O guarda ferido" fica como está; corpo masculino ou sem corpo passa igual | item 7 (9 frases × 3 corpos; classe e bloco; heroína caída × 3 classificações; prosa; API: ficha "Devota" e roteiro lido no feminino) |

## PR

Título: `Farol: cluster do reteste do Bambu (22/12) coberto por teste — marcos, conversa/luta, Inspiração, 20 natural, caixa, Fagulha, gênero`

Divergências do plano (nomeadas no corpo do PR):
1. Item 2 muda a regra do #227 "a conversa que falha: o chefe ataca primeiro" para "quem vence a iniciativa rolada
   age primeiro (empate, o herói)". `test_chefe_cara_a_cara`, `test_farol_pr4` e `test_modo_unico` fixavam o ramo
   antigo; viraram os dois ramos com asserções de vida, `inimigosAgiram` e linha (nada afrouxado).
2. Item 4: a regra do 20 natural (do Erick) **fica**; o que muda é a tela, que passa a mostrá-la antes e depois.
3. Item 6 é a fatia do A18 (motor sem deck) só para técnica acesa e citada pelo nome, em ficha com Árvore; ficha
   legada segue com "não está preparada no deck".
4. Itens 3 e 4 num commit só (mesmas funções de `chefe`/`acao_testes`).
5. Regressão do item 1 (pista do ponto pela 1ª pendente) achada e corrigida no commit da catraca.

## Notas de passagem

- Catraca: `_check`, `_maybe_bonus_die`, `resumo_mecanico` e `contexto_do_teste` (este do item 1) passaram de 12;
  viraram helpers (`chefe.linha_do_teste`, `chefe.rerrolagem_so_natural`, `dados._resumo_com_modificadores`,
  `npcs._pista_procurada`). Resultado: 54 funções acima de 12 (antes 57), mypy do motor 0.
- Regressão do item 1 achada pela bateria ampla: `_pista_do_ponto` pegava a 1ª pista pendente do ponto, não a do
  método do verbo (`test_contratos_pedagio`: "examino os fundos" dava a troca de turno, não a grade). Corrigido.
- 2ª regressão do item 1 (suíte inteira): o ponto citado mandava no método também com pontos **derivados** das pistas
  (rotinas sem pontos declarados); "Examino o selo … da pedreira" virava "observar" pelo nome do lugar
  (`test_rotina_achado_mecanica`). A precedência do ponto vale só com pontos declarados no roteiro (`pontos.tem_pontos_declarados`).
- `test_carga::test_cem_jogadores_simultaneos` falha por tempo nesta máquina (p95 53 s); a main (e880623) também falha
  aqui (rodado em worktree temporário). Não é do PR.
- `test_modo_unico::test_chefe_toma_a_iniciativa_em_qualquer_mundo` usa herói lento (o chefe vence a iniciativa);
  os dois ramos ficam em `test_chefe_cara_a_cara`.

## Checkpoint

- [ ] PR aberto com este doc
- [x] Item 1 (commit "item 1")
- [x] Item 2 (commit "item 2")
- [x] Item 3 (commit "itens 3 e 4": mesmas funções de chefe/acao_testes)
- [x] Item 4
- [x] Item 5 (commit "item 5")
- [x] Item 6 (commit "item 6")
- [x] Item 7 (commit "item 7")
- [x] Suíte do #421 + suíte nova verdes; ruff; catraca (suíte inteira: 6055 ok; só `test_carga`, que falha na main aqui)
- [x] Mapa do que falta marcado
