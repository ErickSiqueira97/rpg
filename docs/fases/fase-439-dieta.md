# Fase 439, item 3: dieta de turnos do narrador (Sasa, 02/01/2027)

Branch `caju/cartao439-dieta` (worktree `wt-sasa-439dieta`), base main `9843f07a`. Sem PR nesta sessão: a mesa abre.
Frente só da dieta. Cache (`caju/cartao439-cache-narrador`) e provedores (`caju/cartao439-provedores`) NÃO entram aqui.
Ordem de empilhar os PRs: cache → provedores → dieta.

## Mapa (passo 1)

- Prompt do turno: `narrator._montar_contexto` / `_mensagens_unicas` → `story.assemble_context`: sistema → ROTEIRO →
  FICHA → MEMÓRIA DA SAGA → MUNDO E NPCS (`format_world`, verdade do motor) → MEMÓRIA ESTRUTURADA
  (`narrator._bloco_de_memoria`: Diário da Guilda + fama + `memory.recuperar`, com as seções do ECHO) → histórico → ação.
- Redundância medida no replay (`scripts/medir_tokens.py`): a MEMÓRIA ESTRUTURADA repete textos que o MUNDO já
  traz verbatim: as pistas (Diário "- Pistas:" e eventos "🔎 Pista: …") e os objetos ("ESTADO ATUAL DE OBJETOS").
- Teto de saída hoje: `teto_narracao` (NARRADOR_MAX_SAIDA=400, igual em todo turno; `curta` 400), `teto_unica`
  (2×400+200=1000), reescrita sem teto (NARRATOR_MAX_OUTPUT_TOKENS=700), árbitro JSON 1024.
- Slot: `LiteLLMGateway._ordenar` → `FilaProvedores.ordenar`: fora quem está em pausa/ocupado/sem folga; o resto pelo
  rodízio (fração do dia gasta ÷ peso), lentos por último. O motivo do turno (`roteamento.motivo_de_cena`) só escolhe a
  rota (`simples` = Groq 20b primeiro; `free` = cadeia inteira). Clímax vai no rodízio puro: **não** escalona.
- Turnos bons/dia por slot: contador do dia no banco (`chamadas`, `sucessos`… por slot); a fila só lia `chamadas`.

## Passos

- [x] 1. Mapa (acima)
- [ ] 2. Poda do redundante com o ECHO (memória estruturada × mundo do motor)
- [ ] 3. Teto de saída por tipo de turno (comum, cena, clímax, fechamento)
- [ ] 4. Escalonamento por importância (clímax/fechamento → melhor slot por turnos bons/dia)
- [ ] 5. Testes + medição antes×depois
- [ ] 6. Gates (ruff, catraca, vizinhança) e relatório
