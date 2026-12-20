# Fase: sala de espera da mesa (front)

Origem: walkthrough do Erick em 20/12/2026, seção "Mesa da Cripta — sala de espera" dos achados de UX.
Branch `caju/mesa-sala-espera`. Base: `d0783e4` (main de 20/12, conferida com `git fetch`).

## Achados

1. **Hierarquia dos botões.** O Discord rouba o destaque de "Começar missão" e fica longe do WhatsApp.
2. **Ícone do chat da sala.** Parece aleatório; falta um balão de conversa. O campo "Escreva... Enviar" está aprovado.
3. **Heróis da mesa.** O toque no assento abre uma lista seca de botões, não o herói.
4. **Responsividade** da tela: rever em 360×640, 412×892 e 1366×768.

No código:

- A sala pode ter **dois** botões de Discord: `#grupo-discord-mesa`, no topo (quando `DISCORD_URL` existe), e
  `.saguao-discord`, entre os assentos e o "Começar". O WhatsApp fica dentro do bloco do código, só do anfitrião.
- O assento só é clicável quando há uma ação (remover, adicionar amigo...). O próprio herói não abre nada.
- "Precisa de pelo menos dois, agora um" é o `#grupo-iniciar-aviso` (`static/grupo.js`, `saguao()`): a mesa exige
  `d.minimo` heróis prontos e o texto diz quantos há. É o motivo escrito do "Começar" desabilitado. Só registro;
  não muda neste PR.

## Plano

1. Uma linha de convites para todos: WhatsApp (só o anfitrião, que tem o código) e "Entrar no canal do Discord",
   lado a lado e com o mesmo peso. Na sala, um Discord só. "Começar" vira o maior botão.
2. Balão de fala em SVG inline (`currentColor`) no título da conversa.
3. Todo assento com herói abre a ficha na `rpgFolha`: retrato, nome, classe, nível e o registro que o perfil público
   do herói já mostra. Só rotas públicas que já existem; nada novo no servidor. As ações do assento seguem embaixo.
4. Verificador `scripts/ux/checar-sala-espera.mjs` (mede e tira os prints) e testes em `tests/`.

## Checkpoint

- [x] Documento da fase (`5dfabe6`)
- [x] Prints de antes
- [x] Convites e "Começar" (`06741da`)
- [x] Ícone da conversa (`d7e76c4`)
- [x] Ficha do herói (`5b175f9`)
- [x] Verificador, testes e sistema de design (`b4654d0`)
- [x] Verificações

## Resumo final

A primeira sessão foi interrompida; a segunda auditou o diff contra o plano, fez um ajuste e rodou tudo de novo.

**O que mudou**

1. Convites (`index.html`, `grupo.js`, `ux.css`, `gravura.css`): WhatsApp e Discord na mesma linha, do mesmo tamanho e
   em contorno. Um Discord só na sala; o botão do topo volta quando a partida começa. "Começar" ocupa a largura toda,
   é o único botão cheio e aparece sem rolar, inclusive em 360×640. A caixa dourada em volta do código saiu (Regra 10).
2. Conversa (`index.html`, `ux.css`): balão de fala em SVG `currentColor` no lugar do losango. O campo não mudou.
3. Ficha (`perfis.js`, `duelos.js`, `grupo.js`, `ux.css`): o toque no assento abre a `rpgFolha` com retrato, nome, classe,
   nível, conceito e registro, e as ações embaixo. Usa `/api/perfil/{usuario}` e `/api/personagens/{id}/perfil`, que já
   existiam. Se a conta tem dois heróis com o mesmo nome, o nível, o conceito e o registro não aparecem, para não mostrar
   os do herói errado.
4. Ajuste da segunda sessão: o convidado não tem o WhatsApp, então o Discord ocupa a linha inteira.

**Arquivos fora das telas, mantidos de propósito:** `static/duelos.js` é a ponte que baixa o `perfis.js` só no toque;
`docs/ux/sistema-de-design.md` descreve o saguão e ficaria errado sem a troca.

**Divergências do plano:** a frase "Combine a jogada por voz antes de começar" e o rótulo "Entrar na call" saíram junto
com o botão antigo.

**Verificações**

| Verificação | Resultado |
|---|---|
| `checar-sala-espera.mjs` (3 tamanhos, claro e escuro) | 103 OK, nenhuma falha |
| `checar-ci.mjs` (telas e axe) | sem falhas |
| `checar-aventuras.mjs` | sem falhas (antes do ajuste 4) |
| `node --test tests/js/*.test.mjs` | 262 passaram |
| pytest dos módulos de tela | 1276 passaram (antes do ajuste 4); depois dele, 344 nos que leem o CSS, mais saguão e peso |
| Peso da primeira tela | 237,0 KB gzip (teto 240, intocado) |
| Paleta fixa | passou; nenhum hex novo (`ux.css` 33 → 33, `gravura.css` 111 → 109, contagem bruta) |
| `ruff check app` / `catraca.py` | limpos, exit 0, `docs/catraca.json` intocado |

A suíte Python completa não foi rodada aqui; fica para a CI.

**Prints (locais, fora do git):** `~/workspace/orquestracao-claude/tmp-testes/sala/antes` e `.../sala/final`
(`sala-*`, `sala-inteira-*`, `sala-pronta-*`, `ficha-*`, `convidado-*`). A pasta `.../sala/depois` é da sessão
interrompida; vale a `final`.

**Só registro, fora do escopo**

- `checar-ux5-listagens.mjs` (não roda na CI) para na linha 157: procura a aba `#tela-tab-grupo`, que não existe na
  base. As medidas de saguão dele não rodaram; o verificador novo cobre o "Começar" sem rolar.
- No tema escuro, os botões de contorno ("Copiar convite", "Remover") têm fundo cinza com pouco contraste. Já era
  assim nos prints de antes.
