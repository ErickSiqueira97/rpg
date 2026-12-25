# Fase — Voz dos Objetivos, Lote 1

Ordem do Erick (25/12): "Coloca todo mundo finalizando o anti ia". Item 5 do "o que sobrou" da re-auditoria de
25/12: o texto roteirizado das missões segue em molde ("o protagonista", "Descubra X e decida o destino do Y").
Branch `caju/voz-objetivos-lote1`, criada da main `fbc2d085`. A mesa publica (sem push nem PR daqui).

## Escopo

- Inventário completo dos moldes nos módulos de missão (régua dos lotes):
  `~/workspace/orquestracao-claude/voz-objetivos-inventario.md`.
- Lote 1 = os 6 módulos de maior massa: `saga_retrato`, `missoes_topo`, `saga_eras`, `saga_mestres`,
  `saga_avesso`, `saga_fendas` (328 de 951 ocorrências, 34%).
- Muda só texto: o `objective` de cada ato/missão e os beats do meio que carregam molde ("o protagonista",
  "(NPC com segredo)", "fica a cargo do motor"). Ids, marcos, marcas, atores, pistas, gatilhos, recompensas,
  `abertura`, Bíblia e beat final ficam byte a byte iguais.

## Divergências do plano (nomeadas)

1. **Beats do meio entram no lote.** O brief fala em "texto de objetivo", mas as 209 ocorrências de "o
   protagonista" que ele cita não estão no objetivo: estão no roteiro do narrador (o F2c já limpou a tela).
   A decisão F2c de 23/12 dizia "o roteiro do narrador não muda". Este lote muda os beats do meio dos 6 módulos,
   porque é aí que o molde mora e nenhuma lógica os lê. O teste que segura o F2c (`sagas.py` ATO_1) não é tocado.
2. **Beat final fica.** `app/desfecho.py::opcoes_do_roteiro` lê o beat final e monta os botões de escolha do
   desfecho. Reescrever esse beat muda os botões. Trava registrada; a mesa decide.
3. **Marcos e `abertura` ficam.** Marco é lido por `desfecho._objeto_do_rotulo`, `validar_historias` e `mapas`;
   a `abertura` é ordem ao narrador repetida em 117 atos (lote próprio, regra central).

## Checkpoint

- [x] Inventário salvo (`voz-objetivos-inventario.md`).
- [x] `saga_retrato.py` — 6 objetivos + 8 beats do meio (o protagonista 8→0 no meio; NPC com segredo 5→0; fica a cargo do motor 5→0)
- [x] `missoes_topo.py` — 9 objetivos ("Descobrir…, … e decidir o destino de…" sai) + 20 beats do meio (o protagonista 11→0 no meio; NPC com segredo 9→0)
- [x] `saga_eras.py` — 6 objetivos + 10 beats do meio (o protagonista 8→0 no meio; NPC com segredo 5→0). "Eco do Protagonista" é nome próprio de inimigo (id, marco, marca, teste F2c) e fica
- [x] `saga_mestres.py` — 6 objetivos + 11 beats do meio (o protagonista 7→0 no meio; NPC com segredo 5→0)
- [x] `saga_avesso.py` — 6 objetivos + 11 beats do meio (o protagonista 8→0 no meio; NPC com segredo 5→0)
- [x] `saga_fendas.py` — 6 objetivos + 9 beats do meio (o protagonista 6→0 no meio; NPC com segredo 5→0)
- [x] Verificação: impressão digital IGUAL (só objetivo e beats do meio mudaram); ruff limpo; catraca exit 0
  (54 acima de 12, igual à base; mypy 0); Vale (estilo `scripts/anti-ia/vale`) nos 39 objetivos + beats do meio:
  antes 37 erros/47 avisos, depois 0 (1 falso positivo "ia estar" reescrito); pytest vizinhança 290 passaram;
  varredura (65 arquivos que leem SAGAS/CATALOG/desfecho/módulos do lote) 2505 passaram.
  Contagens no lote: "o protagonista" 182→135 (beats do meio 48→1, o 1 é o nome "Eco do Protagonista");
  "decida o destino" 30→0; "Descubra… e decida" 25→0; "(NPC com segredo)" 34→0; "fica a cargo do motor" 5→0.
  Massa do Vale removida: 116 de 951 (12%); os outros 212 do lote estão nas travas (beat final, abertura, marcos, Bíblia).
- [x] Relatório (`~/workspace/orquestracao-claude/voz-objetivos-lote1-resultado.md`)
