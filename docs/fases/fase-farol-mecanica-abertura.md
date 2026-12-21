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
- [ ] Implementação na sessão Sasa.
- [ ] Revisão do diff + testes focados pelo Caju.
- [ ] Push + PR draft (mesa do Caju mergeia; sem merge nesta frente).
