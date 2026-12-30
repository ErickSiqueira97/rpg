# Cartão 329 · Narrador se perde (290/296) — reaberto pelo veredito do trio

Branch `caju/cartao329-narrador` (Conta 3), a partir da main `52c2222a`. Parente do D7 (cartão 326, branch
`caju/cartao326-narracao-estado`, head `b1788c1e`, ainda fora da main): o que aquela branch corrige (contexto da mesa,
presença do NPC com segredo, local recusado) é dela e não se repete aqui.

## Evidência lida

- `cartao290-diagnostico.md` (causas A e B do gateway, corrigidas em #634/#636), `cartao290-evidencia-bambu.md`
  (Livro-caixa do Mercado de Sal: na abertura e depois de "Pergunto a Tico, com calma, o que ele viu quando deixou o
  cofre aberto e quem passou por aqui."), `RESUMO-narrador-status.md`, `conta3-290c-resultado.md` (dano da reserva,
  objetivos da Caçada, nomes colados: #676–#678), `conta3-326-resultado.md` e o diff da branch do 326.
- O texto da deliberação do trio (Sol + Quati, noite de 28/12) e os prints do Bambu **não estão no workspace**
  (procurei em `~/workspace/orquestracao-claude` inteiro). A reprodução parte das frases exatas que estão nos arquivos
  acima. Divergência nomeada no PR.

## Plano

- [ ] P1. Reproduzir na main, pelo caminho real (API, gateway gravador), o que o narrador recebe no turno seguinte.
- [ ] P2. Corrigir na causa (contexto entregue ao narrador).
- [ ] P3. Testes dos casos do Bambu + vizinhança.
- [ ] P4. Gates (ruff, catraca), push, PR draft, CI, resultado.

## Checkpoint

- 30/12: evidência lida; documento da fase aberto.
