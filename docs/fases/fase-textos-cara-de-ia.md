# Fase — matar a "cara de IA" nos textos do jogo (auditoria de UX, frente de texto/servidor)

Branch `caju/textos-cara-de-ia` (worktree `rpg-textos-ia`), saída de `40a13f00` (main).
Base: `~/workspace/proactivity/auditoria-ux-completa-23-12/auditoria.md`, achados A02, A03, A04, A05, A10, A11, A12, A13.
Fora: A01 (frase dos Diamantes, decisão do Erick), layout/CSS, demais achados. **Sem push e sem PR**: a mesa publica.

## Checkpoint

- [x] A02 — "motor" some das telas do jogador
- [x] A03 — servidor tira o parêntese de escolha da narração; nome próprio com maiúscula
- [x] A04 — sem emoji em texto narrado/capitular; glifo de escolha consequente; botão de som
- [x] A05 — origem de "A névoa se move e a cena espera a sua próxima ação." (veredito)
- [x] A10 — login cru nunca no lugar do nome do herói
- [x] A11/A12 — plural e formato dos textos de sistema; objetivo do Diário
- [x] A13 — ideias da cena nascem do contexto; genérica some
- [ ] Provas: testes focados + vizinhos, ruff, catraca, roteiro no servidor falso antes/depois
- [ ] RESUMO.md

## Notas por passo

(atualizado a cada passo concluído)

- **A03/A04 (commit 1).** Causa única: `app/escolhas.py` escrevia `⚖️ Escolha: <pergunta> (<rótulos em minúsculas>)`;
  o ⚖️ não estava na lista de glifos do front, a linha caía na prosa e o emoji virava a capitular. Agora a linha é
  só `⚖️ Escolha: <pergunta>` (a pergunta já diz as duas saídas), o front reconhece **qualquer** linha que abre com
  emoji como linha do motor (eram ~70 emoji de motor sem glifo: 📦 🤝 ⛓ 🔔…) e troca o emoji pelo glifo
  tipográfico (⚖︎; os sem glifo próprio viram ◆). O `.glifo` da linha do motor já era `var(--ouro-texto)` = #CFA94A:
  nenhum CSS novo. Prosa do narrador: `app/prosa_limpa.py` (sem emoji + sem menu entre parênteses) no solo
  (`texto_da_cena`), na mesa (`grupo_narracao`) e no duelo (só emoji). Front: `semEmoji` tira emoji solto da prosa,
  avisos e crônica da mesa. Som da mesa de dados: o mesmo SVG do alto-falante da voz (atributos no SVG, sem CSS).
  Irmãos achados na varredura: "🔥 Em Fúria" (mesa e duelo), chips 🧠 🧱 🌑 🪨 do turno, 🔒 (pontos, rankings), ⚠ (treino).
- **A02 (commit 2).** 22 textos de tela trocados (missão solo, mesa, duelo, criação, HUD, dicas, Novidades) +
  2 do servidor que chegam ao jogador (descrição de "Folhear o Amanhã" e a linha ✨ de habilidade sem teste).
  "o motor decide se há teste" → "o Mestre decide se há teste"; revisão do herói → "Os números já seguem as regras
  da Guilda"; aria-label "Resultado do motor" → "Resultado da jogada". Ficaram de fora, de propósito: comentários,
  prompts do narrador (o jogador não vê), admin, `/api/voz/motores` (rota) e a trava interna da Torre em grupo
  (`torre_motor.py`, "PR 07": não chega ao jogador, o teste a prende). A01 (Diamantes) intocado e protegido por teste.
