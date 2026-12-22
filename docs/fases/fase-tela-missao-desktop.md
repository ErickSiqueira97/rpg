# Fase — Tela da missão: cabeçalho, HUD, Diário, narração e rodapé de ação (itens 4–13 do Erick)

Achados do Erick jogando no desktop (21/12 21:38–21:45, prints anotados da Longa Geada). Os itens 1–3
(mapa) foram no PR #374; a lista de Técnicas em cartões é da Árvore (#367) — fora daqui.

## Itens

4. **Botão "Início" colide com o título da missão** (canto superior esquerdo, sob o avatar): o título
   nasce encoberto. Corrigir o layout do cabeçalho.
5. **Diário (painel direito) corta o texto na borda direita**: "Pistas achadas"/"Objetivos" somem sob
   a borda/barra de rolagem. O texto tem que caber/quebrar dentro do painel.
6. **Faixa morta sob a narração no desktop**: banda vazia grossa entre a caixa de narração e os botões
   de ação; a área de ação fica espremida no fundo. A narração ocupa o espaço; ações ancoradas.
7. **Botões cinzas**: a caixa "O que você faz?" e os botões do rodapé estão cinza-padrão de
   formulário, fora da paleta. Trazer pra identidade (fundo escuro/pergaminho, dourado/violeta), sem
   cor nova fora da catraca de paleta.
8. **Alinhamento da caixa de ação**: a caixa de digitar está desalinhada da coluna da narração e do
   botão "Agir" — mesma grade (altura, linha de base, larguras coerentes).
9. **Linhas desnecessárias**: bordas/divisórias redundantes na narração/ações (caixa dentro de caixa,
   tracejados, linhas duplas) — remover as que não separam conteúdo de verdade.
10. **Caixa vazia no topo direito**: retângulo vazio ao lado das moedas no HUD — remover o espaço
    morto (ou plugar o que faltava, se houver intenção no código) e alinhar moedas, sino e botões.
11. **Subtítulo colado na divisória**: "Plano grátis · turnos ilimitados hoje" encostado/sobre a linha
    do cabeçalho, sem respiro — dar respiro e alinhamento ao bloco título+subtítulo (mesmo cabeçalho
    do item 4).
12. **"Chamado do Poço 0/3" solto + barra de XP truncada**: o contador fica numa linha sozinha sob as
    barras Vida/PE/XP; a barra de XP corta o texto ("1358 /2700 · até…"). Alinhar o contador à grade
    das barras e a barra mostrar o texto inteiro.
13. **Painel direito emoldurado de ponta a ponta**: a coluna direita é uma caixa com borda dura na
    altura inteira — integrar ao desenho sem a moldura rígida, mantendo separação legível.

## Causas provadas (medição em Chromium, tema escuro, 21/12 ~22:40)

- **4 (Início × título): NÃO reproduzido.** Varredura 700–1920 px, temas claro e escuro: o cabeçalho é
  grade (`gravura.css:397` + `ux.css:2499`) — Início na coluna 1, título na 2, retângulos nunca se
  cruzam. Provável CSS em cache na sessão do Erick (a noite teve vários deploys seguidos). Sem
  mudança de código; fica o registro com as medidas.
- **5 (Diário cortado): PROVADO.** `.coluna-painel` é quem rola (`overflow-y: auto`) e o texto encosta
  na borda direita: com o Diário longo, a linha da pista termina exatamente no limite do painel
  (li right = painel right = 1343/1366) — respiro zero à direita (`padding: 0 0 0 1.25rem` em
  `gravura.css:521`), então a barra de rolagem come o texto. Correção: respiro à direita +
  `scrollbar-gutter: stable` no painel.
- **6 (faixa morta): PROVADO.** Missão curta: o texto da narração acaba em y=381 e a caixa vai até
  y=619 — 238 px de caixa vazia no meio da tela, com a ação espremida embaixo. A narração é ancorada
  no topo. Correção: ancorar o conteúdo do log embaixo (padrão de conversa): o texto fica junto da
  área de ação e o vazio, quando há, fica no topo da moldura.
- **7 (botões cinzas): PROVADO.** No tema escuro, `.acao-campo` calcula `color(srgb 0.399 0.374
  0.349)` — um cinza chapado. Causa: `background: color-mix(in srgb, var(--papel) 70%, #fff)`
  (`ux.css:171`): misturar o papel escuro com branco dá cinza. Correção: no tema escuro, o campo usa
  o padrão dos campos do login (`gravura.css:2647`): papel escurecido com preto, dentro da paleta.
