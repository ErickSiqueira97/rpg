# Cartão 336 — Torre: iniciativa por andar + Torre infinita além do 20

Branch `sasa/cartao-336-torre-iniciativa-infinita`. Só a regra da Torre (servidor e estado); a tela não foi
redesenhada (uma linha no título de `static/torre.js`).

## Como era

- **Iniciativa:** no solo, `torre_motor.montar_guardiao` criava o guardião dormindo (`"ativo": False`). A 1ª ação do
  herói acordava a luta e a iniciativa só rolava depois dela (`acao_inimigos._iniciativa_depois_da_acao`, com
  `abriu=True`): em todo andar o herói golpeava primeiro ("Você abriu a luta e agiu primeiro"), mesmo quando o
  guardião tirava mais no d20.
- **Topo:** o catálogo `piloto-1` tem 20 andares. `abrir_andar` recusava o 21 e vencer o 20 encerrava a subida como
  conclusão (`agir` → `torre_saida.concluir`; no grupo, `torre_grupo.rodada`).

## Como ficou

- **Iniciativa por andar:** o guardião espera desperto (`"ativo": True`, como o grupo já fazia em
  `torre_grupo.abrir_andar`). A 1ª ação de cada andar rola a iniciativa ANTES dela
  (`acao_inimigos._iniciativa_antes_da_acao`); quem tirar mais age primeiro. O mundo de cada andar é novo, então a
  ordem de um andar não vaza para o seguinte. Abrir com conversa continua sem iniciativa (regra das missões).
  No grupo a ordem segue a dos assentos (maquinaria das mesas, `heroiChave`), sem mudança.
- **Torre infinita:** versão nova do catálogo, `infinita-1` (`torre_catalogo.INFINITA_1`): a mesma escada e os mesmos
  marcos do piloto, com uma `Escalada`. Ela é a `VERSAO_ATUAL`: toda subida nova começa nela. Quem começou no
  `piloto-1` continua nele e conclui no 20 (R14; a impressão publicada do piloto não mudou).
  - `Catalogo.ultimo` (None na infinita), `existe(n)`, `concluida(andar_maximo)` e `origem_do_andar(n)`.
  - `torre_motor`, `torre_saida.escada_vencida`, `torre_grupo` e `torre_servico` usam esses no lugar de `topo`.
  - A vista da subida manda `"topo": null` e `"infinita": true`; o título da luta fica "21º andar" em vez de
    "21º andar de 20" (`static/torre.js`, `?v=2` em `torre-entrada.js` e `torre-entrada.js?v=2` no `index.html`).

## Decisão do Erick (PROVISÓRIO)

O cartão não diz como os andares depois do 20 escalam. Escolhi a regra mais simples que mantém a escada só subindo:

- O andar `n` além do 20 repete o guardião do andar `(n − 1) % 20 + 1`, na volta `(n − 1) // 20` (21 = Arminho da
  volta 1, 40 = Guardião do Primeiro Sono da volta 1, 41 = Arminho da volta 2).
- A cada volta o guardião **soma a vida do guardião do 20** (58 PV) e ganha **+1 de CA e +1 de ataque**. O 21 tem
  6 + 58 = 64 PV, CA 14, ataque +4. Dano, reforço do invocador e escala do grupo não mudam.
- **Sem marco novo depois do 20** (sem Runas novas): só o recorde cresce. A subida acaba por queda, recuo ou abandono.

Mudar qualquer número disso é publicar uma versão nova (`infinita-2`), nunca editar a `infinita-1`.

## Testes

- `tests/test_torre_cartao336.py` (novo): iniciativa antes da 1ª ação nos 20 andares, guardião que começa, ordem nova a
  cada andar, a escada infinita (voltas, vida que só sobe, piloto intacto), vencer o 20 abre o 21, recuo depois do 20
  sem Runas novas, e o piloto ainda concluindo no 20.
- `tests/test_torre_grupo_saida.py`: a mesa na infinita vence o 20 e segue para o 21.
- Testes que conferem a conclusão no 20 passaram a fixar `versao="piloto-1"`; os que conferiam a versão atual agora
  esperam `infinita-1`.

## Conflitos possíveis

- **Cartão 299** (cada andar uma dungeon no Componente Master): mexe no mesmo `torre_motor`/`torre_catalogo`. Esta
  mudança é pequena e de regra (guardião desperto, `existe`/`concluida`/`origem_do_andar`); o 299 deve partir dela.
- **Cartão 375, passo 3** (Torre no núcleo TelaPartida, diff local sem PR): mexe em `static/torre.js` e
  `torre-entrada.js`. A única linha daqui na tela é o título do andar.
- **PR #793:** também muda `torre-entrada.js` (`torre.js?v=2`) e `index.html` (`torre-entrada.js?v=2`). Quem entrar
  depois resolve com o número seguinte (`v=3`).
