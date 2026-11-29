# Mesa de dados 3D — Fase 0 (auditoria e recomendação)

Estado do código auditado: `main` em `20c7e27` (F3: técnicas individuais). Data: 29/11/2026.
Nada do jogo foi alterado nesta fase. Os testes de bibliotecas rodaram fora do repositório.

## 1. Como o motor rola dados hoje

- `app/engine/rng.py`: todo dado sai de `roller(seed)` (SHA-256 → `random.Random`), `roll_die` e `roll_d20` (vantagem/desvantagem). O resultado é **determinístico pela semente**.
- **Histórias** (`app/narrator.py`): um turno é uma requisição só, em SSE.
  1. Texto do jogador → moderação → cota.
  2. Semente `turn_key(saga_id, nº de mensagens, texto)`. Se já existe linha em `rolls` (PK `saga_id, turn_key`), reaproveita.
  3. Senão, o **árbitro LLM** devolve só a intenção (tipo, perícia, atributo); o **código** (`resolve_action`) decide CD, rola e aplica. Grava em `rolls`.
  4. O narrador recebe `RESULTADO_TRAVADO` (`format_locked`) e não pode contradizê-lo (`contradicts` + nova tentativa).
  5. Eventos: `token` (prosa), `troca` (prosa com as linhas mecânicas na frente), `done` (mundo), `erro`.
- **Duelos PvP** (`app/pvp.py`): requisição JSON (sem SSE). Semente `duel_id|rodada|assento` (não depende do texto). Mesmo `resolve_action`. Iniciativa d20 em `_start`.
- **Arena / Professor / simulador** (`app/engine/duel.py`): luta automática só com o motor, sem narrador.
- **O frontend não recebe dados estruturados.** Os números chegam só como texto em `linhas` (“⚔️ Ataque: 17 + 5 = 22 vs CA 15 — acerto · dano 1d8 + 3 = 9”). O dicionário `rolagem` guarda só o d20 do último golpe (`dados`, `usado`, `mod`, `prof`, `total`, `cd`, `resultado`, `dano`), e não vai para a tela.
- **Uma ação resolve várias rolagens de uma vez**: d20 do jogador, dano, dano extra (forma, elixir, golpe oculto, presa marcada), ataques e dano dos inimigos no mesmo turno, salvaguarda contra a morte etc.

## 2. Mapeamento dos sete dados (uso real no código)

| Dado | Mecânicas existentes | Onde |
|---|---|---|
| D4 | Dano de adaga; elixir de fúria +1d4; Vida Falsa 2d4+4 PV temporários; poções 2d4+2 e 4d4+4; risco `dano_leve` 1d4 | `equipment.py`, `resolve.py` (`_extra_damage`, técnica modo vigor, `_risk_damage`), `world.py` (poção) |
| D6 | Dano de armas (espada curta, maça, bordão, arco curto…); técnicas de ataque 2d6 / (círculo+2)d6; cura (círculo+1)d6; golpe oculto ⌈nível/2⌉d6; presa marcada 1d6; forma 1d6; recuo 1d6; risco `dano_medio`; dado de vida (Grimorista, Desperto); artes marciais d6 no nível 1–4; ataque natural Feral; dado de bônus | `resolve.py`, `combat.py`, `techniques.py` |
| D8 | Dano de rapieira, espada longa, arco longo, besta leve; forma suprema 2d8; risco `dano_grave`; dado de vida (8 classes); artes marciais 5–10 | `equipment.py`, `resolve.py`, `sheet.py`, `combat.py` |
| D10 | Besta pesada; espada longa versátil; Retomar Fôlego 1d10 + nível; dado de vida (Espadachim, Caçador, Sentinela); artes marciais 11–16 | `equipment.py`, `resolve.py:496`, `sheet.py` |
| D12 | Machado grande; dado de vida do Furioso; artes marciais 17+ | `equipment.py`, `sheet.py`, `combat.py` |
| D20 | Testes de perícia e atributo; salvaguardas; ataques (jogador e inimigos); iniciativa (PvP, arena); salvaguarda contra a morte; domínio; furtividade; veneno de poção; rerrolagem da Inspiração Heroica; Pequenino rerrola o 1 | `resolve.py`, `pvp.py`, `duel.py`, `world.py` |
| D100 | **Nenhuma mecânica usa.** | — |

Observações:
- O sopro 1d10 do Sangue de Dragão existe só como texto do catálogo (`catalog.py:26`); o motor não rola. Não entra na mesa até existir no motor.
- D100 fica suportado na mesa (pedido do projeto), mas sem uso mecânico. Convenção proposta: dois D10 (dezenas 00–90 + unidades 0–9), **00 + 0 = 100**, como no SRD.

## 3. Bibliotecas estudadas

Os três pacotes foram baixados e lidos. As duas WebGL rodaram de verdade num benchmark (seção 5).

