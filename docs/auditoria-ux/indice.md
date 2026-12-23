# Auditoria de UX — prints das telas (23/12/2026)

Capturas de todas as telas alcançáveis por um jogador novo, em **360×640** (`360/`) e **412×892** (`412/`), feitas no servidor local com narrador falso a partir da main `cfc57f97`. Os mesmos 42 prints existem nas duas larguras. Folhas de contato agrupadas em `folhas/` (5 por largura).

## Prints

| # | Arquivo | Tela |
|---|---------|------|
| 01 | 01-entrada.png | Entrada / login (aba "Já tenho conta") |
| 02 | 02-cadastro.png | Cadastro (aba "Criar conta") |
| 03 | 03-lobby-herois.png | Lobby / lista de heróis ("Seus heróis") |
| 04 | 04-criacao-etapa-1.png | Criação de personagem — etapa 1 de 5 |
| 05 | 05-criacao-etapa-2.png | Criação de personagem — etapa 2 de 5 |
| 06 | 06-criacao-etapa-3.png | Criação de personagem — etapa 3 de 5 |
| 07 | 07-criacao-etapa-4.png | Criação de personagem — etapa 4 de 5 |
| 08 | 08-criacao-etapa-5.png | Criação de personagem — etapa 5 de 5 |
| 09 | 09-aventuras.png | Aventuras — seletor de ranks (E–S) |
| 10 | 10-aventuras-rank-e.png | Aventuras — lista do rank E ("Para jogar") |
| 11 | 11-aventuras-rank-s.png | Aventuras — lista do rank S (bloqueada pro herói novo) |
| 12 | 12-detalhe-farol.png | Aventuras — detalhe da missão "O Sinal do Farol" |
| 13 | 13-missao-farol.png | Missão — O Farol (HUD, narração, escolhas e caixa de ação) |
| 14 | 14-missao-diario.png | Missão — folha do Diário (pergunta, pistas, objetivos, linha do tempo) |
| 15 | 15-missao-painel.png | Missão — folha da Missão (mapa resumido, NPCs) |
| 16 | 16-missao-mapa.png | Missão — mapa da dimensão (com névoa) |
| 17 | 17-missao-ficha.png | Missão — ficha do herói dentro da missão (diálogo) |
| 18 | 18-missao-inventario.png | Missão — inventário/corpo dentro da missão |
| 19 | 19-ficha-heroi.png | Ficha do herói (saguão, pelo hub do herói) |
| 20 | 20-arvore-habilidades.png | Técnicas / Árvore de Habilidades |
| 21 | 21-mochila.png | Mochila / Inventário (hub do herói) |
| 22 | 22-loja-visuais.png | Loja — aba Visuais |
| 23 | 23-loja-equipamentos.png | Loja — aba Equipamentos |
| 24 | 24-loja-alquimia.png | Loja — aba Alquimia |
| 25 | 25-loja-pergaminhos.png | Loja — aba Pergaminhos |
| 26 | 26-loja-aventura.png | Loja — aba Aventura |
| 27 | 27-loja-servicos.png | Loja — aba Serviços |
| 28 | 28-loja-diamantes.png | Loja — aba Diamantes |
| 29 | 29-duelos.png | Duelos — modos (Amistoso, Ranqueada, Treino) |
| 30 | 30-treino-patio.png | Treino — Pátio de Treinamento (luta por cartas contra Garran) |
| 31 | 31-duelo-ao-vivo.png | Duelo entre jogadores — mesa do duelo |
| 32 | 32-grupo-abrir-mesa.png | Campanha em grupo — detalhe e "Abrir mesa" |
| 33 | 33-grupo-mesa.png | Mesa de grupo — sala de espera da campanha |
| 34 | 34-amigos.png | Amigos |
| 35 | 35-rankings.png | Rankings (liga Recruta da Guilda) |
| 36 | 36-perfil.png | Perfil do jogador |
| 37 | 37-perfil-editar.png | Perfil — editar |
| 38 | 38-aparencia.png | Aparência (tintas do app) |
| 39 | 39-feedback.png | Enviar feedback |
| 40 | 40-novidades.png | Novidades / Changelog (página pública) |
| 41 | 41-missao-combate-prova.png | Missão — combate da Prova da Guilda (Boneco de Aferição) |
| 42 | 42-dialogo-sem-vaga.png | Extra — diálogo "Sem vaga de personagem" (plano com 1 vaga) |

## Não alcançado (e por quê)

- **Campanha em grupo em andamento (a mesa jogando):** a sala de espera (print 33) exige pelo menos 2 jogadores prontos pra começar; com as contas de teste, só a dona entra como pronta. O print 32 mostra o caminho de abrir a mesa.
- **Ranqueada ao vivo e ligas além da inicial:** exigem herói com rank e temporada em andamento; a conta nova só vê a liga de entrada (print 35).
- **Conteúdo pós-Prova da Guilda (ranks D–S jogáveis, Torre Infinita e demais modos):** o portão do jogador novo só abre o Farol antes da Prova; as listas dos ranks altos aparecem bloqueadas (print 11). Nada disso foi forçado — os prints param onde o jogador novo para.
- **Loja do mercador dentro da missão:** não aparece na primeira cena do Farol.
- **Mesa de dados 3D:** o Chromium headless sem GPU renderiza a mesa em 2D (mesma ressalva dos checadores da casa); o 3D só em aparelho de verdade.
- **Mapa-múndi da Guilda:** essa tela ainda não existe no jogo — o mapa que existe é o da dimensão da missão (print 16).
