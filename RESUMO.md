# Correção dos 3 pontos do Admin (verificação F3 da Sasa) — RESUMO

Frente absorvida pelo comboio de publicação de 24/12 (a cadeira OpenCode morreu no meio por cota do provedor; zero edições dela). Base: main `96975a44` (pós-#507). Worktree já existente da frente do admin, resetado pra main atual.

## Ponto 1 — rótulo "Bônus de proficiência" quebrando em 2 linhas na ficha do admin

Medido ANTES (servidor falso + banco semeado da verificação, diálogo de fichas):
- 412×892: grade em 3 colunas, célula de 91 px → o rótulo quebrava em 2 linhas (único dos 13 termos).
- 1366×768 (desktop): 4 colunas, 95 px → também quebrava em 2 linhas (a verificação só tinha flagrado o 412).
- 360×640: 2 colunas, 121 px → 1 linha.

Correção: `.ficha-nums`/`.ficha-attrs` com `minmax(6.5rem, 1fr)` → `minmax(7.75rem, 1fr)` no admin.css.

Medido DEPOIS: nenhuma quebra nas 3 janelas (412: 2 colunas/147 px; 360: 2 colunas/121 px; desktop: 3 colunas/133 px), sem rolagem horizontal. Prints antes/depois em `~/workspace/orquestracao-claude/f3-admin-ajustes-provas/` (medir.cjs reproduz).

## Ponto 2 — `padding: 0.15rem 0` (linha 60 do admin.css)

Migrado pra `var(--espaco-minimo)`, seguindo o precedente do gravura bloco 2 (0.15rem → --espaco-minimo, +1,6 px, 7 ocorrências lá). Stylelint da casa (config de tokens): admin.css 15 → 14 problemas; o item da linha 60 some da lista.

## Ponto 3 — folga de 74 B no teto de 10 KB do CSS tardio

Remedido na main atual: mapa.css 4.122 + mesa/mesa.css 5.437 + celular.css 607 = 10.166 B gzip (teto 10.240 B, folga 74 B — confirmado).

Correção: removidos os fallbacks mortos de `var()` nos dois arquivos tardios — todo token cujo fallback nunca vale, porque o styles.css carrega antes e define o token sem condição (`:root` ou `.gravura, body`): 16 ocorrências no mapa.css e 68 na mesa.css viraram `var(--token)` puro. Mantidos os dois fallbacks vivos: `--mp-razao` (quem põe o valor é o mapa.js) e `--tom` (só existe sob `[data-tom]` na mesa).

Resultado: total 9.997 B gzip → **folga de 243 B** (3,3× a anterior). Stylelint: mapa.css 36 → 36 e mesa.css 35 → 35 (nenhuma violação nova; fallback dentro de `var()` não é contado pelo portão). O teto `TARDIO_KB = 10` fica: 9,76 KB ainda não cabe num teto de 9.

## Verificação

- pytest focado: peso do front, cota de estáticos, CSP de estilo, paleta fixa, fase2 frente C, admin (contas/fichas/heróis/relatos) e mesa (tela/js) — 54 testes verdes na bateria final.
- A/B visual do diálogo de fichas nas 3 janelas (acima).
- Prova de não-mudança do ponto 3 é estática e completa: cada token simplificado é definido sem condição no styles.css (carrega antes em toda página) ou, no caso do `--mp-ouro-vivo`, no `.mp` que envolve o único uso com fallback.
