# Fase — Voz do narrador segue o gênero do herói

Relato do Erick (21/12 22:22, jogando depois do merge do #371): "melhorou um pouco, mas o
narrador está usando voz masculina para personagem feminino".

## Diagnóstico (causa provada no código)

- O gênero do herói (`sheet["corpo"]`, `"masculino"`/`"feminino"`, exposto ao cliente como
  `ficha.corpo`) **não entrava em nenhum ponto da escolha da voz**:
  - Fonte navegador: `escolherVoz(vozes, nome)` em `static/voz.js` ranqueava só por nome
    salvo → natural/neural → Google → rede → padrão → primeira. Gênero nunca foi critério.
  - Fonte servidor: a voz é `config.vozServidor`, com padrão `santa_narrador` (Kokoro) para
    todo mundo, qualquer que seja o herói.
- **Regressão do #371 (fonte navegador): provável, com mecanismo provado no diff.** Antes do
  #371, um único passo `/natural|neural|google|online/i` devolvia a primeira voz **na ordem
  da lista** que casasse com qualquer termo. O #371 virou prioridade por critério: natural/
  neural primeiro (em qualquer posição da lista), depois Google, depois qualquer voz de rede
  (`localService === false`) — esta última passando à frente da voz `default` do aparelho.
  Num aparelho cuja lista traz a voz feminina do Google ("Google português do Brasil") antes
  de uma voz natural masculina, o código antigo escolhia a feminina e o novo escolhe a
  masculina. Sem o aparelho do Erick na mão, não dá para apontar a voz exata que ele ouviu;
  o mecanismo de troca está no diff.
- **Fonte servidor não é regressão do #371** (lá ele só mexeu na janela de pré-aquecimento),
  mas o padrão já era masculino para herói feminino: pelos prefixos do Kokoro (`pf_` =
  feminina, `pm_` = masculino), `santa_narrador` é mistura de `pm_santa` (70%) com `am_onyx`
  (30%), ambos masculinos. A única voz feminina pt-BR do Kokoro no catálogo é a `pf_dora`.

## A regra

A voz automática segue o corpo do herói ativo: feminino → voz feminina; masculino → voz
masculina. Trocou de herói (ou trocou o corpo na Ficha), a próxima frase já usa a voz do novo
herói. A escolha nominal que o jogador fez nos ajustes (nome da voz do aparelho ou voz do
servidor fora do par automático) é escolha explícita e continua mandando.

- **Navegador:** `generoDaVoz(voz)` classifica pelo nome (marcadores "feminino/male/
  mulher…", prefixo `pf_`/`pm_`, a voz pt-BR do Google — feminina — e nomes conhecidos:
  Maria, Francisca, Luciana, Camila, Thalita, Dora… × Daniel, Felipe, Ricardo, Antônio,
  Alex…). `escolherVoz(vozes, nome, genero)`: nome salvo vence; senão o gênero filtra
  primeiro e o ranking de qualidade do #371 decide dentro do gênero. Sem voz do gênero no
  aparelho, lê a melhor de gênero desconhecido; sem nenhuma, a melhor pt-BR (teto do
  aparelho, nomeado).
- **Servidor:** cada motor tem o par de narrador — Kokoro: Dora (`pf_dora`) × Santa
  narrador (`santa_narrador`); Edge: Francisca × Antônio. O automático troca **dentro do
  par** conforme o herói (o par é a dupla automática do motor; quem escolheu nominalmente
  uma voz **fora** do par — Thalita, Alex, um Piper — fica com ela). **Piper pt-BR só tem
  vozes masculinas no catálogo** (Faber, Cadu, Jeff): herói feminino no Piper segue na voz
  escolhida — divergência nomeada, sem inventar voz.
- **Reserva:** quando a voz do servidor falha, a frase sai pela voz do aparelho — que já é a
  escolhida com o gênero do herói (`vozDoAparelho()`).

## Fiação (app.js)

`fichaAtual.corpo` é a fonte. O app.js informa o gênero ao módulo de voz ao carregar o
módulo, ao ligar a voz, ao entrar na missão (onde `fichaAtual` é definida), ao atualizar a
ficha e ao trocar o corpo na Ficha. Herói sem corpo gravado segue o padrão do servidor do
jogo (`corpo_do_boneco` → "masculino"), o mesmo da gravura.

## Verificação

- [x] Testes JS novos: `generoDaVoz`, `escolherVoz` por gênero (incl. o caso da regressão
      do #371 e o nome salvo vencendo), troca de herói no meio da sessão (navegador),
      pares do servidor (Kokoro/Edge), voz fora do par respeitada, Piper sem feminina.
      `tests/js/voz.test.mjs`: **43/43**; suíte JS completa: **304/304** (o harness de
      `entrada-saguao.test.mjs` ganhou o stub de `atualizarGeneroDaVoz`).
- [x] Testes Python de voz sem regressão: **21/21** (`test_voz_narrador.py` +
      `test_vozes_servidor.py`). O diff não toca Python.
- [x] `ruff check` limpo e `python scripts/catraca.py` **exit 0**.
- [x] Push SSH conferido, PR **#377** aberto (não-draft), op `merge-377-voz-genero` na fila.
