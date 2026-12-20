# UX de Aventuras: tela sem redundância e missão fácil de achar

Origem: auditoria dos prints do Erick (19/12, 23:07) e a exigência das 23:11: "Eu quero essa tela de aventura toda
ajustada e responsiva. Zero redundância e fácil pro jogador achar as missão." Só tela: nenhuma regra, rota, cota ou
narração muda.

## Passos

- [x] Um bloco por missão escolhida, colado no cartão: objetivo, detalhes, mapa, dificuldade, "Preparar e iniciar"
- [x] Caixas-resumo do topo fora; a contagem vai para o título de cada seção
- [x] "Detalhes" sempre no pé do cartão, nunca sobre a arte
- [x] Busca por nome e filtro por rank em Missões, Sagas e Campanhas
- [x] Mapa sem contador nem rótulo por cima da arte
- [x] "Licença SRD" fora de Aventuras
- [x] Um aviso da Prova por tela (eram três)
- [x] Validação em 360×640, 412×892 e 1366×768; testes e catraca

## Decisões

- As três caixas do topo saíram inteiras, com o filtro por porta que elas faziam. O que elas filtravam virou o campo "tipo"
  (missões ou contratos) na busca de Missões; Sagas e Campanhas são seções próprias na mesma página.
- No computador, "Ver mais N" e "Ver N bloqueadas" viraram um "Ver todas (N)", igual nas três seções; os chips de rank
  viraram o filtro do topo, que agora existe também no celular.
- "Detalhes" da missão fica sozinho no pé do cartão: o "Jogar" dela é o "Preparar e iniciar" do bloco. Pôr os dois no cartão
  repetiria o botão, que era a falha número 1 da auditoria.
- A busca e o estilo novo moram em `static/aventuras.js`, que só baixa ao abrir Aventuras: a primeira tela ficou mais leve.
- `static/gravura.css` tinha dois blocos de declarações sem seletor, que anulavam a regra seguinte. Saíram, porque passariam
  a anular a largura dos seletores do Treino. Há outro igual em "LOJA POR SEÇÕES", fora do escopo.
