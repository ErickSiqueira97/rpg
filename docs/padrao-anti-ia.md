# Padrão Anti-IA do RPG Multiverso

**Leia este documento antes de codar qualquer coisa.** Ele é a referência única do padrão visual,
de texto e de UX do jogo — vale pra toda cadeira (Claude, Codex, Duet, cadeiras leves) e pra
qualquer frente, nova ou de correção.

## O que é o padrão

O jogador tem que entrar e pensar "isso foi feito por um grande estúdio, gente que lapidou e
estudou" — nunca "foi feito com IA". O padrão é: tokens em vez de valores soltos, dourado só onde
ele significa conquista, texto de jogador em pt-BR limpo, tela que parece jogo (não formulário) e
prova visual nas três telas antes de qualquer PR. **Nada entra no padrão antigo "pra ajustar
depois": o que nasce, nasce no padrão novo.**

Fontes deste documento: o plano da auditoria anti-"cara de IA" (cartão 108, frentes F1–F6), a
Regra do Dourado da Astra com as decisões D-OURO.01–04 e o roteiro da rodada de fecho da UX.

---

## 1. Tokens ou nada (CSS)

Toda cor, espaço, raio e fonte em CSS vem de `var(--token)`. Os tokens moram em
`static/styles.css`; os outros arquivos (`gravura.css`, `ux.css`, `mapa.css`, `mesa/mesa.css`…)
só **usam** tokens. Valor literal novo em CSS é defeito, não atalho — porque é assim que as telas
divergem uma da outra e o jogo volta a parecer montado por partes.

- **Espaço — escala F3.0 (aprovada pelo Erick em 23/12), 6 passos:**
  `--espaco-minimo` 0,25rem (4px) · `--espaco-compacto` 0,375rem (6px) · `--espaco-grupo` 0,5rem
  (8px) · `--espaco` 0,75rem (12px) · `--espaco-amplo` 1rem (16px) · `--espaco-largo` 1,5rem (24px).
  Fora da escala, como token avulso: `--respiro` (`clamp(1rem, 1.7vw, 2rem)`, o respiro fluido das
  telas). Valor antigo vai pro passo mais perto (desvio medido ≤ 1,6px).
- **Fonte:** tamanho só pela escala `--fs-*` (8 passos, de `--fs-xs` a `--fs-3xl`, mais `--fs-min`
  pro mínimo do texto secundário); família só por `--titulo`, `--titulo-italico` e `--texto` —
  nunca o nome da fonte escrito na regra.
- **Cor:** só pelos tokens de tema (`--papel`, `--tinta`, `--carmim`, `--ouro`, `--ouro-texto`…)
  ou pela paleta fixa `--fixo-*`. Hex novo em `gravura.css` e `ux.css` fora da paleta é barrado
  por teste (`tests/test_paleta_fixa.py`).
- **Raio:** só pelos tokens existentes (`--botao-raio`, `--cartao-raio`); abas, chips, seletores e
  a janela de detalhe usam o raio de 8px do padrão, sem pílulas residuais.
- **Quem impõe:** o stylelint com `config/stylelint-tokens.config.cjs`
  (`scale-unlimited/declaration-strict-value`) acusa qualquer cor, raio, espaço ou fonte fora de
  `var(--token)`. Arquivo migrado fica em **zero** e não volta a subir (catraca por arquivo).

**Exceções da régua de tokens** (não são deriva; estão nomeadas na seção 6): `border-radius: 50%`
(círculo), `font-family` dentro de `@font-face`, `var()` dentro de `calc()`, valores em `em`,
`clamp()` ou acima de 2rem na escala de texto, `color-mix()` só de `var()`/`currentColor`, e
espaços acima de 1,5rem, abaixo de 0,15rem ou sem passo perto na escala.

## 2. Regra do Dourado

**O ouro mostra o que o jogador conquistou. A tinta pessoal mostra o que ele selecionou ou pode
fazer.** Osso e obsidiana sustentam a leitura; as cores das Vias identificam a origem das
técnicas. **Rankings é a referência visual** — qualquer dúvida de tratamento se resolve olhando
como Rankings faz.

Onde o ouro fica, e só aí:

- **Rank ou liga alcançada:** selo com a cor própria do rank/liga e um **filete simples de ouro**
  na moldura de conquista. Liga futura: contorno neutro e requisito legível.
- **Posição pessoal:** só o ordinal dourado (**6º**), com o rótulo em texto normal; a linha
  inteira e as demais posições ficam neutras.
