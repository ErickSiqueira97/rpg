# Fase: QA do Erick — mesa/tabuleiro e botões (cartão 74 do Painel)

Branch `caju/mesa-tabuleiro-qa` (worktree `rpg-mesa-tabuleiro`, conta 3), base `ssh/main` 717faa5.
Origem: chamada do Erick de 22/12 (23:42–23:46), registrada em `ajustes-registrados.md` (seções da "pedra única",
correção "é a MESA / o TABULEIRO" e acréscimo da moldura de carta). Sem push nem PR: a mesa publica.

## Divergência do plano (nomeada aqui e no corpo do PR)

O despacho fala da "mesa/tabuleiro da **tela de missão**". Conferido no jogo, os 5 itens descrevem a
**Loja → aba Visuais** (a "área de visuais" do ditado), não a mesa de dados da missão:

- "pedra única" é a transcrição de **Pedra Rúnica**, o primeiro tabuleiro da grade de Visuais, com o nome numa
  fileira inteira embaixo da prévia;
- "moldura de carta" é o filtro **Moldura da carta** da mesma aba, cuja prévia é um retrato pequeno no meio de um
  cartão quadrado (o "espaço vazio ao lado");
- "animação" é o filtro **Animação** (dado pequeno no meio do quadrado);
- a "Licença SRD fixa embaixo" é o `#credito-srd-loja`, preso no pé da janela da Loja com a linha em 100%;
- os "botões espalhados" são os 8 filtros redondos (Tabuleiro, Dados, Animação, Efeito ao parar, Moldura da carta,
  Selo de pronto, Marcador no mapa, Conjuntos), em 4 fileiras no celular;
- "padrão dos componentes Reais" é o cartão da aba Diamantes (plano em R$): título e preço no topo, dentro do cartão.

Na missão solo a licença nem aparece (`body:has(#jogo:not([hidden])) > footer { display: none; }`) e a mesa de dados
já tem o título em cima. Por isso a frente mexe só na Loja → Visuais. O dado (3D e 2D) e a lógica de rolagem não
foram tocados.

## Checkpoint

- [x] 0. Leitura do registro, do mapa do que falta e das telas; capturas ANTES (`tmp-testes/mt/antes/`).
- [x] 1. Licença SRD da Loja abraça o texto — commit da7b3c6.
- [x] 2. Nome do visual no topo, dentro da prévia; sem fileira de título embaixo — da7b3c6.
- [x] 3. Espaço vazio aproveitado (prévia ocupa o cartão) — da7b3c6.
- [x] 4. Filtros numa régua integrada — da7b3c6.
- [x] 5. Moldura da carta maior — da7b3c6.
- [x] 6. Checador novo no CI, asserção antiga ajustada, teste de arquivo — 5793b52.
- [x] 7. Verificação local (abaixo) e item marcado em `docs/mapa-do-que-falta.md` (seção 5b).

Fica para a mesa: push, PR (trocar a branch pelo número do PR no mapa) e o CI 16/16.

## Itens

Tudo em `static/ux.css`, num bloco só no fim do arquivo ("Cartão 74"), com seletores por id porque o `mesa.css`
chega por último. Nenhum JS mudou; o dado, a rolagem e a prévia "Rolar para testar" ficaram como estavam.

1. **Licença SRD.** `#credito-srd-loja` continua no pé da janela da Loja, com o mesmo texto e o mesmo sublinhado, mas
   a linha deixou de ir de lado a lado: `width: fit-content` no `details` e no `summary`. Em 360 px foi de 328 para
   196 px (~55% da janela); o toque segue chegando nela.
2. **Tabuleiro sem fileira de título.** O nome (`.loja-cartao-nome`) sobe para o topo da prévia, centrado, numa
   etiqueta de papel (elemento folha, como o preço); o preço desce para o pé da prévia. O cartão termina onde a prévia
   termina: a fileira de baixo sumiu em todos os tipos (Tabuleiro, Dados, Animação, Efeito, Moldura, Selo, Marcador).
   O padrão é o do título dos cartões em R$ da aba Diamantes (título no topo, dentro do cartão).
