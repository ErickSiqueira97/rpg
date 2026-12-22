# Fase — Fundo sólido da janela de detalhes (lapidação visual, 22/12)

Achado da conferência de produção de 22/12 02:27 (desktop): o diálogo de detalhes da mesa
em Aventuras (conferido na mesa do Krampus) apareceu **semitransparente** — os cartões da
lista atrás dele transparecendo pelo painel, com títulos de outras aventuras visíveis por
trás do texto. Achado menor no mesmo print: o painel do sininho aberto cobre parte da aba
"Todas" de Aventuras.

## Diagnóstico (provado, não estimado)

- A janela `#aventura-janela` **não declara fundo próprio**: o bloco de estilo dela
  (`static/aventuras.js`, `ESTILO`) só dá tamanho, posição e animação. O fundo sólido vem
  emprestado da regra compartilhada `dialog.perfil` (`static/gravura.css`), e a cor do
  `::backdrop` também.
- Medido no código atual (servidor local, Playwright): com tudo carregado certo, o fundo
  computado é sólido nos dois temas — `rgb(238, 226, 198)` no claro e `rgb(36, 27, 18)` no
  escuro, opacidade 1. Ou seja: o defeito não é o valor do fundo; é a janela **depender** dele.
- Reprodução do sintoma: injetando `dialog.perfil { background: transparent }` (o que
  qualquer divergência da regra compartilhada faz — ex.: `gravura.css` velho/divergente no
  cache, modo de falha já provado neste projeto no #388), o fundo computado da janela vira
  `rgba(0, 0, 0, 0)` e o print fica igual ao da conferência: texto da janela sobre os
  cartões da lista, títulos de outras aventuras legíveis por trás. A regra emprestada tem
  especificidade maior que a regra-base `dialog` do `styles.css`, então nem a base salva.
- Varredura dos diálogos principais: sofrem do mesmo empréstimo (regra própria sem fundo,
  fundo vindo de `dialog.perfil`) a **Loja** (`#loja-dialog`, classes `perfil loja`; a regra
  própria em `static/mesa/mesa.css` também não declara fundo) e as **confirmações**
  (`dialog.confirmar`, incl. o termo). Declaram fundo próprio e estão sólidos por construção:
  ficha (`#ficha-dialog`), folha de baixo (`dialog.folha-baixo`), folha de técnicas
  (`dialog.tec-folha`), pós-partida (`dialog.pp`) e os diálogos de Rankings (`dialog.rk-*`).

## Correção (só legibilidade; sem mudar layout nem comportamento)

1. `static/aventuras.js` (`ESTILO`): a janela declara o próprio fundo —
   `background-color: var(--papel); background-image: var(--grao); color: var(--tinta)` —
   e o próprio `::backdrop` (`rgb(27 18 10 / 65%)`, a cor que já vinha do `dialog.perfil`).
   Como o seletor é por id, nenhuma regra compartilhada tira o fundo dela de novo.
   Sobe a versão do módulo: `aventuras.js?v=4` → `?v=5` em `static/app.js`.
2. `static/mesa/mesa.css`: a regra-base `dialog.loja` declara o próprio fundo, nos mesmos
   termos (com as reservas que o arquivo já usa). Sobe `mesa.css?v=22` → `?v=23` em
   `static/index.html`.
3. Confirmações/termo: nomeados, sem mudança neste PR — a regra própria e a emprestada
   moram no mesmo arquivo (`gravura.css`), sem a divergência entre arquivos que atinge a
   janela e a Loja (cada uma com folha de estilo própria, carregada tarde e versionada à
   parte).

## Sininho — veredito

Medido no desktop (1366×768): o painel é `position: fixed; top: 3.25rem; right: 0.5rem`
(`static/ux.css`), ancorado logo abaixo da barra do topo, e fecha ao clicar fora
(conferido: o `<details>` fecha). Cobrir a linha de abas enquanto aberto é o comportamento
normal de um painel suspenso — some ao fechar/clicar fora. **Sem correção**: mexer na âncora
não é lapidação, é outro desenho. O checador desta fase trava as duas propriedades (âncora
abaixo do topo e fecha ao clicar fora) para o comportamento não regredir em silêncio.

## Verificação

- `scripts/ux/checar-dialogo-fundo.mjs` (novo): nos 3 tamanhos (360×640, 412×892,
  1366×768) e nos 2 temas, confere o fundo sólido (alfa 1) da janela de detalhes e da Loja,
  **também com a regra compartilhada neutralizada** (a simulação que reproduz o sintoma),
  a âncora e o fecha-ao-clicar-fora do sininho, e guarda as capturas.
- `scripts/ux/checar-aventuras.mjs` (a tela dona da janela) e a suíte JS da casa.

## Checkpoint

- [x] Diagnóstico com reprodução do sintoma (sondas locais, 22/12).
- [ ] Correção aplicada (janela + Loja).
- [ ] Checador novo verde nos 3 tamanhos × 2 temas; checar-aventuras verde.
- [ ] PR aberto e operação registrada na fila de publicação.