| Critério | Dice Box (`@3d-dice/dice-box` 1.1.4) | Dice Box ThreeJS (`@3d-dice/dice-box-threejs` 0.0.12) | dice-roller-3d (drdreo) |
|---|---|---|---|
| Tecnologia | BabylonJS 5.57 + AmmoJS (WASM), física e render num Web Worker com OffscreenCanvas | three.js 0.143 + cannon-es 0.20, tudo na thread principal | CSS 3D + LESS, webpack 4 |
| Visual | O melhor: temas com mapa normal/especular, temas CC0 extras | Bom: materiais (metal, vidro, madeira), colorsets, texturas | Simples: só um cubo |
| Física | A mais realista (Ammo) | Convincente (cannon-es) | Nenhuma: keyframes fixos |
| Dados | d4–d20 e d100 | d4–d20 e d100 | **Só D6** |
| Resultado definido pelo servidor | **Não existe** (zero ocorrências no código) | Existe (`"1d20@17"`): simula o lance e troca a numeração das faces. **Falhou no teste**: D4 quase sempre, D8 às vezes, D100 sempre que o valor não é múltiplo de 10 | Não |
| D100 | Dado único de dezenas + d10 | **Um dado só de dezenas**; `1d100@37` caiu em 60 e 80 | — |
| Personalização / skins | Temas por JSON + texturas | Colorsets e materiais por config | Só CSS |
| Peso | `dist` 5,4 MB; worker 1,4 MB + core 0,2 MB min + Ammo WASM 0,2 MB | ES 0,7 MB não minificado (three embutido) + texturas/sons opcionais | Mínimo |
| Licença | MIT (temas extras CC0) | MIT | MIT; o `.mp3` do repositório não tem licença declarada |
| Manutenção | Último push 10/2024, 254 ★, 29 issues | Último push 11/2023, 77 ★, 13 issues, versão 0.0.x | Parado desde 09/2019, 9 ★ |
| Integração com o projeto | Frontend sem build: dá para servir os arquivos de `static/vendor`; carregamento sob demanda viável | Idem; ES module único | Trivial, mas não serve |

## 4. Recomendação de arquitetura

**Nenhuma das três atende sozinha ao requisito central** (a animação terminar exatamente no número do servidor, nos sete dados):
- Dice Box: bonita e leve para a thread principal, mas não aceita resultado definido.
- Dice Box ThreeJS: tem a ideia certa (simular e renumerar), mas a implementação erra no D4, D8 e D100.
- CSS: só D6.

**Proposta: adaptador próprio sobre three.js + cannon-es (MIT, auto-hospedados), reaproveitando a técnica da Dice Box ThreeJS com correção garantida.**
1. Simular o lance sem desenhar; ler a face que fica para cima.
2. Renumerar as faces para que a face de cima mostre o valor do servidor (D4 lê o vértice de cima, não a face).
3. Conferir no fim. Se a face visível não bater, girar o dado até a orientação da face certa nos últimos quadros. O número exibido sempre vem do servidor, nunca da física.
4. D100 = dois D10 (dezenas + unidades).

Plano B, se a fase 1 mostrar que o caminho acima custa demais: fazer um fork MIT da Dice Box ThreeJS e corrigir `swapDiceFace` para D4, D8 e D100. A Dice Box (Babylon) fica como referência visual. Ela só valeria o fork se o desempenho da thread principal virar problema, porque falta a ela a base do resultado definido.

Camadas (nada de mecânica na biblioteca visual):
- **Motor** (`app/engine`): sem mudança de regra. Novo **registrador de dados** em `rng.py`: `roll_die`/`roll_d20` anotam `{lados, valor, rótulo, quem}` numa lista do turno. A ordem de consumo do RNG não muda, então os testes e as rolagens já gravadas continuam iguais.
- **Serviço de rolagem**: o `resolve_action` devolve `dados: [...]` estruturado ao lado de `linhas`; isso é gravado em `rolls` / `duel_messages`. As linhas antigas não têm o campo e continuam funcionando.
- **Entrega**: novo evento SSE `dados` (histórias) e campo `dados` na resposta do turno (duelos), com os números, modificadores, CD e classificação **já calculados pelo motor**.
- **Mesa** (`static/mesa.js`, carregado só quando chega o primeiro pedido de dados): mostra só os dados do pedido; o jogador clica para lançar; os dados dos inimigos rolam sozinhos, em grupo separado e mais rápido; a prosa já recebida fica no buffer até o fim da animação, com teto de tempo e botão “pular”.
- **Fallback**: sem WebGL, ou em “reduzir movimento”, os mesmos números aparecem em cartões 2D com uma animação curta em CSS.
- **Cosméticos**: itens `categoria: "cosmetico"` no catálogo existente, comprados pelo caminho único `wallet.gastar_diamantes`, com o equipado salvo em `/api/eu/preferencias`. Três encaixes: aparência, animação, efeitos. A mesa só lê o id do tema; o servidor nunca lê cosmético ao resolver.

O clique do jogador é encenação: o número já foi sorteado e gravado no servidor antes da animação. Isso cumpre “o servidor é a autoridade”. A interface deve deixar isso honesto, sem sugerir que a força do clique influencia.

## 5. Achado de segurança (anterior à mesa, e a mesa piora)

Pela leitura de `narrator.py`, **sem teste executado**:
- A semente da história inclui o **texto** da ação.
- O evento `troca`, com as linhas mecânicas (o resultado), sai **antes** de gravar o turno.
- Se a conexão cai antes do `done`, o `finally` devolve o turno à cota e nada é gravado.

Ou seja: quem vê um resultado ruim pode fechar a aba e reenviar a ação com outra frase, ganhando uma rolagem nova. Hoje isso exige ler a prosa; com a mesa mostrando o d20 antes da narração, fica óbvio.

Correção proposta para a fase 2 (precisa de decisão, porque muda a semente): amarrar a rolagem pendente ao estado da saga (`saga_id` + nº de mensagens) e não ao texto. Enquanto houver rolagem resolvida e não narrada, uma ação nova reaproveita o mesmo resultado; só um texto que o árbitro classifique como ação diferente gera rolagem nova. Nos duelos a semente já não depende do texto, e `turn_seat` + `_busy` já impedem processar duas vezes.

## 6. Ambiente e desempenho (o que foi medido de fato)

Máquina de desenvolvimento: Windows 11 Home 10.0.26300, Intel Core i3-1315U (6 núcleos / 8 threads), 7,7 GB RAM, Intel UHD Graphics (driver 31.0.101.4953). Navegador: o navegador embutido do app Claude (Chromium 156), WebGL 2 e OffscreenCanvas disponíveis, renderer ANGLE/D3D11. É um bom “computador comum de entrada”.

