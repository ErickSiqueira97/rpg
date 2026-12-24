# F4b + F4c + F4d — quebra de linha, foco parado e contraste do ouro

Fonte da verdade do andamento. Branch `caju/f4-leitura-foco-contraste`, base `2fbb217c` (main).
Frente anti-"cara de IA", plano `refatoracao-sem-cara-de-ia-23-12/plano.md` (linhas F4b, F4c, F4d). Só correções.

## Escopo

- **F4b — quebra de linha:** palavra sozinha na última linha dos parágrafos (21 grupos, 47 ocorrências) e títulos da
  carta de missão desequilibrados (14). `text-wrap: pretty` em `p`, `dd`, `li`; `text-wrap: balance` em `.carta-titulo`.
- **F4c — foco que mexe no layout:** `#usuario`, `#senha`, `#senha2`, `#arma-inicial`, `#kit-fonte` mudam a margem em
  1 px no foco; o nó do mapa `g.mp-no` cresce 35–61 px no foco. Foco por `outline`/`box-shadow`, sem mudar caixa.
- **F4d — contraste (WCAG AA 4,5:1)** só com o token que já existe, `--ouro-texto`: `#duelo .placar-x`,
  `.carta-status` concluída, assento pendente da sala, o "0/1" do SVG do mapa.

Fora: `index.html` (só se inevitável), `arvore.css` (PR #484), cores novas, F4e–F4h.

## Passos

- [ ] 1. Doc da fase (este arquivo).
- [ ] 2. F4b.
- [ ] 3. F4c.
- [ ] 4. F4d.
- [ ] 5. Verificação: medição no navegador (360×640, 412×892, 1366×768), testes focados, ruff, catraca.
- [ ] 6. RESUMO.md.

## Andamento

(preenchido a cada passo)
