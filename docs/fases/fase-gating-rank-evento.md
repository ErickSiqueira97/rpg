# Fase: régua de rank e nível igual para missão e evento (cartão 324, D8)

Origem: playtest geral do Quati (fatia A–S, 29/12), defeito D8. Herói nível 2 abre o evento rank A
"Os Sinos da Noite Longa" (nível 15) sem aviso; missões normais A e B travadas; três sagas rank C
abrem no nível 1 sem nada dizendo o nível.

## Causa raiz (provada no código da main 52c2222a)

1. `guilda.acesso(..., evento_no_ar=True)` devolve "liberada" direto. A abertura é decisão do Erick
   (22/12/2026: a mesa do evento é da comunidade inteira) e o perigo da mesa do evento já escala pelo
   nível (`mesa_escala`, `AtoGrupo.nivel_referencia=15`, teto anti-golpe-único). O que falta é o
   jogador **saber**: nenhum caminho de missão, campanha ou evento avisa do nível.
2. A única régua de aviso de nível que existe (`sagas.aviso_de_nivel`, Fase 1d) só é aplicada aos
   atos de saga. Missão avulsa, contrato, rotina e campanha em grupo (com ou sem evento) nunca
   avisam, mesmo quando o herói entra muito abaixo do nível sugerido.
3. As "três C nível 1" são as sagas rank C (Cicatriz, Colmeia, Cidade sem Retrato): o rank da saga
   é o da saga inteira (níveis 1 a 5), a entrada é E/livre e o Ato 1 é do nível 1. Coerente com a
   régua (o herói de nível 1 joga conteúdo de nível 1); o aviso de nível já liga nos atos acima dele.

## Plano

- Levar `aviso_de_nivel` para `app/guilda.py` (a fonte da régua de acesso) e fazer `acesso` devolver
  `avisoNivel` quando a entrada é liberada e o conteúdo está acima do nível do herói. Mesma régua para
  todos os caminhos: missão, contrato, rotina, ato de saga, campanha e campanha de evento.
- Campanha com escala por nível (`nivel_referencia`) diz isso no aviso, sem spoiler.
- Tela: o aviso entra nos `fatos` do cartão de missão e de campanha, como já entra no da saga
  (nenhum componente novo).
- Sem régua nova; a trava de rank do evento continua aberta (decisão do Erick de 22/12) — nomeado
  no corpo do PR.

## Checkpoint

- [x] Investigação e causa raiz.
- [x] Régua única em `guilda` + testes (`tests/test_cartao324_regua_nivel.py`: 8 verdes; 7 vermelhos na main).
- [x] Cartões de missão e campanha (servidor e JS); ruff, catraca (igual à main), 278+34 da vizinhança e 552 JS verdes.
- [x] Prints nas 3 réguas (`~/workspace/orquestracao-claude/324-provas/`, antes = main 52c2222a, depois = branch;
  detalhe dos Sinos com o herói nível 2 rank E e o evento no ar).
- [x] Gates: ruff limpo, catraca igual à main, 8 testes novos + 312 da vizinhança, 552 JS e `checar-aventuras`
  (351 OK, 0 FALHA, sem evento ligado, como no CI).
- [ ] PR draft, CI, resultado.
