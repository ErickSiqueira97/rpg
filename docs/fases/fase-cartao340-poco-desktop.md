# Fase — Cartão 340 · Desktop: Poço solto no topo da Cena + caixa vazia

Brief: `~/workspace/orquestracao-claude/brief-340-poco-desktop.md` (diagnóstico do Codex, leva 11).
Branch `caju/cartao340-poco-desktop` (Sasa, worktree `wt-sasa-340`).

## Escopo

1. Desktop (≥ 60rem): o botão Poço sai da fileira `.jogo-folhas` (coluna da narração) e mora na navegação
   lateral (`#coluna-painel`, ao lado das abas Missão · Mochila · Árvore · Diário).
2. Fim da exceção `:has(.jogo-folha-poco)` que mantinha a fileira viva no desktop só com o Poço.
3. Fim da navegação sobreposta que deixava a caixa vazia ao lado do Diário.
4. Mobile (360×640, 412×892) não muda: Poço no começo da fileira.

Fora do escopo: cartão 350 (dois "Copiar link").

## Checkpoint

- [x] Reproduzido no desktop (1366 e 1920): Poço sozinho na fileira da coluna da narração (topo da Cena); a lista
      de abas grudada tinha fundo liso (sem o grão do papel) e virava um retângulo claro vazio depois do "Diário".
- [x] Correção (`static/hud-missao.js`, `static/hud-missao.css`): `lugarDoPoco()` põe o botão antes do
      `#coluna-painel > [role=tablist]` com `(min-width: 60rem)` e volta para o começo da fileira abaixo disso
      (segue o `change` do matchMedia). CSS: sai a exceção `.jogo-folhas:has(.jogo-folha-poco)` do desktop; o Poço
      flutua à direita, gruda com as abas; abas com `var(--grao)`; com Poço, abas em linha única
      (`nowrap`, padding curto; de 60 a 70rem, `--fs-base` e sem letter-spacing para caber no painel de 21rem).
- [x] Testes: `test_hud_layout_erick.py` (contrato novo no lugar da exceção removida), `checar-hud-missao.mjs`
      (Poço na linha das abas no desktop). Suíte JS 587/587; 24 arquivos pytest de tela 221/221; ruff ok; catraca ok.
      `checar-hud-missao`: 261 OK + 5 falhas HUD-15 que a main também tem (263 OK + as mesmas 5; as 2 a menos são a
      prova "alvo abaixo da fileira" no 1024 e 1366, onde a fileira não existe mais).
- [x] Prints: `~/workspace/orquestracao-claude/prints-340/{antes,depois}` (1366, 1920, 960, 1024, 360×640,
      412×892, abas Diário/Mochila, folha do Poço aberta). Mobile antes × depois: diferença de 0 pixel.
- [x] Push da branch + relatório (`sasa-340-resultado.md`).

## Divergências do brief

- "Duas navegações sobrepostas": no código atual não há duas navs ocupando o mesmo lugar. A caixa vazia é a lista
  de abas grudada (`position: sticky` com `background-color` liso) contrastando com o papel granulado em volta.
  A correção dá o grão às abas e preenche a linha com o Poço.
- Para caber o Poço ao lado das 4 abas no painel mínimo (960–1120 px), as abas ficam mais compactas só quando o
  Poço está ativo.

## Correção do CI (PR #776)

- [x] `padrão anti-IA` vermelho: `static/hud-missao.css:244` `padding-inline: 0.125rem` fora do token (stylelint
      25 → 26). Virou `0` (neutro da régua): as abas do painel mínimo só ganham espaço. Checador: 25 → 25, "igual".
- [x] `portão do CI` vermelho era consequência: agrega o `needs` e só o `padrao` tinha falhado (demais 13 verdes/pulados).
