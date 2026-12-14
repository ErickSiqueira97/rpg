# Licenças de bibliotecas e recursos de terceiros

Só entram no jogo recursos com licença MIT, ISC, Zlib ou CC0. Cada novo arquivo de terceiros é
registrado aqui com a origem exata, a licença e o peso que acrescenta. Arte gerada com IA também entra
aqui, com o modelo, a licença dele e onde estão os prompts para gerar de novo.

| Arquivo | Origem | Licença | Peso | Observação |
| --- | --- | --- | --- | --- |
| `static/vendor/three-0.170.0.module.min.js` | three.js 0.170.0 (npm) | MIT (`static/vendor/LICENSE-three.txt`) | 691.648 B (≈ 170 KB gzip) | Núcleo. Já existia. |
| `static/vendor/cannon-es-0.20.0.js` | cannon-es 0.20.0 (npm) | MIT (`static/vendor/LICENSE-cannon-es.txt`) | 346.256 B | Física dos dados. Já existia. |
| `static/vendor/three-r170-addons/RoomEnvironment.js` | three.js tag `r170`, `examples/jsm/environments/RoomEnvironment.js` | MIT (`static/vendor/LICENSE-three.txt`) | 3.823 B (≈ 1,3 KB gzip) | Sala de estúdio para o reflexo dos dados (Etapa 2). Única mudança: o `import` de `'three'` aponta para `../three-0.170.0.module.min.js`, porque o jogo não tem importmap. |
| `static/mesa/recursos/texturas/pedra-256.jpg` | ambientCG [Marble012](https://ambientcg.com/view?id=Marble012), 1K-JPG, mapa Color reduzido para 256 px em tons de cinza | CC0 ([licença](https://docs.ambientcg.com/license/)) | 11.335 B | Veio de pedra do dado Pedra Rúnica (Etapa 2.3). Baixado só quando esse dado aparece. |
| `static/mesa/recursos/ambiente/estudio-1k.jpg` | Poly Haven [studio_small_03](https://polyhaven.com/a/studio_small_03), `studio_small_03_1k.hdr` (1,7 MB), convertido para JPG 1024×512 com tone mapping Reinhard | CC0 ([licença](https://polyhaven.com/license)) | 46.513 B | Reflexo dos dados só na qualidade alta (Etapa 2.2). Em JPG para não precisar do RGBELoader (addon) e pesar 46 KB em vez de 1,7 MB. |
| `static/mesa/recursos/sons/rolar-um.mp3` | Kenney [Casino Audio](https://kenney.nl/assets/casino-audio), `die-throw-2.ogg`, convertido para MP3 mono 64 kbps | CC0 (`License.txt` do pacote) | 5.686 B | Um dado rolando (Etapa 3.3). |
| `static/mesa/recursos/sons/rolar-varios.mp3` | Kenney Casino Audio, `dice-throw-1.ogg`, MP3 mono 64 kbps | CC0 | 5.686 B | Vários dados rolando. |
| `static/mesa/recursos/sons/critico.mp3` | Kenney [Interface Sounds](https://kenney.nl/assets/interface-sounds), `confirmation_001.ogg` (sobe de tom), MP3 mono 64 kbps | CC0 (`License.txt` do pacote) | 2.969 B | Crítico. |
| `static/mesa/recursos/sons/falha.mp3` | Kenney Interface Sounds, `minimize_006.ogg` (desce de tom, suave), MP3 mono 64 kbps | CC0 | 3.596 B | Falha crítica. |
| `static/mesa/recursos/texturas/pedra-512.jpg` | ambientCG Marble012, 1K-JPG, Color reduzido para 512 px em tons de cinza | CC0 | 39.558 B | Mesas Pedra Rúnica (pedra escura) e Obsidiana (mármore negro, por diferença). Etapa 4. |
| `static/mesa/recursos/texturas/madeira-512.jpg` | ambientCG [Wood051](https://ambientcg.com/view?id=Wood051), 1K-JPG, Color reduzido para 512 px | CC0 | 24.342 B | Mesa Convés (madeira de navio clara). |
| `static/mesa/recursos/texturas/tecido-512.jpg` | ambientCG [Fabric048](https://ambientcg.com/view?id=Fabric048), 1K-JPG, Color reduzido para 512 px em tons de cinza | CC0 | 15.530 B | Feltro verde da Taverna e veludo azul do Observatório. |
| Ícones da barra de baixo e das abas do lobby (`static/index.html`, `#tela-tab-*`) | Desenho próprio na grade de 24 px (UX5-03). O de Duelos (espadas cruzadas) segue a geometria do ícone `swords` do [Lucide](https://lucide.dev/icons/swords) | Próprio; Lucide é ISC ([licença](https://lucide.dev/license)) | < 1 KB, embutido no HTML | Traço 1.75, pontas redondas, cabeças em `<circle>`. |
| `static/emblemas/<liga>-{512,256,96}.webp` (7 ligas × 3 tamanhos) | Gerados com o modelo [Qwen/Qwen-Image](https://huggingface.co/Qwen/Qwen-Image), sem LoRA, pelo Space [mcp-tools/Qwen-Image](https://huggingface.co/spaces/mcp-tools/Qwen-Image) no Hugging Face, em 13/12/2026; aprovados pelo Erick. Prompts, sementes e acabamento (recorte, escala e brilho) em `scripts/arte/emblemas/` | Arte do projeto. O modelo é Apache-2.0 ([licença](https://huggingface.co/Qwen/Qwen-Image)); nenhum arquivo de terceiros entra no repositório | 498.508 B no total (7 × 512 = 341.560 B) | Emblemas das ligas do painel de Rankings (PR #189). Só baixam quando o painel abre. Detalhes em `docs/rankings.md`. |

Não entraram no repositório: os zips originais, os mapas Normal/Roughness/Displacement/AO, os
arquivos .blend/.usdc/.mtlx, o `.hdr` original e `Metal032` (nenhum dado ou mesa do jogo é de metal).