Medido no benchmark:

| Cenário | Dice Box ThreeJS | Dice Box |
|---|---|---|
| Carga da biblioteca + init (cache local) | ~0,2 s | ~0,5 s |
| Heap JS da página após init | +1,6 MB → ~4 MB | ~12,6 MB (sem contar o worker) |
| 1d20 até parar | 2,4–3,6 s | ~4,0 s |
| Vários dados (2d6+1d8+1d4) | ~3,0 s | ~3,0 s |
| 10 × 1d20 em sequência | 31 s (~3,1 s cada) | não terminou no tempo do teste |
| Heap após 10 rolagens | ~8 MB, sem crescimento claro | — |
| Resultado forçado correto | d20, d6, d10, d12 e 100 sim; **d4 não; d8 às vezes; d100 ≠ dezenas não** | não suportado |

**Não é medição válida de FPS**: o painel do navegador estava oculto durante o teste, e o Chromium limita a animação de abas em segundo plano (deu 30 fps na ThreeJS e ~1 fps na thread principal da Dice Box). FPS, CPU e GPU precisam ser medidos com a janela visível na fase 1, nesta máquina e num celular.

Conclusões que já valem:
- ~3 s por rolagem é **demais para o ritmo da narração**. A mesa precisa de lance mais curto (≈1,2–1,8 s), dados dos inimigos em lote e botão pular.
- Carregar sob demanda é obrigatório: ~0,7 MB de JS antes de minificar não pode pesar nas telas que não rolam.
- Ao fechar a mesa, parar o laço de render e liberar geometrias e texturas (as bibliotecas não fazem isso sozinhas).

Ainda não testado: abrir/fechar repetido, troca de cosmético, hardware mais fraco, celular, Firefox/Safari.

## 7. Fase 1 — protótipo isolado (feito)

Abrir com o servidor rodando: `/static/mesa-prototipo.html`. A página não tem link no jogo e não toca histórias, duelos nem servidor.

### Arquivos

| Arquivo | Papel |
|---|---|
| `static/vendor/three-0.170.0.module.min.js`, `static/vendor/cannon-es-0.20.0.js` (+ `LICENSE-*.txt`) | Bibliotecas MIT, auto-hospedadas, baixadas só quando a mesa 3D abre |
| `static/mesa/geometria.js` | Sólidos, valores das faces (opostas somam n+1; d10 de 0 a 9), leitura da face de cima, simetrias, d100 = dois d10. Sem dependências |
| `static/mesa/fisica.js` | Simula o lance inteiro antes de mostrar (cannon-es), grava a trajetória e calcula a correção visual |
| `static/mesa/render3d.js` | Desenha a trajetória gravada (three.js). Só renderiza durante a animação; `fechar()` libera GPU e contexto |
| `static/mesa/temas.js` | Aparência / animação / efeito, separados. Só visual |
| `static/mesa/mesa.js` | API pública `abrirMesa(el).lancar([{tipo, valor}])` e fallback 2D |
| `static/mesa/mesa.css` | Superfície da mesa em CSS e cartões 2D |
| `static/mesa-prototipo.html` | Página de teste com os sete dados, cosméticos, qualidade e bateria de desempenho |
| `tests/js/mesa.test.mjs`, `tests/test_mesa_js.py` | Testes em Node, chamados pelo pytest (e pelo CI) |

### Como a animação termina no número do servidor

1. A física simula o lance até os dados pararem, sem desenhar (cerca de 1 a 4 ms por lance nesta máquina).
2. Lê qual face (no d4, qual vértice) ficou para cima.
3. Calcula a rotação **S** que leva a face com o valor pedido até essa posição. S é uma simetria do poliedro, então a forma não muda e a física continua idêntica; só os números trocam de lugar em bloco. As convenções se mantêm: no d20, as faces opostas continuam somando 21.
4. Desenha a trajetória gravada com o modelo girado por S. Antes de animar, confere de novo; se não bater, recusa o lance em vez de mostrar um número errado.

Por isso não há correção no fim nem dado que vira sozinho: o acerto é garantido pela construção, e os testes o verificam.

### Testes (rodados)

`node --test tests/js/`: 13 testes, todos passando. A suíte completa do pytest também passa (287 testes).
- 1.000 rolagens forçadas de cada tipo (d4, d6, d8, d10, d12, d20) e 1.000 de d100: **zero divergências**, nenhum dado fora da mesa.
- Todas as combinações de face pedida × face que caiu (8 a 400 por tipo): S leva a face certa ao lugar e cada vértice a outro vértice, ou seja, é simetria de verdade.
- Combinações de vários dados (2d6, 4d6+1d8, os seis tipos juntos, 10d6).
- d100 de 1 a 100, ida e volta; 00 + 0 = 100; 07 = "00" + "7"; 70 = "70" + "0".
- Pedidos inválidos (0, 21, 2,5, d7, 101) são recusados, nunca convertidos.
- A mesma semente reproduz a mesma trajetória. Mudar o valor pedido muda só S, nunca o movimento.

### Desempenho medido (janela visível)

Mesma máquina da seção 6. Painel do navegador **visível** (`document.visibilityState = visible`); qualidade alta, salvo indicação.

