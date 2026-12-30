# Cartão 224 · Plano 10/10 · 017 — Recuperação de conexão

**Dono:** Conta 3 · branch `caju/cartao224-reconexao` (a partir da main `52c2222a`) · **PR #740** (draft).

**Pedido:** a queda de conexão no meio da missão preserva a ação já escrita e a sessão; ao voltar, o jogador continua
de onde estava. Critério da Fase 3: 0 ações perdidas e 0 duplicadas por reconexão, provado com conexão lenta e
interrupções. O servidor segue juiz: nada de reenviar ação às cegas.

## O caminho de hoje (lido no código, main `52c2222a`)

- **Rascunho (solo):** `static/acao.js` grava o campo em `localStorage["rascunhoAcao:<saga>"]` a cada tecla e só apaga
  depois do `done`. Queda e recarga não apagam o texto. **Mas** o texto restaurado depois de recarregar pode ser a ação
  que o servidor JÁ aplicou (o `done` se perdeu na queda): ver o item seguinte.
- **Ação em trânsito (solo):** `idDoEnvio` (app.js) dá um `idTurno` ao envio, e o servidor (`app/narrator.py`,
  `ultimoIdTurno`) devolve o turno gravado quando o mesmo id chega de novo. O id mora **só na memória da aba**
  (`envioSemConfirmacao`).
- **Volta da rede:** nenhum ouvinte de `online`/`offline` no jogo. A queda aparece com a mensagem crua do navegador
  (`Failed to fetch`, `Load failed`, `NetworkError…`: inglês na tela), o lance some do registro e a tela não se relê do
  servidor. Com a rede "meio caída" do celular o `fetch` espera os 95 s do prazo.
- **Sessão:** `abrirComCarregamento` apaga a marca `sessao` e manda ao login em **qualquer** falha da abertura —
  inclusive rede caída — mesmo com o cookie válido. O aviso do estouro promete "o jogo abre sozinho quando a conexão
  voltar", e nada reabre.
- **Mesa em grupo:** o texto vai ao servidor ao marcar pronto (`minhaAcao.texto`); o que foi digitado e ainda não
  mandado vive só no campo (some ao recarregar). Erro de rede também sai cru (`say(erro.message)`).

## Causas raiz (a provar com teste vermelho antes da correção)

1. **Duplicação depois de recarregar:** turno aplicado no servidor, `done` perdido na queda, aba recarregada → o
   rascunho volta com a mesma frase e o `idTurno` some com a memória → reenviar joga o turno **outra vez**.
2. **Estado pós-reconexão:** sem conciliação, o turno que chegou ao servidor não aparece na tela até o jogador
   recarregar; a mensagem é a do navegador, em inglês.
3. **Sessão:** rede caída na abertura vira "Entre de novo." e apaga a marca da sessão.
4. **Grupo:** rascunho não mandado some ao recarregar. E, achado na leitura do servidor: o "pronto" que fecha a
   rodada e volta sem resposta, mandado de novo, entra na **rodada seguinte** (`grupo_rodada.acao` grava na rodada
   atual do servidor) e gasta outro turno do dia — duplicação. Provado: `test_pronto_reenviado_...` falha na main
   (200 em vez de 409).

## Plano

- `acao.js`: o envio pendente (`texto` + `idTurno`) persiste por missão ao lado do rascunho; queda de rede vira texto
  do jogo; conciliação pela leitura da saga (`mundo.ultimoIdTurno`): chegou → a tela se relê e o campo esvazia; não
  chegou → o texto fica, com "Enviar de novo" (mesmo id: o servidor decide).
- `app.js`: queda (`offline`) corta o turno em trânsito na hora; `online` concilia; abrir a missão com envio pendente
  concilia antes de devolver o rascunho; sessão só cai com 401.
- `grupo.js`: rascunho por mesa no aparelho.
- Prova: testes node (`tests/js/`) com rede lenta e cortes; teste de API do id repetido; prints nas 3 réguas.

## Checkpoint

- [x] Leitura do caminho completo e causas candidatas (acima).
- [x] Testes vermelhos das causas (`tests/js/acao-reconexao.test.mjs`, 8 de 9 vermelhos; `tests/test_cartao224_reconexao.py`,
  o do grupo vermelho na main) — commit `7c33201d`.
