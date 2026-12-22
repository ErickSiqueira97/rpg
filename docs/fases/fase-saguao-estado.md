# Fase: estado do assento inteiro no saguão (`span.saguao-estado`)

Defeito achado pelo `checar-celular` da frente da família de checadores (107 OK / 2 FALHA): no saguão da
sala de grupo, o estado de cada assento sai cortado com reticências.

- **Onde:** 360×640 e 412×892 ("Pronto · anfitrião", "Convite pendente"); desktop não cortava.
- **Causa:** 4 assentos por linha (~78–90 px no celular) e `ux.css:1855` forçando o estado numa linha só
  (`nowrap` + `ellipsis`).
- **Correção:** o estado quebra entre palavras (`white-space: normal; text-wrap: balance`); em `grupo.js` o
  separador do papel ganha espaço inseparável antes do "·", para a quebra ser "Pronto ·" / "anfitrião".
  Fonte e grade intactas; a linha de assentos estica junta (simetria).

## Checkpoint

- [x] Reproduzido (servidor falso na 8811, cópia do `checar-celular.mjs` da família): 107 OK / 2 FALHA,
  `grupo-mesa` em 360×640 e 412×892 — "Pronto · anfitrião" e "Convite pendente" cortados.
- [x] Correção na causa em `static/ux.css` (+ separador em `static/grupo.js`).
- [x] Provas: `checar-celular` 109 OK / 0 FALHA; `checar-sala-espera`, `checar-saguao-link`,
  `checar-sala-fecha` verdes; pytest da vizinhança 413 passed. Detalhes e ressalvas no `RESUMO.md`.
- [x] `RESUMO.md`.
- [ ] Publicação (push/PR): é da mesa.
