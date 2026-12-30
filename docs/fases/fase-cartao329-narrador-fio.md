# Cartão 329 · Narrador se perde (290/296) — reaberto pelo veredito do trio

Branch `caju/cartao329-narrador` (Conta 3), a partir da main `52c2222a`. Parente do D7 (cartão 326, branch
`caju/cartao326-narracao-estado`, head `b1788c1e`, ainda fora da main): o que aquela branch corrige (contexto da mesa,
presença do NPC com segredo, local recusado) é dela e não se repete aqui.

## Evidência lida

- `cartao290-diagnostico.md` (causas A e B do gateway, corrigidas em #634/#636), `cartao290-evidencia-bambu.md`
  (Livro-caixa do Mercado de Sal: na abertura e depois de "Pergunto a Tico, com calma, o que ele viu quando deixou o
  cofre aberto e quem passou por aqui."), `RESUMO-narrador-status.md`, `conta3-290c-resultado.md` (dano da reserva,
  objetivos da Caçada, nomes colados: #676–#678), `conta3-326-resultado.md` e o diff da branch do 326.
- O texto da deliberação do trio (Sol + Quati, noite de 28/12) e os prints do Bambu **não estão no workspace**
  (procurei em `~/workspace/orquestracao-claude` inteiro). A reprodução parte das frases exatas que estão nos arquivos
  acima. Divergência nomeada no PR.

## Causa raiz (provada na main, `tests/test_cartao329_fio_da_cena.py`)

O narrador não recebia **o fim da cena anterior**. No solo, o histórico do pacote (`story.assemble_context`) leva as
últimas mensagens gravadas, cada uma cortada em `message_max_tokens` = 180 tokens (720 caracteres) por
`_clip_message`, que guardava **o começo** e jogava fora o resto. E a cena gravada começa pelas linhas do motor
(`turno_etapas.texto_da_cena` põe `resolved["linhas"]` no topo: escolha, teste, dano), seguidas de 2 a 4 parágrafos.
Resultado: o narrador lia as linhas do motor e o 1º parágrafo, nunca a última fala nem o gancho — exatamente onde a
cena parou. Ele escreve o turno seguinte a partir do começo da cena anterior: "perde o fio" e "recomeça".

Reprodução pelo caminho real (API, banco, Livro-caixa do Mercado de Sal, gateway que grava o pacote): no turno da frase
do Bambu, o histórico que o narrador recebe da abertura é `⚖️ Escolha: Tico, o aprendiz, implora…` + o começo do
parágrafo do mercado, cortado em "as balanças de cob…". A fala de Tico que fecha a abertura ("Alguém mexeu no cofre
antes do sino das seis") não chega. No turno seguinte, a resposta de Tico ("Foi um homem de luvas cinzentas…") também
não. Com 3 parágrafos de prosa pt-BR (o que o prompt pede), isso vale para quase todo turno; com combate (várias linhas
do motor no topo) sobra ainda menos prosa.

Não é a mesma causa do 326: lá foi o contexto da mesa (o histórico da mesa vai inteiro, sem corte), a presença do NPC
com segredo e o local recusado. Também não é o gateway (#634/#636): aquilo era o mesmo turno sendo apagado; isto é o
turno seguinte começando sem o fim do anterior.

## Plano

- [x] P1. Reproduzir na main, pelo caminho real (API, gateway gravador), o que o narrador recebe no turno seguinte.
- [x] P2. Corrigir na causa: `_clip_message(..., fim=True)` para a cena do narrador guarda o fim (a partir do começo de
      uma frase); a fala do jogador segue guardando o começo. O orçamento do histórico mede o mesmo corte. Mesmo teto
      de tokens (sem custo novo).
- [ ] P3. Testes dos casos do Bambu + vizinhança.
- [ ] P4. Gates (ruff, catraca), push, PR draft, CI, resultado.

## Checkpoint

- 30/12: evidência lida; documento da fase aberto.
