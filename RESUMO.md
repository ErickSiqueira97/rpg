# RESUMO — F3.0: as definições da escala de espaço

Branch `caju/f3-escala-definicoes`, da main pós-#489. Frente curta da mesa (coordenador de
publicação), executando a regra de sequência que a frente-teste do dsh levantou: as definições
dos tokens novos entram ANTES das migrações que os usam.

## O que muda

- `static/styles.css` (`:root` do sistema de design): definidos os 4 passos que faltavam da
  escala aprovada pelo Erick em 23/12 — `--espaco-minimo: 0.25rem`, `--espaco-compacto: 0.375rem`,
  `--espaco-amplo: 1rem`, `--espaco-largo: 1.5rem` — ao lado dos existentes `--espaco-grupo`
  (0.5rem) e `--espaco` (0.75rem), com o comentário da régua. `--respiro` segue avulso.
- Pin `styles.css?v=13` nos 5 HTMLs.
- NENHUM uso muda: o visual é idêntico ao da main. Quem usa os tokens novos é a próxima fatia
  (convite-mesa.css do dsh, `caju/f3-dsh-convite-mesa`, que já usa minimo/compacto).

## Provas

Mudança só de definição (nenhuma regra passa a valer diferente: os 4 tokens não são referenciados
por nenhum arquivo da main ainda). A suíte do CI cobre a folha. Doc da fase:
`docs/fases/fase-f3-escala-definicoes.md`.
