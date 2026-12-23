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
- [ ] 1. Licença SRD da Loja abraça o texto.
- [ ] 2. Nome do visual no topo, dentro da prévia; sem fileira de título embaixo.
- [ ] 3. Espaço vazio aproveitado (prévia ocupa o cartão).
- [ ] 4. Filtros numa régua integrada.
- [ ] 5. Moldura da carta maior.
- [ ] 6. Checadores (360×640, 412×892, 1366×768), testes focados, ruff, catraca; capturas DEPOIS.

## Itens

(preenchido a cada passo)
