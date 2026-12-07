# Carrossel de sagas, missões e campanhas

Troca as listas verticais por um carrossel horizontal (`static/carrossel.js`), em fases, um PR por fase:

| Fase | Onde | Estado |
| --- | --- | --- |
| 1 | Aba Saga (`#saga-lista`) | este PR |
| 2 | Hub do herói, aba Missão (`#prep-catalogo`) | a fazer |
| 3 | Aba Campanha, histórias de grupo (`#grupo-catalogo`) | a fazer |
| 4 | Polimento e playtest no staging | a fazer |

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

## Testes

- `tests/js/carrossel.test.mjs`: ordem, cartão de abertura, setas, bolinhas, teclado.
- `scripts/ux/checar-carrossel.mjs`: Chrome em 360×640, 412×892 e 1280×800 (rolagem lateral, encaixe no centro,
  arraste com o mouse, rolagem com o dedo, alvos de 44 px, Detalhes).
