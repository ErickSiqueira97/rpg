# Contrato dos mapas (saga e missão)

Os dois mapas usam **o mesmo formato** e **o mesmo renderizador** (`static/mapa.js`, `window.rpgMapa`). O mapa responde a três perguntas: **onde eu estou? onde fica? o que falta fazer?**

## Formato

```js
{
  id: "saga-1" | "missao-<roteiroId>",
  titulo, tipo: "saga" | "missao", lugar,
  coord: { largura: 1000, altura: 700 },   // espaço lógico; o renderizador escala
  fundo: "/static/art/mapa.svg?v=2" | "/static/art/mapa-local.svg?v=2", // carta gravada (saga) ou papel da missão
  letreiros: [{ texto, x, y, estilo: "titulo" | "subtitulo" | "mar" | "terra" | "escala", rot? }], // textos da gravura, na fonte da página
  nos: [{
    id, tipo: "ato" | "local" | "objetivo" | "jogador" | "portal",
                             // portal: evento sazonal no ar (app/mapas.portal_do_evento, docs/fases/fase-sistema-eventos.md);
                             // acao abrirMissao, campo extra "evento" com o id; some quando o evento sai do ar
    titulo, subtitulo /* o LUGAR */, x, y,
    estado: "concluido" | "disponivel" | "atual" | "pendente" | "bloqueado" | "em_breve",
    icone, progresso: { atual, total } | null,
    objetivos: [{ id, titulo, estado: "pendente" | "em_andamento" | "concluido" | "bloqueado" }],
    acao: { tipo: "abrirAto" | "abrirMissao" | "focar" | "detalhe" | "irPara", id, texto? } | null,
                             // irPara: ponto da missão já visitado; texto = a ação "Volto para ..." que o botão envia
    rotuloEstado,            // o estado em texto no cartão: "Disponível", "Em andamento", "Concluído", "Bloqueado"...
    requisito,               // o que falta para abrir ("Conclua o Ato I"), ou ""
    visitado,                // missão: a partida, onde um objetivo foi cumprido e onde o herói está
    npcs: [{ nome, papel }], // missão: quem está naquele ponto
    itens: [nome]            // missão: objetos de história largados ali
  }],
  resumo,                    // estado geral para o leitor de tela ("1 de 6 atos disponível")
  arestas: [{ de, para, tipo: "progresso" | "portal" | "pista" | "consequencia", estado: "aberta" | "fechada" | "rumor" }],
  leyenda: [{ estado, rotulo }]
}
```

## Regras

- **O estado vem do servidor.**
  - Atos: `app/sagas.py::publica`.
  - Objetivos da missão: `progressoConclusao` do mundo.

  O navegador só desenha.
- **Campos obrigatórios:** `subtitulo` existe em todo nó `ato`, `local` e `objetivo`, e `objetivos` em todo nó jogável. O progresso vem como `{atual, total}`.
- **Segredos:**
  - Nós com `segredo: true` são retirados em `app/mapas.py::_filtrar_segredos`, e o campo não chega ao navegador.
  - Ato fechado não mostra os seus objetivos.
  - Lugar sob a névoa se chama "Terra incógnita 1", "Terra incógnita 2"... no nome acessível; na carta, o marco tracejado com o número (sem rótulo); na lista em texto, um item só ("5 regiões ainda inexploradas").
  - "Você está aqui" (estado `atual`, anel dourado) só aparece com aventura aberta do herói escolhido; sem ela, sai da legenda. Na missão, o nó `jogador` tem o mesmo x, y do ponto do local atual.
  - Nada da bíblia do mestre entra no mapa: mitologia, revelações, segredos de NPC.
  - Os letreiros da gravura só nomeiam o que o jogador já conhece (título, mar, região, escala).
- **Dados:** as posições ficam em `data/mapas/`:
  - `saga-1.json`: atos e os 8 lugares, em teia de costura;
  - `missao-<roteiroId>.json`: a entrada e cada marco no seu lugar. Campo opcional `apelidos` em cada
    ponto: palavras que também levam até ele ("cais", "doca"). O nome do lugar da entrada é o `titulo`;
    o dos objetivos, o `subtitulo` (app/mapas.py, `pontos_da_missao`).
  - Campo opcional `revelacao` no mapa da missão: `{marco, fundo, clareira: {x, y, raio}}`. Quando o `marco` é
    cumprido (não pulado) no `progressoConclusao`, o mapa sai com esse `fundo` no lugar do normal e, havendo véu,
    `nevoa.clareiras` traz a clareira (a névoa se abre ali, `static/mapa.js`). Antes disso, nada dele sai para o
    navegador. Uso: a mesa do Krampus troca a arte "sem ele" pela "com ele" em `krampusSuperado`
    (`app/mapas.py::revelacao_ativa`). O `coord` pode ter outra altura que 700 quando a arte pede: a carta segue
    a proporção do `coord` (o Krampus é 1000×563, a proporção da arte, sem corte nem preenchimento).
  - No mundo, `locaisVisitados` guarda os pontos onde o herói já esteve; voltar a um deles troca a cena
    no motor (`mover_por_texto`).

  `validar_mapas()` garante que todo ato e todo marco de missão tem posição.

## Onde aparece

Uma entrada de mapa por tela.

| Tela | Fonte | Elemento |
| --- | --- | --- |
| Lobby, aba Saga | `/api/campanhas` (`saga.mapa`) | `#saga-mapa`, dentro do card da saga; substitui a lista de atos |
| Missão em andamento | estado da missão (`mundo.mapa`) | `#missao-mapa`, no painel; substitui a lista de marcos |
| Preparação de missão | `/api/missoes` (`mapa`, `mapaId`, `pos`, `objetivos`) | `#prep-mapa`, miniatura somente leitura |

Os campos novos são opcionais: sem `mapa`, a tela mostra a lista de sempre.

## Como o estado aparece

O estado nunca é mostrado só pela cor: cada um tem forma própria e o texto vem junto no `aria-label`, no painel e na lista.

| Estado | Forma |
| --- | --- |
| Concluído | anel fechado com selo |
| Disponível | círculo cheio em ouro |
| Atual | anel dourado pulsando, parado com movimento reduzido ("Você está aqui") |
| Pendente | círculo vazado |
| Bloqueado | losango tracejado |
| Em breve | ponto com reticências |

| Aresta | Traço |
| --- | --- |
| Aberta | sólida |
| Fechada | tracejada |
| Rumor | pontilhada em violeta |