| Cenário | Tempo | FPS médio | Pior quadro | Heap JS |
|---|---|---|---|---|
| Abrir a mesa (módulos em cache) | 29–76 ms | — | — | ~7 MB |
| 1d20 | 1,5–1,8 s | 58–60 | 66 ms no 1º lance após abrir; 17 ms depois | 6,6 MB |
| 1d6 | 1,6 s | 60 | 17 ms | 6,5 MB |
| 2d6 + 1d8 + 1d4 | 1,7 s | 60 | 17 ms | 7,5 MB |
| 1d100 (dois d10) | 2,1–2,4 s | 60 | 33 ms | 7,4 MB |
| História: 6 rolagens seguidas | 11,5 s (~1,9 s cada) | 60 | 18 ms | 7,0 MB |
| Duelo: 8 × (d20 + d8) | 16,8 s (~2,1 s cada) | 60 | 17 ms | 7,7 MB |
| Troca de cosmético (3 trocas) | 7,1 s | 60 | 50 ms → resolvido com pré-aquecimento | 6,6 MB, texturas antigas liberadas |
| Abrir/fechar 10× | — | — | — | 6,6 → 6,8 MB; GPU volta a 2 geometrias / 2 texturas |
| Qualidade baixa (sem sombra, pixel ratio 1) | 1,8–1,9 s | 60 | 17 ms | — |
| Fallback 2D | 0,67 s | — | — | — |

Problemas encontrados e corrigidos durante a medição:
- Trancos de 130–250 ms no primeiro quadro de cada lance. Causas: `setSize` do canvas a cada lance (realoca o buffer) e um material clonado por dado. Agora redimensiona só quando o tamanho muda, e os materiais são compartilhados. Resultado: quadros de 15–17 ms.
- Tranco no primeiro lance logo após abrir (shaders). Agora os shaders e as texturas são pré-aquecidos quando a janela fica ociosa ou, no máximo, antes da animação começar.
- Dados pequenos demais na mesa e lance lento: a mesa diminuiu, a câmera se enquadra sozinha, o lance ficou mais fraco e há teto de 2,2 s (o lance longo e raro é acelerado).

Ainda não testado: celular real, Firefox, Safari, GPU dedicada, máquina mais fraca que esta. O protótipo já escolhe qualidade baixa sozinho com ≤ 4 núcleos, ≤ 2 GB ou tela pequena.

### Limites conhecidos do protótipo

- No máximo 12 dados na mesa ao mesmo tempo. O resto aparece só no resumo (“+N fora da mesa”). O motor pode pedir mais: uma técnica crítica de círculo alto chega a 22d6.
- O d10 avulso mostra “10” na face 0, para não confundir quem não joga RPG de mesa; o par do d100 mostra “00”–“90” e “0”–“9”.
- Os números das faces aparecem em ângulos variados, como num dado real. No d6, o 6 de cabeça para baixo pode parecer um 9; no d8 em diante, 6 e 9 levam sublinhado.
- O 3D soma cerca de 1 MB de JS (three minificado 0,69 MB + cannon-es 0,35 MB não minificado), baixado só na primeira abertura. O servidor atual não comprime (`StaticFiles` sem gzip); vale ativar na fase 6.
- “Aparência/animação/efeito” premium aparecem livres **só no protótipo**. A trava por Diamantes é da fase 5.

## 8. Fase 2 — serviço de rolagem (feito)

Nenhuma regra mudou. Nenhum sorteio mudou de lugar. A tela ainda não mostra a mesa: isso é a Fase 3.

### O que o servidor passou a fazer

- **Registrador de dados** (`app/engine/rng.py`): `roller()` devolve um `random.Random` que anota cada `randint(1, n)` com a origem da semente (`|teste`, `|ataque`, `|inimigos|0`…). Só anota dentro de `registrar_dados()`. A sequência sorteada é idêntica à de antes (testado com 240 sorteios por semente), então nenhuma regra nem rolagem gravada muda.
- **Pedido da mesa** (`app/engine/dados.py`, `montar_pedido`): agrupa os dados na ordem em que o motor rolou: “Teste de Percepção”, “Ataque”, “Dano”, “Ataque inimigo”, “Dano inimigo”, “Poção”… Cada grupo diz quem rola (`jogador`, `inimigo`, `perigo`). Devolve `None` quando a ação não rolou nada, e aí a mesa não aparece.
- **Resumo mecânico**: dado natural, modificadores (atributo, proficiência, outros bônus), total, CD ou CA e resultado, copiados do `rolagem` do motor. A soma fecha por construção: natural + modificadores = total.
- A técnica de cura ou de vigor rola um d20 que não decide nada (comportamento antigo do motor, mantido para não mexer no sorteio). Esse d20 **não** é pedido ao jogador.
- `resolve_action` devolve `mesa` junto de `linhas`. Ele é gravado em `rolls` como parte da resolução; rolagens antigas não têm o campo e seguem funcionando.

### Entrega

| Onde | Como |
|---|---|
| Histórias (SSE) | Novo evento `dados` com `{mesa}`, enviado **antes** da prosa; `done` também traz `mesa` |
| Histórias (JSON) | `mesa` no corpo da resposta |
| Duelos | `ultimaRolagem: {id, assento, rodada, mesa}` em toda visão do duelo, para os dois jogadores. O `id` é o da semente, então a tela anima cada rolagem uma vez só |
| Poção (`/api/sagas/{id}/usar`) | `mesa` com os dados da cura |

### A brecha da seção 5, fechada

- A **semente** das histórias agora é o ponto da saga (`state_seed(saga_id, nº de mensagens)`), não o texto. Duas frases para o mesmo teste no mesmo ponto rolam o mesmo d20.
- **Trava** (`pending_rolls`, tabela nova criada com `CREATE TABLE IF NOT EXISTS`; nada existente é alterado): quando o motor rola dados, a ação fica presa àquele ponto da saga. Se o turno não for gravado (aba fechada, narrador fora do ar) e o jogador mandar **outra** frase, recebe `409 rolagem_pendente` com a ação original. A tela devolve essa ação ao campo. A **mesma** ação continua com os mesmos dados. Quando o turno é gravado, a trava some.
- Duelos já usavam semente sem texto (`duelo|rodada|assento`) e só devolvem o resultado depois de gravar; não precisaram de trava.
- A chave de armazenamento em `rolls` continua com o texto, então reenviar exatamente a mesma frase reaproveita a resolução gravada, como antes.

