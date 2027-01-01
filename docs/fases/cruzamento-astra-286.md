# Cartão 286 — Cruzamento da Astra (pilha A × produção), auditoria de código

Conta 2 · branch `caju/cartao286-cruzamento-astra` · base main `2f85c8c6` (01/01/2027).
Brief: `briefs-fila-01-01/brief-conta2-286-astra.md`. Auditoria de código, **sem jogar**.

## Checkpoint vivo

- [x] 1. Achar a lista da pilha A e o resultado da Astra.
- [x] 2. Provar no código os itens nomeados "a confirmar" e "parcial".
- [x] 3. Tabela dos 77 cartões da pilha A contra a main `2f85c8c6`.
- [x] 4. Push da branch + relatório em `comentarios/286-conta2-20270101-1600.md`.

## Divergência do brief (aviso principal)

O brief pede "os 17 a confirmar" e "os 10 parciais". **A lista item a item da Astra não existe
em nenhum lugar acessível**: o detalhe do cartão 286 no Painel diz "Relatório completo ficou na
conversa do Codex (o download do anexo falhou); este cartão guarda os totais e o lote de
Publicação". Busca feita em `~/workspace/orquestracao-claude/` (triagem, relatórios, briefs), nos
dumps do Painel (`space_data/painel-de-controle-rpg-multiverso/.previews/`, `/tmp/jarvis-tool-output-*`)
e nas conversas exportadas em `~/workspace/agents/`: só aparecem os totais.

O que a Astra nomeou (produção `eeaeea12`, 26/12 ~15:23):

- NO AR (14 do lote Publicação): #14, #83, #108, #119, #147, #153, #156, #158, #161, #170, #188, #212, #215, #274; fora do lote: #198 (via #622).
- PARCIAL (3 de 10): #12, #270, #205.
- NÃO CONFIRMADO (2 de 17): #213, #128.
- NÃO ENTREGUE (4 de 31): #72, #150, #163, #177.

Sem os outros 15 "a confirmar" e os outros 7 "parciais", este documento faz o que dá pra provar:
(a) auditoria a fundo dos 5 nomeados; (b) os **77 cartões da pilha A** (lista de
`triagem-26-12.md`) cruzados com a main de hoje, com commit/PR e arquivo de evidência. Os 17 e
os 10 estão necessariamente dentro desses 77 (a Astra contou 81; os 4 a mais não são
identificáveis).

## 1. Os 5 itens que a Astra nomeou como "a confirmar" ou "parcial"

