# Fase 150 — o motor lê a ação do jogador errado

**Cartão:** 150 do Painel ("Motor lê a ação do jogador errado"), achados do Bambu jogando em 24/12.
**Branch:** `caju/150-motor-alvo` (base `5eeb8d16`). **Cadeira:** Sasa (perfil padrão).
**Fecha só com:** merge + reteste jogado do Bambu nos três casos.

## Régua (decisões fechadas, não reabrir)

- Cura vai para o aliado citado na ação.
- Ação sem alvo nomeado: o jogo pergunta o alvo antes de executar.
- Ação ambígua ("ataco e fujo"): o jogo pergunta antes de executar.
- O motor nunca cobra recurso (PE, item, turno) por uma interpretação que o jogador não confirmou.

## Causas-raiz achadas

1. **Cura no alvo errado** — `app/engine/acao_tecnicas.py::_tecnica_cura`: técnica de modo `cura`
   (Ponto Firme, Bênção Restauradora, Milagre da Soleira, Coração Incansável, Banquete Restaurador)
   sempre cura `world["vida"]`, que na mesa é a visão de quem lançou. "Uso Ponto Firme na Lia" curava
   quem lançou. Só as técnicas de `auxilio` (Palavra que Ergue) iam para o aliado citado.
2. **Técnica virando poção** — `app/engine/pocao_texto.py::item_citado`: "uso" conta como verbo de
   beber e a palavra do nome da poção casa por prefixo (`\bcura\w*`). O texto do botão
   "Uso Mãos que Curam." bebia a Poção de Cura; "uso <técnica> na Lia para curar" também.
3. **Ataque lido como fuga** — `app/engine/combate_vivo.py::quer_fugir`: "fujo" no texto (ou só a
   intenção `fugir` do árbitro) basta para rolar a fuga, mesmo com "ataco" na mesma frase; a fuga
   corre antes do ataque em `_acoes_livres`.

## Checkpoint

- [x] Leitura: brief, regras da casa, Padrão Anti-IA, motor (resolve, intenção, técnicas, poção, fuga, mesa).
- [x] Causas-raiz localizadas (acima).
- [ ] Testes vermelhos dos três casos (`tests/test_cartao150_motor_alvo.py`).
- [ ] Correção caso 1 (cura no aliado citado; sem alvo na mesa, pergunta sem cobrar).
- [ ] Correção caso 2 (técnica nunca vira poção).
- [ ] Correção caso 3 ("ataco e fujo" pergunta antes, sem rolar nem cobrar).
- [ ] Vizinhança do motor, ruff, catraca.
- [ ] Relatório `150-motor-resultado.md`.
