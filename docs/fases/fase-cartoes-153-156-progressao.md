# Cartões 153 + 156: o Farol em mesa não libera o jogador novo

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/cartoes-153-156-progressao`, base `main`
`57d5a0e5`. Conta 3. Sem push, PR ou merge: a mesa publica.

## Sintomas (Quati, mesa do Farol com o trio, 24/12)

- **153.** Depois do Farol concluído (o Histórico mostra), as missões Rank E seguem "Bloqueada · concluir a primeira
  missão" e o convite de mesa diz "Nenhum herói seu pode entrar nesta mesa ainda".
- **156.** O botão Aceitar do convite de mesa não tem efeito. Provável mesma raiz: o herói não é reconhecido como
  liberado.

Fora do escopo: o logout ao recarregar a página (outro cartão).

## Regra que não muda

Farol → Prova → Rank E. Herói que não concluiu o Farol continua vendo "concluir a primeira missão". Nada de liberar
Rank E direto nem de mexer na régua da Guilda.

## Andamento

- [x] Passo 0: documento da fase (este commit).
- [ ] Passo 1: reprodução (anfitrião + convidado no Farol em mesa; controle solo; dump da ficha de cada herói).
- [ ] Passo 2: correção mínima na raiz.
- [ ] Passo 3: testes-trava (153 e 156), provados falhando sem a correção.
- [ ] Passo 4: gates (suíte focada + vizinhança, ruff, catraca, trava do Padrão Anti-IA, prova visual 3 telas).
- [ ] Entrega: `~/workspace/orquestracao-claude/cartoes-153-156-resultado.md`.

## Reprodução

(a preencher)
