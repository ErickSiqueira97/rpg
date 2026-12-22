# Árvore de Habilidades — Lote A1, PR6: A VIRADA (flag ligada pra todos + taxas dos Mestres aprovadas)

Documento vivo da frente (fonte da verdade do andamento). **Atualização 22/12: rebaseada na `main` (`59c3473`),
ver o placar no fim.** Branch `caju/arvore-a1-pr6-virada`, nasceu **empilhada na
branch do PR5** (`caju/arvore-a1-pr5-tiers-area`, PR #387) — mergeia **só depois do #373 (PR4b, respec) e do
#387 (PR5, tiers + área)**, com rebase final na `main` e a base trocada pra `main` antes do merge.
Referências: pacote da Missão 7 do Astra aprovado pelo Erick em 21/12 19:05 ("pode meter bala"); **taxas dos
Mestres CALIBRADAS E APROVADAS pelo Erick em 21/12 20:14** (`arvore-taxas-mestres-21-12/calibracao.md`);
ordem do Erick em 22/12 00:15 ("sobe logo as árvores") e 22/12 01:06 ("prioriza o bot e a árvore") — feedback
de jogador real (Julio, no Facebook): "no combate eu não consegui usar nada além do primeiro golpe; PE não
fizeram sentido".

## O que a virada é (três peças, um PR)

### 1. A flag nasce ligada

`FEATURE_ARVORE` deixa de ser opt-in: sem a variável (ou com ela vazia), a Árvore está **ligada** — no
`load_settings` (`feature_arvore`) e na leitura direta de `arvore.arvore_ligada()`. O desligar continua
existindo como **válvula de escape**: `FEATURE_ARVORE=0` (ou `false`/`nao`/`off`) desliga tudo e o jogo volta
a ser exatamente o de antes da Árvore, sem deploy de código — basta mudar a variável e reiniciar o serviço.

### 2. A migração acontece na porta da Árvore

Ligar a flag sem migrar deixaria o herói antigo com a teia vazia (`temArvore: false`): a função pura
`arvore.migrar` (PR1) existia, mas **nada a chamava no fluxo**. A virada liga a porta: toda rota da Árvore
(estado, aprender, Mestre, respec) garante a migração do herói antes de responder, uma única vez, pela
transação da casa (`store.mutate_character`):

- herança com o teto fechado pelo Erick: **max(PR + 11, 14)** nós acesos (PR = pontos retroativos); o
  excedente vira pergaminho de herança guardado; técnica sem nó na tabela vira Runas pelo valor do
  pergaminho, **creditadas na carteira** com chave de idempotência `migracao-arvore:<heroi>` (nunca duas
  vezes);
- a conferência roda **dentro** da transação (quem já migrou não remigra nem recebe de novo);
- herói novo também passa pela porta: nasce com a Árvore apagada e os pontos retroativos pra escolher.

### 3. Taxas dos Mestres por reserva (a tabela aprovada em 21/12 20:14)

Substitui a tabela provisória única (75/350/750) pela régua por tipo de reserva — 1×/2×/3× da recompensa
líquida do estágio em que cada reserva destrava:

| Reserva | 1º Mestre | 2º Mestre | Mestre final |
|---|---|---|---|
| Plena / Pacto | 75 | 300 | 750 |
| Meia reserva | 150 | 800 | 1.800 |
| Marcial / sem reserva | 75 | — | — |

- Marcial e sem reserva param no círculo 1 (tiers do PR5): os Mestres 2 e final **não existem** pra eles —
  concluir cobra recusa clara, o portão nunca os pede e a tela só mostra o 1º Mestre.
- Fonte única: `arvore.TAXAS_MESTRES` + `arvore.taxa_do_mestre(sheet, mestre)`; motor (concluir, portão do
  aprender, saldo) e tela leem da mesma conta. O valor cobrado fica gravado no histórico como hoje.
- O investimento (3/6/9 nós próprios) não muda.

## Casos-modelo (aceite, provados por teste neste PR)

- **Wendel** (nv 16, rank A, Furioso sem Via, reserva nenhuma): migra sem perder nada — as 13 habilidades
  dele não são técnicas de Árvore e seguem intactas; utilizáveis antes = depois.
- **Tizatto** (nv 10, rank B, Grimório): 24 nós de herança, excesso zero — tudo que ele usava segue aceso e
  utilizável depois da migração.
- Os dois casos passam pela **porta de verdade** (função de garantia da rota), não só pela função pura.

## Fora deste PR

- Provas jogáveis dos Mestres (lote seguinte, como o pacote aprovado manda).
- Alquimia como progressão (fora do A1).
- Responder ao jogador no post: depois do merge + deploy desta virada.

## Placar da verificação

### Rebase na `main` (22/12)

- Branch rebaseada de `aa1ab6e` (head antigo do PR5) para a `main` em `59c3473` (#399, Krampus sem spoiler) —
  agora a base é a `main`, não mais a branch do PR5. **Rebase limpo, zero conflitos** (5 commits reaplicados).
- Commit novo antes do rebase: o teste `test_virada_o_app_padrao_serve_a_arvore_e_migra` (estava pendente no
  worktree) — prova a virada pelo **padrão do `Settings`**, sem passar `feature_arvore`: `/api/saude` responde
  `arvore: true` e o herói legado (caso Tizatto) migra pela porta com os 209 nós na teia.
- Head do código pós-rebase: `22f48a8` (este placar vem no commit de doc logo acima dele).

### Local (a suíte completa é veredito do CI)

| O que rodou | Resultado |
|---|---|
| Família da Árvore + vizinhança: `test_arvore`, `_pr2`, `_pr3`, `_pr5`, `_pr6`, `_respec`, `_tela`, `test_saga_mestres`, `test_fruto_loop_wendel`, `test_krampus_sem_spoiler` (#399), `test_evento_krampus_aberto` (#397), `test_grupo_krampus`, `test_eventos`, `test_postgresql_migration` | **277 verdes, 1 pulado** (o PostgreSQL descartável, que só roda no CI) |
| Vizinhança das técnicas (27 arquivos que tocam técnica/flag: `test_tecnicas*`, `test_magias`, `test_srd52_magias_m1..m4`, `test_hub_tecnicas`, `test_balanceamento_motor`, `test_novato_fluxo`, `test_poderes_no_mundo`, …) | **809 verdes** |
| `ruff check app` + os `.py` tocados pelo PR | limpo |
| `python scripts/catraca.py` | exit 0 (54 funções acima de 12 — sem subir; mypy do motor 0 erros) |
