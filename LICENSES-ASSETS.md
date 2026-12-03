# Licenças de bibliotecas e recursos de terceiros

Só entram no jogo recursos com licença MIT, ISC, Zlib ou CC0. Cada novo arquivo de terceiros é
registrado aqui com a origem exata, a licença e o peso que acrescenta.

| Arquivo | Origem | Licença | Peso | Observação |
| --- | --- | --- | --- | --- |
| `static/vendor/three-0.170.0.module.min.js` | three.js 0.170.0 (npm) | MIT (`static/vendor/LICENSE-three.txt`) | 691.648 B (≈ 170 KB gzip) | Núcleo. Já existia. |
| `static/vendor/cannon-es-0.20.0.js` | cannon-es 0.20.0 (npm) | MIT (`static/vendor/LICENSE-cannon-es.txt`) | 346.256 B | Física dos dados. Já existia. |
| `static/vendor/three-r170-addons/RoomEnvironment.js` | three.js tag `r170`, `examples/jsm/environments/RoomEnvironment.js` | MIT (`static/vendor/LICENSE-three.txt`) | 3.823 B (≈ 1,3 KB gzip) | Sala de estúdio para o reflexo dos dados (Etapa 2). Única mudança: o `import` de `'three'` aponta para `../three-0.170.0.module.min.js`, porque o jogo não tem importmap. |
