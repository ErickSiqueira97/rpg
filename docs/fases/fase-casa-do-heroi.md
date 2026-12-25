# Fase — Casa do Herói (Cartão 120, Missão 33 da Astra)

Branch `caju/cartao120-casa-heroi`, cadeira Sasa. Fonte de desenho: `missao33-astra-casa-do-heroi.md`
(decisões D-33.01–08 do Erick, todas aprovadas em 23/12/2026). Onde o desenho fala, ele manda.

## Escopo da v1

- 4 camadas por Runas: Barraco (grátis, presente da Guilda ao concluir a 1ª missão) → Casa de Pedra 4.000 →
  Salão do Herói 8.000 → Mansão de Herói 12.000. Só a próxima camada, validada no servidor.
- 5 cômodos com 2 níveis cada, desbloqueio por camada (Troféus desde o Barraco; Galeria e Estandarte desde a
  Casa de Pedra; Jardim e Oficina desde o Salão). Soma dos cômodos: 8.000.
- Teto da frente: 32.000 Runas (24.000 camadas + 8.000 cômodos), conferido por teste.
- Vagas de bestas adestradas no Jardim pela camada: Barraco 0, Casa de Pedra 1, Salão 2, Mansão 3. A Mansão
  não dá 4ª vaga. Besta acima do rank do herói não é adestrada (adendo do Erick).
- Visita opt-in (vem fechada), só leitura, sem saldo, inventário nem ficha.
- Troféus: só o já conquistado no Bestiário e na Torre.
- Sem Respeito, sem ponto de ranking, sem Diamante, sem efeito na ficha (prestígio puro).

## Arquivos (plano)

- `app/casa.py` — regras puras (camadas, cômodos, vagas, teto) e a persistência (tabela `casa_heroi`, migração
  versionada `casa_v1` aplicada na instalação da rota, sem editar `app/db.py`).
- `app/rotas_casa.py` — rotas `/api/casa/...`; registro de uma linha em `app/factory.py`.
- `static/casa.js` + `static/casa.css` — a tela (carregada sob demanda a partir do botão Casa no hub).
- `static/index.html` — só a tag do script (uma linha).
- `tests/test_casa_heroi.py` — testes focados.

## Divergências e decisões (nomeadas)

1. **Cômodos +8.000 cada × 8.000 no total.** O brief da mesa diz "+8.000 Runas cada"; o desenho diz 8.000 no
   total (Troféus 2.000, Galeria 1.500, Estandarte 1.000, Jardim 1.500, Oficina 2.000, em 2 níveis). Só o
   desenho fecha o teto de 32.000, então segue o desenho.
2. **Não existe sistema de bestas adestradas** no código (nem no `origin/main` de 25/12). A casa entrega as
   vagas e o abrigo no Jardim; "adestrada" ficou provisoriamente = criatura **estudada** no Bestiário da conta
   (etapa 3) com rank ≤ rank do herói. Trocar essa regra é mudar uma função (`bestas_adestraveis`).
3. **Jardim × vagas.** O desenho libera o cômodo Jardim no Salão; a regra do Erick dá 1 vaga já na Casa de
   Pedra. A vaga vem da camada (regra do Erick, posterior); o Jardim existe como lugar das bestas desde a 1ª
   vaga, e a compra do cômodo só melhora o visual (níveis 1 e 2).
4. **"Armas evoluídas"** não existem como sistema: a Oficina exibe as armas acima de comum que o herói tem
   (equipadas ou na mochila), sem desequipar nem duplicar.
5. **"1ª missão da Guilda"** = primeira missão concluída pelo herói (`objetivoStatus = concluida`).
6. **Fora da v1** (tocariam arquivos de outras frentes): selo de camada no ranking e marcos de casas abertas no
   mapa da Guilda. A casa já guarda o que eles precisam (camada e visita aberta).
7. A "Casa" antiga da loja (100 Runas, o baú) continua como está: é item da mochila, não a Casa do Herói.
8. A branch nasceu 260 commits atrás do `origin/main`; avançada (fast-forward) antes de codar, porque o
   `docs/padrao-anti-ia.md` e a Torre só existem lá.

## Checkpoint

- [x] Fontes lidas; branch avançada para `origin/main` (cf8b17a1).
- [x] Regras + persistência (`app/casa.py`), com degrau esperado (`de`) contra clique duplo.
- [x] Rotas (`app/rotas_casa.py`) + registro de 2 linhas em `app/factory.py`.
- [x] Testes focados (`tests/test_casa_heroi.py`, 11 verdes).
- [ ] Tela.
- [ ] Gates (pytest focado + vizinhança, ruff, catraca).
- [ ] Resumo final.
