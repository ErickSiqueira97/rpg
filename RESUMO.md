# RESUMO — textos sem cara de IA (auditoria de UX, frente de texto/servidor)

Branch local `caju/textos-cara-de-ia` (worktree `rpg-textos-ia`), saída de `40a13f00` (main).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-textos-cara-de-ia.md`.
Base: `~/workspace/proactivity/auditoria-ux-completa-23-12/auditoria.md`, achados A02, A03, A04, A05, A10, A11, A12, A13.
Fora, de propósito: **A01** (frase dos Diamantes, decisão do Erick: intocada e protegida por teste), qualquer
layout/CSS (nenhum `.css` mudou) e os outros achados.

## Commits

| Commit | Achado |
|---|---|
| `fc1f7a0c` | A03/A04: a escolha sai sem parêntese, sem emoji e sem capitular de emoji |
| `cbe863c6` | A02: a palavra "motor" sai das telas do jogador |
| `3f7e71ca` | A10: o login da conta nunca aparece no lugar do herói |
| `7b41790c` | A11/A12: plural e formato dos textos de sistema |
| `80e2a220` | A12: o teste do desfecho acompanha o objetivo reescrito |
| `a7895aea` | A13: as ideias nascem da cena e a genérica some |
| `3616e035` | A05: a frase da névoa é só do narrador falso (testes do veredito); item marcado no mapa |

## O que mudou, por achado

**A03, a escolha entre parênteses.** Era uma causa só: `app/escolhas.py` escrevia
`⚖️ Escolha: <pergunta> (socorrer o guarda ou seguir o símbolo)`. Agora a linha é só `⚖️ Escolha: <pergunta>`,
porque a pergunta já diz as duas saídas e as opções vivem nos botões. O servidor também limpa a prosa do narrador
com o novo `app/prosa_limpa.py`:
- Tira o parêntese só em minúsculas no fim do parágrafo, "(x ou y)".
- Tira qualquer parêntese que repita os rótulos dos botões.

A limpeza vale no solo (`texto_da_cena`) e na mesa (`grupo_narracao`). Parêntese comum, com nome próprio ou que
não é menu, fica.

**A04, emoji.**
- O servidor tira emoji da prosa narrada no solo, na mesa e no duelo.
- No front, qualquer linha do motor que abre com emoji vira linha do motor. Antes o ⚖️ e uns 70 emoji (📦 🤝 ⛓ 🔔…)
  não estavam na lista de glifos, caíam na prosa e viravam a letra capitular.
- O emoji vira glifo tipográfico: ⚖︎ na escolha, ◆ nos que não têm glifo próprio. O `.glifo` dessas linhas já era
  `var(--ouro-texto)`, então a escolha consequente sai com o glifo em ouro sem nenhum CSS novo.
- `semEmoji` limpa emoji solto na prosa, nos avisos e na crônica da mesa.
- O botão de som da mesa de dados usa o mesmo alto-falante em SVG do `#voz-alternar`, com o X quando está mudo e os
  atributos no próprio SVG. Não houve desenho novo.
- Outros emoji achados na varredura: "🔥 Em Fúria" (mesa e duelo), os chips 🧠 🧱 🌑 🪨 do turno, 🔒 (pontos e
  rankings) e ⚠ (treino).

**A02, a palavra "motor".** 22 textos de tela e 2 do servidor que chegam ao jogador:
- "o motor decide se há teste" → "o Mestre decide se há teste".
- Na revisão do herói: "Os números já seguem as regras da Guilda".
- "Conferindo as regras da Guilda…"; "O Mestre resolve a jogada…".
- O aria-label passa a ser "Resultado da jogada".
- A descrição de Folhear o Amanhã e a linha de habilidade sem teste.

Ficaram de fora, de propósito: comentários, prompts do narrador, ADM, a rota `/api/voz/motores` e a trava interna
`torre_motor.py`, que não chega ao jogador e tem um teste que a prende.

