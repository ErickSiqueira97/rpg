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
