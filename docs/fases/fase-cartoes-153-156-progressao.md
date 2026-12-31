# Cartões 153 + 156: o Farol em mesa não libera o jogador novo

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/cartoes-153-156-progressao`, base `main`
`57d5a0e5`. Conta 3. Sem push, PR ou merge: a mesa publica.

## Sintomas (Quati, mesa do Farol com o trio, 24/12)

- **153.** Depois do Farol concluído (o Histórico mostra), as missões Rank E seguem "Bloqueada · concluir a primeira
  missão" e o convite de mesa diz "Nenhum herói seu pode entrar nesta mesa ainda".
- **156.** O botão Aceitar do convite de mesa não tem efeito. Provável mesma raiz: o herói não é reconhecido como
  liberado.

Fora do escopo: o logout ao recarregar a página (outro cartão).

## Regra que não muda

Farol → Prova → Rank E. Herói que não concluiu o Farol continua vendo "concluir a primeira missão". Nada de liberar
Rank E direto nem de mexer na régua da Guilda.

## Andamento

- [x] Passo 0: documento da fase (este commit).
- [x] Passo 1: reprodução. Rodada 1 (mesa direta) paga os dois; rodada 2: reproduz na variação (g), conta com 2 heróis.
- [x] Passo 2: correção mínima na raiz (`f7351237`): `/api/grupos` traz o `personagemId` da conta na mesa; `doHeroi` compara.
- [x] Passo 3: testes-trava (ver "Testes-trava" abaixo), antes/depois registrado.
- [x] Passo 4: gates (números na seção Gates).
- [x] Entrega: `~/workspace/orquestracao-claude/cartoes-153-156-resultado.md`.

## Reprodução

Script fora do repositório: `~/workspace/orquestracao-claude/cartoes-153-156-tmp/repro.py` (API com o narrador falso,
duas contas novas + uma terceira com rank E para abrir a segunda mesa, Livro-caixa).

### Rodada 1: caminho direto da mesa (SQLite e PostgreSQL 16)

Farol em mesa, anfitrião + convidado, a rodada final fecha com `encerrado/vitoria`. **Os dois heróis são pagos**:

| Herói | `guilda.feitos` | `conclusoesXp` | `descobriu_guilda` | portão | Livro-caixa `faltam` |
|---|---|---|---|---|---|
| Anfitrião | missao + chefe (farol) | `{farol-de-vespera: 1}` | True | Prova | fazer a Prova da Guilda |
| Convidado | missao + chefe (farol) | `{farol-de-vespera: 1}` | True | Prova | fazer a Prova da Guilda |

Igual em SQLite e em PostgreSQL. A suspeita (a) (visão sem `roteiroId`) cai: a visão leva o `roteiroId` e o feito
"missao" é gravado. A gravação não some ao fim da mesa nem ao voltar ao quadro.

**Achado do 156 nesta rodada:** mesmo com o Farol pago, o convite do Livro-caixa vem com `herois: []` e o Aceitar
dá 409 "Falta: fazer a Prova da Guilda". É o portão funcionando: entre o Farol e a Prova o herói não pode nenhuma
mesa (a Prova é só solo, `mesa_missoes.aceita_mesa`). O teste-trava do 156 pedido no brief ("herói elegível na
mesa do Livro-caixa depois do Farol") contradiz a regra Farol → Prova → Rank E. Divergência nomeada; ver decisão abaixo.

**Decisão da mesa (25/12):** o portão Farol → Prova → Rank E é desenho do Erick e não se afrouxa. O teste-trava do
156 passa a ser: (i) herói que concluiu o Farol em mesa e a Prova solo aparece elegível em `convites_novos` de outra
mesa, e o aceitar assenta o membro; (ii) antes da Prova, a lista de missões mostra a etapa da Prova (não "concluir a
primeira missão") para quem concluiu o Farol em mesa.

### Rodada 2: as outras formas de a mesa do Farol terminar (SQLite)

Script: `~/workspace/orquestracao-claude/cartoes-153-156-tmp/repro2.py` (um cenário por função). "Histórico vê" é a
linha da mesa em `/api/grupos` (estado, resultado, meuEstado), que é de onde a aba Histórico lê "Concluída".

| Cenário | Mesa | Quem foi pago | Quem ficou com "concluir a primeira missão" | O Histórico mostra a mesa a quem não foi pago? |
|---|---|---|---|---|
| (a) trio (anfitriã + 2 convites de amigo) | vitoria | os 3 | ninguém | n/a |
| (b) convidado pelo link da sala | vitoria | os 2 | ninguém | n/a |
| (c1) trio, a anfitriã sai no meio, a mesa segue | vitoria | os 2 que ficaram | a que saiu | não (`saiu` sai da lista) |
| (c2) trio, o Quati sai no meio (re-convite: 409 "já começou") | vitoria | os 2 que ficaram | o Quati | não |
| (c3) a anfitriã encerra para todos | encerrada | ninguém | os 2 | mostra "Encerrada", não "Concluída" |
| (d) trio, o Quati sem ação na rodada final (`/narrar`) | vitoria | os 3 (o Quati com 0 de 8 turnos) | ninguém | n/a |
| (e) derrota numa mesa, vitória numa segunda mesa | derrota → vitoria | os 2 (feito `derrota` não queima a chave: ela é por mesa) | ninguém | n/a |
| (e2) um herói cai no meio, a mesa vence | vitoria | os 2 | ninguém | n/a |
| (f) Farol por entrada de campanha/saga | — | — | — | o Farol não é ato de saga nem de campanha de mesa (`saga_do_ato` None; nenhuma `HISTORIAS` o contém): só existe como missão embrulhada |
| **(g1) conta com 2 heróis, aceita pelo aviso** (o padrão é o 1º herói) | vitoria | o herói 1 | **o herói 2** | **sim** |
| **(g2) conta com 2 heróis, entra pelo link** (o servidor senta o 1º que serve) | vitoria | o herói 1 | **o herói 2** | **sim** |
| **(g3) herói criado depois, joga a mesa com o 2º** | vitoria | o herói 2 | **o herói 1** | **sim** |

Em todos os cenários de um herói por conta, **o servidor paga quem estava sentado na rodada final** e só grava
`vitoria` com `recompensaElegivel` (a única gravação de `vitoria` está em `grupo_narracao._narrar`, seguida de
`_pagar_a_noite`). Não existe caminho que grave a mesa concluída sem pagar quem estava nela.

**A variação que reproduz o sintoma exato é a (g):** a progressão é por herói, mas a tela conta a mesa para a conta.

- `/api/grupos` (`grupo_mesa._resumo`) não diz com qual herói esta conta sentou na mesa.
- `static/aventuras.js` `doHeroi`: para mesa, `p.mesa.meuEstado === "aceito"`, sem olhar o herói. O comentário diz
  "as do herói escolhido"; para o solo ele compara `personagemId`, para a mesa não tem como.
- Efeito no herói que NÃO sentou: o cartão do Farol vira "Concluída" (some de Para jogar; em Todas aparece Concluída),
  o Histórico mostra a mesa "Concluída", e as Rank E seguem "Bloqueada · concluir a primeira missão", que para esse
  herói é verdade. O convite da segunda mesa diz "Nenhum herói seu pode entrar" porque o herói pago está entre o
  Farol e a Prova e o outro nem fez o Farol. É o 153 e o 156 como o Quati relatou.
- Pendente de confirmação com o Quati (a mesa pergunta): a conta dele tinha mais de um herói, ou o herói do topo
  não era o que sentou na mesa? Sem dados de produção neste ambiente; o QA de 25/12 lista só "Sombra (nv 1)".

Descartadas nesta rodada (procuradas, sem caminho que reproduza): exceção no meio do pagamento (nenhum ponto que
dependa do estado do herói); regravação da ficha por cópia velha (as rotas de ficha leem e gravam na mesma
requisição, sem espera longa; um turno solo concorrente do mesmo herói é teórico e não reproduz o sintoma).

## Correção (`f7351237`)

- `app/grupo_mesa.py` `_resumo`: a linha da mesa ganha `personagemId`, o herói desta conta quando o convite foi
  aceito (convite pendente: `""`).
- `static/aventuras.js` `doHeroi`: a mesa só conta para o herói do topo se for o herói que sentou nela.
- O portão (`app/guilda.py`) e o pagamento da mesa não mudam. O Histórico continua mostrando as mesas da conta, com
  os nomes dos heróis que jogaram.

## Testes-trava

| Teste | Sem a correção | Com a correção |
|---|---|---|
| `test_153_farol_em_mesa_abre_a_prova_para_anfitriao_e_convidado` | passa (guarda: o servidor já pagava) | passa |
| `test_156_farol_em_mesa_e_prova_aceita_o_convite_de_outra_mesa` (decisão da mesa, i) | passa (guarda) | passa |
| `test_153_a_mesa_diz_com_qual_heroi_a_conta_sentou` (variação g; também cobre a decisão ii) | **falha** (`KeyError: 'personagemId'`) | passa |
| `test_convite_nao_aceito_nao_tem_heroi_na_linha_da_mesa` | **falha** (`KeyError`) | passa |
| `tests/js/mesa-do-heroi.test.mjs` "a mesa do outro herói da conta não conclui o Farol do herói do topo" | **falha** (`concluida` ≠ `disponivel`) | passa (4/4) |

## Gates

- `ruff check` nos arquivos tocados: limpo. (`ruff format --check` acusa `app/grupo_mesa.py` igual na base; a CI só
  roda `ruff check app`.)
- `scripts/catraca.py`: exit 0 (54 funções acima de 12 de complexidade, igual à base; mypy no motor 0 erros).
- Trava do Padrão Anti-IA (`scripts/anti-ia/trava_padrao.py --base 57d5a0e5`): exit 0, nenhum CSS nem texto coberto
  pelo Vale mudou.
- `node --test tests/js/*.test.mjs`: 0 falhas.
- Suíte focada + vizinhança: 52 arquivos (portão, progressão, guilda, grupo/mesa/convites/saguão, aventuras, amigos,
  sala/link) **666 passed**; os que leem `static/aventuras.js` + peso da primeira tela, 14 arquivos **170 passed**; o
  resto dos que leem `aventuras.js`, 16 arquivos **200 passed**. `test_guilda_jornada.py` (só solo) à parte:
  **3 passed** (43 min aqui pela carga da máquina; 73 s na CI).
- Prova visual: servidor falso próprio (porta 8783), semente `cartoes-153-156-tmp/semear_prova.py`, captura
  `cartoes-153-156-tmp/telas/capturar.mjs`, prints em `cartoes-153-156-tmp/provas/`, nas 3 telas (360×640, 412×892, 1366×768): o antes/depois
  do "Sombra Nova" em Para jogar (antes o Farol some e só sobram as trancadas com "concluir a primeira missão";
  depois o Farol está lá), o herói da mesa com a Prova em "Comece por aqui", e o aviso do convite do Livro-caixa do
  Bambu (Farol em mesa + Prova) com "Você vai com Alexandrina" e o Aceitar.
