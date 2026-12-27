# Fase: combate com o alvo uma vez só (cartão 212)

Branch `caju/combate-alvo-unico`, a partir da main `bc48cd80`. Brief corrigido pelo Erick em 26/12 11:08.

## Defeito

Na tela de combate o alvo aparecia duas vezes: a faixa "Alvo · Boneco de Aferição · 9/20 PV" com barra, logo abaixo do
PV/XP, e o cartão dentro da caixa "Em combate" com o mesmo nome, barra e PV, mais "Muito ferido" e "defesa 12". O botão
"Ordem" era uma caixa de 44 px de altura para uma função pequena.

## Correção (direção do Erick)

1. A faixa "Alvo" fica e vira o bloco único do alvo: nome, barra, PV e defesa compacta ("Def 12"). A defesa é o
   `inimigo.ca` do servidor, o mesmo número que o cartão mostrava. Ataques extras e condições do alvo, quando existem,
   vão numa linha pequena da faixa (nada some).
2. "Muito ferido" (estado em palavra) sai do cartão.
3. O cartão do alvo (o 1º inimigo vivo, o mesmo da faixa) ganha `data-alvo` e some da caixa "Em combate" enquanto a
   faixa está à vista; o título "Em combate" também. A caixa fica com Ação/Bônus/Reação. Outros inimigos (luta com
   mais de um) continuam na caixa. Sem a faixa (fim do combate, HUD não carregado) o cartão volta.
4. "Ordem" vira botão sem borda na linha "Você › alvo · Rodada N". A caixa de toque segue com 44 px (HUD-24 do
   `checar-hud-missao.mjs`, `min-height: var(--toque)`), e a linha da rodada tem altura fixa de uma linha de texto
   (20 px): o botão transborda centrado, sem altura extra e sem margem negativa (a catraca anti-IA acusava o -13px).
5. O dano flutuante do alvo sobe da faixa quando o cartão está escondido.
6. Estilo morto removido: `.cena-inimigo-estado` (gravura.css). Classes compartilhadas não foram tocadas.

## Checkpoint

- [x] Código: `static/app.js`, `static/hud-missao.js`, `static/hud-missao.css`, `static/gravura.css`, `static/ux.css`.
- [x] Teste de guarda: `tests/test_combate_alvo_unico.py`.
- [x] Gates: suíte JS 470/470; 163 testes de tela focados (inclui `test_peso_do_front.py`, 4/4); `ruff check .` limpo;
  `scripts/catraca.py` verde (2 itens melhoraram, sem `--gravar` para não mexer na linha de base de outras frentes).
- [x] Checadores no app real (servidor falso, porta 8812, banco próprio): `checar-combate-celular.mjs` 175 OK;
  `checar-hud-missao.mjs` 229 OK (a 1ª rodada pegou o HUD-24, toque de 17 px no "Ordem"; corrigido na causa).
- [x] Provas nas 3 réguas em `combate-alvo-provas/` (fora do repo, na pasta da orquestração; 36 OK): `combate-360x640.png`, `combate-412x892.png`,
  `combate-1366x768.png`, e `*-caixa.png` no celular com a caixa à vista. A defesa da faixa ("Def 11") bate com o
  `ca` que o servidor devolve no GET da missão.
- [x] Push SSH (receita da casa) e remoto relido; op `push-pr-combate-alvo-unico` na `fila-publicacao.json`
  (estado `push_feito_pronta_pr_main`); seção do cartão 212 no `noite-25-12-relatorio.md`. A mesa abre o PR contra main.
- [ ] Suíte Python inteira: rodando em série na máquina carregada quando a sessão fechou (sem falha até ~22%);
  não é gate do brief. O CI 16/16 do PR é a conferência completa.

## Depois do PR #614 (aberto pela mesa)

- O vigia viu o CI do head `79ec2444` com 2 falhas: "padrão anti-IA" e "testes de tela (duelo)".
- Anti-IA: era meu. Duas declarações sem token no `hud-missao.css` (`margin: -13px` e `text-decoration-color:
  color-mix(...)`). Corrigido sem exceção nova: o sublinhado usa a cor do texto e o toque de 44 px vem do
  `var(--toque)`, com a linha em altura fixa. A catraca local dá `hud-missao.css` 25 → 25, "nenhum arquivo piorou".
