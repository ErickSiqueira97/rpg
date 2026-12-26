# Microfone no campo de ação (cartão 211)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/microfone-acao`, base `main` `921c8188`.
Brief: pedido do Erick de 26/12/2026, desenho aprovado às 05:23 -03. Item do mapa: 5n, Fase 1 da voz
("comando de voz: o jogador fala a ação; o texto cai no campo editável e nunca é enviado sozinho").

## Desenho

- O microfone entra no lugar do "?" (`<details class="acao-ajuda">`), entre o campo `#texto` e o "Agir".
- Reconhecimento do próprio navegador (Web Speech API, `SpeechRecognition`/`webkitSpeechRecognition`), `pt-BR`.
- O texto ditado cai no campo para o jogador conferir; quem envia continua sendo o "Agir".
- Navegador sem a API: o botão não existe (é criado pelo módulo, que nem é baixado).
- Permissão negada: aviso curto no `#acao-aviso`, o campo segue normal.
- `#acao-dica` fica no DOM como `visually-hidden`: o `aria-describedby` do campo continua apontando para ele.

## Divergência do brief (nomeada)

- **Carregamento:** o brief pede um `<script defer>` novo no fim do `index.html`. Mas o
  `tests/test_peso_do_front.py` conta todo script do `index.html` como primeira tela, e a folga hoje é de 437 B.
  Então o `static/ditado.js` é um módulo baixado por `import()` só quando o navegador tem a API, no mesmo
  padrão do `voz.js` (fora da primeira tela de verdade). O gancho na primeira tela é uma linha no `app.js`.

## Checkpoint

- [x] 0. Linha de base do peso: primeira tela 245.323 B gzip (teto 245.760 B).
- [x] 1. HTML/CSS: sai o "?", a dica fica só para o leitor de tela (`visually-hidden`, mesmo id).
- [x] 2. `static/ditado.js` + gancho de uma linha no `app.js`. Peso medido: primeira tela −15 B (245.308 B).
- [x] 3. Testes: `tests/js/ditado.test.mjs` (10, dublê da API) e `tests/test_ux1_jogo.py` (teste do "?" reescrito para o desenho novo + teste do gancho).
- [x] 4. Gates: suíte JS 441/441, ruff limpo, catraca 0, peso 245.308 B (−15 B), trava do padrão (stylelint ux.css 0 → 0).
- [x] 5. Provas nas 3 telas: `scripts/ux/checar-microfone.mjs`, tudo OK (dublê da API), prints em `microfone-acao-provas/` + antes da main.
- [x] 6. Relatório (`microfone-acao-resultado.md`) e op `push-pr-microfone-acao` (pendente) na fila de publicação. Frente parada no checkpoint: falta só publicar (vigia/mesa) e o playtest pós-merge no celular.
