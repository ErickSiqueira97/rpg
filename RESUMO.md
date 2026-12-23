# RESUMO — A Longa Geada não conclui (relato do Bambu, 23/12), cartão 112

Branch `caju/geada-conclusao`, saída da main `556ede3e`. Commits pequenos, sem push e sem PR (a mesa publica).

## Causas (com arquivo e linha na main `556ede3e`)

### 1. A decisão final "falhou na narração" 4 vezes, sem concluir nem pagar

Duas causas em série, as duas provadas pelo ponta a ponta.

**1a. A conclusão derrubava o turno com `KeyError: 'proximo'`. É a causa direta das 4 falhas.**
`app/ganchos.py:145` (`registrar_eco`) lia `eco["proximo"]`. O importador (`scripts/gerador/superficies.py`, `_gancho`)
omite a chave quando a entrada não aponta uma sequência, e a Longa Geada é assim (`gancho_registro.ecos` sem
`proximo`). Quando a decisão do jogador casava o eco da missão (`devolvo o lume`, `devolvo a brasa`, `faço um
pacto`, isto é, as 3 saídas que a tela oferece), o pagamento da conclusão chamava `registrar_eco` e o turno caía com
erro 500 depois da narração. O jogador via a narração falhar, tentava de novo e caía no mesmo erro, porque a
decisão é sempre uma das saídas do eco. O mesmo acesso estava em `app/ganchos.py:218` (`publico`) e `:283-284`.
Prova: só com `app/ganchos.py` revertido para a main, o ponta a ponta quebra no turno da decisão com
`app/ganchos.py:145: KeyError` (o teste de unidade também quebra).
O mesmo crash pegava as outras 3 missões geradas com eco sem `proximo`: `caverna-dos-cogumelos-cantores`,
`labirinto-dos-espelhos-quebrados` e `minas-do-rei-sem-sombra`. O conserto é no código comum e vale para elas
também. Os dados delas não foram mexidos.

**1b. O marco da travessia nunca era cumprido pela escolha.**
O molde diz `travessiaEscolhida: credito escolha_resolvida` (`scripts/gerador/entradas/longa-geada-de-vau-das-candeias.yaml:94`)
e o importador promete "o motor marca quando a escolha consequente é feita" (`scripts/gerador/entrada.py:32`).
Nenhum código do motor fazia isso: `app/escolhas.py` (`registrar`, linha 91) gravava a escolha, mas não o marco.
Na sonda pela API: com a escolha feita, o marco seguia pendente e o mapa não oferecia o próximo passo. A decisão
final era recusada como "antes da hora", e o fim liberado não abria, porque só abre quando um marco fica
impossível (`app/desfecho.py`, `marcos_impossiveis`). Dependendo do narrador, o marco também fechava por fora: chegar
ao campo de neve com um teste vencido creditava "O campo de neve atravessado" e a escolha nunca era oferecida.

**`app/story.py`**: a causa não mora lá, e o arquivo não foi editado. O caminho do desfecho
(`validate_narrator_patch`) aceitou a decisão assim que os marcos estavam certos e o crash parou.

### 2. A abertura levava ao chefe antes da hora e ferido

`app/escolhas.py:42` (`aberta`) e `:91` (`registrar`) abrem a escolha consequente já na abertura (o desenho da
Fase 2, item 18: "até o 3º turno"). Na Longa Geada, a escolha é a travessia do campo de neve, o passo 2. O prompt
da abertura trazia "ESCOLHA EM ABERTO: … lago gelado … encosta longa", e o RESULTADO_TRAVADO da abertura trazia
"⚖️ Escolha: …" (conferido na sonda). Escolher a encosta ali aplicava `efeito.chefe: 0.15`
(`data/missoes/longa-geada-de-vau-das-candeias.json:155`, YAML `:119`). No motor, `chefe` positivo é a fração de
vida que o chefe PERDE (`app/escolhas.py:82-83`): saía a linha "Rimo-Pardo vai chegar à luta com 1 PV a menos", com
o nome do chefe e ele machucado logo no primeiro turno. O narrador recebia essa linha e narrava o chefe. Os dados
também estavam errados: o próprio texto da encosta diz "lá em cima a nevasca teve horas a mais para crescer", e o
comentário do teste do Grimdale diz "chefe mais forte". O sinal fazia o contrário.

### 3. Spoiler total nos objetivos e no Diário

