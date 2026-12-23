# Fase — checar-secundarias volta a rodar até o Changelog

Branch `caju/checar-secundarias-loja` (worktree `rpg-checar-secundarias`), saída de `cfc57f97` (main).
Começada pelo Kiro (23/12, manhã; parou no limite mensal, VM reiniciada às 13:10) e terminada pela conta 3.
Só `scripts/ux/checar-secundarias.mjs` muda: nenhum arquivo do jogo, nenhum teste enfraquecido.

## Checkpoint

- [x] Reproduzir na main: o checador quebra depois da Loja (`TypeError ... reading 'click'`, linha 144) e o Changelog nunca é conferido.
- [x] Retomar o diff não commitado do Kiro (esperas por condição, Loja pela aba da barra do #444, `termo: true`, SRD do rodapé).
- [x] Corrigir o que o diff do Kiro ainda tinha de errado (`logado` dentro da página, a janela de detalhes que não existe nesse caminho).
- [x] Corrigir as duas causas que sobravam na Ficha (a lista da vista anterior e o diálogo "Missão salva").
- [x] checar-secundarias inteiro: 91 OK, 0 FALHA, exit 0, nos 4 tamanhos, Loja → Perfil → Ficha → Changelog.
- [x] Os 7 checadores de tela do CI no mesmo servidor: 6 verdes de primeira; `checar-duelo-cabecalho` (intocado)
      teve 2 rodadas intermitentes com exit 1 e 0 FALHA, e passou limpo na 3ª (ver RESUMO).
- [x] Commit + RESUMO.
- [ ] Push/PR: a mesa publica (sem credencial nesta máquina).

Detalhes, causas e provas: `RESUMO.md`.
