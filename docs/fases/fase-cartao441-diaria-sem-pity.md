# Cartão 441 — a diária da Praga só fechava pela rede dos 10 turnos

Branch `claude/cartao441-diaria-sem-pity`, a partir da main `77301c0f`. A mesa mergeia.

## O pedido

QA jogando em produção (01/01, 15:50): a missão diária (Praga) travou em soft-lock e só concluiu pela rede dos 10
turnos parados (cartão 395). Completar pela rede depois de travar não é completar. No caminho, estado velho; no fim,
recompensa mínima. Correção no mecanismo comum, com teste do caminho normal concluindo sem a rede.

O relato do QA não estava em arquivo acessível a esta conta: a trava foi reproduzida pela API com o narrador falso,
e a causa nomeada pelo código.

## Perna 1 — o soft-lock (o que o jogador fazia e o jogo não respondia)

O passo da Praga tem o objetivo "Seguir os rastros" e o rótulo "Origem da praga encontrada". Sem perícia declarada,
`desfecho.pericia_do_marco` tira a perícia do particípio do rótulo ("encontrada" → Percepção), e o teste obrigatório
(`desfecho.teste_do_marco`) só aceitava os verbos da Percepção. "Sigo os rastros" — o que a tela pede — caía sem
teste quando o narrador não pedia um: nenhum dado, nenhum marco, nenhuma falha contada para o avanço com custo
(cartão 312). O passo só andava no 10º turno parado. Sonda: 6 ações de seguir rastro, `turnosSemMarco` de 2 a 6,
0 passos.

Correção: sem perícia declarada no roteiro, o teste também aceita a perícia do verbo do objetivo da tela
(`pericia_do_objetivo`: Seguir/Rastrear/Percorrer → Sobrevivência, Investigar/Examinar/Descobrir → Investigação,
Procurar/Achar → Percepção, Convencer → Persuasão). O botão do mapa ("Sigo para X para <objetivo>") continua só
levando até lá. A travessia (Atravessar, Cruzar) segue a regra do cartão 370. "Percorro" entrou nos verbos da
Sobrevivência, como o rótulo "percorrida" já pedia.

Alcance: na main, 37 de 200 passos do catálogo com verbo de objetivo conhecido não viravam teste ao fazer o que a
tela pede (as 30 Pragas, 4 missões, 2 atos de saga, 1 da mesa). Agora 0.

## Perna 2 — o estado velho

No solo (`turno_etapas.montar_mundo`), o fim do turno era comparado com o mundo já resolvido pelo motor, não com o
de antes do turno. A mesa (`grupo_narracao`) e os pontos de interesse já usavam o de antes. Efeitos:

- `desfecho.atualizar`: o passo que o próprio motor andou (avanço com custo, pistas da identidade, a rede) não zerava
  o `turnosSemMarco` (sonda: 5, 6, 7 depois do "📌 Origem da praga encontrada"). A dica e a rede contavam de um
  estado que já não valia. É a divergência que o doc do cartão 395 deixou anotada.
- `memory.sincronizar_presenca`: o botão do mapa muda o local no motor; com o "antes" já no lugar novo, o herói
  "não se movia", e quem estava na cena de antes ia junto para a nova (a família da divergência de presença da Torre).

Correção: o solo passa o mundo de antes do turno (`memory["mundo"]`) às duas comparações, como a mesa.

## Perna 3 — a recompensa mínima

Não é o desenho da rede: o passo que ela anda fica "cumprido" (não "pulado"), não entra em `contornados` e a
conclusão paga o mesmo que pelo caminho normal (teste `test_o_passo_que_a_rede_andou_paga_cheio`). A diária de rank E
paga por desenho metade do contrato (90 XP e 25 Runas). Abaixo disso, o que corta é o teto diário, o limite de 3
rotinas pagas por dia e o limite da primeira conclusão: a família do cartão 413 (recompensa diferente da esperada),
fora deste PR.

## Testes

`tests/test_cartao441_diaria_sem_pity.py`:
- a Praga pela API, com o narrador que travou (não pede teste para seguir rastro, não marca passo): os três passos
  cumpridos jogando, a rede nunca dispara, nenhum passo "a história andou (turnos parados)", XP e Runas da tabela.
  Na main, falha no primeiro passo ("seguir os rastros seguiu sem resposta");
- "Sigo os rastros" vira o teste de Sobrevivência nas 30 Pragas; a perícia declarada (Caçada) segue a única;
- varredura do catálogo: fazer o que o objetivo da tela pede vira o teste do próprio passo, em todo roteiro;
- o "antes" do solo: conta zerada pelo passo do motor; NPC da cena de antes fica lá depois do botão do mapa;
- a rede não corta XP.