- **XP e progresso:** preenchimento da barra de XP em ouro e a linha contínua de marcos **só até
  o último marco concluído**; o trecho futuro vai em filete neutro.
- Acabamento único: um traço simples, **sem halo, sem pulsação, sem segunda borda, sem fundo
  metálico**. Em texto sobre papel claro, ouro é `--ouro-texto` (o `--ouro` é pra traço e
  preenchimento; `--ouro` como texto dá 2,8:1 e reprova no contraste).

Decisões fechadas (Astra, aplicadas pela mesa em 24/12):

- **D-OURO.01:** moldura de conquista **só na liga atual** do jogador, mesmo navegando por
  outras ligas (as anteriores podem ter marca de conclusão).
- **D-OURO.02:** linha de marcos dourada **só até o último concluído** — avanço parcial é da
  barra de XP, não da linha.
- **D-OURO.03:** a **cor própria de cada rank fica dentro do selo**; o filete dourado é quem
  identifica a conquista.
- **D-OURO.04:** tinta pessoal que se confunda com o ouro ganha **variante de acento
  distinguível nos controles** (validar nos dois fundos, papel e obsidiana).

E o resto:

- **Ação e seleção** (botão primário, aba ativa, item selecionado, botão Resgatar) usam a **tinta
  pessoal** — carmim por padrão — com rótulo, filete ou forma que identifique o estado mesmo sem
  cor. Ação secundária: contorno neutro. Nada de roxo ou azul fixo por tela.
- **Identidade:** a cor da Via fica **no símbolo e na identificação da técnica**, não banhando o
  painel. A arte de uma moeda, item ou emblema pode conter ouro — a cor termina no desenho:
  preço, saldo, oferta, raridade e botão de compra **não herdam** prestígio.
- **Foco de teclado:** o anel de foco do sistema fica, inclusive onde é dourado; ele some ao
  perder o foco. Nunca remover a indicação de teclado pra "limpar" a tela.
- **Teste de significado:** ao retirar o dourado, qual conquista deixa de ser reconhecível? Se a
  resposta for "nenhuma", o dourado sai. Se o elemento indica ação ou seleção, é tinta. Se só
  informa, é o tom de leitura do tema.

Vereditos por tela (a correção esperada): **Herói** — XP fica ouro; aba ativa e Resgatar viram
tinta; sai o roxo fixo dos controles. **Técnicas** — fora o banho roxo; cor da Via só no símbolo.
**Trilha de marcos** — linha dourada restaurada entre os marcos alcançados. **Recruta da Guilda**
— selo e moldura iguais aos de Rankings; ouro fora dos ícones auxiliares. **Amigos** — ouro fora
dos ícones sociais; tinta na ação principal. **Rankings** — preservar ordinal e moldura (é a
referência). **Loja** — fora azul e ouro fixos de navegação e comandos. **Diamantes** — fora o
contorno dourado da caixa e o botão ouro escuro; primário vira tinta; botões de pacotes
equivalentes com as mesmas medidas.

## 3. Texto de jogador

Texto que o jogador lê é texto de jogo, não de sistema. A "cara de IA" mora no texto mais do que
em qualquer outro lugar.

- **pt-BR limpo, sem jargão de motor:** nada de "motor", "o protagonista", "pistas do motor",
  "fica a cargo do motor" em texto visível. A máquina não aparece na ficção.
- **Sem estrangeirismo desnecessário:** "dungeon" → **masmorra**, "feedback" → opinião, "status"
  → situação, "bug" → defeito, "login" → acesso. Inglês em tela de jogador é defeito.
- **Vocabulário na língua do jogador** (decisão ARV5, vale pro jogo todo): "mod" → **bônus**,
  "CA" → **defesa**, "salvaguarda" → **resistência**, "Custo grátis (truque)" → **não gasta PE**,
  "(cresce no 5, 11 e 17)" → "fica mais forte nos níveis 5, 11 e 17", requisito de atributo por
  extenso ("pede Força 12"), nunca o id cru ("pede forca 12", "dano trovao").
- **Sem molde de LLM:** proibido o objetivo "Descubra o X e decida o destino do X", o rótulo de
  marco com "descoberto" grudado no fim da frase ("Quem toca o sino descoberto"), o plural de
  molde ("ponto(s)", "tentativa(s)") e o plural fixo ("{x} rodadas" com 1) — plural de verdade
  com `app.frases.plural` e `rotuloRunas`. Testar sempre com 0, 1 e 2.
