# Cartão 279: Farol concluído não revela o chefe nem as opções da caixa

Achado do trio QA (Sol, 26/12; registrado em `noite-25-12-relatorio.md`): com o Farol de Véspera **já concluído**,
a tela revela o chefe e as opções da caixa (o destino final). O #572 (cartão 159) cobriu Ideias, objetivos e banner
**antes** da revelação; o estado concluído ficou de fora. Parente do 131 (#516), sem duplicar.

Branch `conta3/cartao279-farol-concluido`, base `origin/main` b1a51055.

## Plano

1. Reproduzir pela API (roteiro do Bambu até o fim) e registrar o que vaza e por qual caminho.
2. Corrigir na causa: o Farol concluído mostra o estado de concluído, sem chefe nem opções.
3. Conferir que quem ainda não concluiu não perde nada do fluxo normal.
4. Testes nos dois estados; vizinhança; `ruff check` e `scripts/catraca.py`.
5. Provas nas 3 réguas (360×640, 412×892, 1366×768) nos dois estados.

## Checkpoint

- [x] Branch e documento da fase (este arquivo).
- [ ] Reprodução.
- [ ] Correção.
- [ ] Testes.
- [ ] Vizinhança, ruff, catraca.
- [ ] Provas de tela.
