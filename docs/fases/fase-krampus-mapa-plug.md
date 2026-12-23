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

## Rebase contra a main e CI vermelho (23/12, conta 3)

- [x] 7. Branch alinhada ao head do PR (`d3fbbe40`, mesmos 4 commits do `d3b65af` local) e `origin/main` `dee226b2`
  fundida (`34acefd`). Conflito só em `app/mapas.py`: `revelacao_ativa`/`_fundo_com_revelacao` (este PR) e
  `_contador` dos elos (#429) ficaram lado a lado; o JSON do Krampus fundiu sozinho.
- [x] 8. Causa do vermelho: o job "testes de tela" do PR caiu no passo `telas` (`checar-ci.mjs`) nas duas corridas
  (push e pull_request), com tudo depois pulado. Não é do mapa: é a corrida de tela que a main tinha até o #443
  (o `close` atrasado do `<dialog>` da Loja desmarcava a aba Loja reaberta; e Duelos descartava a recarga pedida
  dentro de 1 s). A própria main ficou vermelha no mesmo passo em 53f9723, 09a5f42, 8985fb5, 80d4357 e 2439093.
  Prova determinística (sonda do #443, 3 rodadas cada): no `d3fbbe40` `loja.marcada=false` e `duelos.aceitarEm5s=false`
  em 3/3; no merge `34acefd` `true` em 3/3. O "imagem docker" vermelho da corrida de push foi o passo
  "mudou algo de build?" comparando com o `github.event.before` de antes do force-push (sha fora do checkout); na
  corrida do pull_request o mesmo job passou. Push normal (sem force) do merge não tem esse problema.
- [x] 9. Correção: o merge traz o #443. Nenhum código nem teste do PR mudou além da resolução do conflito.
- [x] 10. Verificação no merge `34acefd`: suíte focada Krampus/Grimdale/mapas/missão/mesa 193 passed; testes de
  asset e peso (arte, banners, emblemas, pinturas, ícones e afins) 1548 passed, 3 skipped; `node --test tests/js/*.test.mjs`
  321/321; `ruff check .` limpo; `scripts/catraca.py` exit 0; checadores do job de telas todos exit 0
  (`checar-ci`, `duelo-ao-vivo`, `duelo-cabecalho`, `termo-a1`, `aventuras`, `saguao-link`, `herois-tecnicas`).