**A10, o login no lugar do herói.**
- No servidor, `GrupoService._nome_na_mesa` devolve o herói sentado, ou então "Um herói" / "Um convidado". Ele vale
  em todas as mensagens de sistema da sala e da mesa: pausou, retomou, deixou, recusou, não quer jogar agora, saiu
  da sala, novo anfitrião, encerrou e entrou pelo link. Vale também no "Faltam:"/"votaram", no aviso de convite
  (`anfitriaoNome`), no "Convite de …" e na conversa da sala.
- No front, a mesa, a sala de espera, o aviso de convite, Aventuras e Duelos (lista, placar e vez) usam o nome do herói.
- **Divergência nomeada:** o item 4 do ajuste "lobby responsivo" mostrava `Taro (login)` para separar homônimos.
  Agora a distinção é pelo assento, "Taro (2º assento)", e o teste do item 4 foi atualizado para isso.
- Ficaram com o login, de propósito, por serem telas da conta e fora da ficção: a lista de amigos e o convidar
  amigo, "Jogaram com você" e os atalhos de "desafiar de novo", que preenchem o campo de login.

**A11/A12, plural e formato.**
- O plural agora é de verdade: `app.frases.plural/runas` no servidor e `rotuloRunas` no front. "1 Runa",
  "derrota/derrotas", e também "uso/usos", "pedido(s)", "convite(s)", "duelo(s)" e "mesa(s)".
- Loja: "12 itens à venda" e "24 de 214 itens com esses filtros (271 à venda nesta aba)" no lugar de
  "Mostrando 1 de 1 itens".
- "Objetivo cumprido / não cumprido / deixado para trás / Novo objetivo" no lugar de "Objetivo (concluída)".
- "Changelog" → "Novidades" no título e no `<h1>`.
- No Diário, "diga o que o protagonista faz com X" → "decida o que fazer com X". A troca vale em todas as missões,
  contratos, travessias, sagas, no pacote, nas entradas YAML do importador e nos JSON gerados, com o mesmo texto
  nos dois.

**A13, as ideias genéricas.**
- `app/engine/acao_fontes.ideias_da_cena(world)` lê o que o motor já guarda, sem estado novo. Devolve até 3 ideias:
  - "Falar com …" para até 2 NPCs presentes **e** já apresentados;
  - "Examinar …" para o objeto do lugar;
  - "Seguir a última pista".
- Isso chega à tela em `mundo_publico()["ideiasDaCena"]`, e o solo e a mesa usam esse campo.
- Sem contexto, a lista fica vazia. "Observar a cena" e "Andar sem ser visto" saíram das sugestões, mas o servidor
  segue entendendo essas ações se o jogador as escrever.

## A05: veredito

**"A névoa se move e a cena espera a sua próxima ação." é só do narrador falso.**
- A frase existe num único arquivo, `app/llm_fake.py` (`FakeGateway.stream` e `FAKE_CENA`).
- `build_gateway` só devolve o `FakeGateway` com `Settings.fake`, que é o `RPG_LLM_FAKE` do CI e dos testes.
- Em produção, a abertura da Prova é escrita pelo narrador a partir de `PROVA.abertura`. O "quadro vazio" do print é
  o narrador falso.
- O jogo não mudou. Dois testes prendem o veredito (`test_a05_*` em `tests/test_textos_cara_de_ia.py`).

**Registro para depois (fora do escopo, não mexido):** quando nenhum provedor responde na abertura, o servidor usa
uma narração de reserva com o mesmo tom genérico: "Você age, e o mundo responde. Em <local>, a cena segue à sua
volta. O que você faz agora?" (`memory.narrativa_de_reserva`). Também notei, sem mexer, que no farol a linha da
Escolha é oferecida de novo no turno 1, porque `escolhaOferecida` é 0 na abertura e o 0 conta como "não oferecida".

## Provas

- **Testes novos:** `tests/test_textos_cara_de_ia.py`, 29 testes, todos passando. Cobrem:
  - o servidor sem parêntese e sem emoji no solo, na mesa e no duelo;
  - as funções de glifo do front, rodadas no node;
  - a varredura de "motor" nos literais de tela;
  - o login fora das mensagens da mesa;
  - os plurais;
  - as ideias da cena;
  - o veredito do A05.