Resíduo conhecido: o jogador que vê o d20 do ataque e fecha a aba não pode trocar a ação, porque ela fica travada. Antes da trava ele conseguia trocar e pegar outro fluxo de dados; agora não consegue mais.

### Testes

`tests/test_mesa_servico.py`, 12 testes:
- O registrador não muda a sequência.
- Semente por estado.
- Teste: um d20, valores iguais aos do motor, resumo que fecha a soma.
- Ação sem rolagem: `mesa = None`.
- Ataque separado em ataque / dano / inimigo, com dano só se acertou.
- A técnica de cura não pede o d20.
- Poção: os dados batem com a cura.
- Mesma situação com outra frase: mesmos dados.
- SSE: `dados` chega antes de `token` e é igual ao `done`.
- Ação sem teste não manda `dados`.
- Reescrever a ação depois de ver o dado dá 409; a mesma ação continua com os mesmos dados; depois de gravar, a trava some.
- Duelo: `ultimaRolagem` igual para os dois assentos.

Suíte inteira: 299 testes passando.

Achado nos testes (não é bug do jogo): o árbitro **falso** (`RPG_LLM_FAKE`) procura palavras no prompt inteiro, e a ficha contém “ataque”. No modo de teste, então, quase toda ação vira rolagem. O árbitro real não é afetado.

Pontos de rolagem que ainda não passam pelo registrador: iniciativa dos duelos PvP (`pvp._start`) e lutas automáticas (arena, Professor, simulador em `engine/duel.py`), que não têm jogador clicando. Entram na Fase 4 se fizer sentido mostrá-los.

## 9. Fase 3 — mesa nas histórias (feito)

Decisão: o jogador **clica só no próprio d20**. Dano, ataques inimigos, perigo e poção rolam sozinhos.

### Como fica um turno

1. O jogador envia a ação. O servidor resolve, rola e manda o evento `dados` antes da prosa.
2. Se a ação não rolou nada, nada muda na tela: a mesa não aparece e o módulo 3D nem é baixado.
3. Se rolou, entra um cartão “Teste de Atletismo” (ou “Ataque”…) acima da narração, com a mesa e o botão **Lançar o d20**. O texto do narrador fica em “O narrador espera o seu lance.” e o botão Enviar continua bloqueado.
4. O clique lança o d20. A animação para no número do servidor. Logo depois aparece a conta, que vem do motor: `D20: 17 · Força: +3 · Proficiência: +2 · Total: 22 · CD: 15 · Resultado: Sucesso`.
5. Os grupos automáticos seguem sozinhos (o dano do jogador; depois os inimigos juntos, até 12 dados por lance).
6. A mesa 3D é fechada (GPU e contexto liberados) e fica só o cartão em texto. A prosa, que chegou durante a animação e ficou guardada, aparece em seguida.
7. **Pular animação** encerra o lance atual e os automáticos seguintes (~0,75 s no total).

### Arquivos

| Arquivo | Papel |
|---|---|
| `static/mesa/mesa-jogo.js` | Componente compartilhado (histórias agora, duelos na fase 4): etapas, clique, resumo, liberação da mesa |
| `static/app.js` | `lerEventos` trata os eventos numa fila: a prosa espera a mesa, mas a leitura da rede continua (o prazo de 70 s do fetch não depende do clique). `mostrarMesaDoTurno` importa o módulo sob demanda |
| `static/mesa/mesa.css` | Cartão da mesa no visual de pergaminho; botão no carmim do jogo |
| `static/index.html` | Só o CSS da mesa (pequeno); nada de JS 3D |

Detalhes:
- O resumo do motor explica um d20 do jogador (no ataque com vários golpes, o último). O grupo que ele explica não ganha linha repetida.
- Técnica de cura ou de vigor não mostra conta de d20 (o motor rola, mas não decide nada).
- Se o módulo não carregar ou o WebGL falhar, os números aparecem em texto e o turno segue. Sem WebGL ou com “reduzir movimento”, aparece a mesa 2D.
- Ao reabrir a saga, os turnos antigos não re-animam: ficam as linhas do motor que já existiam.

### Problema encontrado e corrigido

A classe `.mesa` da mesa de dados colidia com a `.mesa` que o jogo já usa no layout das páginas, e a cena ficou com fundo escuro. A mesa de dados agora usa `.mesa-dados`, e há um teste que impede a volta.

### Verificado no navegador (servidor local, narrador falso)

- Conta, personagem e saga criados pela API, e a ação enviada pelo formulário real.
- O cartão aparece e espera o clique, com a prosa segurada; depois vêm a animação 3D, o resumo e a narração.
- O canvas é removido ao terminar.
- “Pular” leva ~0,75 s.
- Enviar volta a funcionar ao final.
- Console sem erros.

Testes novos:
- `tests/js/mesa-jogo.test.mjs` (6 testes): o que pede clique, agrupamento, limite de 12, textos do resumo, qual grupo o resumo explica.
- `tests/test_mesa_tela.py` (5 testes): sem 3D no HTML, fila de eventos, mesa só com pedido, sem `innerHTML`, sem colisão de classe.

Ainda não verificado: um combate com inimigos ativos na tela (o narrador falso não ativa inimigos). As etapas de ataque, dano e inimigo estão cobertas por testes, não por navegação.

## 10. Fase 4 — mesa nos duelos (feito)

Mesmo componente das histórias (`mesa-jogo.js`). Nenhuma regra de combate mudou. Em PvP o motor não faz contra-ataque automático (`resolve.py`, `world["pvp"]`), então cada rolagem traz só os dados de quem jogou.

