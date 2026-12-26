# Fase: motor obedece a ação livre (cartão 213)

Relato do Erick (26/12 ~11:08), Prova da Guilda, luta com o Boneco de Aferição: ditou "tento observar em volta"
no campo livre e o personagem bateu no boneco. "Qualquer outra ação ele continua batendo."

Branch `caju/motor-acao-livre`, da main `bc48cd80` (#608). Conta 3.

## Checkpoint

- [x] 1. Reprodução pela API (Prova até a luta, 4 ações no campo livre, 4 árbitros falsos)
- [x] 2. Causa raiz e escopo
- [ ] 3. Correção na causa
- [ ] 4. Regressão (4 casos + vizinhança verde, ruff, catraca)
- [ ] 5. Commits + push SSH
- [ ] 6. Fila de publicação
- [ ] 7. Relatório da noite + resultado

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

(em andamento)
