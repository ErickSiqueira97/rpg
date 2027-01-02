# Fase 439, item 3: dieta de turnos do narrador (Sasa, 02/01/2027)

Branch `caju/cartao439-dieta` (worktree `wt-sasa-439dieta`), base main `9843f07a`. Sem PR nesta sessão: a mesa abre.
Esta frente é só a dieta. Cache (`caju/cartao439-cache-narrador`) e provedores (`caju/cartao439-provedores`) NÃO entram aqui.
Ordem para empilhar os PRs: cache → provedores → dieta. Relatório: `comentarios/439-sasa-dieta-20270102.md`.

## Mapa (passo 1)

- Prompt do turno: `narrator._montar_contexto` / `_mensagens_unicas` → `story.assemble_context`, na ordem: sistema →
  ROTEIRO → FICHA → MEMÓRIA DA SAGA → MUNDO E NPCS (`format_world`, a verdade do motor) → MEMÓRIA ESTRUTURADA
  (`narrator._bloco_de_memoria`: Diário da Guilda + fama + `memory.recuperar`, com as seções do ECHO) → histórico → ação.
- Redundância medida no replay (`scripts/medir_tokens.py`): a MEMÓRIA ESTRUTURADA repete, palavra por palavra,
  textos que o MUNDO já traz: as pistas (no Diário, "- Pistas:", e nos eventos "🔎 Pista: …") e os objetos
  ("ESTADO ATUAL DE OBJETOS").
- Teto de saída hoje: `teto_narracao` (NARRADOR_MAX_SAIDA=400, igual em todo turno; `curta` também 400), `teto_unica`
  (2×400+200=1000), reescrita sem teto próprio (NARRATOR_MAX_OUTPUT_TOKENS=700) e árbitro JSON com 1024.
- Slot: `LiteLLMGateway._ordenar` → `FilaProvedores.ordenar`. Sai quem está em pausa, ocupado ou sem folga; o resto
  segue o rodízio (fração do dia gasta ÷ peso), com os lentos por último. O motivo do turno
  (`roteamento.motivo_de_cena`) só escolhe a rota (`simples` = Groq 20b primeiro; `free` = a cadeia inteira). O clímax
  ia pelo rodízio puro: **não** escalonava.
- Turnos bons/dia por slot: estão no contador do dia no banco (`chamadas`, `sucessos`… por slot). A fila só lia
  `chamadas`.

## Passos

- [x] 1. Mapa (acima)
- [x] 2. Poda (`dieta_turno.podar_memoria`, em `narrator._bloco_de_memoria`; NARRADOR_PODA_ECHO)
- [x] 3. Teto por tipo de turno: comum 320 (e pede 1 a 2 parágrafos), cena 400, clímax 400, fechamento 560. Na
  única, 2×teto+200. A reescrita usa o teto do tipo.
- [x] 4. Escalonamento: no clímax e no fechamento, `ordenar(importante=True)` põe primeiro o slot com a melhor
  qualidade do dia, (bons+1)/(chamadas+2), tirada do contador do painel (`carregar_bons`). O comum e a cena seguem o
  rodízio. NARRADOR_ESCALONAR.
- [x] 5. `tests/test_cartao439_dieta.py` (17 testes) + `scripts/medir_dieta.py` (antes×depois no mesmo estado)
- [x] 6. Gates: ruff ok; catraca ok; vizinhança 1.512 passaram / 102 pulados. Pilha cache+provedores+dieta
  (árvore exportada, sem worktree): ruff, catraca ok; vizinhança 1.539 passaram / 102 pulados. Relatório escrito.

## Estado

Push feito a cada passo (`ssh`, deploy key). Nada pendente nesta frente além da abertura do PR pela mesa.
