# Árvore de Habilidades — responsividade e centragem no celular (QA do Erick, 22/12 11:41)

Documento vivo da frente (fonte da verdade). Branch local `caju/arvore-responsiva`, nascida da `main` em `561a6f1`.
Sem push e sem PR nesta frente: a publicação é da mesa.

## Sintomas (prints do Erick no celular)

1. Painel "Suas técnicas" na missão: a teia abre fora de centro, nós e rótulos cortados nas bordas.
2. Heróis → Técnicas: a fileira de chips das Vias nasce cortada à esquerda e há um vão vazio enorme abaixo dos galhos.
3. Pedido: teia em tela cheia no celular, abrir centrada onde a árvore do herói começa, filtros centrados.

## Plano

- [ ] Reproduzir local (servidor falso + `semear_arvore.py`) e medir os 3 tamanhos nas 2 telas.
- [ ] Correção na fonte (`static/arvore.js` + `static/arvore.css`): palco ocupando a altura útil, vista inicial
      centrada no começo da Via do herói, chips centrados com quebra no celular.
- [ ] Checador `scripts/ux/checar-arvore-responsiva.mjs` (3 tamanhos × 2 telas).
- [ ] Checador antigo `checar-arvore.mjs` verde, testes da Árvore, `ruff`, `catraca`.
- [ ] Pins `?v=` e `RESUMO.md`.

## Andamento

(atualizado a cada passo; ver também `ANDAMENTO.md` na raiz do worktree)
