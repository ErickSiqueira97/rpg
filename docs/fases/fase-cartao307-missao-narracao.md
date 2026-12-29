# Cartão 307: tela da Missão, a narração ganha a tela

Cadeira: Conta 2. Branch `caju/cartao307-missao`, base `ssh/main` `ef34f306` (já com o #686, cartão 105).
Brief: `~/workspace/orquestracao-claude/prompt-307-missao-narracao.md`. Print do Erick (Android, 29/12 10:16, "Ponte
de gelo da Garganta Branca"): objetivo ~30% da tela, "Ir:" ~30%, narração espremida.

## Decisão do Erick (não redesenhar)

1. Objetivo, título e linha do local saem da tela principal; moram no painel **Missão** (texto completo) e como registro
   da missão ativa no **Diário**.
2. "Ir: ..." viram UM recolhível fechado por padrão. Escolhas da cena e "O que você faz?" seguem à vista.
3. Narração ≥ ~50% da altura útil, nas 3 réguas.

## Checkpoint (fonte da verdade)

- [x] Brief e print lidos; base `ef34f306` (o worktree estava em `d7817ba6`, resetado para `ssh/main`).
- [x] Achado: o #686 já esconde `.cena-local` e corta o objetivo em 1 linha, mas o painel Missão esconde `#objetivo` e
  `#painel-local` (`gravura.css`, "o painel lateral não repete o que a cena já mostra") — o texto inteiro não aparece.
- [ ] PR draft aberto com este documento.
- [ ] Medida ANTES nas 3 réguas.
- [ ] Implementação.
- [ ] Medida DEPOIS + prova jogada no 360.
- [ ] Gates locais; resultado em `conta2-307-resultado.md`; cartão 307 no Painel.

## Divergências

- Worktree/branch: o brief pede `conta2-307-wt` / `conta2/307-missao-narracao`; a mensagem do Caju manda trabalhar no
  worktree `wt-conta2-307`, branch `caju/cartao307-missao`. Ficou a do Caju.
