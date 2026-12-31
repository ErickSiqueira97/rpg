# Cartão 365 — Nota 91 · Missões: primeira missão, cadeados e marcos

Branch `caju/cartao365-missoes` (base `main` bab9e360). Fonte: `plano-nota-91-30-12.md`, frente Missões; auditoria
`auditoria-108-rodada-nova-30-12.md` (R17, R24).

## Checkpoint (fonte da verdade)

| # | Item | Estado |
|---|------|--------|
| 2 | Cadeado diz o motivo verdadeiro | feito |
| 1 | 1ª missão 12–15 turnos, chefe não cai num golpe | feito |
| 3 | Marco só quando a ação acontece | feito |
| 4 | Painel de NPCs fiel à cena | feito |
| 5 | 3 saídas da Prova 3 como botões | feito |
| 6 | Objetivos da Prova em ordem | feito |

## Retomada pós-reboot (31/12)

- A vizinhança inteira rodou e achou 11 quebras; nenhuma afrouxada, todas pela causa:
  - Item 3 largo demais: rendição/negociação também pulavam o marco e quebravam a regra do 20 natural
    (`test_chefe_cara_a_cara`: render cara a cara paga XP cheio). Agora só **cair em combate** (0 PV, sem render) pula;
    quem se rende ou cede confessa e cumpre.
  - Item 1 pegou as 65 Caçadas (criaturas do SRD, faixa da conversão de `scripts/srd52_bestiario.py`): o piso novo
    vale para chefes de história; a Caçada (inimigo `srd_*`) fica em `faixa_da_cacada` (4n a 10n+2). Divergência nomeada.
  - Relatório do 375 regravado: entra o Caranguejo-Rei (grupo-corvo-marinho, 12 PV no nível 1) para revisão. Ele está
    na escada da Torre aprovada pelo Erick (impressão digital), então o PV não foi mexido aqui: gate criativo.
  - Fixtures com o número novo: Guardião 16 PV (bambu, bestiário), faixa do nível 3 16 a 32 (gerar_missao), textos do
    pulado pelo objetivo (fim_liberado), marco pulado exato `CONTORNADO` na queda (farol, furtividade).
- Merge da `main` (1b2580a9) na branch: conflito só em `tests/js/missao-tela.test.mjs` (dois testes novos, os dois
  ficaram).

## Notas por item

### Item 2 — cadeado com o motivo verdadeiro
- Causa raiz: `rpgCarrossel.carta` e `blocoDaTrava` (Aventuras) punham sempre o rank como título do cadeado
  (`textoDaTrava`: "Liberada no rank E"), mesmo quando o servidor (`guilda.acesso`) trancou por outro motivo
  ("concluir a primeira missão", "fazer a Prova da Guilda"). O herói no rank E lia rank E como bloqueio.
- Correção no componente compartilhado: `motivoDaTrava` (static/carrossel.js). O rank só é título quando
  `faltam` traz "chegar ao rank X" (a única forma do servidor dizer que o rank é a trava), e essa linha some da
  lista para não se repetir; nos outros casos o título é o primeiro motivo. Vale para missões, sagas, campanhas
  e a janela de Detalhes.
- Testes: `tests/js/carrossel-carta.test.mjs` (caso novo + o fixture do primeiro teste trocado pela combinação
  real do servidor), `tests/js/campanha-bloqueio.test.mjs`.

### Item 3 — marco só quando a ação acontece
- Causa raiz 1 (motor): `npcs.sincronizar` revela a identidade quando o NPC cai, rende ou é superado, e `_revelar`
  creditava junto o `marcoAoIdentificar` como cumprido. Vencer o Guardião na luta dava "Causa do farol descoberta"
  sem nenhuma pista. Agora a queda revela o nome (fato), mas o marco fica **pulado** (`desfecho.CONTORNADO`): a missão
  segue para a decisão, o Diário diz "pulado" e a XP aplica o corte de passo contornado que já existia
  (`progressao.CORTE_CONTORNADO`). As pistas (`motivo="pistas"`) e a coerção confessada seguem cumprindo.
