# Fase: cartão 295 — mesa de dados sem vazio + voz sem travar os botões

Branch `caju/mesa-dados-voz-295`, base `main` em `d3ff9418` (#630). Brief:
`~/workspace/orquestracao-claude/brief-conta2-295-dados-voz.md` (ordem do Erick via Caju).

## Defeitos (Erick jogando, 27/12, Horto Borrado)

1. A rolagem abre o palco escuro de tela cheia com o dado pequeno no meio de um vazio enorme. Régua: tela inteira,
   limpa, sem botões, com o DADO ATUAL DO JOGO AMPLIADO.
2. A leitura em voz alta trava todos os botões até o "Parar". A voz não pode bloquear a interação.

## Passos

- [x] 1. PR em draft com este documento.
- [ ] 2. Reproduzir e achar a causa dos dois.
- [ ] 3. Corrigir.
- [ ] 4. Provar em 360×640, 412×892 e 1366×768.
- [ ] 5. Gates: testes focados + vizinhança, `ruff check`, `python scripts/catraca.py`, peso da 1ª tela ≤ 245.760 B.
- [ ] 6. CI (um ciclo).

## Diário
