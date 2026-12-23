# RESUMO — varredura das receitas dos checadores (teto de cadastros do CI)

Branch local `caju/checadores-receita`, saída de `59c3473` (main), depois rebaseada contra a main `dee226b2`.
**Sem push e sem PR**: a publicação é da mesa.

## Estado

**Concluído.** 33 cabeçalhos alinhados em 4 commits, `node --check` verde nos 33, amostra rodada (placares abaixo).
Nada pendente nesta frente. Se outra conta pegar: falta só a mesa publicar (push + PR) e resolver as
sobreposições listadas no fim.

## O que mudou

Em cada arquivo alinhado, só a linha da receita no cabeçalho (comentário). O formato é o dos irmãos que já estavam
certos (`checar-pos-partida`, `checar-rankings`): `CADASTRO_MAX_POR_IP=100` logo antes de `python -m app.main`,
mantendo o resto da linha. Exemplo (`checar-c1.mjs`):

```diff
-//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 python -m app.main
+//   DATABASE_PATH=/tmp/rpg-ux/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main
```

`git diff 59c3473 --stat`: 33 arquivos, 33 inserções e 33 remoções. Nenhuma asserção nem passo de roteiro mudou.
O valor é 100, o mesmo do `ci.yml`. Os irmãos já certos usam 50, 100 ou 200 e ficaram como estavam.

**Por que alinhar também os que criam ≤ 5 contas.** O teto é contado no banco, por IP e por hora. Quem roda dois
checadores de 3 ou 4 contas no mesmo servidor passa de 5 e a conta seguinte leva `429`. A amostra abaixo prova isso
com dois checadores de 4 contas. Nenhum dos 33 alinhados passa de 5 contas **sozinho**. Os que passam (`checar-celular`
13, `checar-aventuras` 6) estão nas branches irmãs.

## Tabela completa (49 checadores `scripts/ux/checar-*.mjs` na main `59c3473`)

"Contas" = pior caso com os argumentos padrão, contando `/api/cadastro` direto **e** as sementes `semear*.py`
(cada uma cria 1 conta por chamada). Nenhum checador cadastra pelo formulário da tela (conferido por grep).

| Checador | Tinha receita? | Tinha o teto? | Contas | O que mudou |
|---|---|---|---|---|
| checar-arvore | sim | não | 1 (a semente `semear_arvore.py` da receita) | + teto 100 |
| checar-bestiario-aviso | sim | não | 1 | + teto 100 |
| checar-c1 | sim | não | 3 (1 por tamanho) | + teto 100 |
| checar-c4 | sim | não | 3 (1 por tamanho) | + teto 100 |
| checar-c7 | sim | não | 3 (1 por tamanho) | + teto 100 |
| checar-c9 | sim | não | 3 (1 por tamanho) | + teto 100 |
| checar-carrossel | sim | não | 1 | + teto 100 |
| checar-chamado | sim | não | 3 (`semear_chamado.py` por tela) | + teto 100 |
| checar-ci | sim | não | 1 | + teto 100 |
| checar-criacao | sim | não | 4 (1 por tamanho, 4 tamanhos) | + teto 100 · **amostra** |
| checar-d1 | sim | não | 3 (1 por tamanho) | + teto 100 |
| checar-d2 | sim | não | 4 (2 por tamanho, 2 tamanhos) | + teto 100 |
| checar-d3 | sim | não | 3 (1 por tamanho) | + teto 100 |
| checar-d4 | sim | não | 3 (1 por tamanho) | + teto 100 |
| checar-desfecho | sim | não | 1 (a semente `semear_desfecho.py` da receita) | + teto 100 |
| checar-duelo-ao-vivo | sim | não | 2 | + teto 100 |
| checar-duelos | sim | não | 1 | + teto 100 |
| checar-evento | sim | não | 1 | + teto 100 |
| checar-ficha-foto | sim | não | 1 | + teto 100 |
| checar-herois-tecnicas | sim | não | 1 | + teto 100 |
| checar-hub-titulo | sim | não | 1 | + teto 100 |
| checar-hud | sim | não | 1 | + teto 100 |
| checar-jogo | sim | não | 1 (a semente `semear.py` da receita) | + teto 100 |
| checar-pontos | sim | não | 3 (`semear_pontos.py` por tela) | + teto 100 |
| checar-saguao | sim | não | 1 | + teto 100 |
| checar-secundarias | sim | não | 1 | + teto 100 |
| checar-sombras | sim | não | 3 (`semear_sombras.py` por tela) | + teto 100 |
| checar-ux5-bugs | sim | não | 2 | + teto 100 |
| checar-ux5-icones | sim | não | 4 | + teto 100 · **amostra** |
| checar-ux5-layout | sim | não | 1 | + teto 100 |
| checar-ux5-listagens | sim | não | 2 | + teto 100 |
| checar-ux5-redundancias | sim | não | 2 | + teto 100 |
| checar-ux5-visual | sim | não | 2 | + teto 100 |
| checar-aventuras | sim | não | 6 (3 + 1 por tamanho no "abandonar") | **não tocado**: branch irmã `caju/checador-aventuras` (lá já tem teto 100) |
| checar-celular | sim | não | 13 (3 com herói + 5 de criação por tamanho, 2 tamanhos) | **não tocado**: branch irmã `caju/checadores-familia` (lá já tem teto 100) |
| checar-prova-aviso | sim | não | 3 | **não tocado**: `caju/checadores-familia` (lá já tem teto 100) |
| checar-sobras | sim | não | 3 | **não tocado**: `caju/checadores-familia` (lá já tem teto 100) |
| checar-campanha-rank | sim | não | 2 | **não tocado**: `caju/checadores-familia`. ⚠ **lá continua sem o teto** |
| checar-combate-celular | sim | não | 1 | **não tocado**: branch irmã `caju/checador-combate`. ⚠ **lá continua sem o teto** |
| checar-termo-a1 | **não** (só "Uso:", roda contra servidor já de pé; no CI é o servidor de teto 100) | — | 3 (1 por tamanho) | nada: não tem receita para alinhar |
| checar-caixas-vazias | sim | sim (50) | várias (1 por perfil) | nada (já certo; também está em `caju/checadores-familia`, lá com 50) |
| checar-mapa | sim | sim (50) | 1 por tela (`semear_mapa.py`) | nada (já certo) |
| checar-nevoa | sim | sim (200) | 1 (`semear_nevoa.py`) | nada (já certo) |
| checar-pos-partida | sim | sim (100) | 3 por rodada (vencedor + 2) | nada (já certo; é o padrão copiado) |
| checar-rankings | sim | sim (100) | várias + 1 no fim | nada (já certo; é o padrão copiado) |
| checar-saguao-link | sim | sim (50) | 12 (4 por tamanho, pelo comentário do `ci.yml`) | nada (já certo) |
| checar-sala-espera | sim | sim (50) | várias | nada (já certo) |
| checar-sala-fecha | sim | sim (50) | várias | nada (já certo) |
| checar-topo-heroi | sim | sim (50) | 2 | nada (já certo) |

