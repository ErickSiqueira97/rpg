# Cartão 375 · Contrato dos dados de missão

**418 roteiros** · Prova 1 · Missão 42 · Rotina 231 · Saga 96 · Grupo 48

**Roteiros com violações · 2**  |  **Para revisão · 26**. Um roteiro pode aparecer em mais de uma família.

O verificador aplica `app.validar_historias.validar_roteiro` também às rotinas, à Prova e aos atos de grupo. Confere IDs, ranks, marcos, extras, referências de atores e pontos, além do progresso de `initial_world`. A faixa de vida é a editorial antes da escala de grupo. Um desvio não prova bloqueio em jogo.

As seções de revisão mostram o retorno de `app.desfecho` para decisões sem 3 a 4 opções ou marcos narrativos sem perícia de reserva. Outros caminhos podem resolver a ação. A Prova tem motor próprio. Marcos de escolha, viagem ou NPC bloqueados no início não exigem perícia inferida.

A família Caminho de avanço (cartão 395) joga cada roteiro só pelo motor, no pior caso: a rede do turno parado move cada passo narrativo, as pistas fecham a identidade, e com o chefe vencido o desfecho abre e cada chip fecha a missão (`app.caminho_de_avanco`). Sem a seção, a varredura zerou nesta classe.

Para atualizar, execute `python -m scripts.checar_catalogo_375 --gravar`. Use `--check` para comparar com o arquivo versionado e `--estrito` para falhar por violações.

## Balanceamento · Roteiros 2 · Ocorrências 2

| Origem | ID | Título | Evidência |
|---|---|---|---|
| Grupo | `grupo-contencao-3` | A Grande Contenção · Noite III: O Sino do Relento | Belmiro, o Pastor de Cinzas com vida 14 fora da faixa 17 a 42 do nível 4 |
| Grupo | `grupo-corvo-marinho` | O naufrágio do Corvo-Marinho | Caranguejo-Rei do Corvo-Marinho com vida 12 fora da faixa 16 a 32 do nível 1 |

## Revisão · Opções geradas · Roteiros 2 · Ocorrências 2

| Origem | ID | Título | Evidência |
|---|---|---|---|
| Grupo | `grupo-krampus` | Os Sinos da Noite Longa | destinoDoKrampus · opções disponíveis (1) · Tomar a decisão final e encerrar a missão |
| Grupo | `grupo-lentes-1` | As Seis Lentes do Rasgo · Noite I: A cidade que paga com lembranças | lembrancaPaga · opções disponíveis (1) · Tomar a decisão final e encerrar a missão |

## Revisão · Sem perícia de reserva · Roteiros 25 · Ocorrências 29

| Origem | ID | Título | Evidência |
|---|---|---|---|
| Grupo | `grupo-bastiao-2` | O Cerco do Bastião Cinzento · Noite II: A brecha | muroFechado · A brecha no muro fechada |
| Grupo | `grupo-bastiao-3` | O Cerco do Bastião Cinzento · Noite III: Até o amanhecer | amanhecerAlcancado · O forte de pé até o amanhecer |
| Grupo | `grupo-cacada-2` | A Caçada do Cervo de Vidro · Noite II: O mercador desbotado | redesCortadas · As redes dos caçadores cortadas numa frente |
| Grupo | `grupo-contencao-3` | A Grande Contenção · Noite III: O Sino do Relento | ponteSegura · Ponte segura até a lua alta |
| Grupo | `grupo-krampus` | Os Sinos da Noite Longa | couracaRompida · A couraça de elos do Krampus rompida |
| Grupo | `grupo-krampus` | Os Sinos da Noite Longa | levadaTestemunhada · A levada testemunhada na noite |
| Grupo | `grupo-leilao-2` | O Leilão da Casa Ponteiro · Noite II: A décima terceira badalada | portaoAberto · Um portão aberto para a fuga |
| Grupo | `grupo-serpe-2` | A Serpe Debaixo da Prata · Noite II: O passo das três fogueiras | gargantaSegura · Candeia atravessou a Garganta do Carvoeiro |
| Missão | `caverna-dos-cogumelos-cantores` | A Caverna dos Cogumelos Cantores | aldeoesEncantados · Os aldeões encantados despertados |
| Missão | `caverna-dos-cogumelos-cantores` | A Caverna dos Cogumelos Cantores | bocaDaGruta · A origem do canto localizada |
| Missão | `caverna-dos-cogumelos-cantores` | A Caverna dos Cogumelos Cantores | esporosDaEntrada · Os esporos-zumbi da entrada vencidos |
| Missão | `longa-geada-de-vau-das-candeias` | A Longa Geada de Vau das Candeias | matilhaRepelida · A matilha da bruma repelida |
| Missão | `minas-do-rei-sem-sombra` | As Minas do Rei Sem Sombra | bocaDaMina · A causa das sombras perdidas localizada |
| Missão | `minas-do-rei-sem-sombra` | As Minas do Rei Sem Sombra | mineirosSemSombra · Os mineiros sem sombra enfrentados ou demovidos |
| Saga | `areal-ato-1` | O Herdeiro da Areia Lenta · Ato 1: O feudo envenenado | palacioConhecido · O Palácio de Vidraça conhecido |
| Saga | `areal-ato-2` | O Herdeiro da Areia Lenta · Ato 2: A noite das areias | fugaComecada · A fuga pelas muralhas começou |
| Saga | `cicatriz-ato-4` | A Cicatriz do Multiverso · Ato IV: Os outros mundos | mundosVisitados · Outros mundos conhecidos |
| Saga | `colmeia-ato-2` | A Colmeia de Bronze · Ato 2: O Fundo das Engrenagens | descidaFeita · Descida ao Fundo das Engrenagens feita |
| Saga | `descida-ato-6` | A Descida das Sete Cobranças · Ato 6: A Boca do Fundo | fomeDaBoca · A fome da Boca do Fundo compreendida |
| Saga | `fendas-ato-1` | As Fendas do Chamado · Ato 1: O caçador sem rank | postoConhecido · O Posto do Relento conhecido |
| Saga | `fendas-ato-2` | As Fendas do Chamado · Ato 2: A rua que late | ruaContida · A Rua das Soleiras contida |
| Saga | `fendas-ato-3` | As Fendas do Chamado · Ato 3: A prova de rank | provaComecada · A prova de rank começada |
| Saga | `ferrugem-ato-1` | A Coroa de Ferrugem · Ato 1: A Companhia do Fio Rubro | acampamentoConhecido · Acampamento da Companhia conhecido |
| Saga | `ferrugem-ato-2` | A Coroa de Ferrugem · Ato 2: O cerco de Pedralva | cercoArmado · Cerco de Pedralva armado |
| Saga | `ferrugem-ato-5` | A Coroa de Ferrugem · Ato 5: O banquete das casas | banqueteAberto · O banquete das casas começou |
| Saga | `herdeiros-ato-1` | Os Herdeiros do Inverno Parado · Ato 1: A brasa roubada | casaConhecida · A Casa dos Herdeiros conhecida |
| Saga | `queda-ato-6` | O Dia em que Véspera Caiu · Ato 6: O peso que cai | pesoCompreendido · O que o peso do Poço é de verdade compreendido |
| Saga | `retrato-ato-2` | A Cidade Sem Retrato · Ato 2: O elevador de tinta | subidaIniciada · Subida pelo elevador de tinta iniciada |
| Saga | `urdume-ato-5` | O Cerco de Urdume · Ato 5: A noite da Laçada | lacadaVista · A Laçada Maior começou |