| # | Astra (26/12) | Estado provado no código (main `2f85c8c6`) | Evidência | O que falta exatamente |
|---|---|---|---|---|
| 213 | A CONFIRMAR | **Implementado** (e reforçado depois) | #615 `b81485a4` (já estava na produção `eeaeea12`): `app/engine/intencao.py:316` `sem_ataque` (ataque que a IA inventou vira a ação declarada; observar/investigar/conversar rolam a perícia certa; se deslocar não rola). Reforços: #640/280 (investigar ≠ Vigor), #725/315, #726/314, #841/406 (negação "sem atacar" ≠ atacar), #870/415 (verbo ofensivo fora da lista vira ataque básico). Trava: `tests/test_cartao213_acao_livre_boneco.py` (5 testes, inclusive pela API da Prova, linha 171). | Código: nada. Prova jogada: o Quati (31/12) viu observar virar Percepção 7+4 vs CD 12 (a regra funciona), mas o trio relatou de novo "sem atacar virou ataque", e isso só foi fechado pelo #841 (01/01). Volta pro trio jogar a Prova da Guilda na produção com o #841 e o #870. |
| 128 | A CONFIRMAR | **Implementado no código; falta uma operação em produção** | #561 `cf8b17a1`: `app/wallet.py:20-36` (missão, saga, noite em grupo e rotina pagam só Runas), `app/recompensa.py:172` (`diamantes: None`). Créditos de Diamante só em `app/pagamentos_store.py:308` (compra), `:407` (contestação devolvida) e `app/carteira_admin.py:31` (administrador). Trava que varre `app/**/*.py`: `tests/test_diamantes_so_compra.py:116`. 2ª volta #718 `e07c3077`: `estornar_diamantes_de_missao` em `app/wallet.py:51`, comando `python -m app.carteira_admin estornar-missao` (`app/carteira_admin.py:43-50`). | Rodar o `estornar-missao` uma vez no servidor. Isso mexe no saldo de contas reais e é decisão do Erick (`docs/fases/fase-diamantes-128-jogado.md:42`). Não há marcador no repositório que diga se já rodou. Prova jogada: concluir missão e a Prova em produção e ver o saldo de Diamantes parado. |
| 12 | PARCIAL | **Implementado no código; falta a medição em produção** | #574 `6904506f` (bot: síntese em paralelo + aquecimento), #579 `6745ed43` (pré-síntese no servidor ao gravar), #691 `3c8801a8` (cartão 274: pré-síntese em sequência + aquecimento no boot). Hoje: `app/voz_servidor.py:339` `presintetizar`, `:386` `aquecer`, `:239` log "modelo carregado"; `app/rotas_voz.py:29` + `app/factory.py:249` aquecimento no boot; `bot-discord/narracao.py:194` log "primeira frase da narração na fila". | Ninguém registrou a medição de produção que fecha o cartão (`docs/fases/fase-cartao274-voz-latencia.md`, "Checkpoint"): contar nos logs `aquecida no boot em Xs` e `primeira frase da narração na fila em Xs` e comparar a cauda acima de 1 s e de 2 s. Prova ao vivo na call do Discord. O achado do Quati (31/12: botões desligados enquanto a voz lê, texto grudado) é da voz no site, coberto depois por #660/295, #661/293 e #857/400, e também vai pra prova jogada. |
| 270 | PARCIAL | **Implementado, com 4 exceções de propósito** | #621 `a7c57e9a`: o palco de tela cheia abre já na espera do clique, com o "Lançar o d20" (`static/mesa/mesa-jogo.js` importa `criarTelaCheia`/`esperarFolha` de `static/rolagem-tela-cheia.js`). Depois: #660/295, #672/295 (tela cheia nunca prende), #731/320, #812/367 (leitor de tela). Mapa de caminhos: `docs/fases/fase-cartao270-rolagem-tela-cheia.md`. | Seguem fora da tela cheia, todos de propósito: (1) o dado de vida da subida de nível (`static/vida-nivel.js:104`, `abrirLanceAvulso` num diálogo próprio); (2) a prévia da Loja (`static/mesa/colecao.js:140`, `telaCheia: false`); (3) movimento reduzido do sistema (`static/rolagem-tela-cheia.js:71` devolve `null` e a rolagem fica inline); (4) folha do palco sem carregar em 1,2 s (rede ruim) também fica inline. Se o Erick quiser tela cheia "sempre", o (1) é o único que é rolagem de jogo. Decisão dele. |
| 205 | PARCIAL | **Parcial, confirmado no código** | #605 `64189b2b`: validação em português no lugar do balão do navegador (`static/app.js`, ouvinte de `invalid`); Aparência das páginas de texto no fluxo (`styles.css`). | Regra 10, exatamente o que a sessão deixou "para a mesa" (`docs/fases/fase-varredura-entrada.md`) e que **segue na main**: (a) moldura dupla do formulário da Entrada em `static/gravura.css:663-669` (`outline` + 2 sombras `inset`) com borda em cada campo em `static/gravura.css:2588-2591`: tirar a moldura do formulário; (b) Aparência caixa dentro de caixa no celular: grupo de abas com borda em `static/ux.css:2721`, que só perde a borda no desktop (`ux.css:2750`). |


## 2. Os 77 cartões da pilha A contra a main `2f85c8c6`

Método: (1) `git log` da main com `--grep` do número do cartão ("Cartão N", "cartões N/M");
(2) para os cartões sem commit, busca pelo número do PR e por palavra-chave; (3) para cada PR
em draft no Painel, conferência de que ele (ou outro PR do mesmo cartão) está de fato na main;
(4) leitura do detalhe do cartão no Painel (dump de 01/01 19:05) pra registrar o que falta.
Marcador de produção: o repositório não tem um (nenhum SHA de build no `app/`). O deploy é
automático a partir da main desde 26/12 (cartão 214), então "na main" ≈ "no ar", mas cada prova
jogada confere isso.

**Resumo:** 64 implementados · 7 parciais · 1 ausente · 5 sem código próprio (desdobrado, resolvido por outro PR, premissa errada, não reproduzido ou plano).
No Painel, 76 dos 77 estão **concluídos** (só o 139 está em "aguardando"). Pelo código, o **161**
foi baixado sem a correção na main, e 7 parciais foram baixados com sobra registrada.

