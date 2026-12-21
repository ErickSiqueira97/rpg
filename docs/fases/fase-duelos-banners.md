# Fase: banners aprovados na tela de Duelos

Branch `caju/duelos-banners`, base `main` em `02966a1`. Frente orquestrada pelo Caju; pedido do Erick em 21/12
("as 3 imagens dessa tela"). Este documento é o checkpoint vivo da frente.

## O que muda para o jogador

Na aba Duelos, cada modo ganha a sua pintura no topo do cartão:

- **Amistoso** — pintura a óleo, cavaleiros de costas no pátio (`banner-amistoso-v2.png`).
- **Ranqueada** — arena à noite com o clarão azul entre os guerreiros (`banner-ranqueado-v1.png`, a v1 escolhida
  pelo Erick às 20:30; a v2 das espadas cruzadas **não** entra).
- **Treino** — herói e bonecos de treino ao entardecer (`banner-treino-v1.png`).

Registro das escolhas: `~/workspace/proactivity/duelos-tela-21-12/aprovacoes.md`.

## Plano

1. [x] Doc da fase commitado antes do código (este arquivo).
2. [ ] Gerar os 3 pares WebP (1536×512 cheia + 768×256 leve) a partir das origens 2688×1536, recorte 3:1
   preservando o sujeito. Script pontual **fora do repo** (`~/workspace/orquestracao-claude/tmp-testes/duelos-banners/converter.py`):
   é uma conversão única de 3 arquivos; o repo não tem um conversor genérico de PNG→banner e criar um agora seria
   código sem segundo uso. Nomes: `duelo-amistoso`, `duelo-ranqueada`, `duelo-treino` (+ `-768`).
3. [ ] Plugar no `static/index.html`: `<img>` leve como primeiro filho de `#desafio-form`, `#ranqueada` e
   `#treino`, no padrão das outras imagens estáticas do HTML (`-768.webp?v=1`, `width/height`, `alt`,
   `loading="lazy"`, `decoding="async"`). Alt em pt-BR descrevendo a cena.
4. [ ] CSS mínimo no bloco de Duelos do `static/gravura.css`: a arte encosta nas bordas do cartão (sangra o padding),
   sem borda própria (regra 10: a única borda continua sendo a do cartão, o elemento folha), proporção 3:1,
   `object-fit: cover`. Nenhum hex novo.
5. [ ] Guardas: `scripts/ux/checar-duelos.mjs` confere os 3 banners (carregados, 3:1, dentro do cartão do seu modo,
   com alt) e conta a arte como conteúdo na medida de vão interno; teste pytest de HTML fixando as 3 artes nos 3 modos.
6. [ ] Procedência no `LICENSES-ASSETS.md`; item no `docs/mapa-do-que-falta.md` marcado com o número do PR.
7. [ ] Verificação local completa (pytest focado + vizinhança, ruff, catraca, checadores de tela em 360×640,
   412×892 e 1366×768 + `checar-duelos.mjs`, capturas dos 3 modos, peso dos 6 WebP).
8. [ ] Push, PR aberto, op na `fila-publicacao.json`, doc fechado.

## Checkpoint

- Passo 1 feito (doc commitado). Próximo: passo 2 (conversão).
