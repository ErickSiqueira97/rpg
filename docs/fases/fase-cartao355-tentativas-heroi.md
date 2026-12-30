# Cartão 355 (BLOQUEADOR): mesa em grupo reusa o teste de outro herói sem rolar dado

Reteste em grupo do cartão 323 (veredito do duo, 30/12): MISTO. A 1ª rolagem mostra o dado antes do resultado (#742
funciona), mas a ação seguinte saiu com o resultado velho de um teste de Percepção, sem dado novo. Dona: Sasa. Branch
`caju/cartao355-tentativas-heroi` (PR aberto pela mesa).

## Reprodução (motor + `_visao`/`_devolver`, d20 forçado)

Mesa com os heróis A e B, rodada 1. A: "Examino a porta do farol" (Percepção, CD 15) → d20 4, total 5, falha.
B, mesma rodada, mesma ação: **"↺ porta do farol (Percepção): mesma abordagem, mesma situação. Vale o resultado
anterior (5 vs CD 15)"**, sem dado (`repetida`, sem `mesa`). A, rodada 2, "Examino a porta do farol de novo":
**"A situação não mudou: a falha anterior permanece, sem nova rolagem."**

## Causa (confirmada no código)

1. `app/engine/acao_testes.py` `_challenge_lookup`: a chave das tentativas é `f"{alvo}|{grupo de perícia}"`, sem herói
   e sem rodada. Na mesa, `desafios` fica no mundo comum (`app/grupo_comum.py`: não está em `VITAIS`, então
   `_devolver` o grava no comum). A falha de A casa a ação de B (e a de A na rodada seguinte), e `_check` devolve
   `_challenge_repeat` (o total velho, sem dado) quando não há abordagem nova.
2. Mesmo padrão em `acao_repetida` (`app/engine/acao_fontes.py`): `ultimaAcao`, `ultimaSemTeste`, `ultimaLinhas` e
   `ultimaResolucao` ficam no mundo comum, sem herói e sem rodada. O texto de A, com a falha de B, vira "nada mudou".
3. Mesmo padrão em `influenciarBloqueado` (`_check`): a espera de 24 h depois de uma falha social é chaveada só pelo
   alvo, no mundo comum: a falha de A bloqueava B.

## Correção

- Na mesa (`heroiChave` na visão), a chave das tentativas ganha o escopo `herói@rodada`. Solo segue igual.
- A memória de repetição (`ultimaAcao`, `ultimaSemTeste`, `ultimaLinhas`, `ultimaResolucao`) vira de cada herói, e
  `acao_repetida` só vale na mesma rodada.
- `influenciarBloqueado` na mesa: chave por herói (a espera de 24 h continua, mas é de quem falhou).
- Fica igual (conferido): a repetição dentro da mesma rodada/ação do mesmo herói segue reaproveitando; a Inspiração e o
  dado de bônus usam a chave guardada na rolagem (`desafio`) e continuam achando a tentativa.

## Checkpoint

- [x] Branch e este documento antes do código.
- [ ] Testes que provam o defeito (a, b, c) + 323 sem regredir.
- [ ] Correção das tentativas (desafios).
- [ ] Correção da repetição (`acao_repetida`) e da espera social.
- [ ] Varredura de outras chaves fracas no caminho de grupo.
- [ ] Gates: ruff, catraca, testes focados.
- [ ] Push + relatório.
