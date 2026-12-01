# Logo do RPG Multiverso

Emblema: d20 de pedra rúnica (as cores da mesa de dados do jogo) com a fenda dourada — a Cicatriz do Multiverso — dentro de um anel de bússola, como os mapas do jogo. Nome em IM Fell English SC (a fonte dos títulos do jogo) e lema em EB Garamond Itálico, convertidos em contornos: os SVGs não dependem de fonte instalada.

## Arquivos (`saida/`)

| Arquivo | Uso |
|---|---|
| `logo-vertical-escuro.svg` / `-claro.svg` | Logo principal, para fundo escuro / fundo claro (pergaminho) |
| `logo-horizontal-escuro.svg` / `-claro.svg` | Cabeçalhos, banners, capa de redes |
| `emblema-escuro.svg` / `-claro.svg` | Só o emblema (avatar, marca d'água, selo) |
| `icone-app.svg` | Ícone de app (quadrado arredondado) |
| `icone-pequeno.svg` | Versão simplificada para 48 px ou menos (favicon) |
| `png/` | Os mesmos em PNG com fundo transparente: logos 1600/2400 px, emblemas 1024, ícones 512/192/180, favicons 48/32/16 |
| `previa.png` | Todas as versões sobre os fundos do jogo |

Cores: tinta `#ecdfc4` / `#2b1d12`, ouro `#cfa94a` / `#9a7424`, brilho da fenda `#ffd98a`, pedra `#2b2436`–`#4a3d5e`.

## Regerar

```
npm install
node gerar-logo.mjs
```

Usa o Chrome headless baixado pelo projeto do vídeo (`../video`, `npx remotion browser ensure`) para gerar os PNGs. Fontes em `fontes/` (SIL Open Font License, textos da licença incluídos).
