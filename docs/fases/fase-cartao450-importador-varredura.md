# Fase: cartão 450, partes 2 e 3 — o verificador aprende a classe e a varredura zera

Branch `caju/cartao450-importador-varredura` (Conta 3), base `fa4aac52`. A parte 1 (mecanismo) é o PR #885
(`docs/fases/fase-cartao450-fechamento-grupo.md`). Sem PR aberto por esta frente: quem abre é a mesa.

## A classe do defeito

A rodada da mesa reconcilia os marcos sobre o mundo comum, que não tem `local` (o lugar é de cada herói). Um passo
que o juiz do turno fecha **pelo lugar do herói** (um marco narrativo com ponto `obj-<marco>` no mapa) fecha no solo e
fica 0/1 na mesa, se alguma leitura do juiz olhar só `world["local"]`. Dois caminhos fecham pelo lugar:

1. a chegada: o crédito `local_alcancado` (`passo_da_cena.credita_chegada`);
2. o marco do lugar: o teste vencido que não cita o marco vale para o do lugar onde o herói está
   (`desfecho.marco_da_acao`). Esse caminho serve a campanha, os contratos, as rotinas de caça e os atos de saga.

O #885 corrigiu os dois, mas o verificador (`caminho_de_avanco.chegada_na_mesa`) só jogava o caminho 1, e só nos
marcos do molde do importador.

## Checkpoint

- [x] Sonda diferencial (solo × mesa, herói no ponto do marco, chegada e teste vencido) no catálogo inteiro
  (`scripts/checar_catalogo_375.catalogo`, 416 roteiros que abrem em mesa): **0** com o mecanismo atual; **203**
  passos com a leitura antiga (só `local`). O `chegada_na_mesa` do #885 via 3 deles.
- [ ] `chegada_na_mesa` vira a checagem da classe: todo marco narrativo com ponto no mapa que fecha pelo lugar no
  solo fecha na mesa (chegada e marco do lugar)
- [ ] Testes: pega o defeito com a leitura antiga; as missões saudáveis passam
- [ ] Varredura com a checagem nova (`checar_catalogo_375 --check`)
- [ ] Gates: ruff, catraca, testes focados e vizinhança
- [ ] Push e relatórios em `comentarios/` (450 e 409)
