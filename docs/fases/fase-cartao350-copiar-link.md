# Fase · Cartão 350 — um botão "Copiar link" por tela

Achado do Erick (30/12): dois botões "Copiar link" na mesma tela da sala. Nota do QA (Bambu): o saguão puro tem
um só; o defeito aparece com a camada de retorno (`static/retorno.js`) sobre uma sala em andamento.

## Checkpoint vivo

- [x] 1. Leitura do código (base ssh/main 663957c9).
  - Botão A: `#saguao-copiar-link` (static/index.html, dentro de `#grupo-mesa`), lógica em static/grupo.js: copia o
    **link da sala**.
  - Botão B: criado por static/retorno.js:51 dentro de `#retorno-diario` (no `#lobby`, aba Heróis): copia o
    **link de convite de amigo** (`/api/convite`), não o da sala.
  - No HTML eles estão em telas irmãs (`#lobby` × `#grupo-mesa`); `grupo.js` esconde o lobby ao abrir a mesa.
- [ ] 2. Reproduzir no navegador real (voltar para uma sala em andamento).
- [ ] 3. Correção.
- [ ] 4. Teste de regressão.
- [ ] 5. Gates (node --test, pytest da vizinhança, ruff, catraca).
- [ ] 6. Verificação nos 3 tamanhos (360×640, 412×892, 1366×768).
- [ ] 7. Push + relatório (`sasa-350-resultado.md`).
