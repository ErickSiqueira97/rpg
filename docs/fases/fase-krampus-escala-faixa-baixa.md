# Fase: Krampus — escala contra herói de nível baixo (reteste do Bambu, 23/12)

Branch `caju/krampus-escala-faixa-baixa` (base: main com o #431). Conta 2. **Sem push** (ordem do Caju): o PR
fica para a mesa abrir com o corpo abaixo.

## O defeito (reteste jogado)

Mesa de 2 heróis nível 1 (Luna PV 9, Rita): Krampus 187 PV, CA 19, +11, **1d10+2**; Correntado **1d8−1**.
Sem resistência, o golpe do Krampus chega a 12 (133% do PV da Luna); o do Correntado a 7 (70–78%). O teto de 60% do
#431 segurou o golpe na hora (5 de 9), mas a ficha da faixa 1 nasce acima dele: a mesa só não mata porque o corte
salva, e a linha "(teto do golpe)" aparece quase todo golpe.

## Causa raiz (validada no código)

1. `mesa_escala._escalar_dano` só mexe em `qtdDados` e `danoMod`; **o dado nunca diminui**. No nível 1 o fator 0,30
   leva o 3d10+7 a 1d10+2: a média cai para 30%, mas o máximo de um d10 sozinho (10 + mod) segue maior que o PV
   inteiro de um herói de nível 1. O Correntado (2d8+4 → 1d8−1) tem o mesmo piso de dado.
2. O teto (`acao_vida.teto_do_golpe`) é aplicado **depois** da resistência e da reação (correto), por alvo — ele é
   a rede de segurança, não o desenho. A tabela da faixa baixa não tinha teto próprio.
3. CA 19 e +11 do Krampus são fixos por decisão do Erick (22/12: "o chefe não encolhe"); o Correntado já escala CA e
   ataque (CA 11, +3 no nível 1). Não mexo no Krampus: a luta se vence quebrando a corrente.

## Desenho da correção

- **Faixa baixa = nível da mesa 1 a 4** (tier 1 do SRD; o mesmo corte de `math.attack_bonus_cap`).
- **PV do mais fraco esperado** (`pv_do_mais_fraco(nivel)`): a classe de menor dado de vida (Desperto, d6) com o
  Vigor mínimo da compra de pontos (8, −1), pelas funções da ficha (`hp_at_level_one` / `hp_per_level`). Nível 1 = 5,
  2 = 8, 3 = 11, 4 = 14.
- **Teto do perfil** = `int(0,6 × esse PV)` (mesma conta do teto em jogo): 3, 4, 6, 8. Depois de escalar o dano,
  na faixa baixa o motor encaixa o golpe (sem crítico, sem resistência, com o mod da quantidade) nesse máximo:
  troca para o maior dado da mesa 3D (d4…d12) que ainda cabe, 1 dado, mod que mantém a média até onde o teto deixa.
  Krampus e os três caminhos do Correntado (frente, invocação, emboscada).
- **Fúria** da couraça: depois do ±, o golpe é encaixado de novo no teto do perfil (`tetoPerfil` no inimigo).
- O teto em jogo (60% do PV do alvo) continua: cobre o crítico e o herói abaixo do esperado.
- Nível 5+ e as mesas sem a flag: **nada muda**.

## Divergências (nomeadas)

- O "mais fraco esperado" é o piso das regras (Desperto, Vigor 8), não a Luna (9): protege qualquer ficha possível.
  Por isso o Krampus no nível 1 bate 1d4−1 (1–3), igual ao Correntado.
- A Fúria total não soma dano na faixa baixa (o teto absorve); ela segue chamando correntados.
- Corte em 4 (não há evidência nas faixas 8/15/20). Do 4 para o 5 o máximo do Krampus salta de 8 para 21 — fica
  como ponto aberto para o Erick (o teto em jogo cobre).
- Golpes de vários inimigos na mesma rodada ainda podem derrubar (a Rita caiu assim): o teto é por golpe.

## Checkpoint (vivo)

- [x] Validação do código + causa raiz + este documento
- [ ] `app/mesa_escala.py`: faixa baixa, PV do mais fraco, encaixe do golpe; Fúria em `mesa_couraca`
- [ ] Testes de regressão da faixa baixa (máximo ≤ 60% sem resistência, Correntado, crítico, Fúria, faixa alta igual)
- [ ] Verificação: suíte focada + vizinhança, ruff, catraca
