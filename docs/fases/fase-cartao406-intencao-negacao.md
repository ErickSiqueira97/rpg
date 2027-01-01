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

- [ ] Doc da fase (este arquivo).
- [ ] `afirma` + testes de frase exata (os 3 casos do QA + formas positivas).
- [ ] Leituras de golpe do motor pela `afirma`.
- [ ] Escolha consequente pela `afirma`.
- [ ] Proteger/defender = defender.
- [ ] Checagem do portão do importador.
- [ ] Gates: focados + vizinhança, ruff, catraca.
