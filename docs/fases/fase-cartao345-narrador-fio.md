# Cartão 345 · BLOQUEADOR: o narrador perde o fio de novo (reteste do 329 falhou depois do #746)

Branch `caju/cartao345-narrador-fio`, base main `e3406a2e`. Conta 3. Sem merge.

## O caso (Quati, 30/12, caça solo A–S)

Na Longa Geada de Vau das Candeias (evento Grimdale), a frase livre "ataco golpe direto" virou o atalho do chefe com
spoiler; a matilha sumiu; Gerlo teleportou; os objetivos seguiram "em falta" depois do sucesso. O cartão pede as três
pernas juntas: conversão da ação livre, persistência de NPC/grupo e baixa de objetivo.

## O que o 329 (#746) já corrigiu e não se repete aqui

O histórico do narrador guardava só o começo de cada cena; agora guarda o fim. Isso é o fio entre turnos do texto.
O 345 não é texto perdido: é o motor convertendo a ação para o lugar errado (ver causa raiz).

## Checkpoint (fonte da verdade)

- [x] 0. Leitura da evidência (329, 290, 326, 321) e do conteúdo da Geada
- [ ] 1. Reprodução determinística pela API na main e3406a2e
- [ ] 2. Causa raiz nomeada com a reprodução
- [ ] 3. Correção no motor
- [ ] 4. Testes: caso exato + variações + vizinhança
- [ ] 5. Gates: ruff, catraca
- [ ] 6. Push, PR draft, CI
- [ ] 7. Resultado em `conta3-345-resultado.md`

## Hipótese inicial (a provar)

`_combat_target` (`app/engine/acao_vida.py`): fora de luta, com um inimigo registrado só (a besta da missão, o
chefe) e um ataque com qualquer complemento ("ataco golpe direto" casa `has_target`), o motor chama `_start_fight`
contra o chefe, de qualquer ponto do mapa. A matilha não é inimigo do estado (é marco `teste_do_motor`), então o
golpe na matilha vira golpe no chefe.
