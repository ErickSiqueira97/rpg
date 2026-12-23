# Fase: Krampus — escala pelo nível da mesa (decisão do Erick, 22/12 16:31)

Branch `caju/krampus-escala-nivel`, **empilhada** na `caju/krampus-elos` (orientação da mesa, 22/12 17:52). Sem push
e sem PR daqui: a mesa publica na ordem (elos primeiro, escala atrás). **Não mergear** — a mesa publica e playtesta.
Sessão do Krampus: 22/12, 20:00.

Motivação: reteste do Bambu com 6 heróis nível 1 — o Krampus (528 PV, CA 21 na mesa de 6) acertou 35 de dano num
herói de PV 10. A escala de `app/mesa_escala.py` só conta JOGADORES; faltava o eixo NÍVEL.

## Validação contra o código atual (antes de codar)

- `GrupoRodada._montar_ato` (`app/grupo_rodada.py`) já calcula o nível médio da mesa (usado nos Ecos) e chama
  `mesa_escala.aplicar(mundo, n, …)` (eixo quantidade). O chefe ganha PV ×tabela, CA +0..2 e `danoMod` +0..4.
- Krampus: 110 PV / CA 19 / +11 / 3d10+7 (frio e necrótico resistidos). Correntado: 24 PV / CA 16 / +8 / 2d8+4.
  Os Correntados entram por 3 caminhos: os da frente (montagem), a invocação do chefe (`grupo_narracao._invocar`)
  e a emboscada da Caçada (`mesa_couraca._emboscada`). Os três precisam da escala por nível.
- A Fúria da couraça soma ±2 fixo no `danoMod` do Krampus quando a couraça cai.
- Dano em herói vindo de inimigo passa por 2 pontos: `acao_inimigos._enemy_turn` (ataque e oportunidade) e
  `acao_especial._resolver` (ação especial). Os dois chamam `acao_vida._apply_damage`, que também recebe dano que
  não é golpe (técnica, teste com custo, perigo). O teto entra num helper único chamado nesses 2 pontos, ligado por
  uma chave do mundo que só a mesa com a flag liga.

## Desenho implementado

1. **O Krampus não encolhe:** PV e CA dele seguem só a escala por quantidade (a de hoje). Ataque também intacto.
2. **Flag da missão** em `AtoGrupo`: `nivel_referencia` (0 = desligado; Krampus = 15) e `teto_golpe` (fração; Krampus
   = `mesa_escala.TETO_GOLPE`). Mesa sem a flag: nada muda (zero regressão por construção).
3. **Nível da mesa** = `round((média + máximo) / 2)` dos níveis sentados, de 1 a 20. Mesa homogênea = o nível dela;
   mesa mista puxa para cima o bastante para o nível alto não passear, e o teto segura os pequenos.
4. **Fator de dano** `fator_de_dano(nivel, ref=15) = clamp((nivel + 5) / (ref + 5), 0.3, 1.25)`: nível 1 = 0,30;
   8 = 0,65; 15 = 1,00; 20 = 1,25 (sobe com moderação). Aplicado à **média do golpe** já com a escala por
   quantidade: o motor reescreve `qtdDados` (proporcional, 1 a 4) e `danoMod` para bater a média alvo. O golpe
   continua rolando dados de verdade e a mesa mostra a conta honesta (dados + mod).
   - Krampus, mesa de 6 (3d10 + 7 + 3 da quantidade = média 26,5) → nível 1: 1d10+2 (7,5); nível 8: 2d10+6 (17);
     15: 3d10+10 (o de hoje); 20: 4d10+11 (33).
5. **Correntados** (os 3 caminhos) recalibram dano pelo mesmo fator, **PV** pelo fator de PV
   (`clamp((nivel + 5) / (ref + 5), 0.3, 1.25)`, o mesmo) e **CA/ataque** por `(nivel − ref) // 3` limitado a
   −5..+2 (nível 1: CA 11, +3; nível 8: CA 13, +5; 15: CA 16, +8; 20: CA 17, +9). O eixo nível vem **depois** da
   quantidade (o Correntado da frente com 2 heróis: 31 PV no 15, 9 no 1); o invocado segue sem escala por quantidade,
   como sempre, e ganha só o eixo nível.
