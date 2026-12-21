# Modo único de dificuldade

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/modo-unico`, base `main` `8138744`.

## Decisão do Erick (20/12/2026)

Acaba o seletor de dificuldade. Fica um modo só, com as regras que eram do Implacável: o herói caído segue sendo
atacado no chão e o chefe tem iniciativa. Some o bônus de +50% de XP: a missão e a saga pagam o valor base.

## Pré-checagem confirmada no código

| Pergunta | Resposta |
|---|---|
| A mecânica do caído existe? | Sim. `_inimigos_no_caido` (`app/engine/acao_vida.py`), chamada no teste contra a morte e em `_sem_poder_agir` (`app/engine/resolve.py`), só com `implacavel(world)`. |
| A iniciativa do chefe existe? | Sim, e já é incondicional: `depois_da_tentativa` e `_puxa_a_luta` (`app/engine/chefe.py`) não leem a dificuldade. |
| Onde o bônus pagava? | `xp_da_missao`, em dois lugares: conclusão (`app/turno_etapas.py`) e guardião (`app/poderes_mundo.py`). |
| Quem gravava a dificuldade? | Só `POST /api/sagas` (missão, contrato e ato de saga). A campanha em grupo e a mesa nunca gravaram. |
| Treino e Arena | Outra "dificuldade" (`aprendiz`, `padrao`, `mestre`). Fora de escopo, intocada. |

**Declaração para o corpo do PR:** a mecânica do chefe atacando o caído já existia, condicionada ao Implacável; este
PR a torna a regra única.

## Exceções mantidas (são do modo de jogo, não da dificuldade)

- **Duelo (PvP):** já era exceção. O oponente é outro jogador, com turno próprio; o motor não ataca por ele.
- **Campanha em grupo e mesa:** nunca tiveram seletor, então nunca tiveram a regra; seguem iguais (os inimigos não
  recuam e o caído não é golpeado no chão). Aplicar agora quebraria a mesa: `_devolver` (`app/grupo_comum.py`) copia
  `derrota` e `objetivoStatus` do herói para o mundo comum, e a 3ª falha de **um** herói encerra a missão de **todos**.
  Numa simulação de 4 sementes, com a regra ligada, a mesa caiu em 1 ou 2 rodadas nas 4; sem ela, em 1 das 4.
  Esse vazamento já existe hoje, é raro e fica para outra frente. **Divergência a nomear no PR.**

## Plano de remoção

1. Motor: saem `DIFICULDADES`, `XP_IMPLACAVEL`, `xp_da_missao` e `implacavel`; a regra do caído vale sempre, menos nas
   exceções acima. Sai também o recuo dos inimigos diante do herói estável, que era do modo Normal.
2. Servidor: `POST /api/sagas` ignora `dificuldade` e o mundo novo não a grava. Mundo antigo com o campo: ignorado,
   sem migração.
3. Tela: sai o seletor e o envio; no lugar, uma frase com a regra única, sem borda. Sai o sufixo "· Implacável".
4. Textos: aviso de caído, dica do tutorial, linhas do motor e documentação.

## Plano de testes

- Preparação sem seletor; criar missão ou saga não usa nem grava `dificuldade`, mesmo se o corpo trouxer.
- XP de conclusão e do guardião no valor base, em missão e em saga, também em mundo antigo `implacavel`.
- Caído com inimigo de pé: apanha e as falhas contam, sem escolha prévia; de perto 2, de longe 1.
- Conversa falha com o chefe: ele toma a iniciativa e ataca.
- Mundo antigo `normal` ou `implacavel` joga igual ao novo.
- Duelo e grupo: o caído não é golpeado no chão.

## Passos

1. [x] Documento da fase.
2. [x] Motor e servidor.
3. [x] Tela e textos.
4. [x] Testes e verificações.

## Verificações (20/12/2026)

| Verificação | Resultado |
|---|---|
| `tests/test_modo_unico.py`, `tests/test_peso_do_front.py` e `tests/test_paleta_fixa.py` | 31 passaram. |
| Suíte focada: 212 arquivos de teste ligados aos módulos tocados, em 3 partes paralelas | 2.713 passaram e 1 falhou (abaixo); corrigido o teste, o arquivo dele passou inteiro (5 de 5). |
| `ruff check app` | Sem erros. |
| `python scripts/catraca.py` | Passou: 55 funções acima de 12, mypy do motor com 0 erros. Avisa 1 item melhor que a base; `--gravar` não foi rodado. |

- **Falha corrigida:** `tests/test_ajustes_vida.py`, caso "em combate" do terceiro sucesso contra a morte. Cobrava a regra
  antiga do Normal (inimigo recua e o herói levanta na hora). Agora confere a regra única: o herói segue a 0 PV, o inimigo
  continua ativo, o golpe de perto conta 2 falhas e a missão segue ativa. O caso "fora de combate" não mudou.
  **Mudança de expectativa a nomear no PR.**
- **Teste instável, fora desta frente:** num primeiro giro, interrompido pelo tempo limite, houve também uma falha na
  posição de `tests/test_memoria.py::test_h_custo_de_recuperacao_nao_cresce_com_a_campanha[300]`. Ele exige menos de
  0,5 s de relógio e a máquina estava carregada (causa provável; a mensagem daquele giro não foi guardada). Passou no
  giro completo e em 3 repetições; o arquivo não foi tocado.
- **Não rodado aqui:** os demais arquivos de teste, o CI e as checagens de tela no navegador
  (`scripts/ux/checar-aventuras.mjs` e `scripts/ux/checar-saguao.mjs`, alteradas nesta branch).

## Checkpoint final

| Commit | Conteúdo |
|---|---|
| `1bf5175` | Documento da fase. |
| `5093f22` | Motor e servidor. |
| `027305c` | Tela e textos. |
| `6451261` | Testes da regra única e CSS sem uso. |
| `c91632d` | Teste do terceiro sucesso na regra sem recuo. |

O commit seguinte só atualiza este documento. Parado aqui: sem push e sem PR. Falta publicar a branch, abrir o PR com a
declaração e as divergências acima, e ter o CI 16/16 verde.

## Checkpoint: atualização sobre a main de 20/12

O Caju aplicou a main (`origin/main` `fb3bfb7`, com a **Aventuras por rank** do #322) por merge de 3 vias no commit
`63b0ee1`; 8 arquivos ficaram com marcadores. Regra usada: a estrutura da main vence (a tela de preparação antiga não
volta) e a intenção do modo único fica onde ainda faz sentido. Os 8 estão resolvidos, um commit por arquivo ou grupo.

| Arquivo | Commit | Resolução |
|---|---|---|
| `static/app.js` (4 blocos) | `2c3e84c` | Os 4 blocos eram a preparação antiga (catálogo, `renderizarPreparacao`, `#prep-iniciar`, `cartaoSaga`, `jogarAto`), que a main apagou: fica a main. `criarMissao(personagemId, roteiroId)` sem `dificuldade` (a main a mantinha para o "Recomeçar"). Diferença final para a main: só o modo único (assinatura, título sem "· Implacável", aviso do caído, "Recomeçar" sem dificuldade). |
| `static/index.html` | `86f7a55` | Fica o painel por rank da main; o arquivo ficou idêntico ao da main. |
| `static/aventuras.js` | `d0970df` | Fica a main, mais o **aviso da queda** (abaixo). |
| `static/gravura.css`, `static/ux.css` | `dd2dc9d` | A main deixou dois comentários sem regra ("Preparar missão: dificuldade…", "Missão do hub: dificuldade em 2 chips…"): saem. O CSS do chip com rádio segue fora (sem uso, ver desvio 2). |
| `tests/test_fase41_aventuras.py`, `tests/test_ux3_saguao.py` | `ad6bda6` | Teste da ordem do detalhe da main, com o aviso da queda antes do botão. Saguão: sem dificuldade em Aventuras e o aviso no detalhe. |
| `tests/test_vida_presa.py` | `0115314` | Os 5 extras do Implacável viram regra única: caído golpeado e sem recuo, cair costuma virar derrota, sem bônus de XP, missão nasce sem `dificuldade` mesmo se pedida, "Recomeçar" sem dificuldade. |

