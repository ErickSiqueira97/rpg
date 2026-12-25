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

Script fora do repositório: `~/workspace/orquestracao-claude/cartoes-153-156-tmp/repro.py` (API com o narrador falso,
duas contas novas + uma terceira com rank E para abrir a segunda mesa, Livro-caixa).

### Rodada 1: caminho direto da mesa (SQLite e PostgreSQL 16)

Farol em mesa, anfitrião + convidado, a rodada final fecha com `encerrado/vitoria`. **Os dois heróis são pagos**:

| Herói | `guilda.feitos` | `conclusoesXp` | `descobriu_guilda` | portão | Livro-caixa `faltam` |
|---|---|---|---|---|---|
| Anfitrião | missao + chefe (farol) | `{farol-de-vespera: 1}` | True | Prova | fazer a Prova da Guilda |
| Convidado | missao + chefe (farol) | `{farol-de-vespera: 1}` | True | Prova | fazer a Prova da Guilda |

Igual em SQLite e em PostgreSQL. A suspeita (a) (visão sem `roteiroId`) cai: a visão leva o `roteiroId` e o feito
"missao" é gravado. A gravação não some ao fim da mesa nem ao voltar ao quadro.

**Achado do 156 nesta rodada:** mesmo com o Farol pago, o convite do Livro-caixa vem com `herois: []` e o Aceitar
dá 409 "Falta: fazer a Prova da Guilda". É o portão funcionando: entre o Farol e a Prova o herói não pode nenhuma
mesa (a Prova é só solo, `mesa_missoes.aceita_mesa`). O teste-trava do 156 pedido no brief ("herói elegível na
mesa do Livro-caixa depois do Farol") contradiz a regra Farol → Prova → Rank E. Divergência nomeada; ver decisão abaixo.

(em andamento: variações da rodada 2)
