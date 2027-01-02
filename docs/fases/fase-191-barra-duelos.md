# Fase — Cartão 191: a barra fixa corta os Duelos e o fim da narração

Falha da QA (Sol), desktop 1920×959: com os Duelos expandidos, a barra fixa do rodapé cobre o fim do
conteúdo expandido e o fim da narração; o "Jogar ranqueada" fica abaixo da dobra, fora da rolagem.

Escopo fechado: só o respiro inferior do conteúdo rolável de Duelos, reaproveitando o padrão que as
outras telas já usam com a mesma barra. Nada muda nas outras telas.

## Checkpoint

- [x] PR aberto com este documento (#680).
- [x] Reproduzir na main (72ab226f) com servidor falso próprio: **não reproduz**.
- [ ] ~~Correção mínima~~: não há o que corrigir no código da main. Fica parado aguardando o Caju (ver abaixo).

## O que foi medido (main 72ab226f, servidor falso, conta nova com herói, liga ativa)

Rolando até o fim, com cada modo de Duelos (Ranqueada, Treino, Desafiar) **expandido**:

| Tela | Barra de baixo fixa? | Folga do último elemento de Duelos até a barra/fim da janela |
| --- | --- | --- |
| 360×640 | sim (`.lobby-nav`) | 140 px livres |
| 412×892 | sim | 139–140 px livres |
| 1366×768 | não (a nav fica presa no **topo**) | 30 px livres |
| 1920×959 | não | 30 px livres |

- Tela do duelo (Treino com turnos jogados), 1920×959, 412×892 e 360×640: nenhum elemento `fixed`/`sticky`
  no rodapé; narração, ação e "Render-se"/"Sair do treino" alcançáveis pela rolagem.
- Rankings 1920×959: "Jogar ranqueada" (`.rk-minha`, dentro do `.rk-lado` sticky no topo) visível em
  top=682 px; a âncora "Sua linha" (`.rk-ancora`) não o cobre.

O padrão que as outras telas usam com a barra (o token `--respiro-barra-fixa` do #616, em `static/ux.css`)
já vale para `#lobby` inteiro no celular, inclusive Duelos. No desktop a barra não é fixa, então não há
o que compensar.

## Hipóteses para o relato da QA (não confirmadas)

1. Produção atrás da main (o #616, que pôs o respiro único, entrou em 27/12). Conferir o commit no ar.
2. O único elemento **fixo no rodapé** que existe no desktop é o aviso do termo (`#termo-aviso`,
   `static/termo.js`): aparece quando a conta adia o aceite e fica centralizado embaixo, sem reservar espaço.
   Se a conta da Sol estava com o termo pendente, é ele que cobre o fim da narração (texto centralizado).
3. Janela do navegador estreita (≤ 640 px CSS) apesar da tela 1920×959.

Para seguir: print da Sol (com a URL e a largura da janela) ou o commit em produção.
