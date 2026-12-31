# Torre Infinita — o andar vira DUNGEON (a Torre copia as missões)

Documento vivo da frente (fonte da verdade do andamento). Branch `conta2/torre-dungeon`, a partir da main
`458c0c8e` (o brief citava `af51209f`; a main andou um commit, #671, sem tocar na Torre). Conta 2.
Brief: Caju, 28/12, "prioridade nº 1 da casa".

## O defeito (veredito do Erick, 28/12, nota zero)

A Torre de hoje é uma escada de botões: Atacar, Avançar, Descansar. Sem Mochila, sem exploração, sem decisão, sem
mesa. A visão dele: **cada andar é uma dungeon no molde das missões; a Torre copia as missões.**

## 1. Mapa: como a missão funciona e onde a Torre desvia

| Peça | Missão solo (hoje) | Torre (hoje) |
|---|---|---|
| Registro | linha `sagas` com `world_json` (`POST /api/sagas`, `rotas_sagas._mundo_da_saga`) | `torre_subidas.combate_json` (`torre_motor.abrir_andar`) |
| Mundo | `story.initial_world(roteiro)`: lugar, cenas, marcos, atores com segredo, pontos, mapa, chefe final, escolha, desfecho | `fresh_world` só com o guardião; sem `roteiroId`, sem marcos |
| Turno | `narrator.play` → motor (`resolve_action`) rola, a IA narra, `story.validate_narrator_patch` confere | `torre_motor.agir` → o mesmo `resolve_action`, **sem narrador** (relato cru) |
| Tela | `#jogo` (`app.js abrirSaga`): narração, campo livre, Mochila, Árvore, Diário, mapa, HUD com Ação/Bônus/Reação e PE | `<section id="torre">` (`torre.js`): log cru, atalho "Ataco o guardião", intervalo com 3 botões |
| Recursos | PV/PE cheios na entrada; mochila real (`apply_satchel`), volta pela diferença no fim | PV/PE/consumíveis do **participante**, atravessam os andares (`ATRAVESSA`); a mochila real só perde o gasto no encerramento |
| Fim | marcos cumpridos → `objetivoStatus: concluida` → XP, Runas, item, Guilda (`etapas.pagar_conclusao`) | guardião a 0 → `intervalo` (seguir/descansar/recuar); marcos de andar em Runas; queda = 1 PV e metade dos marcos |
| Grupo | mesa (`/api/grupos`, `grupo_narracao`): lobby, convite, link, assentos, narração da mesa | motor pronto (`torre_grupo*.py`, PRs 07–09), **sem rota e sem tela**: por isso o Erick não achou |

A Torre já usa o motor de combate da missão; o que ela jogou fora foi **o resto da missão** (lugar, exploração,
marcos, narração, a tela inteira). A divergência do PR-A ("a Torre tem a sua `<section>`, não o `#jogo`") foi a
decisão que o veredito derruba.

## 2. O desenho: o andar é uma missão com a tensão da Torre por cima

**O andar roda como uma saga solo comum**, criada pela Torre, com o roteiro do andar e um carimbo `world.torre =
{subidaId, andar}`. Tudo que a missão tem vem de graça: narração, exploração e mapa, Mochila, Árvore, Diário,
atores com segredo, escolha consequente, combate com Ação/Bônus/Reação e PE. O chefe é o **inimigo final do
roteiro**: o clímax do andar, não o andar inteiro.

- **Conteúdo do andar = arquivo de dados** no formato do importador (`data/torre/andar-NN.json`, mesmo molde de
  `data/missoes/<id>.json`, lido pelo mesmo `missoes_geradas.roteiro`). Zero Python novo por andar.
  `missions.mission_by_id` acha o andar (como acha rotinas e atos); **não entra no quadro de missões**.
- **Entrada no andar** (`torre_dungeon.abrir`): a saga nasce com o mundo do roteiro e, por cima, os recursos da
  subida: PV/PE do participante, inventário = os consumíveis que restam no registro, o equipamento e o estado que
  atravessa (`torre_motor.estado_que_atravessa`), descanso curto já gasto. A subida grava
  `combate = {modo: "dungeon", sagaId, andar, estado: em_curso}`.
- **Fim do andar** (gancho no `narrator._depois_de_gravar`, quando `mission_terminal` e `world.torre`):
  concluída → vitória do andar pelo mesmo `_gravar` do motor (andar avança, marco alcançado, recursos espelhados,
  `intervalo`); derrota → queda (`torre_saida.cair`, 1 PV, metade dos marcos). Mesma trilha, mesmo ranking.
- **Isolamento (R13) mantido**: andar não paga XP/Runas/item de missão (`pagar_conclusao`, `pagar_guardiao`),
  não mexe no rank da Guilda (derrota/abandono/feitos) e não sincroniza a mochila real: a Torre faz isso no
  encerramento da subida, como hoje.
- **O que a missão permitia e a Torre não**: descanso curto/longo e a Restauração do Poço são recusados no
  motor quando `world.torre`; abandonar a saga do andar é recusado ("recuar é entre andares", como a fuga hoje).

### O que NÃO muda

- PV/PE/consumíveis **não resetam** entre andares: o andar entra com o que a subida tem e devolve o que sobrou.
- Intervalo entre andares (seguir / descanso enxuto 1× / recuar), marcos de 5 em 5, queda e recuo (PR 06).
- Painel público (Rankings, #656) e recorde: são do `andar_maximo` da subida, que avança igual.
- Dificuldade crescente: andar sem dungeon ainda segue o catálogo `piloto-1` (luta seca); andar com dungeon
  traz o chefe do arquivo, na faixa do andar.

### Combate dentro do andar (não pode ser spam de Atacar)

- Herdado da missão: capangas, terreno, Ação/Bônus/Reação, técnicas com PE, poções da Mochila.
- **Golpe telegrafado** (motor, `acao_especial`): a ação especial com `aviso` não sai de surpresa. Na vez em que
  fica pronta, o chefe **arma** o golpe (linha de aviso, não ataca); na vez seguinte ele solta. Se o herói fez
  **Defesa** nessa rodada, a resistência sai com **vantagem**; a Reação "inimigo_especial" (Palavra Engolida)
  também responde. Só vale para especial com `aviso`: o resto do jogo não muda.
- **Dano que morde**: o chefe do andar-piloto bate na faixa de chefe de missão do nível 3 (1d8+3, golpe armado
  2d8+3), não a do arminho de 6 PV do catálogo.

## 3. Em conjunto (mesa) — desenho, fora do piloto

O motor de grupo existe (`torre_grupo.py`: abre a subida a partir de uma mesa em `lobby`, escala congelada,
rodada da mesa, saídas, descanso por voto), mas não tem rota nem botão. O desenho:

1. **Entrada achável**: na aba Torre, ao lado de "Subir sozinho", o botão **"Subir com a mesa"** abre uma mesa
   pelo fluxo das missões em grupo (`POST /api/grupos` com `scriptId: "torre"`), com convite, link de sala e
   assentos iguais aos da mesa de campanha. "Começar" chama `torre_grupo.abrir_subida_grupo` em vez de iniciar a
   campanha.
2. **O andar em mesa = a noite da mesa**: o arquivo do andar vira um `AtoGrupo` pelo mesmo leitor (o molde
   Missão × Trilha já prevê `modos: [solo, mesa]`); a narração e a rodada são as da mesa (`grupo_narracao`),
   com o carimbo `torre` e o chefe escalado pela `escala_json` congelada.
3. **Fim do andar** volta para `torre_grupo` (vitória da mesa, quedas individuais, descanso por voto do PR 09).

Fica para o PR 2 (depois do playtest do piloto): exige o `AtoGrupo` lido do mesmo arquivo e a rota de mesa.

## 4. O PR piloto (este)

Um andar completo como dungeon: o **1º andar**, "O Porão das Raízes Roídas" (exploração + Mochila + chefe no
fim com golpe telegrafado). Do 2º andar em diante, a luta seca de hoje (para o playtest comparar no mesmo run).

## Fora do piloto (depois)

- Os andares 2–20 como dungeon (cada um um arquivo; pede arte/mapa pelo importador e a curva de vida revista).
- Mesa (seção 3).
- O importador gerar `data/torre/` (hoje o arquivo do andar é escrito à mão no formato de saída dele).
- Achados do andar entrando no registro da subida (hoje o registro só encolhe, R03).
- Turnos: o andar-dungeon gasta turno do dia como missão (a luta seca gastava 0 de IA). Decisão do Erick se a
  Torre ganha cota própria.

## Andamento

- [x] Mapa da missão e da Torre (seção 1) e desenho (seções 2–3).
- [ ] PR em draft com este documento. **Divergência de protocolo**: a sessão anterior morreu no restart da VM
  (28/12, 20:23) antes de empurrar; o código já estava commitado, então o PR abre junto com ele. Branch empurrada
  (`a7fbd2a4`); o conector do GitHub foi negado nesta sessão, então a abertura está na fila
  (`fila-publicacao.json`, op `pr-conta2-torre-dungeon`, corpo em `conta2-torre-pr.md`).
- [x] Servidor: andar-dungeon (dados, `torre_dungeon`, ganchos no narrador, recusas) + testes (`4cda9d81`).
- [x] Motor: golpe telegrafado + teste (`245146d5`).
- [x] Tela: a subida com `sagaId` abre a missão no `#jogo` (`6ed55768`); missão encerrada com `world.torre` mostra
  "Voltar à Torre", que remonta a aba (`window.rpgTorreMontar`, em `torre-entrada.js`).
- [x] Gates locais: ruff ok; catraca ok (3 itens melhoraram); focados 292 passed e 100 skipped;
  `test_torre_dungeon` 5/5.
- [ ] **Prova jogada** (o 1º andar inteiro no navegador, `TORRE_DUNGEON=1`, 360×640 / 412×892 / 1366×768): é a
  pré-condição para sair de draft. Próximo passo de quem continuar.

### Retomada (Conta 2, pós-restart 28/12)

Worktree `conta2-torre-wt` sobreviveu com 3 commits além do head `2d1901f3`. A retomada só acrescentou o botão
de volta e este checkpoint. A prova jogada (o andar inteiro no navegador com `TORRE_DUNGEON=1`) é **pré-condição
da op na fila**: não foi feita nesta sessão.
