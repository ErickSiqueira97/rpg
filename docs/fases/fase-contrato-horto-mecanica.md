# Fase — Contrato Horto Borrado: mecânica de verdade (Onda das Missões, Lote A 1/3)

**Ordem do Erick (20/12 21:27):** pausar tudo o resto; todas as cadeiras no retrofit das missões.
**Frente:** Sasa (perfil padrão), worktree `rpg-contrato-horto`, branch `caju/contrato-horto-mecanica`, base `e5afa7f`.
**Origem:** desenho do lote 1 (Caju), seção "Contrato 2 — `contrato-horto-borrado` — FURTIVIDADE + PONTOS".

## Diagnóstico

`contrato-horto-borrado` (rank E, nível 2, `app/contratos.py`) é molde puro: os beats narram a descoberta da bica e as
rotas contra a Lebre Borrão, mas nada no motor sustenta isso. Um teste vencido qualquer fechava `bicaAchada`.

## Escolha: furtividade + pontos (o caminho principal; o fallback não foi preciso)

O motor (`app/engine/npcs.py`) já dá conta: percepção passiva, estado `furtivo`, suspeita e `aliado`.

1. **Os coelhos são o ator vigia** (`ninhada`, nome público "Ninhada de tinta"). A Lebre é o `aliado` dela, não o
   `inimigoId`: assim a Lebre mantém nome e ficha, e vencê-la não entrega a bica de brinde.
2. **Pistas** da ninhada alimentam `bicaAchada` (`marcoAoIdentificar`, 3 de peso), CD 11 a 13, nenhuma obrigatória.
3. **Pontos**: pegadas (arredores), canteiros (investigar) e Dalva (conversar). Dois quaisquer acham a bica.
4. **Chegar à bica sem ser percebido** dá ataque surpresa na Lebre (vantagem). **Percebido**, não há vantagem; com
   barulho repetido a ninhada chama a Lebre, que entra na luta sozinha.
5. **`marcos_extras` de `destinoDoNinho`**: as três saídas do beat final, sem mudar as opções.

## Não mexer

id, título, rank, nível, `final_enemy` e ficha, recompensas, tema, `span`, mapa, `app/escolhas_dados.py` e o motor.

## Checkpoint

- [x] Desenho da frente (este documento).
- [x] Testes novos, vistos falhando antes do código (15 falhas em 20).
- [x] Mecânica em `app/contratos.py`.
- [x] Vizinhança, ruff e catraca.
- [x] Desfecho escrito aqui.
- [ ] Revisão, push e PR (Caju). Sem push nesta frente.

## Desfecho (21/12)

### A mecânica como ficou, marco a marco

- **`bicaAchada`:** só as pistas da ninhada fecham (3 de peso). `pegadas` arredores CD 11 (2), `faixa` investigar CD 12
  (1), `encanamento` conversar CD 12 (2), `focinhos` observar CD 11 (1), `bebedouro` seguir CD 13 (2). Os três pontos
  (pegadas, canteiros, Dalva) usam as três primeiras, e dois quaisquer bastam.
- **`lebreSuperada`:** o encontro muda conforme a chegada.
  - Sem pista nenhuma: ir direto custa PV e dá vantagem ao primeiro ataque da Lebre (regra do motor). Com uma pista, não.
  - Escondido (percepção passiva da ninhada: 12): ataque surpresa, com vantagem.
  - Percebido: luta sem vantagem. Com barulho repetido, a ninhada chama a Lebre e ela entra na luta sozinha.
  - Cor fresca: distrai a ninhada (−5 na percepção dela) e facilita a chegada.
  - Água limpa: afugenta a Lebre com 20 natural; se falhar, ela ataca.
- **`destinoDoNinho`:** três saídas em `marcos_extras`, com o texto do beat final.

### Divergências e lacunas (nomeadas, sem mexer no motor)

1. **Lacuna AFUGENTAR-CHEFE. Pede decisão do Caju/Erick.** O desenho queria que a chegada furtiva destravasse afugentar
   ou atrair a Lebre. O motor não tem como: o chefe só é superado por luta ou por teste social com 20 natural (regra do
   Erick, 15/12), escondido ou não. Aqui, a chegada furtiva destrava o ataque surpresa. Afugentar com água limpa existe,
   mas depende do 20 natural e não melhora com o preparo.
2. **Atrair virou distrair a ninhada.** Dirigida à própria Lebre, a cor fresca conta como tentativa de enganar o chefe
   (20 natural, ou ela ataca). O beat 4 foi reescrito para apontar a ninhada e não prometer o que o motor não faz.
3. **As opções do desfecho mudam na tela.** Antes apareciam as da rotina de praga ("Destruir o ninho", "Levar um ovo de
   prova à Guilda"), porque o rótulo do marco é o mesmo. Agora são as do beat final. Nenhuma opção do roteiro mudou.
4. **Teste vencido solto não acha mais a bica;** só as pistas. Se o narrador insistir no marco em dois turnos, o motor
   aceita (válvula contra loop, igual em toda missão com ator).
5. **Dalva precisa ser convencida.** Conversa comum não rola teste, e sem teste não há pista. A dica diz "pedir" e o beat
   3 diz que ela tem vergonha do descuido.
6. **Lacuna VOZ-DE-BICHO.** As frases do motor são de gente: a nota de conversa ao narrador trata a ninhada como quem
   fala, e o aviso de falha repetida sugere "pedir ajuda a Ninhada de tinta". A `descricao` avisa o narrador que são
   bichos e que quem responde é Dalva; a sugestão na tela continua.
7. **Partidas já abertas** não ganham a ninhada: seguem a regra antiga, com os três pontos à mostra até acharem a bica.

### Resultados

- `tests/test_contrato_horto_mecanica.py`: **21 passaram**.
- Vizinhança (120 arquivos: contratos, pontos, npcs, guilda, farol, sagas e catálogo, com o arquivo novo incluído):
  **1997 passaram**, nenhuma falha. Nenhum teste existente foi alterado.
- `ruff check app` e o teste novo: limpos. `scripts/catraca.py`: 55 funções acima de 12, mypy no motor com 0 erros, sem
  piora. A suíte completa fica com o CI.
- `docs/mapa-do-que-falta.md` não tem item para esta frente; nada a marcar.