- **A10 (commit 3).** Servidor: `GrupoService._nome_na_mesa` (herói sentado, ou "Um herói"/"Um convidado") em todas as
  mensagens de sistema da sala/mesa (pausou, retomou, deixou, recusou, não quer jogar agora, saiu da sala, agora é o
  anfitrião, encerrou, segue sozinho, entrou pelo link), no "Faltam:" da votação, no aviso de convite (`anfitriaoNome`),
  no "Convite de …" da lista de mesas e na conversa da sala (`nome`). "Entrou pelo link" agora sai depois de sentar,
  com o herói. Front: `quem()` sem login; assentos, sala de espera, crônica, ordem, duelos (lista, placar, vez) e
  convite pelo herói. **Divergência nomeada:** o ajuste "lobby responsivo, item 4" mostrava `Taro (login)` para
  distinguir homônimos; agora a distinção é pelo assento ("Taro (2º assento)"), e o teste do item 4 foi atualizado.
  Ficam com o login, de propósito (fora da ficção, por conta): lista de amigos/convidar amigo, "Jogaram com você"
  (adicionar amigo) e os atalhos de "desafiar de novo" que preenchem o campo de login do desafio.
  Ajuste colateral: o ícone SVG do som é defensivo (DOM mínimo dos testes da mesa não tem `createElementNS`).
- **A11/A12 (commit 4).** Plural de verdade: `rotuloRunas` no front (Loja, Técnicas, Árvore, Aventuras, cena) e
  `app.frases.plural/runas` no servidor (Árvore, Brado de Ferro, uso por missão, escolha, conclusão, retorno, instrutor,
  recompensa pela cabeça, Diamantes, mesa). "derrota(s)", "pedido(s)", "convite(s)", "duelo(s)", "mesa(s)" resolvidos.
  Loja: "12 itens à venda" / "24 de 214 com esses filtros (271 à venda nesta aba)" no lugar de "Mostrando 1 de 1 itens"
  (a paginação em si é A30, layout, fora). "Objetivo cumprido: …" (e "não cumprido", "deixado para trás", "Novo
  objetivo") no lugar de "Objetivo (concluída)" e do "concluida — " sem acento. Novidades: título e `<title>`.
  A12: o `como` dos marcos ("diga o que o protagonista faz com X") virou "decida o que fazer com X" em todas as
  missões, contratos, travessias, sagas, no pacote, nas entradas YAML do importador e nos JSON gerados (mesmo texto
  nos dois); "Rumo: só falta decidir…: a escolha é sua."
- **A13 (commit 5).** `app/engine/acao_fontes.ideias_da_cena(world)` lê o que o motor já guarda (as mesmas fontes de
  `opcoes_de_repeticao`): até 2 NPCs presentes **e** apresentados ("Falar com …"), o objeto que está no lugar
  ("Examinar …") e a última pista ("Seguir a última pista"). Vai para a tela em `mundo_publico()["ideiasDaCena"]`
  (como `opcoesCombate`), sem estado novo. Solo e mesa usam esse campo; sem contexto, a lista fica vazia e sobra só o
  "Seguir:" (rumo). "Observar a cena" e "Andar sem ser visto" saíram das sugestões (o servidor continua entendendo
  essas ações se o jogador escrever). Testes atualizados: `sugestao-um-clique.test.mjs` (o genérico some; o chip de
  contexto envia; desabilitado continua testado com um chip real) e `test_sugestao_de_conversa_so_com_quem_esta_na_cena`
  (regra agora no servidor). Checador manual `checar-sugestao-um-clique.mjs` (não está no CI) passa a clicar no chip da
  escolha do farol — o "Observar a cena" já não aparecia ali, porque a escolha abre junto com a cena.
- **A05 (commit 6).** Veredito: **é só do narrador falso.** A frase existe em um único arquivo, `app/llm_fake.py`
  (`FakeGateway.stream` e `FAKE_CENA`), e `build_gateway` só devolve o `FakeGateway` com `Settings.fake` (o
  `RPG_LLM_FAKE` do CI e dos testes). Em produção a abertura da Prova é escrita pelo narrador a partir de
  `PROVA.abertura`; o "quadro vazio" do print é o falso. Jogo não mudou. Dois testes prendem o veredito
  (`test_a05_*` em `tests/test_textos_cara_de_ia.py`). Registro para depois (fora do escopo, não mexido): a narração
  de reserva do servidor quando nenhum provedor responde na abertura ("Você age, e o mundo responde. Em <local>, a cena
  segue à sua volta. O que você faz agora?", `memory.narrativa_de_reserva`) tem o mesmo tom genérico.
