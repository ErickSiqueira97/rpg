# Ficha do herói — "Retrato e corpo" centrado e sem ícones genéricos

Fonte da verdade do andamento. Branch `caju/ficha-aparencia-centro`, base `6b1d522` (main).

## Pedido

QA do Erick (22/12, print anotado): na Ficha do herói, a seção "Retrato e corpo" fica toda encostada à esquerda,
perdida na folha larga (cabeçalho, "Editar foto", "Usar a gravura da raça", "Corpo do boneco no inventário" e a
pílula Masculino/Feminino). E tem ícones genéricos: o marcador "◆" antes do título e a canetinha "✎" do botão.

## Onde mora

- `static/index.html`: `#ficha-aventura > details.retrato-trocar`.
- `static/retrato.js::montarEditarFoto`: monta o botão "✎ Editar foto" e o "Usar a gravura da raça".
- `static/gravura.css`: `.gravura details > summary::before` (o marcador ◆, padrão de **todo** `details` do jogo)
  e `#ficha-aventura .retrato-trocar`.
- `static/ux.css`: bloco "Ficha do herói (22/12)" (`.retrato-editar`, `.corpo-segmentado`, `.pilula-segmentada`).

## Plano

1. [~] Branch publicada com este documento (`1c8aef2`). **PR não aberto daqui:** o `gh` não tem login nesta máquina e
   a ferramenta do GitHub foi negada. Falta abrir o PR `caju/ficha-aparencia-centro` → `main` (título e corpo abaixo).
2. [x] CSS: centralizar o `summary` e o conteúdo do `details.retrato-trocar` (só esta seção), nas três vistas.
3. [x] Tirar o ◆ só deste `summary` e a canetinha do botão (JS + CSS do `span`); comentários e testes acompanham.
4. [x] Checador `scripts/ux/checar-ficha-foto.mjs`: novo item (e) bloco centrado e sem ícones, nas 3 vistas.
5. [x] Provas: checador nas 3 vistas, testes JS e pytest focados da ficha, ruff e catraca (se tocar Python).

Fora do escopo: as outras seções da ficha (Atributos, Estatísticas, Origem, Poderes), a criação do herói (`#ficha`),
o comportamento de editar foto, voltar à gravura e trocar o corpo.

## Andamento

- `7f09105` `static/retrato.js`: o botão é `textContent = "Editar foto"`, sem o `span` do ✎. Comentários de
  `app.js`/`ux.css` acompanham. `tests/js/retrato-envio.test.mjs` passa a exigir o texto exato e nenhum `span` no botão.
- `81cd261` `static/ux.css` (bloco da Ficha 22/12): `details.retrato-trocar` com `text-align: center`, o `summary` com
  `justify-content: center` e `::before` desligado, o seletor (Editar foto + Usar a gravura) e a linha do corpo com
  `justify-content: center`. Some a regra morta `.retrato-editar > span`.
- `83cba2d` `scripts/ux/checar-ficha-foto.mjs`: (c) espera "Editar foto"; novo (e) mede o desvio do centro de cada peça
  em relação ao meio do bloco (o par quando estão na mesma linha), o ◆ desligado, nada de ícone no botão, Atributos
  ainda à esquerda e nada estourando a tela.

## Achado registrado

O ◆ **é padrão** de todo `details` do jogo (`.gravura details > summary::before` em `gravura.css`, a `--marca` em
carmim, que gira ao abrir). Só o desta seção saiu. As outras seções da ficha (Atributos, Estatísticas, Origem, Poderes)
são `section > h3` e não têm o ◆; seguem como estavam.

## Provas (22/12)

- Checador `checar-ficha-foto.mjs` em servidor local (`RPG_LLM_FAKE=1`, `CADASTRO_MAX_POR_IP=100`): **Tudo certo** nas
  três vistas. Desvio do centro, em px: 360×640 e 412×892 todos 0 (título, Editar foto, Usar a gravura, rótulo, pílula);
  1366×768 título 0, Editar+Usar 0, rótulo+pílula (mesma linha) 0, folha de 895 px.
- Prints conferidos a olho: `ficha-com-foto-1366x768.png` e `ficha-corpo-360x640.png`.
- `node --test tests/js/*.test.mjs`: 314/314. Pytest focado (retrato, CSP, cota/peso/paleta, ficha, telas): 71 passou,
  3 pulados. `ruff check .` limpo. `python scripts/catraca.py`: saída 0 (nenhum Python tocado).
- Suíte inteira (`pytest -n 12 tests/`): 5948 passaram, 25 pulados, **1 falhou**: `test_carga::test_cem_jogadores_simultaneos`
  (p95 de 53 s na suíte e de 36 a 45 s sozinho, contra um limite de 30 s). Na main `6b1d522`, num worktree limpo, falha
  igual (40 s): é a máquina, não esta frente, que só mexe em CSS/JS da ficha. O CI deve confirmar.

## Para abrir o PR (pendente: precisa de alguém com acesso ao GitHub)

- Título: `Ficha do herói: "Retrato e corpo" centrado e sem ícones genéricos`
- Corpo: o resumo de "Andamento", "Achado registrado" e "Provas" acima. Divergência do plano: nenhuma no código; o
  único desvio de protocolo é que o PR não foi aberto antes de codar (sem login no `gh` e sem permissão para a
  ferramenta do GitHub nesta sessão). A branch foi publicada primeiro, com este documento.
- Não mergear: a mesa publica.