### Como fica

- **Meu turno**: envio a jogada → o servidor resolve e grava → a mesa entra no lance com **Lançar o d20** (o dano rola sozinho). Placar, vida e narração só são redesenhados **depois** do lance, para o resultado não aparecer antes.
- **Turno do oponente** (ao abrir o duelo ou na checagem automática a cada 20 s): a narração dele fica em “Os dados rolam antes da narração…”, e os dados rolam **sozinhos, sem botão**, com o título “Rolagem de Bia · Ataque”. Depois aparece a narração.
- **Uma vez só**: cada rolagem tem o id da semente (`duelo|rodada|assento`). O navegador guarda “já vi” por rolagem **e por assento** (`localStorage`, últimas 80, com try/catch). Reabrir ou atualizar o duelo não repete a animação. Sem armazenamento, no pior caso anima de novo; nunca muda resultado.
- O cartão da última rolagem continua no lance de quem rolou enquanto a tela está aberta. Ao reabrir, ficam as linhas do motor, como antes.

### Verificado no navegador (servidor local, dois jogadores no mesmo navegador)

- Ana ataca: a mesa espera o clique e a vida da Bia não muda antes do lance. Saiu 20 natural: `D20: 20 · Força: +0 · Proficiência: +2 · Total: 22 · CA: 11 · Resultado: Crítico · Dano: 8`, com 2d6 = 4 + 4 rolados sozinhos. Só depois a vida da Bia foi para 1/9.
- Bia abre o duelo: a rolagem da Ana rola sozinha, sem botão, com a narração segurada e o mesmo resultado. Atualizar o duelo não repete.
- Bia ataca com clique (19, acerto, 6 de dano). Ana abre e vê “Rolagem de Bia · Ataque” rolar sozinha, com o mesmo resultado.
- Problema encontrado e corrigido: a marca de “já vi” era do navegador inteiro, e o oponente no mesmo navegador não via a rolagem. Agora a marca é por assento.

O console mostrou 4 erros `ERR_CONNECTION_REFUSED` no fim, coerentes com o servidor local sendo desligado enquanto a checagem de 20 s do duelo rodava. Não reproduzi com o servidor no ar.

### Limites

- Quem **abre** o duelo depois da jogada do oponente já vê, no placar, a vida nova antes dos dados (a tela não tem o valor anterior). No fluxo ao vivo, pela checagem de 20 s, acontece o mesmo. Corrigir isso pede o servidor mandar a vida de antes da rolagem; fica para a fase 6, se valer.
- A iniciativa do início do duelo e as lutas automáticas (arena, Professor, simulador) continuam sem mesa: não há jogador lançando, e o log já mostra os números.

Testes novos em `tests/test_mesa_tela.py`:
- No meu turno há clique, e o redesenho vem depois do lance.
- A rolagem do oponente rola sozinha e uma vez por assento.
- Abrir e esperar passam pela mesa.
- Um único módulo `mesa-jogo.js` serve as duas telas.

Suíte: 307 testes passando.

## 11. Fase 5 — cosméticos (feito)

### Regra

A **mesa padrão é completa e grátis**: os sete dados, a animação, o resumo e os efeitos básicos (pulso e destaque no 20/1). Os premium só trocam a aparência, a animação ou o efeito ao parar. **Nenhum cosmético é lido pelo motor**: dados, CD, dano, resultado e duração máxima (2,2 s) são os mesmos para todos. Um teste garante que `app/engine`, `narrator.py`, `pvp.py` e `story.py` não citam preferência nem cosmético.

### Sem sistema de compra duplicado

| Peça | Onde já existia | O que mudou |
|---|---|---|
| Catálogo | `app/items.py`, categoria `cosmetico` (vazia) | 5 itens da mesa com `mecanica: {}`, preço em Diamantes e `cosmetico: {encaixe, visual}`. O validador recusa cosmético com efeito, sem preço ou com visual grátis, e recusa preço em Diamantes fora de cosmético |
| Pagamento | `wallet.gastar_diamantes`, único caminho de gasto de Diamantes (sem uso até agora) | Passou a chamar `Store.buy_cosmetic`: débito e posse na **mesma transação**. Já tinha: não cobra. Chave repetida: não cobra. Sem saldo: nada muda |
| Posse | — (não havia posse por conta) | Tabela nova `account_cosmetics (user_id, item_id, acquired_at, source)`, criada com `IF NOT EXISTS` |
| Em uso | Preferências da conta (`users.prefs_json`, já guardava a tinta) | Chave `mesa: {aparencia, animacao, efeito}`. O servidor só aceita visual grátis ou da coleção; escolha inválida volta ao padrão |

Rotas: `GET /api/mesa/cosmeticos` (coleção, saldo, em uso), `POST /api/mesa/cosmeticos/comprar` (`itemId` + `chave`; o cliente não manda preço) e `POST /api/mesa/cosmeticos/equipar`. `GET /api/eu` traz `preferencias.mesa`.

A loja da cidade (`shop.py`) é por personagem e em Runas; cosmético é da conta. Por isso a coleção fica no painel **Aparência**, usando o mesmo catálogo e o mesmo caminho de pagamento.

### Coleção inicial (preços são proposta, para você ajustar)

| Encaixe | Grátis | Premium |
|---|---|---|
| Aparência | Pedra Rúnica | Cristal Arcano (120), Chamas Eternas (120), Obsidiana Real (180) |
| Animação | Lance, Lance rápido | Lance Arcano (80): os dados surgem de um lampejo |
| Efeito ao parar | Pulso, Sem efeito | Aura Dourada (60) |

“Lance rápido” e “Sem efeito” são grátis porque servem à acessibilidade e ao ritmo, não ao visual. Energia Astral, Cosmos Infinito e Relíquia Ancestral ficaram como ideias para o futuro.

