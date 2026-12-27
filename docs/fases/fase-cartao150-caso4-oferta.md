# Cartão 150, caso 4 — ação nova com oferta aberta não concede ações extras

Branch `conta3/cartao150-caso4-oferta` (Conta 3), base `b1a51055` (main de 27/12). Checkpoint vivo: o passo marcado
`[x]` está feito e commitado.

## O defeito (trio QA, 26/12)

Com uma **oferta de ação aberta** (a pergunta "✨ Usar Inspiração?" do motor, `app/engine/oferta_inspiracao.py`),
lançar uma **ação nova** por cima concede ações extras: a economia de ações do turno vaza.

## Hipótese da leitura do código (a confirmar na reprodução)

- A oferta é a única "oferta de ação" do motor. Na **missão solo** e na **mesa em grupo**, cada mensagem é uma rodada
  inteira e a oferta aparece depois da vez do inimigo: a ação nova é a rodada seguinte de verdade (Ação, Bônus e
  Reação voltam por direito, o inimigo age de novo). Ali a ação nova é legítima.
- No **duelo**, a oferta segura a vez com quem rolou (`pvp._proxima_vez`: "a resolução ainda não fechou"). Um texto
  que não é resposta cai no turno normal: `resolve_action` deixa a oferta caducar e resolve a ação nova como rodada
  completa (`resolve._abrir_rodada` → `turno.zerar`: Ação, Bônus e Reação voltam), e só então a vez passa. Na mesma
  vez o duelista age duas vezes. Se a ação nova também falhar, a Inspiração (não gasta) reabre a oferta, a vez fica de
  novo e o ciclo se repete: ações sem limite enquanto errar. O `pvp._semente_do_turno` ganhou um sufixo "caduca" na
  Fase 2 justamente para essa ação nova rolar um d20 diferente — o atalho que deixou o vazamento passar.

## Plano

1. Reproduzir pela API (duelo, e conferir solo e grupo): medir Ação/Bônus/Reação/movimento e de quem é a vez antes e
   depois da ação nova com a oferta aberta.