A régua anti-spoiler do repo é a do Krampus (`tests/test_krampus_sem_spoiler.py`, `app/mapas.py`,
`pendente_visivel`): o nó do mapa que guarda uma descoberta tem um `pendente` neutro e um `pendenteRevelado`, e
`revelaQuando` diz qual marco anterior (a cena de descoberta) revela o texto. A Longa Geada não usava essa régua:
- `data/mapas/missao-longa-geada-de-vau-das-candeias.json` (YAML `:132`, `:140`, `:147`): "Ler as marcas na neve que
  levam **ao altar**", "Enfrentar ou acalmar o que segura o inverno **no altar**", "Decidir o que fazer com o **Lume de
  Degelo** e com o inverno";
- `app/pontos.py:382-383` (Diário) mostrava o `onde` ("Clareira do Altar de Gelo", "Pedras do Altar de Gelo") e o
  `como` ("diga o que o protagonista faz com o Lume de Degelo e com **Rimo-Pardo**") de todos os marcos, desde o
  primeiro turno. O painel de objetivos recebia o mesmo `como` em `marcosConclusao` (`app/engine/npcs.py`, `mundo_publico`);
- o objetivo da missão (cartão, painel e "missões") dizia "achar o que segura a geada **no Altar de Gelo**";
- a escolha da abertura (defeito 2) nomeava o chefe.

## O que mudou

- `app/ganchos.py`: `eco.get("proximo")` nos 3 lugares (1a).
- `app/dados_missoes.py`: a escolha de missão gerada leva `marco` quando o molde diz `escolha_resolvida`.
- `app/escolhas.py`:
  - `_marco_da_vez`: a escolha presa a marco só abre quando esse marco é o passo da vez (os anteriores valendo);
  - `_cumprir_marco`: fazer a escolha cumpre o marco (com `registrar_ordem`, e o Diário registra "escolha feita");
  - `chefe` negativo: o chefe chega mais forte e inteiro (vida e vida máxima sobem), e a linha não diz o nome
    ("O que espera no fim da trilha teve tempo de se fortalecer…").
- `app/engine/npcs.py`: `marco_bloqueado` também bloqueia o marco da escolha, que só a escolha cumpre (mesmo padrão
  do marco da travessia de navio). O marco público foi para `_marco_publico`, que não leva o `como` de marco guardado
  (e a catraca segue em 54).
- `app/mapas.py`: `objetivo_guardado` diz se o nó tem `pendenteRevelado` e se ele ainda não saiu.
- `app/pontos.py` (Diário) e `app/desfecho.py` (`dica_do_marco`): o texto vem com o progresso (o revelado sai na
  hora certa), e marco guardado não mostra lugar nem `como`.
- Importador (`scripts/gerador/entrada.py`, `superficies.py`): os campos opcionais `pendente_revelado` e
  `revela_quando` viram `pendenteRevelado` e `revelaQuando`, e `revela_quando` precisa ser um marco anterior. O teto
  de `chefe` passou a ser ±0,25.
- Dados da Longa Geada (YAML e os 2 JSON gerados pelas funções do próprio importador, `missao_json` e `mapa_json`;
  conferi que `missao_json` reproduz o arquivo byte a byte):
  - objetivo: "… descobrir o que segura a geada lá em cima …";
  - marcas: "Ler as marcas na neve depois da garganta";
  - chefe: neutro "Seguir a trilha até onde ela termina, no alto da serra"; revelado por `marcasNoChao`, "Enfrentar ou
    acalmar o cervo da geada no Altar de Gelo";
  - decisão: neutro "O alto da serra, na noite mais longa"; revelado por `cervoSuperado`, "Decidir o que fazer com o
    Lume de Degelo e com o inverno";
  - encosta: `chefe: -0.15`.
- `tests/test_grimdale_natal.py:76`: a asserção conferia `encosta.chefe > 0`, o sinal que FERE o chefe, contra o
  próprio comentário ("chefe mais forte"). Agora confere `< 0`. É divergência a nomear no PR: o teste foi corrigido
  para a intenção escrita nele, não enfraquecido.

## Provas

