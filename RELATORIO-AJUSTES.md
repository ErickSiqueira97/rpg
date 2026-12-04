# Relatório dos ajustes gerais de mecânicas

Branch `ajustes-gerais-mecanicas`. Base: `main` (PR #28) **com a branch `um-natural-psiquico` mesclada**
(o Rancor ainda não tinha ido para a main e o item 6 pede os testes dele). A branch
`ajustes-origem-admin-cd-marcos`, do prompt anterior, ainda não existia no GitHub quando este trabalho
começou; por isso a base é a `main`. As decisões de regra estão em [DECISOES.md](DECISOES.md).

---

## Passo 0 — investigação (antes de mexer)

### 0.1 Tempo de cada etapa de um turno

Medido com `scripts/medir_turno.py` (novo): 10 turnos da missão inicial, com o **mesmo** `LiteLLMGateway`
do jogo, mas com a chamada de rede trocada por um provedor simulado com o atraso típico do Gemini
Flash-Lite (árbitro ~2 s; narrador: 1,5 s até o primeiro token e ~6 s no total). O banco é um arquivo
temporário. Os tempos de motor, prompt e banco são reais (medidos no código); os da IA são os simulados,
passando pelos prazos e tentativas de verdade do gateway.

**Cenário normal (provedor saudável)** — média 9,8 s, máximo 15,0 s:

| etapa | tempo |
|---|---|
| árbitro (chamada de IA em JSON) | 2,0 s |
| narrador (chamada de IA em prosa) | 6,2–6,5 s |
| reescrita (2ª chamada do narrador, quando um validador reclama) | +6,1 s em 3 de 10 turnos |
| motor (`resolve_action`) | 15–70 ms |
| montagem do prompt (contexto + memória + ECHO) | 20–60 ms |
| banco (gravações e leituras do turno) | 60–100 ms |
| **texto aparecendo para o jogador** | **só no fim do turno (8,4–15 s)** |

**Cenário com provedor lento** (a 1ª tentativa de algumas chamadas não responde) — média 19 s, máximo
46,6 s, e um turno com erro aos 45 s.

**Por que um turno chegou a 150 s** (código, `app/llm.py` e `app/narrator.py`):

1. **Cada chamada de IA tem o próprio prazo de 45 s** (`LLM_TURN_BUDGET_SECONDS`), não o turno. Dentro
   dele o gateway tenta: stream (espera até 15 s pelo 1º token) → pausa de até 3 s → stream de novo (15 s)
   → sem streaming (até 30 s, cortado no prazo) → próximo modelo, se sobrar prazo. Com o provedor
   travando, uma chamada sozinha consome os 45 s.
2. **Um turno faz várias chamadas em série**: árbitro + narrador + **até 5 reescritas separadas**
   (contradiz o resultado, revela segredo de NPC, repete a abertura, contradiz a memória, dá sermão),
   cada uma com os mesmos 45 s. Árbitro lento (45 s) + narrador lento (45 s) + uma ou duas reescritas
   (45 s + 15 s) ≈ **150 s**. No pior caso teórico passa de 300 s.
3. **O "streaming" não chegava ao jogador**: o gateway guardava todos os pedaços da resposta e só os
   entregava no fim (`_one` junta tudo antes de devolver), então o jogador olhava 10–15 s de tela parada
   mesmo com o provedor saudável. O navegador ainda corta em 70 s e mostra "a narração demorou demais",
   enquanto o servidor continua trabalhando.
4. O prompt **não** é o gargalo: a montagem leva < 60 ms e o contexto já tem teto (~2.800 tokens:
   resumo + últimas 8 mensagens + memória). Mesmo assim dá para cortar (ver item 1).

### 0.2 Como o combate avança quando o jogador não ataca

- Na **primeira** ação com inimigo ativo o motor rola a iniciativa; se o inimigo ganha, ele ataca antes.
- Depois disso, **o inimigo só age quando o herói ataca ou usa técnica** (`_attack`/`_technique` chamam
  `_enemy_turn`). Conversar, observar, hesitar ou fazer teste de perícia (`_check`) **não** dão a vez ao
  inimigo. Reproduzido: depois do 1º golpe, "Digo ao guardião que venho em paz", "Observo o guardião",
  "Hesito e olho em volta" e "Fico parado respirando" deixaram o Guardião parado, sem atacar.
- **Fugir** só troca a zona (corpo → longe) e provoca um ataque de oportunidade; o inimigo continua ativo
  e a luta não termina. Não há teste de fuga nem CD.
- **Negociar** cai no teste de Persuasão comum: sucesso não muda nada no motor (quem decide é o
  narrador, marcando o marco no texto), e **falha bloqueia o alvo por 24 horas reais** ("Influenciar
  recusado"), o que no meio da luta trava essa saída.
- Atalhos atuais no combate: Atacar, Técnica, Esconder-me. Não há Fugir, Negociar nem Poção.

### 0.3 Jogador recém-criado na primeira sessão

Cadastro → criação do herói (6 etapas) → cidade/lobby (boneco, mochila com a Poção de Cura) → Jogar →
lista com 2 missões ("O sinal do farol", ~8 turnos, e "O livro-caixa do Mercado de Sal"). Na primeira
missão da conta aparece só um quadro com 3 linhas ("Escreva o que você faz", "role o d20", "o resultado
muda a história"), que some no "Entendi". Nada explica **CD, PV, técnica/Via, poção, testes contra a
morte ou Abandonar** — o jogador descobre quando já está em perigo. Não há tutorial, e um jogador que já
tem herói cai no mesmo fluxo.

### 0.4 Sair da missão sem clicar em Abandonar

- **Início** (voltar ao menu) só esconde a mesa: a missão fica "ativa" do jeito que estava, inclusive a
  0 PV. Fechar o jogo também.
- Ao **recarregar**, o jogo reabre direto a última missão (guardada no navegador), sem resumo do estado.
  No lobby, o cartão da missão tem só "Continuar", que abre a mesa direto.
- **A 0 PV**: a mesa mostra o aviso "Caído a 0 PV…" com o botão Abandonar, e a próxima ação vira teste
  contra a morte (PR #27). Não fica preso, mas o jogador não recebe nenhum aviso antes de cair na mesa.
- **Dados já rolados**: se o jogador fechou durante a rolagem, a próxima frase diferente é recusada
  ("Os dados já rolaram para a sua ação anterior") e a ação antiga volta ao campo. Funciona, mas só
  depois de um erro.
- **Abandonar** encerra sem recompensa e devolve o herói com a vida cheia; a missão abandonada não aceita
  mais turnos (não vira cura grátis no meio da missão). A cidade, fora da missão, já mostra a vida cheia.