- **8 (alinhamento): medido alinhado.** No escuro e no claro, caixa de ação e coluna da narração têm
  as mesmas bordas (x=23, right=909 em 1366) e Agir e campo têm a mesma altura/linha de base
  (y=712, h=44). O desalinhamento aparente vinha da faixa cinza do item 7, que destacava a caixa do
  resto da tela; some com a correção dele.
- **9 (linhas):** a linha redundante é a `border-top` de `#jogo #acao` (`ux.css:151`), colada entre a
  moldura da narração e a caixa de ação já emoldurada — duas linhas separando o mesmo par de áreas.
  Sai no computador (no celular ela separa a barra fixa ao rolar, fica). O tracejado do atalho de
  viagem é distinção de significado (viagem × ação), mantido.
- **10 (caixa vazia no HUD): NÃO reproduzido.** Barra auditada nos dois temas, com os valores do
  print (125/320): filhos visíveis são avatar, moedas (dois chips com valor), sino. Os únicos
  candidatos a "slot vazio" (`#hud-heroi`, `#hud-turnos`) são `display: none` na tela da missão por
  regra (`ux.css:1890-1891`). Suspeito nomeado: o chip de turnos no saguão com "turnos ilimitados"
  (valor vazio) — fora desta tela; sem mudança aqui.
- **11 (subtítulo colado):** `#meta-jogo` fica a 6 px do título e a 7 px da divisória (padding-bottom
  do `.topo` = 0.4rem) — respiro mínimo dos dois lados. Correção: margem acima do subtítulo e
  padding-bottom do cabeçalho maior.
- **12 (Chamado solto + XP cortada): PROVADO.** `.hud-chamado { grid-column: 1 / -1 }` (`ux.css:2448`)
  joga o contador numa linha inteira sozinho sob as barras. E o XP, num medidor de 169 px, corta o
  texto que vai dentro da barra ("XP 1358 /2700 · até o …"). Correção: XP ocupa dois medidores de
  largura (o texto cabe: ~210 px < ~348 px) e o Chamado vira item da mesma grade das barras,
  alinhado a elas.
- **13 (painel emoldurado): PROVADO.** `gravura.css:521`: `border-left: 1px solid var(--filete)` no
  painel, correndo a altura inteira da mesa (medido: y=124→768). Correção: a borda sai (a separação
  fica pelo respiro de 1.25rem e pelas abas), via `ux.css`, que vem depois na cascata.

## Checkpoint

- [x] exploração: markup + CSS do cabeçalho/HUD/painéis/rodapé; causa provada por item
- [x] prints de antes (desktop + celular) e medições
- [x] correções aplicadas (só `static/ux.css`)
- [x] verificação: focados + vizinhança, ruff, catraca, checar-jogo/checar-hud, prints depois
- [x] PR aberto + op na fila

PR #378 (head `6b3a756`), op `merge-378-tela-missao` na fila (`aguardando_ci`).

Correções: item 5 (respiro direito + `scrollbar-gutter` no painel), item 6 (log ancorado embaixo:
texto da missão curta foi de y=381 pra y=604, colado na área de ação), item 7 (fundo da caixa de
ação no escuro: cinza `srgb 0.399/0.374/0.349` → papel escurecido `srgb 0.12/0.09/0.06`), item 9
(`border-top` de `#acao` fora no computador), item 11 (margem do subtítulo + padding do cabeçalho:
folga subtítulo→divisória de 7 pra 10 px), item 12 (XP com largura dobrada, 169→349 px, texto
inteiro; Chamado na mesma linha das barras), item 13 (borda esquerda do painel fora, medido 1px →
0). Itens 4 e 10: não reproduzidos, sem mudança (causas acima).

Verificação (21/12 ~23:05): pytest focado 79/79 e vizinhança de `ux.css` 303/303; JS 291/291; ruff
limpo; catraca exit 0. `checar-jogo`: 24 OK e as MESMAS 5 falhas pré-existentes da main limpa
(celular: "Seguir para cá" na tela cheia e "Fechar mapa embaixo (52)" — checador defasado, igual no
PR #374). `checar-hud` não completou a semente neste ambiente (para na criação do grupo: GET
/api/grupos sem histórias após a Prova, antes de medir) — este PR não toca a barra superior nem
esse fluxo; a auditoria da barra do item 10 foi feita por medição direta nos dois temas.
