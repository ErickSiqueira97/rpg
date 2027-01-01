# Cartão 395 — soft-lock: a partida trava sem saída

Conta 3, branch `caju/cartao395-softlock`, a partir da main `0e29ede2` (rebaseada sobre `b3863425`). A mesa abre o PR.

## O pedido

QA (rodo 100%, 31/12): Praga (Bambu), Naufrágio do Corvo-Marinho (Sol+Bambu, mesa) e Sinos solo (relatório
19:35) travam sem ação válida para avançar. Três missões, mesma trava: o defeito é do mecanismo compartilhado de
avanço de marco/cena. Régua do Erick (cartão 409): a correção é no mecanismo E vira checagem do
importador/verificador; a varredura do catálogo zera nesta classe.

## Checkpoint (fonte da verdade)

- [x] Worktree e branch conferidos (main `0e29ede2`).
- [x] Reproduzir a trava pelo motor: Sinos solo pela API com narrador falso, 40 turnos, `turnosSemMarco` em 41,
      0 marcos, nenhuma saída.
- [x] Nomear a causa raiz compartilhada (abaixo).
- [x] Correção no mecanismo + teste focado (`bd5fba69`, `eec6a14c`; catraca `a70d2d83`).
- [x] Checagem nova no verificador (autoconferência do importador + família da varredura 375), zerada: 418 roteiros,
      0 defeitos (`c05e3979`).
- [x] Gates (01/01, retomada pós-reboot): focados 13/13; vizinhança do motor/rotinas/catálogo/importador 964 verdes;
      todo teste que toca `turnosSemMarco`/repetição/`resolve_action`/`falha_repetida` 2211 verdes; varredura 375
      regravada sem diff (família zerada); ruff limpo; catraca rc=0 (mypy no motor 0).
- [x] Push de `caju/cartao395-softlock`. PR: a mesa abre.

## Causa raiz (uma, nas três missões)

Duas redes existiam, e nenhuma cobria o turno parado sem falha:

1. `app/engine/falha_repetida.py` (cartões 294/312): a história só andava com **3 testes falhados seguidos no mesmo
   ponto** (mesmo local, mesmos marcos). O turno que não rola nada (árbitro "sem risco", "nada de novo por esse
   caminho", a repetição "você já fez isso", o olhar geral), o sucesso que não credita o marco e o herói que troca de
   lugar entre as tentativas nunca chegavam a 3.
2. `app/desfecho.py` (fim liberado): `turnosSemMarco` chegava a 8 e punha só a dica; o fim só soltava com um marco
   **impossível** (NPC morto, objeto destruído). Fora disso, dica para sempre.

Solo (`turno_etapas.montar_mundo`), rotinas e mesa (`grupo_narracao`) passam pelo mesmo `resolve_action` e pelo mesmo
`desfecho.atualizar`: é a mesma trava na Praga, no Naufrágio e no Sinos.

## Correção

- `falha_repetida.destravar_parado` + gancho `resolve._andar_se_parado`: no turno que fecha
  `TURNOS_PARADO_PARA_AVANCAR = 10` sem marco (a dica já saiu no 8º), fora da luta, com o fim por decidir, o passo
  pendente da ordem do roteiro anda: identidade pelas pistas declaradas (revelação só se elas não bastarem), travessia
  "por pouco", escolha presa ao passo posta na tela (a saída padrão só se o roteiro declara uma e ela já foi
  oferecida), ou o passo livre creditado com `como = "a história andou (turnos parados)"` no Diário. O chefe nunca é
  pulado. A conta recomeça.
- A repetição ("você já fez isso e nada mudou") conta como turno parado: é o jogador preso tentando de novo. Quando a
  rede dispara nela, a tela mostra só o que andou.
- A régua do Erick (15/12, "rede mínima": o fim só se libera com marco impossível) continua de pé: a rede nova não
  libera o fim, anda um passo por vez.

## Verificador (régua do cartão 409)

`app/caminho_de_avanco.conferir(roteiro)` joga o roteiro só pelo motor, no pior caso: (1) cada passo narrativo anda pela
rede (navio chega pelo motor, escolha escolhida), (2) as pistas declaradas somam o que a identidade pede, (3) com o
chefe vencido o desfecho abre e cada chip fecha a missão pelo `validate_narrator_patch`. Ligado em:
- `scripts/gerar_missao.py` (AUTOCONFERENCIA): missão nova com defeito nesta classe não nasce;
- `scripts/checar_catalogo_375.py`: família "Caminho de avanço"; relatório regravado (só a frase da família, sem
  seção = zerado);
- `tests/test_cartao395_softlock.py::test_a_varredura_do_catalogo_zera_na_classe_caminho_de_avanco`.
Provas de que reprova: pistas que não fecham, passo que nada move, desfecho que não fecha (testes com mutação).

## Divergências do pedido (para o corpo do PR)

- O relatório do QA das 19:35 não estava em arquivo acessível a esta conta; a trava foi reproduzida pelo motor (sonda
  da API com narrador falso) e a causa nomeada pelo código, não pelo passo a passo do QA. Reteste do QA nas três
  missões é a prova jogada que falta.
- O limiar de 10 turnos é escolha minha (8 da dica + 2); calibrável pelo Erick em `TURNOS_PARADO_PARA_AVANCAR`.
- No solo, `turnosSemMarco` não zera com crédito só do motor (o `antes` do `desfecho.atualizar` é o mundo já resolvido
  pelo motor); a rede pode andar um passo depois de um avanço só de motor. Não mexi nisso nesta frente.

## Diário

- 31/12 noite: sonda da API (Sinos) provou 41 turnos parados; rede + verificador + testes commitados.
- 31/12 ~22:05: reboot da VM matou a sessão antes do push (worktree limpo, nada perdido).
- 01/01: retomada; gates fechados e push.
