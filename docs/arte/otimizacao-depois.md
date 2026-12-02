# Imagens: depois da otimização (02/12/2026)

Mesmas condições de `otimizacao-antes.md` (mesma conta e dados, cache vazio em origem nova, 1280×800).

## Antes e depois

| Tela | Antes (9858e93) | Depois da 1ª rodada (de4f4ad) | Depois desta rodada |
|---|---|---|---|
| Lobby, 1ª visita: arquivos | 44 | 35 | 35 |
| Lobby, 1ª visita: KB pela rede | 483 | 210 | 210 |
| Lobby, 1ª visita: KB de imagens | 326 | 49 | 49 |
| Lobby, voltando ao site: idas ao servidor | 43 | **0** | **0** |
| Loja › Equipamentos ao abrir: ícones baixados | 87 | 87 | **23** (os visíveis e mais uma fileira) |
| Loja › Equipamentos ao abrir: KB | 115 | 178* | 88* |
| `.webp`: Content-Type | `application/octet-stream` (staging) | igual | **`image/webp`** |

\* Inclui os 63 KB do mapa da missão, que agora só baixa quando aparece: na loja ele é o fundo do
tabuleiro "Carta" na aba Visuais. Antes vinha no lobby e já estava em cache ao abrir a loja.

Meta do prompt: lobby e inventário com menos de ~600 KB de imagens na primeira carga. Ficou em
49 KB de imagens no lobby (com a mochila e o boneco) e o resto sob demanda.

## O que foi feito (na ordem do prompt)

0. **Cache e headers:** tudo que é pedido com `?v=` (CSS, JS, mapa e arte de IA, com o hash dos
   derivados) sai com `public, max-age=31536000, immutable`; imagens sem versão, um dia
   (+ uma semana servindo a cópia guardada); HTML continua `no-cache`. `.webp`, `.avif`, `.svg` e
   `.woff2` registrados no `mimetypes` do app (o `.webp` sai como `image/webp`). gzip já estava
   ligado no app.
1. **Tamanho certo:** ícones em 64 px (128 px em tela retina, por `srcset`), retratos de 192 px
   nas cartas pequenas e de 384 px na carta grande, banners de 768 px nos cartões. Nenhum original
   é servido.
2. **Formato:** WebP — ícones q80 (maior: 12,6 KB), retratos q74 (maior: 41,7 KB), banners leves
   q78. Teste trava ícone > 13 KB, retrato > 45 KB e banner leve > 40 KB.
3. **Lazy:** `<img>` de ícone e `<image>` de banner, mapa e retrato só baixam quando chegam perto
   da tela. Na loja e na mochila o observador usa a própria área que rola, com uma fileira de
   antecedência; a gravura do login não baixa para quem já está logado. `width`, `height`, `alt` e
   `decoding` em todas (teste novo para o HTML).
4. **Cache HTTP:** ver item 0 (ETag/Last-Modified já existiam).
5. **Requisições:** a loja abre com ~23 ícones em vez de 87; a mochila, só com os visíveis.
6. **Placeholder:** fundo de papel `#EADFC4` no lugar de cada imagem enquanto carrega (sem spinner).
7. **Sprites:** não feito. Com cache de um ano e carga sob demanda, o número de pedidos deixou de
   ser o gargalo; um sprite obrigaria a baixar a categoria inteira para mostrar um ícone.
8. **Fallbacks:** sem arte ou com erro de rede, volta o SVG (ícone) ou o estudo (retrato); um 404
   não trava a tela.

## O que ainda pesa

- **`static/art/mapa.svg`** (63 KB com gzip): é a carta grande do mapa da missão e o fundo do
  tabuleiro "Carta" na loja. Uma versão em WebP para a miniatura da loja tiraria ~60 KB dali.
- **Brotli:** o app só faz gzip. O CSS e o JS ficariam ~15% menores com brotli; dá para ligar
  no proxy (Traefik do Easypanel tem compressão) ou com um middleware no app (nova dependência).
- **CDN grátis na frente** (ex.: Cloudflare no plano gratuito): com o cache longo que o app já
  manda, a CDN serve imagens, CSS e JS de perto do jogador e o servidor só responde HTML e API.
  Precisa só apontar o DNS do domínio para a Cloudflare.
- **Conferir no staging** depois do deploy: `cache-control` longo nas URLs com `?v=` e
  `content-type: image/webp` nos `.webp` (se o proxy reescrever headers, ajustar lá).
