# Fase: motor obedece a ação livre (cartão 213)

Relato do Erick (26/12 ~11:08), Prova da Guilda, luta com o Boneco de Aferição: ditou "tento observar em volta"
no campo livre e o personagem bateu no boneco. "Qualquer outra ação ele continua batendo."

Branch `caju/motor-acao-livre`, da main `bc48cd80` (#608). Conta 3.

## Checkpoint

- [x] 1. Reprodução pela API (Prova até a luta, 4 ações no campo livre, 4 árbitros falsos)
- [x] 2. Causa raiz e escopo
- [x] 3. Correção na causa
- [x] 4. Regressão (4 casos + vizinhança verde, ruff, catraca)
- [x] 5. Commits + push SSH
- [x] 6. Fila de publicação (op `push-pr-motor-acao-livre-213`, pronta para a mesa abrir o PR)
- [x] 7. Relatório da noite + `motor-acao-livre-resultado.md`

## 1. Reprodução

Script `tmp-motor/repro_boneco.py` (fora do repositório): `create_app` falso, Prova da Guilda até a etapa de combate,
depois as 4 ações. Árbitros: `honesto` (intenção certa), `atacante` (a IA diz "ataque" para tudo, duas chamadas),
`reserva` (JSON ilegível) e `unica_atacante` (chamada única, o padrão de produção `NARRADOR_CHAMADA_UNICA=1`,
com a IA dizendo "ataque" e já escrevendo a narração do golpe).

| Ação | honesto | atacante | unica_atacante (produção) |
|---|---|---|---|
| tento observar em volta | Percepção | **teste de Força** | **teste de Força + narração "seu golpe acerta o Boneco"** |
| converso com a Quitéria | vez sem ação | **teste de Força** | **teste de Força + narração do golpe** |
| me afasto do boneco | zona → longe | zona → longe + **Força** | zona → longe + **Força + narração "seu golpe passa raspando"** |
| ataco o boneco | ataque | ataque | ataque |

O motor nunca rolou ataque nem tirou PV do boneco nas 3 não-ofensivas, mas a tela contava o golpe: a narração que
a IA escreveu para o ataque que ela imaginou ia para o jogador.

## 2. Causa raiz

Duas falhas encadeadas:

1. `app/narrador_unico.py`, `narracao_escolhida`: na chamada única a IA escreve antes `narrativa.sucesso` e
   `narrativa.falha` do teste que ELA previu. A função só conferia sucesso/falha da rolagem, não se o motor rolou o
   mesmo tipo de ação. A IA previu ataque, o motor corrigiu para outro teste, e a narração do golpe saía mesmo assim.
2. `app/engine/acao_fontes.py`, `_sanity_intent`: "ataque sem verbo de ataque" (`ataque_sem_pedido`) virava
   teste do atributo que a IA tinha escolhido PARA O ATAQUE (Força), e isso acontecia ANTES de
   `intencao.corrigir`, cujas regras (investigar/social não é ataque) só olham intenção ofensiva. Resultado:
   observar, conversar e afastar viravam teste de Força.

Escopo: não é da Prova nem do Boneco. Vale para toda luta (missão, saga, mesa) em que a IA rotula como ataque uma
ação que não é. A parte 1 vale para qualquer turno da chamada única em que o motor corrige a intenção da IA.
`prova.py`, `chamado.py` e `combate_vivo.py` não forçam ataque.

## 3. Correção

Na estrutura da intenção, sem lista de exceções por frase:

- `app/engine/intencao.py`: a leitura da ação declarada saiu de `corrigir` para `acao_declarada` (investigar →
  Investigação; perceber o entorno → Percepção; conversar → Persuasão/Intimidação, como já era para interrogar). A
  família "perceber" (`PERCEBER`: observar, olhar em volta, vigiar, escutar, espreitar) se separou de "investigar"
  (examinar um objeto). Função nova `sem_ataque`: o ataque da IA sem verbo de ataque vira a ação declarada; sem
  ação declarada: deslocar-se sem perigo fica sem teste (a zona muda pelo movimento); fora dessas famílias vale o
  de antes (perícia da IA, ou o atributo que as regras seguintes ainda ajustam, como Furtividade em "me escondo").
  Primeira versão zerava o teste em todo o resto e quebrou `test_ajustes_narrador.py::test_narrador_perdido_com_
  dados_fecha_o_turno_com_narracao_de_reserva` ("me esconder" deixava de rolar Furtividade); corrigido na causa,
  sem mexer no teste.
- `app/engine/acao_fontes.py`, `_sanity_intent`: o ramo `ataque_sem_pedido` chama `intencao.sem_ataque`.
- `app/narrador_unico.py`, `narracao_escolhida`: a narração pronta só vale se o tipo da rolagem do motor é o que
  a IA previu (ataque ↔ ataque, técnica ↔ técnica, perícia/atributo/salvaguarda ↔ teste). Senão, caminho seguro
  (narrador com o resultado travado), que já existia para teste forçado e contra a morte.

Depois da correção (mesma reprodução, árbitro `unica_atacante`): observar → Percepção; conversar → Persuasão;
afastar → zona corpo → longe, sem rolagem; atacar → ataque. Narração do golpe só no ataque.

## 4. Regressão

- `tests/test_cartao213_acao_livre_boneco.py` (19 testes): intenção declarada; motor na luta com o Boneco (3
  sementes por ação, sem rolagem de ataque, sem dano, sem teste de Força); cada ação resolve o que declara; o ataque
  continua atacando; narração pronta recusada quando o motor rolou outra coisa; ponta a ponta pela API da Prova com
  a IA de chamada única que ataca tudo. Sem a correção: 15 falham. Com: 19 passam.
- ruff limpo nos 4 arquivos; `scripts/catraca.py` sem regressão (os 2 "melhoraram" são de `pagamentos.py` e
  `rotas_comum.py`, já na main, e não foram gravados aqui para não tocar arquivo de outra frente).
- Vizinhança focada do motor (114 arquivos: intenção, resolvedor, combate, Prova, chamada única, turno,
  playtests): 2777 passaram.
- Front não foi tocado (`test_peso_do_front.py` não se aplica).

Fora do escopo (anotado, não corrigido): a IA prever perícia X e o motor rolar perícia Y (ex.: Enganação →
Persuasão) ainda usa a narração pronta, porque as duas são "teste". Não conta golpe, mas pode nomear a perícia errada.
