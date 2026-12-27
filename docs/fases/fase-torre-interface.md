# Torre Infinita — a interface que falta (PR-A: entrada e subida solo)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-interface`, a partir da main
`d3ff9418`. Conta 2. Brief: `prompt-conta2-torre-interface.md` (Caju, 27/12). O PR-B (seção da Torre nos
Rankings, fecha o cartão 215) vem em PR separado, depois deste.

## O defeito

O motor da Torre (PRs 01–10, `app/torre_*.py`) está na main, mas não há rota nem tela: o jogador não acha onde
joga a Torre. A interface foi escrita uma vez no "PR 11" (branch local `caju/torre-pr11-interface`, 22/12),
**nunca publicada** (o doc dela diz "commits locais, sem push e sem PR") e hoje 169 commits atrás da main.

## O que este PR faz (e de onde vem)

1. `app/torre_servico.py` + `app/rotas_torre.py`: portados do PR 11, **só a parte solo** (o grupo está fora
   desta frente). Rotas: `GET /api/torre`, `POST /api/torre/subir`,
   `POST /api/torre/subidas/{id}/{agir|seguir|descansar|recuar}`. Nada de regra nova: o serviço chama o motor.
2. Porteiro: o mesmo cadeado das Aventuras (`guilda.acesso`): herói sem rank (antes da Prova da Guilda) vê a
   Torre trancada com o motivo do servidor; conta ADM passa. Mais o nível mínimo 3 do lote piloto (PR 11).
3. Entrada: aba **Torre** no lobby (a Guilda), logo ao lado de Aventuras. A tela baixa sob demanda
   (`static/torre-entrada.js` pequeno na 1ª tela; `torre.js`/`torre.css` só quando a aba abre).
4. Subida solo com o **HUD da missão** (`rpgHudMissao`, modo `torre`): barra de PV no topo, PE junto da ação,
   faixa do alvo com o guardião. Intervalo com as escolhas reais do motor: seguir, descansar (régua do #415:
   +25% PV piso, +2 PE, 1× por intervalo), recuar. Fim da subida com o andar alcançado e os marcos.

## Divergências (nomeadas)

- **A Torre tem a sua `<section>`, não o `#jogo`**: o brief pede "reaproveitar a tela de missão/HUD". O HUD é o
  mesmo componente (`hud-missao.js`, que ganha o modo `torre`), assim como o log e o campo de ação (mesmas
  classes). Ligar a Torre no próprio `#jogo` acoplaria a máquina de estados da missão do `app.js` (7 mil linhas:
  narrador, cota de turnos, mapa, diário) a um motor que não tem nada disso.
- **Aba no lobby, não botão dentro de Aventuras**: "no mesmo nível das Aventuras" foi lido como uma aba irmã.

## Andamento

- [x] Leitura do brief, da fila, da main e da branch do PR 11.
- [x] Serviço + rotas + testes (solo): `tests/test_torre_servico.py` 7 casos; vizinhança `tests/test_torre_*.py` 169 ok. PR #655 (draft).
- [ ] Aba Torre + tela solo com o HUD.
- [ ] Provas em 360×640, 412×892 e 1366×768.
- [ ] Peso da 1ª tela no merge simulado com a main (teto 245.760 B).