### Tela

Painel **Aparência** → “Mesa de dados”, mostrando o saldo de Diamantes. Cada opção tem **Prévia** (rola um d20 e um d6 só para mostrar o visual, com o aviso de que não é rolagem do jogo; funciona também antes de comprar), **Usar** e **Comprar · N Diamantes** (com confirmação, e bloqueado sem saldo). A coleção só carrega quando o painel é aberto. Histórias e duelos aplicam o visual em uso.

### Verificado

Testes em `tests/test_mesa_cosmeticos.py` (8): catálogo sem efeito mecânico; todo visual existe em `temas.js`; o motor não lê cosmético; mesa padrão grátis e completa; sem saldo não entrega; compra cobra uma vez e entrega junto (clique repetido e chave nova não cobram); Diamantes não compram item do jogo; só equipa o que é grátis ou da coleção; escolha inválida volta ao padrão. Suíte: 315 testes.

No navegador (servidor local, 200 Diamantes concedidos pelo `carteira_admin` no banco de teste):
- O painel lista grátis e premium com o saldo.
- A prévia da Obsidiana funcionou antes da compra.
- A compra baixou o saldo para 20 e o item entrou na coleção. Ao “Usar”, ficou “Em uso”, e o Cristal (120) ficou bloqueado por falta de saldo.
- No turno seguinte o d20 apareceu em obsidiana, e o resultado veio do motor como sempre.

Ajuste feito no teste: a caixa da prévia ficava no fim do painel, longe do botão; agora fica no topo da coleção.

## 12. Fase 6 — otimização e validação (feito)

### O que mudou

| Problema | Correção |
|---|---|
| O servidor não comprimia nada; o 3D pesava ~1 MB | `GZipMiddleware` (mínimo 1 KB). Medido: three 692 → **171 KB**, cannon-es 346 → **75 KB** na rede. O Starlette não comprime `text/event-stream`; um teste confirma que a narração continua em SSE sem compressão |
| Módulos importados pela mesa (sem `?v=`) podiam ficar em cache antigo depois de um deploy | Middleware ASGI puro (não mexe no streaming): `/static/vendor/*` com cache imutável (a versão está no nome do arquivo); o resto de `/static` com `no-cache`, revalidando por ETag e recebendo 304 quando nada mudou |
| No duelo, quem abria a tela via a vida nova no placar antes dos dados | `ultimaRolagem.vidaAntes` (vida dos dois antes do turno); enquanto os dados rolam, o placar mostra esse valor |
| Tranco de 250–300 ms no primeiro lance depois de abrir a mesa | Duas causas. (1) O pré-aquecimento ficava fora da câmera e era descartado: agora desenha de verdade, minúsculo, e lê 1 pixel para esperar a GPU. (2) A primeira apresentação de um canvas novo: o lance agora começa depois de dois quadros com a mesa vazia, então a espera cai antes do movimento, não no meio |
| Máquina fraca sem saída | Qualidade **adaptativa**: um lance em “alta” abaixo de 40 fps faz a próxima mesa abrir em “leve”; “leve” abaixo de 20 fps passa para 2D. E o jogador escolhe em Aparência → “Desempenho neste aparelho”: Automático / Alta / Leve / Sem 3D. A escolha fica no aparelho (`localStorage`), não na conta |

### Desempenho final (medido, janela visível)

Máquina: Windows 11, Intel Core i3-1315U (6 núcleos / 8 threads), 7,7 GB RAM, Intel UHD Graphics. Navegador: Chromium 156 (navegador embutido do app Claude), WebGL 2.

| Cenário | Alta (desktop) | Leve (celular emulado 375×812) |
|---|---|---|
| Abrir a mesa | 34–78 ms | 23 ms |
| 1d20 (primeiro lance logo após abrir) | 1,9 s · 60 fps · pior quadro 17 ms | 2,0 s · 60 fps · 17 ms |
| 1d6 | 1,7 s · 60 fps · 17 ms | 1,8 s · 60 fps · 17 ms |
| 2d6 + 1d8 + 1d4 | 2,0 s · 60 fps · 17 ms | 1,8 s · 60 fps · 17 ms |
| 1d100 (dois d10) | 1,9 s · 60 fps · 17 ms | 1,7 s · 60 fps · 17 ms |
| História: 6 rolagens | 11,4 s · 60 fps · 17 ms | 12,0 s · 60 fps · 17 ms |
| Duelo: 8 × (d20 + d8) | 17,0 s · 60 fps · 17 ms | 14,9 s · 60 fps · 17 ms |
| Troca de cosmético (3×) | 6,5 s · 60 fps · 17 ms | 5,5 s · 60 fps · 17 ms |
| Abrir/fechar 10× | heap 7,3 MB no fim; GPU com 7 geometrias / 7 texturas (só a mesa aberta) | heap 8,9 MB no fim |
| Heap JS durante o uso | 6–11 MB | 7–9 MB |

Na emulação de celular, o automático escolheu “leve” sozinho, e a página não ganhou rolagem horizontal. A escolha “Sem 3D” foi testada num turno real: a mesa abriu em 2D e o resumo veio do motor.

**O que não foi medido de verdade:**
- **Celular real:** a emulação usa o mesmo processador e a mesma GPU deste computador; só a tela, o toque e o user agent mudam.
- **Outros navegadores:** Firefox e Safari não foram testados; só o Chromium deste app.
- **GPU dedicada e máquina mais fraca que esta.**
- **CPU e GPU por processo:** o ambiente não dá acesso a esses números; medi FPS, tempo de quadro e heap JS.

A qualidade adaptativa existe justamente para cobrir o hardware que não pude testar.

### Testes desta fase

