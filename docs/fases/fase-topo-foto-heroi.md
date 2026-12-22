# Topo com a foto do herói ativo e Aventuras sem a linha "Jogando com"

Origem: ordem do Erick de 21/12/2026, 22:15, com print de desktop anotado. Palavras dele: "isso aqui ele vai se
orientar conforme a foto de perfil, se ele tem vários personagens, ele muda conforme". No print, o círculo do
topo mostra a letra "E" — a inicial da CONTA — ao lado de "GUERREIRO DO DESPERTAR nv 3", e a tela de Aventuras
repete embaixo, numa linha solta, "Jogando com Guerreiro do Despertar · nível 3". Só tela: nenhuma regra, rota,
cota ou narração muda.

Branch `caju/topo-foto-heroi`, base `main` em `0e5dca8` (pós-#371).

## O desenho

1. **O avatar do topo é a foto do HERÓI ATIVO** — o retrato do personagem selecionado: a foto que o jogador
   subiu; sem foto, a gravura da raça dele; em último caso, a inicial DO HERÓI (não a da conta). Quem tem
   vários personagens e troca de herói vê o topo mudar junto na hora — foto, nome e nível do novo ativo, sem
   reload (o nome/nível já vinham de `atualizarHudHeroi()`; o avatar entra no mesmo gancho).
2. **A linha "Jogando com" sai de Aventuras** — o elemento inteiro (`#aventuras-heroi`: rótulo, select e a
   frase de herói único) é redundante com o topo. A troca de herói segue pelo caminho existente (lista de
   Heróis/Ficha); o catálogo de Aventuras já lê o herói ativo global (`cidadePersonagemId`), então nada muda
   no que a tela mostra — só some a repetição.
3. **O menu da conta continua no avatar** — o clique no círculo abre o mesmo menu de hoje (Perfil, Aparência,
   Voz, Feedback, Sair); só a imagem dentro do círculo muda. Sem herói ativo (conta nova, nenhum herói), o
   círculo volta à inicial da conta, como hoje — não há herói para mostrar.
4. **Varredura da mesma linha nas outras telas do saguão** (ver inventário abaixo).

## Inventário da varredura (passo 2)

| Onde | O que é | Destino |
| --- | --- | --- |
| Aventuras `#aventuras-heroi` | linha "Jogando com" + select de troca | **sai inteiro** (ordem direta) |
| Duelos `#treino-heroi` | "Com \<herói\>" no cartão de Treino — o treino usa SEMPRE o herói ativo, sem escolha | **some quando há herói ativo** (é a mesma redundância); fica só o aviso "Escolha um herói em Heróis para treinar." quando não há herói |
| Duelos `#desafio-personagem` / `#ranqueada-personagem` | select de QUAL herói luta/entra na fila — escolha real, pode diferir do ativo | **fica**: é seletor funcional, não anúncio; com 1 herói a frase "Com…" é o comportamento padrão do `selecaoUnica` compartilhado |
| Grupo (saguão da mesa) `selecaoUnica` no select do assento | idem: seletor de qual herói senta na mesa | **fica**, mesmo motivo |
| Hub do herói | já não repete nome/classe desde a limpeza de 21/12 (#357) | nada a fazer |
| Missão/duelo ao vivo | cabeçalhos próprios do modo, fora do saguão | fora de escopo |

## Passos

- [ ] 1. Doc da fase + PR aberto
- [ ] 2. Inventário da varredura (acima)
- [ ] 3. Avatar do topo = retrato do herói ativo (app.js + index/ux.css), com a cadeia foto → gravura → inicial do herói
- [ ] 4. Troca de foto na Ficha reflete no topo sem reload (sincroniza `fichasAtuais` + `atualizarHudHeroi()`)
- [ ] 5. Linha "Jogando com" fora de Aventuras (HTML, JS, CSS órfão) + guarda de teste atualizada
- [ ] 6. Treino sem o "Com \<herói\>" quando há herói ativo
- [ ] 7. Checador novo `scripts/ux/checar-topo-heroi.mjs` (3 resoluções) + teste JS do ajudante de retrato
- [ ] 8. Verificação local: pytest focado + vizinhança, JS, ruff, catraca
- [ ] 9. Push, corpo do PR, op de merge na fila

## Decisões de implementação

- O avatar reaproveita `rpgRetrato.avatar()` (o mesmo rosto redondo de Amigos/mesa: foto no arco cortada pro
  rosto, borda dourada). Novo ajudante `rpgRetrato.temImagem(retrato, ctx)` diz se há imagem de verdade (foto
  ou gravura); sem imagem, o topo mostra a inicial do herói em vez do estudo neutro — no círculo de 36 px a
  letra identifica melhor que o desenho de proporção, e é o que o Erick pediu ("em último caso a inicial DO
  HERÓI").
- `atualizarHudHeroi()` é o único gancho novo: ele já roda na troca de herói (`destacarSelecionado`), na
  carga da lista e no login — o avatar acompanha sem caminho novo.
- Versões de asset: `app.js?v=114`, `retrato.js` e `aventuras.js?v=4` sobem junto (cache).
