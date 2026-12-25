# Exceções registradas do `static/admin.css`

Fatia F3 do resíduo do painel `/admin` (cartão 119). Segue o molde do `excecoes-rankings.md`. Desenho
não se migra: ele se classifica e se registra aqui como exceção intencional, junto com o motivo. Este
registro não autoriza copiar o valor pra outro lugar (Padrão anti-IA, §6).

Os dois registros abaixo valem:

1. **Este documento**: a lista completa por grupo, com a função, a contagem, os seletores e o motivo.
2. **O override da trava**: o bloco `excecoesAdmin` de `scripts/anti-ia/stylelint-tokens.config.cjs`,
   aplicado só a `**/admin.css`. Cada bloco de lá aponta pra uma seção daqui. A exceção é **um valor
   nomeado por propriedade**: qualquer valor fora da lista continua acusando, inclusive numa propriedade
   vizinha (ver "Controle negativo").

## Como as contagens foram medidas

- **Partida** (main `e8761f38`): **13 achados** no stylelint da casa, rodado sobre o fonte
  `static/admin.css`: padding 3 · margin 3 · margin-bottom 1 · gap 1 · border-radius 4 · font-size 1.
- **Pedaço**: o plugin acusa só o 1º valor fora do token em cada declaração. Conferi à mão os outros
  pedaços das 13 declarações: todos são token, `0` ou repetem o mesmo valor (`4px 4px 0 0`). Depois do
  override, o stylelint dá 0, e não apareceu nenhum pedaço novo.
- **Migração: nenhuma.** Nenhum token tem o mesmo valor computado no mesmo domínio. Dois tokens coincidem
  só no número, e nenhum dos dois serve:
  - `--fs-xl` vale 1,25rem, mas é da escala de **fonte**, e o 1,25rem do § A3 é margem.
  - `--toque-fino` vale 3rem, mas é a **medida de alvo de toque** (zoom do mapa, steppers), e o 3rem
    do § A1 é respiro.

  Usar esses tokens pra espaço amarraria o painel a uma escala que não é a dele. Por isso, o
  `admin.css` **não muda nenhum byte**, e o pin `admin.css?v=2` continua o mesmo.

## Grupos que o stylelint acusa (override da trava, § A1–A7)

| § | Grupo | Pedaços | Declarações | Valores nomeados |
|---|---|---:|---:|---|
| A1 | respiro acima da escala | 2 | 2 | `padding` `2rem` `3rem` |
| A2 | sobreposição funcional | 1 | 1 | `margin-bottom` `-1px` |
| A3 | 1,25rem de componente (com dono) | 1 | 1 | `margin` `1.25rem` |
| A4 | fio de desenho | 4 | 4 | `margin` `0.1rem`, `padding` `0.05rem`, `gap` `2px` |
| A5 | raio de desenho fora do `--raio` | 3 | 3 | `border-radius` `999px` `0.3rem` `4px` |
| A6 | círculo | 1 | 1 | `border-radius` `50%` |
| A7 | valor em `em` | 1 | 1 | `font-size` `0.8em` |
| | **total no override** | **13** | **13** | |

### A1 · respiro acima da escala

- **Seletores:** `body.admin` (`padding: 0 var(--espaco-amplo) 2rem`, o pé da página do painel) e
  `.admin .restrito` (`padding: 3rem 0`, o respiro da tela de acesso restrito).
- **Motivo:** os dois valores passam do maior passo da escala (`--espaco-largo`, 1,5rem). O Padrão §1
  trata espaço acima de 1,5rem como exceção. Descer até `--espaco-largo` tiraria 8px e 24px, bem acima do
  teto de 1,6px.

### A2 · sobreposição funcional

- **Seletor:** `.admin .abas button` (`margin-bottom: -1px`).
- **Motivo:** a aba desce 1px sobre o filete da faixa de abas. Junto com o `border-bottom` da aba
  selecionada, que tem a cor do papel, isso "abre" a aba na borda. O valor é mecânico, igual à espessura
  do filete, e não é um passo de espaçamento.

### A3 · 1,25rem de componente (com dono)

