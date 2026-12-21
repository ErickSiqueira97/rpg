# Carrossel de sagas, missões e campanhas

Troca as listas verticais por um carrossel horizontal (`static/carrossel.js`), em fases, um PR por fase:

| Fase | Onde | Estado |
| --- | --- | --- |
| 1 | Aba Saga (`#saga-lista`) | PR #61 |
| 2 | Hub do herói, aba Missão (`#prep-catalogo`), com contratos e rotinas no mesmo carrossel | PR #66 |
| 3 | Aba Campanha, histórias de grupo (`#grupo-catalogo`) | PR #68 |
| 4 | Polimento e playtest (local feito; staging a rodar depois do deploy) | PR #70 |

## Regras

- O carrossel só mostra. Rank, `rankMinimo`, `liberada` e `faltam` vêm do servidor (Guilda, Fase 2); atos e
  progresso vêm de `/api/campanhas` e das aventuras do herói. Nada é calculado de novo no navegador.
- Ordem: rank E, D, C, B, A, S; dentro do rank, disponível, em andamento, concluída, bloqueada; depois nível
  e a ordem do catálogo. Item sem rank conta como E (o selo não aparece).
- Abre no primeiro disponível do rank do herói; senão no primeiro disponível; senão no primeiro em andamento;
  senão no primeiro. Voltar à aba com o mesmo herói reabre no mesmo cartão.
- Bloqueado não some: capa sob névoa, "Rank X exigido", o que falta e "Ver detalhes" (nunca inicia).
- Um cartão grande por vez; os vizinhos ficam inertes (nem foco nem clique) e tocar num deles o traz ao centro.
- Dedo: rolagem nativa com `scroll-snap`. Mouse: clicar e arrastar. Setas, bolinhas (alvo de 44 px) e
  teclado (setas, Home, End). Com `prefers-reduced-motion`, a troca é instantânea.
- Só o trilho rola para o lado; a página não. "Detalhes" abre embaixo do carrossel o cartão completo de antes
  (atos, mapa, vínculos, o que se sabe), sem crescer o cartão.

## Busca e filtro (auditoria de 19/12)

- Cada seção de Aventuras (Missões e contratos, Sagas, Campanhas em grupo) tem busca por nome e filtro por rank no topo;
  Missões tem também o tipo (missões ou contratos). A contagem mora no título ("43", ou "10 de 43" com filtro).
- O filtro estreita o baralho antes de montar o carrossel (`noFiltro`, app.js). A busca não filtra: leva ao cartão, sem
  diferenciar acento ou maiúscula; com mais de um, "Próxima". Cartão fora do filtro limpa o filtro; nome que só existe em
  outra seção mostra "Ver em Sagas".
- `rpgCarrossel.umaLinha(host, { bloco })` põe o detalhe logo abaixo do carrossel ou, na grade, da linha do cartão.

## Missões (Fase 2)

- `/api/missoes?personagemId=` traz rank, `liberada`, `faltam` e `recompensa` (itens da história, e XP e Runas
  base de `app/progressao.py`: primeira vez, antes dos freios de nível e repetição). Só leitura.
- Status: bloqueada (`liberada: false`), em andamento (aventura aberta do herói), concluída (aventura concluída),
  disponível. Concluída mostra "Você ganhou" só com os itens, que são certos.
- Abre na Prova da Guilda quando o servidor a sugere; senão no primeiro disponível do rank do herói.
- O cartão do centro é o escolhido: o bloco logo abaixo (objetivo, mapa, aviso da queda e "Preparar e iniciar") é o dele.
  Com a aventura aberta, o botão vira "Continuar missão" e o aviso da queda sai; bloqueada, saem os dois.

## Campanhas em grupo (Fase 3)

- As histórias de `/api/grupos` trazem, só de leitura, `jogadores` (mín. e máx.), `chefe` (inimigo final da
  última noite) e `recompensa` (XP e Runas base somados das noites, como o grupo paga, e o item do fim).
- Cada mesa da lista traz `historiaId`. Status do cartão: em andamento (sala aberta ou em jogo em que o jogador
  entrou), concluída (mesa encerrada com vitória), bloqueada só se o servidor mandar `liberada: false`.
- "Abrir esta sala" escolhe a história e abre o mesmo "Abrir esta sala?" do formulário, que continua embaixo
  (herói e convidados). "Entrar na mesa" ou "Ir para a sala" quando já há mesa aberta.

## Playtest (Fase 4)

- `scripts/ux/playtest-carrossel.mjs` joga uma missão a partir do cartão em 360×640 e 412×892: "Jogar" escolhe
  a missão, "Preparar e iniciar" abre o jogo; de volta pelo "Início", o cartão fica "Em andamento" com
  "Continuar", que abre o "Missão salva" de sempre e retoma. Também mede a troca de cartão.
- Resultado local (08/12, Chrome headless, servidor com narrador falso): troca a 60 quadros por segundo
  (p95 de 17 ms por quadro), nenhuma tarefa longa, sem rolagem lateral em nenhuma etapa.
- No staging: `BASE=https://<staging> node scripts/ux/playtest-carrossel.mjs`.

## Testes

- `tests/js/carrossel.test.mjs`: ordem, cartão de abertura, setas, bolinhas, teclado.
- `tests/js/carrossel-carta.test.mjs`: cartão bloqueado sob névoa, concluído, rank e botões.
- `tests/test_carrossel_missoes.py`: recompensa só de leitura em `/api/missoes`.
- `tests/test_carrossel_campanhas.py`: grupo, chefe e recompensa das histórias; `historiaId` nas mesas.
- `scripts/ux/checar-carrossel.mjs` (abas Saga, Missão e Campanha): Chrome em 360×640, 412×892 e 1280×800 (rolagem lateral, encaixe no centro,
  arraste com o mouse, rolagem com o dedo, alvos de 44 px, Detalhes).
