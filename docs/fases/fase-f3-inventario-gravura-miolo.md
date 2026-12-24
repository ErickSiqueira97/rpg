# Fase F3 — inventário de tokens: miolo de `static/gravura.css`

Mapa para codificar o miolo da folha. É só inventário: nenhum CSS, teste ou pin foi alterado.

Base: `main` em `96dfd0b` (#503), folha com 3.864 linhas. Os números de linha valem para esse commit.

## Limites do trecho

| Trecho | Linhas | De quem |
|---|---|---|
| Bloco inicial (papel, frontispício, campos, botões, atributos, colofão) | 1–392 | outra cadeira |
| **Miolo (este documento)** | **393–2581** | esta frente |
| Terço final | 2582–3864 | `codex/f3-gravura-terco-final-af2d5ac0` (#505) |

- **Começo, 393:** é o comentário "Aventura (#jogo)", o primeiro título de seção depois da folha da ficha. A última regra do vizinho fecha na 391. Assumi que o "bloco inicial" termina aí; se a outra cadeira adotou outro fim, só o B1 é afetado.
- **Fim, 2581:** é a linha em branco depois de `loja-d20-gira`. A 2582 abre "Criação: cartões de classe", e a primeira mudança do terço final é na 2583.
- Nenhuma regra ou `@media` atravessa os limites.
- **O terço final ainda não está na `main`.** Ele vive só no ramo do #505. O ramo também tem 3.864 linhas e só muda da 2583 em diante, então a numeração daqui continua valendo depois do merge.

## Resumo

- **511 declarações de espaço** (694 valores) têm passo na escala. A maior deriva por valor é de 1,6 px, e 256 valores não mudam nada.
- **50 alturas ou larguras de toque** e **10 famílias de fonte** viram token sem deriva (nas fontes, só a lista de reserva muda).
- **Tamanho de texto já está pronto:** nenhum `font-size` em rem abaixo de 2rem ficou fora de `--fs-*`, fora os `clamp()` dos títulos.
- **`--respiro` não entra em nenhuma linha do miolo.** A margem lateral da página já usa o token no `ux.css` (14 e 272). Os laterais daqui são de cartão, botão e barra, e seguem a escala.
- **Cores:** 7 valores idênticos a tokens, 10 próximos o bastante para trocar e o resto fica com motivo.

| Bloco | Linhas | Declarações de espaço | Valores | Toque | Fonte | Risco |
|---|---|---|---|---|---|---|
| B1 Aventura: topo, crônica, painel lateral | 393–523 | 22 | 29 | 0 | 0 | Médio |
| B2 Ficha do personagem (gaveta) | 525–610 | 12 | 17 | 0 | 0 | Baixo |
| B3 Elementos comuns: status, abas, selos | 612–656 | 5 | 10 | 1 | 0 | Alto |
| B4 Login (`#auth`) | 658–678 | 7 | 9 | 0 | 0 | Baixo |
| B5 Lobby: índice, cartões, hub, treino; changelog; seletor de tinta | 680–810 | 22 | 31 | 2 | 0 | Médio |
| B6 Retrato e painel da aventura | 812–887 | 15 | 18 | 2 | 0 | Baixo |
| B7 Duelos: cartões, lista e tela | 889–970 | 29 | 42 | 0 | 0 | Alto |
| B8 Perfis (jogador e personagem) | 972–1010 | 13 | 19 | 0 | 0 | Baixo |
| B9 Padrões de componente e barra do topo | 1012–1061 | 5 | 7 | 5 | 0 | Alto |
| B10 Lobby: navegação, pendências, cartão, ranqueada; perfis no celular | 1064–1180 | 26 | 37 | 4 | 0 | Médio |
| B11 Criação em etapas | 1182–1336 | 54 | 68 | 6 | 0 | Médio |
| B12 Missão: cena, lances, consequências, sua jogada | 1338–1437 | 38 | 54 | 4 | 0 | Médio |
| B13 Duelo: placar, turno, lances, ações | 1439–1523 | 34 | 49 | 3 | 0 | Médio |
| B14 Raridades, linha de item, conjuntos, saga, feedback | 1525–1595 | 15 | 18 | 3 | 0 | Baixo |
| B15 Moldura da crônica | 1597–1619 | 1 | 2 | 0 | 0 | Alto |
| B16 Inventário: espaços, detalhes, mochila | 1622–1812 | 48 | 61 | 4 | 0 | Médio |
| B17 Loja em Runas | 1815–1903 | 21 | 28 | 5 | 0 | Médio |
| B18 Lobby como telas de jogo e barra de baixo | 1905–1969 | 13 | 16 | 1 | 0 | Alto |
| B19 Acabamento da auditoria: acesso, saga, fileira de heróis | 1972–2012 | 15 | 21 | 3 | 0 | Baixo |
| B20 Arte: boneco, medalhões, retrato | 2014–2096 | 4 | 4 | 0 | 0 | Alto |
| B21 Inventário vitruviano, medalhões escuros, moedas | 2099–2164 | 3 | 4 | 1 | 0 | Médio |
| B22 Compra de Diamantes (Pix e cartão) | 2166–2224 | 24 | 30 | 2 | 3 | Alto |
| B23 Campanha em grupo | 2226–2293 | 30 | 41 | 2 | 2 | Alto |
| B24 Cartões de história com banner | 2295–2333 | 8 | 15 | 0 | 5 | Baixo |
| B25 Auditoria de UX, lote rápido | 2335–2387 | 14 | 16 | 2 | 0 | Baixo |
| B26 HUD, inimigos e placar dos dados | 2389–2470 | 20 | 31 | 0 | 0 | Baixo |
| B27 Trilha de XP, atributos, comemoração, esqueleto | 2472–2529 | 10 | 13 | 0 | 0 | Baixo |
| B28 Medalhão como arcano, espaços livres, miniatura da Loja | 2531–2580 | 3 | 4 | 0 | 0 | Baixo |
| **Total** | 393–2581 | **511** | **694** | **50** | **10** | |

O risco considera alcance, contas acopladas e aperto no celular, não a quantidade de linhas.

## Decisões para a mesa

1. **Como ler "≤ ~2px".** Por lado, tudo cabe (máximo de 1,6 px). Somando os dois lados, 47 declarações passam de 2 px e chegam a 3,2 px. Recomendo medir por lado, como nas frentes já feitas. As 47 estão no fim deste documento.
2. **`1.25rem`, a meio caminho entre 1 e 1,5.** A Árvore e a mesa deixaram literal; o terço final usou `calc(var(--espaco-amplo) + var(--espaco-minimo))`. Adotei o `calc` porque é a mesma folha, e ele dá exatamente 1,25rem. Vale também para `1.2rem` (+0,8 px) e `1.3rem` (−0,8 px).
3. **Fundo das janelas** (`rgb(27 18 10 / 65%)`, 537 e 981). O mesmo tom está na linha 37 (bloco inicial) e no `ux.css` 1731. Recomendo deixar literal aqui e decidir os quatro juntos. Navegador mais antigo não lê variável em `::backdrop`, e o fundo sumiria.

## Regras adotadas

| Hoje (rem) | Token | Deriva por lado |
|---|---|---|
| 0,15 · 0,2 · 0,25 · 0,3 | `--espaco-minimo` (0,25) | +1,6 · +0,8 · 0 · −0,8 px |
| 0,35 · 0,4 | `--espaco-compacto` (0,375) | +0,4 · −0,4 px |
| 0,45 · 0,5 · 0,55 · 0,6 | `--espaco-grupo` (0,5) | +0,8 · 0 · −0,8 · −1,6 px |
| 0,65 · 0,7 · 0,75 · 0,8 · 0,85 | `--espaco` (0,75) | +1,6 · +0,8 · 0 · −0,8 · −1,6 px |
| 0,9 · 1 · 1,1 | `--espaco-amplo` (1) | +1,6 · 0 · −1,6 px |
| 1,2 · 1,25 · 1,3 | `calc()` de amplo + mínimo (1,25) | +0,8 · 0 · −0,8 px |
| 1,4 · 1,5 | `--espaco-largo` (1,5) | +1,6 · 0 px |

- Negativo vira `calc(-1 * var(--token))`.
- Abaixo de 0,15rem e acima de 1,5rem fica livre, como diz o comentário da escala em `styles.css`. Por isso o `1.6rem` dos botões de enviar (487, 956) fica literal.
- `--fixo-*` só tem cores. Para medidas fixas existem `--toque` (2,75rem) e `--toque-fino` (3rem).
- "Osso" é `--fixo-osso`. "Obsidiana" não existe como nome de token; os escuros equivalentes são `--fixo-breu` e `--fixo-noite`.

## Exceções conscientes

1. **Papel pautado (decisão do Erick).** A pauta é desenhada na linha 134, no bloco inicial, com passo de `1.4em`. O miolo não a redefine, mas mexe em volta dela:
   - não tocar em `line-height`, `font-size`, `padding` nem `background` de nenhum `textarea`;
   - as alturas dos campos ficam literais: 2265 (`5.5rem`) e 2278 (`4.2rem`);
   - em 478–488 só muda a margem do formulário, a do rótulo e o botão.
2. **Molduras duplas:** 442–443, 943–944, 674–675 e 1605–1607. Contorno, sombra e padding usam o mesmo número para alinhar os filetes.
3. **Filetes, contornos e sombras** em px, e as sombras em rem. Não são espaço da escala.
4. **Posições** (`top`, `left`, `right`, `bottom`, `inset`) e medidas de ícone, célula, retrato, barra e grade.
5. **`em` e `clamp()`:** losangos dos marcadores, capitular e títulos fluidos.
6. **Raios sem token igual:** `6px` (2012), `0.75rem` (2172, 2174) e `0.4rem` (2227). `50%` e `999px` são forma.
7. **Cores das Vias:** nenhuma aparece no miolo. As `color-mix()` só de `var()` ficam como estão.
8. **Cores de arte e de marca** listadas abaixo como "fica".

## Cores

ΔE é a distância CIEDE2000 até o token mais próximo. A régua do mapa (#503) aceita até 3.

| Linha | Hoje | Sugestão | ΔE | Nota |
|---|---|---|---|---|
| 2017–2018 | `#eee2c6` `#2b1d12` `#5a3f27` `#765a3d` `#8a6c4c` `#8c1c22` `#a8822a` | `--fixo-papel`, `-tinta`, `-sepia`, `-sepia-claro`, `-filete`, `-carmim`, `-ouro` | 0 | paleta fixa da arte |
| 2017–2018 | `#e4d3ae` `#4e3620` `#5e2d8c` | **fica** | 2,0 · 3,3 · 11,3 | tons da ART-BIBLE; o violeta não tem par |
| 2104 | `#1f1811`, `#110d09` | `--fixo-noite`, `--fixo-breu` | 0,9 · 0,6 | vitrine do boneco |
| 2108 | `#e6d4ad` | `--fixo-areia` | 2,6 | área grande: conferir no print; na dúvida, fica |
| 2111 | `#4a2e16` | **fica** | 5,5 | traço à pena |
| 2117 | `#171209`, `#0e0a06` | **fica** | 2,3 · 1,0 | ver a armadilha abaixo |
| 2123 | `#1d160c`, `#120d07` | `--fixo-noite`, `--fixo-breu` | 0,4 · 0,4 | hover do espaço |
| 2125 | `#a8956f` | **fica** | 8,8 | rótulo do espaço |
| 2140 | `#241a10`, `#0d0906` | `--fixo-noite`, `--fixo-breu` | 2,6 · 1,3 | disco do medalhão |
| 2157 | `#e3c873` | **fica** | 4,3 | "latão, luz" da ART-BIBLE |
| 2228 | `#5865f2` | **fica** | 9,0 | azul da marca Discord |
| 2211, 2228, 2229 | `#fff` | **fica** | – | QR e texto sobre o azul |
| 2259 | `#b3302a` | **fica** | 4,8 | reserva que não chega a valer: o mapa define `--mp-carmim` |
| 2303, 2307 | `rgb(20 12 6 / 82%)` e `/ 60%` | `color-mix(in srgb, var(--fixo-breu) N%, transparent)` | 1,5 | faixa e seta do banner |
| 2305 | `#ecdcb8` | `--fixo-pergaminho-escuro` | 2,3 | subtítulo do banner |
| 2329 | `#4a4238` | **fica** | 6,5 | texto do SVG |
| 2455 | `#f0c66b` `#5a0f12` `#8a6420` | **fica** | 4,9 · 10,2 · 2,3 | crítico do inimigo: cor de resultado, como na mesa |
| 2467 | reserva `#cfa94a` | `var(--ouro, var(--fixo-ouro))` | – | a reserva não chega a valer |
| 537, 981 | `rgb(27 18 10 / 65%)` | **fica** (decisão 3) | 2,0 | fundo de janela |
| 1057 | `rgb(20 12 4 / 25%)` | **fica** | 1,6 | sombra |
| 2139, 2154 | `rgb(255 236 190 / …)` | **fica** | 5,5 | brilho do latão |
| várias | preto e branco puros, com ou sem transparência | **fica** | – | sombra, bisel e máscara |

**Armadilha do hover (2117 e 2123).** Os dois degradês têm `--fixo-noite` e `--fixo-breu` como tokens mais próximos. Se ambos migrarem, o espaço do boneco perde o efeito de passar o mouse. Por isso só a 2123 migra.

## Inventário por bloco

Como ler: **p** é padding, **m** é margin e **g** é gap; `427p` é o padding da linha 427. Um `×2` indica o valor duas vezes na mesma declaração. A deriva é por lado.

"Sem efeito na tela hoje" lista declarações que outra regra de mesmo seletor vence. Migram igual, mas não servem para conferir o resultado no navegador. A lista cobre só o que deu para comparar seletor a seletor.

### B1. Aventura: topo, crônica, painel lateral (linhas 393–523)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,25 | `--espaco-minimo` | 0 | 402g |
| 0,3 | `--espaco-minimo` | −0,8 px | 427p, 515m |
| 0,4 | `--espaco-compacto` | −0,4 px | 503p, 512m, 517p |
| 0,5 | `--espaco-grupo` | 0 | 402g, 479m, 499p |
| 0,55 | `--espaco-grupo` | −0,8 px | 487p |
| 0,6 | `--espaco-grupo` | −1,6 px | 403p, 427p, 511p, 519p |
| 0,7 | `--espaco` | +0,8 px | 474p |
| 0,75 | `--espaco` | 0 | 478m, 503p, 519m |
| 0,8 | `--espaco` | −0,8 px | 463p |
| 0,85 | `--espaco` | −1,6 px | 474p |
| 0,9 | `--espaco-amplo` | +1,6 px | 519p |
| 1 | `--espaco-amplo` | 0 | 436m, 452m, 462m, 515m |
| 1,1 | `--espaco-amplo` | −1,6 px | 444p |
| 1,25 | `--espaco-amplo` + `--espaco-minimo` (calc) | 0 | 444p, 522p |
| 1,5 | `--espaco-largo` | 0 | 436g |

- **Fica literal:** `clamp()` do h1 (411); moldura do `#log` (442–443); `0.1rem` (463); `em` da capitular (456–457); `1.6rem` do botão (487); `min-height: 9rem` (446).
- **Sem efeito na tela hoje** (outra regra vence): 402, 403, 436, 478 (`ux.css` 90, 107, 108, 171). 442–444 também: o `#log` vive dentro de `.log-moldura`, e 1609–1613 vencem.
- **Risco:** **Médio.** 398–434 valem também para a mesa em grupo (`#grupo-mesa`): conferir as duas telas. 479–488 mexem em volta do campo pautado, nunca nele (ver Exceções).

### B2. Ficha do personagem (gaveta) (linhas 525–610)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 543m, 604m |
| 0,2 | `--espaco-minimo` | +0,8 px | 568m |
| 0,25 | `--espaco-minimo` | 0 | 558m |
| 0,35 | `--espaco-compacto` | +0,4 px | 588p |
| 0,4 | `--espaco-compacto` | −0,4 px | 558m |
| 0,45 | `--espaco-grupo` | +0,8 px | 575p |
| 0,5 | `--espaco-grupo` | 0 | 585m |
| 0,6 | `--espaco-grupo` | −1,6 px | 557g, 588p |
| 0,75 | `--espaco` | 0 | 539p, 553p |
| 0,9 | `--espaco-amplo` | +1,6 px | 568m, 588p |
| 1 | `--espaco-amplo` | 0 | 553p |
| 1,1 | `--espaco-amplo` | −1,6 px | 570p |
| 1,4 | `--espaco-largo` | +1,6 px | 585p |

- **Fica literal:** `clamp()` do h2 (542); fundo do `::backdrop` (537); `min-width: 1.6rem` do numeral (564).
- **Sem efeito na tela hoje** (outra regra vence): 585 `padding-left` (`ux.css` 858).
- **Risco:** **Baixo.** O marcador `◇` da trilha (596, `top: 0.35rem`) acompanha o padding de cima do `li` (588): se 588 vai a 0,375, o marcador fica 0,4 px mais alto que o texto. Aceitável; não precisa mexer no `top`.

### B3. Elementos comuns: status, abas, selos (linhas 612–656)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,35 | `--espaco-compacto` | +0,4 px | 618p×2 |
| 0,4 | `--espaco-compacto` | −0,4 px | 626p |
| 0,5 | `--espaco-grupo` | 0 | 617m |
| 0,55 | `--espaco-grupo` | −0,8 px | 647p, 655p |
| 0,75 | `--espaco` | 0 | 618p, 626p |
| 1,25 | `--espaco-amplo` + `--espaco-minimo` (calc) | 0 | 655p |
| 1,5 | `--espaco-largo` | 0 | 647p |
| 2,75 (altura de toque) | `--toque` | 0 | 627 |

- **Fica literal:** Filetes duplos em `box-shadow` (px).
- **Risco:** **Alto pelo alcance.** `.gravura [role="tab"]` e `.gravura .selo` pintam quase todas as telas. A deriva é pequena (−0,8 px por lado na vertical do selo), mas precisa de conferência geral.

### B4. Login (`#auth`) (linhas 658–678)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,35 | `--espaco-compacto` | +0,4 px | 663m |
| 0,4 | `--espaco-compacto` | −0,4 px | 677m |
| 0,5 | `--espaco-grupo` | 0 | 662p |
| 0,75 | `--espaco` | 0 | 671m |
| 1,25 | `--espaco-amplo` + `--espaco-minimo` (calc) | 0 | 672p×2, 678m |
| 1,5 | `--espaco-largo` | 0 | 661m, 672p |

- **Fica literal:** `2.5rem` (661), `2rem` (665); `clamp()` do h1 (663); moldura do formulário a `0.4rem` (674–675).
- **Risco:** **Baixo.** O formulário é redefinido no terço final (campos com borda inteira): medir com o #505 aplicado.

### B5. Lobby: índice, cartões, hub, treino; changelog; seletor de tinta (linhas 680–810)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 717m |
| 0,2 | `--espaco-minimo` | +0,8 px | 738m |
| 0,25 | `--espaco-minimo` | 0 | 685g, 745g, 755p, 802p |
| 0,35 | `--espaco-compacto` | +0,4 px | 737m, 746p |
| 0,4 | `--espaco-compacto` | −0,4 px | 790m |
| 0,5 | `--espaco-grupo` | 0 | 686p, 736p, 788p |
| 0,6 | `--espaco-grupo` | −1,6 px | 721m, 726p |
| 0,75 | `--espaco` | 0 | 702g, 703m, 745g, 769m, 770p |
| 0,9 | `--espaco-amplo` | +1,6 px | 711p, 737m, 770p |
| 1 | `--espaco-amplo` | 0 | 685g, 709g, 711p×2, 735p, 738m |
| 1,5 | `--espaco-largo` | 0 | 735m, 790m, 802p |
| 2,75 (altura de toque) | `--toque` | 0 | 725, 751 |

- **Fica literal:** `1.75rem` (703, 735), `5rem` (717), `0.1rem` (718); `clamp()` (689, 787); SVG embutido da seta (806).
- **Sem efeito na tela hoje** (outra regra vence): 717 (vale a 1122).
- **Risco:** **Médio.** O cartão do personagem é escrito três vezes (710, 886, 1115): migrar as três no mesmo commit. `.topo.gravura` (788) é do changelog, página fora do `index.html`.

### B6. Retrato e painel da aventura (linhas 812–887)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 858m |
| 0,25 | `--espaco-minimo` | 0 | 872m, 875m |
| 0,3 | `--espaco-minimo` | −0,8 px | 834m, 877p×2 |
| 0,35 | `--espaco-compacto` | +0,4 px | 866m |
| 0,4 | `--espaco-compacto` | −0,4 px | 835g |
| 0,5 | `--espaco-grupo` | 0 | 863m, 876m |
| 0,6 | `--espaco-grupo` | −1,6 px | 850m, 873m |
| 0,75 | `--espaco` | 0 | 830g, 862g |
| 0,9 | `--espaco-amplo` | +1,6 px | 886g |
| 1 | `--espaco-amplo` | 0 | 830g, 832m |
| 1,3 | `--espaco-amplo` + `--espaco-minimo` (calc) | −0,8 px | 877p |
| 2,75 (altura de toque) | `--toque` | 0 | 838, 851 |

- **Fica literal:** `padding: 2px` (840); larguras do retrato; `border-radius: 50%`; alturas da barra de vida (873).
- **Sem efeito na tela hoje** (outra regra vence): 886 (vale a 1117).
- **Risco:** **Baixo.** O recuo de `.marcos li` (877, 1,3 → 1,25) abriga o marcador absoluto: continua folgado.

### B7. Duelos: cartões, lista e tela (linhas 889–970)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,2 | `--espaco-minimo` | +0,8 px | 893p |
| 0,25 | `--espaco-minimo` | 0 | 902m, 910p, 920g, 928g |
| 0,3 | `--espaco-minimo` | −0,8 px | 899m, 918m, 937p |
| 0,4 | `--espaco-compacto` | −0,4 px | 911m |
| 0,5 | `--espaco-grupo` | 0 | 928g |
| 0,55 | `--espaco-grupo` | −0,8 px | 906p, 956p |
| 0,6 | `--espaco-grupo` | −1,6 px | 928p, 937p |
| 0,7 | `--espaco` | +0,8 px | 913p×2 |
| 0,75 | `--espaco` | 0 | 920g, 959m, 959p |
| 0,8 | `--espaco` | −0,8 px | 949p, 961p |
| 0,85 | `--espaco` | −1,6 px | 901m |
| 0,9 | `--espaco-amplo` | +1,6 px | 906m, 913p, 961g |
| 1 | `--espaco-amplo` | 0 | 898p, 902m, 941m, 947m, 960g |
| 1,1 | `--espaco-amplo` | −1,6 px | 898p, 945p |
| 1,2 | `--espaco-amplo` + `--espaco-minimo` (calc) | +0,8 px | 898p |
| 1,25 | `--espaco-amplo` + `--espaco-minimo` (calc) | 0 | 897g, 906p, 945p, 969p |
| 1,4 | `--espaco-largo` | +1,6 px | 909p |
| 1,5 | `--espaco-largo` | 0 | 911m, 941g |
| −1 | −1 × `--espaco-amplo` | 0 | 901m |
| −1,1 | −1 × `--espaco-amplo` | +1,6 px | 901m |
| `calc(100% + 2.2rem)` | `calc(100% + 2 * var(--espaco-amplo))` | −3,2 px | 901 (`width`) |

- **Fica literal:** `0.1rem` (918, 963); `clamp()` do h1 (934); moldura do `#duelo-log` (943–944); `1.6rem` do botão (956); `min-height: 16rem` (945) e `2.5rem` (893).
- **Sem efeito na tela hoje** (outra regra vence): 893 `min-height` (vale a 1037); 923 (anulada pelo `position: static` da 1136); 943–945 (vale a 1609–1613).
- **Risco:** **Alto, por conta acoplada.** A capa (901) sangra até a borda do cartão (898): `width: calc(100% + 2.2rem)` e a margem `-1rem -1.1rem` repetem à mão o padding `1rem 1.1rem`. Os três mudam juntos: padding `--espaco-amplo`, margem `calc(-1 * var(--espaco-amplo))` e largura `calc(100% + 2 * var(--espaco-amplo))`. Um sem o outro abre fresta ou estoura. O recuo do ranking (909, `1.4rem`) faz par com o negativo da 1010.

### B8. Perfis (jogador e personagem) (linhas 972–1010)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,2 | `--espaco-minimo` | +0,8 px | 989m, 990g |
| 0,4 | `--espaco-compacto` | −0,4 px | 989m, 993g |
| 0,45 | `--espaco-grupo` | +0,8 px | 994p×2 |
| 0,7 | `--espaco` | +0,8 px | 994p |
| 0,75 | `--espaco` | 0 | 984p, 988p, 994g, 1004p |
| 0,9 | `--espaco-amplo` | +1,6 px | 984g, 1008m |
| 1 | `--espaco-amplo` | 0 | 990g |
| 1,1 | `--espaco-amplo` | −1,6 px | 1003p |
| 1,25 | `--espaco-amplo` + `--espaco-minimo` (calc) | 0 | 977p×2 |
| 1,5 | `--espaco-largo` | 0 | 977p |
| −1,4 | −1 × `--espaco-largo` | −1,6 px | 1010m |

- **Fica literal:** `calc(100% - 1rem)` da largura (976); `clamp()` (985); `::backdrop` (981); `em` do losango (1001).
- **Risco:** **Baixo.** 1010 (`margin-left: -1.4rem`) só anda com 909.

### B9. Padrões de componente e barra do topo (linhas 1012–1061)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,25 | `--espaco-minimo` | 0 | 1047m |
| 0,35 | `--espaco-compacto` | +0,4 px | 1049g |
| 0,45 | `--espaco-grupo` | +0,8 px | 1027p |
| 0,5 | `--espaco-grupo` | 0 | 1021p |
| 0,8 | `--espaco` | −0,8 px | 1033p |
| 1,1 | `--espaco-amplo` | −1,6 px | 1027p |
| 1,3 | `--espaco-amplo` + `--espaco-minimo` (calc) | −0,8 px | 1021p |
| 2,75 (altura de toque) | `--toque` | 0 | 1021, 1027, 1033, 1037, 1060 |

- **Fica literal:** Filetes duplos; sombra do painel (1057).
- **Sem efeito na tela hoje** (outra regra vence): 1021 e 1027 `min-height` (`ux.css` 1127).
- **Risco:** **Alto pelo alcance.** `.botao-selo`, `.botao-contorno` e `.botao-secundario` são os botões do jogo inteiro. `.botao-contorno` fica 3,2 px mais estreito e pode mudar quebra de linha em ações lado a lado. Commit próprio.

### B10. Lobby: navegação, pendências, cartão, ranqueada; perfis no celular (linhas 1064–1180)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 1122m, 1150m |
| 0,2 | `--espaco-minimo` | +0,8 px | 1150m |
| 0,25 | `--espaco-minimo` | 0 | 1069g, 1070p, 1176g |
| 0,3 | `--espaco-minimo` | −0,8 px | 1081p, 1089m |
| 0,4 | `--espaco-compacto` | −0,4 px | 1076g, 1090m, 1107m, 1147m |
| 0,45 | `--espaco-grupo` | +0,8 px | 1169m |
| 0,5 | `--espaco-grupo` | 0 | 1070m, 1096g, 1133g, 1153m |
| 0,6 | `--espaco-grupo` | −1,6 px | 1094g, 1147m, 1147p, 1153p |
| 0,7 | `--espaco` | +0,8 px | 1097p |
| 0,75 | `--espaco` | 0 | 1117g, 1133g, 1147p, 1176g |
| 0,8 | `--espaco` | −0,8 px | 1088p |
| 0,9 | `--espaco-amplo` | +1,6 px | 1097p, 1117g, 1165p |
| 1 | `--espaco-amplo` | 0 | 1088m, 1088p, 1093m, 1096g, 1165p |
| 1,25 | `--espaco-amplo` + `--espaco-minimo` (calc) | 0 | 1069g, 1165p |
| 2,75 (altura de toque) | `--toque` | 0 | 1076, 1091 (`44px`), 1126, 1163 |

- **Fica literal:** `0.1rem` (1132); `letter-spacing` em `em`; `min-width`/`height` dos contadores.
- **Sem efeito na tela hoje** (outra regra vence): 1070 (vale a 1911), 1081, 1090, 1150 (`ux.css` 1618, 615, 1362), 1126 (vale a 2008), 1176 (vale a 3601).
- **Risco:** **Médio.** `.placa-ranqueada .gemas` (1150) soma +2,4 px na vertical. No perfil (1165), +3,2 px de lateral no celular estreita os números.

### B11. Criação em etapas (linhas 1182–1336)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 1198p, 1247m, 1251m, 1261p, 1295p, 1304m |
| 0,2 | `--espaco-minimo` | +0,8 px | 1238p, 1293m, 1312p, 1320m, 1331g, 1335p |
| 0,25 | `--espaco-minimo` | 0 | 1191m, 1232m, 1309p, 1319p, 1323m |
| 0,3 | `--espaco-minimo` | −0,8 px | 1260g, 1287p, 1303m, 1318m |
| 0,35 | `--espaco-compacto` | +0,4 px | 1195m, 1233m, 1247m |
| 0,4 | `--espaco-compacto` | −0,4 px | 1272m, 1278m, 1286m, 1295p |
| 0,45 | `--espaco-grupo` | +0,8 px | 1197g, 1265m, 1270p, 1287p, 1312p |
| 0,5 | `--espaco-grupo` | 0 | 1233m, 1300m, 1305m, 1310g, 1333g, 1334p |
| 0,55 | `--espaco-grupo` | −0,8 px | 1279p |
| 0,6 | `--espaco-grupo` | −1,6 px | 1234g, 1257m, 1260m, 1310m, 1316p |
| 0,7 | `--espaco` | +0,8 px | 1270p |
| 0,75 | `--espaco` | 0 | 1226m, 1231p, 1245p, 1270m |
| 0,8 | `--espaco` | −0,8 px | 1293m, 1334p |
| 0,85 | `--espaco` | −1,6 px | 1226p |
| 0,9 | `--espaco-amplo` | +1,6 px | 1260g, 1306p, 1316p, 1320m, 1331g |
| 1 | `--espaco-amplo` | 0 | 1191m, 1307g, 1316m |
| 1,1 | `--espaco-amplo` | −1,6 px | 1300g, 1306m, 1318p, 1322p |
| 1,25 | `--espaco-amplo` + `--espaco-minimo` (calc) | 0 | 1300m |
| 1,5 | `--espaco-largo` | 0 | 1224m, 1245m |
| 2,75 (altura de toque) | `--toque` | 0 | 1198, 1228, 1238, 1309, 1319, 1327 |

- **Fica literal:** `2.25rem` (1223), `0.1rem` (1283); `clamp()` (1247, 1302); larguras das grades; `border-radius: 50%`.
- **Sem efeito na tela hoje** (outra regra vence): 1257 e 1333 (`ux.css` 408, 1281).
- **Risco:** **Médio, aperto no 360.** Os cinco botões do progresso (1198) ganham +3,2 px cada, 16 px na linha. Nas células da tabela (1295), +3,2 px por coluna. Medir os dois em 360×640; se quebrar, voltam a `0.15rem` literal e entram nas exceções (a mesa e o admin já devolveram um `0.15rem` assim).

### B12. Missão: cena, lances, consequências, sua jogada (linhas 1338–1437)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 1358m |
| 0,2 | `--espaco-minimo` | +0,8 px | 1347m, 1358g, 1364m, 1408m |
| 0,25 | `--espaco-minimo` | 0 | 1408m |
| 0,3 | `--espaco-minimo` | −0,8 px | 1348g, 1370m, 1395g, 1414p, 1422m |
| 0,35 | `--espaco-compacto` | +0,4 px | 1385g, 1409m |
| 0,4 | `--espaco-compacto` | −0,4 px | 1353p, 1363m, 1384p×2, 1411g, 1425g |
| 0,45 | `--espaco-grupo` | +0,8 px | 1348m, 1356p, 1361m, 1427p |
| 0,5 | `--espaco-grupo` | 0 | 1358g, 1395g, 1423g, 1425m, 1427m |
| 0,55 | `--espaco-grupo` | −0,8 px | 1356m, 1396p |
| 0,6 | `--espaco-grupo` | −1,6 px | 1343p, 1403g, 1423m |
| 0,7 | `--espaco` | +0,8 px | 1356p, 1427p |
| 0,75 | `--espaco` | 0 | 1343m, 1348g, 1384p, 1414p |
| 0,8 | `--espaco` | −0,8 px | 1403p, 1425g |
| 0,85 | `--espaco` | −1,6 px | 1375m, 1384m |
| 0,9 | `--espaco-amplo` | +1,6 px | 1370m, 1395m, 1403m, 1433p |
| 1 | `--espaco-amplo` | 0 | 1403p, 1403g, 1423g, 1433p |
| 1,1 | `--espaco-amplo` | −1,6 px | 1376p |
| 1,4 | `--espaco-largo` | +1,6 px | 1363p |
| −0,25 | −1 × `--espaco-minimo` | 0 | 1395m |
| 2,75 (altura de toque) | `--toque` | 0 | 1362, 1414, 1424, 1430 |

- **Fica literal:** `0.1rem` (1373, 1396), `0.12rem` (1385); `0.82em` (1387); alturas de barra.
- **Sem efeito na tela hoje** (outra regra vence): 1343, 1414 `min-height`, 1423 `margin-top` (`ux.css` 113, 188, 224); 1433 `padding` (vale a 1613).
- **Risco:** **Médio.** 1409–1411 e 1421 são regras de três telas (`#jogo`, `#duelo`, `#grupo-mesa`). A margem negativa das consequências (1395) vira `calc(-1 * var(--espaco-minimo))`, sem deriva.

### B13. Duelo: placar, turno, lances, ações (linhas 1439–1523)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,2 | `--espaco-minimo` | +0,8 px | 1449m, 1494m |
| 0,25 | `--espaco-minimo` | 0 | 1511m, 1511p |
| 0,3 | `--espaco-minimo` | −0,8 px | 1452m, 1454m, 1468m, 1485g, 1497p, 1504m, 1515g |
| 0,35 | `--espaco-compacto` | +0,4 px | 1477g |
| 0,4 | `--espaco-compacto` | −0,4 px | 1476p×2 |
| 0,45 | `--espaco-grupo` | +0,8 px | 1516p |
| 0,5 | `--espaco-grupo` | 0 | 1443g, 1485g, 1505g, 1516p, 1522m |
| 0,55 | `--espaco-grupo` | −0,8 px | 1444p, 1461p, 1486p |
| 0,6 | `--espaco-grupo` | −1,6 px | 1443m, 1491p, 1494m, 1505m, 1507g, 1510p |
| 0,7 | `--espaco` | +0,8 px | 1444p |
| 0,75 | `--espaco` | 0 | 1461m, 1476p, 1497p |
| 0,8 | `--espaco` | −0,8 px | 1461p, 1491p, 1507p |
| 0,85 | `--espaco` | −1,6 px | 1473m, 1476m |
| 0,9 | `--espaco-amplo` | +1,6 px | 1468m, 1485m, 1507m, 1514p |
| 1 | `--espaco-amplo` | 0 | 1505g, 1507p, 1507g, 1510m, 1514p |
| 1,1 | `--espaco-amplo` | −1,6 px | 1474p |
| −0,25 | −1 × `--espaco-minimo` | 0 | 1485m |
| 2,75 (altura de toque) | `--toque` | 0 | 1497, 1506, 1511 |

- **Fica literal:** `0.05rem` (1450), `0.1rem` (1456, 1471, 1486), `0.12rem` (1477); `0.82em` (1480).
- **Sem efeito na tela hoje** (outra regra vence): 1514 `padding` (vale a 1613).
- **Risco:** **Médio.** O placar (1443–1458, 1515–1516) é o ponto apertado no 360: nome, PV e "VS" na mesma linha. 1468–1490 repetem 1370–1400 da missão: migrar os dois blocos com o mesmo resultado. 1494–1503 também pintam o grupo.

### B14. Raridades, linha de item, conjuntos, saga, feedback (linhas 1525–1595)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 1545g, 1569p |
| 0,3 | `--espaco-minimo` | −0,8 px | 1568m, 1586g |
| 0,35 | `--espaco-compacto` | +0,4 px | 1549g |
| 0,45 | `--espaco-grupo` | +0,8 px | 1529p, 1545p |
| 0,5 | `--espaco-grupo` | 0 | 1566p, 1591m, 1592g, 1595g |
| 0,6 | `--espaco-grupo` | −1,6 px | 1586p |
| 0,75 | `--espaco` | 0 | 1545g, 1566m, 1566p |
| 0,8 | `--espaco` | −0,8 px | 1586m |
| 0,9 | `--espaco-amplo` | +1,6 px | 1585m |
| 1,2 | `--espaco-amplo` + `--espaco-minimo` (calc) | +0,8 px | 1586g |
| 2,75 (altura de toque) | `--toque` | 0 | 1550, 1574, 1591 |

- **Fica literal:** Nada além dos filetes.
- **Risco:** **Baixo.** `.conjuntos li` (1569) cresce 3,2 px por linha: conferir a altura da lista de conjuntos.

### B15. Moldura da crônica (linhas 1597–1619)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,85 | `--espaco` | −1,6 px | 1613p |
| 1 | `--espaco-amplo` | 0 | 1613p |

- **Fica literal:** **A moldura inteira** (1605–1607): `0.35rem` no contorno, na sombra dupla e no padding; esmaecido de `1.1rem` da máscara (1614–1615).
- **Risco:** **Alto se mexer na moldura.** `outline-offset`, `box-shadow` e `padding` usam o mesmo `0.35rem` para alinhar os dois filetes. É desenho: fica literal. Só o padding do texto (1613) migra.

### B16. Inventário: espaços, detalhes, mochila (linhas 1622–1812)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 1739g |
| 0,2 | `--espaco-minimo` | +0,8 px | 1659p, 1668m, 1723g, 1729m, 1783p |
| 0,25 | `--espaco-minimo` | 0 | 1628m, 1721m, 1754p, 1775p |
| 0,3 | `--espaco-minimo` | −0,8 px | 1665m, 1671p, 1726g, 1747p, 1775g, 1791p |
| 0,35 | `--espaco-compacto` | +0,4 px | 1748g, 1767g |
| 0,4 | `--espaco-compacto` | −0,4 px | 1652m, 1654g, 1658g |
| 0,45 | `--espaco-grupo` | +0,8 px | 1655p, 1727p, 1773g, 1775p |
| 0,5 | `--espaco-grupo` | 0 | 1726m, 1746g, 1754g, 1761g, 1764g, 1764m, 1791p |
| 0,55 | `--espaco-grupo` | −0,8 px | 1738p, 1754p |
| 0,6 | `--espaco-grupo` | −1,6 px | 1705p, 1708p, 1722m, 1723m, 1744m, 1746p, 1749p, 1764m |
| 0,65 | `--espaco` | +1,6 px | 1728m |
| 0,7 | `--espaco` | +0,8 px | 1655p, 1665p, 1711g, 1738p, 1769p |
| 0,75 | `--espaco` | 0 | 1704p, 1738m |
| 0,8 | `--espaco` | −0,8 px | 1705p, 1723g, 1739g, 1746m, 1749m |
| 0,85 | `--espaco` | −1,6 px | 1704p |
| 0,9 | `--espaco-amplo` | +1,6 px | 1629g, 1798p |
| 1 | `--espaco-amplo` | 0 | 1628m, 1798p×2 |
| 2,75 (altura de toque) | `--toque` | 0 | 1665, 1708, 1754, 1765 |

- **Fica literal:** `0.1rem` (1671, 1693), `0.05rem` (1721, 1727), `4.2rem` (1711), `55vh` (1795); medidas de célula, ícone e boneco; posições `top`/`right` (1708, 1783).
- **Sem efeito na tela hoje** (outra regra vence): 1659 (vale a 2107); 1671 e 1793 (vale a 2983); 1783 `padding` (vale a 2049).
- **Risco:** **Médio.** As colunas do boneco e o terço final (`--espaco-lado`, a partir da 2974) dividem a mesma figura: medir com o #505 aplicado. O `4.2rem` da 1711 reserva o lugar do botão Fechar (1707) e continua sobrando.

### B17. Loja em Runas (linhas 1815–1903)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,25 | `--espaco-minimo` | 0 | 1859p |
| 0,3 | `--espaco-minimo` | −0,8 px | 1859g |
| 0,35 | `--espaco-compacto` | +0,4 px | 1847g, 1849g |
| 0,4 | `--espaco-compacto` | −0,4 px | 1828g, 1831p |
| 0,45 | `--espaco-grupo` | +0,8 px | 1831g, 1857g, 1859p |
| 0,5 | `--espaco-grupo` | 0 | 1842m, 1843g, 1844g, 1887m |
| 0,55 | `--espaco-grupo` | −0,8 px | 1897p |
| 0,6 | `--espaco-grupo` | −1,6 px | 1828m, 1841p, 1899p |
| 0,7 | `--espaco` | +0,8 px | 1843m, 1851p |
| 0,75 | `--espaco` | 0 | 1902p |
| 0,8 | `--espaco` | −0,8 px | 1841p |
| 0,85 | `--espaco` | −1,6 px | 1902p |
| 0,9 | `--espaco-amplo` | +1,6 px | 1828g, 1831p, 1868g, 1881p |
| 1 | `--espaco-amplo` | 0 | 1881p×2 |
| 2,75 (altura de toque) | `--toque` | 0 | 1831, 1845, 1846, 1847, 1899 |

- **Fica literal:** `min-height` de `2.5rem`, `2.3rem` e `7rem` (1851, 1897, 1859); `999px`; medidas da moeda e da caixa de marcar.
- **Sem efeito na tela hoje** (outra regra vence): 1831–1832 e 1837 (vale a 2153–2158); 1851 (vale a 1897).
- **Risco:** **Médio.** O filtro (1897, `2.3rem`) está abaixo dos 44 px: é acessibilidade, não token. Não "consertar" para `--toque` aqui, porque muda o desenho.

### B18. Lobby como telas de jogo e barra de baixo (linhas 1905–1969)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,2 | `--espaco-minimo` | +0,8 px | 1953p×2, 1960g |
| 0,25 | `--espaco-minimo` | 0 | 1912g, 1922p, 1941g, 1953p |
| 0,3 | `--espaco-minimo` | −0,8 px | 1960p |
| 0,35 | `--espaco-compacto` | +0,4 px | 1914p |
| 0,45 | `--espaco-grupo` | +0,8 px | 1914g |
| 0,6 | `--espaco-grupo` | −1,6 px | 1931g |
| 0,9 | `--espaco-amplo` | +1,6 px | 1914p, 1923m, 1933m |
| 1,5 | `--espaco-largo` | 0 | 1929g, 1933p |
| 3 (altura de toque) | `--toque-fino` | 0 | 1914 |

- **Fica literal:** `4.5rem` (1927), `4.6rem` (1950), `0.1rem` (1960); `3.6rem` (1960); posição do contador (1965); sombras.
- **Sem efeito na tela hoje** (outra regra vence): 1950 (vale a 3450); 1960 `gap` e `padding` (`ux.css` 1651).
- **Risco:** **Alto no celular.** A barra fixa (1953) cresce 1,6 px (0,2 → 0,25 em cima e embaixo). A reserva dela é o `4.6rem` da 1950 e o `--barra-baixo` da 3447, que é do vizinho: a folga cai 1,6 px. Conferir que a última linha do rodapé segue visível. Não trocar o `4.6rem`.

### B19. Acabamento da auditoria: acesso, saga, fileira de heróis (linhas 1972–2012)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 1987m |
| 0,2 | `--espaco-minimo` | +0,8 px | 2002p, 2005m |
| 0,25 | `--espaco-minimo` | 0 | 1976g, 1982m, 2010g |
| 0,3 | `--espaco-minimo` | −0,8 px | 1978p |
| 0,4 | `--espaco-compacto` | −0,4 px | 1985p, 2006m |
| 0,5 | `--espaco-grupo` | 0 | 1976m, 1988m |
| 0,6 | `--espaco-grupo` | −1,6 px | 1985m, 1985p, 2001g, 2002p, 2005m |
| 0,75 | `--espaco` | 0 | 1976m |
| 0,8 | `--espaco` | −0,8 px | 2006p |
| 0,9 | `--espaco-amplo` | +1,6 px | 1986m |
| 1 | `--espaco-amplo` | 0 | 1978p |
| 1,5 | `--espaco-largo` | 0 | 1988m |
| 2,75 (altura de toque) | `--toque` | 0 | 1978, 1997, 2008 |

- **Fica literal:** `-1px` (1978), `0.1rem` (2002); `border-radius: 6px` (2012).
- **Risco:** **Baixo.** O `-1px` da aba cobre o filete: não é espaço.

### B20. Arte: boneco, medalhões, retrato (linhas 2014–2096)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,35 | `--espaco-compacto` | +0,4 px | 2049p, 2063m |
| 0,45 | `--espaco-grupo` | +0,8 px | 2059p |
| 0,6 | `--espaco-grupo` | −1,6 px | 2073m |

- **Fica literal:** Paleta de arte sem par (2017–2018); `0.1rem` (2059); bisel e brilho do medalhão; espessuras de traço; medidas dos selos.
- **Sem efeito na tela hoje** (outra regra vence): 2028 (vale a 2104), 2035 (vale a 2138).
- **Risco:** **Alto se mexer na cor, baixo no resto.** O espaçador invisível dos títulos (2063) tem a conta escrita no comentário da 2067 ("0.35 + 0.7rem"): atualizar o comentário junto. Nenhum `fill`/`stroke` com `color-mix()` muda.

### B21. Inventário vitruviano, medalhões escuros, moedas (linhas 2099–2164)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,35 | `--espaco-compacto` | +0,4 px | 2107p, 2153p |
| 0,5 | `--espaco-grupo` | 0 | 2153g |
| 1 | `--espaco-amplo` | 0 | 2153p |
| 2,75 (altura de toque) | `--toque` | 0 | 2153 |

- **Fica literal:** Ver a tabela de cores: `#4a2e16`, `#a8956f`, `#e3c873`, `#171209`, `#0e0a06`; pretos puros e sombras.
- **Risco:** **Médio.** Ver a armadilha do hover em "Cores".

### B22. Compra de Diamantes (Pix e cartão) (linhas 2166–2224)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,2 | `--espaco-minimo` | +0,8 px | 2182m, 2223m |
| 0,25 | `--espaco-minimo` | 0 | 2204g |
| 0,3 | `--espaco-minimo` | −0,8 px | 2172g, 2180g, 2196p |
| 0,35 | `--espaco-compacto` | +0,4 px | 2219g |
| 0,4 | `--espaco-compacto` | −0,4 px | 2195g, 2223m |
| 0,45 | `--espaco-grupo` | +0,8 px | 2174m, 2178m |
| 0,5 | `--espaco-grupo` | 0 | 2178p, 2211p |
| 0,6 | `--espaco-grupo` | −1,6 px | 2182g, 2187g, 2195p, 2197g |
| 0,7 | `--espaco` | +0,8 px | 2168p, 2195p, 2204p |
| 0,8 | `--espaco` | −0,8 px | 2167g, 2171g, 2195p, 2218g |
| 0,9 | `--espaco-amplo` | +1,6 px | 2168p, 2172p, 2204p, 2219p |
| 1 | `--espaco-amplo` | 0 | 2219p |
| 1,1 | `--espaco-amplo` | −1,6 px | 2223p |
| 2,75 (altura de toque) | `--toque` | 0 | 2189, 2197 |

- **Fonte:** 2175: `"IM Fell English SC", Georgia, serif` → `var(--titulo)`; 2222: `"IM Fell English SC", Georgia, serif` → `var(--titulo)`; 2221: `"EB Garamond", serif` → `var(--texto)`.
- **Fica literal:** `0.1rem` (2185); raios `0.75rem` (2172, 2174); `#fff` do QR (2211); fonte monoespaçada do código (2212); caixas de marcar `1.25rem`.
- **Risco:** **Alto, tela de dinheiro.** No 360 são duas colunas (2171) com a quantidade em uma linha só (2177). O cartão (2172) perde 3,2 px de largura útil e o vão devolve 0,4 px por cartão. Medir "1.200 Diamantes" no 360. O fundo branco do QR é para o leitor da câmera: nunca vira papel.

### B23. Campanha em grupo (linhas 2226–2293)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,2 | `--espaco-minimo` | +0,8 px | 2236g, 2236m, 2242m, 2252m, 2260m, 2281m, 2288m |
| 0,25 | `--espaco-minimo` | 0 | 2285g |
| 0,3 | `--espaco-minimo` | −0,8 px | 2231p, 2251m |
| 0,4 | `--espaco-compacto` | −0,4 px | 2232g, 2232m, 2242m, 2260m, 2285m |
| 0,45 | `--espaco-grupo` | +0,8 px | 2227p |
| 0,5 | `--espaco-grupo` | 0 | 2243g, 2245m, 2252m, 2270p, 2273p×2, 2279g, 2287p |
| 0,55 | `--espaco-grupo` | −0,8 px | 2227g |
| 0,6 | `--espaco-grupo` | −1,6 px | 2234m, 2235m, 2245p, 2255p, 2287m |
| 0,7 | `--espaco` | +0,8 px | 2239m |
| 0,75 | `--espaco` | 0 | 2245p, 2273p, 2287p |
| 0,8 | `--espaco` | −0,8 px | 2231p, 2243m |
| 1 | `--espaco-amplo` | 0 | 2227p, 2232m, 2236g, 2260p, 2288p |
| 2,75 (altura de toque) | `--toque` | 0 | 2227, 2280 |

- **Fonte:** 2248: `"IM Fell English SC", Georgia, serif` → `var(--titulo)`; 2228: `"EB Garamond", Georgia, serif` → `var(--texto)`.
- **Fica literal:** `13rem` de reserva (2270); alturas dos campos (2265, 2278); `2.4rem` (2231); azul do Discord (2228); raio `0.4rem` (2227).
- **Risco:** **Alto: um teste trava.** `tests/test_regressao_celular.py:45` compara a linha 2270 como texto. O teste muda no mesmo commit. A barra fixa (2271–2280) é medida pelo `grupo.js` (965), então a reserva se ajusta sozinha.

### B24. Cartões de história com banner (linhas 2295–2333)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,2 | `--espaco-minimo` | +0,8 px | 2323g, 2328m |
| 0,3 | `--espaco-minimo` | −0,8 px | 2315p, 2328m |
| 0,4 | `--espaco-compacto` | −0,4 px | 2315p |
| 0,5 | `--espaco-grupo` | 0 | 2302p, 2308g, 2323g |
| 0,55 | `--espaco-grupo` | −0,8 px | 2302p |
| 0,6 | `--espaco-grupo` | −1,6 px | 2310g |
| 0,7 | `--espaco` | +0,8 px | 2308p, 2311g |
| 0,9 | `--espaco-amplo` | +1,6 px | 2302p, 2308p×2 |

- **Fonte:** 2304: `"IM Fell English SC", Georgia, serif` → `var(--titulo)`; 2305: `"EB Garamond", Georgia, serif` → `var(--texto)`; 2321: `"EB Garamond", Georgia, serif` → `var(--texto)`; 2322: `"EB Garamond", Georgia, serif` → `var(--texto)`; 2329: `"IM Fell English", Georgia, serif` → `var(--titulo-italico)`.
- **Fica literal:** `0.1rem` (2302, 2315); `30px` e `#4a4238` do texto em SVG (2329); sombra do título (2304).
- **Risco:** **Baixo.** A 2329 é texto dentro do SVG: só a família vira token, o `30px` é unidade do desenho.

### B25. Auditoria de UX, lote rápido (linhas 2335–2387)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,2 | `--espaco-minimo` | +0,8 px | 2352p |
| 0,25 | `--espaco-minimo` | 0 | 2379m |
| 0,4 | `--espaco-compacto` | −0,4 px | 2358g, 2358p |
| 0,5 | `--espaco-grupo` | 0 | 2341m, 2342m, 2360p, 2371m |
| 0,6 | `--espaco-grupo` | −1,6 px | 2344g |
| 0,7 | `--espaco` | +0,8 px | 2384p |
| 0,9 | `--espaco-amplo` | +1,6 px | 2370g, 2371p |
| 1 | `--espaco-amplo` | 0 | 2371m, 2371p |
| 1,1 | `--espaco-amplo` | −1,6 px | 2343m |
| −0,7 | −1 × `--espaco` | −0,8 px | 2384m |
| 2,75 (altura de toque) | `--toque` | 0 | 2352, 2360 (min-width) |

- **Fica literal:** `0.1rem` (2358); `calc(100vw - 1rem)` (2340); `clamp()` (2359).
- **Sem efeito na tela hoje** (outra regra vence): 2358 e 2359 (`ux.css` 90, 93); 2371 `margin` (`ux.css` 1320).
- **Risco:** **Baixo.** `.credito-srd a` (2384) é um par: padding `0.7rem` e margem `-0.7rem` se anulam. Os dois vão a `--espaco` juntos, senão o texto do rodapé se mexe.

### B26. HUD, inimigos e placar dos dados (linhas 2389–2470)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 2456m |
| 0,2 | `--espaco-minimo` | +0,8 px | 2401m |
| 0,25 | `--espaco-minimo` | 0 | 2424g, 2433g, 2447p |
| 0,3 | `--espaco-minimo` | −0,8 px | 2411g, 2414g, 2443g, 2444g |
| 0,35 | `--espaco-compacto` | +0,4 px | 2401g, 2410p, 2424p, 2431m |
| 0,4 | `--espaco-compacto` | −0,4 px | 2396g, 2410m, 2424p |
| 0,45 | `--espaco-grupo` | +0,8 px | 2397m |
| 0,5 | `--espaco-grupo` | 0 | 2397p×2, 2414m, 2424p, 2431g, 2433g, 2434p |
| 0,55 | `--espaco-grupo` | −0,8 px | 2397p |
| 0,6 | `--espaco-grupo` | −1,6 px | 2434p |
| 0,7 | `--espaco` | +0,8 px | 2424g, 2444g, 2447p |
| 0,9 | `--espaco-amplo` | +1,6 px | 2396g |
| −0,5 | −1 × `--espaco-grupo` | 0 | 2397m |

- **Fica literal:** `2.4rem` do número (2445), acima de 2rem; trio do crítico inimigo (2455); alturas das barras.
- **Sem efeito na tela hoje** (outra regra vence): 2396, 2397, 2401, 2410 `margin-left`, 2424 (`ux.css` 121, 122, 132, 138).
- **Risco:** **Baixo no HUD, médio nos inimigos.** Quase todo o HUD é redefinido no `ux.css`: migrar para limpar, sem esperar mudança na tela. Na 2397 a margem `-0.5rem` e o padding `0.5rem` são par.

### B27. Trilha de XP, atributos, comemoração, esqueleto (linhas 2472–2529)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,15 | `--espaco-minimo` | +1,6 px | 2473m |
| 0,2 | `--espaco-minimo` | +0,8 px | 2488m |
| 0,4 | `--espaco-compacto` | −0,4 px | 2487p |
| 0,45 | `--espaco-grupo` | +0,8 px | 2482g |
| 0,5 | `--espaco-grupo` | 0 | 2473g, 2473m, 2480g, 2483p, 2524g |
| 0,6 | `--espaco-grupo` | −1,6 px | 2483p, 2524m |
| 0,7 | `--espaco` | +0,8 px | 2494p |
| 1,4 | `--espaco-largo` | +1,6 px | 2494p |

- **Fica literal:** `0.05rem` (2487), `0.1rem` (2494); alturas de barra; `translateY` das animações.
- **Risco:** **Baixo.** `!important` da 2483 continua: só o valor muda.

### B28. Medalhão como arcano, espaços livres, miniatura da Loja (linhas 2531–2580)

| Hoje (rem) | Token | Deriva | Linhas |
|---|---|---|---|
| 0,3 | `--espaco-minimo` | −0,8 px | 2574p |
| 0,35 | `--espaco-compacto` | +0,4 px | 2565m |
| 0,4 | `--espaco-compacto` | −0,4 px | 2565m |
| 0,5 | `--espaco-grupo` | 0 | 2558m |

- **Fica literal:** `0.12rem` (2539); `1px` e `3px` dos losangos (2545); medidas da miniatura.
- **Risco:** **Baixo.** A altura fixa da miniatura (2565, `5.5rem`) não muda.

## Riscos gerais

1. **Um teste quebra.** Apliquei as sugestões numa cópia descartável e rodei os 74 arquivos de teste que leem CSS: 811 passaram e 1 falhou, `test_link_da_licenca_mora_no_fluxo_e_nao_flutua_sobre_a_tela` (linha 2270, B23). Na `main`, os 812 passam.
2. **O #505 chega com 4 testes vermelhos, no próprio ramo e sobre a `main`.** Também comparam texto do CSS: `test_textos_e_botoes_do_novato`, `test_boneco_escala_pela_altura_livre_no_celular`, `test_aviso_da_cidade_tem_botao_voltar_a_missao` e `test_um_so_fechar_em_todos_os_dialogos`. Não são do miolo, mas convém resolver antes para não confundir as duas frentes.
3. **Peso da primeira tela.** Vai de 237,8 para 238,0 KB com o miolo, e fica em 238,0 KB com o #505 junto. O teto é 240.
4. **Catraca de cor.** O `test_paleta_fixa.py` aceita 52 cores soltas na folha; com a tabela acima sobram 43. Baixar o teto no mesmo PR.
5. **Pins.** A folha está em `?v=122` em cinco páginas (`index`, `admin`, `changelog`, `privacidade`, `excluir-conta`). As três frentes da folha vão disputar esse número: quem publica resolve.
6. **`ux.css` carrega depois e vence em vários pontos.** O resultado se mede com a página inteira.

Não medi nada no navegador. As derivas são calculadas; quebra de linha e aperto no 360 precisam de print antes e depois.

## Ordem sugerida

Antes de começar: #505 na `main` e a leitura de "≤ ~2px" confirmada.

| Passo | Blocos | Por quê | Conferir com (`scripts/ux/`) |
|---|---|---|---|
| 1. Deriva zero | toque, fontes e paleta 2017–2018, no trecho todo | nenhum pixel muda: valida o medidor | `checar-ci` |
| 2. Folhas isoladas | B2, B6, B8, B14 | risco baixo, poucas telas | `checar-ficha-foto`, `checar-ficha-nivel`, `checar-paineis` |
| 3. Entrada e lobby | B4, B5, B7, B10, B18, B19, B25 | o cartão do herói (B5, B6, B10) e o par 909/1010 (B7, B8) cruzam blocos | `checar-celular`, `checar-duelos`, `checar-topo-heroi`, `medir-licenca` |
| 4. Criação | B11 | aperto no 360, isolada do resto | `checar-criacao` |
| 5. Missão e duelo | B1, B12, B13, B15, B26, B27 | regras repetidas entre as duas telas | `checar-jogo`, `checar-hud`, `checar-duelo-ao-vivo`, `checar-duelo-cabecalho`, `checar-caixa-acao` |
| 6. Grupo e história | B23, B24 | leva o teste da 2270 junto | `checar-sala-espera`, `checar-aventuras`, `medir-licenca` |
| 7. Inventário e Loja | B16, B17, B20, B21, B28 | depende do terço final; cores em commit separado | `checar-nomes-slots`, `checar-loja-nav`, `checar-loja-respiro` |
| 8. Diamantes | B22 | tela de dinheiro, sozinha | `checar-loja-diamantes` |
| 9. Componentes comuns | B3, B9 | alcance no jogo todo: por último, com as telas já estáveis | `checar-ci`, `checar-tablet` |

Dois acertos de ordem: a linha 886 (B6) vai junto com o cartão do herói no passo 3, e a 1010 (B8) vai junto com a 909 no passo 3.

## Anexo: declarações que somam mais de 2 px num eixo

| Linha | Declaração | Vertical | Horizontal |
|---|---|---|---|
| 427 | `padding: 0.3rem 0.6rem` | −1,6 px | −3,2 px |
| 444 | `padding: 1.25rem 1.1rem` | 0 | −3,2 px |
| 474 | `padding: 0.7rem 0.85rem` | +1,6 px | −3,2 px |
| 543 | `margin: 0.15rem 0` | +3,2 px | 0 |
| 568 | `margin: 0.9rem 0 0.2rem` | +2,4 px | 0 |
| 726 | `padding: 0 0.6rem` | 0 | −3,2 px |
| 770 | `padding: 0.75rem 0.9rem` | 0 | +3,2 px |
| 898 | `padding: 1rem 1.1rem 1.2rem` | +0,8 px | −3,2 px |
| 901 | `margin: -1rem -1.1rem 0.85rem` | −1,6 px | +3,2 px |
| 937 | `padding: 0.3rem 0.6rem` | −1,6 px | −3,2 px |
| 945 | `padding: 1.25rem 1.1rem` | 0 | −3,2 px |
| 1027 | `padding: 0.45rem 1.1rem` | +1,6 px | −3,2 px |
| 1097 | `padding: 0.7rem 0.9rem` | +1,6 px | +3,2 px |
| 1150 | `margin: 0.15rem 0 0.2rem` | +2,4 px | 0 |
| 1165 | `padding: 1rem 0.9rem 1.25rem` | 0 | +3,2 px |
| 1198 | `padding: 0 0.15rem` | 0 | +3,2 px |
| 1226 | `padding: 0 0.85rem` | 0 | −3,2 px |
| 1295 | `padding: 0.4rem 0.15rem` | −0,8 px | +3,2 px |
| 1316 | `padding: 0.6rem 0.9rem` | −3,2 px | +3,2 px |
| 1320 | `margin: 0.9rem 0 0.2rem` | +2,4 px | 0 |
| 1433 | `padding: 1rem 0.9rem` | 0 | +3,2 px |
| 1491 | `padding: 0.6rem 0.8rem` | −3,2 px | −1,6 px |
| 1514 | `padding: 1rem 0.9rem` | 0 | +3,2 px |
| 1569 | `padding: 0.15rem 0` | +3,2 px | 0 |
| 1613 | `padding: 1rem 0.85rem` | 0 | −3,2 px |
| 1704 | `padding: 0.75rem 0.85rem` | 0 | −3,2 px |
| 1705 | `padding: 0.6rem 0.8rem` | −3,2 px | −1,6 px |
| 1708 | `padding: 0 0.6rem` | 0 | −3,2 px |
| 1841 | `padding: 0.6rem 0.8rem` | −3,2 px | −1,6 px |
| 1899 | `padding: 0 0.6rem` | 0 | −3,2 px |
| 1902 | `padding: 0.75rem 0.85rem` | 0 | −3,2 px |
| 1914 | `padding: 0.35rem 0.9rem` | +0,8 px | +3,2 px |
| 1985 | `padding: 0.4rem 0.6rem` | −0,8 px | −3,2 px |
| 2073 | `margin: 0.6rem auto` | −3,2 px | 0 |
| 2168 | `padding: 0.7rem 0.9rem` | +1,6 px | +3,2 px |
| 2172 | `padding: 0.9rem` | +3,2 px | +3,2 px |
| 2204 | `padding: 0.7rem 0.9rem` | +1,6 px | +3,2 px |
| 2219 | `padding: 0.9rem 1rem` | +3,2 px | 0 |
| 2245 | `padding: 0.6rem 0.75rem` | −3,2 px | 0 |
| 2255 | `padding: 0.6rem` | −3,2 px | −3,2 px |
| 2302 | `padding: 0.5rem 0.9rem 0.55rem` | −0,8 px | +3,2 px |
| 2308 | `padding: 0.7rem 0.9rem 0.9rem` | +2,4 px | +3,2 px |
| 2371 | `padding: 0.9rem 1rem` | +3,2 px | 0 |
| 2434 | `padding: 0.5rem 0.6rem` | 0 | −3,2 px |
| 2456 | `margin: 0.15rem 0` | +3,2 px | 0 |
| 2483 | `padding: 0.5rem 0.6rem` | 0 | −3,2 px |
| 2494 | `padding: 0.7rem 1.4rem` | +1,6 px | +3,2 px |
