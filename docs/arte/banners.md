# Direção de arte: banners das histórias

Cada história (saga, ato, missão, campanha em grupo, noite) pode ter uma ilustração pintada no lugar do banner gerado em código. Este guia serve para todas saírem no mesmo estilo. A referência aprovada é a da Grande Contenção (`static/art/banners/grupo-grande-contencao.webp`).

## Estilo

- **Pintura digital sombria e cinematográfica**, como um quadro-chave de filme de fantasia sombria. Pinceladas visíveis, luz volumétrica, névoa, chuva ou brasas no ar.
- **Paleta contida:** sombras quase pretas, um tom dominante do mundo (ver abaixo) e **uma única luz quente** que guia o olhar (sino, farol, lanterna, forja).
- **Herói sem rosto:** sempre de costas ou de perfil na sombra, encapuzado ou recortado pela luz. Assim qualquer jogador se vê nele.
- **Composição de banner:** tudo o que importa fica na **faixa do meio** da imagem (o banner é um recorte 3:1 de uma imagem 16:9). O **canto de baixo à esquerda fica escuro e calmo**, porque o título do jogo entra ali por cima.
- **Nunca:** texto, letras, logotipo ou moldura na imagem; estilo desenho animado ou anime; cores saturadas; personagens, roupas ou símbolos de obras existentes.

## Como gerar

- **Modelo:** Qwen-Image (licença Apache 2.0, uso comercial permitido), no Space `mcp-tools/Qwen-Image` do Hugging Face. Proporção 16:9, 16 passos, guidance 4. O Kling (`kling-image-v4_0`) também serve, se houver créditos; os mesmos prompts funcionam lá.
- **Prompt negativo fixo:** `text, letters, watermark, logo, signature, cartoon, anime, cute, chibi, bright saturated colors, visible face, blurry, low resolution, frame, border`
- **Pós-produção:** recortar a faixa 3:1 que mantenha o elemento principal e o chão do herói, reduzir para **1536x512** e salvar em **WebP qualidade 80** (fica em torno de 20 a 60 KB) em `static/art/banners/<id da história>.webp`.
- **Ligar no jogo:** acrescentar o id em `IMAGENS` de `app/banners.py`. Ato fechado continua mostrando a névoa, nunca a ilustração.

## Prompt-base

Escreva em prosa, em inglês, nesta ordem: estilo, cena e lugar, elemento de luz, ameaça ou mistério, herói, paleta e clima, composição.

```
A dark, cinematic fantasy digital painting, wide panoramic shot of [LUGAR, hora e clima].
[ELEMENTO PRINCIPAL] glows with [LUZ QUENTE], casting long god-rays through [céu/névoa].
[AMEAÇA OU MISTÉRIO no plano do meio].
In the right foreground a lone cloaked hero seen from behind, face hidden, [arma ou objeto],
stands on [chão], rim-lit by that light, cloak moving in the wind.
Painterly brushwork, [PALETA DO MUNDO], volumetric light, [partículas], epic and somber mood,
concept art for a dark fantasy film. Key elements sit in the middle horizontal band;
the lower-left area stays dark and calm.
```

## Variações por mundo

| Mundo | Paleta e clima | Trecho para o prompt |
| --- | --- | --- |
| **Véspera** (porto, farol, sal) | noite azul e sépia, lanternas âmbar, maresia | `muted palette of deep night blue and warm sepia, amber lantern light, salt mist and drizzle` |
| **Cinzário** (maré de cinza, mortos) | cinza e brasa | `muted palette of charcoal grey, blue-black and ember orange, drifting ash and embers` |
| **Avesso** (Poço do Avesso, dungeons) | roxo escuro, luz fria impossível | `palette of deep violet, bruised purple and black, cold lilac glow, impossible geometry, floating debris` |
| **Aquarela** (mundos de tinta) | cores lavadas, ainda sombrio | `washed-out watercolor tones of faded rose, pale teal and ochre, ink bleeding into mist, melancholic` |
| **Metrônomo** (relógios, engrenagens) | bronze e latão | `palette of tarnished bronze, brass and smoky umber, ticking gears, warm furnace light, dust in the air` |

Histórias que cruzam mundos (a saga A Cicatriz do Multiverso) misturam a paleta do lugar com um **rasgo de luz** no céu ou no chão.

## Fase D4: missões da Guilda

- Os prompts estão em `scripts/arte/banners_d4.py`: a Prova, os 9 contratos e as 20 rotinas (4 tipos × 5 mundos). Foram gerados no Space `mcp-tools/Qwen-Image` do Hugging Face, com `HF_TOKEN` no ambiente.
- Uma rotina usa a pintura do tipo e do mundo, sem o rank: `rotina-praga-vespera-e` e `rotina-praga-vespera-s` mostram `rotina-praga-vespera.webp` (`chave_da_imagem` em `app/banners.py`).
- O modelo às vezes devolve faixas escuras de letterbox. `recortar()` tira essas faixas antes do corte 3:1; `--so-recorte` refaz só o recorte a partir dos PNG brutos.
- A gravura de raça para o outro corpo está em `scripts/arte/racas_d4.py`. O script edita a gravura aprovada no Space `Qwen/Qwen-Image-Edit-2511`. Só sobe a gravura que manteve os traços da raça, e ela entra em `OUTRO_CORPO_PRONTO` de `static/retrato.js`.

