# Fase — Cartão 191: a barra fixa corta os Duelos e o fim da narração

Falha da QA (Sol), desktop 1920×959: com os Duelos expandidos, a barra fixa do rodapé cobre o fim do
conteúdo expandido e o fim da narração; o "Jogar ranqueada" fica abaixo da dobra, fora da rolagem.

Escopo fechado: só o respiro inferior do conteúdo rolável de Duelos, reaproveitando o padrão que as
outras telas já usam com a mesma barra. Nada muda nas outras telas.

## Checkpoint

- [x] PR aberto com este documento.
- [ ] Reproduzir em 1920×959 e achar a causa no código.
- [ ] Correção mínima.
- [ ] Testes focados + vizinhança das telas da barra.
- [ ] Resultado em `sasa-191-resultado.md`.