- **Sem resíduo de sistema na tela:** nada de "(opcional)", "(mínimo 6 caracteres)", reticências
  "..." como enfeite, nem emoji no texto do servidor — símbolo é glifo ou ícone do próprio jogo.
- **Quem confere:** o **Vale** (estilo `RPGMultiverso`, 12 regras em `config/vale`) sobre os
  textos do jogador — `Emoji`, `MaquinaAparece` em texto de tela e `PluralDeTemplate` têm que
  ficar em **zero** — e o **LanguageTool** como apoio de gramática (regência, concordância). O
  extrator separa texto de tela de texto que só o narrador lê: prompt e bíblia do mestre não
  entram no lote.

## 4. UX das telas

- **Informação completa de uma vez:** nada de "ver mais", lista que abre, paginação em lotes ou
  filtro escondido. A tela mostra o que tem pra mostrar, com animação quando couber.
- **Nada de quadrado dentro de quadrado:** borda só no elemento folha; componente visual novo
  nasce plano (regra 10 da casa). Cartão dentro de cartão é defeito (`nested-cards`).
- **Parecer jogo, não formulário:** formulário plano, ação primária única e visível, secundária
  discreta; usar 100% do espaço com simetria e zero redundância (o mesmo dado não aparece duas
  vezes na mesma tela).
- **Leitura:** título sem palavra órfã na última linha (`text-wrap: balance` em títulos curtos,
  `pretty` em parágrafos); hierarquia de títulos sem inversão visível (título de tela maior que
  o de seção, que é maior que o de cartão); entrelinha ≥ 1,3 em texto corrido; medidas de leitura
  da F4g (narração e objetivo da cena na largura da caixa, entrelinha 1,65, cartão 269; Diário 1,6;
  lore 68ch/1,55).
- **Contraste WCAG AA:** 4,5:1 pra texto comum e 3:1 pra texto grande e sinais gráficos
  essenciais, medido sobre o fundo real, nos dois temas.
- **Interação:** foco nunca muda margem nem tamanho (foco é `outline` ou `box-shadow`); alvos de
  toque de pelo menos 44×44px; seleção se distingue também sem cor.
- **Sem brilho de agência:** seleção por **filete carmim**, sem halo dourado; ponto "ao vivo"
  aceso **sem pulsar**; mola/elástico **só na cerimônia** (decisão F4e).
- **Anti-spoiler:** o pré-jogo não entrega o jogo — título de missão não nomeia o chefe, detalhe
  não revela chefe final, objetivo não descoberto aparece só como **"Por descobrir."** (sem
  total nem contagem).
- **Tela nova já nasce polida e responsiva**, e toda mudança visual se prova com **prints antes
  e depois em 360×640, 412×892 e 1366×768** (desktop), com diferença visual zero ou explicada no
  PR. Uma largura não compensa a outra.
- **Peso:** primeira tela ≤ 240 KB; CSS novo troca valor por token, não cresce a folha.

## 5. Verificação obrigatória antes de pedir publicação

Nada vai pra mesa sem esta lista rodada **no arquivo que você tocou**:

1. **Testes focados** do que mudou, verdes — e nunca enfraquecer um teste pra passar: corrige-se
   a causa.
2. **`ruff`** limpo.
3. **`python scripts/catraca.py`** limpo — o job `lint` do CI é ruff **+ catraca** (complexidade
   C901: função nova ≤ 12; as que já passam têm teto em `docs/catraca.json` e não podem piorar;
   erros de mypy por arquivo no motor só podem cair).
4. **Stylelint zerado no arquivo tocado** (config de tokens da seção 1) — arquivo migrado não
   volta a ter valor fora de token.
5. **Checadores de tela** do que foi tocado: `scripts/ux/checar-*.mjs` da tela/componente (ex.:
   `checar-rankings.mjs`, `checar-aventuras.mjs`, `checar-herois-tecnicas.mjs`).
6. **Prints A/B nas 3 telas** (seção 4) e, se mexeu em texto, **Vale** rodado (seção 3).
7. **CI 16/16 verde** antes do merge. A suíte completa roda **só no CI** — local é teste focado
   mais a vizinhança.

## 6. Exceções vigentes (desenho intencional — não "corrigir")

Estas fogem da régua geral **por decisão registrada**. Não são brecha pra imitar o padrão em
outro lugar:

- **Papel pautado FICA** — as listras do pergaminho (`repeating-stripes-gradient`) são a
  identidade do jogo (decisão F4f).
