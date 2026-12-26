# Fase — Varredura Visual: Licença SRD órfã/duplicada (cartão 186)

## Diagnóstico (causa)
- PR #427 pôs a "Licença SRD" num `<footer>` de corpo com `position: sticky; top: 100vh` e
  `text-align: right` (ux.css): em toda tela curta do app o link ficava pregado no canto inferior
  direito, flutuando sem âncora (Loja, Rankings, Treino, Missão, Mesa).
- O mesmo crédito existia TRÊS vezes no `index.html`: a dobra do rodapé (`#credito-srd`), uma cópia
  local no fim da vitrine da Loja (`#credito-srd-loja`) e outra no Bestiário
  (`#credito-srd-bestiario`) — daí o texto legal cru no fim das compras e a duplicação na Mesa
  (a cartela flutuante do rodapé aberta por cima da tela, com o link repetido embaixo).
- O link "créditos" das Técnicas (`tecnicas.js`, `href="#credito-srd"`) abria essa dobra via
  handler no `app.js` — e o `querySelector(".credito-srd-dobra")` pegava a PRIMEIRA dobra do DOM
  (a da Loja), não a do rodapé.

## Correção
- Um lugar só: a folha de **Créditos** (menu da conta). `static/creditos.js` ganha o bloco
  "Regras e licença" com a atribuição exigida pela CC BY 4.0 em letra miúda
  (`static/creditos.css`, tokens).
- `static/index.html`: removidas as 3 dobras e o `<footer>` do corpo.
- `static/tecnicas.js`: a linha vira texto só ("…créditos no menu da conta"), sem link.
- `static/app.js`: removido o handler de clique em `a[href="#credito-srd"]`.
- `static/ux.css` (mínimo): fora a regra que escondia o rodapé na Loja-tela, as regras
  `.credito-srd-local` e as menções à dobra nos seletores da Loja. As regras de
  `footer .credito-srd-dobra` FICAM: são das páginas avulsas (privacidade, excluir-conta,
  changelog), documentos onde a dobra no fim da página é o lugar certo — fora do escopo do 186.
- Testes/checadores atualizados pro comportamento novo (nada de enfraquecer: as asserções
  passam a exigir AUSÊNCIA da dobra no app e PRESENÇA do crédito nos Créditos).

## Verificação
- [x] pytest focado (creditos, ux4, hub_tecnicas, srd_origem, privacidade, excluir_conta): 37 passed
- [x] ruff limpo; catraca exit 0
- [x] stylelint: ux.css 0 erros; creditos.css sem achado novo (2 pré-existentes da base, linhas 3–4, fora do diff)
- [x] prints antes/depois (servidor falso, Chromium headless): 18 prints fix-srd-* em auditoria-141-sprint/prints-extra/ — Loja-fim, Mesa-fim e Créditos-fim nas 3 réguas; medido no DOM: antes Loja com dobra visível=1 e Mesa com rodapé; depois dobra=0, sem rodapé, bloco SRD 1× visível dentro da folha de Créditos, 0 erros de JS
