# UX: caixas vazias na barra e Início × título no computador

Origem: ordem do Erick (21/12, 23:08) "coloca alguém nas correções de ux que eu mencionei". Fecha os dois itens dos
prints dele que a frente da tela da missão (#374/#378) não reproduziu — item 10 (caixa vazia ao lado das moedas) e
item 4 (Início por cima do título no computador) — e varre a classe "caixa/slot vazio" nas telas principais.
Entraram depois, na mesma frente e na mesma classe: a faixa sob as abas de Rankings e o excesso de linhas
divisórias (21/12 23:17/23:54) e a licença SRD no canto inferior direito (21/12 23:59).
Só tela: nenhuma regra, rota, cota ou narração muda.

Base: `main` `b72d956` (#374).

## Passos

- [x] Doc da fase e PR aberto antes de codar (#381)
- [x] Servidor de teste e semente (conta grátis, conta Pro via `pro_ate`, herói, missão)
- [x] Item 1 — reproduzir o estado sem teto em saguão, Aventuras, Rankings, Ficha e missão; achar o vazio
- [x] Item 2 — Início × título: zoom 110/125/150 %, janelas 800/900/1024/1100 px, título longo, cache limpo
- [x] Item 3 — sonda `scripts/ux/checar-caixas-vazias.mjs` nas telas × 360×640, 412×892, 1366×768; veredito por achado
- [x] Item 4 — faixa sob as abas de Rankings + varredura de linhas divisórias
- [x] Item 5 — verificação da faixa do evento de Grimdale (leitura; a correção é o #372)
- [x] Item 6 — licença SRD fixa no canto inferior direito
- [x] Correções dos defeitos achados
- [x] Verificação: checadores verdes, pytest focado, ruff/catraca (sem Python tocado)
- [ ] Corpo do PR, fila de publicação, checkpoint final

## Vereditos por item (medido, não estimado)

- **Item 1 — a caixa vazia ao lado das moedas: NÃO reproduz no código atual.** A sonda
  (`checar-caixas-vazias.mjs`, contas grátis e Pro, 3 tamanhos × 2 temas, Heróis, Ficha,
  Aventuras, Duelos, Amigos, Rankings ×6, Loja ×7, missão) mediu 701 verificações OK e
  nenhuma caixa vazia; o chip de turnos da conta Pro mostra "∞" em todas as telas em que
  aparece (na missão ele nem é exibido). A causa provável do print era o defeito que o
  #383 (moedas do topo no computador) corrige — os chips somiam no desktop porque o HUD
  montava antes das preferências; o #383 está na fila pra mergear ANTES deste PR
  (coordenação registrada na fila). O checador fica no repo como guarda de regressão.
  Lacuna nomeada: o saguão da mesa (grupo) não foi medido — a semente do checador não
  alcança o rank E que a campanha de grupo pede; a barra é o mesmo componente medido
  nas outras 9 telas.
- **Item 2 — Início × título: NÃO reproduz em nenhuma condição.** Sonda própria
  (`medir-inicio-titulo.mjs`): larguras 800–1920 px × zooms 100/110/125/150%, com o
  título mais longo do jogo forçado — onde a tela mediu, a folga entre o fim do botão
  Início e o começo do título é de exatos 8 px, sem cruzamento (17 de 24 combinações
  medidas; nas outras 7 a missão não abriu a tempo na VM carregada). Somada à varredura
  700–1920 px do #378, a explicação que resta é o cache do navegador dele com o CSS
  anterior ao #378; a correção daquele PR já está na main.
- **Item 3 — varredura da classe:** nenhum outro slot/caixa vazia nas telas varridas.
  Os únicos elementos "vazios" achados são intencionais (amostra de cor da legenda do
  mapa, registrada na lista do checador).
- **Item 4 — Rankings:** a faixa sob as abas era a `border-bottom` da regra genérica
  `.gravura [role="tablist"]` (gravura.css) aplicada ao `.rk-abas` — no painel, o
  `--filete` é o violeta #4f3a78, então a linha lia como faixa costurada entre as
  pílulas e os recortes. Removida com escopo (`#tela-rankings .rk-abas { border-bottom: 0 }`).
  Varredura de linhas no painel (sonda `medir-linhas-rankings.mjs`): o resto são
  bordas dos próprios componentes (cartão "Minha posição", pílulas, linhas da lista) —
  ficam. Nas outras telas principais (Aventuras, Heróis, Duelos, Amigos), a mesma
  sonda só achou bordas de componentes (cartões, formulários, campos) — nenhuma
  divisória costurada entre blocos; a linha no vão antes do rodapé era o rodapé da
  licença em fluxo, que o item 6 tira do fluxo.
- **Item 5 — faixa do evento de Grimdale:** verificação por leitura — a faixa é UM
  elemento só (`#evento-chamada`, dentro do `#lobby`, acima dos painéis), por isso
  aparecia em Aventuras, Heróis, Rankings, Duelos e Amigos nos prints. O #372 remove
  o elemento e o CSS e religa o evento ao sino: cobre TODAS as telas. Nenhum PR de
  extensão é necessário; a faixa morre quando o #372 mergear.
- **Item 6 — licença SRD:** o rodapé saiu do fluxo (`body > footer` fixo no canto
  inferior direito; no celular, acima da barra de navegação, na mesma medida de
  4.6rem que o rodapé em fluxo reservava — a reserva de rolagem passou pro `#lobby`).
  Aberto, o texto legal sobe numa cartela flutuante sobre a tela; o destino e o texto
  são os mesmos. Na tela da missão o link some (o canto é da caixa de ação e do botão
  Agir — mostrar ali cobriria o botão). As cópias locais dentro dos diálogos da Loja
  e do Bestiário ficam: com um diálogo modal aberto, o link fixo da página fica
  inalcançável atrás do véu — são o mesmo componente, não um remendo por tela.
  Sonda `medir-licenca.mjs`: tudo certo nos 3 tamanhos (posição, painel aberto dentro
  da tela, destino idêntico, ausência na missão). Um defeito achado e corrigido no
  caminho: a cartela aberta vazava 11 px pra fora da esquerda no 360 (faltava
  `box-sizing: border-box`).