- Duelo: local, na branch, `checar-duelo-ao-vivo` deu 21 OK, `checar-duelo-cabecalho` 216 OK e `checar-termo-a1` 33 OK,
  todos verdes. A fila já registrava vermelho do grupo duelo/saga também na main (op do #465). Fica para conferir no
  CI do head novo.
- Suíte Python inteira: cortada pelo tempo da sessão; a única falha até ali,
  `test_carga.py::test_cem_jogadores_simultaneos`, falha igual na main `bc48cd80` nesta máquina (ambiental).

## Adendo do Erick (26/12 11:09): caixinhas Ação/Bônus/Reação

O dono não entendeu "Ação ✓ / Bônus ○ / Reação ○". Correção sem altura nova:

1. Estado em palavra no próprio chip: "Ação · usada" / "Ação · livre" (mesmo padrão em Bônus e Reação). As palavras
   são as que o motor já usa (`app/engine/turno.py`: `usada`; "livre" já era o detalhe do `title`).
2. Toque/hover mostra o que é cada um, no balão da casa (o mesmo desenho da dica da mochila, `inv-dica-item`):
   Ação = "Sua ação principal da rodada: atacar, técnica, teste ou fugir."; Bônus = "Sua ação bônus da rodada, além da
   principal (ex.: Fúria, Retomar Fôlego)."; Reação = "Dispara sozinha no turno do inimigo, uma por rodada." + o
   estado ("Livre nesta rodada." / "Usada em X; volta na próxima rodada."). Tudo vem do docstring e das recusas de
   `turno.py`, sem regra nova. Abre no hover (`hover: hover`) e no foco (o chip ganhou `tabindex=0`; o toque no
   celular foca). O `title` saiu só desses três chips (evita balão duplo); o `aria-label` segue com o texto inteiro.
3. Zero altura: o balão é `position: absolute` logo abaixo do chip, com o chip e o `#cena-combate` sem posição. O bloco
   de contenção é a `.coluna-log` (relative, a que rola), então o balão escapa do `overflow-y: auto` do `#cena-combate`
   (`ux.css`, que cortava o balão por cima) e rola junto com a coluna. `position: fixed` foi tentado e descartado: o
   Chrome não desconta a rolagem da coluna na posição estática e o balão saía ~120 px abaixo. No celular
   (`max-width: 40rem`) o balão ocupa a largura da coluna com `var(--espaco)` de margem, sem estourar a borda.

### Divergência (nomeada)

- `colunaAteOFim()` (`static/app.js`, o "campo de ação sempre inteiro" do reteste 10/12) roda em todo `focusin` e rolava
  a coluna até o fim: no 360 o toque na caixinha a jogava para baixo do cabeçalho (chip de y=243 para y=35). Agora ela
  não rola enquanto o foco está num chip com dica (`document.activeElement.dataset.dica`). O resto do comportamento
  (teclado, ResizeObserver, MutationObserver) fica igual; `checar-combate-celular` 175 OK confirma.
- Peso da primeira tela: a folga era de 339 B gzip; o adendo cabe com 30 B sobrando (sem mexer no teto). Para caber,
  sem `data-recurso` e sem `cursor: help`.

### Checkpoint do adendo

- [x] Código: `static/app.js` (`DICAS_DO_TURNO`, `recursosDoTurno`, `colunaAteOFim`), `static/gravura.css` (balão).
- [x] Teste de guarda: `tests/test_combate_alvo_unico.py::test_caixinhas_do_turno_dizem_o_estado_em_palavra_e_o_que_sao`.
- [x] Gates: suíte JS 470/470; 143 testes de tela focados (combate, HUD, tela do jogo, `test_peso_do_front.py`);
  `ruff check .` limpo; `scripts/catraca.py` exit 0 (sem `--gravar`).
- [x] Checadores no app real (servidor falso, porta 8813, banco próprio no TMPDIR da casa): `checar-combate-celular`
  175 OK (a 1ª corrida teve 6 FALHA só em 360×740 "fora": a missão não abriu na espera de 8 s, tudo em cascata; a 2ª
  corrida, sem mudança de código, 175/175); `checar-hud-missao` 229 OK.
- [x] Provas em `combate-alvo-provas/` (fora do repo, na pasta da orquestração; 57 OK): as 3 réguas com "Ação · usada / Bônus · livre / Reação · livre", e
  `combate-<régua>-dica-{acao,bonus,reacao}.png` com o balão aberto (toque no celular, hover no desktop); a caixa fica
  com a mesma altura (49 px no celular, 33 px no desktop, igual às provas antes do adendo) e o toque não rola a coluna.

### Checkpoint do destrave do CI (26/12 noite)

- [x] Causa do vermelho no head `66e96024`: só o job "padrão anti-IA" falhou (o "portão do CI" só agrega). O balão do
  adendo nasceu com `margin-top: 0.35rem` cru em `static/gravura.css`, e a catraca por arquivo subiu de 1 para 2.
  Correção na causa: `margin-top: var(--espaco-compacto)` (0.375rem = 6 px, o passo da escala mais perto; 0,4 px de
  diferença). Trava local com stylelint 16.26.1 e Vale: `gravura.css` 1 → 1, nenhum arquivo piorou.
- [x] Condição de pré-merge da mesa: a pasta `combate-alvo-provas/` saiu da branch. As provas (16 arquivos, cópia
  conferida com `diff -r`) vivem fora do repo, em `orquestracao-claude/combate-alvo-provas/`.
- [x] Gates: `ruff check .` limpo; `scripts/catraca.py` exit 0 (sem `--gravar`); 122 testes focados (inclui
  `test_peso_do_front.py` e `test_combate_alvo_unico.py`) verdes, com `TMPDIR` fora do tmpfs.
