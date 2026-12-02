# Imagens: medição antes da otimização (02/12/2026)

Medido localmente com a mesma conta e os mesmos dados (lobby com um herói, duas aventuras e dois
duelos), navegador com cache vazio em uma origem nova, 1280×800. Bytes = o que veio pela rede
(`transferSize`), com gzip quando o servidor comprime. O staging foi medido à parte pelo dono
(ver o fim).

## Versão sem nenhuma otimização (`main` em 9858e93)

| Tela | Arquivos | KB pela rede | Imagens | KB de imagens |
|---|---|---|---|---|
| Lobby (Heróis), 1ª visita | 44 | 483 | 22 | 326 |
| Lobby, voltando ao site | 43 idas ao servidor (304) | 13 | 22 | 6 |
| Loja › Equipamentos, 1ª vez | 92 | 115 | 88 | 102 |

O que mais pesava:

- **Cache:** todo arquivo estático saía com `no-cache`. A cada visita o navegador perguntava ao
  servidor, um por um, se o arquivo tinha mudado (43 idas e voltas só no lobby).
- **Mapa da missão** (`static/art/mapa.svg`, 379 KB; 63 KB com gzip) baixado no lobby, mesmo sem a
  aba Missão aberta.
- **Banners** de 1536 px onde aparecem com até ~700 px.
- **Loja:** os 87 ícones baixavam de uma vez ao abrir Equipamentos (o `loading="lazy"` do
  navegador baixa tudo o que está até ~1250 px da tela, e dentro da lista que rola isso era tudo).

## Staging (medido pelo dono, 02/12/2026)

- `cache-control: no-cache` em JS, CSS, banner e ícones.
- `.webp` saindo como `application/octet-stream` (a imagem `python:3.12-slim` do Docker não tem
  `/etc/mime.types`, então o Python não sabe o tipo do `.webp`).
- gzip funcionando; sem brotli.
- Ícones já leves (adaga: 0,5 / 1,3 / 3,7 KB em 64 / 128 / 256 px); banner da home 16,7 KB.

## Os 20 arquivos de imagem mais pesados servidos

| Arquivo | Tamanho |
|---|---|
| `static/art/mapa.svg` | 379,3 KB (63 KB com gzip) |
| `static/art/mapa-local.svg` | 130,7 KB (27 KB com gzip) |
| `static/img/retratos/racas/sangue_de_dragao-384.webp` | 41,7 KB |
| `static/img/retratos/racas/noturno-384.webp` | 41,7 KB |
| `static/img/retratos/racas/meio_gigante-384.webp` | 34,6 KB |
| `static/art/banners/grupo-corvo-marinho.webp` | 34,4 KB |
| `static/img/retratos/racas/estelar-384.webp` | 33,5 KB |
| `static/img/retratos/racas/morto_andante-384.webp` | 32,9 KB |
| `static/img/retratos/racas/sangue_de_colosso-384.webp` | 32,2 KB |
| `static/img/retratos/racas/humano-384.webp` | 31,9 KB |
| `static/art/banners/livro-do-sal.webp` | 31,1 KB |
| `static/img/retratos/racas/marcado_abissal-384.webp` | 30,8 KB |
| `static/img/retratos/racas/iluminado-384.webp` | 30,5 KB |
| `static/art/banners/cicatriz-do-multiverso-2.webp` | 30,0 KB |
| `static/img/retratos/racas/automato-384.webp` | 28,2 KB |
| `static/img/retratos/racas/pequenino-384.webp` | 28,1 KB |
| `static/art/banners/cicatriz-do-multiverso-4.webp` | 28,0 KB |
| `static/img/retratos/racas/espirito_amaldicoado-384.webp` | 28,0 KB |
| `static/art/banners/grupo-contencao-1.webp` | 27,1 KB |
| `static/art/banners/cicatriz-do-multiverso-5.webp` | 27,0 KB |

Os banners de 1536 px e os retratos de 384 px só aparecem em telas largas ou na carta grande; nos
cartões vão as versões de 768 px e de 192 px. Nenhum original de 864×1152 ou 1024×1024 é servido
(ficam fora do repositório).

Total em disco: ícones 1,8 MB (504 arquivos em 3 tamanhos), retratos 0,9 MB (57 arquivos),
banners 0,5 MB (14 originais + 14 leves). Uploads de jogadores ficam em `data/retratos` (no volume,
até 2 MB cada, vistos só por quem os enviou).
