# Fase: cartão 450 — fechamento em grupo de missão gerada/campanha não reconcilia o objetivo nem paga

Branch `caju/cartao450-fechamento-grupo` (Sasa), base `c7fee610` (main de 02/01). Recorrência da família 398.
Sem PR aberto por esta frente: a mesa abre e mergeia (ordem do brief).

## O caso (trio QA, 02/01)

Resgate e Relicário em trio (e antes Noite II do Resgate da Ré, Contenção, Cicatriz Ato II): os sucessos de
perícia não fecham o passo, a missão nunca chega à decisão e a anfitriã encerra para todos, sem decisão e sem
recompensa. Solo fecha; missões autorais em grupo fecham.

## Causa raiz

- A rodada da mesa reconcilia os marcos uma vez, sobre o **mundo comum** (`validate_narrator_patch` em
  `app/grupo_narracao.py`). O lugar é de cada herói (`local` está em `VITAIS`): o mundo comum não tem `local`.
- Toda reconciliação que depende de onde o herói está lê `world["local"]`: o crédito `local_alcancado` do
  importador (`credita_chegada`) e o "marco do lugar onde o herói está" de `desfecho.marco_da_acao`, que decide
  qual marco o sucesso do turno cumpre quando a ação não cita o marco.
- No solo o mundo é o do herói e tudo fecha. Na mesa, o herói no ponto do marco fica 0/1 para sempre: 3 das 4
  missões do importador têm um passo `local_alcancado`. É o caminho que só a missão gerada (molde do importador)
  usa, e o marco do lugar pega também a campanha.

Reprodução: `tests/test_cartao450_fechamento_grupo.py` (Caverna dos Cogumelos: "Vou até a Primeira câmara da
gruta" fecha `bocaDaGruta` no solo e deixava 0/1 no trio).

## Correção (mecanismo compartilhado)

- `app/engine/objetos.cenas_dos_herois(world)`: o lugar de quem joga. No solo, o `local`; no mundo comum da mesa,
  o de cada herói. `credita_chegada` e `marco_da_acao` leem por ela: solo e mesa pelo mesmo caminho.
- Verificador: `app.caminho_de_avanco.conferir` (catálogo, cartão 395/409) joga cada marco `local_alcancado`
  também no mundo comum da mesa, com o herói no ponto: a missão nova nasce sem o padrão.

## Checkpoint

- [ ] Teste de reprodução falhando no código atual
- [ ] Correção no mecanismo compartilhado
- [ ] Verificador do catálogo
- [ ] Gates: grupo + vizinhança (398/406/442), ruff, catraca
- [ ] Push da branch, relatório em comentarios/
