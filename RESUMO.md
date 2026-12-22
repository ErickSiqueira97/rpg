# RESUMO: Torre Infinita, PR 11 (a interface: serviço, telas e painel público)

Branch `caju/torre-pr11-interface`, empilhada no head do PR 10 (`774fa09`, com a pilha 01–10 inteira). Commits
locais, **sem push e sem PR**: quem publica é a mesa. Documento da fase: `docs/fases/fase-torre-pr11-interface.md`.
Checkpoint: **etapas 1–4 concluídas; etapa 5 (o checador `checar-torre.mjs`) ainda não feita**. O RESUMO do PR 10
fica no histórico (`774fa09`) e no worktree `rpg-torre-pr10`.

Commits: `b9d549b` (doc da fase), `17a2514` (serviço e rotas), `63d284b` (tela solo + painel), `054c666` (grupo na
tela), `e6f50d7` (direitos como conquista), `55315cc` (este RESUMO + o pin do `grupo.js`) e o commit da barra por CSSOM (CSP).

## O que entrou, por etapa

1. **Serviço e rotas** (`app/torre_servico.py`, `app/rotas_torre.py`, `app/torre_mesa.py`, ligados no `factory.py`):
   - `GET /api/torre` (estado: subida ativa, última saída, direitos, mesa), `GET /api/torre/painel`,
     `POST /api/torre/subir` (solo), `POST /api/torre/mesa/{mesa}/subir` (grupo),
     `POST /api/torre/subidas/{id}/{agir|seguir|descansar|votar|recuar}`. Todas autenticadas, com `no-store`.
   - **Temporada:** abrir uma subida grava `torre_ranking.temporada_corrente(liga)`, o mesmo id que o painel lê
     (gancho do PR 10). Antes da 1ª temporada da liga, a subida não abre (409 `torre_temporada`).
   - Queda solo aplicada na hora. No grupo, `aplicar_quedas` roda no fechamento de cada rodada que teve caídos
     (gancho em `grupo_rodada.py`). Tira a linha "🕳️ O Poço chama" do relato (`limpar_linhas`). A Restauração do Poço
     segue recusada pelo motor.
   - Grupo: aventura `torre-infinita` no saguão (`grupo_historias.py`, 2–8 heróis, nível mínimo). O `iniciar` de mesa
     comum recusa (409) quem tem subida ativa. A régua `SALA_INATIVA_SEGUNDOS` fica intacta.
2. **Tela solo** (`static/torre-entrada.js` sempre carregado + `static/torre.js`/`torre.css` sob demanda): aba
   **1ª do menu inferior, no canto esquerdo** (grade de 6 colunas). A tela mostra andar e chefe, a escada, PV/PE
   preservados entre andares, os consumíveis que restam, e no intervalo só as escolhas que o motor oferece (seguir,
   descansar quando o motor permite, recuar), cada uma dizendo o que guarda e o que perde. O **painel público** entrou
   no mesmo arquivo: quadros Solo/Grupo × temporada/histórico, com a linha "eu" mesmo fora do topo e o elenco da mesa
   no Grupo. O quadro por participante não entra, porque a decisão ainda é do Erick. `grupo.js` manda a mesa da Torre
   para a aba Torre.
3. **Grupo na tela:** cada herói age na luta, a votação do descanso mostra quem falta votar e o resultado, e "Seguir"
   avisa que o próximo andar abre quando a votação fechar. Conferido à mão com a semente `scripts/ux/semear_torre.py`
   em 412×892.
4. **Direitos dos marcos:** ver as escolhas abaixo.

## Escolhas nomeadas

- **Temporada:** o id da liga (`temporada_corrente`). Fica gravado na subida ao abrir, e é o mesmo relógio do painel.
- **Exibição dos direitos (PR 05):** viram **conquistas derivadas** da casa (`profiles.ACHIEVEMENTS`), sem sistema novo
  de título: `torre_marco_10` «Vigia do 10º Andar» (RARA) e `torre_marco_20` «Troféu do 20º Andar» (EPICA). As duas
  saem do catálogo (`torre_marcos.conquistas_do_catalogo`). A métrica `torre_marco_<andar>` conta os marcos
  **liquidados** pelos heróis da conta (`torre_marcos.metricas_da_conta`). Marco alcançado mas ainda em risco **não**
  desbloqueia; sair com ele guardado desbloqueia. A conquista é da conta, como as outras. Na tela da Torre, os direitos
  também aparecem na seção "Seus direitos".