Totais: 49 checadores. **33 alinhados.** 6 não tocados por estarem em branch irmã. 1 sem receita. 9 já certos.
Nos 9 já certos a contagem não foi refeita com precisão ("várias"), porque estão fora do escopo.

## Prova

- `node --check` nos 33 arquivos tocados: todos passaram.
- **Amostra.** Os dois alinhados que mais criam contas (4 cada): `checar-criacao` e `checar-ux5-icones`. Rodaram
  **um depois do outro no mesmo servidor** (8 contas no total, acima do teto de produção), subido pela receita nova do
  cabeçalho: `DATABASE_PATH=/tmp/rpg-receita-amostra/rpg.sqlite RPG_LLM_FAKE=1 PORT=8765 CADASTRO_MAX_POR_IP=100 python -m app.main`.
  O banco é próprio, para não pisar no `/tmp/rpg-ux` de outras sessões. Chrome do playwright-core 1.63.0.

| Rodada | Servidor | Resultado | Cadastros no log do servidor |
|---|---|---|---|
| `checar-criacao` (branch) | receita nova (teto 100) | **rc=0 · 104 OK · 0 FALHA** | 8 × `200` · 0 × `429` (as duas rodadas somadas) |
| `checar-ux5-icones` (branch) | o mesmo, logo depois | rc=1 · 43 OK · 30 FALHA (**pré-existentes**, ver abaixo) | (idem) |
| controle: `checar-ux5-icones` da main | receita **antiga** (sem teto), banco novo | rc=1 · **as mesmas 30 FALHA** (`diff` vazio) | 4 × `200` |
| controle: `checar-criacao` da main, logo depois | o mesmo servidor sem teto | rc=1 · 20 OK · 5 FALHA + exceção `Faça login.` | 5ª conta `200`, **6ª conta `429`** |

- **As 30 falhas do `checar-ux5-icones` são pré-existentes e não vêm de cadastro.** São as mesmas, linha a linha,
  com a versão da main (o arquivo só difere no comentário) e com 4 contas, abaixo do teto. Todas são asserções
  visuais da barra de baixo e dos ícones da auditoria UX5 de 09/12: contador 0×0, pílula da aba ativa 0×0, grade
  de ícones, cabeças em `<circle>`, avatar de Amigos, abas do desktop. O checador ficou velho diante da tela atual,
  e ele não está no CI. Fica como achado para outra frente. Aqui não se mexe em asserção.
