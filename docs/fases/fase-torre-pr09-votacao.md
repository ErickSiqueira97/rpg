# Torre Infinita — PR 09: descanso por votação no grupo

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr09-votacao`, empilhada no head do
PR 08 (`90cb0da`, com a pilha 01–08 inteira). Passo 9 do checklist do Astra (Missão 9), complexidade média. Sem
interface e sem rota pública (a entrada é o PR 11). Sem push e sem PR: a publicação é da mesa.

## Fontes

- Desenho aprovado, modo grupo (d): "a mesa vota: descansar (cada herói de pé recupera 25% dos PV + 2 PE) ou
  empurrar. Maioria decide; empate descansa. Quem já caiu não vota nem descansa".
- Checklist do Astra, item 9: "só ativos, maioria simples, empate descansa, sem peso do anfitrião (1×1 descansa;
  1×2 continua; 2×2 descansa; 4×4 descansa), voto persistido, descanso aplicado uma vez". R09 (o voto do anfitrião
  decidir o empate) é o risco que a regra fecha.
- RESUMOs dos PRs 04 (o descanso solo, `valores_do_descanso`), 07 e 08 (os ganchos: só `ativo` vota, e com queda
  pendente o descanso espera).

## Plano

1. Módulo novo `app/torre_grupo_descanso.py`:
   - `votar(store, subida, herói, descansar: bool, now=)`: só no intervalo depois de uma vitória, sem queda pendente,
     só quem está `ativo`. O voto mora no `combate_json` (`votacao`), gravado com a revisão (dois votos ao mesmo
     tempo: um grava, o outro relê e tenta de novo).
   - Quando todos os ativos votaram, a votação se resolve NA MESMA gravação do último voto: aprovada, cada ativo
     recebe `torre_motor.valores_do_descanso` (o do PR 04, reusado) no combate e no participante, juntos.
   - `apurar(store, subida, now=)`: resolve se todos os ativos já votaram (para quando alguém recua com a votação
     aberta).
   - Trilha: `voto_descanso` (um por herói), `votacao_descanso` (o resultado) e `descanso` (um por herói que
     descansou), todos com chave do intervalo.
2. Ganchos: `torre_grupo.abrir_andar` recusa abrir com a votação aberta (e completa a trilha antes de trocar o
   combate); `torre_grupo_saida.recuar` apura a votação depois do recuo.
3. Testes em `tests/test_torre_grupo_descanso.py` (SQLite e PG).

## Andamento

- [x] Leitura: CLAUDE.local, RESUMOs 04/07/08, desenho, checklist, `torre_grupo`, `torre_grupo_saida`,
  `torre_motor.descansar`.
- [x] Módulo e ganchos (`4539e8e`).
- [x] Testes: `tests/test_torre_grupo_descanso.py`, 30 verdes (8 da regra + 11 × SQLite e PG), 0 pulados
  (`8f9fbcb`). Os heróis dos testes são grimoristas: o espadachim tem `peMax` 0 e o +2 PE não apareceria.
- [x] Mutações: 9 peças tiradas uma de cada vez, todas derrubam pelo menos 1 teste (detalhe em Resultados).
- [x] Vizinhança (Torre ×9, mesas), `ruff`, `scripts/catraca.py`.
- [x] RESUMO.md na raiz do worktree. **Checkpoint: frente pronta para a mesa publicar (sem push, sem PR).**
- [x] Acerto da mesa (25/12): replay sobre o head novo do PR 08 (`2ac04f7c`) + o prazo de 60s da votação
  (decisão fechada do Erick, nº 8) no módulo, no `abrir_andar` e nos testes.

## Resultados

- `tests/test_torre_grupo_descanso.py`: **30 verdes** (8 casos da regra + 11 × SQLite e PG), 0 pulados.
- Mutações (SQLite, árvore limpa depois de cada uma): empate segue (7 caem); apurar antes de todos votarem (10);
  o voto de quem saiu conta (2); descanso sem os tetos (4); votar com queda pendente (1); votação fechada reabre (1);
  voto dado muda (1); `abrir_andar` com a votação aberta (1); o recuo não apura (1).
- Torre ×9 (`tests/test_torre*.py`), SQLite + PG 16 (pgserver, UTF8): **229 verdes**, 0 pulados (o PR 08 tinha 199;
  +30 deste).
- Mesas e Krampus (`tests/test_*mesa*.py`, `tests/test_*krampus*.py`, 14 arquivos, SQLite): **121 verdes**.
- `ruff check .`: limpo. `python scripts/catraca.py`: **exit 0** (54 funções acima de 12, nenhuma nova; mypy do motor
  0 erros). A suíte completa não foi rodada: o veredito completo é o CI.
- `docs/mapa-do-que-falta.md` não tem item da Torre: não há `[x]` para marcar.

## Leituras (para a mesa)

1. **A votação se resolve quando todos os ativos votaram**, não quando o resultado já está matematicamente certo.
   O desenho e o checklist não dizem; a mesa é síncrona, como nas mesas do jogo. Leitura da mesa.
2. **Votação feita gasta a vez do intervalo**, aprovada ou não. O desenho fala de UMA decisão da mesa no andar de
   descanso ("a mesa vota: descansar ou empurrar"), então isso é leitura do desenho, não provisório.
3. **Voto dado não muda.** Repetir o mesmo voto não grava nada; um voto diferente do mesmo herói é recusado. Leitura
   conservadora da mesa (o checklist pede "voto persistido"); trocar de voto antes de fechar seria regra nova.
4. **Quem saiu não vota**: recusa para quem caiu ou recuou. Se alguém recua com a votação aberta, o voto dele deixa
   de contar (os eleitores são os ativos na hora da apuração) e a votação é apurada se os que ficaram já votaram.
5. **Com a votação aberta não se abre o próximo andar.** Sem nenhum voto, o andar abre (a mesa seguiu sem votar).
   Quem abre e se a UI exige votar antes é do PR 11.

## O que espera decisão

- **Decisão nº 8 (voto de desconectado), do Erick — FECHADA em 25/12, aplicada no acerto da mesa sobre o head
  novo do PR 08:** a votação tem prazo de 60s do primeiro voto (``PRAZO_DA_VOTACAO``). Vencido o prazo, ela
  fecha com os votos dados (sem voto = abstenção; maioria simples, empate descansa), o voto tardio é recusado
  e o próximo andar pode abrir. Sem nenhum voto, a votação nem abre.
- **Empurrar** (desenho: "só 1 PE, e o bônus de prestígio vai pro recorde da mesa") não é implementado, como no
  solo (PR 04, divergência 3): reprovado, ninguém descansa e o intervalo segue.
- **O arredondamento dos 25%** segue o piso PROVISÓRIO do PR 04 (decisão aberta nº 1).
