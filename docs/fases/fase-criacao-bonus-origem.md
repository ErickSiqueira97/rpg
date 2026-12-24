# Fase: criação de personagem — bônus da origem limitado a +3

Branch `claude/criacao-bonus-origem`, base `main` 3316b8e. Só frontend da criação de personagem (etapa 4, Atributos).
Esta doc é a fonte de verdade do andamento: quem continuar lê daqui e do último checkpoint no PR.

## Objetivo

O seletor do bônus da origem deixava montar +2/+1/+1 (total +4). A regra do jogo é total +3, só nos padrões
[2,1] ou [1,1,1] (`apply_origin_bonus` em `app/engine/sheet.py`). O servidor já recusa a ficha inválida no envio;
o defeito é de interface: o jogador montava uma distribuição que seria rejeitada.

## Diagnóstico (lido no main `3316b8e`)

- `static/app.js`, listener dos botões `[data-bonus]`: cada toque gira 0 → +1 → +2 → 0. Um +2 novo tirava o +2 de
  outro atributo, mas um +1 novo não olhava o total. Com +2 e +1 já postos, tocar no terceiro atributo da origem
  dava +2/+1/+1.
- `bonusOrigemValido()` já reconhecia a distribuição como inválida e o aviso da etapa e o "Continuar" travavam,
  mas a tela não dizia o porquê em termos de total nem impedia o toque.
- A linha `#bonus-origem` era fixa ("Bônus da origem: +2 e +1") e não acompanhava a distribuição.

## Mapa de arquivos

| Arquivo | O que muda |
|---|---|
| `static/app.js` | `BONUS_ORIGEM_TOTAL`, `somaBonusOrigem`, `proximoBonusOrigem` (o toque nunca passa de +3), `textoBonusOrigem` (quanto falta); `atualizarPontos` desativa o botão que levaria a +4 e atualiza a linha; o listener usa `proximoBonusOrigem` |
| `static/index.html` | texto inicial da linha `#bonus-origem` e `aria-live="polite"` para leitor de tela |
| `tests/js/criacao-bonus-origem.test.mjs` | teste de tela (código real do `app.js` sobre uma tela mínima): [2,1], [1,1,1], bloqueio do +4, nenhuma sequência de toques passa de +3 e rascunho antigo com +4 |
| `docs/fases/fase-criacao-bonus-origem.md` | esta doc |

## Regra do toque

- 0 → +1 → +2 → 0, como antes. Um +2 novo tira o +2 de outro atributo, como antes.
- Se o passo levaria o total acima de +3, o atributo volta a 0. Parado em 0 com o total em +3, o botão fica
  desativado (com dica "O bônus da origem já soma +3: tire de outro atributo antes.").
- De +2 e +1 para +1 em três: tira o +2 (vai a 0) e soma +1 nos dois que faltam. De +1 em três para +2 e +1: toca num
  +1 (vai a 0, pois +2 daria +4) e depois noutro +1 (vai a +2).
- A linha mostra "falta distribuir +N de +3", "+3 distribuído" ou, num rascunho antigo, "passou de +3; tire +N".

## Passos

1. [x] Ler o seletor, a regra do servidor (só leitura) e os testes existentes.
2. [x] Limitar o total a +3 e mostrar quanto falta distribuir.
3. [x] Teste de tela em `tests/js` cobrindo [2,1], [1,1,1] e o bloqueio do +4.
4. [x] `node --test tests/js/*.test.mjs` local.
5. [ ] Suíte completa (pytest) e CI 16/16 no push da branch.
6. [ ] Abrir o PR com esta doc.

## Critérios de pronto

- Nenhum toque leva o bônus acima de +3; com +3 distribuído, só [2,1] ou [1,1,1].
- A linha do bônus diz quanto falta distribuir.
- Nenhuma outra tela muda; nada do painel Aventuras nem de `aventuras.js`; servidor intocado.
- Nenhum teste existente enfraquecido, pulado ou apagado.

## Fora de escopo

Servidor (já valida), outras telas, painel Aventuras e `aventuras.js` (outra frente). O checador de navegador
`scripts/ux/checar-criacao.mjs` não ganhou passo novo: não roda no CI e não pôde rodar nesta sessão.

## Checkpoint

- **Feito:** passos 1 a 4. Local: `node --test tests/js/*.test.mjs` 348 ok (5 novos). O pytest não rodou local
  (as dependências do `requirements.txt` não estão instaladas nesta sessão); a suíte completa roda no CI do push.
- **Falta:** passos 5 e 6.
- **Próximo passo exato:** conferir o CI do push da branch; verde → abrir o PR com esta doc.
