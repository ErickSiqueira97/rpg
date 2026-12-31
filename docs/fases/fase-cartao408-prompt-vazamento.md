# Cartão 408: prompt interno do narrador vazando na Cena e no Diário

Branch `caju/cartao408-prompt-vazamento`, base `0e29ede2` (main, #836). Frente da Narração (Conta 2), depois do 399.

## Defeito (Quati, 31/12)

Texto do prompt interno (instruções do sistema/narrador) aparece para o jogador na Cena e fica gravado no Diário.

## Investigação (checkpoint vivo)

- [x] **Por onde o texto do modelo chega ao jogador.** Dois canais:
  1. a prosa (`<narrativa>` ou `narrativa.cena/sucesso/falha` da chamada única): passa por `limpar_prosa`
     (solo `turno_etapas.texto_da_cena`, mesa `grupo_narracao`, Torre `torre_narracao`); o duelo (`pvp.py`) monta a
     própria cadeia com `sem_jargao_do_motor`;
  2. o `<estado>` (JSON): `beat` (vira o `resumo`, a memória e o Diário), `local` e `lugar` (faixa da Cena),
     `objetivo`, `pistas`, `perigos`, `npcs[].notas/...`, `missoes[].resumo` (Diário/painel). Os dois produtores do
     estado são `story.parse_narration` (formato `<narrativa>/<estado>`, solo e mesa) e
     `narrador_unico` (chamada única). **Nenhum filtro de texto** era aplicado ao estado: só corte de tamanho.
- [x] **O que vaza.** O prompt traz um molde do `<estado>` com instruções no lugar dos valores
  (`"beat":"uma frase factual do que mudou, com o nome da ficha"`, `"local":"local exato, só se o jogador se moveu"`,
  `"pistas":["fato descoberto neste turno"]`, `"objetivo":"objetivo atual, ou o novo rumo..."`, `prosa para o
  jogador`). O modelo que copia o molde manda a instrução como valor, e ela vai direto ao Diário (beat, pistas,
  objetivo) e à Cena (local). Na prosa, o modelo que ecoa as regras ("Você é o narrador...", "Escreva em segunda
  pessoa", "NPCs têm vontade própria", "MEMÓRIA ESTRUTURADA", `<acao_do_jogador>`) passava pelo filtro, que só
  conhecia "motor/servidor/RESULTADO_TRAVADO".

## Correção (na saída compartilhada)

- `app/prosa_limpa.PROMPT_INTERNO`: as marcas que só o prompt tem (molde do estado, abertura do prompt, nomes de
  bloco, nomes de campo do JSON, "NPC", "protagonista", "o jogador").
- `sem_jargao_do_motor` (o filtro de "frase de bastidor") passa a tirar também a frase com marca de prompt. Ele já
  está no `limpar_prosa` e na cadeia do duelo: Cena de solo, mesa, Torre e duelo, sem chamada nova.
- `estado_sem_prompt(estado)`: valor de texto do estado com marca de prompt ou do motor sai (texto vira vazio, item
  de lista sai). Chamado nos dois produtores (`parse_narration` e `narrador_unico`), antes de o `beat` ser tirado.
  Assim o beat, o resumo, a memória e o Diário nascem limpos; o beat de reserva (feito da prosa) também passa pelo
  filtro.
- Prosa que era só bastidor (motor ou prompt): `parse_narration` a esvazia, e entra a nova tentativa ou a reserva
  (antes a Cena ficava vazia depois da limpeza).
- Leitura (`db.get_saga`): a narração gravada e o `resumo` passam pelo filtro, então o que foi gravado antes da
  correção também chega limpo, sem migração.

## Régua do cartão 409 (importador/verificador)

- Defeito de **cano** (o texto vem do modelo em tempo de jogo), mas a classe cabe no verificador: o texto da missão
  que o narrador copia não pode trazer marca de prompt. `scripts/gerador/portao.py` P6 ganha `PROMPT_INTERNO`, e a
  varredura do catálogo na classe roda num teste (resultado abaixo).

## Testes

- [x] `tests/test_cartao408_prompt_vazamento.py` (19 verdes): frases do prompt saem da prosa e a cena fica; prosa
  comum e o chefe "Eco do Protagonista" ficam; o molde copiado não chega ao estado (parse e chamada única); turno
  por SSE com prosa e estado vazados (solo e chamada única) chega limpo na Cena, no resumo, no histórico e no mundo;
  histórico e resumo antigos saem limpos na leitura; portão recusa; varredura do catálogo zerada na classe.
- [ ] Gates: ruff, catraca, `node --test tests/js/*.test.mjs`, pytest da vizinhança.

## Divergências do plano / limites

- Sem amostra do texto exato do Quati no quadro: as marcas saem do próprio prompt (molde e regras).
- O `mundo` já gravado (pistas, objetivo, local antigos com vazamento) não é filtrado na leitura: o filtro de texto no
  `mundo` inteiro apagaria ids legítimos (`marcosOrdem` guarda `causaDescoberta`). Esses campos são reescritos pelo
  jogo daqui para a frente.
- Mesmos arquivos do 399 (`prosa_limpa.py`, `db.py`, `portao.py`): é a mesma frente, em sequência. O 408 alarga o
  filtro que já existe em vez de criar chamada nova, para o conflito com o 399 ficar mínimo; se o 399 mergear antes,
  eu rebaseio.
