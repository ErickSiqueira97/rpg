# Checadores de tela: espera pela condição, não pelo relógio

Fonte da verdade do andamento. Worktree `rpg-checadores`, branch `caju/checadores-espera`, base `1841c52` (main).
Sem push e sem PR: a mesa publica.

## O problema

`checar-saguao-link` e `checar-aventuras` reprovam de vez em quando **na main**, sem PR nenhum envolvido, e deixaram o
#401 (mapa do Krampus) e o #403 vermelhos. Os dois esperam tempos fixos (`waitForTimeout`) e leem a tela em seguida;
sob carga, a resposta do servidor ainda não chegou e a asserção reprova à toa.

## Regra do conserto

- Cada espera fixa que antecede uma leitura dependente do servidor (ou de uma janela abrir/fechar) vira
  `waitForFunction` com a condição que a leitura precisa, prazo de 20 s e polling de 100 ms.
- Prazo estourado não reprova sozinho nem pula nada: o roteiro segue e a asserção de sempre decide.
- **Nenhuma asserção muda** (mesmo texto, mesma condição, mesma contagem de OKs).
- Esperas de 150–300 ms depois de desenho local e síncrono (trocar rank, trocar tema) ficam: não leem servidor.
- Na "rede lenta" do aventuras, o tempo fixo é a janela em que o filme procura uma piscada: fica, mas passa a
  contar só depois que a lista chegou ao filme.

## Como foi provado

Servidor deste worktree, `DATABASE_PATH=../tmp-testes/espera/rpg.sqlite RPG_LLM_FAKE=1 PORT=8781 CADASTRO_MAX_POR_IP=5000`
(a 8765 estava ocupada por outra sessão), Playwright 1.63.0 de `/tmp/pw` (o mesmo do CI). As corridas de prova rodam
com **todas as CPUs ocupadas** por laços de carga (`tmp-testes/espera/cinco.sh`), carga pior que a do runner do CI.

## Passos

- [x] 1. Reproduzir o `checar-saguao-link` original sob carga: **93 OK / 6 FALHA** — login (4,5 s fixos) e os dois
  avisos de link ("começou" e "fechou", lidos a 800 ms com texto vazio). Causa: o aviso do link chega depois do
  `POST /api/salas/entrar` e some em 4 s (`static/aviso.js`, `DURACAO`); 800 ms fixos leem antes de ele chegar.
- [x] 2. `checar-saguao-link`: todas as 15 esperas fixas trocadas por condição (jogo montado, janela da missão, pergunta,
  saguão desenhado com o bloco do link, área de transferência preenchida, sentado com o herói, token fora da URL, amigo
  na lista com "Convidar", "Aceitar" à vista, mesa de 4 redesenhada, aviso do link ou sala, painel Em andamento
  baixado). Sem carga: **99 OK / 0 FALHA em 64 s** (antes, ~100 s).
- [x] 2b. Achado na 1ª bateria (carga dupla): o `page.goto` esperava o evento `load` (todas as artes) no prazo padrão
  de 10 s e estourou — mesma família de espera fixa. Nos dois checadores a navegação passa a esperar o DOM
  (`domcontentloaded`, prazo 20 s); a prontidão de verdade é a condição seguinte (lobby à mostra ou formulário de entrar).
  A bateria interrompida não conta (as corridas seguintes pegariam o arquivo novo); refeita do zero no passo 3.
- [x] 2c. Achados na 2ª bateria (os dois em paralelo + carga cheia + outra sessão na máquina), também da família:
  o aviso "já começou" chegou **depois** de 20 s (a captura mostra o texto certo logo após a leitura vazia) → prazo
  sobe para **45 s** (só pesa quando algo está errado); o aviso vive 4 s, então para os links de sala começada/fechada
  a espera por ele começa já no carregamento, não depois do lobby; e dois laços dentro da página do aventuras tinham
  prazo fixo — a arte da capa (40 × 50 ms = 2 s; a Cripta saiu 0×0) e a janela animada (60 × 50 ms = 3 s) — agora
  até 45 s, parando cedo se a imagem quebrar (a asserção reprova como sempre). Bateria interrompida, não conta.
  No meio dela o `/tmp` (tmpfs de 512 MB) encheu com o `pytest-of-root` de outra sessão (não apagado); as provas
  passam a usar `TMPDIR=../tmp-testes/espera/tmp`.
