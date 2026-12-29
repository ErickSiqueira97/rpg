# Fase 210 — Treino: o Treinar à vista ao abrir

Cartão 210 (achado da frente 172). Branch `conta2/210-treino-dobra`, base `ssh/main` `7d8f292f`.

## Problema

Com o cartão do Treino aberto, o botão Treinar ficava abaixo da dobra. Dois motivos somados:

1. O cartão abria no lugar, sem rolar. O Treino é o terceiro cartão de Duelos.
2. Dentro dele, as "Opções da Arena" (Nível, Dificuldade e Oponente em chips, ~330 px no celular) vinham **antes**
   do Treinar, e o Treino nem usa essas escolhas.

## Correção

- `static/index.html`: Treinar/Arena e a nota da retomada sobem para logo depois do herói; as Opções da Arena
  vêm depois (a ordem do DOM é a ordem da tela, para teclado e leitor de tela).
- `static/duelos.js`: o cartão de modo que abre rola até o topo (`scrollIntoView`, dois quadros depois do
  `definir`, porque no computador o cartão aberto muda de linha na grade; sem animação com movimento reduzido).
- `static/ux.css`: a margem do grupo da Arena passa a ser em cima e embaixo.
- `tests/test_duelos_treino.py`: o recorte do grupo da Arena termina no `<details>` da regra (o fim antigo, o
  `.treino-acoes`, agora vem antes); trava nova da ordem e da rolagem.

## Medidas (pé do Treinar, sem rolar à mão; `c2-210-tmp/medir.mjs`)

| Tela | Antes | Depois |
| --- | --- | --- |
| 360×640 | 1012 (abaixo) | 205 |
| 412×892 | 1047 (abaixo) | 215 |
| 1366×768 | 1087 (abaixo) | 579 |

## Passos

- [x] Medir antes nas 3 réguas.
- [x] Correção (HTML, JS, CSS) e testes.
- [x] Gates: ruff ok · catraca ok · pytest 388 (todos os que citam treino/duelos) · node 9/9 · trava anti-IA igual (ux.css 0 → 0).
- [x] Medir depois nas 3 réguas.
- [x] `checar-treino.mjs`: ramo 55/55 ("Tudo certo"); main `7d8f292f` na mesma máquina 54/55. Duas rodadas
  anteriores do ramo pararam por timeout na espera das cartas (linha 68); no mesmo período outra sessão derrubava
  os servidores `app.main` da máquina. Com servidores estáveis, o ramo passou inteiro.

## Fora do escopo

- A faixa de 7rem da pintura do cartão aberto no computador (`1bf6df3e`, cartão 172) não está na main. Aqui o
  Treinar já fica à vista sem ela; ela é da frente 172.
