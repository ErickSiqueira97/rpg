# Torre Infinita — PR 01: o catálogo do lote piloto

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr01-catalogo`, base `main` `59c3473`.
Passo 1 do checklist do Astra (Missão 9). Só dados e validação: nada de motor, persistência, marcos pagos, grupo,
ranking ou interface (PRs 02–12).

## Fontes

- Desenho aprovado: `desenho-torre-infinita.md` (piloto APROVADO pelo Erick em 21/12/2026, 22:39).
- Lote piloto aprovado: `lote-piloto-torre-infinita.md` — a escada dos andares 1–20 e a tabela de Runas por marco.
- Checklist do Astra: `checklist-implantacao-astra-missao9.md` — riscos R13, R14 e R16 já valem aqui.

## Plano

1. `app/torre_catalogo.py`: andares 1–20 com o id real de cada chefe e a fonte dele (Caçada SRD, missão/contrato
   ou noite de campanha), os marcos 5/10/15/20 com as Runas do lote, e a versão do catálogo.
2. Versionamento (R14): cada versão publicada fica registrada com a impressão digital do conteúdo; mudar uma
   versão publicada sem criar outra reprova na validação. Uma subida guarda a versão e lê sempre a mesma.
3. Validação contra o jogo: o chefe existe no bestiário, a fonte monta esse mesmo chefe (`mission_by_id`,
   `HISTORIAS` — direto, não `historia_por_id`, para uma missão embrulhada como mesa não passar por campanha —,
   `cacada.criaturas`) e a ficha resolve (`ficha_do_chefe`); andares 1..N sem buraco; sem chefe repetido; vida
   sem cair de um andar para o outro; invocador conferido com o roteiro; marco a cada 5, guardião de marco é chefe
   de campanha ou invocador (regra de montagem do lote).
4. Testes: `tests/test_torre_catalogo.py`.

## Andamento

- [x] Leitura do desenho, do lote e do checklist; os 20 chefes do lote resolvem no bestiário real.
- [x] Catálogo + validação (`app/torre_catalogo.py`, versão `piloto-1`, impressão `766d89973b4ba692`).
- [x] Testes (`tests/test_torre_catalogo.py`, 22 casos).
- [x] Verificação: 22 novos + vizinhança (bestiário 1 e 2, story, SRD base, marcos de grupo e de classe, missões
  geradas, Caçada da rotina) = 122 verdes; `ruff check` limpo; `python scripts/catraca.py` exit 0.
- [x] RESUMO.md na raiz do worktree. **Checkpoint: frente pronta para a mesa publicar (sem push, sem PR).**

## Divergências (nomeadas, nenhuma muda a escada)

- **Ulisses Brasão (andar 17):** o lote diz B/9; no jogo hoje a travessia é rank C, nível 6. A ordem não muda (48
  PV fica entre 45 e 50). O catálogo não guarda rank/nível: lê do bestiário.
- **Nível do chefe de campanha:** o lote usa o nível da campanha (Juiz-Mor D/4, Duplo C/6, Senhora B/10); o
  bestiário mostra o nível da noite (5, 7 e 11). É só rótulo, sem efeito na escada.
- **Ladrão de Minutos (andar 7):** o lote não dá rank ("—"); no jogo é contrato E, nível 2.
- **Contagem do bestiário:** o lote (18/12) contou 271 criaturas; em `59c3473` são 339. Os 20 do piloto estão lá.
- **Ordem não é rank:** a escada aprovada põe rank E (7–9) depois do D (6); a validação confere vida, não rank.
- **`mapa-do-que-falta.md`:** não há item da Torre para marcar `[x]`.
