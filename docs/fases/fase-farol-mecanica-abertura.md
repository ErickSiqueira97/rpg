# Fase — Farol: mecânica de verdade + abertura (Onda das Missões)

**Ordem do Erick (20/12 21:27):** pausar tudo o resto; todas as cadeiras no retrofit das missões.
**Frente:** Sasa (perfil padrão), worktree `rpg-farol`, branch `caju/farol-mecanica-abertura`, base `fb3bfb7` (main).
**Padrão:** `docs` do mandato — toda missão tem pelo menos uma mecânica jogável nos marcos (padrão raso extinto).

## Diagnóstico (auditoria de mecânicas, 20/12)

`farol-de-vespera` (STARTER, `app/missions.py`) é o pior caso do padrão raso: é a primeira
missão de todo jogador novo e hoje é o molde puro descoberta → Guardião → escolha, **sem
sistema próprio** — sem `atores`, sem `pontos`, sem `ambiente`, sem `abertura` própria.
O Guardião "pode ser convencido/contornado" só na narração; nada no motor sustenta isso.

## A mecânica escolhida — investigação estruturada + furtividade (motor `npcs.py`)

A mesma que sustenta as 23 missões solo bem avaliadas da auditoria (molde: `livro-do-sal`):

1. **O Guardião vira ator do sistema** (`app/engine/npcs.py`), perfil `guarda`:
   - identidade e segredo controlados pelo motor (quem ele é de verdade e por que o farol
     reacendeu — a verdade amarra o símbolo da caixa à Guilda do Arremate, ver abertura);
   - 4–5 **pistas** com método (observar/investigar/conversar/seguir/arredores), CD 11–13
     (missão de nível 1) e pesos 1–2;
   - `pistasParaIdentificar: 3`, `marcoAoIdentificar: "causaDescoberta"`,
     `inimigoId: "guardiao_farol"` — identificar o Guardião É descobrir a causa do farol.
2. **Pontos de interesse** (`app/pontos.py`) alimentando `causaDescoberta`: o poste do cais
   com o símbolo riscado, a caixa de Maíra (o símbolo de perto), os arredores do caminho do
   farol — cada um com `entrega`, `dica`, `metodos`, `pistas` e `equivalentes` no molde do SAL.
3. **Ambiente** de névoa/noite (`luz` penumbra, `cobertura` parcial): a rota de **contornar
   o Guardião com astúcia** vira furtividade de verdade — ele tem percepção passiva; ser
   percebido o deixa alerta/hostil. Lutar continua opcional.
4. **`marcos_extras` em `escolhaFinal`**: opções do desfecho (entregar a caixa / escondê-la /
   abri-la / confrontar quem reacendeu o farol) + `como`, no molde do `destinoDoLivro` do SAL.

## A abertura (PR2 do portão, junto)

- `abertura` própria: o herói **desperta nos destroços de um naufrágio** na praia de Véspera;
  o farol aceso ao longe é o primeiro mistério. Maíra e a caixa lacrada entram a partir do
  resgate/no cais, mantidos os fatos canônicos (Maíra, caixa, símbolo, Guardião).
