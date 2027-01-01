# Fase Mesa única: o jogador só participa de uma mesa ativa por vez

Branch: `caju/mesa-unica`. Base: `d0783e4` (#276), igual a `origin/main` no início da sessão (conferido com
`git fetch`). Quem continuar lê este arquivo e segue do "Checkpoint".

## O bug

Achado pelo Erick em produção em 20/12: a conta **erick_monge** está em 3 a 5 mesas ao mesmo tempo. Regra do dono:
**uma mesa ativa por vez; para entrar em outra, sai da atual primeiro**. O motor não travava isso.

## Investigação: como as mesas se acumulavam

Feita no código e no histórico do git. O banco de produção não foi consultado: a explicação diz o que o motor
permitia, e não a lista exata das mesas daquela conta.

1. **Nenhum caminho perguntava "você já está em outra mesa?".**
   - `criar` só contava salas **em `lobby`** de que a conta é **anfitriã** (`MAX_MESAS_ABERTAS = 3`).
   - `aceitar` e `entrar_codigo` não conferiam nada sobre as outras mesas da conta.
2. **O limite de 3 não via a mesa que já começou.** Ao iniciar, a mesa vira `ativo`, sai da conta, e o anfitrião
   pode abrir outra. Repetindo abrir → começar, não havia teto.
3. **A mesa `ativo` parada nunca mais termina sozinha.** É o que transforma a falta de trava em acúmulo:
   - sala em `lobby` parada por 30 min é cancelada pela faxina (`_fechar_paradas`), então lobby velho **não** é o
     resíduo duradouro;
   - campanha `ativo` parada por 30 min era **encerrada** até 18/12. Desde o commit `165e98a` (Fase 1d) ela
     **pausa** e fica salva sem prazo, com todos ainda sentados como `aceito`. Só termina se for concluída ou se
     todos saírem.
   - Fechar a aba ou tocar em "Voltar" não é sair: o membro continua `aceito`.

**Caminho do acúmulo:** criar ou entrar → começar → largar sem "Sair da mesa" → a mesa pausa e fica `ativo` para
sempre → nada impede a próxima. Playtests seguidos depois de 18/12 dão exatamente esse resultado. A esse fundo fixo
ainda se somavam até 3 salas próprias em `lobby` e qualquer número de convites aceitos.

A pausa está certa (guardar a campanha é o pedido da Fase 1d) e a faxina fica como está. O que faltava era a trava.

## Todos os caminhos que sentam um jogador

Busca por toda escrita em `grupo_membros` com `state = 'aceito'`:

| Caminho | Função | Vira `aceito`? |
|---|---|---|
| Criar mesa (campanha, missão, contrato, ato de saga) | `criar` | sim, o anfitrião |
| Aceitar convite (aviso na tela, Em andamento, saguão) | `aceitar` | sim |
| Código ou link `/?sala=` | `entrar_codigo` → `_sentar` → `aceitar` | sim, por `aceitar` |
| Convidar ou reconvidar | `_sentar` | não, `convidado` |
| Começar, retomar, passar anfitrião, trocar herói | — | não, o membro já era `aceito` |

## Definição de mesa ativa

Membro `aceito` em grupo `lobby` ou `ativo`. Pausada conta (segue `ativo`). Não contam: mesa
`encerrado`/`cancelado`, membro `saiu`/`recusado` e convite pendente (`convidado`).

Cartão 431 (01/01): a missão solo pausada (`dados.solo` e pausa) não conta para mesa em grupo; conta para outra solo,
e retomá-la passa pela mesma trava. O "Voltar" prefere a mesa que não está pausada.

## Plano

1. Ajudante único `_exigir_mesa_unica`, em `app/grupo_convites.py`, chamado dentro da mesma trava e transação que
   grava o `aceito` em `criar` e `aceitar`.
2. `entrar_codigo` chama o mesmo ajudante antes de `_sentar`, para não deixar convite pendente nem recado no chat de
   uma sala em que a pessoa não entrou.
3. `aceitar` passa a rodar a faxina antes, como `criar` já fazia: sala vencida não bloqueia.
4. Erro `GrupoErro(409, "mesas_abertas", ...)`: o mesmo código do limite antigo, que a tela já trata com um atalho.
   A mensagem nomeia a mesa atual, diz a situação dela e manda sair para entrar em outra.
