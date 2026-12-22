# Fase — Mapa da missão: sem "Ver como lista", um X só, um caminho de tela cheia e fonte do painel legível

Achados do Erick jogando (21/12 18:44–18:45 e 21:38), prints anotados da Cripta e da missão do evento.

## Itens

1. **"Ver como lista" removido** (ordem de 18:45, nunca executada): sai a faixa `<details>` e a
   alternância — a tela do mapa fica só mapa. Não vira botão. Saem `lista()`, a criação de
   `inst.lista`, as chamadas em `montar()`/`atualizar()` e o CSS órfão (`.mp-detalhes`, `.mp-lista`).
2. **Um X só e um caminho só de tela cheia**:
   - Sai o X do painel de detalhe (`.mp-fechar`): na tela cheia ficavam dois X um sobre o outro.
     Fica só o X do mapa (`.mp-tela-fechar`). O painel fecha por: tocar noutro ponto (já era),
     tocar no fundo do mapa (novo), Esc com painel aberto fechando o painel antes do mapa (novo).
   - Sai o botão "Ver em tela cheia" solto embaixo do mapa no computador: quem abre a tela cheia é o
     botão de expandir (⤢) dos controles do próprio mapa — um caminho só. No celular o mapa embutido
     é miniatura sem controles, então o botão "Abrir mapa" embaixo dele fica (é o único caminho lá).
     Na tela cheia, o mesmo botão do cluster volta a ser "Enquadrar" (a tela cheia já é o mapa todo).
3. **Fonte do painel de detalhe legível**: no tema escuro + tela cheia, a regra do tema escuro de
   `.mp-painel` (fundo escuro) vencia no desempate da cascata a regra da tela cheia (fundo papel
   claro), mas as cores de texto da tela cheia são as do painel claro (escuras) → texto escuro sobre
   fundo escuro. Correção na causa: a regra do tema escuro não alcança o painel da tela cheia, que é
   papel claro nos dois temas (como o desenho original já dizia).

## Checkpoint

- [x] mapa.js: lista removida; X do painel removido + fechar por fundo/Esc; cluster com tela cheia
- [x] mapa.css: CSS órfão fora; correção da cascata do painel na tela cheia/tema escuro
- [x] app.js: monta o mapa da missão com `onTelaCheia`; botão solto some no computador
- [x] testes e checadores atualizados pra nova realidade
- [x] verificação: focados + vizinhança, ruff, catraca, prints nas 3 telas
- [ ] PR aberto + op na fila

Verificação (21/12 ~22:15): JS 293/293; pytest focado 56/56 e vizinhança 284/284; ruff limpo;
catraca exit 0. `checar-mapa`: tudo verde nas 3 telas, exceto a falha PRÉ-EXISTENTE do detalhe de
Aventuras ("Abrir mapa" não aparece) — reproduzida igual na main limpa, fora desta frente.
`checar-jogo`: as 5 falhas do celular são as MESMAS da main limpa (checador defasado: o X da tela
cheia subiu pro topo por desenho posterior e o clique no ponto no celular não abre o "Seguir" —
pré-existente); os checks novos desta frente passam (sem lista, painel sem X, Esc fecha o painel
antes do mapa). Item 3 medido: contraste do título do painel na tela cheia/tema escuro foi de
1,29:1 (ilegível) pra 12,69:1; o "lugar" de 2,17:1 pra 7,51:1.

Detalhes da execução: reservas da tela cheia encolheram com a saída da lista (12.5→9.5rem no
computador, 15→12rem no celular) e o mapa cresceu esse tanto; as regras mortas `.mp-lista*` em
`static/ux.css` também saíram.
