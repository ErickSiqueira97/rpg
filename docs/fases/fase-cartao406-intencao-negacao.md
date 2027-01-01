# Cartão 406: a leitura de intenção respeita a negação do jogador

Checkpoint vivo (Conta 2). Branch `caju/cartao406-intencao-negacao`, base `ea882b24`.

## O problema (QA)

- "sem atacar ninguém" virava ataque: o verbo "atacar" dentro da negação disparava o golpe.
- "examino a bica sem fechar" executou o fechar e secou a horta (escolha do Horto Borrado).
- "proteger Gerlo" virou atacar o Gerlo.

## A causa, no mecanismo

- Toda leitura de "o texto ataca?" é um `re.search(ATTACK_WORDS | VIOLENCIA, texto)` cru (cerca de 20 lugares do
  motor). Só duas olhavam a negação, e de jeitos diferentes: `ataque_declarado` (qualquer "não/nem" no texto) e
  `_force_risky` (o mesmo, mais "esquivo/desvio"). "Sem", "nunca" e "jamais" não contavam em lugar nenhum.
- `escolhas.reconhecer` casa a palavra-gatilho da opção em qualquer ponto do texto, negada ou não.
- "Proteger/defender X" não é de nenhuma família de ação: com o árbitro dizendo ataque, sobrava o teste do
  atributo do golpe (ou, com "espada" no texto, o `_force_risky` forçava o ataque).

## A correção

1. `acao_comum.afirma(padrao, texto)`: o primeiro trecho casado que não vem logo depois de um negador
   (sem/não/nem/nunca/jamais, com até 3 auxiliares ou clíticos no meio: "não vou atacar", "sem o atacar").
   "Não conto" como palavra-gatilho segue valendo (a negação faz parte do gatilho).
2. Todas as leituras de golpe do motor passam por `afirma`, e o reconhecimento da escolha consequente também.
3. `intencao.PROTEGER`: proteger, defender, cobrir ou resguardar alguém sem golpe afirmado é `defender`
   (postura defensiva na luta), nunca ataque.
4. Régua do cartão 409: o portão do importador confere que o texto do chip de cada opção escolhe a própria opção
   pela leitura do motor (chip que nega a outra saída, ou que não é reconhecido, é recusado).

## Passos

- [x] Doc da fase (este arquivo).
- [x] `afirma` + testes de frase exata (os 3 casos do QA + formas positivas): `tests/test_cartao406_intencao_negacao.py`.
- [x] Leituras de golpe do motor pela `afirma` (20 lugares em acao_fontes, acao_testes, acao_vida, fuga, intencao,
      oferta_inspiracao, resolve e story). O `NEGA_GOLPE` ("não/nem" em qualquer ponto do texto) saiu: a negação
      agora vale por verbo, e "não fujo, ataco o lobo" é ataque.
- [x] Escolha consequente pela `afirma` (`escolhas.reconhecer` e as marcas de desfecho das sagas, `sagas._marca_vale`).
- [x] Proteger/defender = defender (`intencao.PROTEGER`, `protege`, `_defender`; o `alvo` do árbitro sai).
- [x] Checagem do portão do importador (`portao.chips_escolhem_a_propria_opcao`, no P1). O catálogo inteiro passa
      (4 missões importadas + 72 escolhas escritas à mão).
- [ ] Gates: focados (50 verdes) + vizinhança, ruff (verde), catraca.

## Divergências e o que fica aberto

- A frase exata do QA, "examino a bica sem fechar", não casava nenhuma palavra-gatilho da escolha do Horto nem
  antes desta correção ("fechar a bica" precisa do objeto). A forma que casava e fechava a bica é "sem fechar a
  bica", e essa está coberta. Se o QA jogou a frase curta e a horta secou mesmo assim, o fechar veio por outro
  caminho (o narrador contando o fechar, por exemplo), e o relato jogado precisa dizer qual.
- O relato do QA do "proteger Gerlo" não estava nos arquivos da orquestração. Foram cobertos os caminhos em que isso
  vira ataque no motor: árbitro dizendo ataque com o alvo Gerlo, e o `_force_risky` (caminho da mesa, intenção
  "nenhum") forçando o ataque por "espada" no texto.