- Apresentação do universo **mostrada, não explicada**: o símbolo da caixa é a marca da
  **Guilda do Arremate**; o desfecho aponta o gancho — quem reacendeu o farol mexeu com os
  portais, e a Guilda recruta quem sobreviveu à costa. Concluir o Farol = **descobrir a
  Guilda** (a Prova vem depois, pelo #328 congelado — esta frente NÃO mexe no portão).
- Beats 1–2 e o beat final reescritos nesse clima; beats do meio ganham a camada da
  investigação (o símbolo e o Guardião se descobrem por pistas, não por narração solta).

## Não mexer

- As 3 chaves/tipos de marco, `final_enemy` e stats, `span`, recompensas.
- O mapa `data/mapas/missao-farol-de-vespera.json`.
- `rank_minimo` do STARTER, `app/guilda.py`, `app/rotas_sagas.py` (portão = #328, congelado).

## Testes

- Atualizar o que muda de propósito: `tests/test_pontos_de_interesse.py` (o farol passa a TER
  pistas estruturadas — o comentário/assert de hoje diz o contrário) e o que mais citar o
  texto antigo da abertura.
- Novos: ator do Guardião íntegro (pistas alimentam `causaDescoberta`, `marcoAoIdentificar`),
  pontos alimentando o marco, `abertura` servida em `opening_command`, opções do desfecho.
- Focados + vizinhança locais; suíte completa só no CI. Nunca enfraquecer teste pra passar.

## Checkpoint

- [x] Desenho fechado (este documento) — Caju, 20/12 ~21:35.
- [x] Implementação na sessão Sasa (`e997b7a`): STARTER em `app/missions.py` e testes novos.
- [x] Bateria focada, vizinhança e testes ajustados (ver Desfecho) — Sasa, 21/12.
- [ ] Revisão do diff + testes focados pelo Caju.
- [ ] Push + PR draft (mesa do Caju mergeia; sem merge nesta frente).

## Desfecho (21/12)

### A mecânica como ficou

- **Ator:** `guardiao`, perfil `guarda`, `hostilidade` 4 (vigia sozinho: suspeita alta vira luta, não pedido de reforço).
  Nome público "Guardião do Farol de Véspera"; em segredo, Elói Varela, o antigo faroleiro, que reacendeu o farol com a
  lâmpada azul selada pela Guilda do Arremate. `inimigoId: guardiao_farol`, `marcoAoIdentificar: causaDescoberta`,
  `pistasParaIdentificar: 3`.
- **Pistas (peso):** `selo` investigar CD 11 (2), `olhar` observar CD 11 (1), `pegadas` arredores CD 12 (1), `sumico`
  conversar CD 12 (1), `lampada` seguir CD 13 (2). Nenhuma é obrigatória.
- **Pontos:** `poste` (cais), `caixa` (cais) e `degraus` (escadaria), todos alimentando `causaDescoberta`. O poste também
  dá a caixa como achada (`equivalentes`). Seguir só os rumos basta para descobrir a causa.
- **Ambiente e furtividade:** penumbra e cobertura parcial; percepção passiva dele 7 (12 − 5). Passar escondido dá
  vantagem no ataque; ruído repetido o deixa hostil.
- **Abertura e gancho:** naufrágio na praia, farol aceso ao longe, Maíra com a caixa. O nome da Guilda só aparece no beat
  final: o símbolo é o selo dela, e ela recruta quem sobrevive à costa. `escolhaFinal` tem as quatro saídas da caixa.

### Testes ajustados

O farol era a cobaia dos testes de regra para missão **sem** NPC com segredo. Dezessete testes desse tipo, em 7 arquivos,
passaram a usar `farol_sem_atores()` (`tests/conftest.py`): o mesmo roteiro sem ator, pontos e ambiente. Doze deles
falhavam; os outros cinco continuavam verdes por outro motivo (o ator ou o marco preso a ele respondia antes da regra). Nenhum assert foi afrouxado.

- `test_pontos_de_interesse.py`: `test_rumo_sem_ponto_pendente_mostra_o_proximo_marco` usa o roteiro sintético, também no
  catálogo (os pontos saem dele). O teste novo `test_rumo_do_farol_segue_os_pontos_do_roteiro_e_depois_o_proximo_marco`
  confere o caminho estruturado. Os pontos **derivados das pistas** já tinham teste próprio (40+ roteiros), sem mudança.
- `test_auditoria_regressao.py`: o teste do Guardião parado roda com e sem ator.
- `test_farol_mecanica_abertura.py`: mais testes para o que muda no farol (queda, insistência, ativação, desfecho).

### Divergências e efeitos do motor (nomeados, sem mexer no motor)

1. **Contornar não supera o Guardião.** Desde 15/12 o chefe sempre aparece: a furtividade dá aproximação e vantagem, mas o
   marco `guardiaoDerrotado` pede luta ou conversa (20 natural). O beat 5 diz isso ao narrador; o desenho falava em
   contornar como saída.
2. **Vencer o Guardião descobre a causa.** Cair, se render ou ceder revela a identidade (`npcs.sincronizar`) e fecha
   `causaDescoberta`. Antes, no farol, a luta não dava a causa de brinde (Fase 2, item 15). É consequência direta de
   `marcoAoIdentificar` + `inimigoId`, igual ao `livro-do-sal`; quem luta direto pula a investigação. **Pede o olhar do Caju.**
   **Decisão do Caju (20/12): ACEITA.** Paridade com o `livro-do-sal` (a missão-modelo do sistema): a causa se revela no
   desfecho do confronto (a torre vencida se reviste: lâmpada, lacre partido). A investigação continua sendo a rota
   sinalizada pelos rumos/pontos e a mais segura pro nível 1 — lutar de frente é a escolha mais arriscada, não um atalho
   grátis. A mecânica exigida pelo padrão está jogável nos marcos; a luta direta é opção legítima do jogador.
3. **Teste vencido não credita mais a causa sozinho;** só as pistas. Exceção: se o narrador insiste no marco em dois
   turnos, o motor aceita (válvula contra loop, em toda missão com ator).
4. **Ação sem teste não vira teste.** "Examino o mecanismo do farol", se o árbitro não pedir teste, não rola mais sozinha,
   porque o marco é das pistas. O rumo cobre quem travar.
5. **O narrador perde a linha "superado sem luta"** (`format_world` não lista ator como inimigo). Ele ainda recebe
   "Guardião superado=True" nos marcos. Vale para toda missão com ator.
6. **Partidas já abertas** não ganham o ator: seguem a regra antiga dos marcos. Os três pontos aparecem nelas e só somem
   quando a causa é descoberta.

### Resultados

- Bateria focada (8 arquivos): **273 passaram**, nenhuma falha. Na retomada eram 8 falhas em 267.
- Vizinhança que cita o farol ou o catálogo (61 arquivos): **1069 passaram**. Antes dos ajustes, 14 falhas em 1062.
- Demais testes que montam mundo ou abrem saga (111 arquivos): **1533 passaram**.
- `ruff check app` e os testes tocados: limpos. `scripts/catraca.py`: sem piora. A suíte completa fica com o CI.