- **Faixa da cor do rank no topo da carta FICA** — é o código visual do rank (decisão F4f). O
  que a F4f protege é a **cor**; o acabamento do dourado segue a Regra do Dourado da seção 2.
- **Pontos da F4h** — falso positivo ou desenho intencional, fechados na auditoria: o botão de
  `.treino-acoes` quebra em 2 linhas por desenho; a `.carta-acao` quebra em vez de cortar (o
  clamp de 2 linhas é da `.carta-linha`, intencional e documentado); o contador da aba fica
  sobre o **ícone**, nunca sobre o rótulo.
- **Exceções da régua de tokens** — as listadas na seção 1 (50%, `@font-face`, `calc()` com
  `var()`, `em`/`clamp()`/acima de 2rem, `color-mix()` só de `var()`, espaços fora da escala).
- **Cores com dono (D1–D12)** — cores de Via, de rank, de raridade, do Diamante e afins não
  migram nem mudam sem decisão registrada; dentro da regra, a cor da Via fica no símbolo
  (seção 2) e a do rank dentro do selo (D-OURO.03).
- **Tampo e dado da mesa (S20/S21/D8)** — excluídos da migração de cor, nomeados no plano;
  decisão de cor deles segue pendente com o Erick. Não mexer até a decisão.
- **Anel de foco dourado do sistema** — preservado (seção 2).
- **Ouro dentro de arte** (moeda, item, emblema) — a cor é do desenho e termina nele (seção 2).

## 7. Fluxo de trabalho

- **Um PR por frente**, commits pequenos e frequentes — nunca um blocão no fim.
- **PR nasce com o documento da fase** (`docs/fases/fase-<nome>.md`) antes de codar, e o
  checkpoint do documento é atualizado a cada passo: ele é a fonte da verdade da frente.
- **Branch atualizada contra a main antes do push final** — um ciclo de CI por PR.
- **Divergência do plano se nomeia no corpo do PR**, nunca se esconde.
- **Nunca duas frentes nos mesmos arquivos** ao mesmo tempo.
- **Nada de publicar no padrão antigo "pra ajustar depois"** — ajuste depois é PR nova, e o
  padrão antigo nem entra.

## 8. PROIBIDO — o padrão antigo, item a item

- Hex, espaçamento, raio ou tamanho de fonte **literal** em CSS, fora de `var(--token)`.
- **Roxo ou azul fixo de enfeite** por tela (banho roxo nas Técnicas, roxo fixo nos controles do
  Herói, azul/ouro fixos na Loja).
- **Dourado em ícone auxiliar ou social**, em **botão de ação**, em **contorno de caixa** de
  oferta ou em qualquer elemento que não seja conquista/prestígio (seção 2).
- **Halo** de seleção, **pulsação** decorativa, segunda borda ou fundo metálico no dourado.
- Seleção por **brilho** em vez de filete; ponto "ao vivo" **pulsando**; **mola/elástico** fora
  da cerimônia.
- **Formulário com cara de formulário**; **quadrado dentro de quadrado**; painel solto sobre o
  fundo sem título, margem e fechamento.
- **"Ver mais"**, lista que abre, paginação em lotes, saldo ou dado **duplicado** na mesma tela.
- **Spoiler no pré-jogo:** título de missão nomeando o chefe, detalhe revelando chefe final,
  objetivo não descoberto mostrando conteúdo em vez de "Por descobrir.".
- **Texto em inglês** em tela de jogador ("dungeon", "feedback", "status", "Changelog").
- **Jargão de motor ou id cru** em texto visível ("motor", "o protagonista", "pede forca 12",
  "mod", "CA", "salvaguarda").
- **Molde de LLM:** "Descubra o X e decida o destino do X", rótulo "...descoberto", plural de
  molde "ponto(s)", plural fixo quebrado.
- **Emoji** no texto do servidor ou da tela; "(opcional)", "(mínimo 6 caracteres)", "..." de
  enfeite.
- **Foco que mexe no layout** (margem ou tamanho mudando no `:focus`/`:hover`).
- Texto em `--ouro` sobre papel claro (é `--ouro-texto`); contraste abaixo de 4,5:1.
- Cor nova fora da paleta, ou token novo criado por tela em vez de reusar o do jogo.
- **Publicar no padrão antigo** prometendo ajustar depois.

---

*Documento gerado pela mesa em 24/12/2026 a partir do plano da auditoria (cartão 108), da Regra
do Dourado da Astra e do roteiro de fecho da UX. Decisão nova que mudar qualquer regra aqui se
registra neste arquivo, com data e fonte — padrão que não está escrito não existe.*
