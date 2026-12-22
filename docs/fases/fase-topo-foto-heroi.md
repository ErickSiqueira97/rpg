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

- [x] 1. Doc da fase + PR aberto
- [x] 2. Inventário da varredura (acima)
- [x] 3. Avatar do topo = retrato do herói ativo (app.js + index/ux.css), com a cadeia foto → gravura → inicial do herói
- [x] 4. Troca de foto na Ficha reflete no topo sem reload (sincroniza `fichasAtuais` + `atualizarHudHeroi()`)
- [x] 5. Linha "Jogando com" fora de Aventuras (HTML, JS, CSS órfão) + guarda de teste atualizada
- [x] 6. Treino sem o "Com \<herói\>" quando há herói ativo
- [x] 7. Checador novo `scripts/ux/checar-topo-heroi.mjs` (3 resoluções) + teste JS do ajudante de retrato
- [x] 8. Verificação local: pytest focado + vizinhança, JS, ruff, catraca
- [x] 9. Push, corpo do PR, op de merge na fila

## Fecho (retomada de 21/12, sessão original interrompida)

A sessão original morreu com a implementação pronta no worktree, sem commit e sem o checador. A retomada
inventariou o que havia (app.js, aventuras.js, index.html, retrato.js, ux.css, test_saguao.py e o teste JS
do ajudante — tudo conferido contra o desenho acima), escreveu o checador que faltava e fechou a frente:

- `checar-topo-heroi.mjs`: **tudo certo (40 verificações)** em 360×640, 412×892 e 1440×900 — três heróis
  na mesma conta (foto enviada, gravura masculina, gravura feminina), o topo seguindo cada troca sem
  reload (marca na janela), nome/nível do HUD acompanhando, menu da conta abrindo pelo círculo, Aventuras
  sem a linha e Treino sem o anúncio. Divergência nomeada: a semente original do checador criava o terceiro
  herói "sem raça" esperando a inicial do herói, mas o servidor dá `humano` por padrão a quem nasce sem
  raça — e toda raça do catálogo tem gravura, então o ramo "inicial do herói" não nasce pela API; ele é
  coberto pelo teste JS do `temImagem` (sem foto e sem gravura → falso). No navegador, a conta sem nenhum
  herói prova o ramo de texto que existe de verdade: a inicial da conta.
- A semente do checador manda `termo: true` no cadastro (sem o aceite, a conta nova para na tela do
  termo e a lista não carrega) e o servidor precisa nascer com `CHARACTERS_FREE=3` pros três heróis
  ficarem ativos no plano grátis.
- pytest: `test_saguao.py` 19/19; vizinhança (saguao, sobras, ux5_bugs, aventura_tela, retrato_upload,
  fase41, ux5_redundancias, saguao_tela_estreita, bug11, ux3_saguao) 80 passados + 3 skipped, com a
  guarda de versão do módulo de Aventuras acompanhando o `?v=4` desta frente.
- JS: 300/300 (`node --test tests/js/*.test.mjs`, incluindo os 3 novos do `temImagem`).
- ruff `check app` limpo; `scripts/catraca.py` exit 0.
- O checador de Aventuras do CI (`checar-aventuras.mjs`, que cobre a tela mexida) segue verde: 336 OK,
  0 falhas, contra esta branch já rebaseada na main atual (pós-#379, que também mexia em Aventuras).

## Decisões de implementação

- O avatar reaproveita `rpgRetrato.avatar()` (o mesmo rosto redondo de Amigos/mesa: foto no arco cortada pro
  rosto, borda dourada). Novo ajudante `rpgRetrato.temImagem(retrato, ctx)` diz se há imagem de verdade (foto
  ou gravura); sem imagem, o topo mostra a inicial do herói em vez do estudo neutro — no círculo de 36 px a
  letra identifica melhor que o desenho de proporção, e é o que o Erick pediu ("em último caso a inicial DO
  HERÓI").
- `atualizarHudHeroi()` é o único gancho novo: ele já roda na troca de herói (`destacarSelecionado`), na
  carga da lista e no login — o avatar acompanha sem caminho novo.
- Versões de asset: `app.js?v=114`, `retrato.js` e `aventuras.js?v=4` sobem junto (cache).
