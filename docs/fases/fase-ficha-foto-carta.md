# Ficha do herói — imagem única, lápis "Editar foto", carta de tarô e corpo segmentado (22/12/2026)

Fonte da verdade do andamento. Branch `caju/ficha-foto-carta`, base `02966a1` (main).
Ordem do Caju: commits na branch, **sem push e sem PR** (a mesa abre o PR).

## Defeitos (diagnóstico já provado pela mesa)

1. **A troca de foto não se propaga.** O sucesso de `enviarRetrato` em `preencherFichaAventura` só atualiza
   `fichaAtual` e re-preenche a ficha; o cartão do herói na lista (`carregarFichas`) e o cabeçalho das Técnicas
   continuam com a gravura até um reload.
2. **Seção "Retrato e corpo" verbosa.** Duas miniaturas rotuladas + "Trocar a imagem… Quem você quiser ser…".
3. **Carta de tarô ausente na Ficha.** `#ficha-aventura-retrato` tem `retrato-pequeno` → `opcoesDe()` marca
   `compacto` → só a janela em arco, sem moldura, numeral e placa.
4. **Corpo do boneco = caixa dentro de caixa.** `fieldset.corpo-escolha` com dois `label` bordados.

## Plano

1. [x] Retrato único: `rpgRetrato.mostrar` marca a figura com o id do herói (`data-retrato-de`) quando o contexto
   traz `personagemId`; `rpgRetrato.atualizar(id, retrato)` redesenha todas as figuras marcadas. `app.js` passa o
   id nas vistas montadas a partir da ficha (lista, Ficha, Técnicas) e, no sucesso do envio, atualiza
   `fichasAtuais`/`fichaAtual` e chama `atualizar`.
2. [x] Seção da Ficha: `rpgRetrato.montarEditarFoto` — botão "✎ Editar foto" (abre o input file) + "Usar a gravura da
   raça" só com upload em uso. O seletor da criação (`montarSeletor`) fica como está.
3. [x] Carta completa no cabeçalho da Ficha: a figura deixa de ser `retrato-pequeno`; CSS de carta legível nos
   três tamanhos.
4. [x] Corpo como pílula segmentada (radios reais, visual de `abas-pilula`), mesmo comportamento.
5. [ ] Checador `scripts/ux/checar-ficha-foto.mjs` (a–d) + prints 360×640, 412×892, 1366×768.
6. [ ] Testes focados, ruff, catraca.

## Checkpoint

- Passo 0: documento da fase criado (`6b481f4`).
- Passos 1–2 (`16d7471`): `retrato.js` (`atualizar`, `montarEditarFoto`, `data-retrato-de`), `app.js`
  (`propagarRetrato`, `personagemId` na lista/Técnicas/Ficha), 4 testes novos em `tests/js/retrato-envio.test.mjs`.
- Passos 3–4 (`b902562`): `index.html` (figura `retrato-ficha`, pílula `corpo-segmentado`, `?v=`), `ux.css`
  (carta, botão, pílula; regras mortas da galeria na Ficha removidas), `gravura.css` (sai `.retrato-pequeno` da Ficha).
- Próximo: passo 5 (checador + prints).
