'use strict';

const OFFLINE_HTML = `<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta
      name="viewport"
      content="width=device-width, initial-scale=1"
  >
  <meta name="theme-color" content="#101014">
  <title>Sem conexão | RPG Multiverso</title>
  <style>
    * {
        box-sizing: border-box;
    }

    body {
        margin: 0;
        min-height: 100vh;
        min-height: 100dvh;
        display: grid;
        place-items: center;
        padding: 24px;
        background: #101014;
        color: #f3efe6;
        font-family: system-ui, sans-serif;
        text-align: center;
    }

    main {
        max-width: 420px;
    }

    h1 {
        color: #d4af37;
        font-size: 26px;
    }

    p {
        line-height: 1.6;
        color: #d1d1d1;
    }

    a {
        display: inline-block;
        margin-top: 16px;
        padding: 14px 24px;
        border-radius: 8px;
        background: #d4af37;
        color: #101014;
        text-decoration: none;
        font-weight: 700;
    }
  </style>
</head>
<body>
  <main>
    <h1>Estamos sem conexão</h1>
    <p>
      Verifique sua internet e tente novamente
      para continuar a aventura.
    </p>
    <a href="/">Tentar novamente</a>
  </main>
</body>
</html>`;

self.addEventListener('install', (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', (event) => {
  const request = event.request;

  if (request.method !== 'GET') {
    return;
  }

  if (request.mode !== 'navigate') {
    return;
  }

  const url = new URL(request.url);

  if (url.origin !== self.location.origin) {
    return;
  }

  event.respondWith(
    fetch(request).catch(() => {
      return new Response(OFFLINE_HTML, {
        status: 200,
        headers: {
          'Content-Type': 'text/html; charset=utf-8',
          'Cache-Control': 'no-store'
        }
      });
    })
  );
});
