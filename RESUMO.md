# RESUMO: Árvore ARV5, vocabulário das cartas na língua do jogador (F6 da refatoração "sem cara de IA")

Branch local `caju/arvore-arv5` (worktree `rpg-arv34-conta3`), saída de `23576e97` (main, pós-#486).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-arvore-arv5.md`.
Decisão do Erick (ligação de 23/12): tradução aprovada, **valendo pro jogo todo**.

| Antes | Depois |
|---|---|
| "mod" | bônus |
| "CA" | defesa |
| "salvaguarda" | resistência |
| "(cresce no 5, 11 e 17)" | "fica mais forte nos níveis 5, 11 e 17" |
| "Custo grátis (truque)" | "não gasta PE" |
| "Portão atributo 12+" | "Portão Força 12+" (o atributo do herói por extenso) |

## Commits

| Commit | O quê |
|---|---|
| `0a7511ca` | Documento da fase |
| `9c57b222` | Técnicas (`techniques.py`, `tecnicas_m3.py`, `tecnicas_m4.py`) e carta da Árvore (custo do truque, Portão com `atributoNome`) |
| `6e758f5e` | Checkpoint (sessão retomada em 24/12) |
| `731016d5` | Resto do servidor: itens, marcos, condições, catálogo, efeitos, linhas do combate, ficha; testes com a frase nova |
| `8c567829` | Telas: ficha, cena, hub de técnicas, mesa, voz, duelo, bestiário, tela de jogo, criação; testes JS |
| `b46a81bd` | Régua: jargão em `_defeitos` + varredura do servidor e das telas |
| (último) | Documento da fase, mapa marcado, este RESUMO |

## O que mudou (exemplos)

- Técnica: "Ataque de 2d6 + mod de fogo (cresce no 5, 11 e 17)" → "Ataque de 2d6 + bônus, dano de fogo; fica mais
  forte nos níveis 5, 11 e 17". Efeito gerado: "dano de trovão: 3d6 + bônus (ataque contra a defesa)".
- Carta da Árvore: "Custo grátis (truque)" → "Custo não gasta PE"; "Portão atributo 12+" → "Portão Força 12+". O nome
  vem do campo novo `portao.atributoNome`, montado em `arvore_tela._no_publico`. Os campos antigos continuam.
- Item/marco: "+1 na CA e nas salvaguardas." → "+1 na defesa e nas resistências."; "+1 CA" → "+1 de defesa".
- Combate: "⚔️ Ataque: 14 + 5 = 19 vs CA 15" → "… vs defesa 15"; técnica "contra CA 12" → "contra a defesa 12";
  "Salvaguarda de Vigor" → "Resistência de Vigor"; "sem salvaguarda" → "sem resistência".
- Ficha: estatística "CA" → "Defesa", fórmula "Defesa 14 = …", atributo "→ mod +4" → "→ bônus +4", "mod +2" → "bônus +2",
  "Salvaguardas" → "Resistências"; rótulo da comparação de equipamento "Defesa".
- Mesa/voz: "contra CA 15" → "contra a defesa 15", "CA: 15" → "Defesa: 15" (`nomeDoAlvo` em `mesa-jogo.js`).
- Arena/pátio: "(nível 5, 40 PV, CA 14)" → "(nível 5, 40 PV, defesa 14)".

## O que NÃO mudou (de propósito)

- **Contrato**: `"alvo": "CA"`/`"CD"` do resumo da mesa, `"rolagem": "salvaguarda"`, tipo de efeito `salvaguarda`,
  kwargs, campos `mod`, `modAtributo`, `bonus_ca`, sementes de RNG (`"|inspiracao-salvaguarda"`). Campo que carrega
  texto mudou o texto, nunca o nome.
- **Só o narrador lê**: `app/story.py` (ficha e inimigos no contexto), `app/memory.py`, `app/narrator.py`,
  `app/narrador_unico.py`.
- Erro de validação de quem escreve conteúdo (`torre_catalogo.py`, `validar_historias.py`, `effects.py`,
  `techniques.py`), telas do admin, `changelog.html` (histórico, fica como foi publicado), comentários e docstrings.
- "CD": fora da decisão.

## Divergências e pontos para o Erick (para o corpo do PR)

1. **Escopo**: o brief falava em cartas da Árvore e técnicas. A decisão anotada no documento da fase diz "vale pro
   jogo todo", e o pedido do Caju foi varrer `app/` e `static/`. Então a frente cobriu o jogo todo. Por isso o diff é
   grande (36 arquivos do servidor, 10 do cliente).
2. **"resistência" com dois sentidos**: o jogo já usava "resistência a veneno" (dano pela metade). Agora existe também
   "resistência de Vigor" (o teste). A preposição separa os dois, mas há frase com os dois sentidos juntos, por
   exemplo o Morto-Andante: "Resistências contra a morte com Vantagem. Resistência a necrótico e veneno." Fica a
   decisão do Erick, se quiser outro nome para um dos dois.
3. **Portão**: o exemplo do brief era "pede Força 12". A carta usa o par "Portão | Força 12+", seguindo o rótulo que já
   existia. Quando o herói não alcança, a falta diz "pede Força 12" (ARV3).
4. Na `9c57b222`, "9d6 + mod de trovão e Caído" virou "9d6 + bônus, dano de trovão, e caem". O nome da condição
   (Caído) saiu dessa frase.
5. A régua da ARV3 achou "Ataque de 9d6 + bônus, dano ácido." (sem o "de"), vindo da `9c57b222`. Corrigido para "dano
   de ácido".
6. **Bug que a troca teria criado, pego pela régua**: `dados.py` reconhecia o rótulo da resistência por
   `startswith("Salvaguarda")`. Com o rótulo novo, a mesa mostraria "Teste de Resistência de…". Agora reconhece por
   "Resistência".
7. O histórico antigo de missão ainda tem "vs CA" nas linhas já gravadas. O `LINHA_ATAQUE` do `app.js` aceita os dois.
   O `rotuloDeOutro` da mesa aceita "Sua salvaguarda" e "Sua resistência".
8. A versão `?v=` dos estáticos não foi trocada à mão: ela sai do conteúdo (`app/estaticos.py`, `test_cota_estaticos`).

## Provas

- **Antes/depois (varredura AST das strings de `app/`, fora docstring)**: antes, 164 strings com o jargão em 41
  arquivos. Depois, 13, e todas estão na lista do "não mudou": narrador, validação e `"alvo": "CA"`. Cliente: os cerca
  de 25 literais com o jargão nas telas do jogador saíram. Ficaram só os valores de contrato, o admin e o changelog.
- **Régua** (`tests/test_arvore_textos_sem_id.py`, 8 testes, verdes):
  - `JARGAO` entra em `_defeitos`, então a API da Árvore (209 nós), o hub `/tecnicas` e a recusa do `aprender` não
    podem ter o jargão;
  - todo Portão da API traz `atributoNome` com o nome do atributo;
  - a régua morde as frases velhas que o Erick leu e deixa passar as novas ("Caído", "CAMADA", "CD 15");
  - novo `test_servidor_sem_jargao_de_mesa`: varre mais de 5000 strings do servidor;
  - novo `test_cliente_sem_jargao_de_mesa`: varre os literais de 10 telas JS e o `index.html`.
- **Testes antigos com a frase nova inteira** (nenhum afrouxado; os `"CA" not in linha` viraram
  `"CA" not in linha and "defesa" not in linha`): 21 arquivos Python e 5 JS.
- **Vizinhança**:
  - todo arquivo de teste Python que cita o jargão (68 arquivos), mais os da Árvore e das técnicas: 2757 testes,
    2741 passaram. As 16 falhas eram asserções com o texto velho em `test_mochila_ca` e `test_mesa_servico`; foram
    atualizadas, e os dois arquivos rodaram de novo verdes;
  - `test_narrador_v99::test_carregamento_responde_enquanto_um_turno_espera_a_ia` falhou uma vez só por tempo, com
    `-n 8` (limite de 1 s). Sozinho, passa;
  - vizinhança da Árvore e das técnicas (18 arquivos): 260 testes verdes;
  - JS (`node --test tests/js/*.test.mjs`, como o CI): 343/343.
- `ruff check .` sem erros. `python scripts/catraca.py`: "54 funções acima de 12; mypy no motor: 0 erros", igual à
  base.
- A suíte completa e as telas (Playwright) não rodaram local, pela regra da casa (só no CI). Os textos mais longos,
  como "+2 de defesa" e "Resistências", podem mexer no layout de 360×640: vale olhar as capturas do CI na ficha e no
  cartão do inimigo.
