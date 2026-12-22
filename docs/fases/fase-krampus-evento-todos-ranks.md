# Fase — Krampus aberto no evento (mesa ES sem trava de rank enquanto o evento está no ar)

Defeito relatado pelo Erick jogando (22/12/2026 02:29, print do celular): o cartão da mesa do Krampus
("Os Sinos da Noite Longa") aparecia **"Bloqueada"** com a caixa de exigências do rank A, e a mesa
**"não apareceu nos eventos"**. Decisão do Erick (22/12 02:30): **abrir o Krampus pra todos os ranks
durante o evento.**

## Diagnóstico (com prova)

1. **A trava tem dois porteiros, e os dois são a régua única de rank:**
   - o cartão: `app/aventuras.py::campanhas()` → `guilda.acesso(sheet, rankMinimo="A", alvo="campanha")`
     → `liberada=False` + `faltam` (a caixa do print) → `static/aventuras.js` pinta `status="bloqueada"`
     e o `blocoDaTrava`;
   - o servidor: `app/grupo.py::_personagem()` (ramo campanha) chama o mesmo `guilda.acesso` e devolve
     **409 `rank_insuficiente`** — vale ao abrir a sala (`grupo_convites.py`, `abrindo=True`), ao entrar
     pelo link/aceitar convite e ao ficar pronto/iniciar (`grupo_mesa.py`). Anfitrião e convidado passam
     pelo mesmo porteiro.
2. **Por que a conferência de produção (02:25) abriu com herói nv 3:** a conta era `erick`, **ADM** —
   `guilda.acesso` tem o atalho `if adm or comecada: return liberada` (e `grupo._dono_adm`). A conferência
   provou o caminho do ADM, não o do jogador. No celular, sem o atalho, a trava apareceu.
3. **Por que o playtest da frente do Krampus não viu a trava:** o roteiro de playtest
   (`test_playtest_krampus_frente.py`, linha 39) **gravava `rank: "A", nivel: 15` na ficha das 8 contas**
   antes de jogar — a trava nunca foi exercitada com herói comum.
4. **O furo dos eventos:** o registro (`data/eventos/grimdale-natal.json`) lista as duas missões
   (`longa-geada-de-vau-das-candeias`, `grupo-krampus`) — é isso que dá o selo ES ao cartão
   (`sigla_da_missao`). Mas `app/eventos.py::chamada()` montava o payload com **só a primeira missão**
   (`missaoId = missoes[0]`, o cervo), e `app/mapas.py::portal_do_evento` idem ("Leva à primeira missão
   do evento"). O sino (`static/duelos.js::renderizarSino`) desenha uma entrada por evento apontando pra
   esse único `missaoId`. Resultado: **nenhuma superfície do evento citava a mesa** — o Krampus só
   existia solto em Aventuras, atrás da trava de rank A.
5. **O estrago pra sessão de 23/12 (8 votantes):** com a trava como estava, só entrava herói rank A+
   (e ADM). Wendel (nv 16, rank A) entrava; **Tizatto (nv 10, rank B) ficava de fora** — e qualquer
   votante de rank B pra baixo idem: a mesa de 8 não montava com a comunidade que a escolheu (8 votos).

## A correção

- `app/guilda.py::acesso(..., evento_no_ar=False)`: com `evento_no_ar=True`, libera (mesmo ponto dos
  atalhos `adm`/`comecada`, antes do portão do jogador novo) — a régua de rank não muda pra mais nada.
- `app/eventos.py::missao_de_evento_no_ar(settings, agora, missao_id)`: a missão está nas `missoes` de
  um evento **no ar** (env ligada + hoje dentro da janela efetiva, a mesma conta do sino/portal).
- `app/grupo.py::_personagem`: passa `evento_no_ar` pro `acesso` — anfitrião e convidado liberados
  durante o evento; fora da janela, o 409 volta.
- `app/aventuras.py::campanhas/catalogo` + rota `/api/aventuras`: o cartão recebe a mesma liberação
  (`settings`/`agora` da rota) — sem "Bloqueada" durante o evento.
- `app/eventos.py::chamada()`: o payload ganha **`missoes`** (todas, com títulos); `missaoId` segue a
  primeira (compatibilidade). `static/duelos.js`: o sino desenha **uma entrada por missão** do evento —
  a segunda é "Grimdale · Os Sinos da Noite Longa" e o botão leva à mesa. `duelos.js?v=36`.
- A **escala por mesa** (`app/mesa_escala.py`) não foi tocada: a dificuldade segue ajustando ao grupo.
- Leitura nomeada: "todos os ranks" inclui o herói **sem rank** (sob o portão do jogador novo) durante
  o evento — o desvio fica antes do portão em `acesso()`; se o Erick quiser o sem-rank de fora, é mover
  uma linha.

## Provas (tests/test_evento_krampus_aberto.py, novos)

- Unidade: `missao_de_evento_no_ar` acende na janela acesa (22/12–06/01) e apaga na véspera, depois do
  fim, com a env vazia e pra outra mesa; `acesso` trava o rank E sem a chave e libera com ela.
- Payload: `lista_do_topo` no dia da sessão traz `missoes == [cervo, grupo-krampus]` com os títulos.
- API, dentro da janela (23/12): anfitrião **rank E nv 3** vê o cartão `liberada` sem faltas, **abre a
  sala**, e **7 convidados de ranks mistos (E, D, C, B, B, A e um sem rank) entram pelo link** — sala
  com 8 aceitos e **iniciar** com `estado=ativo`.
- API, fora da janela (21/12 e 07/01): o mesmo herói rank E vê o cartão bloqueado com "chegar ao rank
  A" e recebe **409** ao abrir; o herói rank A abre normal — a trava de sempre, sem fechamento novo.

Verificação local: novos + `test_eventos.py` **18/18**; `test_grupo_krampus.py` + `test_guilda_rank.py`
**48/48**; ruff limpo; `scripts/catraca.py` exit 0; `node --check` no `duelos.js`. A vizinhança larga
(grupo/guilda inteira) não coube no tempo desta VM — o veredito completo é o CI do PR.
