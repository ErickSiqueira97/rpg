# Exceções registradas do `static/styles.css`

Resíduo da F3 (cartão 119): os 8 achados que sobraram no `styles.css` (a folha que **define** os
tokens) depois das fatias anteriores. Nenhum tem token exato nem passo a ≤1,6px. Não se migra nada
à força: cada um fica classificado e registrado aqui. Este registro não é brecha pra copiar o valor
em outro lugar (Padrão anti-IA, §6).

Há dois registros, e os dois valem:

1. **Este documento**: a lista completa, com seletor, valor e motivo.
2. **O override da trava**: `scripts/anti-ia/stylelint-tokens.config.cjs`, bloco `excecoesStyles`,
   aplicado só a `**/styles.css` (no repositório só existe `static/styles.css`), no mesmo mecanismo
   do `excecoesGravura`/`excecoesUx` (propriedades concretas disjuntas, valor nomeado por
   propriedade). Cada bloco de lá aponta pra seção daqui (§ S1–S5). A regra **não** foi desligada
   pro arquivo: provado com um `styles.css` de teste, em que `gap: 0.85em`, `margin: -2px`,
   `padding-right: 1.25rem`, `padding-left: 2.6rem`, `outline-color: #e6cf94`, `font-size: 0.9em`
   e `background-color: #cfa94a` acusam (7 de 7) e só `color: #cfa94a` passa. O mesmo conteúdo com
   outro nome de arquivo acusa 8 de 8.

## Como as contagens foram medidas

- **Base:** main `74034f48`. O stylelint da casa no `static/styles.css` dava **8 achados**, cada um
  numa declaração de valor único (8 pedaços).
- **Trocas diretas:** nenhuma (ver § S5: o `#cfa94a` previsto pra virar `var(--ouro)` não é igual
  ao token nos dois temas).
- **Depois:** 8 pedaços em 8 pares (propriedade, valor), todos nos § S1–S5. Rodando o stylelint da
  casa no arquivo, sai **0 achado**.

## Grupos (override da trava, § S1–S5)

| § | Grupo | Pedaços | Valores nomeados |
|---|---|---:|---|
| S1 | medida relativa à letra | 1 | `font-size: 0.85em` |
| S2 | técnica sr-only | 1 | `margin: -1px` |
| S3 | reserva de layout | 1 | `padding-right: 2.6rem` |
| S4 | recuo e vão sem passo perto | 3 | `padding-left` `1.25rem` `1.7rem`, `gap: 1.25rem` |
| S5 | tinta fixa da tela de carregamento | 2 | `color` `#cfa94a` `#e6cf94` |
| | **total** | **8** | |

### S1 · medida relativa à letra

- **Seletor:** `.arquetipo-opcoes span` (linha 179), `font-size: 0.85em`.
- **Motivo:** valor em `em` é exceção da régua (Padrão §1): a linha de apoio acompanha o corpo do
  botão onde está. Mesmo grupo do § B6/U6.

### S2 · técnica sr-only

- **Seletor:** `.visually-hidden` (linha 231), `margin: -1px`.
- **Motivo:** a receita padrão de texto só pra leitor de tela (caixa de 1px recortada). O -1px é
  funcional, não visual; não há o que tokenizar.

### S3 · reserva de layout

- **Seletor:** `.card-personagem h3` (linha 184), `padding-right: 2.6rem`.
- **Motivo:** guarda o lugar do botão posicionado no canto do cartão de personagem. 2,6rem (41,6px)
  fica acima da escala (`--espaco-largo` 24px) e sem passo a ≤1,6px; a medida é a do vizinho, não
  um passo de espaçamento. Mesmo grupo do § B5/U4.

### S4 · recuo e vão sem passo perto

- **Seletores:** `.detalhamento ul` (linha 204, `padding-left: 1.25rem`), `.milestone-track`
  (linha 252, `padding-left: 1.7rem`), `.carregando` (linha 275, `gap: 1.25rem`).
- **Motivo:** 1,25rem (20px) cai a 4px de `--espaco-amplo` e de `--espaco-largo` (o mesmo
  B2/B3/U2, **com dono até a mesa decidir** passo novo ou arredondamento com prova visual).
  1,7rem (27,2px) fica a 3,2px de `--espaco-largo`. Os dois passam do teto de 1,6px: arredondar é
  mudança visual.

### S5 · tinta fixa da tela de carregamento

- **Seletores:** `.carregando` (linha 276, `color: #cfa94a`), `.carregando-frase` (linha 293,
  `color: #e6cf94`).
- **Motivo:** a tela de carregamento é **paleta escura fixa nos dois temas** (comentário da seção
  no arquivo). O brief previa `#cfa94a` → `var(--ouro)`, mas `--ouro` só vale `#cfa94a` no tema
  escuro; no claro é `#a8822a` (`:root`, linha 19). Trocar faria a tinta do carregamento escurecer
  no tema claro sobre o fundo escuro fixo — mudança visual e de contraste. Nenhum `--fixo-*` vale
  `#cfa94a` nem `#e6cf94`. Candidatas a um `--fixo-*` novo, decisão da mesa (token novo está fora
  desta fatia).

## Fora do registro

Nada: o stylelint da casa no `static/styles.css` sai com **0 achado**.