- **Descanso:** a tela mostra a opção quando o motor permite (hoje é em todo intervalo). Se o Erick decidir "só a cada
  5 andares", muda uma trava no motor, não na tela. Não existe "empurrar".

## Provas (números desta retomada, SQLite)

- `tests/test_torre_servico.py`: **9 verdes**. Cobre o solo de ponta a ponta pela API (abrir → vencer → intervalo →
  descansar → recuar, com o recorde no quadro), a queda solo, as travas, a temporada antes da liga, a linha do Poço,
  o grupo até a votação, a trava do `iniciar`, o nível mínimo e o novo teste título/troféu como conquista.
- Vizinhança (Torre ×12 arquivos + grupo/mesa/liga/rankings/economia/perfil/bestiário/duelos/vitrine): **540
  verdes, 94 pulados** (os pulados são de PostgreSQL).
- Telas e pins (`test_design_jogo`, `test_saguao`, `test_ux5_icones` + os testes que leem `?v=`): **669 verdes, 1
  falha** encontrada e corrigida. `test_sala_fecha_pra_todos` conferia `grupo.js?v=32`, mas a etapa 2 mudou o
  `grupo.js` e subiu o pin para 33, como manda a régua. O teste passou a conferir o pin exato novo (`?v=33`); a
  conferência não foi afrouxada. Nenhum outro teste prendia pin antigo do `index.html`.
- **Suíte inteira** (`pytest -n 12 tests/`, SQLite): **6061 verdes, 119 pulados, 2 falhas**:
  - `test_csp_estilo::test_nenhum_atributo_style_no_markup`: **bug real da etapa 2**. A barra de PV/PE do
    `torre.js` punha `style="width:…"` por atributo, e a CSP da casa barra isso (no aparelho a barra ficaria sem
    largura). Corrigido: a largura agora vai por CSSOM (`span.style.width`). O teste passou. O pin `torre.js?v=1`
    fica, porque o arquivo nasce neste PR e nunca foi servido.
  - `test_carga::test_cem_jogadores_simultaneos`: 100/100 ok, 0 falhas, mas p95 ≈ 46,7 s contra um teto de 30 s.
    **Já vinha de antes e é do ambiente:** a base do PR 10 (`774fa09`), rodada na mesma hora num worktree
    temporário, deu p95 46,6 s, a mesma falha. A máquina estava com load 5–8 (outras sessões). Não tem a ver com a
    Torre, e o teste ficou como estava.
- `ruff check .`: limpo. `python scripts/catraca.py`: **exit 0** (complexidade 54 acima de 12, mypy no motor 0 erros).

## O que falta

- **Etapa 5: `scripts/ux/checar-torre.mjs`** nos 3 tamanhos (360×640, 412×892, 1366×768). O roteiro é subir solo
  até o intervalo, descansar, recuar, abrir o painel e ler os dois quadros. O caminho do grupo até a votação pode ser
  provado pela semente `semear_torre.py` ou ficar para o PR 12. **Não foi escrito.** A conferência visual até aqui foi
  à mão em 412×892 (grupo), sem checador automático nem medição de simetria nos 3 tamanhos.
- Marcar o item da Torre em `docs/mapa-do-que-falta.md`, com o número do PR, quando a mesa abrir o PR.
- Depois deste PR, só falta o PR 12 (a validação de ponta a ponta).

## Divergências

- O painel foi escrito na etapa 2 (mesmo arquivo da tela), não numa etapa 4 separada. A etapa 4 ficou só com os
  direitos.
- O pin do `grupo.js` em `test_sala_fecha_pra_todos.py` foi atualizado (32 → 33), como explicado nas provas.
- A barra de PV/PE passou de atributo `style` para CSSOM (a CSP da casa barra o atributo). A suíte inteira achou o
  problema, que a rodada focada não cobria.
