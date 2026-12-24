# RESUMO — F4g: régua de leitura aplicada (auditoria anti-"cara de IA")

Branch local `caju/f4-leitura` (worktree `rpg-f4g-conta2`, conta 2), rebaseada em `88792a4d` (main, #492).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-f4g-leitura.md`.
Base: `f4g-levantamento-medidas-leitura.md` (levantamento da conta 2, 23/12), aplicado sem token novo.

O `git fetch ssh` falhou daqui (a rede da sessão derruba o SSH: "Connection reset by peer"). A frente nasceu de
`23576e97` (#486); no meio do trabalho outra sessão atualizou o `ssh/main` compartilhado para `88792a4d` (#487–#492) e
a branch foi rebaseada nele. Nenhum desses PRs mexe no `ux.css`; conflito só no `RESUMO.md` (fica o desta frente) e
numa linha vizinha do mapa (ficam as duas). Depois do rebase as 39 medidas do "depois" saíram idênticas
(`/home/hatch/workspace/orquestracao-claude/f4g-tmp/depois-rebase/`).

## Commits

| Commit | O quê |
|---|---|
| `400a2778` | Documento da fase |
| `bbd76760` | CSS: bloco `@media (min-width: 60rem)` no fim do `static/ux.css` |
| `cedc30e9` e seguintes | RESUMO, checkpoint do documento da fase, item no `docs/mapa-do-que-falta.md` |

Só CSS. Nenhum pin `?v=` mudou: `app/estaticos.py` troca todo `?v=` pelo hash do conteúdo, então o cache cai sozinho
(conferido: o servidor serviu `ux.css?v=<hash novo>` com o bloco novo).

## O que mudou (só computador, ≥ 60rem; celular e tablet em pé intactos)

| Onde | Seletor | Antes | Depois |
|---|---|---|---|
| Narração solo | `#jogo .log-moldura > #log > .lance` | coluna cheia | max-width 70ch, no meio da moldura (entrelinha do narrador já era 1,65) |
| Narração em grupo | `#grupo-mesa .log-moldura > #grupo-log > *`, `#grupo-log` | coluna cheia, 1,45 | 70ch no meio, 1,65 |
| Objetivo da cena | `#jogo .cena-objetivo:not(:empty)` | sem teto, 1,4 | 70ch, 1,65 |
| Diário | `#jogo .diario-linha > li` | 1,6 (já) | 1,6 explícito |
| `#objetivo` | `#jogo #objetivo` | 1,45 | 1,5 |
| Lore da ficha | `#ficha-aventura` passado, procedência, motivações, histórico, objetivo | 1,5 | 68ch, 1,55 |
| Lore do Bestiário | `.bestiario-lore` | 1,45 | 68ch, 1,55 |
| Carta de técnica | `.tec-carta-resumo` | 1,3 | 70ch, 1,5 |
| Detalhe da técnica | `.tec-det-descricao` | 1,4 | 1,5 |

Por que o corte é 60rem: é o corte de computador que a casa já usa (`celular.css`, `ux.css`). "Celular: nada muda"
virou regra literal — nem a entrelinha muda abaixo de 960 px.

## Provas

Script: `/tmp/f4g/capturar.mjs` (fora do repositório), servidor falso + Chrome headless da casa (chromium-1243).
Prints e `medidas.json` em `/tmp/f4g/antes5/` e `/tmp/f4g/depois/`: solo, Diário, ficha, grupo, Bestiário e
Técnicas em 360×640, 412×892 e 1366×768 (18 prints de cada lado).

Fixture só do print, igual nos dois lados: o narrador falso devolve uma frase curta ("A névoa se move…"), então o
script troca o texto da narração (solo e grupo) por um parágrafo longo e põe 3 linhas no Diário vazio; o Bestiário
vem de uma resposta de mentira de `/api/bestiario` (como no `checar-bestiario-aviso`); as cartas de técnica só
existem com `FEATURE_ARVORE=0` (com a Árvore ligada o hub é a Árvore), então essa tela roda num 2º servidor falso.

**Celular (360×640 e 412×892): todas as medidas iguais** (largura, entrelinha, caracteres por linha, margens) nas
6 telas. Prints idênticos pixel a pixel em solo, Diário, ficha e grupo 360; as diferenças restantes são ruído, não
layout: a folha da técnica pega no meio da animação de subida, o nome aleatório da conta no Perfil e o canto do
anel de foco no log do grupo 412.

**Computador (1366×768):**

| Texto | Antes | Depois |
|---|---|---|
| Narração solo | 835 px, ~124 car./linha | 591 px, 80–89 car./linha (contados linha a linha no Chrome), margens 123/121 px |
| Narração em grupo | 894 px, 1,45, ~146 car. | 538 px, 1,65, ~88 car., margens 178/178 px |
| Objetivo da cena | 886 px, 1,4, ~142 car. | 631 px, 1,65, 95–105 car./linha |
| Lore da ficha | 436 px, 1,5, ~71 car. | 436 px, 1,55 (o teto de 68ch não pega: a coluna já é estreita) |
| Lore do Bestiário | 443 px, 1,45, ~74 car. | 443 px, 1,55 (idem) |
| Detalhe da técnica | 283 px, 1,4 | 283 px, 1,5 |
| Diário | 347 px, 1,6 | igual |

## Exceções (documentadas, sem forçar)

1. **70ch não cai na faixa 45–75 do próprio levantamento.** Medido no Chrome, letra por letra: 80–89 caracteres por
   linha na narração e 95–105 no objetivo da cena (itálico, mais estreito). O levantamento estimou 0,45–0,5 em por
   caractere; o `ch` é a largura do "0", e o "0" da EB Garamond é bem mais largo que a letra média
   (1ch ≈ 0,53 em; a letra média com espaços ≈ 0,38 em). Apliquei 70ch como a régua manda. Para ficar ≤ 75
   caracteres, o número seria ~59ch na narração e ~52ch no objetivo. **Decisão da mesa** (é um número só no bloco).
2. **A mesa de dados acompanha a coluna.** O dado é desenhado dentro do `.lance` (`.mesa-turno`); com o teto no lance,
   no computador a mesa fica com ~590 px em vez de ~835 px. Escolhi o teto no lance inteiro para todo texto do lance
   (jogada, prosa, mecânica) ter a mesma margem esquerda: o `ch` muda com a fonte, e tetos por parágrafo deixariam
   a jogada (17,6 px) 5% mais larga que a mecânica (16 px). No celular a mesa já roda em ~330 px. Na mesa em grupo o
   mesmo vale (`#grupo-log > *`).
3. **Invisíveis hoje, aplicados mesmo assim:** `#objetivo` está `display: none` no jogo (gravura.css: "o painel
   lateral não repete o que a cena já mostra"), e `.tec-carta-resumo` está escondido no único hub que desenha cartas
   (ux.css, Técnicas L4: "o resumo e a regra ficam na folha ou no painel ao lado"). As regras ficam no bloco para
   valer se voltarem; nenhum print muda por elas.
4. **"Lore (ficha)"** foi lido como a seção "Origem e história" da ficha do herói (`#ficha-aventura`, aberta tanto
   pela missão quanto pelo botão Ficha do hub). O `#ficha-dialog` que o levantamento citou é o formulário de criação
   (campos `textarea`), não texto de leitura; ficou como está.
5. **"Padrão geral" (corrido 1,6, pequeno ≥ 1,5, rótulo 1,3–1,4)** não virou regra global: mexer no `body` mudaria
   todas as telas, inclusive o celular. Fica como régua para componente novo; os textos longos listados já seguem.
6. `lore.js` (PR #465) ainda não está na main; quando entrar, a lore dele precisa de `max-width: 68ch; line-height:
   1.55` no mesmo bloco.

## Testes e checadores

- pytest de todo teste que lê `ux.css` (37 arquivos) + peso da primeira tela, CSP, cota de estáticos e Bestiário:
  **334 passed**. Testes que varrem todo `*.css` (26 arquivos): **272 passed**.
- ruff não se aplica (só CSS).
- Checadores de tela da vizinhança: ver a seção abaixo.

### Checadores de tela (servidor falso próprio, Chrome da casa; logs em `/tmp/f4g/`)

A máquina estava carregada (load 7–22 em 4 núcleos, ~1,9 GB livres, outras sessões rodando pytest), e o Chrome
derrubou páginas ("Page crashed", `goto` estourando o prazo no `load`) nos dois lados. Meu servidor da 8793 também
levou um SIGTERM de fora no meio de uma rodada; passei para a 18793. Por isso há rodadas incompletas, e a linha de
base foi rodada com o `ux.css` da main no mesmo servidor, para separar o que é desta frente do que já era assim.

| Checador | Com a régua | Com o `ux.css` da main | Leitura |
|---|---|---|---|
| `checar-herois-tecnicas` | **108 OK, 0 FALHA** | — | verde |
| `checar-mesa-topo` (mesa em grupo e missão, 3 tamanhos, Regra 10) | **117 OK, 0 FALHA** | — | verde |
| `checar-caixa-acao` | 36 OK, 0 FALHA até "1366×768 solo"; depois o `goto` da mesa 1366 estourou; 2 tentativas a mais morreram com "Page crashed" no 1º `goto` | — | sem falha de asserção; a mesa em grupo 1366 ficou coberta pelo `mesa-topo` |
| `checar-paineis` | 80 OK, 3 FALHA (360×640: Aparência/Voz e Loja fora da viewport, página de trás cresceu) | **as mesmas 3 FALHA** | já falhava na main; é 360 px, onde a régua não age |
| `checar-bestiario-aviso` | 1ª: 20 OK + 2 FALHA (360-dark, aviso 0×0) e queda; 2ª: **61 OK, 0 FALHA** até um "Failed to fetch" de carga | 50 OK + 2 FALHA (mesma checagem, em 412-dark) | intermitente na main também |
| `checar-caixas-vazias` (só 1366×768) | 1ª: 121 OK + 1 FALHA (`#loja-diamantes` vazio na Loja, tema escuro); 2ª: 34 OK e "Page crashed" | 34 OK e "Page crashed" no mesmo ponto | a régua não toca a Loja; na rodada com 3 tamanhos (morta no teto de 10 min) foram 168 OK, 0 FALHA |

`checar-jogo` não rodou: ele fixa a 8765, que estava com o servidor de outra sessão (regra da casa: não derrubar).
`checar-pergaminho` saiu da lista: é Loja e mochila, fora da vizinhança.

**O que falta para fechar:** rodar `checar-caixa-acao` (mesa em grupo 1366) e `checar-caixas-vazias` inteiros numa
máquina sem carga. Nenhuma asserção falhou por causa desta frente em nenhuma rodada.
