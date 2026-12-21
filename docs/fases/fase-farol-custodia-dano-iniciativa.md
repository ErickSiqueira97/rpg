# Farol PR4: custódia da caixa, dano no alvo certo, iniciativa explicada e texto colado

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/farol-custodia-dano-iniciativa`, a partir de
`ssh/main` em `2a14344`. Evidência: `~/workspace/proactivity/playtest-farol-caju-21-12/achados.md`, achados 6, 7, 8 e 9
(playtest de 21/12, ~02:47, herói "Playtest Farol", 12 turnos). Os achados 1 a 5 ficaram com o #346, o #351 e o #353.

Mandato do Erick (21/12 02:53): correção de sistema, não remendo do Farol. Cada item prova com teste num segundo
conteúdo que usa o mesmo sistema.

## Diagnóstico item a item

Sem log do playtest (o relatório é a única fonte), cada item foi reproduzido no motor do `main` atual.

### Item 1 (achado 8): a caixa muda de mãos sem explicação — ABERTO

- O motor já sabe guardar quem está com um objeto de história: `app/engine/objetos.py` (local, portador, histórico,
  pegar, largar, entregar) e o bloco do narrador mostra "Objetos da missão: ..." (`app/story.py`, `_describe_object`).
- O Farol **não declara objeto nenhum**: `STARTER` em `app/missions.py` não tem `objetos`. A caixa de Maíra não
  existe no estado; o narrador lê "Objetos da missão: nenhum" e põe a caixa onde quiser (com Maíra no cais, depois
  nas mãos de Elói na galeria).
- A conferência da memória (`app/memory.py::validar`) só confere o protagonista ("você carrega X"). Narração que
  põe o objeto nas mãos de outra pessoa passa sem aviso.

Correção: a caixa vira objeto do Farol (começa com Maíra, no cais) e a conferência passa a barrar a narração que
põe um objeto rastreado nas mãos de quem não está com ele. Segundo conteúdo: o caderno de Horácia (`cicatriz-ato-1`).

### Item 2 (achado 6): dano não aplicado — ABERTO (reproduzido)

Reprodução no motor (Farol, Guardião revelado como Elói Varela, fora da luta, `world.npcs` com "Elói Varela", como o
Diário do playtest mostrava):

1. "Ataco Elói" → o motor pergunta "Isso é um ataque contra Elói Varela? Elói Varela não está lutando com você." O
   Guardião é tratado como um NPC qualquer.
2. O botão "Sim, atacar Elói Varela" → `intencao.inimigo_do_npc` cria um inimigo **novo**, "Elói Varela", com 11 PV
   e CA 13. O golpe fere essa cópia. O Guardião de verdade ("Elói Varela, faroleiro e Guardião") entra na luta com
   **8/8 PV**.

Causa: `intencao._npc_citado` só reconhece o inimigo pelo nome idêntico ao da ficha. Depois da revelação a ficha vira
"Elói Varela, faroleiro e Guardião"; a entrada do NPC é "Elói Varela" (ou "Guardião do Farol de Véspera"), e o motor
acha que é outra pessoa. O mesmo vale antes da revelação para o codinome curto ("Guardião"). `acao_vida._combat_target`
tem a mesma cegueira no `targets_npc`. O #351 (identidade única) não cobre esse caminho: a reprodução repete o defeito
no head dele (`9e63d21`).

Correção: o NPC que é o próprio inimigo (pelo ator ligado a ele: codinome; depois da revelação, nome real e termos)
não vira inimigo novo; o ataque vai para a ficha do inimigo de verdade. Segundo conteúdo: `livro-do-sal`
(Contrabandista de Sal, ator com inimigo ligado).

### Item 3 (achado 7): iniciativa contraditória — ABERTO

`app/engine/chefe.py::_puxa_a_luta`: quando a conversa com o chefe falha, ele ataca antes (regra do #227), mas o motor
rola a iniciativa e grava na mesa os dados (herói 16 × Elói 14) com o veredito "Elói começa: a conversa falhou." O
jogador vê o próprio 16 vencer e lê que o outro começa. A ordem rolada vale da rodada seguinte, mas nada diz isso.

Correção: o veredito diz as duas coisas: quem ataca agora e por quê, e quem começa da próxima rodada pela ordem rolada,
com os totais. A regra do #227 (o chefe ataca antes) não muda.

### Item 4 (achado 9): erros de texto — PARCIAL

- "caixa deMaíra": ABERTO. `separar_nomes_colados` só conhece os nomes de `world.npcs`, dos inimigos e do lugar. Maíra
  não está em nenhum deles no começo do Farol, então nada separa. Correção: os nomes dos objetos e de quem os carrega
  entram em `nomes_da_cena` (com o item 1, Maíra entra como portadora da caixa).
- "Playtest Farolaproxima-se": JÁ-RESOLVIDO no texto da cena. `turno_etapas.texto_da_cena` passa o nome do herói para
  `separar_nomes_colados` desde o `f2cf3ca` (15/12); o teste novo prova isso com o texto do playtest. O caminho sem
  proteção é a linha do resumo (`beat_da_cena`), que vai para o resumo e para a memória sem separar nada. Correção: o
  nome do herói é separado também ali.
- "pilares de madeira encharcadas": SEM FONTE NO CONTEÚDO. Nenhum texto do Farol, do motor nem dos dados tem essa
  frase (busca em `app/`, `data/`, `scripts/`, `static/`); é concordância da prosa da IA. Não há o que corrigir no
  conteúdo, e um corretor de concordância genérico está fora do escopo cirúrgico.

## Sobreposição com PRs abertos

- `app/missions.py`: o #353 muda o ator do Farol (linhas 146-157). Aqui o objeto entra junto do `ambiente` (linha 111),
  outro trecho. Não depende do #353.
- `app/engine/chefe.py`: o #351 e o #353 mudam o cabeçalho, `citado` e `tentativa`. Aqui só `_puxa_a_luta`, outro
  trecho. Não depende de nenhum dos dois.
- `app/story.py`: o #350 (linhas 1467+) e o #351 (linhas 401-855). Aqui só `nomes_da_cena` (linha 1183).
- `app/memory.py`: o #351 muda outras funções. Aqui só o bloco de objetos de `validar`.
- `app/narrator.py` não é tocado (o #351 mexe na linha do resumo).

## Passos

1. [x] Diagnóstico e documento da fase.
2. [ ] PR aberto com o documento.
3. [ ] Testes de regressão (falhando no `main`).
4. [ ] Item 2 (dano no alvo certo).
5. [ ] Item 3 (iniciativa explicada).
6. [ ] Item 1 (custódia da caixa).
7. [ ] Item 4 (texto colado).
8. [ ] Vizinhança, ruff e catraca.
9. [ ] Checkpoint final, push e fila.

## Placares

| Verificação | Resultado |
|---|---|
| Regressão antes da correção | (a preencher) |
| Testes novos no código final | (a preencher) |
| Vizinhança | (a preencher) |
| `ruff check app` | (a preencher) |
| `scripts/catraca.py` | (a preencher) |