**Destino do aviso da queda:** coube no detalhe da tela nova. `detalhe(item, vista)` em `static/aventuras.js` põe o
`<p id="prep-queda" class="muted">` (mesmo texto de antes, sem borda) logo antes da linha de botões, só quando o botão
começa uma partida nova ("Iniciar" ou "Jogar de novo", os que gastam turno). Em andamento, concluída sem refazer ou
bloqueada, não aparece, como na preparação antiga. Mesa: o texto diz "jogando sozinho", coerente com a exceção do grupo.

### Desvios a nomear no PR

1. **Aviso da queda mudou de lugar:** da preparação (que não existe mais) para o detalhe da aventura. Mantém id e texto.
2. **`test_ux3_saguao`:** o teste da main exigia `.chips-escolha label.chip-escolha input[type="radio"]` no `ux.css`.
   Esse CSS só servia ao seletor de dificuldade da missão (a branch já o tirara como sem uso, `6451261`); o treino usa
   chips de **botão**, conferidos em `test_treino_usa_chips_e_mora_em_duelos`. A exigência virou o contrário (nenhum
   `label.chip-escolha` no `ux.css`). Chips do treino intocados.

### Verificações (20/12, depois da resolução)

| Verificação | Resultado |
|---|---|
| Marcadores de conflito | Nenhum nos 8 arquivos. |
| Testes focados (os 8 arquivos pedidos) | 134 passaram, 11 falharam (abaixo). `test_vida_presa` 28/28, `test_ux3_saguao` inteiro, `test_peso_do_front` (primeira tela ≤ 240 KB) passou. |
| `ruff check .` | Sem erros. |
| `python scripts/catraca.py` | Exit 0: 55 funções acima de 12, mypy do motor com 0 erros; avisa 1 item melhor (`--gravar` não rodado). |
| Hex novo no CSS | Nenhum. |

