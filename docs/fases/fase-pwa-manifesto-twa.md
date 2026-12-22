# Fase: PWA do site — passo 1 do empacotamento Android (TWA)

Frente da conta 3, worktree `rpg-pwa-twa`, branch `caju/pwa-manifesto-twa`, base `main` 6d0bcb9.
Fonte: kit da Missão 11 do Astra (`kit-empacotamento-astra-missao11.pdf`, seções 2 e 3), pacote
`br.com.rpgmultiverso`. Esta frente publica **só a parte web** do kit. Push e PR ficam com a mesa (Caju).

## Escopo

1. `/manifest.webmanifest` com o conteúdo do kit, `Content-Type: application/manifest+json`.
2. Ícones `/icons/icon-{192,512}.png` e `/icons/icon-maskable-{192,512}.png`, derivados do oficial
   `icone-play-store-512.png`.
3. `/sw.js` (network-first, página de reconexão, sem cache de dados, sem interceptar POST/PUT/PATCH/DELETE)
   com `application/javascript` + `Cache-Control: no-cache`, e `/pwa-register.js`.
4. `<head>` do `index.html`: manifesto, theme-color, icon, apple-touch-icon, pwa-register.
5. Fora: `/.well-known/assetlinks.json` (o fingerprint só existe depois da primeira subida no Console).
6. Testes: manifesto, sw.js, ícones (existem e têm o tamanho certo), página base referencia o manifesto.

## Checkpoint (fonte da verdade)

- [x] Passo 0 — kit lido (seções 2.1–2.4 e 3.1–3.3), padrão de rota de raiz achado (`/favicon.ico` e `/` em
      `app/factory.py`, arquivos em `static/`).
- [ ] Passo 1 — ícones gerados e conferidos na máscara.
- [ ] Passo 2 — manifesto, sw.js, pwa-register.js e rotas de raiz (`app/rotas_pwa.py`).
- [ ] Passo 3 — `<head>` da página base.
- [ ] Passo 4 — testes, ruff, catraca.

## Decisões e divergências do kit (nomeadas)

- (preenchido a cada passo)
