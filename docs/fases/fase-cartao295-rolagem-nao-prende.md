# Fase: cartão 295 — a rolagem em tela cheia nunca prende o jogador

Branch `sasa/rolagem-nao-prende-295`, base `main` em `073f53a3` (#567). Cadeira Sasa, frente paralela à série 152.
Trabalho anterior deste cartão (dado ampliado + voz sem travar, PR #660) já está na main.

## Defeito

Fatia do Bambu (desktop): o palco da rolagem em tela cheia cobre a tela e os botões e o jogador fica preso. Na jogada
solo do Caju o palco sumia ao tocar (parcial).

## Passos

- [x] 1. Reproduzir no app de verdade (mesa em grupo, desktop e celular, alturas menores).
- [x] 2. Provar a causa.
- [x] 3. Corrigir na raiz (`static/rolagem-tela-cheia.js`, o módulo que solo, grupo e duelo usam).
- [x] 4. Provar em 1366×768, 412×892 e 360×640.
- [x] 5. Gates locais: ruff, catraca, JS, pytest focado, checadores de tela do CI.
- [x] 6. Push (head `f6c81498`) + op `merge-cartao295-rolagem-nao-prende` na fila de publicação.
- [ ] 6b. PR em draft: o conector do GitHub negou permissão à cadeira Sasa. Título e corpo prontos em
  `~/workspace/orquestracao-claude/sasa-295-resultado.md`; quem tiver acesso abre (base `main`, head
  `sasa/rolagem-nao-prende-295`).
- [ ] 7. CI 16/16.

## Causa (provada)

Sonda (`~/tmp-sasa295/grupo3.mjs`, fora do repo): app real em modo falso, mesa em grupo com 2 contas, a jogadora
manda "me escondo furtivo" pela tela e a sua rolagem espera o "Lançar o d20".

- O Lançar NUNCA ficou fora da tela: alcançável em 360×640, 412×892, 1366×768, 1366×600, 1280×520, 1024×500,
  800×450 e 640×360 (harness e app). Alturas menores não são a causa.
- A causa é a regra do cartão 270 para a espera do clique: o palco (fixo, z 1200, a tela inteira) abre JÁ na espera e
  ali **o toque não pulava e o Esc era engolido**. Só o Lançar saía. Com o palco aberto ficavam cobertos, na mesa em
  grupo: **17 botões no desktop** (Voltar à Guilda, PV/XP, Menu da missão, Sair da mesa, Encerrar, as abas do painel,
  Ver o mapa, o Pular e o Som da própria rolagem, as sugestões) e 14 em 360×640. Toque fora do botão: o palco seguia
  aberto 15 s depois (fim da sonda). Esc: idem.
- O solo do Caju "parcial": ele tocou na ROLAGEM (depois do Lançar), onde o toque já era o Pular. Na espera, não.

## Correção

`static/rolagem-tela-cheia.js`: o toque fora dos controles do Lançar (e o Esc) é o Pular também na espera. O Pular da
cena (`pularTudo`) já clica o Lançar e resolve todos os passos: o teste nunca é cancelado, os números são os do
servidor e o palco fecha (o fim da cena devolve tudo ao cartão). O toque no próprio Lançar continua sendo o clique dele
(o dado rola com animação). Enter/Espaço continuam lançando.

## Provas (depois)

- Mesa em grupo, toque fora do Lançar na espera: palco fecha em 117–693 ms (360×640, 412×892, 1366×768); 0 botões
  cobertos depois (1366×768). Esc: fecha também. Em algumas corridas o fechamento levou ~6–7 s: o Pular passa por um
  quadro da mesa 3D (swiftshader numa máquina carregada); é o mesmo caminho do toque no meio da rolagem, que já existia,
  com o teto de 6 s do lance (`TETO_DO_LANCE`). Fora do escopo; nomeado no PR.
- Testes: `tests/js/rolagem-tela-cheia.test.mjs` — a regra do 270 virou a do 295 (toque no palco/mesa e Esc pulam na
  espera; toque no Lançar não; Enter/Espaço lançam) + teste novo na cena: na espera, um toque fora do botão termina a
  cena com o palco fechado, d20 e dano resolvidos e o número do servidor. Com o módulo antigo: falham (a cena fica
  presa até o tempo do teste estourar).

## Gates (28/12)

- `ruff check .`: ok. `python scripts/catraca.py`: ok (3 itens melhoraram, não gravado: não são deste PR).
- `node --test tests/js/*.test.mjs`: 531/531.
- pytest focado (mesa, estáticos, peso da 1ª tela, CSP, ux5 celular, vozes...): 194 passaram.
- Checadores de tela do CI, servidor próprio (porta 8932, banco em `~/tmp-sasa295`, fora do tmpfs):
  `checar-duelo-ao-vivo` rc=0 (41 OK, usa o Lançar); `checar-ci` rc=0 (199 OK, "Tudo certo").
- Peso da 1ª tela: o módulo e a folha do palco são tardios (não entram na 1ª tela); o teste de peso passou.

## Divergências do plano

- PR aberto depois do código (a reprodução veio antes do documento): o documento nasceu junto com o primeiro commit.
- Muda uma decisão do cartão 270 ("na espera o toque não pula, Esc nada"): agora toque fora do Lançar e Esc pulam. Os
  asserts do 270 foram reescritos para a regra nova (mais estritos: exigem que o toque saia), não afrouxados.
