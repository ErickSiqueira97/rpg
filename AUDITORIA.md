# Auditoria de UX e design — RPG Multiverso

**Data da auditoria:** 01/12/2026 (correções aplicadas em 02/12/2026)
**Versão auditada:** `main` em `35a4ee8`; correções feitas sobre o `main` publicado (`7dcc7aa`).
**Objetivo do dono:** itens, HUD, inventário (com boneco), mapa, artes, loja e animações com acabamento profissional, de produto à venda.

As correções estão em três branches empilhados (cada um parte do anterior, então mesclar em ordem não dá conflito):

1. `feat/auditoria-ux-rapido` — correções rápidas, textos, contraste e os dois bugs.
2. `feat/auditoria-ux-hud` — HUD, inimigos, placar dos dados, XP, ficha e animações.
3. `feat/auditoria-ux-arte` — medalhões de itens, mochila, loja, classes e login; contém os três lotes.

Legenda: ✔️ corrigido · ⏸️ adiado · ❌ descartado (com o motivo).

---

## Como rodar esta auditoria de novo

1. Ler este arquivo primeiro.
2. Conferir de novo quais plugins estão instalados (a tabela abaixo pode mudar).
3. Reauditar só os itens ⏸️ e as telas alteradas depois de 02/12/2026.
4. Não repetir achados ✔️ nem ❌.

## Plugins e skills (01/12/2026)

| # | Plugin | Status | Observação |
|---|---|---|---|
| 1–5 | vectorlab-ux-skills | ⏭️ pulado — não instalado | |
| 6 | design | ✅ usado | design-critique, accessibility-review, ux-copy, design-system |
| 7 | design-skills | ⏭️ pulado — não instalado | |
| 8 | dashboard-design | ⏭️ pulado — não instalado | |
| 9 | website-design | ⏭️ pulado — não instalado | |
| 10 | frontend-design | ✅ usado | |
| 11 | a1-gallery | ⏭️ pulado — não instalado | |
| 12 | dataviz | ✅ instalado | usado como critério para barras e números |
| 13 | adobe-for-creativity | ⏭️ pulado — não instalado | |
| 14 | SpriteCook | ✅ instalado (só sugestão) | o MCP precisa de autorização com `/mcp` para gerar |
| 15 | unity | ⏭️ pulado — não se aplica | o projeto não tem Unity |
| 16 | unity-perf | ⏭️ pulado — não se aplica | não há C# |

Além das skills: o `main` rodou localmente com o narrador de teste, e as telas foram conferidas em 1280×800 e 375×812. Contraste medido pela fórmula WCAG; alvos de toque medidos por script.

## Contexto

- Backend Python (FastAPI, SQLite, LiteLLM). Frontend em JS puro, sem build: `static/index.html`, `app.js`, `inventario.js`, `loja.js`, `diamantes.js`, `mapa.js`, `duelos.js`, `grupo.js` e a mesa 3D em `static/mesa/`.
- Design system "gravura" em `static/gravura.css` (tokens no topo; tintas alternativas; seções "Auditoria de UX" no fim).
- Arte em SVG feita no código, segundo `docs/arte/ART-BIBLE.md`. Banners das histórias em WebP.
- `docs/poderes.md` (branch `feat/poderes-nomes`) trata dos nomes; a interface segue esse vocabulário.

---

## Itens e situação

### Lote 1 — `feat/auditoria-ux-rapido`

| Tela | Item | Situação |
|---|---|---|
| Missão | "Abandonar" sem confirmação | ✔️ diálogo "Abandonar missão / Continuar jogando" (`static/confirmar.js`) |
| Geral | `window.confirm` com OK/Cancelar em descartar, render-se, sair da mesa, narrar sem todos e compras | ✔️ mesmo diálogo, botões com verbo |
| Hub | Mochila e boneco só apareciam depois de recarregar, ao criar o primeiro herói | ✔️ |
| Loja › Diamantes | "Assinar 30 dias" com "sem renovação automática" | ✔️ "Comprar 30 dias de Pro" |
| Missão / Relato | Botões "Enviar" | ✔️ "Agir" e "Enviar relato" |
| Loja › Visuais | "Comprar" apagado sem motivo | ✔️ "Faltam N Diamantes", leva à aba Diamantes |
| Loja / Preparar | Ação principal em contorno | ✔️ "Preparar e iniciar" e Pacote Inicial em selo |
| Itens | Nomes com artigo e minúscula ("uma rapieira") | ✔️ "Rapieira" na interface; ordenação também |
| Raridade | Épico e mítico com a mesma cor | ✔️ mítico em violeta (ART-BIBLE) |
| Raridade | Raro e lendário com a mesma cor | ✔️ lendário mantém o ouro, mas tem contorno duplo e 5 losangos (lote 3) |
| Contraste | Ouro como texto com 2,8:1 no tema claro | ✔️ token `--ouro-texto` (5,6:1) |
| Mapa | Nomes dos pontos ilegíveis no painel lateral | ✔️ maiores quando o mapa está estreito |
| Mapa | Zoom cobre o mapa | ✔️ fundo mais transparente |
| Hub | Painel de detalhes passava por cima da Mochila ao rolar | ✔️ |
| Missão (celular) | Cabeçalho ocupava ~350 px | ✔️ a cena começa em ~180 px |
| Lobby | Sem herói, só um botão | ✔️ estado vazio com explicação |
| Ficha | "não definido" quatro vezes | ✔️ campos vazios somem; uma frase explica |
| Dados | "Pular animação" fora da tipografia | ✔️ |
| Cena | Caixa da narração com vazio grande | ✔️ |
| Rodapé | Links da licença com 17 px de altura | ✔️ área de toque de 44 px |
| Lobby | Changelog em carmim competindo com Perfil | ✔️ mesmo tom do Sair |

