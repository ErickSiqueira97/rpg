# Fase — Bambu: teto de 60% do Correntado

Plano de Correção do Bambu, item E3 reaberto (reteste de 24/12 13:07–13:35): "no evento do Krampus, o Correntado
bateu 10 e 17, acima do teto de 60% do PV por golpe" (régua do #431 + faixa baixa do #472).

Branch `caju/bambu-correntado-teto` (conta 3). Sem push, PR nem merge: a mesa revisa e publica.

## Checkpoint (fonte da verdade)

- [x] 1. Mapa do teto: onde a escala e o teto entram no golpe e por quais caminhos o Correntado chega à luta.
- [x] 2. Reprodução no motor: simulação ponta a ponta (serviço + banco) do golpe do Correntado contra o teto.
- [x] 3. Causa raiz isolada (ver abaixo).
- [x] 4. Teste vermelho da causa, correção, teste verde (`afd42d07` motor, `c30498a1` texto de jogador).
- [x] 5. Guarda ponta a ponta do teto (Correntado da frente, emboscada, invocado e Krampus) na suíte (`90e32f2a`).
- [x] 6. Verificação local: 234 testes Python da vizinhança + 79 testes JS da mesa verdes, `ruff` e `catraca` limpos.
- [x] 7. RESUMO.md na raiz do worktree.

## O que o mapa mostrou

- A escala por nível entra em três portas, todas cobertas: frente (`grupo_rodada._montar_ato` →
  `mesa_escala.aplicar_nivel`), invocado (`grupo_narracao._invocar` → `nivelar_novo`) e emboscada da Caçada
  (`mesa_couraca._emboscada` → `nivelar_novo`).
- O teto em jogo (`acao_vida.teto_do_golpe`) corta os dois caminhos de golpe de inimigo: o ataque comum
  (`acao_inimigos._enemy_turn`, linha 224) e a ação especial (`acao_especial._resolver`). O Correntado e o Krampus
  usam o mesmo caminho do ataque comum: não há diferença de cobertura entre eles no motor.
- Simulação pelo serviço (mesas 1+1, 3+4, 1+9, 2+2+2, 5+5, 1+1+20; 12 rodadas cada; Correntados ativos na frente
  dos heróis): **0 golpes acima de 60% do PV máximo** do alvo. Na mesa 5+5 o Correntado nasce 1d8+2 e o teto corta
  na hora (`9 → 5 (teto do golpe)`).

## Causa raiz

O motor corta, mas **a mesa de dados mostra o golpe cru e põe o corte na conta da resistência**:

- `app/engine/acao_inimigos.py:226` anota para a mesa `dano={"bruto": raw, "final": damage}` sem dizer que o teto
  cortou;
- `app/engine/dados.py:152` escreve a conta como `2d8+2 = 17 → 10 (resistência/vulnerabilidade)`;
- `static/mesa/mesa-jogo.js:294` escreve `10 de dano (17 antes da resistência)`.

O herói não tem resistência a frio: o leitor vê o total do dado (10, 17) como o golpe e não acha o teto em lugar
nenhum. Exemplo exato do relato: herói mais fraco do nível 5 (PV 17, teto 10), crítico do Correntado da mesa de
nível 5 (2d8+2) rolando 17 → o motor aplica 10 e a mesa de dados mostra "17" e "10".

Limite da prova: o registro bruto do reteste (mundo da mesa, prints) não está no disco desta conta; a causa é a
única explicação que o código atual sustenta com os números do relato. Se o reteste mostrar o PV caindo 17 de uma
vez, a frente reabre com o `world_json` da mesa.

## Correção

- Motor (`app/engine/acao_inimigos._conta_do_golpe`): quando o teto corta, a nota da mesa leva `teto` e
  `antesDoTeto`; `app/engine/dados.py` repassa os dois no `danoConta`. O dano aplicado não mudou.
- Texto de jogador (commit separado): conta `2d8+2 = 18 → 10 (teto do golpe)` (e "resistência e teto do golpe"
  quando os dois cortam); tela 3D `10 de dano (18 antes do teto do golpe)`. Sem teto, o texto segue igual.

## Pendente para a mesa

- Prints A/B da mesa de dados nas 3 telas (texto trocado dentro de uma linha que já existe; não tirados aqui).
- Vale não está instalado nesta máquina: não rodado sobre os textos novos.