- **Testes vizinhos, rodados a cada passo e com todos passando:**
  - A03/A04: 177.
  - A02: 195.
  - Mesa, duelo e sala de espera: 341, mais 49 nos testes de grupo atualizados.
  - A11/A12: 1692.
  - A13: 2426.
- **Testes atualizados, sem enfraquecer nenhum.** O texto esperado mudou, e a asserção nova é a negação do texto
  velho mais o texto novo:
  - `test_fase0_missao_farol`, `test_novato_fluxo` e `test_fase2_frente_a`;
  - `test_convite_mesa`, `test_campanha_pausa`, `test_ajustes_lobby_responsivo` (item 4: a divergência acima) e
    `test_saguao`;
  - `test_ux4_secundarias`, `test_ux3_saguao` e `test_fim_de_missao_desfecho`;
  - os JS `mesa-som-mudo` (o ícone confere mudo/ligado e a ausência de emoji), `pontos`, `desfecho` e
    `sugestao-um-clique`.
- **Suíte JS inteira:** `node --test tests/js/*.test.mjs`, 337 de 337.
- **ruff 0.16.9:** `ruff check app` sem nenhum aviso.
- **Catraca:** `python scripts/catraca.py` passou, com 54 funções acima de 12 e 0 erros do mypy no motor.
- **Suíte Python completa:** não rodou aqui, como pedido; roda no CI.
- **Checadores de tela (`scripts/ux`):** nenhum depende dos textos trocados.

### Roteiro jogado no servidor falso, antes e depois

`../tmp-testes/textos-ia/scripts/roteiro.py` roda o app em modo falso via ASGI:
- cria a conta, aceita o termo, cria o herói e abre "O sinal do farol";
- joga a abertura e mais 2 turnos;
- imprime o texto que o servidor grava e o que a tela desenha, usando as funções do próprio `static/app.js` no node:
  as linhas do motor, a prosa e a letra capitular.

A segunda passagem faz o narrador falso imitar o vício da IA, com emoji na prosa e a escolha entre parênteses no
fim. O "antes" rodou num worktree temporário da main `40a13f00`, já removido. As saídas completas estão em
`../tmp-testes/textos-ia/roteiro-antes.txt` e `roteiro-depois.txt`.

Dica sob o campo "O que você faz?":
```
ANTES : … O motor decide se há teste e rola os dados; o narrador conta o que aconteceu.
DEPOIS: … O Mestre decide se há teste, rola os dados e conta o que aconteceu.
```

Abertura com o narrador imitando a IA:
```
ANTES — servidor grava:
  ⚖️ Escolha: Um dos guardas do cais escorregou … Socorrê-lo ou seguir o símbolo enquanto ele ainda brilha no poste? (socorrer o guarda ou seguir o símbolo)
  🌫️ A névoa engrossa sobre o cais e um gemido sobe das pedras. O símbolo no poste ainda brilha, fraco. ⚓
  O guarda estende a mão para você. (socorrer o guarda ou seguir o símbolo)
ANTES — tela: linhas do motor [] · a escolha cai na prosa · letra capitular '⚖'

DEPOIS — servidor grava:
  ⚖️ Escolha: Um dos guardas do cais escorregou … Socorrê-lo ou seguir o símbolo enquanto ele ainda brilha no poste?
  A névoa engrossa sobre o cais e um gemido sobe das pedras. O símbolo no poste ainda brilha, fraco.
  O guarda estende a mão para você.
DEPOIS — tela: linhas do motor ['⚖︎ Escolha: …'] (glifo em ouro) · prosa sem emoji · letra capitular 'A'
```

Turno com teste:
```
ANTES  — tela: linhas do motor ['⚂ Força: …', '◆ Usar Inspiração? …'] · a escolha ainda na prosa · capitular '⚖'
DEPOIS — tela: linhas do motor ['⚂ Força: 12 + 0 = 12 vs CD 12 — sucesso', '◆ Pista: …', '⚖︎ Escolha: …'] · capitular 'A'
         ideiasDaCena: ['Seguir a última pista']
```

Nas duas passagens do "depois", nenhuma linha gravada ou desenhada tem parêntese de escolha, emoji na prosa ou a
palavra "motor".