| # | Cartão | Estado provado no código | Evidência (PR · commit · arquivo) | O que falta / volta pro trio QA |
|---|---|---|---|---|
| 12 | Voz: pré-síntese no servidor | IMPLEMENTADO | #574, #579, #691 | Medição de produção nos logs + prova ao vivo (ver seção 1). |
| 14 | Krampus: Diário nasce vazio | IMPLEMENTADO | #557 `8d47523d`; `tests/test_krampus_diario_vazio.py` | Prova jogada antes de 06/01 (fim do evento). |
| 21 | Botões demais / nomes repetidos | IMPLEMENTADO | #546 `87f29e2f`, #591, #833 `eb952bfe` | Prova do lote. |
| 34 | Batalha: fim da rolagem infinita | IMPLEMENTADO | #809 `1b2580a9` (o #456 original nunca mergeou) | Prova: oferta de Inspiração no treino e no duelo. |
| 72 | Orçamento de turnos: teto e medição | PARCIAL | #566, #578, #830 `6f61b9b7`, #832 `29ffdac1` | Itemização dos turnos no desfecho: o próprio #832 deixou pra um PR seguinte, que não existe na main. |
| 74 | Mesa/tabuleiro e botões no celular | IMPLEMENTADO (por outro caminho) | #619 `4c71ece6`, #617, #701 `5b77ca91`; o #552 original (Loja → Visuais enxuta + checador) **não** está na main | Prova no celular: a Loja → Visuais nas 3 réguas. |
| 83 | Termo de conduta vira link | IMPLEMENTADO | #453 `25f72ee3` | O Quati (31/12) não achou os Termos no menu da conta **logado**. A correção é no cadastro (deslogado): refazer a prova na tela de criar conta. |
| 106 | Cerimônia da Prova (jogador novo) | IMPLEMENTADO | #688 `8dc95f70` | Prova jogada com conta nova até o fim da Prova. |
| 108 | Auditoria anti-cara-de-IA | IMPLEMENTADO (processo) | #519, #523 (trava no CI); relatório `auditoria-108-rodada-nova-30-12.md` | As frentes F1–F11 do relatório são cartões próprios; não é código deste cartão. |
| 114 | Bambu: técnica sem PE, punhos 0, toast, turno | PARCIAL | #687 `2968e403` (só a fatia A: técnica acha o ataque e cobra PE) | Faltam 3 fatias sem commit na main: punhos com dano 0, toast residual, turno cobrado em falha (o Painel diz que precisam de cartão próprio). |
| 117 | Auditoria da Árvore | PARCIAL | #486, #494, #694 `6abb0267` (ARV3–ARV5) | ARV6 = gate visual do Erick, sem código. |
| 119 | F3: tokens de CSS | IMPLEMENTADO (programa por fatias) | #533, #549, #551, #558, #576, #689 | Fatias futuras são cartões próprios. |
| 128 | Diamante só de compra | IMPLEMENTADO + estorno rodado | #561, #718; estorno rodado 29/12 (`estorno-128-producao.md:42-50`: 34 contas, 1.221 Diamantes) | Prova jogada: Prova da Guilda + Feira sem +5 Diamantes (ver seção 1). |
| 131 | Anti-spoiler (Duet da Saya) | IMPLEMENTADO | #516, #543, #782 `13f73a57` | Reteste jogado da Sol. |
| 132 | Faixa 'Você lidera a liga' vaza | PARCIAL | O vazamento de 6 px foi fechado por #793 `60edabb6` (`static/rankings.css:193`, `box-sizing: border-box`). A correção própria (#709, branch `conta2/132-faixa-liga`, `c3f2c962`) **não** está na main. | Regra 10: a faixa segue como caixa com borda dentro do cartão Minha posição (`static/rankings.js:297` usa a classe `rk-duelo`, com borda em `static/rankings.css:189-191`). O #709 tirava essa classe e deixava a frase como linha do cartão. |
| 136 | ECHO nas mesas de grupo | IMPLEMENTADO | #562 `0eea8ffe` | Sol (29/12): PARCIAL, 'ECHO com chat duplicado'. Prova jogada em grupo. |
| 139 | Plano de correção do Bambu | AGUARDANDO (plano) | Correções mergeadas: #516, #517, #518, #526, #527, #530, #531, #535 | Só fecha com os retestes jogados listados no cartão. |
| 140 | Saga bloqueada por mesa ativa | IMPLEMENTADO | #528, #710 `f35d117b` | Prova da troca de anfitrião. |
| 142 | Escolta não conclui | IMPLEMENTADO | #517, #712 `59e21914` | Reteste jogado da Escolta. |
| 143 | Vitrine mostra manequim | IMPLEMENTADO | #524 `b0967e0b` | Prova na folha do jogador (Rankings). |
| 145 | Bambu: 9 pontos mobile | SEM CÓDIGO (desdobrado) | Defeitos viraram os cartões 275–278 | Nada neste cartão. |
| 147 | Sala: criador recebe convite | IMPLEMENTADO | `d0f0df2a` (parte 2), #575 | Sol (29/12): FALHA/PARCIAL, o convite não dá retorno e o convite do Quati não chegou. Prova jogada com 2 contas. |
| 148 | Importador: só entra missão jogável | PARCIAL (por desenho) | #685 `c0ac117b`: desenho P1–P8 + esqueleto do detector | Calibrar a régua P1–P8 é decisão do Erick. Não é jogável pelo trio. |
| 150 | Motor lê a ação errado | IMPLEMENTADO | #530, #573, #642, #809 | Reteste dos 4 casos. |
| 151 | Logout impossível (Quati) | IMPLEMENTADO | #717 `117efa80` | Prova em paisagem. |
| 152 | Achados do Farol | IMPLEMENTADO | #564, #567, #575, #577 | Prova do lote no Farol. |
| 153 | Trava do jogador novo | IMPLEMENTADO | #569 `8b33c1da` | Prova com conta nova. |
| 156 | Aceitar convite sem efeito | IMPLEMENTADO | #569, `d0f0df2a` | Prova com 2 contas. |
| 158 | Narrador perde o fio e trava | IMPLEMENTADO | #636 `f5c965c1`, #803 `15a37aa6` | Prova da Prova da Guilda, solo e mesa. |
| 160 | Estado vaza entre missões | PARCIAL | #654 `d4cc6b47` (rascunho entre mesas); título do mapa pelo #797 | Sem commit na main: toast velho, PV atrasado, voltar do navegador (Painel, vigia 28/12). Sol (29/12): FALHA. |
| 161 | Ideias/Seguir desabilitados na vez | **AUSENTE** | A correção (PR #739, branch `caju/cartao161-botoes-vez`, `212c4f8c`, `9e266648`) **não** está na main: `atalhos-motivo`, `MOTIVO_ENVIO_SOLO` e `grupo-atalhos-motivo` não existem em `static/`. O Painel marca o cartão como concluído. | Mergear o #739 (rebase sobre a main; o #775 mexeu na tela da missão) ou provar jogando que o #775 resolveu. **Corrigir a baixa do Painel.** |
| 163 | Marco avança com teste falho | IMPLEMENTADO | #565 `f7585066` | Reteste jogado. |
| 164 | Recompensas com valores impossíveis | IMPLEMENTADO | #735 `ddebd32b` | Prova no desfecho. |
| 166 | Combate: bônus e dano inconsistentes | IMPLEMENTADO | #720 `8c353013` | Reteste da Sol no Livro-caixa. |
| 167 | Árvore e mapa ilegíveis | IMPLEMENTADO | #727 `f6b62e4a` | Prova do lote. |
| 168 | Avisos e ranking duplicado | IMPLEMENTADO | #586 `8ef30ee7` | Prova do lote. |
| 169 | Descoberta quebrada | IMPLEMENTADO | `ea66f80b` | Reteste do trio. |
| 170 | Turnos: quase o dobro do anunciado | IMPLEMENTADO | #566, #578, #581, #612 `eeaeea12` | A itemização está no 72. |
| 172 | Lote de texto e superfície | IMPLEMENTADO | Entrega 25/12 (6 itens) + #797 `2b45c2bf` | Prova do lote. |
| 173 | Novidades parada e voltar errado | IMPLEMENTADO | #650 `3befe8de`, #729 `fdd2af96` | Prova do lote. |
| 174 | Rank S diz 'Rank A exigido' | IMPLEMENTADO | #764 `db0be24d` | Decisão do Erick pendente no corpo do PR (herói B–E). |
| 175 | Tutorial cobre a folha no 360 | RESOLVIDO POR OUTRO PR | #721 `8797c47d` (tutorial fora do `position: fixed`) | Prova no aparelho do Erick. |
| 177 | Torre recusa herói de pé | IMPLEMENTADO | #653 `2c489ad2` | Reteste na Torre (a reconstrução é o 299). |
| 178 | Amigos: vão no topo e losango | IMPLEMENTADO | #733 `38f8e523` | Prova do lote. |
| 180 | Chip 'Sombras' do Bestiário | IMPLEMENTADO | #592 `87acbda8` | Sol não achou o Bestiário: refazer a prova. |
| 181 | Banner de arte plana | SEM CÓDIGO (premissa errada) | #690 revertido pelo #696 `64428f31`, por decisão do Erick | Nada. |
| 182 | Coleção e prêmios do Bestiário | IMPLEMENTADO | #695 `7d8f292f` | Prova do lote. |
| 183 | Losango ◆ com régua única | IMPLEMENTADO | #699 `3cc1d910` | Prova nas 3 réguas. |
| 184 | Botões '?' sem rótulo | SEM CÓDIGO (não reproduzido) | Conferência ao vivo do Codex (29/12) | Reabre se um '?' órfão aparecer. |
| 186 | Licença SRD órfã | IMPLEMENTADO | #617 `22e270df` | Sol não achou a Licença: provar nos Créditos. |
| 187 | Árvore maior que a tela | IMPLEMENTADO | #706 `55613eeb` | Prova nas 3 telas. |
| 188 | Texto cru de sistema | IMPLEMENTADO | #609 `3c4321a7` | Prova do lote. |
| 189 | Missão: cena vazia e tutorial | IMPLEMENTADO | #721 `8797c47d` | Prova do lote. |
| 191 | Barra fixa corta conteúdo | IMPLEMENTADO | #616 `c3293328` | Prova do lote. |
| 192 | Arte genérica fora da gravura | IMPLEMENTADO | #826 `c6ebd121` (01/01) | Prova da Azagaia e do capuz. |
| 195 | Desfecho: colunas e mapa | IMPLEMENTADO | #681 `d37b138d` | Prova do desfecho. |
| 197 | Mesa/Sala: vagas tracejadas | IMPLEMENTADO | #683 `630c8b5d` | Prova no 412. |
| 198 | Estados vazios sem mensagem | IMPLEMENTADO | #622, #682 | Prova do lote. |
| 200 | Loja: resíduos da vitrine | IMPLEMENTADO | #596, #623, #624, #631, #633 e outros | Prova da Loja completa. |
| 201 | Duelos e Treino | IMPLEMENTADO | #684 `9dcb9bb2` | Prova do lote. |
| 202 | Técnicas na missão | IMPLEMENTADO | #828 `6686831a`, #855 `4747b60a` | Prova na missão. |
| 203 | Rankings: estouros e frase duplicada | IMPLEMENTADO (a confirmar) | #692 `52fb35c5` (Minha posição plana, sem frase repetida), #697 `7afeeee6` (sem 'faltam' negativo) | O estouro '27/2' não tem commit nomeado: confirmar jogando. |
| 204 | Aba Diamantes | IMPLEMENTADO | #638 `57a8a88b` | Passou na prova de 27/12. |
| 205 | Entrada: formulário cru | PARCIAL | #605 `64189b2b` | Regra 10 (ver seção 1): `static/gravura.css:663-669` e `:2588-2591`, `static/ux.css:2721`. |
| 208 | Texto selecionável | IMPLEMENTADO | #618 `d5b98a3a` | Prova no celular. |
| 209 | Achados da frente 167 | IMPLEMENTADO | #704 `9e9c00a1` | Prova do lote. |
| 212 | Combate enxuto: faixa Alvo | IMPLEMENTADO | `6d825263`, #688, #805 `fc128f46` | Sol (29/12): 'bônus instável'; o #805 é posterior. Prova jogada. |
| 213 | Ação livre vira ataque | IMPLEMENTADO | #615 e reforços (ver seção 1) | Prova da Guilda com o #841 e o #870. |
| 215 | Torre: leitura do ranking | IMPLEMENTADO | #611, #655, #656 | Sol: 'Torre sem ranking': a reconstrução é o 299. |
| 222 | Teclado virtual | IMPLEMENTADO | #806 `3c5a09e8` | Prova com o teclado aberto, 360 e 412. |
| 224 | Recuperação de conexão | IMPLEMENTADO | #801 `f818b79a` (o #740 original não entrou) | Prova derrubando a rede no meio da jogada. |
| 268 | Ícone da técnica inteiro | IMPLEMENTADO | `50535759`, #671 `458c0c8e` | Prova nas 3 telas. |
| 269 | Narração na largura da caixa (desktop) | IMPLEMENTADO | `12983788`, #820 `0e1d3dd2` | Prova no desktop. |
| 270 | Rolagem em tela cheia | IMPLEMENTADO (4 exceções de propósito) | #621 e seguintes (ver seção 1) | Dado de vida da subida de nível fora da tela cheia: decisão do Erick. |
| 272 | Loja em tela cheia | IMPLEMENTADO (via 200 F1) | #623 `f5e7bf82` | L2/L4 são decisão do Erick. |
| 273 | Onda 3: revelação do texto final | IMPLEMENTADO | `9d8d3803`, #741 `de3cd00c` | Prova do lote. |
| 274 | Voz: demora pra iniciar | IMPLEMENTADO | #691 `3c8801a8` | Medição de produção + prova ao vivo (ver 12). |

Total de linhas: 77.
