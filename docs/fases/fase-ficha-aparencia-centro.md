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

1. [ ] PR aberto com este documento.
2. [ ] CSS: centralizar o `summary` e o conteúdo do `details.retrato-trocar` (só esta seção), nas três vistas.
3. [ ] Tirar o ◆ só deste `summary` e a canetinha do botão (JS + CSS do `span`); comentários e testes acompanham.
4. [ ] Checador `scripts/ux/checar-ficha-foto.mjs`: novo item (e) bloco centrado e sem ícones, nas 3 vistas.
5. [ ] Provas: checador nas 3 vistas, testes JS e pytest focados da ficha, ruff e catraca (se tocar Python).

Fora do escopo: as outras seções da ficha (Atributos, Estatísticas, Origem, Poderes), a criação do herói (`#ficha`),
o comportamento de editar foto, voltar à gravura e trocar o corpo.

## Andamento

- (vazio)