5. O limite antigo (3 salas) é substituído pela regra nova: `MAX_MESAS_ABERTAS` passa a 1.
6. Sem migração de esquema.

## Checkpoint

- [x] Investigação e plano (`cf651f3`).
- [x] Testes novos, `tests/test_mesa_unica.py` (`5460f46`).
- [x] Trava no motor (`5460f46`).
- [x] Atalho para a mesa atual na tela (`5460f46`).
- [x] Testes antigos que usavam várias mesas com a mesma conta (`eb77000`).
- [x] Verificações (20/12, sobre `eb77000`).
- Próximo passo: revisão do Caju, push e abertura do PR. Esta sessão não fez push nem abriu PR.

## Resumo final

**Investigação em uma linha:** nenhum caminho conferia se a conta já estava em outra mesa, e desde `165e98a` a mesa
`ativo` largada pausa sem prazo em vez de terminar, então cada playtest abandonado somava mais uma.

**O que mudou**

- Criar, aceitar convite e entrar por código recusam a segunda mesa ativa com 409 `mesas_abertas`. A mensagem nomeia a
  mesa atual, diz se ela está esperando jogadores, em jogo ou pausada, e manda sair dela para entrar em outra.
- Convite pendente, mesa encerrada ou cancelada e membro que saiu não bloqueiam. Voltar à própria mesa, mesmo pausada,
  funciona.
- O aceite roda a faxina antes: sala vencida não segura ninguém.
- Na tela, o erro ao abrir mesa traz o atalho para a mesa atual.
- Sem migração. Quem já acumulou mesas (caso do erick_monge) continua jogando nelas, mas só cria ou entra em outra
  depois de sair de todas. Nada foi limpo à mão.

**Arquivos**

| Arquivo | Mudança |
|---|---|
| `app/grupo_convites.py` | `_exigir_mesa_unica`, chamado em `criar` e `aceitar` |
| `app/grupo_mesa.py` | a mesma trava em `entrar_codigo`, antes de sentar |
| `app/grupo_comum.py` | `MAX_MESAS_ABERTAS` de 3 para 1 |
| `static/aventuras.js` | atalho "Ir para a mesa atual" |
| `tests/test_mesa_unica.py` | 14 testes novos |
| `tests/test_grupo_c5.py`, `tests/test_saguao.py` | a conta sai da mesa anterior antes de abrir outra; o limite testado passa de 3 salas para 1 |

**Verificações**

| Verificação | Resultado |
|---|---|
| Suíte focada de grupo, mesa, convites e saguão (19 arquivos) | 173 passaram |
| `tests/test_mesa_unica.py` contra o código da base `d0783e4` | 8 falham (exigem a trava ou o atalho) e 6 passam (o que deve seguir livre) |
| Suíte Python completa | 3434 passaram, 22 pulados, 0 falhas (40 min) |
| `ruff check app` | limpo |
| `python scripts/catraca.py` | exit 0; `docs/catraca.json` intocado |
| `tests/test_peso_do_front.py` e `tests/test_paleta_fixa.py` | 6 passaram; primeira tela em 236,8 KB, igual à base (teto 240); nenhum hex novo |
| Testes JS (`node --test tests/js/*.test.mjs`) | 258 passaram (Node 24; o CI usa o 22) |
| `scripts/ux/checar-aventuras.mjs`, em 360×640, 412×892 e 1366×768 | tudo certo |

**Não rodado aqui:** os 22 testes pulados pedem um PostgreSQL descartável, que esta máquina não tem; ficam para o CI,
assim como os outros roteiros de tela e a imagem docker. O roteiro de Aventuras não passa pelo erro de segunda mesa: o
atalho novo é coberto só pela leitura do código em `test_tela_leva_para_a_mesa_atual`.

**Já era assim na base `d0783e4` (não corrigido aqui)**

- `scripts/rolagem/semear.py` (ferramenta manual, fora do CI) falha na base e aqui no mesmo ponto: a criação da primeira
  sala volta 409 e a linha 45 dá `KeyError: 'id'`. Quando alguém o consertar, há um segundo ajuste a fazer: ele abre
  duas mesas com a mesma conta, o que a regra nova recusa.
- A catraca avisa "1 item melhorou" (`_narrar`, de 35 para 34). O aviso sai igual na base.
