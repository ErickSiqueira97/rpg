# Fase — Casa do Herói (Cartão 120, Missão 33 da Astra)

Conta 3, lote de 5 da mesa (31/12/2026). Fonte do desenho: `missao33-astra-casa-do-heroi.md`
(decisões D-33.01–08, as 8 aprovadas pelo Erick em 23/12/2026). Onde o desenho fala, ele manda.

## Origem: porte do PR #568

A Sasa fez a Casa inteira no PR #568, que fechou sem merge em 26/12. Não foi recusa do conteúdo:
a branch ficou suja contra a main e o CI do head corrigido (`90132881`) nunca rodou. Esta fase porta
aquele trabalho para a main atual em **2 PRs pequenos e empilhados**:

| PR | Branch | O que entra |
|----|--------|-------------|
| 1 | `caju/cartao120-casa-modelo` | Regras, persistência, rotas e testes (back-end, sem tela) |
| 2 | `caju/cartao120-casa-telas` (sobre o 1) | Botão no hub, tela da casa, porta da visita no perfil público e checador da barra |

## Escopo (igual ao #568, desenho fechado)

- 4 camadas pagas em Runas: Barraco (grátis, dado pela Guilda quando o herói conclui a 1ª missão) →
  Casa de Pedra 4.000 → Salão do Herói 8.000 → Mansão de Herói 12.000. Só se compra a camada seguinte,
  e o servidor confere.
- 5 cômodos com 2 níveis cada, liberados pela camada: Troféus desde o Barraco; Galeria e Estandarte
  desde a Casa de Pedra; Jardim e Oficina desde o Salão. Os cômodos somam 8.000.
- Teto da frente: 32.000 Runas (24.000 das camadas + 8.000 dos cômodos). Um teste confere.
- Bestas no Jardim: as vagas vêm da camada, de 0 a 3. Besta acima do rank do herói não entra.
- A visita vem fechada (o dono abre se quiser) e é só leitura: não mostra saldo, inventário nem ficha.
- Troféus: só o que já foi conquistado no Bestiário e na Torre.
- A casa não dá Respeito, ponto de ranking, Diamante nem efeito na ficha. É só prestígio.

## Divergências (nomeadas, herdadas do #568 e conferidas de novo)

1. **Vagas do Jardim: o desenho contra o plano da mesa.** O desenho diz "ao chegar, o herói tem ZERO
   espaços; os espaços liberam conforme ele UPA a casa (1, 2, 3)". Por isso fica Barraco 0, Casa de
   Pedra 1, Salão 2 e Mansão 3, como no #568. O `plano-casa120.md` da mesa lia Barraco 1, Pedra 2 e
   Salão 3. Segui o desenho. Trocar a regra é mudar o campo `vagas` em `CAMADAS` (`app/casa.py`).
2. **O jogo não tem sistema de bestas adestradas** (conferido de novo na main `0e1d3dd2`). Regra
   provisória: "adestrada" é uma criatura **estudada** no Bestiário da conta (etapa 3) com rank até o
   do herói. Trocar a regra é mudar uma função só, `bestas_adestraveis`. Decisão do Erick.
3. **Custo dos cômodos.** O brief antigo dizia "+8.000 cada"; o desenho diz 8.000 no total. Só o
   desenho fecha os 32.000, então vale o desenho.
4. **"Armas evoluídas" não existem como sistema.** A Oficina mostra as armas acima de comum que o
   herói tem, sem desequipar nem duplicar.
5. **"1ª missão da Guilda"** é a primeira missão que o herói concluiu (`objetivoStatus = concluida`).
6. **Fica fora da v1:** o selo de camada no ranking e os marcos de casas abertas no mapa. A casa já
   guarda o que eles precisam (camada e visita aberta).
7. A "Casa" antiga da loja (o baú de 100 Runas) continua como está. É item da mochila.
8. O item não está no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

## Checkpoint — PR 1 (modelo + regras)

- [x] Fontes lidas: desenho, plano da mesa, #568 (head `90132881`) e o motivo do fechamento na fila do vigia.
- [x] Worktree `wt-conta3-120` criado da main `0e1d3dd2`, branch `caju/cartao120-casa-modelo`.
- [x] `app/casa.py`, `app/rotas_casa.py` e `tests/test_casa_heroi.py` vindos do head final do #568, sem mudança.
- [x] `app/factory.py`: 2 linhas (o import e o `rotas_casa.instalar`).
- [x] Gates locais: `pytest tests/test_casa_heroi.py` com 11 passed na main atual; `ruff check` limpo;
      `scripts/catraca.py` com exit 0.
- [x] Vizinhança: `test_casa_heroi`, `test_economia`, `test_loja`, `test_saldo_moeda`, `test_bestiario`,
      `test_bestiario2`, `test_torre_store`, `test_torre_marcos`, `test_limite_personagens`,
      `test_ajustes_admin_teste`, `test_cartao388_loja` e `test_fase1d_loja`, com 110 passed e 29 skipped.
- [x] Push da branch por SSH; PR draft **#829**.

## Checkpoint — PR 2 (telas)

- [x] `static/casa.js`, `static/casa.css` e `static/casa-entrada.js` vindos do head final do #568, sem mudança.
- [x] `static/index.html`: o botão "Casa" na barra do herói (entre Árvore e Ficha, fora do tablist, como a
      Ficha) e a tag do `casa-entrada.js`. `static/perfis.js`: 1 linha, a porta "Visitar…" no perfil público.
- [x] `scripts/ux/checar-herois-tecnicas.mjs`: a barra passa a ser `Mochila|Árvore|Casa|Ficha` (a main renomeou
      Inventário→Mochila e Técnicas→Árvore depois do #568), com Casa e Ficha fora do tablist e a mesma régua.
- [x] **Divergência do #568: a regra de 360 no `gravura.css` não entrou.** Com os rótulos curtos de hoje, os 4
      botões cabem iguais em 360 sem o ícone em cima do rótulo. O checador confirma: 113 OK e 0 falha em 360×640,
      412×892, 768×1024, 1024×768 e 1366×768.
- [x] Peso da primeira tela: `test_peso_do_front` com 5 passed (teto de 240 KB mantido).
- [x] Capturas (fora do repo, em `tmp-cartao120-c3/provas/`): trancada, dono no Salão e visita, em 360×640,
      412×892 e 1366×768. Sem rolagem lateral e sem erro de JS nas 9 vistas, sem caixa dentro de caixa
      (borda só nos botões e filetes entre os cômodos). Receita em `tmp-cartao120-c3/ferramentas/capturar.mjs`.
- [x] Trava do padrão anti-IA: `casa.css` 0→0, nenhum arquivo piorou. JS: `node --test` com 656/656.
      `scripts/catraca.py` com exit 0.
- [x] Vizinhança Python das telas (todo teste que lê `index.html`, a barra do hub ou o `perfis.js`, mais
      `test_casa_heroi`): 1069 passed.
- [x] Push e PR draft empilhado sobre o #829 (base `caju/cartao120-casa-modelo`).
