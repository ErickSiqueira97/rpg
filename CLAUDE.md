# Regras para o Claude neste repositório

## three.js: a versão é a do `static/vendor/`, não a das skills

- O jogo usa **three.js 0.170.0**, vendorizado em `static/vendor/three-0.170.0.module.min.js` e importado por caminho relativo (`static/mesa/render3d.js`). Não há npm, bundler nem importmap.
- **Nunca atualize, troque ou baixe outra versão do three.js** (nem do `cannon-es-0.20.0.js`) sem a Sasa pedir e testar no celular antes. `tests/test_mesa_entrega.py` confere o tamanho exato desses arquivos.
- As skills em `.claude/skills/threejs-*` miram o **r186**. Use-as para técnica (PBR, luz, texturas, desempenho), mas antes de usar qualquer classe ou método, confira que ele existe na 0.170. Exemplos do que muda entre as versões: `HDRLoader` (r186) era `RGBELoader` na 0.170; `Timer` e `RenderPipeline` não existem no núcleo da 0.170; o `Clock` ainda é o padrão na 0.170.
- O vendor tem **só o núcleo** do three. Pós-processamento (`EffectComposer`, bloom), `RoomEnvironment`, loaders de glTF/HDR e outros addons **não estão** no repositório. Se um addon for mesmo necessário, ele precisa vir da tag `r170` (`examples/jsm/...`), vendorizado ao lado do núcleo, e a decisão é da Sasa.
- A física dos dados é o **cannon-es 0.20** vendorizado. A skill `threejs-physics` fala de Rapier: use só as regras gerais dela (passo fixo, colisores simples, limpeza) e não troque de motor.
- O jogo roda em **WebGL no celular**. Não use `WebGPURenderer`, TSL nem node materials, mesmo que a skill recomende. Mantenha o caminho de aparelho fraco (`baixa`) do `render3d.js`: pixel ratio 1, sem antialias, `low-power`.

## Origem das skills

- `threejs-particles`, `threejs-audio`, `threejs-physics`, `threejs-accessibility`, `threejs-testing` e `threejs-debugging` vêm de [cesartevisual/threejs-skills](https://github.com/cesartevisual/threejs-skills), commit `84f9bcb`, licença MIT (`.claude/skills/LICENSE-threejs-skills-cesartevisual.txt`). Copiadas sem alteração. As outras 18 desse repositório ficaram de fora por repetir as do CloudAI-X ou não servirem ao jogo (WebGPU, XR, React, mapas, visualizador de produto).
- As demais `threejs-*` vêm de [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills), commit `0e18186`, licença MIT (`.claude/skills/LICENSE-threejs-skills-cloudai-x.txt`). Foram copiadas sem alteração, exceto `threejs-react-three-fiber`, que ficou de fora porque o jogo não usa React.

## Mapa do que falta

- No início de cada fase nova, antes de propor conteúdo, leia `docs/mapa-do-que-falta.md`. Ao entregar um item, marque `[x]` lá no mesmo PR e cite o número do PR.
