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
   `historia_por_id`, `cacada.criaturas`) e a ficha resolve (`ficha_do_chefe`); andares 1..N sem buraco; sem
   chefe repetido; vida sem cair de um andar para o outro; invocador conferido com o roteiro; marco a cada 5.
4. Testes: `tests/test_torre_catalogo.py`.

## Andamento

- [x] Leitura do desenho, do lote e do checklist; os 20 chefes do lote resolvem no bestiário real.
- [x] Catálogo + validação (`app/torre_catalogo.py`, versão `piloto-1`, impressão `766d89973b4ba692`).
- [x] Testes (`tests/test_torre_catalogo.py`, 22 casos).
- [ ] Verificação (testes da vizinhança, ruff, catraca) e RESUMO.md.
