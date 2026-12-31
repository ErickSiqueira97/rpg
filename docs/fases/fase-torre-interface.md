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
- [x] Aba Torre + tela solo com o HUD (`static/torre-entrada.js`, `torre.js`, `torre.css`; modo `torre` no `hud-missao`).
- [x] Provas em 360×640, 412×892 e 1366×768: `scripts/ux/checar-torre.mjs` 48/48 OK (cadeado da novata, subir, HUD,
  luta, intervalo, descanso 1×, voltar à Guilda e continuar, seguir, recuar pela confirmação, recorde na API).
  Prints em `~/workspace/orquestracao-claude/provas-cartao215-torre/pr-a/`.
- [x] Peso da 1ª tela no merge simulado com a main `d3ff9418` (a branch já a contém): 240.475 B (main 239.919 B,
  +556 B: a aba no `index.html` e os 388 B do `torre-entrada.js`), teto 245.760 B.

## Testes que mudaram (sem enfraquecer: a lista exata continua exata)

- `tests/test_saguao.py`: a barra do celular tem 7 abas (era 6) e a grade de 7 colunas.
- `tests/test_design_jogo.py`: as telas do lobby incluem `torre`, logo depois de `aventuras`.
- `tests/test_hud_missao.py`: o seletor do modo HUD inclui `#torre:not([hidden])`.
- O campo de ação da Torre copia as regras do `#jogo .acao-campo` no `torre.css` (sob demanda), em vez de mexer no
  `ux.css` (que `tests/test_ux1_jogo.py` prende e pesa na 1ª tela).

## Fechamento (27/12)

- PR #655 (draft), head `cb005deb`. Suíte inteira: 7.268 ok, 1 falha `test_carga::test_cem_jogadores_simultaneos`
  (p95 79 s sob carga da VM, a falha conhecida desta máquina; o CI decide). Resultado: `cartao215-resultado.md`.

## CI vermelho do head `cb005deb` (27/12, Conta 2)

- Vermelhos: `padrão anti-IA` (defeito real) e `portão do CI` (só agrega). Os outros 13 jobs verdes; sem o flake do
  painel Aventuras (4.1).
- Causa: `static/torre.css` novo com 2 valores fora de token (0 → 2). `padding-left: 1.1rem` → `var(--espaco-amplo)`;
  `calc(var(--espaco-largo) + env(safe-area-inset-bottom))` do `#torre` mantido (área segura do iPhone) e registrado
  como exceção só do `torre.css` (`scripts/anti-ia/excecoes-torre.md`, origem gravura § B7).
- Base atualizada com merge de `ssh/main` (`d8d150bd`, #659). Head `aaf3cd74` + este checkpoint.

## Flake do "painel Aventuras (4.1)" (28/12, Conta 2) — causa achada e corrigida

- Divergência nomeada: o conserto é em `scripts/ux/checar-aventuras.mjs` (checador da main, fora do escopo da Torre),
  porque o flake derrubava o CI deste PR e não é da Torre.
- Causa: `SEM_JANELA` dava a janela por fechada só pelo `dialog.open`. O fechar faz `history.back()` (assíncrono);
  sob carga o `popstate` dele chegava depois da janela seguinte abrir e o `voltarDoHistorico` dela a fechava → a espera
  `JANELA` estourava 45 s (pego 2× em 8 corridas sob contenção: prévia das Minas l.288 em 1366; farol l.353 em 412).
- Correção: `SEM_JANELA` também espera `!history.state?.rpgAventura` (condição real, nenhuma asserção mexida).
- Prova: reprodução determinística (back atrasado) falhava e passa; contenção 4× paralelo 4/4 verdes (679–731 s);
  3× seguidas 3/3 verdes (233/259/290 s, máquina dividida com outras sessões).