## Plano de 15/12, item 5: As Fendas do Chamado e Os Herdeiros do Inverno Parado

- 14 pinturas (capa e 6 atos de cada saga), geradas em 15/12/2026 com `python scripts/arte/banners_d4.py <chave>`. A chave de um ato é `<saga>:<n>` e o arquivo é `<saga>-<n>.webp`; o script troca o `:` por `-` ao gravar.
- Na primeira rodada, 7 pinturas não mostravam o assunto do ato (criatura, cão de sombra, duelista, colosso das portas) ou traziam texto pintado. Foram refeitas; o duelista (ato 3 de Fendas) e o colosso (ato 6 de Fendas) só saíram depois de deixar o prompt mais explícito.
- Sementes das versões que entraram (o Space sorteia a semente; com ela e o prompt dá para refazer):

| Chave | Semente | Chave | Semente |
| --- | --- | --- | --- |
| `fendas-do-chamado` | 494889783 | `herdeiros-do-inverno-parado` | 1612552136 |
| `fendas-do-chamado:1` | 2059509937 | `herdeiros-do-inverno-parado:1` | 1923690296 |
| `fendas-do-chamado:2` | 1780438679 | `herdeiros-do-inverno-parado:2` | 338861600 |
| `fendas-do-chamado:3` | 1126495694 | `herdeiros-do-inverno-parado:3` | 1150235411 |
| `fendas-do-chamado:4` | 453514258 | `herdeiros-do-inverno-parado:4` | 1622956347 |
| `fendas-do-chamado:5` | 261907887 | `herdeiros-do-inverno-parado:5` | 187500098 |
| `fendas-do-chamado:6` | 387619306 | `herdeiros-do-inverno-parado:6` | 1547944663 |

## Plano de 15/12, segunda rodada, item 2: as pinturas pendentes dos ranks A e S

- 46 pinturas geradas em 15/12/2026 com `python scripts/arte/banners_d4.py <chave>`, no mesmo prompt-base e nas mesmas variações por mundo: capa e 6 atos de cinco sagas (Os Quatro Mestres antes do Ocaso, A Companhia que Bebe a Terra, O Dia em que Véspera Caiu, O Pacto das Lanternas Acesas e A Legião que Ninguém Conta), as 9 missões solo novas dos ranks A e S e as capas e noites de A Prova dos Novatos.
- A cota diária de GPU do Space acabou antes do fim. As 26 que faltam (as 6 campanhas do topo, o Festival das Academias, a segunda noite da Prova dos Novatos e o contrato Pedágio da Vila Seca) estão listadas em `tests/test_pinturas_completas.py` e saem na próxima rodada, com os prompts que já estão no script.
- Sementes das versões que entraram:

| Chave | Semente | Chave | Semente |
| --- | --- | --- | --- |
| `missao-pedido-que-vira-vidro` | 503952233 | `pacto-das-lanternas-acesas:1` | 573574445 |
| `quatro-mestres-antes-do-ocaso` | 2060905620 | `pacto-das-lanternas-acesas:2` | 451481905 |
| `quatro-mestres-antes-do-ocaso:1` | 1403958402 | `pacto-das-lanternas-acesas:3` | 1690358733 |
| `quatro-mestres-antes-do-ocaso:2` | 493340552 | `pacto-das-lanternas-acesas:4` | 2061895062 |
| `quatro-mestres-antes-do-ocaso:3` | 992269492 | `pacto-das-lanternas-acesas:5` | 2015525239 |
| `quatro-mestres-antes-do-ocaso:4` | 1180729333 | `pacto-das-lanternas-acesas:6` | 93359235 |
| `quatro-mestres-antes-do-ocaso:5` | 664969362 | `legiao-que-ninguem-conta` | 2144067052 |
| `quatro-mestres-antes-do-ocaso:6` | 1547945212 | `legiao-que-ninguem-conta:1` | 713990174 |
| `companhia-que-bebe-a-terra` | 195024812 | `legiao-que-ninguem-conta:2` | 1797728243 |
| `companhia-que-bebe-a-terra:1` | 1089647786 | `legiao-que-ninguem-conta:3` | 1738311999 |
| `companhia-que-bebe-a-terra:2` | 855634968 | `legiao-que-ninguem-conta:4` | 303406618 |
| `companhia-que-bebe-a-terra:3` | 1312122369 | `legiao-que-ninguem-conta:5` | 1188166560 |
| `companhia-que-bebe-a-terra:4` | 677800448 | `legiao-que-ninguem-conta:6` | 1533669265 |
| `companhia-que-bebe-a-terra:5` | 1226568674 | `missao-casa-das-criancas-de-ferro` | 588154978 |
| `companhia-que-bebe-a-terra:6` | 1373961652 | `missao-menina-que-segura-a-tempestade` | 809024935 |
| `dia-em-que-vespera-caiu` | 811178520 | `missao-homem-que-desfia-os-anos` | 452302024 |
| `dia-em-que-vespera-caiu:1` | 1391529082 | `missao-casa-que-anda-sobre-a-tinta` | 1791695570 |
| `dia-em-que-vespera-caiu:2` | 955141603 | `missao-palavra-que-o-comendador-levou` | 520122879 |
| `dia-em-que-vespera-caiu:3` | 1464153309 | `missao-tres-que-cavam-a-cinza` | 425478504 |
| `dia-em-que-vespera-caiu:4` | 934949786 | `missao-camaras-do-relogio-que-testa` | 774486518 |
| `dia-em-que-vespera-caiu:5` | 1851949881 | `missao-escada-que-fura-o-teto-do-rasgo` | 1542280397 |
| `dia-em-que-vespera-caiu:6` | 40395465 | `grupo-provas-dos-novatos` | 1673536527 |
| `pacto-das-lanternas-acesas` | 276713623 | `grupo-provas-1` | 1766601163 |

