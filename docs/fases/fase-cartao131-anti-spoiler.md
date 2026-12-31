# Cartão 131 — anti-spoiler: nada de nomear/mostrar antes da revelação (brief da Sol, QA)

Branch `caju/cartao131-anti-spoiler` (conta 2). Sem PR (pedido do Caju). Relatório: `conta2-131-resultado.md`.

## Onde cada vazamento nascia

1. **Farol**
   - `app/missions.py` STARTER.objective (dado): "Maíra pôs nas suas mãos uma caixa lacrada" — vai à prévia
     (`/api/missoes` objetivo/resumo) e ao HUD ("Ativa:") antes da abertura.
   - `data/mapas/missao-farol-de-vespera.json` (dado): "Passar pelo Guardião" e "Decidir o destino da caixa" como
     `pendente` sem guarda — Diário e painel Missão desde o 1º turno; o "como" da caixa ia junto ao painel.
   - `app/engine/npcs.py::contexto_narrador` (motor): mandava o narrador chamar o ator só de `nomePublico`
     ("Guardião do Farol de Véspera") desde o 1º turno; os passos 3–4 do roteiro faziam o mesmo (dado).
   - `app/story_progresso.py::falta_do_marco` (motor): "identificar Guardião do Farol de Véspera (0/3 pistas)".
   - `app/escolhas.py::_aplicar_efeito` (motor, padrão de todas as missões): "<nome do chefe> vai chegar à luta
     com N PV a menos" logo no 1º turno.
   - Pista `lampada` e ponto `caixa` (dado): "Seguindo o Guardião", "A caixa de Maíra, vista de perto".
2. **Livro-caixa (Tico/Odete)** — `app/escolhas.py::registrar` e `linha_para_o_narrador` (motor, padrão das 18
   escolhas com `pessoas`): a linha "⚖️ Escolha: Tico, o aprendiz, implora… deixou o cofre aberto" saía na
   abertura e ELA apresentava Tico e Odete, liberando os chips (Ideias) e entregando o papel de Tico.
3. **Geada** — banner: já guardado desde o cartão 159 (`PINTURAS_GUARDADAS`); conferido contra a arte final.

## Passos

- [x] Levantamento e reprodução (sonda do payload público no 1º turno).
- [x] Correções na fonte (dados + motor).
- [x] Testes de regressão dos três casos.
- [x] Gates: JS, pytest da vizinhança, ruff, catraca, checadores de spoiler/anti-IA.
- [x] Push + relatório (PR #782 aberto pela mesa).

## CI vermelho do PR #782 (portão, 3.13, 3.12 grupo 2) — conta 2

- [x] Suíte inteira local na ponta do PR: caiu `test_investigacao_do_zero.py::test_investigar_pelo_mapa[livro-do-sal-*]`
  (2 casos). Teste vencido: esperava `escolhaAberta` logo após a abertura, que era justamente o vazamento (a linha
  "⚖️ Escolha" apresentava Tico e Odete). Agora o teste afirma que a escolha NÃO abre na abertura e faz a narração
  apresentar os dois antes de escolher. Código da correção intacto.
- [x] `test_carga.py` cai local também no commit-base (48f74806), antes do cartão: tempo da máquina, não regressão.
- [ ] Suíte inteira no merge com `ssh/main` (2e788cbc).
- [ ] Push na branch do PR + `conta2-131-ci-resultado.md`.
