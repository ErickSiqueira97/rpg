# Prévia do mapa: sem faixa bege e sob a névoa

Origem: relato do Erick (dono) com prints de produção, desktop, 21/12 ~16:55. A prévia do mapa da Cripta de Khorval
aparece com faixa bege (letterbox) e as prévias (Cripta e Minas do Rei Sem Sombra) mostram o mapa inteiro revelado, sem a
névoa. Decisão do Erick: a prévia mostra o mapa como ele COMEÇA na missão — sob névoa, só a entrada e o próximo objetivo à
vista.

Branch: `caju/previa-mapa-nevoa`, a partir da main `77b593c1`. Defeito 3 (pílulas de moeda da barra superior) só entra
aqui se tocar os mesmos arquivos; senão vai em `caju/hud-moedas-desktop` com documento próprio.

## Passos (checkpoint vivo)

- [ ] 0. Documento da fase (este arquivo)
- [ ] 1. Defeito 1 — reproduzir: Cache-Control do fundo `?v=1` e prova de que o `?v=` do JSON não passa por `app/estaticos.py`
- [ ] 2. Defeito 1 — correção: URL do fundo entregue pela API com a versão do conteúdo do arquivo (4 mapas do importador e o
      fundo padrão), fallback para o declarado sem arquivo; teste de guarda
- [ ] 3. Defeito 1 — `scripts/gerador/assets.py`: o `?v=` do JSON vira só marca (documentado)
- [ ] 4. Defeito 2 — reproduzir a prévia no navegador e achar onde a névoa se perde
- [ ] 5. Defeito 2 — correção na camada certa + teste
- [ ] 6. Verificação: pytest focado, node --test, ruff, catraca, telas (360×640, 412×892, 1366×768)
- [ ] 7. Corpo do PR e fila de publicação

## Achados

(preenchido a cada passo)