### Lote 2 — `feat/auditoria-ux-hud`

| Tela | Item | Situação |
|---|---|---|
| HUD | Só Vida, barra pequena, some ao rolar | ✔️ Vida, PE e XP em medidores; fixo no alto; recolhido no celular |
| Combate | Sem cartão do inimigo | ✔️ cartão com estado em palavra, barra, PV, CA e condições |
| Dados | Resultado numa linha de fórmula | ✔️ placar: número grande, "contra CA 12", selo Acerto/Erro/Crítico |
| Ficha / Preparar | XP só em texto | ✔️ trilha de XP |
| Ficha | Atributos em lista | ✔️ grade com valor grande e modificador em selo |
| Animação | Sem resposta ao subir de nível, comprar, receber item | ✔️ selo de comemoração; consequências entram uma a uma; item novo brilha |
| Carregamento | Espera do narrador só em itálico | ✔️ reticências que se escrevem |
| Carregamento | Loja sem esqueleto | ✔️ |

### Lote 3 — `feat/auditoria-ux-arte`

| Tela | Item | Situação |
|---|---|---|
| Itens | Medalhão sem naipe do ART-BIBLE | ✔️ naipe no canto (Espadas, Paus, Ouros, Copas) |
| Raridade | Só cor | ✔️ de 1 a 6 losangos embaixo da medalha |
| Mochila | Sem grade de espaços | ✔️ espaços livres desenhados (a mochila não tem limite no motor) |
| Mochila vazia | "Mochila vazia." | ✔️ texto que diz de onde vêm os itens |
| Loja › Visuais | Cosméticos sem imagem | ✔️ miniatura de cada visual (d20 nas cores, tabuleiro, moldura, selo, marcador) |
| Loja › Equipamentos | 13 filtros em 4 linhas empurravam os itens | ✔️ uma linha que rola de lado; "Qualquer conjunto" |
| Criação | Classe numa lista suspensa | ✔️ cartões com emblema e dado de vida, em qualquer tela |
| Login | Sem arte nem promessa | ✔️ gravura do farol e a frase do jogo |
| Boneco | Equipar sem resposta visual | ✔️ já existia (peça entra com animação); nada a mudar |

### Adiados e descartados

| Item | Situação | Motivo / próximo passo |
|---|---|---|
| Retrato é um busto neutro | ❌ | Decisão registrada no ART-BIBLE e em `retrato.js`: o rosto é o que o jogador enviar; o estudo neutro não impõe raça nem classe |
| Painel claro do boneco no tema escuro | ❌ | O ART-BIBLE fixa a paleta da arte nos dois temas |
| Cores de raridade fixas no escuro (3,1–3,3:1) | ❌ | São moldura, não texto; passam o mínimo de 3:1 |
| 28 tamanhos de fonte e 89 linhas com hex fixo | ⏸️ | Refatoração para uma escala de tokens; mexe no CSS inteiro, melhor num branch só para isso |
| Duas camadas de tokens (`--papel`… e `--bg`/`--fg`) | ⏸️ | Mesmo branch de refatoração |
| `--filete` em borda de controle (3,0:1 no escuro) | ⏸️ | Trocar por `--sepia-claro` nos controles, junto da refatoração |
| Perfil e Sair num menu da conta | ⏸️ | Só o tom do Changelog foi alinhado |
| Duelo e campanha em grupo ao vivo | ⏸️ | Não auditados ao vivo (precisam de duas contas jogando); o HUD e o placar dos dados já valem para o duelo |
| Ícones e kit de UI gerados (SpriteCook) | ⏸️ | Autorizar o MCP com `/mcp`; a arte atual segue o ART-BIBLE (SVG no código) |
| Fontes licenciáveis (adobe-for-creativity) | ⏸️ | Plugin não instalado |

## O que ficou sem auditar por falta de plugin

| Assunto | Plugin que cobriria |
|---|---|
| Passada de espaçamento, tipografia e "anti-slop" por tela | vectorlab-ux-skills |
| Microinterações com padrões prontos | design-skills |
| HUD e ficha como painel de números | dashboard-design |
| Landing page e `DESIGN.md` gerado | website-design |
| Comparação com sites reais | a1-gallery |
| Fontes com tema de RPG | adobe-for-creativity |