### Fase 1d+1e (18/12/2026): as 37 que faltavam e as fora do padrão refeitas

Pedido da Sasa: pintar o que faltava e refazer as que saíram do padrão (faixas pretas, letras ou números pintados,
cartaz com texto, cena chapada ou escura demais, sem o herói). Os prompts que pediam texto foram reescritos e o
prompt negativo passou a barrar números, placas e faixas. Sementes das versões que entraram:

| Chave | Semente | Chave | Semente |
| --- | --- | --- | --- |
| `contrato-pedagio-da-vila-seca` | 1104663351 | `grupo-patibulo-3` | 288740671 |
| `grupo-torre-das-cartas-vivas` | 708402232 | `grupo-provas-2` | 247763459 |
| `grupo-torre-cartas-1` | 1915931108 | `grupo-festival-das-academias` | 1169735190 |
| `grupo-torre-cartas-2` | 2004009275 | `grupo-festival-1` | 1639639086 |
| `grupo-semente-que-cobra` | 1412063593 | `grupo-festival-2` | 66916797 |
| `grupo-semente-1` | 714036474 | `descida-das-sete-cobrancas` | 2117715966 |
| `grupo-semente-2` | 1973410341 | `descida-das-sete-cobrancas:1` | 959227927 |
| `grupo-saloes-do-avesso` | 378700132 | `descida-das-sete-cobrancas:2` | 1800281622 |
| `grupo-saloes-1` | 1710162594 | `descida-das-sete-cobrancas:3` | 1703754371 |
| `grupo-saloes-2` | 141547310 | `descida-das-sete-cobrancas:4` | 1893186308 |
| `grupo-saloes-3` | 1388993860 | `descida-das-sete-cobrancas:5` | 1478332041 |
| `grupo-horas-vazias-do-areal` | 470193339 | `descida-das-sete-cobrancas:6` | 680703074 |
| `grupo-horas-vazias-1` | 1706978669 | `avesso-da-costura-2` | 1632856780 |
| `grupo-horas-vazias-2` | 1869356188 | `coroa-de-ferrugem-1` | 696848818 |
| `grupo-horas-vazias-3` | 890918076 | `grupo-serpe-1` | 1198424087 |
| `grupo-rachadura-na-bigorna` | 1855574988 | `herdeiro-da-areia-lenta-1` | 903541974 |
| `grupo-bigorna-1` | 490006248 | `legiao-que-ninguem-conta:6` | 1109798803 |
| `grupo-bigorna-2` | 1935027694 | `legiao-que-ninguem-conta:5` | 518002143 |
| `grupo-bigorna-3` | 1165140654 | `quatro-mestres-antes-do-ocaso:1` | 1203989324 |
| `grupo-fiandeira-atras-das-linhas` | 560215792 | `quatro-mestres-antes-do-ocaso:5` | 503358267 |
| `grupo-fiandeira-1` | 2109644239 | `missao-casa-das-criancas-de-ferro` | 687912629 |
| `grupo-fiandeira-2` | 1961770394 | `missao-tres-que-cavam-a-cinza` | 1035107445 |
| `grupo-praca-do-patibulo` | 1844507907 | `dia-em-que-vespera-caiu:2` | 980689695 |
| `grupo-patibulo-1` | 106934505 | `grupo-escadaria-doze-horas` | 212887470 |
| `grupo-patibulo-2` | 773490927 |  | |