- **O controle negativo reproduz a causa do diagnóstico.** Sem o teto, a 6ª conta da hora levou `429`. O roteiro
  seguiu com o token vazio e as falhas apareceram como defeito de tela ("revisão em um cartão", "o cartão Arqueiro
  escolhe a classe Caçador"…) até estourar em `page.evaluate: Error: Faça login.`. Com a receita nova, a mesma
  sequência fecha verde.

## Rebase contra a main `dee226b2`

- A main veio por `git fetch` (HTTPS; o `ssh` estava com a rede resetada) e entrou por merge. Conflitos em três
  arquivos, resolvidos preservando os dois lados: `RESUMO.md` (ficou o desta frente; o da frente do bot-mute já
  está na main em `docs/fases/`), `checar-ficha-foto.mjs` e `checar-hud.mjs` (mantidas as verificações novas que a
  main trouxe nos cabeçalhos **e** o teto `CADASTRO_MAX_POR_IP=100` da receita local).
- A main acrescentou checadores novos e os pins de cache-bust mais novos; nenhum arquivo de `app/`, `static/` ou
  `.github/` desta branch foi tocado, então tudo o que a main trouxe ficou como está.
- **10 cabeçalhos alinhados no rebase** (agora com o teto 100): `checar-arvore-responsiva`, `checar-caixa-acao`,
  `checar-campanha-rank`, `checar-combate-celular`, `checar-dialogo-fundo`, `checar-duelo-cabecalho`,
  `checar-excluir-conta`, `checar-pergaminho`, `checar-privacidade` e `checar-rito`. Os dois primeiros da lista de
  lacunas (item 4 abaixo) fecharam aqui; os outros oito chegaram pela main após a varredura original. Total: **43
  cabeçalhos com o teto**, 59 dos 64 checadores têm receita local e todos os que têm receita agora carregam o teto.
- `node --check` verde nos 12 checadores tocados no rebase (2 de conflito + 10 de alinhamento).

## Verificações depois do rebase

- `node --check` nos 12 checadores tocados no rebase: verde.
- `ruff check .`: All checks passed. `python scripts/catraca.py`: 54 funções acima de 12, mypy 0 (igual à base).
- Focados da área: `tests/test_seguranca_conta.py` + `tests/test_novato_fluxo.py` — 46 passaram.
- Checadores rodados contra um servidor da receita do PR (`RPG_LLM_FAKE=1 CADASTRO_MAX_POR_IP=100`, banco próprio em
  `tmp-testes/417-hud/`): `checar-hud`, `checar-ficha-foto`, `checar-caixa-acao` e `checar-campanha-rank` fecharam
  **rc=0, "tudo certo"** cada um (1440×900 incluso no campanha-rank, provando a soma com o mundo novo da main).
  No log do servidor: 7 `POST /api/cadastro`, todos `200`, nenhum `429`.
- `app/`, `static/`, `tests/`, `.github/` e `docs/` ficaram idênticos à main `dee226b2` (pins de cache-bust
  `?v=…` novos incluídos): o `git diff` contra a main só mostra `scripts/ux/` e este RESUMO.

## Divergências e sobreposições (para a mesa resolver no merge)

1. **Sem `docs/fases/fase-<nome>.md` e sem PR.** O pedido desta frente foi explícito (RESUMO na raiz, sem push e sem
   PR), e ele substitui o protocolo de "PR primeiro". Este RESUMO é o checkpoint.
2. **A branch local foi criada** (`caju/checadores-receita`) para carregar os commits. O worktree estava em HEAD
   destacado.
3. **Sobreposições não tocadas aqui:** `checar-aventuras` (`caju/checador-aventuras`); `checar-celular`,
   `checar-prova-aviso`, `checar-sobras`, `checar-campanha-rank` e `checar-caixas-vazias` (`caju/checadores-familia`);
   `checar-combate-celular` (`caju/checador-combate`). Esta branch não muda nenhum deles, então não há conflito de merge.
4. **As duas lacunas do item anterior fecharam no rebase:** `checar-campanha-rank` (2 contas) e
   `checar-combate-celular` (1 conta) agora têm `CADASTRO_MAX_POR_IP=100` aqui mesmo, sem esperar as branches irmãs.
5. **Valores do teto diferentes nos irmãos já certos** (50, 100, 200). Não foram tocados, conforme o pedido.
   Uniformizar em 100 fica a critério da mesa.
6. **Achado fora do escopo:** `checar-ux5-icones` tem 30 falhas visuais pré-existentes (checador velho).
