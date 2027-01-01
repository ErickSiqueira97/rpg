# Cartão 400 — voz do narrador bloqueia o Agir/Atacar durante a leitura

Branch `claude/cartao400-voz-nao-trava-agir`, base `main` em `c6ebd12` (#826).

## O relato

Só o título do cartão chegou ("Voz do narrador bloqueia o Agir/Atacar durante a leitura"); o relato do QA não está
no repositório nem nos PRs. O escopo abaixo saiu do título e do código.

## Causa

- Nenhum código desabilita o Agir, os golpes ou o Atacar por causa da voz (o `voz.js` só mostra a faixa "Narrador
  lendo"; o solo trava pelo `envioDeAcao.ocupado()`, a mesa pelo `estadoDoPronto`, que já ignora a voz).
- O que trava é a rede. O cartão 295 achou a causa de base: o navegador abre no máximo 6 conexões HTTP/1.1 por site
  e cada síntese do Kokoro/Piper leva segundos (25–45 s para 3 frases em paralelo no servidor de 1 CPU). O 295 passou
  a abortar as frases que ninguém vai tocar, mas a janela de pré-busca seguiu com **4 pedidos no ar** (a frase da vez
  e as 3 seguintes).
- Com 4 das 6 conexões presas na voz, sobram 2 para o resto: o stream do turno, a consulta da mesa a cada 3 s, o POST
  do Agir/Atacar, os pedidos do fim do turno (`/api/personagens`, `/api/sagas`) e os módulos da mesa de dados. Na
  mesa em grupo e no duelo a voz não para quando o jogador age (de propósito: ela segue lendo), então o POST da ação
  espera vaga enquanto a cena é lida.
- O servidor sintetiza só 2 frases por vez (`voz_simultaneas`, padrão 2): a 3ª e a 4ª só esperavam lá, segurando
  conexão sem ganhar nada.

## Correção (`static/voz.js`)

- `criarServidorSynth` põe no ar no máximo `VOZ_NO_AR_MAX = 2` pedidos de voz. A janela lógica continua a mesma (a da
  vez e as 3 seguintes); o que passa de 2 espera numa fila própria, sem conexão, e sai na ordem da leitura assim que
  uma síntese termina.
- A frase da vez fura a fila (se já estava pedida como pré-busca, passa à frente das seguintes).
- Abortar (Parar, Pausar, turno novo, texto trocado) tira da fila sem usar conexão; abortado no ar, a vaga volta na
  hora.

## Provas

- `tests/js/voz.test.mjs`: dois testes novos (nunca mais que 2 conexões com síntese lenta, fila na ordem; a frase da
  vez fura a fila e a abortada na fila não usa rede) e o teste do 295 ajustado (4 pedidos vivos, 2 no ar). Os três
  falham no `voz.js` antigo.
- `node --test tests/js/*.test.mjs`: 729/729. `ruff check app`: ok. `python scripts/catraca.py`: ok.
- O pytest não rodou aqui (ambiente sem as dependências do app); fica para o CI.

## O que não foi provado

- Não reproduzi no navegador com o Kokoro de verdade (sem as dependências do servidor neste ambiente). A suposição é
  que o QA viu a voz do servidor lendo; com a voz do aparelho (Web Speech) não há pedido de rede e este cartão não
  muda nada.
- Se o servidor da produção fala HTTP/2 com o navegador, o limite de 6 conexões não existe e a causa seria outra.
