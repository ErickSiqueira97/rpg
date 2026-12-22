# Fase: plugar o mapa repintado do Krampus (duas artes, troca na revelação)

Branch `caju/krampus-mapa-plug`, base `8967736`. Sem push e sem PR (a publicação é da mesa/Caju).

## Pedido (aprovado pelo Erick)

A mesa `grupo-krampus` ganha o mapa repintado em duas artes do mesmo mapa: "sem ele" (v8) e "com ele" (v10,
o Krampus de casaco natalino no anel). Troca para "com ele" quando o marco `krampusSuperado` é cumprido, com a
névoa aberta no Círculo de Correntes. Antes disso, sempre "sem ele". Persiste (vem do `progressoConclusao`).

## Decisões

- **Formato:** `coord` do mapa passa de 1000×700 para 1000×563 (a proporção das artes, 1671×941). Sem corte,
  sem preenchimento, sem distorção. O front já tira o aspect-ratio do `coord` de cada mapa (`static/mapa.js`).
- **Troca:** campo de dados `revelacao` no JSON do mapa (`marco`, `fundo`, `clareira`); `app/mapas.py` escolhe o
  fundo pelo progresso e acrescenta a clareira ao véu; `static/mapa.js` desenha as `clareiras` extras.

## Checkpoint

- [x] 1. Doc da fase
- [ ] 2. Artes convertidas (SVG + WebP embutido) em `static/img/mapas/`
- [ ] 3. JSON do mapa: coord, fundo, paradas reposicionadas, `revelacao`
- [ ] 4. Servidor + front da troca e da clareira
- [ ] 5. Testes novos + vizinhança
- [ ] 6. ruff, catraca, RESUMO.md