- `tests/test_mesa_entrega.py` (4): vendor imutável e comprimido; módulos da mesa com `no-cache` e 304 por ETag; página principal intacta; SSE da narração sem compressão.
- `tests/js/mesa-qualidade.test.mjs` (4): palpite por hardware e tela; rebaixamento por FPS; poucos quadros não julgam; a escolha do jogador manda.
- `test_duelo_mostra_a_rolagem_para_os_dois` agora confere também `vidaAntes`.

Suíte final: **319 testes Python** (o pytest chama os testes JS) e **23 testes JS**, todos passando.

## 13. Entrega final

1. **Bibliotecas estudadas:** seção 3. Dice Box (Babylon): bonita, mas sem resultado definido. Dice Box ThreeJS: tem resultado definido, mas falhou no d4, d8 e d100. dice-roller-3d: só d6, parada desde 2019.
2. **Escolha:** adaptador próprio sobre three.js 0.170 + cannon-es 0.20 (MIT, auto-hospedados). Simula o lance antes e gira o modelo por uma **simetria do poliedro**, então a face do servidor fica para cima sem mexer na física (seções 4 e 7).
3. **Mapeamento dos sete dados:** seção 2. O d100 não tem uso mecânico hoje; a mesa o suporta como dois d10, com 00 + 0 = 100.
4. **Arquitetura:**
   - Motor (sem mudança de regra) → registrador em `rng.py` → `engine/dados.py` (pedido + resumo).
   - Narrador e duelos entregam o pedido.
   - `static/mesa/` cuida do visual: geometria, física, render, temas, API, componente do jogo e coleção.
   - O visual não conhece regra, e o motor não conhece visual.
5. **Arquivos:**
   - Novos: `app/engine/dados.py`, `app/mesa_cosmeticos.py`, `static/mesa/*`, `static/vendor/*`, `static/mesa-prototipo.html`, testes `tests/test_mesa_*.py` e `tests/js/*`.
   - Alterados: `app/engine/rng.py`, `resolve.py` (só campos extras no dicionário `rolagem`), `narrator.py`, `pvp.py`, `factory.py`, `db.py` (duas tabelas novas), `items.py`, `wallet.py`, `static/app.js`, `duelos.js`, `index.html`, `docs/economia.md`.
6. **Histórias:** seção 9. Clique só no d20 do jogador; a prosa espera; a mesa fecha e fica o resumo.
7. **Duelos:** seção 10. No meu turno há clique; o oponente vê os dados rolarem sozinhos, uma vez por assento, com o placar antigo durante a animação.
8. **Animação controlada pelo servidor:**
   - O número sai do motor e fica gravado antes da animação.
   - A mesa só encena e confere antes de mostrar.
   - A semente da história é o ponto da saga e há trava de rolagem pendente, então reescrever a frase não rerrola (seção 8).
9. **Cosméticos:** seção 11. Mesa padrão grátis e completa; 5 premium por Diamantes, pelo caminho único da carteira; nenhum efeito mecânico (garantido por teste).
10. **Testes:** 319 Python + 23 JS. Entre eles: 7.000 rolagens forçadas sem divergência, todas as simetrias verificadas, idempotência, trava, SSE, duelos, compra, cache e qualidade.
11. **Desempenho:** seção 12 (e 6–7 para o histórico das medições).
12. **Problemas e limites:**
    - Achados e corrigidos: a brecha de rerrolagem (seção 5); a colisão da classe `.mesa`; a marca “já vi” por navegador; os trancos de primeiro quadro.
    - Limites que continuam:
      - até 12 dados por lance na mesa (os demais só no resumo);
      - iniciativa e lutas automáticas sem mesa;
      - turnos antigos não re-animam;
      - celular real, Firefox e Safari não testados;
      - Diamantes ainda só por concessão de administrador.
    - O console do navegador de teste acumulou erros `ERR_CONNECTION_REFUSED` nos momentos em que o servidor local foi desligado com o jogo aberto. Não os reproduzi com o servidor no ar.
13. **Rodar e testar localmente** — veja abaixo.
14. **Branch:** `feat/mesa-de-dados`, com um commit por fase (0 a 6). Nada foi para a `main` e não houve deploy.

### Como rodar e testar

```
.venv/Scripts/python.exe -m pytest -q          # tudo (inclui node --test tests/js)
node --test tests/js/                          # só a mesa (geometria, física, etapas, qualidade)
RPG_LLM_FAKE=1 DATABASE_PATH=data/preview.sqlite .venv/Scripts/python.exe -m app.main
```

- Jogo: `http://localhost:8000/`. Qualquer ação de teste rola dados com o narrador falso.
- Protótipo e bateria de desempenho: `http://localhost:8000/static/mesa-prototipo.html` (botão “Rodar bateria de desempenho”).
- Diamantes de teste: `python -m app.carteira_admin conceder --usuario NOME --diamantes 200 --motivo "teste"`, com o mesmo `DATABASE_PATH`.

## 14. Fases (histórico)

1. ~~**Protótipo isolado**~~ — feito (seção 7).
2. ~~**Serviço**~~ — feito (seção 8).
3. ~~**Histórias**~~ — feito (seção 9).
4. ~~**Duelos**~~ — feito (seção 10).
5. ~~**Cosméticos**~~ — feito (seção 11).
6. ~~**Otimização**~~ — feito (seção 12).

Decisões:
1. ~~Aprovar o adaptador próprio (three.js + cannon-es)~~ — aprovado; feito na Fase 1 (seção 7).
2. ~~Aprovar a troca da semente das histórias~~ — aprovado; feito na Fase 2 (seção 8).
3. ~~Clique obrigatório ou lance automático~~ — decidido: clique só no d20 do jogador; o resto rola sozinho.