### Pendente: a atualização sobre a main está incompleta (fora dos 8 arquivos, não mexido)

O `63b0ee1` só tocou 14 arquivos; a main mudou 111 desde a base `8138744`. Os arquivos que **só a main** mudou não
vieram (ex.: `static/grupo.js`, `static/banner.js`, `static/carrossel.js`, `static/styles.css`, `tests/test_progressao.py`,
`app/rotas_comum.py`, `app/story.py`). Isso explica 10 das 11 falhas, nenhuma causada pela resolução:

- `test_fase41_aventuras` (3): pedem o `grupo.js` e o `banner.js` da main.
- `test_progressao` (4): o `app/progressao.py` já é o da main (teto inicial do #317), mas o teste ainda é o da base.
  Conferido fora da árvore: com o `test_progressao.py` da main, os 44 testes de unidade passam; os 5 de API ainda
  falham por outros arquivos da main que faltam.
- `test_paleta_fixa` (1): `--fixo-ouro-velho` ficou sem uso no `ux.css` da main, e o `styles.css` da main (que tira o
  token) não veio.

**Conflito de verdade, também fora dos 8:** `tests/test_modo_unico.py::test_conclusao_paga_o_valor_base[saga-360-*]`
(3 casos) espera 360 XP e recebe 299: o teto inicial do #317 ("para em 299 na primeira conclusão") agora corta a primeira
saga do herói novo. O valor base segue sem bônus; o teste precisa de um herói acima do teto inicial (ou esperar 299).
Também ficaram com a tela antiga, fora dos 8: `tests/test_prova_um_aviso.py` (pede `renderizarPreparacao`, que a main
apagou), `scripts/ux/checar-saguao.mjs` (`#prep-queda` dentro de `#prep-bloco`), `checar-prova-aviso.mjs` e
`playtest-carrossel.mjs` (`#prep-missao`).

**Próximo passo (do Caju):** trazer os arquivos que só a main mudou, ajustar `test_modo_unico` ao teto inicial e os
scripts de tela, rodar a suíte; depois publicar e abrir o PR. Parado aqui: sem push e sem PR.

### Fechamento da atualização (Caju, 20/12)

- **Árvore alinhada à main:** os 82 arquivos que só a main mudou desde a base entraram num commit
  `base(local)` (conteúdo conferido por SHA contra a main). Eles NÃO fazem parte da frente: a mesa
  publica **só os 29 arquivos da branch** (o conjunto do diff original + os resolvidos nesta
  atualização); os demais já estão na main com o mesmo conteúdo.
- **`test_modo_unico` ajustado ao #317:** `test_conclusao_paga_o_valor_base` agora usa um herói com
  uma conclusão anterior de outro roteiro — fora da regra da 1ª conclusão, dentro do teto diário da
  faixa 1–4. A saga de 360 paga 306 (300 do orçamento do dia + 10% dos 60 excedentes); o prêmio
  segue 360, sem o 1,5× do Implacável antigo, que é o que o teste cobra.
- **Verificação final:** 175/175 nos focados (modo_unico, vida_presa, ux3_saguao, fase41_aventuras,
  progressao, chamado_do_poco, peso_do_front, paleta_fixa), ruff limpo, catraca exit 0.
- **Observação (não é desta branch):** `tests/test_prova_um_aviso.py` e os scripts
  `checar-saguao.mjs`, `checar-prova-aviso.mjs` e `playtest-carrossel.mjs` apontam pra tela antiga
  **na própria main** (vieram na sincronização como estão lá); se forem ajustados, é frente própria.
- **Branch pronta pra mesa publicar** (push + PR + CI + merge). Suíte completa roda no CI do PR.
