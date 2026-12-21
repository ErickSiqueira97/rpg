# Fase 2, Prompt 1: Inspiração oferecida e rerrolada de verdade

Branch `caju/fase2-inspiracao` (conta 2). Especificação: `fase2-conta2/prompt01-inspiracao.md`.
Este documento é o checkpoint vivo: o passo marcado `[x]` está feito e commitado.

## Diagnóstico inicial (onde a Inspiração vive hoje e por que falha)

**Onde vive**

- Ficha: `sheet["inspiracao"]` (bool), `inspiracaoGanha`, `inspiracaoOrigem`. Ganha em `acao_vida._finish` (sucesso
  por 5+), descanso longo do humano, Chamado do Poço (Sistema) e itens lendários.
- Gasto no mesmo texto da ação: `acao_comum._spend_inspiration` ("ataco … usando minha inspiração").
- Rerrolagem depois da falha: `acao_testes._maybe_bonus_die` (teste/salvaguarda pedida pelo jogador) e
  `acao_ataque.rerrolar_ataque` (golpe que errou), chamadas por `resolve._repeticao_ou_bonus` quando o jogador escreve
  "uso minha inspiração". Elegibilidade: `acao_testes.pode_rerrolar(sheet, world)` (Inspiração + `ultimaRolagem`
  de teste/ataque com falha, sem `bonusAplicado` nem `repetida`).
- "Oferta": só um chip "Rerrolar com Inspiração" calculado no front (solo `static/app.js`; grupo e duelo pelo
  `podeRerrolar` de `grupo_mesa.py`/`pvp.py`). O motor não oferece nada.

**Por que falha (causas encontradas no código)**

1. **Não há oferta do motor.** A resolução termina sem nenhuma linha nem pergunta; o chip mora no meio das ideias
   e o narrador não sabe que há escolha. É o "nenhuma oferta" de 16/12, 18/12 e 19/12.
2. **Duelo:** a vez passa ao outro assento logo depois da falha (`pvp._proxima_vez`), então o herói não pode
   responder à oferta; quando a vez volta, "Uso minha inspiração" chega como turno novo (15/12 23:04).
3. **Grupo:** a rodada é simultânea; "Uso minha inspiração" só entra como a ação do herói na rodada seguinte, gasta
   a ação da rodada e o turno do dia (15/12 22:15 e "consome um turno").
4. **Solo:** a rerrolagem pedida por texto passa pelo árbitro (IA), gasta o turno do dia e conta no contador de
   turnos da missão (`progressao.contar_turno`), embora o motor marque `semRodada`.
5. **Rerrolagem do ataque recalcula o bônus.** `rerrolar_ataque` chama `_bonus_do_ataque` de novo depois da falha:
   o Forjado na Luta já acumulou +1 ("Forjado: +1" de 18/12), a Bênção rola outro d4, a corrente zerou, e
   `miraPaciente`/`vantagemProximoTeste` são consumidos de novo. O total não bate com `antigo → novo (+Δ)`.
6. **Salvaguarda imposta pelo inimigo** (ação especial: sopro, grito, olhar) não grava rolagem nenhuma: nunca há o
   que rerrolar ("não oferecida após salvaguarda falhada", 16/12).

## Plano (mecanismo)

Reuso do canal que já existe para "Isso é um ataque?" (`resolve._confirmar_ataque`): o motor devolve linhas +
botões, marca a resposta como `repetida` (sem IA, sem gastar turno do dia nem o contador da missão) e `semRodada`
(inimigo não age). Nada de canal novo.

1. Motor (`app/engine/oferta_inspiracao.py`, ponto único em `resolve_action`, vale para solo, grupo e duelo):
   - fim da resolução: se `pode_rerrolar`, linha "✨ Usar Inspiração? …" + `world["ofertaInspiracao"]` com os
     botões "Rerrolar com Inspiração" / "Manter o resultado" e `res["ofertaInspiracao"]`;
   - começo da resolução: a oferta anterior sai do mundo (vale só para a resposta seguinte);
   - aceitar: caminhos existentes (`rerrolar_ataque`, `_maybe_bonus_die`) + nova `rerrolar_salvaguarda`;
     recusar: linha curta, Inspiração guardada. Os dois: `semRodada`, `repetida`, `inspiracaoResposta`.
2. Ataque: a rerrolagem usa o bônus somado do golpe original (sem recalcular nem consumir efeitos).
3. Salvaguarda da ação especial do inimigo: falhou com Inspiração → `world["salvaguardaFalhou"]`; aceitar rerrola,
   e passando devolve metade do dano e tira a condição.
4. Narrador solo: a resposta à oferta pula o árbitro e a cena é a linha do motor (como a confirmação).
5. Grupo: a resposta à oferta é resolvida na hora (molde de `usar_item`), fora da rodada, sem gastar turno.
6. Duelo: com oferta aberta a vez fica com quem rolou; a resposta encerra a ação original e a vez passa normalmente.
7. Front: chip "Manter o resultado" ao lado de "Rerrolar com Inspiração" (solo, grupo, duelo), sem JS novo na
   primeira tela além do mínimo (compensado se preciso).

## Checkpoint