2. Corrigir na causa, pela régua que já está escrita na Fase 2 ("qualquer outra ação faz a oferta caducar: a rolagem
   fica marcada como recusada"): no duelo, caducar é recusar, e a recusa **fecha a ação original** — a vez passa ao
   oponente. A ação nova não sai (não é mais a vez de quem a escreveu), sem árbitro, sem narrador, sem turno do dia e
   sem recurso novo. A linha do motor diz que a oferta caducou e que a ação fica para a próxima vez.
3. Testes: caso 4 (ataque por cima da oferta) e vizinhos — técnica, teste de perícia, ação bônus (poção), movimento,
   fuga; oferta recusada; oferta aceita; solo e grupo seguem com a ação nova valendo como rodada nova.

## Reprodução (pela API, main `b1a51055`)

Duelo aceito; quem tem a vez acabou de errar um ataque com Inspiração: Ação gasta (`turno.acao.usada`), oferta
aberta. Jogada seguinte do mesmo duelista, sem responder à oferta:

| ação nova | o que aconteceu na main |
|---|---|
| "Ataco com a espada…" (o caso 4) | rodada nova na mesma vez: **2 de dano** no oponente (9 → 7); só depois a vez passou; 1 turno do dia |
| "Bebo a Poção de Cura." (o árbitro falso a lê como ataque/teste) | errou, a oferta **reabriu** e a vez ficou: **4 jogadas seguidas na mesma vez**, 4 turnos do dia, e continuaria |
| "Corro para longe e me afasto." | **mudou de zona** (corpo → longe) + teste; a oferta reabriu e veio uma 2ª ação antes de a vez passar |

O que vaza: a **Ação** (e com ela Bônus, Reação e o movimento) volta inteira — `turno.zerar` no `_abrir_rodada` da
ação nova — dentro da vez que já tinha gasto a sua. Na **missão solo** e na **mesa** não vaza: a oferta sai depois da
vez do inimigo e a ação nova é a rodada seguinte (o inimigo age de novo, a Ação é gasta uma vez); confirmado em teste.

## Correção (na causa)

`app/pvp.py::_turno_sem_ia`: com a oferta aberta, o texto que não é resposta **caduca a oferta como recusa** (a régua
da Fase 2: "qualquer outra ação faz a oferta caducar"), pelo mesmo caminho da resposta (`_responder_inspiracao`,
agora com `caducou=True`): a recusa fecha a jogada original, a vez passa como passaria, a Inspiração fica guardada e
a rolagem antiga fica marcada como recusada. A ação escrita **não é resolvida**: sem árbitro, sem narrador, sem turno
do dia, sem rolagem. A mensagem do jogador fica no histórico e o motor responde:
"✨ A oferta de Inspiração caducou: vale o resultado de Ataque e a Inspiração fica guardada. Esta vez já teve a sua
ação; o que você escreveu agora fica para a sua próxima vez."

Saiu `_semente_do_turno` (o sufixo `|caduca<n>` na semente): ele só existia para a ação nova por cima da oferta rolar
um d20 diferente — o atalho que deixava a ação extra passar. Com a correção esse caminho não roda mais.

## Checkpoint

- [x] 0. Documento da fase e PR em draft (`746f78fe`, op `push-pr-cartao150-caso4-oferta`).
- [x] 1. Reprodução registrada (tabela acima).
- [x] 2. Correção na causa (`a8b12a68`).
- [x] 3. Testes: `tests/test_cartao150_caso4_oferta.py` (11). Na main: **7 falham** (ataque, ataque com
  "inspiração" no texto, técnica, teste de perícia, poção, movimento, fuga) e os 4 vizinhos passam (oferta aceita,
  oferta recusada, duelo sem oferta, solo). Na branch: 11/11.
- [x] 4. Gates: focado 11/11; vizinhança do combate (76 arquivos: duelo, liga, inspiração, turno, combate, grupo,
  Torre em grupo, fase 1/1d, poções, magias, habilidades, cartão 150) **858 passed, 44 skipped** (pulos de Postgres),
  0 falhas; `ruff check app tests/...` limpo; `python scripts/catraca.py` exit 0 (aponta 2 itens que melhoraram;
  não gravei — baseline compartilhada). Tela: `checar-duelo-ao-vivo` local (servidor falso próprio) exit 0 — e a
  corrida passou pelo caminho novo (1 oferta aberta, 1 caducada por um ataque, duelo seguiu até o fim).
- [x] 5. Entrega: corpo do PR e op na fila.

## Divergências e pontos para a mesa

1. **A ação escrita por cima da oferta não é guardada para a próxima vez**: a linha do motor diz que ela "fica para a
   sua próxima vez" no sentido de que o jogador a manda de novo quando a vez voltar. Guardar a ação para resolver
   sozinha depois seria mecanismo novo; ficou fora.
2. **"Ataco usando minha inspiração" com a oferta aberta caduca a oferta** (não é resposta para
   `oferta_inspiracao.resposta`, que já recusava texto com ataque junto): a Inspiração fica guardada e a vez passa.
   Quem quer rerrolar tem o botão "Rerrolar com Inspiração" e o texto curto.
3. **Solo e mesa sem mudança**: a ação nova com oferta aberta é rodada nova por desenho (Fase 2, desvios 1 e 2);
   os testes travam que lá ela gasta a Ação uma vez só e o inimigo age.
4. Nada de tela/JS/CSS mudou: o chip "Manter o resultado" já existia; sem prova visual nova além do duelo ao vivo.
- 27/12 (CI do head `e8ed9ad0`): 2 vermelhos, `testes de tela (paineis)` no passo `painel Aventuras (4.1)` e o
  `portão do CI`, que só repete o outro. O log do job exige login, então a linha que falhou não está à vista. O PR só
  muda `app/pvp.py` (duelo) e o `checar-aventuras` não passa por duelo. O grupo `duelo` das telas passou. No merge
  exato que o CI testou (`e8ed9ad0` + `6d825263`), com servidor próprio em modo falso, o `checar-aventuras` deu
  345/345 três vezes (uma livre e duas presas em 2 núcleos). A leitura é intermitência do runner, não do PR. Rebase
  na main `88bf7aaf` (o CI roda de novo) com ruff e catraca ok e 144/144 nos testes de duelo, inspiração e liga. Se
  o passo voltar a cair no mesmo lugar, o próximo passo é pedir o log ao vigia antes de mexer em código.
