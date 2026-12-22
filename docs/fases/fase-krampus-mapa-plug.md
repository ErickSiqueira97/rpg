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
- [x] 2. Artes convertidas (SVG + WebP embutido) em `static/img/mapas/`
- [x] 3. JSON do mapa: coord, fundo, paradas reposicionadas, `revelacao`
- [x] 4. Servidor + front da troca e da clareira
- [x] 5. Testes novos + vizinhança (599 passed; JS do mapa 14/14)
- [x] 6. ruff, catraca, RESUMO.md (catraca reprovou a complexidade de `mapa_da_missao`/`validar_mapas`;
  corrigido em `2a51a47` com `_fundo_com_revelacao` e `_erros_da_revelacao`, exit 0)

### Feito até aqui

- Artes: `static/img/mapas/grupo-krampus-vau.svg` (sem ele) e `grupo-krampus-vau-revelado.svg` (com ele), WebP
  1600×901 q78 embutido (~467 KB cada). `grupo-krampus.svg` antigo removido (sem referência).
- Paradas (coord 1000×563): entrada (215, 389); Encosta (539, 248); Orla (664, 215); Círculo (757, 142);
  Pedra (889, 66). Clareira da revelação (757, 142) raio 150 (o anel tem raio ≈ 94).
- `app/mapas.py::revelacao_ativa` + validação em `validar_mapas`; `static/mapa.js` desenha `nevoa.clareiras`.
- Verificação final (sessão de continuação): paradas conferidas visualmente sobre as duas artes; `docs/mapa-do-que-falta.md`
  não tem item do Krampus (nada a marcar). Fase pronta para a mesa publicar (sem push/PR daqui).