- [x] 2d. Achados na 3ª bateria (saguão 1ª corrida já 99/0 sob carga cheia): o cartão do Abandonar era esperado com
  prazo fixo de 15 s, e todos os `setDefaultTimeout`/`timeout:` de 8, 10 e 15 s dos dois arquivos viram `PRAZO`; no
  saguão, a rota falsa da mesa de 4 ainda tratava uma consulta automática quando a página fechou ("Response has been
  disposed", queda do roteiro) → `unrouteAll({ behavior: "ignoreErrors" })` antes de fechar e o tratador tolera a
  página fechada. Bateria interrompida, não conta.
- [x] 3. Corridas seguidas do `checar-saguao-link` (em paralelo com as do aventuras, mais 2 laços de CPU;
  `tmp-testes/espera/provas.sh`, versão `681348a`, início 21:28 UTC): **4 × 99 OK / 0 FALHA** (199–245 s); a 5ª foi
  cortada pela troca de sessão (23 OK / 0 FALHA até ali). Aventuras na mesma bateria: **3 × 342 OK / 0 FALHA**, a 4ª
  cortada com 330 OK / 0 FALHA. (Conta 2 retomou daqui em 22/12 22:48 UTC; a máquina tinha reiniciado e `/tmp/pw` sumiu:
  as provas seguintes usam o Playwright 1.63.0 de `~/.cache/pw-avr`.)
- [x] 3b. Achado na 1ª rodada do job de telas inteiro (passo 7): o `checar-ci` — primeiro passo do job — tem a mesma
  família de espera fixa: `375-light herois: #lobby aparece` reprovou com a página montada e o lobby por desenhar
  (`goto` + 1,5 s + 0,6 s). Commit `9fdd549`: `goto` pelo DOM e espera pelo jogo montado; `tela()` espera o seletor à
  mostra antes de ler; Em andamento, Loja, pódio/vitrine dos Rankings e a mesa esperam a condição; `PRAZO` 45 s.
  Tempos de assentamento da mesa (1,2 s e 1,8 s) ficam, agora contados depois de a mesa aparecer, para não deixar a
  captura de erro de JavaScript menos sensível. 17 → 17 `ok(`. Prova isolada sob carga (load 7 em 4 CPUs): 239 OK /
  0 FALHA; cópia instrumentada: nenhum prazo estourou, e o jogo montado levou **> 3 s em 3 aberturas** — a janela fixa
  de 2,1 s era o flake.
- [x] 3c. Mesma 1ª rodada: `checar-herois-tecnicas` reprovou 2 em 360×640 (lixeira "null", cartão sem classe/vida/XP):
  o cartão já existia no DOM com o lobby escondido, e a captura mostra a tela vazia. Commit `32b3a33`: espera pelo
  lobby à mostra com o cartão visível; diálogos, hub, Árvore e carta com `PRAZO`. 25 → 25 `ok(`. Prova instrumentada:
  63 OK / 0 FALHA, nenhum prazo estourado, lobby a 3,4 s.
- [x] 3d. Os outros dois do job, `checar-duelo-ao-vivo` e `checar-termo-a1`, passaram na 1ª rodada mas tinham a mesma
  família (`goto` + 1,5 s; o jogo montado chegou a **6 s** na prova instrumentada). Commit `c9286d1`: `goto` pelo DOM,
  jogo montado, convite espiado no servidor, Aceitar/Abrir da lista nova, tela do duelo à mostra; termo e narração com
  `PRAZO`; laços de espiar do duelo (12/10/30/10 s) até 45 s, parando cedo. 13 → 13 e 11 → 11 `ok(`.
  **Tropeço no caminho, corrigido antes do commit:** a 1ª versão esperava "um item na lista de duelos" para A abrir o
  duelo, e a lista velha (o convite "Aguardando aceitar") já satisfazia a condição na hora → "A abre o duelo pela
  lista" reprovou. A condição certa é o botão de abrir o duelo ativo, que só existe na lista nova. Lição: a condição
  tem de ser algo que **só a resposta nova** desenha. A 2ª rodada do job pegou a versão quebrada e não conta.
  Instrumentado depois do conserto: 22 OK / 0 FALHA (duelo), 33 OK / 0 FALHA (termo), nenhum prazo estourado.
- [x] 4. `checar-aventuras`, semente: a escrita do Farol concluído no banco agora (a) exige a ficha do veterano,
  (b) lê e grava numa transação só (`BEGIN IMMEDIATE`) com novas tentativas se o banco estiver ocupado, (c) diz o
  porquê quando a ficha não está no banco (servidor gravando em outro `DATABASE_PATH`), e (d) só segue quando o
  servidor confirma o efeito: a Prova liberada para o veterano em `/api/missoes?personagemId=`.
- [x] 5. `checar-aventuras`, corpo: esperas trocadas por condição onde a leitura depende de servidor ou de janela
  (jogo montado, janela aberta com o conteúdo certo e sem "Abrindo o mapa", janela fechada, Livro aberto, Em andamento
  com a contagem, Continuar/Iniciar até a mesa, saguão, mesa começada com 2 heróis, voto marcado, volta da mesa,
  perguntas do Abandonar e o efeito do "sim"). Uma corrida sob carga dupla: **342 OK / 0 FALHA** (654 s).
  Nenhuma linha com `ok(` mudou nos dois arquivos (24 → 24 e 77 → 77 chamadas, `git diff 1841c52`).
- [x] 6. `checar-aventuras` sob carga: 3 corridas inteiras da bateria 3 (342/0 cada) + a 4ª cortada (330/0) + as
  rodadas r1, r3 e r4 do job (342/0 cada) = **6 corridas inteiras sem falha**. Divergência: não foram 5 seguidas numa
  bateria só; a contagem soma baterias diferentes da mesma versão do arquivo (o aventuras não mudou depois de `681348a`).
- [x] 7. Job de telas inteiro, local, como no `ci.yml` (os seis em sequência, um servidor `RPG_LLM_FAKE=1`,
  `CADASTRO_MAX_POR_IP=100`, banco fresco por rodada; `tmp-testes/espera/ci/rodada.sh`). r1 (versão `a11db9e`) achou
  os passos 3b e 3c; r2 pegou a versão quebrada do duelo (3d) e foi parada por mim — os dois "travamentos" do r2
  (aventuras "Target page closed" às 23:14:27 e saguão ECONNREFUSED) são do meu `pkill`, não do jogo. **Contam r3 e
  r4, seguidas, versão `c769814`, máquina com load 5–16 em 4 CPUs (outras sessões):**

  | checador | r3 | r4 |
  |---|---|---|
  | checar-ci (com axe) | 239 / 0 | 239 / 0 |
  | checar-duelo-ao-vivo | 19 / 0 | 23 / 0 |
  | checar-termo-a1 | 33 / 0 | 33 / 0 |
  | checar-aventuras | 342 / 0 | 342 / 0 |
  | checar-saguao-link | 99 / 0 | 99 / 0 |
  | checar-herois-tecnicas | 63 / 0 | 63 / 0 |

  (OK / FALHA; o duelo conta um OK por jogada, por isso varia.) Cadastros: 25 × 200, 0 × 429 em cada rodada.
  "link de sala que começou avisa e não entra" OK nos 3 tamanhos nas duas rodadas.
  `ruff check .` limpo; `python scripts/catraca.py` rc 0.
- [x] 8. RESUMO (abaixo).

## RESUMO

**O que a cura muda.** Só checadores do job "testes de tela" (`scripts/ux/checar-{ci,duelo-ao-vivo,termo-a1,aventuras,
saguao-link,herois-tecnicas}.mjs`); nenhum arquivo do jogo, nenhum teste pytest, nenhum `ci.yml`. Toda espera fixa antes
de uma leitura que depende do servidor ou de uma janela vira espera pela condição que a leitura precisa
(`waitForFunction`, polling 100 ms, `PRAZO` 45 s); `goto` espera o DOM (`domcontentloaded`), não todas as artes; laços
de espiar com teto fixo (2–30 s) sobem até 45 s e param cedo. Prazo estourado não reprova sozinho: o roteiro segue e a
asserção de sempre decide. **Nenhuma asserção mudou** (`ok(` por arquivo igual antes e depois). Esperas curtas depois
de desenho local (150–400 ms) e os tempos de assentamento da mesa ficam (agora contados depois da condição). No
aventuras, a semente do Farol grava numa transação e só segue quando o servidor confirma.

**Por que era flake.** Sob carga, o jogo montado levou 2–6 s (instrumentado), contra janelas fixas de 1,5–2,1 s; o aviso
do link de sala chega depois do `POST /api/salas/entrar` e vive 4 s, e era lido a 800 ms fixos. Isso explica o vermelho
do #401/#403 sem PR envolvido.

**Provas.** Bateria 3 (saguão + aventuras em paralelo, CPU cheia): saguão 4 × 99/0, aventuras 3 × 342/0. Job inteiro,
duas rodadas seguidas na versão final `c769814`: **6/6 checadores verdes nas duas, 0 FALHA** (tabela do passo 7). Provas
instrumentadas de cada checador novo da cura: nenhum `PRAZO` estourou. ruff e catraca verdes.

**Divergências do plano.**
1. O plano cobria `checar-saguao-link` e `checar-aventuras`; a 1ª rodada do job inteiro mostrou a mesma família no
   `checar-ci` (reprovou) e no `checar-herois-tecnicas` (reprovou), e o `checar-duelo-ao-vivo`/`checar-termo-a1` tinham
   o mesmo padrão. A cura passou a cobrir os **seis** do job (commits `9fdd549`, `32b3a33`, `c9286d1`).
2. Uma 1ª versão do duelo esperava uma condição que a lista velha já satisfazia e reprovou; corrigida antes do commit
   (passo 3d). Regra que fica: a condição tem de ser algo que só a resposta nova desenha.
3. "Cinco corridas seguidas" do aventuras: são 6 corridas inteiras sem falha, somando baterias (passo 6).
4. Playwright das provas: 1.63.0 de `~/.cache/pw-avr` (o `/tmp/pw` sumiu com o reinício da máquina), mesma versão do CI.
5. Base continua `1841c52`. A main está em `18c7a34`: a cura entra nela **sem conflito** (`git merge-tree` limpo;
   cópia sobre a main em `conta2/checadores-espera-sobre-main`, worktree `rpg-mesa-espelho-main`).
6. Fora do job: `checar-mesa-topo.mjs` (do #403) ainda tem esperas fixas; não mexi (é arquivo da outra frente).

**#403 (parte 2).** `conta2/mesa-espelho-sobre-cura` (worktree `rpg-mesa-espelho-cura`): os 4 commits do #403
(head do GitHub `5c45f72`) sobre esta branch, sem conflito, + um commit de checkpoint no documento da fase dele (head = ponta da branch). Testes focados 172 passaram, ruff
e catraca limpos, `checar-mesa-topo` 87/0 duas vezes. Sobre a main atual o #403 conflita (pinos `?v=` e a reserva da
barra da mesa no `gravura.css`, resolvidos em `conta2/mesa-espelho-sobre-main`, 235 testes focados passaram), e fica
**uma decisão de produto para a mesa**: o checador do #403 exige "Licença SRD" fixo no canto, e o #427 (na main) pôs o
link no fim da página — 3 FALHA determinísticas lá. Detalhes em `docs/fases/fase-mesa-espelho-topo.md` das duas
branches. Nada foi empurrado.