3. **Espaço vazio.** A prévia virou carta 4:5 no celular (a altura que antes ia para a fileira do nome agora é da
   prévia) e o que não tem superfície própria cresce até o miolo: o dado da Animação foi de 5,6 rem fixo para até
   6,5 rem/75% da largura; moldura, lacre e marcador ocupam a área entre o nome e o preço. No computador o cartão volta
   a ser quadrado (sobra largura; 4:5 deixaria só uma fileira na tela de 768 px).
4. **Régua.** Os 8 tipos saíram das pílulas soltas (4 fileiras, 198 px em 360) para uma régua só: grade de 4 colunas
   no celular (2 fileiras, 88 px) e uma fileira de 8 no computador (44 px). A régua não tem caixa nem fundo (Regra 10);
   cada tipo é o elemento folha, com filete embaixo e entre eles, e o escolhido em carmim com a barra de 3 px.
   Todos com 44 px de toque, inteiros e sem nada por cima. Não houve "⋯": os 8 cabem à vista, e a regra da casa
   é informação completa de uma vez. A ação primária (Comprar/Usar) segue na folha do item, como já era.
5. **Moldura da carta maior.** O retrato da moldura ocupa a área absoluta entre o nome e o pé do cartão: de 40% da
   altura do cartão (78 px) para 61% em 360×640, 67% em 412×892 e 71% em 1366×768.

### Arquivos tocados

- `static/ux.css` (bloco do cartão 74) e o cache-bust `ux.css?v=19 → v=20` em `static/index.html` e
  `static/changelog.html`.
- `scripts/ux/checar-loja-visuais.mjs` (novo) e o passo "Loja → Visuais" no job de telas do `.github/workflows/ci.yml`.
- `scripts/ux/checar-ux5-listagens.mjs`: a asserção "prévia quadrada" mediu o layout antigo; agora espera 4:5 no
  celular e quadrada no computador. Mesmo espírito: prévia de proporção fixa, igual em todos os cartões.
- `tests/test_loja_visuais_regua.py` (novo).
- `docs/mapa-do-que-falta.md` (item marcado na seção 5b).

## Verificação (local, servidor próprio na porta 8791, banco `/tmp/rpg-ux-mt/rpg.sqlite`, modo falso)

- `checar-loja-visuais.mjs` (novo): **37/37 OK** (rc 0, rodado de novo no HEAD final) em 360×640, 412×892 e 1366×768. Rodado contra o CSS da base
  717faa5, reprova todos os itens (régua de 4 fileiras/198 px, licença 328 de 360 px, nome fora da prévia, prévia
  1.00, moldura 40%): o checador mede de verdade o que mudou.
- `checar-ci.mjs` (com axe): **239 OK**, "Tudo certo" (o AVISO de `docs/acessibilidade.json` é anterior e igual na base).
- `medir-licenca.mjs`: **118 OK**, rc 0 (a Loja tem o próprio crédito e o link do rodapé não aparece por cima).
- `checar-mesa-topo.mjs`: **117 OK**, rc 0 (a mesa em grupo e o rodapé dela não mudaram).
- `checar-ux5-listagens`, `checar-ux5-visual`, `checar-secundarias`, `checar-ux5-bugs` (fora do CI): falham **iguais
  na base 717faa5 e nesta branch** (Bestiário, Técnicas, Mestres, Duelos, hub, aparência em 1920), e quebram antes de
  chegar na Loja. Pré-existente, não é desta frente; nas linhas de Loja que chegam a rodar (1920×1000) está tudo OK.
- `pytest`: 392 testes dos arquivos que leem `ux.css`, o peso da primeira tela, a Loja e o SRD — todos passam.
- `ruff check .` limpo; `python scripts/catraca.py` rc 0.

### Capturas (fora do repositório, em `~/workspace/orquestracao-claude/tmp-testes/mt/`)

- ANTES: `antes/loja-<tipo>-<vista>.png` (e `-fim.png` rolado até o fim), `antes/loja-diamantes-*.png`.
- DEPOIS: `depois/loja-<tipo>-<vista>.png`, e as do checador em `loja-visuais/{tabuleiro,moldura}-<vista>.png`.