- Causa raiz 2 (texto): o marco pulado era escrito pelo rótulo do resultado em 5 lugares: registro do turno
  (`static/app.js`), painel Missão (`static/missao-tela.js`), Diário (`app/diario_guilda.py`), instrução
  ao narrador do fim liberado e `decisaoFinal.contornados` (`app/desfecho.py`). Os cinco agora usam o objetivo
  (`desfecho.texto_do_pulado` no servidor; `marco.objetivo` de `_marco_publico` na tela).
- Família do 358: o 358 corrigiu o caso inverso (chegada que não marcava); nada dele ficou para trás aqui.
- Testes: `tests/test_cartao365_missoes.py` (2 reprovam na base, conferido), `tests/js/missao-tela.test.mjs`;
  ajustados para a regra nova (estado exato, não afrouxado): `test_contratos_lote1.py` (feira, confronto às cegas),
  `test_contratos_pedagio.py` (capangas), `test_fim_liberado.py` (texto do registro).

### Item 1 — 1ª missão e chefe de um golpe
- Causa raiz: o contrato do catálogo (`validar_historias.faixa_de_vida`, repetido em `scripts/gerador/entrada.py`)
  aceitava no nível 1 um chefe de 4 a 12 PV, abaixo do maior golpe comum do nível (2d6+3 = 15). O Guardião tinha 8 PV,
  a vida do inimigo **padrão** do rank E (`docs/balanceamento-motor.md`: cai em 1,2 a 1,8 rodadas).
- Correção na régua: piso = maior golpe sem crítico do nível + 1 (`golpe_maximo`), teto = max(10n+2, 2×piso).
  A régua pegou 3 chefes no catálogo inteiro, todos do nível 1: Guardião do Farol 8→16, Contrabandista de Sal 11→16,
  Rimo-Pardo (Longa Geada, do importador) 12→16 (YAML de entrada + JSON gerado).
- Duração: o Farol continua com 3 marcos; com o chefe de 16 PV (2,5 a 3,5 rodadas no nível 1) e a luta sem
  creditar a investigação (item 3), atalho pela luta não fecha a missão em 4 turnos com XP cheia. Régua de XP do
  dia 1–4 intocada (nenhuma constante de `app/progressao.py` mudou).

### Item 5 — 3 saídas da Prova 3 como botões
- Causa raiz: `desfecho.em_desfecho` exclui a Prova (motor próprio), então `decisaoFinal.opcoes` (os chips de
  `static/desfecho.js`) nunca vinham; as saídas eram só a frase de `_linha_decisao`.
- Correção: `prova.decisao_publica` (etapa "decisao") pelo mesmo canal `decisaoFinal`; cada texto casa com o padrão
  da saída em `DECISOES` (teste confere).

### Item 6 — objetivos da Prova em ordem
- Causa raiz: o marco `provaChegada` não tinha ponto no mapa da Prova, então a prévia mostrava
  "Por descobrir. / Fazer a primeira prova / Por descobrir. / Por descobrir." (passo 1 escondido, passo 2 à vista).
  O verificador nunca pegou porque a Prova fica fora do `CATALOG`.
- Correção: a Prova entra em `validar_historias` e em `validar_mapas` (mesma regra de todo marco no mapa); o mapa
  dela ganha o ponto da chegada ("Apresentar-se a Quitéria no salão").

### Item 4 — painel de NPCs fiel à cena
- Causa raiz: `npcsDoPainel` (static/missao-tela.js, componente único solo e mesa) deixava passar `recorrente` sem
  `apresentado`: o elenco da saga (app/sagas.py) e quem a mesa conhece de outra noite (app/grupo_rodada.py) apareciam
  no painel da cena, sem "(fora de cena)", antes de a narração os trazer.
- Correção: o painel lista só quem a narração apresentou; o recorrente segue no Diário (Pessoas), que já o incluía.
- Divergência nomeada: o teste do cartão 375 afirmava o "Velho Bento" (recorrente não narrado) no painel; agora
  afirma o contrário, como o item 4 pede.
- Não feito: alguém que a prosa cita sem o narrador pôr na lista `npcs` do patch continua fora do painel (o servidor
  não tem de onde tirar a ficha dele); quem é ator da missão já entra por `_atores_presentes_no_painel`.