- **Seletor:** `.admin .subtitulo-painel` (`margin: 1.25rem 0 var(--espaco-minimo)`, linha 13).
- **Motivo:** 20px fica a 4px de `--espaco-amplo` e também de `--espaco-largo`, então não há passo a
  ≤1,6px. É o mesmo caso do § R2 do rankings e do § B3 da gravura, e fica com dono até a mesa decidir.
- **Observação (sem ação nesta fatia):** a linha 139 repete o seletor `.admin .subtitulo-painel`, com a
  mesma especificidade, e declara `margin: var(--espaco-amplo) 0 var(--espaco-minimo)`. Como vem depois,
  é ela que vale, e o 1,25rem da linha 13 **não é aplicado** na tela. Para tirar o valor, basta apagar
  a declaração morta, sem mudança visual. Isso foi deixado pra mesa decidir, porque a fatia proíbe
  qualquer troca além de migração exata.

### A4 · fio de desenho

- **Seletores:** `.admin .ficha-lista li` e `.admin .lista-alertas li` (`margin: 0.1rem 0`),
  `.selo-pro` (`padding: 0.05rem var(--espaco-grupo)`) e `.admin .grafico-reservas, .admin .grafico-eixo`
  (`gap: 2px`, o fio entre as colunas do gráfico e os rótulos do eixo).
- **Motivo:** os valores ficam abaixo do menor passo (`--espaco-minimo`, 4px). Subir até ele muda 2,4px
  ou mais, acima do teto de 1,6px. Nas listas, o valor soma em cada item, e no gráfico de 14 colunas
  estreitaria todas as barras. É o mesmo idioma do § R1 do rankings.

### A5 · raio de desenho fora do `--raio`

- **Seletores:** `.admin .novos-qtd` (`border-radius: 999px`, a pílula do contador de novos),
  `.admin input[type="checkbox"]` (`border-radius: 0.3rem`, 4,8px no canto da caixa de 1,25rem) e
  `.admin .grafico-reservas .barra` (`border-radius: 4px 4px 0 0`, o topo da barra).
- **Motivo:** o único token de raio é `--raio`, de 8px (`--botao-raio` e `--cartao-raio` apontam pra ele),
  e nenhum desses valores é 8px. Com 8px, a caixa de marcar de 20px ficaria quase redonda e a barra
  estreita ganharia uma ponta de bala. A pílula do contador é proposital: o 999px garante a forma
  qualquer que seja a largura do número. Todos são desenho do componente, não o raio do padrão.

### A6 · círculo

- **Seletor:** `.admin span.status::before`, a bolinha de status online/offline da conta.
- **Motivo:** `border-radius: 50%` é a exceção de círculo do Padrão §1, como no § R6 do rankings.

### A7 · valor em `em`

- **Seletor:** `.admin .novos-qtd` (`font-size: 0.8em`).
- **Motivo:** o Padrão §1 trata valores em `em` como exceção, com o mesmo precedente do `0.85em` do
  `styles.css`. O número do contador acompanha o texto do botão ou da aba onde está. Um passo `--fs-*`
  em rem quebraria essa relação.

## Controle negativo

Este teste prova que o override não afrouxou a régua. Copiei o `static/admin.css` para um diretório
temporário, com o mesmo nome `admin.css` pra casar o override, e acrescentei 13 declarações com valores
**parecidos, mas não nomeados**, ou com valores nomeados **em outra propriedade**. Depois rodei o
stylelint da casa. Nada disso foi commitado.

| Declaração de prova | Resultado |
|---|---|
| `padding: 2.5rem 0` | acusa |
| `margin-bottom: -2px` | acusa |
| `margin: 1.3rem 0` | acusa |
| `margin: 0.12rem 0` | acusa |
| `gap: 3px` | acusa |
| `border-radius: 998px` | acusa |
| `border-radius: 5px` | acusa |
| `border-radius: 40%` | acusa |
| `font-size: 0.85em` | acusa |
| `margin-top: 2rem` (valor do § A1 em outra propriedade) | acusa |
| `padding: 1.25rem` (valor do § A3 em outra propriedade) | acusa |
| `row-gap: 2px` (valor do § A4 em outra propriedade) | acusa |
| `border-top-left-radius: 999px` (valor do § A5 em outra propriedade) | acusa |

O resultado foi **13 de 13 acusados**, e as 139 linhas originais deram 0. A exceção vale só pro
`admin.css` e só pros valores nomeados, cada um na sua propriedade.
