# RESUMO — F2c + F2d + F2e: estrutura, inglês e plural no texto do jogador

Branch local `caju/f2-estrutura-ingles-plural` (worktree `rpg-f2rest-sasa`), base main `2fbb217c` (já com o #482).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-f2-estrutura-ingles-plural.md`.
Plano: `~/workspace/proactivity/refatoracao-sem-cara-de-ia-23-12/plano.md`, frentes F2c, F2d e F2e.
Regra seguida: só muda o que o JOGADOR lê. Fora, de propósito: `static/privacidade.html` e `static/excluir-conta.html`,
"VIP" (A73), a Bíblia das sagas, prompts do narrador, admin, rotas e chaves de API. Nenhum `.css` mudou.

## Commits

| Commit | O quê |
|---|---|
| `3e1175f3` | Documento da fase (checkpoint) |
| `95e2d457` | F2c/F2d nas sagas: "você" no lugar de "o protagonista" e "masmorra" no lugar de "dungeon", só no que chega à tela |
| `b8eba18f` | F2c/F2d nas telas: "turno com narrador", "Fale com a gente", "Erro", "Entre na sua conta", "masmorras do Rasgo" |
| `969c85ce` | Checkpoint atualizado |
| `11bd442f` | F2e: plural de verdade + teste da fase `tests/test_textos_f2_estrutura.py` |
| (último) | Provas, mapa do que falta e este resumo |

## O que o jogador vê de diferente

- **Sagas (F2c).** 152 textos: as marcas que vão para o Diário ("Ato 2: Você guardou a página de Anacronte.",
  "Quitéria Alinhavo ficou ao seu lado."), objetivos ("A Guilda do Arremate manda você fechar uma fenda…"), pistas
  ("Você já viu anos fiados em linha em Urdume…"), revelações e eventos ("…se enche com o seu nome"). Pronomes
  acertados à mão ("tirar a sua vaga", "no seu bolso", "mandou chamar você"); "entrar sozinho" virou "sem companhia".
- **Inglês (F2d).** "O mundo das masmorras", "A masmorra impossível", "O nó sem masmorra", premissa e atos da Cicatriz,
  evento do Avesso, conjunto do Rasgo. Menu da conta "Feedback" → "Fale com a gente" (o tipo "Bug" vira "Erro"; o
  valor `bug` da API fica). 401 do servidor: "Entre na sua conta." Novidades: "login, lobby" → "entrada, saguão".
- **Máquina aparecendo (F2c).** "Isso gasta 1 turno com IA" → "turno com narrador" (o mesmo nome que a cota e a loja
  já usavam); idem no treino de duelo e no pátio.
- **Plural (F2e).** "1 rodada" em magias, itens, frascos, especiais, duelo e Prova; "Ainda resta 1 ponto", "falta 1 nó",
  "Volta 1 ponto", "até 1 nível"; Guilda "1 Ponto de Aferição", "falta 1 dia"; Eco "A Guarda de Véspera procura X"
  (no lugar de "X é procurado(a)").

## Como foi feito sem tocar no narrador

`tmp-testes/f2/varre.py` (fora do repo) lista o que das missões/sagas chega à tela (objetivo, título, marcos, pistas,
pontos, saídas, premissa, resumo/revelação/evento do ato, marcas, pistas de entrada). A troca foi aplicada trecho a
trecho, exigindo ocorrência única no fonte. Prova: o dump de tudo o que só o narrador lê (beats, abertura, Bíblia,
notas, segredos dos atores, função do ato) é **idêntico** antes e depois.

## Provas

- Teste novo `tests/test_textos_f2_estrutura.py` (9 testes): **8 falham no main** e passam aqui (o 9º prende que o roteiro
  do narrador segue igual).
- Testes focados e vizinhos (sagas, textos, guilda, magias, itens, duelo, prova, eco, árvore, técnicas, treino,
  novato, feedback, sessão): ver resultado no checkpoint.
- `node --test tests/js/*.test.mjs`: 343/343.
- `ruff check .`: limpo. `python scripts/catraca.py`: exit 0 (54 funções acima de 12, mypy do motor 0 erros).
- Testes que prendiam o texto antigo, atualizados com o texto novo (mesma asserção, sem afrouxar):
  `test_missao_polimentos.py` ("turno com narrador"), `test_novato_fluxo.py` (aria-label "Fale com a gente").

## Divergências e pendências (para o corpo do PR)

- **"Eco do Protagonista"** (chefe do Ato 5 das Seis Eras; marca, marco e mapa) ficou: é nome próprio, renomear é
  decisão criativa do **Erick**.
- **"dungeon" no narrador:** a Bíblia, os beats da Cicatriz e a fala final do Ato VI ("A próxima não precisará de uma
  dungeon") seguem com a palavra, porque só o narrador lê. Risco registrado: ele pode repetir "dungeon" na prosa.
  Decidir se a fala final (que o narrador reproduz para o jogador) entra numa rodada própria.
- **"Fale com a gente"** é texto novo de menu (antes "Feedback"): copy simples, sem mudança de layout; se o Erick
  preferir outro nome, é uma troca de uma linha em `static/index.html`.
- **Colisão possível com a F2g** (regência "obedecer a"): a marca `ordem_obedecida` da Legião foi reescrita aqui
  ("Você obedeceu a ordem…") sem mexer na regência; quem fizer a F2g mexe na mesma linha de `app/saga_legiao.py`.
- `RESUMO.md` da frente anterior (#482) foi substituído por este.

## Fecho da mesa (publicação, 23/12)

- Head final da entrega: este commit de fecho, sobre `7c00b5fc` (a referência de head se confirma
  no PR). Entrou também um commit de fecho com 3 correções de uma linha que a sessão deixou sem
  commitar (consequência "perseguir" da Guarda de Véspera sem o molde "procura {quem} por {tipo}"
  em `app/echo.py` + os testes `test_sagas.py` e `test_ux4_secundarias.py` no texto novo).
- Os 7 casos restantes do PluralFixo (42 → 7) estão listados com o motivo no fim de
  `docs/fases/fase-f2-estrutura-ingles-plural.md`: são 7 comentários/docstring citando o erro
  antigo como exemplo da correção; texto de jogador com plural fixo: zero.
