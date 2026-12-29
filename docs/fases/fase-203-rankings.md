# Cartão 203: Rankings (Varredura Visual)

Achados de `varredura-visual-resultado.md` (prints `auditoria-141-sprint/prints/recheck-d_rankings_*`) que esta frente cobre:

1. "27/2" e "faltam −25" (números impossíveis).
2. "derrota não tira Fragmento" aparecendo 2× na mesma tela.
3. "Minha posição": caixa dentro de caixa.

## Diagnóstico

1. **Não é defeito do jogo.** Quem gravou o estado impossível foi a semente da auditoria
   (`auditoria-141-sprint/trabalho/semear_liga.py`), que fez `INSERT` direto em `liga_jogadores` com
   `liga=0, divisao=0, fragmentos=27` e pulou o motor. O motor (`app/engine/liga.py`, `_subir`) zera a barra
   e sobe de divisão assim que `fragmentos >= por_divisao`, então nenhuma partida chega a 27/2. Com uma
   semente que respeita o motor (Recruta II, 1/2), a tela mostra "1/2" e "falta 1". Sem mudança de código:
   esconder um estado corrompido na tela só mascararia o dado ruim.
2. A frase aparecia no cartão da liga no carrossel ("Derrota não tira Fragmento") e de novo no pé de
   "Minha posição" (`rk-minha-nota`). Fica só a do carrossel, que é a regra da liga.
3. `.rk-minha` tinha borda e fundo próprios, dentro do painel, e o mini-duelo dentro dela também tinha
   borda. `.rk-minha` passa a ser plana: o duelo (botão, elemento folha) é o único com borda.

## Fora desta frente (registrado)

- "Jogar ranqueada" em rosa no tema escuro (`.rk-jogar` com `var(--carmim)` = `#e07a7f`): decisão do
  token de tema, outra frente.
- Fileira de escudos, elmo do cartão Recruta, × da folha e aviso de conexão (itens 4 a 7 da varredura):
  não estavam neste cartão.

## Checkpoint

- [x] Diagnóstico com semente válida (servidor local, base × correção)
- [x] `static/rankings.js`: tirar a nota repetida; `static/rankings.css`: `.rk-minha` plana
- [x] Provas: 360×640, 412×892, 1366×768 (`sasa-varredura2/prints/203-{base,novo}_*`)
- [x] Gates: ruff ok, catraca ok, trava anti-IA rankings.css 0→0, 43 testes Python focados e 10 testes JS de rankings verdes
