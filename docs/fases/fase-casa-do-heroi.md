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

## Arquivos (entregue)

Criados:
- `app/casa.py` — regras puras (camadas, cômodos, vagas, teto) e persistência (tabela `casa_heroi`, migração
  versionada `casa_v1` no `schema_migrations`, aplicada quando a rota é instalada; `app/db.py` intocado).
- `app/rotas_casa.py` — `GET /api/casa/{id}`, `POST /api/casa/{id}/melhorar` (`alvo`, `comodo`, `de`),
  `POST /api/casa/{id}/visita` (`aberta`), `POST /api/casa/{id}/jardim` (`besta`, `acao`),
  `GET /api/casa/visita/{id}` (só leitura).
- `static/casa-entrada.js` — 276 B (gzip) na primeira tela: liga o botão e carrega a tela no primeiro uso.
- `static/casa.js` + `static/casa.css` — a tela (sob demanda, fora da primeira tela).
- `tests/test_casa_heroi.py` — 11 testes focados.

Editados (mínimo):
- `app/factory.py` — 2 linhas (import + `rotas_casa.instalar`).
- `static/index.html` — 2 linhas (botão Casa na barra do hub + tag do `casa-entrada.js`).
- `static/gravura.css` — 2 linhas: abaixo de 24rem, os 4 botões da barra com o ícone em cima do rótulo (ver divergência 9).
- `scripts/ux/checar-herois-tecnicas.mjs` — a barra do herói passa a ser Inventário, Técnicas, Casa e Ficha (correção do #568).
- `static/perfis.js` — 1 linha: a porta "Visitar …" no perfil público do herói quando a casa está aberta.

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
9. **Barra do hub em 360.** Com 4 itens (Inventário, Técnicas, Casa, Ficha), "Inventário" cortava em 360 px.
   Primeira versão (fe759377): Casa e Ficha só com ícone de 44 px e as abas com a largura. O CI (painéis) reprovou:
   a barra ficava assimétrica (±65 px entre os botões), contra a regra da barra de botões de mesmo peso.
   Correção (#568): abaixo de 24rem os 4 botões seguem com a mesma largura, com o ícone em cima do rótulo em
   `--fs-sm` (o mesmo arranjo das abas da Loja no celular); nenhum rótulo corta. Em 412 e no desktop, nada muda. O layout da barra mora no `ux.css` (frente Anime.js):
   a regra nova ficou no `gravura.css`, com especificidade acima da do `ux.css`, sem tocar nele.
10. **Anti-clique-duplo em duas camadas:** chave fixa por degrau na carteira (o mesmo degrau nunca cobra duas
    vezes) e `de` (o degrau que a tela mostrava): o 2º clique encontra a casa já mudada e recebe 409, em vez de
    comprar o degrau seguinte.
11. **Galeria:** o título vem do perfil do dono (o mesmo de `/api/perfil`); sem título, o quadro diz que espera
    um. Retrato fica no payload (`galeria.retrato`) para a arte futura.
12. O item não existe no `docs/mapa-do-que-falta.md`, então não há `[x]` para marcar.

## Checkpoint

- [x] Fontes lidas; branch avançada para `origin/main` (cf8b17a1).
- [x] Regras + persistência (`app/casa.py`), com degrau esperado (`de`) contra clique duplo.
- [x] Rotas (`app/rotas_casa.py`) + registro de 2 linhas em `app/factory.py`.
- [x] Testes focados (`tests/test_casa_heroi.py`, 11 verdes).
- [x] Tela (fachada, trilha das 4 camadas, melhoria única com confirmação, cômodos como lugares, Jardim,
      visita) — provada em 360×640, 412×892 e 1366×768 no servidor falso (porta 8790, banco próprio).
- [x] Gates verdes (ver abaixo).
- [x] Resumo final.

## Gates (25/12/2026)

- `pytest tests/test_casa_heroi.py` — 11 passed.
- Vizinhança: `test_casa_heroi, test_peso_do_front, test_csp_estilo, test_design_d1, test_design_d2,
  test_design_d3, test_novato_fluxo_2, test_ux5_redundancias, test_saldo_moeda, test_saguao, test_cidade,
  test_economia, test_bestiario, test_loja, test_paleta_fixa` — **126 passed**.
- `ruff check` nos arquivos Python tocados — limpo.
- `python scripts/catraca.py` — limpo (o "1 item melhorou" vem da main; não gravei para não mexer no
  `docs/catraca.json` compartilhado).
- Stylelint de tokens (`scripts/anti-ia/stylelint-tokens.config.cjs`): `casa.css` zero; `gravura.css` só com o
  erro que já existia (`fill: #4a4238` da `.banner-nevoa`, pendência nomeada da frente anti-spoiler).
- Primeira tela: **239,97 KB de 240** (sobrava ~0,4 KB; a casa usou ~0,4). Folga quase zero para a próxima frente.
- Capturas (fora do repo): `tmp-cartao120/provas/` — `casa-dono-*`, `casa-dono-fim-*`, `casa-visita-*`,
  `hub-*` nas 3 telas. Sem rolagem horizontal, sem erro de JS, sem caixa dentro de caixa, diálogo simétrico.
- Não roda localmente: PostgreSQL (a migração segue o mesmo caminho da `torre_v1`); fica com o CI.

## Correção do PR #568 (26/12/2026)

- [x] Causa 1: `checar-herois-tecnicas` esperava a barra antiga (`Inventário|Técnicas|Ficha`) e falhava nas 5 vistas.
      Atualizado para `Inventário|Técnicas|Casa|Ficha`, com Casa e Ficha fora do tablist. A régua de mesma
      largura (±1,5 px), mesma linha e rótulo sem corte continua a mesma.
- [x] Causa 2: no 360 a largura divergia ±65 px por defeito de layout (ícones de 44 px ao lado de abas largas).
      Corrigido no `gravura.css` (divergência 9), não no checador.
- [x] Gates: checador 108 OK / 0 falha (360, 412, 768, 1024, 1366; ±0,0 px em todas); focados + vizinhança
      101 passed; `ruff check .` limpo; `scripts/catraca.py` exit 0; trava do padrão: nenhum arquivo piorou;
      primeira tela 239,956 KB (antes 239,969).
