# Fase — Bambu: jargão do motor fora do que o jogador lê (conta 3, 24/12/2026)

Plano de Correção do Bambu, item 16 do consolidado / E5 do plano (o #482 limpou as telas; o reteste jogado de
24/12, 13:07–13:35, reproduziu o jargão). Branch `caju/bambu-jargao-motor`, base `bdb10ab7`. Sem push, sem PR:
a mesa publica. O detalhe com fontes e provas estava no `RESUMO.md` do commit `5fbfbb16`; no rebase sobre a main
(25/12) o `RESUMO.md` da raiz ficou com a versão da main, e esta fase vive só neste documento.

## Checkpoint

- [x] 1. Evidência extraída dos relatórios do Bambu (22/12 a 24/12). O relatório do reteste de 24/12 não está em disco
      (só citado nos prompts das frentes); a lista sai dos relatórios que existem.
- [x] 2. Varredura do código pelos termos e pelas fontes (prosa do narrador, linhas do motor, tutorial, dicas de marco,
      roteiro da Prova, campos de tela das missões, cliente).
- [x] 3. Testes focados escritos antes: 13 de 15 falhavam na base.
- [x] 4. Correção na fonte, em 4 commits (`b4faedea`, `e5558964`, `afe7d183`, `7fd9b2b6`) + testes (`b39b7cbd`).
- [x] 5. Verificação: 15/15 focados; vizinhança 746 + 727 verdes; `ruff check .` limpo; `catraca.py` exit 0.
- [x] 6. RESUMO e este documento.
- [x] 7. Correção do CI do #526 (25/12): rebase sobre `ssh/main` (`d190b0b0`). A regra nova do prompt estourava
      `test_h_custo_de_recuperacao_nao_cresce_com_a_campanha[300]` (2858 > 2800; a main dá 2799). Redação do
      `SYSTEM_PROMPT` enxugada: 2858 → 2780, teste e teto intactos. Relatório em `jargao-custo-fix-resultado.md`.

## Divergência do plano

Nenhuma de mecânica. A regra nova do prompt do narrador e a limpeza da prosa são texto; nenhum número, teste ou
regra de jogo mudou.

Passo 7: para caber no teto, frases antigas do prompt da main também ficaram mais curtas (mesmo sentido), e as seis
menções a "motor" saíram dele. A proibição ficou dentro da regra do RESULTADO_TRAVADO.
