# Árvore de Habilidades — responsividade e centragem no celular (QA do Erick, 22/12 11:41)

Documento vivo da frente (fonte da verdade). Branch local `caju/arvore-responsiva`, nascida da `main` em `561a6f1`.
Sem push e sem PR nesta frente: a publicação é da mesa.

## Sintomas (prints do Erick no celular)

1. Painel "Suas técnicas" na missão: a teia abre fora de centro, nós e rótulos cortados nas bordas.
2. Heróis → Técnicas: a fileira de chips das Vias nasce cortada à esquerda e há um vão vazio enorme abaixo dos galhos.
3. Pedido: teia em tela cheia no celular, abrir centrada onde a árvore do herói começa, filtros centrados.

## Plano

- [x] Reproduzir local (servidor falso + `semear_arvore.py`) e medir os 3 tamanhos nas 2 telas.
- [x] Correção na fonte (`static/arvore.js` + `static/arvore.css`): palco ocupando a altura útil, vista inicial
      centrada no começo da Via do herói, chips centrados com quebra no celular (`ef262cb`).
- [x] Mudança de direção do Erick (22/12 11:54/11:58): abrir Técnicas = tela cheia; no celular, paisagem travada;
      fechar (×, ESC) sai e desvira; retrato fica de reserva (`5385754`, `b3feae4`, `24416c3`).
- [x] Checador `scripts/ux/checar-arvore-responsiva.mjs` (paisagem, retrato, computador × herói e missão).
- [x] Checador antigo `checar-arvore.mjs` verde, testes da Árvore, `ruff`, `catraca`.
- [x] Pins `?v=` (`arvore.js` v4, `arvore.css` v3, `tela-jogo.js` v2, `app.js` v117) e `RESUMO.md`.

## Andamento

(ver também `ANDAMENTO.md` e `RESUMO.md` na raiz do worktree)

- Começo da Via = nós da 1ª camada do tronco do herói (`comecoDoHeroi()` em `arvore.js`).
- Divergência do brief, nomeada: a vista em pé virou reserva (o Erick mudou a direção para paisagem); o pin do
  `app.js` subiu só na retomada (116 → 117), com o teste do pin junto.
- Provas (retomada, depois do `24416c3`): `checar-arvore-responsiva` 250 OK em 11 vistas; `checar-arvore`,
  `checar-herois-tecnicas` e `checar-ci` "Tudo certo"; pytest focado verde; `ruff` limpo; `catraca` exit 0.
- Fica para prova de aparelho: giro físico no Android e recusa real do Safari no iPhone.
- **Checkpoint final: frente pronta para a mesa publicar.**
