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
5. [x] Checador `scripts/ux/checar-ficha-foto.mjs` (a–d) + prints 360×640, 412×892, 1366×768.
6. [x] Testes focados, ruff, catraca.

## Checkpoint

- Passo 0: documento da fase criado (`6b481f4`).
- Passos 1–2 (`16d7471`): `retrato.js` (`atualizar`, `montarEditarFoto`, `data-retrato-de`), `app.js`
  (`propagarRetrato`, `personagemId` na lista/Técnicas/Ficha), 4 testes novos em `tests/js/retrato-envio.test.mjs`.
- Passos 3–4 (`b902562`): `index.html` (figura `retrato-ficha`, pílula `corpo-segmentado`, `?v=`), `ux.css`
  (carta, botão, pílula; regras mortas da galeria na Ficha removidas), `gravura.css` (sai `.retrato-pequeno` da Ficha).
- Passo 5: `scripts/ux/checar-ficha-foto.mjs` → **75 OK, "Tudo certo"** nos três tamanhos (servidor local
  `RPG_LLM_FAKE=1`, Chromium 1243). Foto de teste: JPEG de 7,42 MB gerado no navegador, escolhido pelo
  filechooser aberto pelo próprio "✎ Editar foto". Prints em `../tmp-testes/capturas-ficha-foto/`
  (`ficha-antes-*`, `ficha-com-foto-*`, `ficha-corpo-*` × 360x640, 412x892, 1366x768).
  Achado no caminho: a gravura da lista baixa só perto da tela (`rpgArte.adiarImagem`), então em 360×640 a URL fica
  em `data-href`; o checador lê `href || data-href`.
- Passo 6: `node --test tests/js/*.test.mjs` **295/295**; `ruff check app scripts` limpo; `scripts/catraca.py`
  exit 0 (54 funções acima de 12, mypy 0).
  pytest nos 111 arquivos que leem o front ou o retrato (`-n 6 --dist loadfile`, venv-verif): 1ª rodada
  **1 falha** — `test_arte_ia::test_paginas_usam_a_mesma_versao_dos_estaticos`: `admin.html` e `changelog.html`
  usam o mesmo `gravura.css`/`ux.css` e ficaram com o `?v=` antigo. Corrigido na causa (`43b258c`, bump nas duas
  páginas). 2ª rodada: **1668 passed, 3 skipped** (os 3 = modo PostgreSQL, só no CI).
- **Parado no checkpoint:** commits na branch, sem push e sem PR (ordem do Caju). Pendente para a mesa: push, PR,
  CI 16/16 e playtest no celular com foto real da câmera.

## Divergências e observações

- **Formulário de criação:** não tem o defeito 1. O envio só acontece depois de criar o herói e é seguido de
  `carregarFichas()`, que redesenha a lista. Não existe formulário de edição de herói existente no `#ficha`;
  a Ficha é o único lugar de troca. O seletor da criação ficou como estava.
- **Vistas cobertas pela propagação:** lista de heróis, cabeçalho da Ficha e cabeçalho das Técnicas (as figuras
  montadas a partir de `fichasAtuais`). Avatares de amigos, rankings, perfis e mesa vêm de outras respostas da
  API e são montados de novo a cada abertura, então não ficam velhos.
- **Legibilidade da carta em 360×640:** a carta tem 100×160 px (112×178 em 412, 120×192 no desktop). O numeral
  e a placa aparecem, mas a placa fica pequena no celular de 360 (fonte da carta ≈ 6 px). Aumentar a carta
  apertaria a coluna do nome; mexer no tamanho da fonte da placa mudaria a carta no jogo todo. Fica para a mesa.
- **Pino de versão:** `tests/test_ajustes_turno_v98.py` fixa `app.js?v=`; acompanhou o bump 113 → 114, como o
  projeto já faz a cada bump (não é afrouxar o teste).
- `.corpo-escolha` (criação) continua igual; a pílula nova é `.corpo-segmentado`/`.pilula-segmentada`, só na Ficha.
