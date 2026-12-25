# Fase: Bambu A3 — PE dos botões genéricos de técnica (cartão 114)

Branch `caju/bambu-pe-botoes-genericos` (conta 2), base `8ec38442`. Sem push e sem PR: a mesa publica.
Plano: `plano-correcao-bambu.md`, Frente A, item A3. Entrega detalhada: `RESUMO.md` na raiz.

## Checkpoint

- [x] Causa raiz achada: `app/engine/acao_fontes.py`, `_sanity_intent` — o pedido de técnica sem nome
      ("Uso uma técnica contra o Rato.", texto do botão) nunca era promovido a técnica; com o árbitro
      dizendo ataque, o ataque era desfeito (sem verbo de ataque) e a vez passava sem PE nem efeito.
- [x] Testes que reproduzem: `tests/test_bambu_a3_tecnica_generica.py` (9 falham sem a correção, 26/26 com ela).
- [x] Correção: `PEDIDO_DE_TECNICA` (verbo de uso + técnica/magia/feitiço) entra junto da técnica citada pelo nome.
- [x] Vizinhança: 98 arquivos de teste, 2046 passaram; `ruff check .` limpo; `python scripts/catraca.py` saída 0.
- [ ] Reteste jogado do Bambu (mesa): botão "Técnica de <Via>" / "Usar técnica" numa luta de missão.

Só motor: nenhum texto de jogador, CSS ou tela mudou (Padrão Anti-IA sem superfície tocada).
