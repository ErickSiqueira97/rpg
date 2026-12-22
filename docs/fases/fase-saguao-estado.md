# Fase: estado do assento inteiro no saguão (`span.saguao-estado`)

Defeito achado pelo `checar-celular` da frente da família de checadores (107 OK / 2 FALHA): no saguão da
sala de grupo, o estado de cada assento sai cortado com reticências.

## Checkpoint

- [x] Reproduzido (servidor falso na 8811, cópia do `checar-celular.mjs` da família): 107 OK / 2 FALHA,
  `grupo-mesa` em 360×640 e 412×892 — "Pronto · anfitrião" e "Convite pendente" cortados.
- [ ] Correção na causa em `static/ux.css`.
- [ ] Provas: `checar-celular` sem as 2 falhas; checadores do saguão; pytest da vizinhança.
- [ ] `RESUMO.md`.
