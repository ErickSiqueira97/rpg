# Cartão 365 — Nota 91 · Missões: primeira missão, cadeados e marcos

Branch `caju/cartao365-missoes` (base `main` bab9e360). Fonte: `plano-nota-91-30-12.md`, frente Missões; auditoria
`auditoria-108-rodada-nova-30-12.md` (R17, R24).

## Checkpoint (fonte da verdade)

| # | Item | Estado |
|---|------|--------|
| 2 | Cadeado diz o motivo verdadeiro | feito |
| 1 | 1ª missão 12–15 turnos, chefe não cai num golpe | a fazer |
| 3 | Marco só quando a ação acontece | a fazer |
| 4 | Painel de NPCs fiel à cena | a fazer |
| 5 | 3 saídas da Prova 3 como botões | a fazer |
| 6 | Objetivos da Prova em ordem | a fazer |

## Notas por item

### Item 2 — cadeado com o motivo verdadeiro
- Causa raiz: `rpgCarrossel.carta` e `blocoDaTrava` (Aventuras) punham sempre o rank como título do cadeado
  (`textoDaTrava`: "Liberada no rank E"), mesmo quando o servidor (`guilda.acesso`) trancou por outro motivo
  ("concluir a primeira missão", "fazer a Prova da Guilda"). O herói no rank E lia rank E como bloqueio.
- Correção no componente compartilhado: `motivoDaTrava` (static/carrossel.js). O rank só é título quando
  `faltam` traz "chegar ao rank X" (a única forma do servidor dizer que o rank é a trava), e essa linha some da
  lista para não se repetir; nos outros casos o título é o primeiro motivo. Vale para missões, sagas, campanhas
  e a janela de Detalhes.
- Testes: `tests/js/carrossel-carta.test.mjs` (caso novo + o fixture do primeiro teste trocado pela combinação
  real do servidor), `tests/js/campanha-bloqueio.test.mjs`.
