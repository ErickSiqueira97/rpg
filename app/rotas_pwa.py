"""Arquivos da PWA na raiz do site (passo 1 do empacotamento Android por TWA; kit da Missão 11).

O Bubblewrap e o Chrome procuram estes arquivos em URLs fixas na raiz: o manifesto, o service worker (que só
controla a raiz se for servido dela) e os ícones. Os arquivos moram em ``static/pwa/`` e ``static/icons/``;
aqui ficam só as rotas, no mesmo padrão do ``/favicon.ico``.

- ``/manifest.webmanifest``: ``application/manifest+json``.
- ``/sw.js``: ``application/javascript`` e ``Cache-Control: no-cache`` (o navegador sempre confere a versão
  nova do service worker). O sw.js não guarda nada em cache: só mostra a página de reconexão quando uma
  navegação falha sem internet.
- ``/pwa-register.js``: registra o sw.js.
- ``/icons/<nome>.png``: só os quatro ícones do manifesto; qualquer outro nome é 404.
- ``/.well-known/assetlinks.json``: o Digital Asset Links com o SHA-256 do certificado de assinatura do app
  no Google Play — é ele que faz o TWA abrir em tela cheia, sem a barra do navegador.
"""

from __future__ import annotations

from fastapi.responses import FileResponse, Response

PWA = "static/pwa"
ICONES = "static/icons"
NOME_DOS_ICONES = frozenset({"icon-192.png", "icon-512.png", "icon-maskable-192.png", "icon-maskable-512.png"})
SEM_CACHE = {"Cache-Control": "no-cache"}


def instalar(app) -> None:
    @app.api_route("/manifest.webmanifest", methods=["GET", "HEAD"], include_in_schema=False)
    async def manifesto():
        return FileResponse(f"{PWA}/manifest.webmanifest", media_type="application/manifest+json", headers=SEM_CACHE)

    @app.api_route("/sw.js", methods=["GET", "HEAD"], include_in_schema=False)
    async def service_worker():
        return FileResponse(f"{PWA}/sw.js", media_type="application/javascript", headers=SEM_CACHE)

    @app.api_route("/pwa-register.js", methods=["GET", "HEAD"], include_in_schema=False)
    async def registro():
        return FileResponse(f"{PWA}/pwa-register.js", media_type="application/javascript", headers=SEM_CACHE)

    @app.api_route("/.well-known/assetlinks.json", methods=["GET", "HEAD"], include_in_schema=False)
    async def assetlinks():
        return FileResponse(f"{PWA}/assetlinks.json", media_type="application/json", headers=SEM_CACHE)

    @app.api_route("/icons/{nome}", methods=["GET", "HEAD"], include_in_schema=False)
    async def icone(nome: str):
        if nome not in NOME_DOS_ICONES:
            return Response(status_code=404)
        return FileResponse(f"{ICONES}/{nome}", media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})
