# Fase — Cartão 361 · Nota 91 · Narração (Conta 3)

Branch `caju/cartao361-narracao`. PR aberto pela mesa. Fonte: `plano-nota-91-30-12.md`, frente Narração.

## Checkpoint

| # | Item | Estado | Commit |
|---|------|--------|--------|
| 1 | "Rumo:" fora da prosa | feito | e5e41278 |
| 2 | Prosa fiel ao estado (o que restou após #791) | feito | cd815701 |
| 3 | Pessoa fixa em "você" | feito | 36a1fcbc |
| 4 | Texto transmitido não muda | feito | e52cfd03 |
| 5 | Frase própria da rerrolagem da Inspiração | feito | dc7becca |
| 6 | Escolha final da Prova com peso | feito | 990046bc |

Gates: ver o relatório `conta3-361-resultado.md` (fora do repositório).

## Causa raiz e correção (mecanismo compartilhado)

1. `pontos.texto_do_rumo` e `falha_repetida.linhas_da_saida` escreviam o rótulo "Rumo:" no texto; a tela já marca o
   parágrafo pela classe `rumo`. O rótulo saiu do texto.
2. O #791 cobriu "tomba" com o inimigo de pé e "se solta" com o herói Agarrado. Restavam, do plano: morto que recua/foge
   (o verbo não estava em `_ATAQUE_DO_ATOR`) e golpe multiplicado na prosa ("três golpes" com 1 rolado). A trava nova é
   `memory.conferir_golpes_contados`, em `validar` (vale para toda missão). Armadura/escudo saiu no #789.
3. Nada media a pessoa da prosa. `prosa_limpa.troca_de_pessoa` (fora das falas: nome do herói como sujeito ou
   "o protagonista" junto de "você") vira o problema `pessoa` da `ConferenciaCena`: pede a reescrita; sem ela, a cena
   fica (não cai na narração segura).
4. Na chamada única (padrão de produção) o servidor mandava o rascunho inteiro em `token` ANTES de conferir, e a
   `troca` reescrevia na tela o que o jogador já lia. Agora a prosa vai à tela uma vez, depois da conferência
   (no streaming, idem: o rascunho fica no servidor). A `troca` restante só acrescenta linhas (queda de rank etc.).
5. A resposta à oferta de Inspiração usava as linhas do motor como prosa: na tela a linha do rolamento aparecia duas
   vezes. A prosa agora é uma frase própria do resultado (`turno_etapas._FRASE_INSPIRACAO`).
6. `desfecho.em_desfecho` exclui a Prova, e o narrador não recebia nada no turno da escolha final: seguia a regra geral
   ("termine com a cena viva") e a reserva fechava com "O que você faz agora?". `desfecho.linhas_narrador` ganha
   DECISÃO FINAL (condicional, antes do motor, para a chamada única) e DECISÃO FINAL TOMADA NESTE TURNO (depois), para
   toda missão; a reserva fecha com "A escolha está feita" em vez da pergunta.

## Divergências

- Item 4 muda a sensação de espera: a prosa começa a se revelar depois da conferência, não no primeiro token. Na
  chamada única (produção) a diferença é só o tempo dos validadores; no streaming (`NARRADOR_CHAMADA_UNICA=0`) é a
  geração inteira.
- Item 3 é heurístico (regex); falso positivo custa uma reescrita, nunca troca a cena pela narração segura.
