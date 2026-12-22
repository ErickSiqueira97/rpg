# Loja: layout, faixas mortas e avisos

Origem: prints do Erick de 21/12 (23:17–23:28). Só tela: nenhuma regra, preço, rota ou compra muda.
Branch `caju/loja-layout`, base `b72d956`. Prints em `~/workspace/orquestracao-claude/prints-loja-layout/`.

## Passos

- [x] L1 — Moedas sobem para a linha do título
- [x] L2 — Linha dupla morta entre cabeçalho e abas
- [x] L3 — Faixa vazia sob o painel explicativo (Runas e Diamantes)
- [x] L4 — Fora o aviso "A mesa padrão é completa e grátis."
- [x] L5 — Sem coluna morta de detalhe; grade na largura inteira; barra vazia de Serviços
- [x] L6 — Vão dentro do cartão (Pro × Pacote Inicial) e varredura de grades de cartões
- [x] L7 — Caixa dentro de caixa nas prévias de Visuais (classe `.loja-miniatura`)
- [x] Extra — Artes próprias dos 4 pacotes de Diamantes (aprovadas pelo Erick, 21/12 23:42)
- [x] Verificação: 3 tamanhos, claro/escuro, pytest da Loja/mesa, ruff/catraca (sem Python tocado)
- [ ] PR aberto e fila registrada

## Decisões e medições (antes → depois, sonda `medir-loja.mjs`, 3 tamanhos × 2 temas)

- **L1**: o cabeçalho tinha duas linhas (título+✕, depois os chips). Agora é UMA linha:
  título, chips ao lado (com os "?" de cada moeda) e o fechar no canto. Altura do
  cabeçalho: 109 → 62 px (412×892), 117 → 75 px (1366×768), 109 → 67 px (360×640).
  No celular o nome da moeda some da pílula (fica ícone + saldo + "?") pra caber sem
  empilhar — os escritores do saldo (`app.js`, `mesa/colecao.js`) emitem o nome num
  `span.loja-moeda-nome` que o CSS esconde ≤32rem.
- **L2**: a "linha dupla" era a `border-bottom` do cabeçalho fixo (≤40rem) somada à
  borda superior da pílula de abas. Saiu a borda do cabeçalho; a pílula separa sozinha.
- **L3**: a faixa sob a lista do "Como ganhar Runas/Diamantes" era a `<section>` interna
  do painel herdando de `.perfil section` um `padding: 0.75rem 0` e um `border-bottom`
  pendurado no fim da lista. Reset escopado em `dialog.loja .loja-explica section`.
- **L4**: a `<p class="loja-nota">` saiu do HTML. Os `.loja-nota` de `diamantes.js`
  são estados transitórios de carregamento e ficam. Nenhum caso jurídico/operacional
  exigia a frase como faixa permanente.
- **L5**: o painel de detalhe vazio (`data-vazio`, com o aviso tracejado) era montado
  SEMPRE — no desktop virava a coluna morta de ~330 px; no celular, a barra tracejada
  sob a grade (a "barra de Serviços" era ele: Serviços tem 1 item e o painel aparecia
  logo abaixo). Agora o detalhe só entra no DOM com um item escolhido; a coluna de
  dois só existe com seleção aberta (regra `@container` escopada por
  `data-selecionado="true"`); no celular segue a folha fixa de baixo. A Loja alargou
  no computador (`min(64rem, 100vw - 2rem)` ≥64rem, autorizado). Medido em
  Equipamentos 1366×768: grade 452 → 790 px de largura; itens visíveis sem rolar
  4 → 14. Em 412×892: 4 → 6. Veredito aba por aba (a barra era o detalhe vazio,
  presente em TODAS as abas de Runas): Visuais (via folha da coleção, sem barra),
  Equipamentos ✓, Alquimia ✓, Pergaminhos ✓, Aventura ✓, Serviços ✓ (era o print),
  Diamantes (painel próprio, sem o componente).
- **L6**: `.dia-destaques` e `.dia-pacotes` esticavam os cartões à altura do vizinho
  (`align-items` padrão) — o Pacote Inicial carregava 102 px de vão sob o botão.
  Agora `align-items: start` nas duas grades e nas grades de itens da Loja
  (`.loja-runas .inv-grade`, `#mesa-encaixes`): cada cartão/célula tem a altura do
  próprio conteúdo. Vãos medidos depois: máx. 2 px.
- **L7**: `.loja-miniatura` tinha borda + fundo em gradiente próprios em volta da
  superfície da mesa (que já tem o aro dela) = caixa dentro de caixa. A miniatura
  perdeu borda e fundo e, nos cartões da coleção, vaza o padding do cartão
  (`margin: -0.4rem`) — a superfície enche o cartão de borda a borda, o dado fica
  SOBRE a mesa e o cartão recorta os cantos (`overflow: hidden`). Vale pra todas as
  sub-abas de Visuais (Tabuleiro, Dados, Animação, Efeito ao parar, Moldura da carta,
  Selo de pronto, Marcador no mapa, Conjuntos): nenhuma prévia tem moldura aninhada.
- **Artes**: variantes leves 88×88 WebP (1,1–1,7 KB) dos masters aprovados em
  `static/art/pacote-{punhado,bolsa,bau,tesouro}.webp` (a Bolsa é a versão nova, sem
  assinatura, md5 `b40afaf5…`); `diamantes.js` escolhe a arte pelo id do pacote, com
  o ícone genérico de reserva. Masters seguem como fonte em
  `~/workspace/proactivity/loja-pacotes-arte-21-12/` (+ cópias em `variantes-leves/`).
