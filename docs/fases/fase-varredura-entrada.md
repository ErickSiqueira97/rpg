# Fase — Varredura Visual, cartão 205: Entrada com cara de jogo

**Achado:** seção "Entrada" de `varredura-visual-resultado.md`. Quarto (último) cartão da cadeia
`app.js`/`index.html`/JS de tela (194 → 188 → 198 → 205). Não toca `gravura.css` nem `ux.css`.
Branch empilhada sobre o 198 (que está sobre 188 e 194): mesma cadeia, mesmo teto de peso.

## Checkpoint vivo

- [x] 1. Leitura dos prints e mapa das causas (abaixo).
- [ ] 2. Peso: abrir folga (a primeira tela está a 21 B do teto).
- [ ] 3. Validação própria em português (Entrada e Amigos), sem balão nativo.
- [ ] 4. Entrada sem quadrado dentro de quadrado; Aparência em painel único.
- [ ] 5. Aparência das páginas internas sem flutuar por cima do texto.
- [ ] 6. Testes focados, prints A/B nas 3 réguas, saldo de peso, relatório e op na fila.

## Causas

1. **Balão nativo em inglês ("Please fill out this field.")**: os formulários da Entrada (`#auth-form`)
   e de Amigos (`#amigos-form`) usam `required`/`minlength` e deixam o navegador validar; o texto do
   balão vem da língua do navegador, não da página.
2. **Formulário cru, quadrado dentro de quadrado**: a moldura dupla em volta do formulário e os campos
   com borda própria dentro dela.
3. **Aparência caixa dentro de caixa dentro de caixa**: painel com borda, as abas Visual/Dados e
   som/Voz num grupo com borda, e os chips com borda dentro; os chips quebram linha e sobram à direita.
4. **Aparência das páginas internas** (Privacidade, Changelog, Excluir conta): é outro painel, com
   Tinta e Modo escuro, em `position: absolute` (`styles.css:171`), e por isso abre por cima do texto.

## Correção

(preenchido ao fim de cada passo)
