# Fase — Caçada: classificar a falha de tela do CI (PR #341)

Frente B da conta 2. Worktree `rpg-cacada-pr341`, branch `caju/cacada-pr341-tela`, head `87b8509` (head do PR #341).

## Pergunta

O job "testes de tela" (Playwright) falhou 1× no CI do PR #341. A falha é **FLAKY**, **REAL-branch** ou **REAL-main**?

## Procedimento

Reprodução local do job `telas` de `.github/workflows/ci.yml`: servidor em modo falso
(`DATABASE_PATH=/tmp/rpg-ci.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=50`), sqlite apagado entre
rodadas, Playwright 1.63.0 + axe-core 4.14.1 em `/tmp/pw`, os 5 scripts em sequência, cada rodada com a sua
saída em `/tmp/telas-local/rodada<N>/`.

Diferença em relação ao CI: no CI um passo que falha interrompe os seguintes. Aqui os 5 scripts rodam sempre,
para a tabela ficar completa.

Os checks do PR não puderam ser lidos (o `gh` está sem login e a leitura pelo MCP do GitHub foi negada), então não
se sabe qual dos 5 passos falhou no CI.

## Checkpoint

- [x] Rodada 1 (branch, suíte completa)
- [x] Rodada 2 (branch, só o script que falhou)
- [x] Rodada na main limpa (3356093, suíte completa, mesmos 5 scripts)
- [ ] Rodada 3 (branch, suíte completa) — interrompida por restart do ambiente (o `/tmp` foi apagado junto)
- [x] Classificação

## Tabela rodada × script

| Rodada | checar-ci | duelo | termo-a1 | aventuras | herois-tecnicas |
|---|---|---|---|---|---|
| 1 — branch 87b8509 | ✅ 143s | ✅ 55s | ✅ 18s | ✅ 252s | ❌ 44s (2 falhas) |
| 2 — branch 87b8509 (só herois) | — | — | — | — | ✅ rc=0 |
| main limpa 3356093 | ❌ 237s | ✅ 34s | ✅ 26s | ❌ 182s | ✅ 29s |

## A falha da rodada 1 (branch)

`checar-herois-tecnicas`, nos dois tamanhos de celular (360×640 e 412×892):

```
FALHA 360x640: cartão do herói inteiro na tela, com classe, nível, vida e XP
({"dentro":true,"classe":false,"vida":false,"xp":false,"nivel":true})
FALHA 412x892: (idem)
```

O cartão está na tela e o nível aparece; classe, vida e XP não foram encontrados no instante da
medição — assinatura de corrida de renderização sob carga, não de conteúdo errado (no desktop a
mesma rodada passou, e o script inteiro passou na rodada 2, no mesmo head).

## A rodada na main limpa

Na main intocada (3356093), o `checar-herois-tecnicas` PASSOU (29s) — e quem falhou foi outra
gente: `checar-ci` ("#lobby aparece" em 375-light e 375-dark) e `checar-aventuras`, da mesma
família de sintoma (elemento/texto ainda não presente na hora da medição). Ou seja: a suíte de
tela oscila nesta VM (1,5 CPU compartilhada) em scripts diferentes a cada rodada, inclusive sem
nenhuma branch envolvida.

## Classificação final

**FLAKY (ambiente/tempo), não é bug da branch nem da main.**

Evidência: (1) o script que falhou passa na repetição no mesmo head da branch; (2) o mesmo script
passa na main limpa; (3) a main limpa falha em OUTROS scripts da mesma suíte, com o mesmo tipo de
sintoma. Nada a corrigir no código do #341 por esta falha. Recomendação pra mesa: mergear o #341
pela ordem do comboio normalmente; se o job de tela do CI voltar a falhar num único script, re-rodar
o job antes de investigar código.

Observação: os logs crus das rodadas viviam em `/tmp/telas-local/` e foram apagados pelo restart do
ambiente em 21/12 ~11:43; os resultados acima foram registrados a partir das leituras feitas antes
do restart. A rodada 3 da branch estava em andamento quando o ambiente reiniciou.
