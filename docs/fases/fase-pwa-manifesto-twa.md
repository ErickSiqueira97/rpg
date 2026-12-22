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
- [x] Passo 1 — ícones em `static/icons/` (commit 427737c). icon-512 = cópia byte a byte do oficial (302.597 B);
      icon-192 = Lanczos (46.355 B); icon-maskable-512 = d20 em 384×384 centralizado sobre preto (180.900 B);
      icon-maskable-192 = redução do maskable (28.974 B). Conferido com máscara circular de raio 40%.
- [x] Passo 2 — `static/pwa/{manifest.webmanifest,sw.js,pwa-register.js}` verbatim do kit e `app/rotas_pwa.py`
      (rotas `/manifest.webmanifest`, `/sw.js`, `/pwa-register.js`, `/icons/<nome>`), instalado no `factory.py`
      ao lado do `/favicon.ico` (commit c174c36).
- [x] Passo 3 — `<head>` do `index.html` com manifesto, theme-color, icon PNG 192, apple-touch-icon e
      `pwa-register.js` defer (commit 7f06c91).
- [x] Passo 4 — provas:
  - `tests/test_pwa.py` + `tests/test_pequenos_regressao.py`: 13/13.
  - Vizinhança (81 arquivos que tocam index.html, `/`, favicon, cabeçalhos, estáticos, inclusive
    `test_peso_do_front.py` e `test_seguranca_conta.py`): 962/962 em 276 s.
  - `ruff check app tests scripts`: ok. `python scripts/catraca.py`: 54 funções acima de 12 (igual), mypy do
    motor 0 erros. `node --check` nos dois JS: ok.
  - Chromium (Playwright, 360×640, servidor local fake): `Page.getAppManifest` sem erros,
    `getInstallabilityErrors` = [], SW com scope `/` controlando a página depois do reload, e offline a
    navegação mostra "Estamos sem conexão"; 0 erros de JavaScript.

**Fase concluída na parte web.** Push e PR ficam com a mesa.

## Decisões e divergências do kit (nomeadas)

1. **Maskable em 384×384, não 360×360.** O kit dá 360 como ponto de partida conservador e pede conferência
   visual. Medido: a ponta mais distante do d20 fica a 247,5 px do centro no original; com 360 ficaria a
   174 px (dado pequeno, 85% da zona segura), com 384 fica a 186 px (91% do raio seguro de 204,8 px, folga
   de ~19 px). `test_pwa.py` trava o raio entre 160 e 204,8 px.
2. **Pillow em vez de ImageMagick** (não há `magick` na máquina): mesmo filtro Lanczos, mesmas medidas,
   PNG com `optimize=True` nos derivados. O icon-512 é cópia exata (cmp idêntico).
3. **Favicon substituído** como o kit pede ("substituir os valores existentes para evitar duplicidade"): o
   `<link rel="icon">` SVG da moeda de runa saiu do `index.html`. O teste antigo que exigia esse link
   (`test_favicon_responde_com_arte_do_jogo`) passou a exigir o ícone novo e a ausência do antigo — mudou o
   requisito, não se afrouxou a checagem. Ficaram como estavam, fora do escopo: `/favicon.ico` (moeda de
   runa), `admin.html` e `changelog.html` (ícone SVG).
4. **Cabeçalhos não ditados pelo kit**: manifesto e `pwa-register.js` com `Cache-Control: no-cache` (são URLs
   sem `?v=`, como a página base); ícones com `public, max-age=86400`, igual ao `/favicon.ico`.
5. **Arquivos fora da raiz do disco**: moram em `static/pwa/` e `static/icons/` (também alcançáveis por
   `/static/...`), servidos nas URLs de raiz por rota. O Dockerfile já copia `static/` inteiro.
6. **Peso da primeira tela**: `test_peso_do_front.py` soma só JS/CSS de `/static/`; o `pwa-register.js`
   (≈0,3 KB) vem da raiz e o ícone PNG de 192 (46 KB) é imagem, baixada pelo navegador fora do caminho
   crítico. Nenhum dos dois entra no teto de 240 KB; nomeado aqui para não engordar escondido.
7. **Mapa do que falta**: não há item de PWA/Android em `docs/mapa-do-que-falta.md`; nada a marcar.

## O que falta (fora desta frente)

- `/.well-known/assetlinks.json` com o SHA-256 da chave de assinatura do Play (depois da primeira subida).
  Hoje a URL dá 404 e `test_pwa.py` trava isso até a frente própria.
- Rodar `verificar-pwa.sh` do kit (seção 6.4) contra produção depois do deploy, e conferir o maskable no
  Maskable.app.
- Bubblewrap, keystore de upload, AAB e teste interno (seções 5 a 7 do kit).
