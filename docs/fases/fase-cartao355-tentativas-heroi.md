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
- [x] Testes que provam o defeito (a, b, c) + 323 sem regredir: `tests/test_cartao355_tentativas_heroi.py` (vermelhos
  antes da correção: 4 de 10).
- [x] Correção das tentativas (desafios): `testes.escopo_da_tentativa` + `_challenge_lookup`/`_challenge_record`.
- [x] Correção da repetição (`acao_repetida` + `SO_DO_HEROI` + `resolve._marcar_escopo`) e da espera social.
- [x] Varredura de outras chaves fracas no caminho de grupo (abaixo).

## Varredura (item 3 do cartão)

- Corrigidos juntos: `desafios`, memória de repetição (`ultimaAcao` e vizinhas), `influenciarBloqueado`.
- Conferidos, sem reuso de resultado: `ultimaRolagem`, `ofertaInspiracao`, `salvaguardaFalhou`, `dadosBonus` (já em
  `VITAIS`); a Inspiração e o dado de bônus acham a tentativa pela chave gravada na rolagem; `tentativasFurtivas` é do
  NPC (ele nota a insistência de qualquer um, de propósito); a Torre e a luta não usam `desafios` nem `acao_repetida`.
- Fica como está, registrado: `falhasNoPonto` (cartões 294/312) conta as falhas do ponto no mundo comum. Não reusa
  dado (cada herói rola o seu); na mesa, as falhas de heróis diferentes somam para o avanço com custo, e só a primeira
  falha arriscada do ponto cobra PV (a de B sai sem PV se A já pagou). Se a mesa quiser isso por herói, é outro cartão.
- Consequência na mesa: como a tentativa é da rodada, o "passa com custo depois de 2 falhas no mesmo obstáculo" do
  desafio deixa de valer em grupo; o avanço com custo do ponto (3 falhas, `falha_repetida`) segue cobrindo o grupo.
- [x] Gates: ruff limpo, catraca exit 0 (3 itens melhoraram, sem `--gravar` para não disputar `docs/catraca.json`),
  testes focados + vizinhança (grupo, mesa, desafios, intenção, ação, Inspiração): 289 + 308 passaram. Sem JS tocado.
- [x] Push da branch + relatório (`sasa-355-resultado.md`, fora do repo). PR fica com a mesa.

## Correção de CI do PR #781

- [x] Causa: no merge com a main (base `663957c9`), `scripts/catraca.py` acusou `acao_testes.py::_check` 26 > 25 — a
  main baixou o teto para 25 e o PR somou o `if heroiChave`. Portão do CI só repetia o vermelho do lint.
- [x] Correção: a chave de influência (com `heroiChave`) virou `_chave_influencia`; mesma semântica. Catraca exit 0
  na branch e no merge; ruff limpo; vizinhança pytest 1221 passaram; JS 576/576. Divergências do PR intactas.