- [x] 0. Diagnóstico e plano (este documento).
- [x] 1. Motor: oferta + recusa + limpeza (solo/grupo/duelo via `resolve_action`).
- [x] 2. Ataque: rerrolagem com o bônus original.
- [x] 3. Salvaguarda da ação especial: oferta e rerrolagem.
- [x] 4. Narrador solo: sem árbitro, sem turno do dia, sem contador da missão.
- [x] 5. Grupo: resposta imediata fora da rodada.
- [x] 6. Duelo: vez segura com oferta aberta.
- [x] 7. Front: chip de recusa. (passos 1–7 no commit `f52097a`)
- [x] 8. Testes do prompt + regressão + ruff + catraca + peso do front + paleta. Suíte inteira (3523 testes) rodada
  em duas metades: 2 falhas, as duas já presentes no base `c56f0b7` e fora desta frente:
  `test_carga.py::test_cem_jogadores_simultaneos` (p95 de ~40 s contra o teto de 30 s; no base deu 39 s na mesma VM)
  e `test_livro_dos_achados.py::test_tela_so_baixa_ao_abrir` (o teste espera `achados.js?v=2`, mas o `app.js` do base
  já tem `v=3`). Nenhuma das duas foi mexida.

Testes: `tests/test_fase2_inspiracao_oferta.py` (19), no motor e pela API (solo, duelo e grupo). Ruff limpo; catraca
exit 0 com mypy do motor em 0 e `pvp.turn` travado em 14 (era 17); peso do front e paleta verdes.

## Desvios e pontos para o playtest

1. **A reação do inimigo já correu quando a oferta aparece (solo e grupo).** A oferta sai no fim da resolução, depois
   da vez do inimigo na mesma rodada. Aceitar muda o golpe ou o teste do herói (dano no inimigo, resultado do teste),
   mas não desfaz o que o inimigo fez em seguida; se a rerrolagem derrubar o inimigo, o ataque dele daquela rodada
   continua valendo. Pausar antes da vez do inimigo exigiria mexer nos ~15 pontos que chamam `_enemy_turn`; ficou
   fora. No duelo isso não acontece (o oponente só age na vez dele).
2. **Grupo:** a oferta não segura a rodada da mesa. Ela aparece depois da narração da rodada; o herói responde antes de
   marcar a próxima ação. Se marcar outra ação, a oferta caduca (conta como recusa).
3. **Salvaguardas fora da oferta:** a de sair de condição no começo do turno (`condicoes.tentar_sair`), o teste contra
   a morte e a salvaguarda da ação especial que derrubou o herói a 0 PV não são oferecidas.
4. **"Atacar com Inspiração"** (pedir no mesmo texto do ataque) continua como antes: gasta só se o d20 erraria.
5. **Narração:** a pergunta "✨ Usar Inspiração?" entra nas linhas travadas do turno que falhou; conferir no playtest
   se o narrador (IA) a repete ou a comenta de forma estranha.
6. **Contadores:** a resposta não conta no contador da missão (`turnosHeroi`) nem gasta turno do dia; o índice interno
   `turnoAtual` (posição da mensagem na saga) anda, como em toda mensagem gravada.
7. **Duelo:** a resposta é resolvida sem árbitro nem narrador; a mensagem do turno é a própria linha do motor.
8. **Catraca:** só gravei o ganho desta frente (`pvp.turn` 17 → 14). O script também aponta `grupo_narracao._narrar`
   35 → 34, que não veio daqui; deixei para quem é dono dessa frente, para não colidir.
9. Aceite jogável (replay com 1 natural, tempo até a 1ª escolha consequente, "quer jogar outra?") é do Caju: não
   rodei navegador nesta sessão.

## Correção do CI (21/12) — teste de duelo aprende a oferta

- **Causa:** `tests/test_duelos.py::test_duelo_amistoso_por_turnos_assincrono` afirmava
  `suaVez is False` logo após jogar. Com esta frente, se o ataque falha e o herói tem
  Inspiração, a oferta abre e segura a vez de quem rolou — por desenho (é o que os testes
  desta frente aprovam). O teste antigo não conhecia a oferta. As outras 2 falhas do
  diagnóstico da suíte completa são ambientais provadas (test_carga; narrador sob xdist),
  fora desta correção.
- **O que mudou (só no teste):** se `suaVez` continua `True` após jogar, o teste afirma que
  é a oferta aberta e responde "Mantenho o resultado e guardo a inspiração.", passando a
  usar o corpo da resposta; as afirmações originais seguem intactas depois disso. Se o
  golpe acerta (sem oferta), o fluxo é o original. Nenhuma afirmação foi afrouxada e o
  motor não foi tocado.
- **Divergência nomeada:** o wrapper da correção previa afirmar `body["ofertaInspiracao"]`,
  mas a vista do duelo NÃO expõe essa chave (sonda rodada no head exato): a oferta aberta
  no duelo é `lutadores[voce].podeRerrolar is True` — o mesmo sinal que
  `test_api_duelo_oferta_segura_a_vez_e_a_resposta_a_passa_sem_gastar_turno` já usa. A
  asserção nova usa `podeRerrolar`.
- **Resultados (head 2ba26db + esta correção):** teste corrigido 6× serial verde;
  `tests/test_duelos.py` + `tests/test_fase2_inspiracao_oferta.py` serial: 28 passed;
  `tests/test_duelos.py` sob `-n 2 --dist loadfile`: 9 passed; `ruff check app
  tests/test_duelos.py` limpo; `scripts/catraca.py` exit 0.