6. **Fúria** da couraça: o ±2 escala pelo mesmo fator (nível 1: ±1).
7. **Teto anti-one-shot** `TETO_GOLPE = 0.6`: nenhum golpe de inimigo (ataque, crítico, oportunidade, ação especial)
   tira mais que 60% do PV máximo do alvo (mínimo 1). Vale para todo inimigo da mesa com a flag, inclusive invocados.
   A linha do golpe mostra "(teto do golpe)" quando corta. Dois golpes ainda podem derrubar: o teto impede o
   one-shot, não a derrota.

## Divergências (nomeadas)

- **Ataque dos Correntados escala junto com a CA** (o pedido cita dano, PV e CA). Correntado +8 contra CA 12 de nível 1
  acerta quase sempre; recalibrar o capanga inteiro é o bom senso de D&D. O ataque do **Krampus** fica intacto.
- **Nível da mesa = média com o máximo** (o pedido diz "médio/máximo"): a fórmula exata acima é escolha minha.
- **Fúria escala** (não estava no pedido): ±2 fixo é proporcionalmente enorme num golpe de 7.

## Provas exigidas

- [ ] Mesas nível 1/8/15/20: dano do Krampus e dos Correntados escalado; no 15, números atuais
- [ ] PV/CA do Krampus intactos em todos os níveis (só a escala por quantidade)
- [ ] PV/CA/ataque dos Correntados nos 3 caminhos (frente, invocação, emboscada)
- [ ] Teto: nenhum golpe passa de 60% do PV máximo (ataque, crítico e ação especial); sem a flag, sem teto
- [ ] Escala por quantidade sem regressão (mesa sem flag idêntica; testes existentes verdes)
- [ ] ruff + catraca + suíte focada (krampus, couraça, grupo, escala)

## Checkpoint (vivo)

- [x] Validação do código + doc da fase (este arquivo) — 1º commit
- [x] `app/mesa_escala.py`: eixo nível (fator, nivelar chefe/comum, teto)
- [x] Flag no `AtoGrupo` + Krampus + montagem/invocação/emboscada + Fúria
- [x] Teto em `_enemy_turn` e `acao_especial`
- [x] Testes `tests/test_krampus_escala_nivel.py` (20) — commit do motor
- [ ] Verificação ampla (suíte, ruff, catraca)

## Corpo do PR (para a mesa publicar, empilhado atrás dos Elos)

**Título:** Krampus: o perigo anda com o nível da mesa e nenhum golpe tira mais que 60% do PV

Reteste do Bambu (6 heróis nível 1): o Krampus acertou 35 num herói de PV 10. A escala da mesa só contava jogadores.

- **O Krampus não encolhe:** PV, CA e ataque seguem só a escala por quantidade (mesa de 6: 528 PV, CA 21, +11).
- **O dano anda com o nível da mesa** (`round((média + máximo)/2)`), com o 15 como referência: fator
  `(nível+5)/20` entre 0,30 e 1,25. Krampus na mesa de 6: nível 1 = 1d10+2, nível 8 = 2d10+6, nível 15 = 3d10+10
  (o de hoje), nível 20 = 4d10+11. Os dados continuam de verdade e a conta na mesa continua honesta.
- **Correntados** (os da frente, os invocados e os da emboscada) recalibram dano, PV, CA e ataque.
- **Teto anti-one-shot:** `mesa_escala.TETO_GOLPE = 0.6` por golpe de inimigo (ataque, crítico, oportunidade, ação
  especial), na linha aparece "(teto do golpe)". A flag é da missão (`AtoGrupo.nivel_referencia` / `teto_golpe`);
  as outras mesas não mudam.

**Divergências nomeadas:** (1) o ataque dos Correntados escala junto com a CA (o pedido citava dano, PV e CA); o do
Krampus fica intacto. (2) A fórmula do nível da mesa (média com o máximo) é escolha minha em cima de "médio/máximo".
(3) A Fúria da couraça (±2) escala pelo mesmo fator (nível 1: ±1).

**Provas:** `tests/test_krampus_escala_nivel.py` (20): mesas de nível 1/8/15/20, PV/CA do Krampus intactos, no 15 o
ato é idêntico ao da flag desligada (mesas de 2, 3 e 8 com escolta), Correntados nos 3 caminhos, teto em crítico
máximo e na ação especial, sem flag não tem teto, e 300 rodadas do reteste do Bambu sem one-shot (pior golpe = 6 de 10).
ruff e catraca verdes (a catraca pegou `_montar_ato` subindo de 13 para 14; tirei o ramo, sem mexer na catraca).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
