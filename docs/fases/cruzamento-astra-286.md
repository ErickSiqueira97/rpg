# Cartão 286 — Cruzamento da Astra (pilha A × produção), auditoria de código

Conta 2 · branch `caju/cartao286-cruzamento-astra` · base main `2f85c8c6` (01/01/2027).
Brief: `briefs-fila-01-01/brief-conta2-286-astra.md`. Auditoria de código, **sem jogar**.

## Checkpoint vivo

- [x] 1. Achar a lista da pilha A e o resultado da Astra.
- [x] 2. Provar no código os itens nomeados "a confirmar" e "parcial".
- [ ] 3. Tabela dos 77 cartões da pilha A contra a main `2f85c8c6`.
- [ ] 4. Push da branch + relatório em `comentarios/`.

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
| 213 | A CONFIRMAR | **Implementado** (e reforçado depois) | #615 `b81485a4` (já estava na produção `eeaeea12`): `app/engine/intencao.py:316` `sem_ataque` (ataque que a IA inventou vira a ação declarada; observar/investigar/conversar rolam a perícia certa; se deslocar não rola). Reforços: #661/280 (investigar ≠ Vigor), #725/315, #726/314, #841/406 (negação "sem atacar" ≠ atacar), #870/415 (verbo ofensivo fora da lista vira ataque básico). Trava: `tests/test_cartao213_acao_livre_boneco.py` (5 testes, inclusive pela API da Prova, linha 171). | Código: nada. Prova jogada: o Quati (31/12) viu observar virar Percepção 7+4 vs CD 12 (a regra funciona), mas o trio relatou de novo "sem atacar virou ataque", e isso só foi fechado pelo #841 (01/01). Volta pro trio jogar a Prova da Guilda na produção com o #841 e o #870. |
| 128 | A CONFIRMAR | **Implementado no código; falta uma operação em produção** | #561 `cf8b17a1`: `app/wallet.py:20-36` (missão, saga, noite em grupo e rotina pagam só Runas), `app/recompensa.py:172` (`diamantes: None`). Créditos de Diamante só em `app/pagamentos_store.py:308` (compra), `:407` (contestação devolvida) e `app/carteira_admin.py:31` (administrador). Trava que varre `app/**/*.py`: `tests/test_diamantes_so_compra.py:116`. 2ª volta #718 `e07c3077`: `estornar_diamantes_de_missao` em `app/wallet.py:51`, comando `python -m app.carteira_admin estornar-missao` (`app/carteira_admin.py:43-50`). | Rodar o `estornar-missao` uma vez no servidor. Isso mexe no saldo de contas reais e é decisão do Erick (`docs/fases/fase-diamantes-128-jogado.md:42`). Não há marcador no repositório que diga se já rodou. Prova jogada: concluir missão e a Prova em produção e ver o saldo de Diamantes parado. |
| 12 | PARCIAL | **Implementado no código; falta a medição em produção** | #574 `6904506f` (bot: síntese em paralelo + aquecimento), #579 `6745ed43` (pré-síntese no servidor ao gravar), #691 `3c8801a8` (cartão 274: pré-síntese em sequência + aquecimento no boot). Hoje: `app/voz_servidor.py:339` `presintetizar`, `:386` `aquecer`, `:239` log "modelo carregado"; `app/rotas_voz.py:29` + `app/factory.py:249` aquecimento no boot; `bot-discord/narracao.py:194` log "primeira frase da narração na fila". | Ninguém registrou a medição de produção que fecha o cartão (`docs/fases/fase-cartao274-voz-latencia.md`, "Checkpoint"): contar nos logs `aquecida no boot em Xs` e `primeira frase da narração na fila em Xs` e comparar a cauda acima de 1 s e de 2 s. Prova ao vivo na call do Discord. O achado do Quati (31/12: botões desligados enquanto a voz lê, texto grudado) é da voz no site, coberto depois por #660/295, #661/293 e #857/400, e também vai pra prova jogada. |
| 270 | PARCIAL | **Implementado, com 4 exceções de propósito** | #621 `a7c57e9a`: o palco de tela cheia abre já na espera do clique, com o "Lançar o d20" (`static/mesa/mesa-jogo.js` importa `criarTelaCheia`/`esperarFolha` de `static/rolagem-tela-cheia.js`). Depois: #660/295, #672/295 (tela cheia nunca prende), #731/320, #812/367 (leitor de tela). Mapa de caminhos: `docs/fases/fase-cartao270-rolagem-tela-cheia.md`. | Seguem fora da tela cheia, todos de propósito: (1) o dado de vida da subida de nível (`static/vida-nivel.js:104`, `abrirLanceAvulso` num diálogo próprio); (2) a prévia da Loja (`static/mesa/colecao.js:140`, `telaCheia: false`); (3) movimento reduzido do sistema (`static/rolagem-tela-cheia.js:71` devolve `null` e a rolagem fica inline); (4) folha do palco sem carregar em 1,2 s (rede ruim) também fica inline. Se o Erick quiser tela cheia "sempre", o (1) é o único que é rolagem de jogo. Decisão dele. |
| 205 | PARCIAL | **Parcial, confirmado no código** | #605 `64189b2b`: validação em português no lugar do balão do navegador (`static/app.js`, ouvinte de `invalid`); Aparência das páginas de texto no fluxo (`styles.css`). | Regra 10, exatamente o que a sessão deixou "para a mesa" (`docs/fases/fase-varredura-entrada.md`) e que **segue na main**: (a) moldura dupla do formulário da Entrada em `static/gravura.css:663-669` (`outline` + 2 sombras `inset`) com borda em cada campo em `static/gravura.css:2588-2591`: tirar a moldura do formulário; (b) Aparência caixa dentro de caixa no celular: grupo de abas com borda em `static/ux.css:2721`, que só perde a borda no desktop (`ux.css:2750`). |