- [x] Correção solo em `acao.js` (envio pendente no aparelho, queda em pt-BR, conciliação) — `44274c24`.
- [x] `app.js`: offline corta o turno, volta concilia, reabrir concilia, logout limpa, sessão só cai com 401 — `550fda61`.
- [x] Grupo: rodada no corpo + 409 `rodada_passou`, rascunho por mesa, queda em pt-BR — `2fbffaba`.
- Nota: os `?v=` do index.html são trocados pelo hash do conteúdo ao servir (`app/estaticos.py`): sem bump manual.
- Peso da primeira tela: 237,5 → 239,0 KB (teto 240).
- [x] Gates: `node --test tests/js/*.test.mjs` 561/561; ruff limpo; `scripts/catraca.py` limpo; vizinhança Python
  (33 arquivos: grupo, sagas, turno, termo, cota, carregando, peso, api) 331 passaram, 16 pulados; checadores de tela
  `checar-ci`, `checar-termo-a1` e `checar-carregando` sem FALHA no servidor da branch.
- [x] Prova no navegador (servidor local real, narrador falso, Playwright) nas 3 réguas, main × branch — tabela abaixo.
- [x] Push por SSH. O PR #740 (draft) foi aberto pelo conector com um corpo provisório, depois de passar dos 15 min.
  A troca pelo corpo final (`conta3-224-pr-corpo.md`) está na fila, na op `pr-cartao224-reconexao-conta3`.
- [x] Resultado em `orquestracao-claude/conta3-224-resultado.md`.
- [x] CI no head `c7da2dd7` (run 52746176406), lido pelo conector: **16/16** — 15 jobs com sucesso, incluindo os dois
  "testes de tela", python 3.12 (grupos 1 e 2), python 3.13, PostgreSQL, js, lint, padrão anti-IA e o portão de
  cobertura de 90%; "balanceamento (só na main)" é pulado. Os commits seguintes mexem só em docs (mapa e esta fase).
- [x] Corpo final aplicado no PR #740. Fica em DRAFT, sem merge.

## Prova no navegador (360×640, 412×892 e 1366×768 — o mesmo resultado nas três)

Script e prints fora do repositório: `orquestracao-claude/tmp-224/ferramentas/prova.cjs` e `tmp-224/prints/{main,branch}/`.

| Cenário | main `52c2222a` | branch |
|---|---|---|
| A · rede lenta, o servidor aplica e a resposta se perde; aba recarregada; o jogador manda o que voltou ao campo | "Failed to fetch"; texto volta; **2 turnos** no servidor | relê na hora: turno na tela, campo vazio; **1 turno** |
| A2 · igual, com a leitura da saga também caída até recarregar | "Failed to fetch"; **2 turnos** | "A conexão caiu. Sua ação está guardada no campo."; ao reabrir, campo vazio; **1 turno** |
| B · sai da rede com a ação no ar e volta (sem recarregar) | nada na queda; depois "Failed to fetch", texto no campo e **o turno aplicado não aparece** | aviso na hora; na volta o turno aparece 1 vez e o campo esvazia; 1 turno |
| C · o pedido nunca chega | "Failed to fetch" + Tentar de novo; 1 turno | "A conexão voltou, mas a sua ação não chegou ao narrador." + Enviar de novo; 1 turno |
| D · rede lenta (0,9 s por pedido), 2 ações | 2 turnos, na ordem | 2 turnos, na ordem |
| E · abertura do jogo sem rede | **sessão apagada**, "Entre de novo.", não volta | sessão fica; "Sem conexão com a Guilda. O jogo abre sozinho quando a conexão voltar."; o saguão abre sozinho |

O aviso é o mesmo componente de antes (`#acao-aviso`, botão `.acao-tentar`): nenhum CSS novo; regra 10 intacta.

## Limites (nomeados)

- A conciliação compara o **último** turno aplicado (`ultimoIdTurno`). Duas abas jogando a mesma missão ao mesmo tempo
  podem confundir esse caso raro; a trava `ocupado` do servidor continua valendo.
- Recarregar a página no meio da missão pousa no saguão, como já era por decisão ("a missão salva espera em Em
  andamento"); a missão reabre com um toque e o texto e o envio estão lá.
