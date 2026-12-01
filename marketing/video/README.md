# Vídeo de propaganda — RPG Multiverso

Anúncio vertical (1080×1920, 30 fps, ~35 s) feito com [Remotion](https://www.remotion.dev/), com telas reais do jogo e os dados 3D renderizados com a mesma geometria, física e faces da mesa do jogo.

## Roteiro

| Tempo | Cena | Conteúdo |
|---|---|---|
| 0–3,2 s | Gancho | d20 3D rola na mesa de feltro e para no **20** — "20 NATURAL. Crítico." |
| 3,2–6,6 s | Mundo | Mapa — "Dungeons rasgaram o mundo." |
| 6,6–11,6 s | História | Tela real da aventura — "Escreva qualquer ação. O mestre narra o resto." |
| 11,6–16,8 s | Mesa de dados | d20 + d6 + d8 em 3D; resultado `D20 17 · Força +3 · Proficiência +2 · Total 22 vs CD 15 — SUCESSO` |
| 16,8–20,8 s | Saga | Mapa real da saga "A Cicatriz do Multiverso" — "Uma saga em 6 atos." |
| 20,8–24,8 s | Campanha em grupo | Mesa real com 4 heróis e "Pronto" — "De 2 a 6 heróis na mesma mesa." + Discord |
| 24,8–29,4 s | PvP ranqueado | Duelo real com 20 natural do oponente; divisões Bronze → Mestre |
| 29,4–31,8 s | Cosméticos | Pedra Rúnica, Cristal Arcano, Obsidiana Real — "Só visual." |
| 31,8–35,4 s | Chamada | "RPG Multiverso — Comece sua saga — Comece grátis · direto no navegador" |

Trilha sonora: original, gerada por código (`gerar-trilha.mjs`): drone em ré menor, impactos nas trocas de cena, dados quicando e sinos nos críticos. Não usa nenhuma amostra de terceiros.

## Como regerar

Pré-requisitos: Node 20+, o ambiente Python do jogo (`.venv`) e o jogo rodando **localmente** com o narrador de teste.

```
npm install
npx remotion browser ensure

# 1) Jogo local num banco só para o vídeo (nunca o de produção)
#    RPG_LLM_FAKE=1 DATABASE_PATH=data/video.sqlite PORT=8010 python -m app.main   (na raiz do repositório)

# 2) Demonstração: contas Kael, Nyx, Liora e Bram; saga, duelo ranqueado e campanha em grupo
python semear_demo.py http://127.0.0.1:8010 ../../data/video.sqlite

# 3) Telas reais em alta resolução (public/telas/)
node capturar-telas.mjs http://127.0.0.1:8010
#    só algumas: node capturar-telas.mjs http://127.0.0.1:8010 duelo

# 4) Trilha (public/audio/trilha.wav)
node gerar-trilha.mjs

# 5) Prévia e renderização
npm run estudio
npm run render        # → saida/rpg-multiverso-anuncio-v3.mp4
```

Observações:
- Os dados de demonstração são escritos para o vídeo: a narração da história e o resultado do salto ("17 + 3 = 20 vs CD 15 — sucesso"). O resto (duelo, críticos, campanha) é o jogo real rodando.
- O duelo tem dados determinísticos pelo id: se o crítico não aparecer, jogue mais rodadas antes de capturar.
- `public/telas/`, `demo.json` e `saida/` não vão para o git (são gerados).
- Licença do Remotion: grátis para pessoa física e empresas com até 3 funcionários; acima disso exige licença de empresa.