`tests/test_geada_conclusao.py`: **8 passed**. Na main `556ede3e`: **8 failed**.
- `test_a_longa_geada_joga_ate_as_recompensas`: ponta a ponta pela API com narrador roteirizado (d20 = 15, os outros
  dados no máximo, determinístico). Abertura na Casa das candeias, sem escolha aberta e sem spoiler nas linhas.
  Chefe intacto (vida = vida máxima, fora de combate) em cada passo até a clareira. Escolha só no campo de neve, e
  ela cumpre a travessia (o narrador que marca sem teste é recusado). Decisão "Devolvo o Lume de Degelo ao altar."
  conclui na 1ª tentativa, `xpPago`, Runas e a Lanterna de Brasa Fria nos ganhos.
- `test_decisao_que_casa_o_eco_sem_proximo_nao_derruba_a_conclusao`: o crash 1a. Revertendo só `ganchos.py`,
  ele e o ponta a ponta quebram com `KeyError: 'proximo'`.
- `test_a_escolha_cumpre_o_marco_da_travessia`, `test_so_a_escolha_cumpre_o_marco_da_travessia`: 1b.
- `test_a_escolha_nao_abre_na_abertura_e_sim_no_passo_dela`, `test_a_encosta_deixa_o_chefe_mais_forte_e_inteiro_sem_dizer_o_nome`: 2.
- `test_objetivos_e_diario_antes_da_descoberta_nao_citam_o_chefe_nem_o_destino`: objetivo da missão, painel
  (`marcosConclusao` objetivo/como), Diário (texto/onde/como), cartão (prévia dos objetivos) e títulos do mapa, no
  começo e com a trilha andada até a garganta, sem "Rimo-Pardo", "cervo", "altar" nem "lume".
- `test_a_cena_das_marcas_revela_o_cervo_e_o_encontro_revela_a_decisao`: o revelado sai na cena certa.

Vizinhança e catraca:
- `ruff check .`: All checks passed.
- `python scripts/catraca.py`: 54 funções acima de 12, mypy no motor 0 erros, exit 0.
- Vizinhança (36 arquivos: desfecho, conclusões, fim liberado, Farol, Grimdale/Krampus/eventos, escolhas, ganchos,
  importador e missões geradas, mapas, névoa, pontos, rotinas, NPC apresentado, Diário): **2284 passed** (`-n 6`, 4min29s).
- `tests/test_carga.py::test_cem_jogadores_simultaneos` (teto p95 < 30 s) falhou nesta máquina, que está carregada
  com outras sessões. Medi o p95 duas vezes em cada lado: base `556ede3e` 28,2 s e **34,2 s** (a base também estoura);
  com a mudança, 30,5 s e 30,6 s. É ruído de carga, não regressão. O CI decide.

## Fora de escopo, observado

- **Trava de nomes do narrador (conta 3):** não mexi em `app/story.py`. O bloco do narrador
  ("Em jogo", "Virada", ROTEIRO com os 6 passos) segue com o chefe e o Lume, como deve: é segredo do narrador.
- **Banner da missão:** o cartão mostra o Rimo-Pardo (arte do chefe aprovada pelo Erick em 21/12). Isso entrega o
  chefe antes de jogar. É decisão criativa, não mexi.
- **Rótulo dos marcos e lista de inimigos no JSON público:** `marcosConclusao[].rotulo` ("Rimo-Pardo superado ou
  acalmado") e `inimigos[]` (o Rimo-Pardo, fora de combate) seguem no payload. A tela só mostra o rótulo do marco
  cumprido e só lista inimigo ativo, mas alguém lendo o JSON vê. Fechar isso mexe em todas as missões.
- **A mesma abertura precoce em outras missões:** `caverna-dos-cogumelos-cantores`, `labirinto-dos-espelhos-quebrados`
  e `minas-do-rei-sem-sombra` têm `molde.escolha.marco`, mas o marco credita por outro caminho. A trava "escolha só no
  passo da vez" vale só para `escolha_resolvida` (só a Longa Geada usa). Se essas também devem esperar o passo,
  é outra frente.
- **Chefe atacado de longe:** na sonda, "Ataco o Rimo-Pardo" na Ponte de gelo (antes do altar) abriu combate. É o
  atalho ao chefe que o motor já permite de propósito (`app/engine/chefe.py`, `atalhoChefe*`). Não mexi.
- **`docs/mapa-do-que-falta.md`:** o item precisa do número do PR, que a mesa ainda vai abrir. Fica para a mesa
  marcar no PR.
- **Pacote do importador:** não está nesta máquina. Os JSON foram regenerados pelas funções do importador sem
  passar pelos assets. Na próxima regeração com `--pacote`, nada muda além do que está aqui.
