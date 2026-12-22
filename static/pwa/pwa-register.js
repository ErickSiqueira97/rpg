'use strict';

if ('serviceWorker' in navigator) {
  window.addEventListener('load', async () => {
    try {
      await navigator.serviceWorker.register('/sw.js', {
        scope: '/',
        updateViaCache: 'none'
      });
    } catch (error) {
      console.error(
        'Falha ao registrar o service worker:',
        error
      );
    }
  });
}
