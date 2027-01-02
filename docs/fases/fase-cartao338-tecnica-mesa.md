# Cartão 338 (instância da mesa) — técnica em grupo resolve sem o motor (checkpoint vivo)

Branch `caju/cartao338-tecnica-mesa` (Conta 3), base `a968dd19`. Sem PR aberto por mim: a mesa publica.
Relatório do QA (31/12, 21:50 e 22:05, Grande Contenção e Contenção Noite I, em grupo): as técnicas da Alexandrina
foram narradas sem alvo, sem rolagem e sem custo (PE 17/17, sem curar e sem cobrar).

Régua: nenhuma ação com custo ou rolagem (verbo, técnica, item) resolve sem o motor registrar alvo, rolagem e
débito — solo e mesa, no mesmo caminho.

## Mapa (sonda em `../338g-tmp/sonda.py`, fora do repositório)

O turno em grupo (`app/grupo_narracao.py::_narrar`) passa cada ação pelo mesmo `resolve_action` do solo, com a
intenção do árbitro. Sonda com a mesma Devota (Mãos que Curam e Lança de Luz acesas, PE 17/17), 5 frases × 4
intenções do árbitro (nenhum, técnica, técnica com alvo, perícia), solo × mesa:

| Frase | Solo | Mesa |
|---|---|---|
| "Uso Lança de Luz contra o Eco do Sino." / "Uso Lança de Luz." | rola, -2 PE | rola, -2 PE (igual) |
| "Uso Mãos que Curam em mim." / "… no Bruno." | rola, -2 PE, cura | rola, -2 PE, cura (igual) |
| **"Uso Mãos que Curam."** (o texto que a barra 348/360 escreve para toda cura: `textoDaTecnica` nunca põe alvo em cura) | rola, -2 PE, cura quem lança | **sem rolagem, PE 17, vida igual, `repetida: True`: o motor pergunta "Em quem você usa Mãos que Curam? … Nada foi gasto" (cartão 150)** |

O motor da mesa está certo (régua do Erick no cartão 150: sem alvo pergunta antes e não cobra PE, item **nem turno**).
O furo é o turno em grupo ignorar o contrato `repetida` que o solo honra (`app/narrator.py`: resposta do motor, sem IA
e sem gastar turno):

1. a pergunta não chega ao jogador (a mesa só mostra as linhas "↺" do motor, `_avisos_do_motor`);
2. a ação vai ao narrador como se tivesse acontecido, e a IA narra a cura;
3. o turno do dia e a vez da rodada são gastos.

O #785 (caminho do custo da técnica genérica e da Via) não cobre isto: aqui nada é cobrado porque o motor não resolveu,
e a narração inventa o efeito.

## Passos

- [x] Mapa e prova (sonda)
- [x] Testes de regressão (`tests/test_cartao338_tecnica_mesa.py`, 23 casos): motor solo × mesa com a mesma frase ×
  4 leituras do árbitro (cura com alvo, cura da barra, Lança de Luz com e sem alvo) e 3 pela API da mesa (cura da barra
  ao lado de um ataque; as duas da rodada respondidas pelo motor; cura "em mim" que rola, cobra e cura). Na base, os 2
  da API que pedem a correção falham como no relatório (PE 17, sem rolagem, pergunta escondida); os outros 21 já passam
- [x] Correção:
  - `app/turno_etapas.py::resposta_do_motor` — o predicado único do contrato (`repetida`: o motor respondeu sem resolver);
    o solo (`app/narrator.py`) passa a usá-lo no lugar do `resolved.get("repetida")` solto;
  - `app/grupo_narracao.py::_narrar` — a ação respondida pelo motor não vai ao narrador nem ao mundo; a resposta vai à
    mesa como linha do sistema ("Alexandrina: Em quem você usa Mãos que Curam? …"); o turno do dia volta
    (`_devolver_turnos`); se todos os prontos forem respostas do motor, a rodada não passa nem chama a IA e as ações
    voltam para editar (`_responder_sem_rodada`, reaproveitando `_devolver_para_editar`, extraído do
    `_devolver_quem_disparou` do cartão 353). A rota do narrador saiu para `_rota_da_rodada` para a complexidade do
    `_narrar` não subir (catraca: 33)
  - Importador/verificador: a classe é só do motor da mesa (nenhum dado de missão gera ou evita isto); quem guarda a
    classe é o teste acima, que cobre solo × mesa com o mesmo caso
- [x] Gates: `tests/test_cartao338_tecnica_mesa.py` 23/23; vizinhança (91 arquivos: mesa em grupo, turno, técnicas,
  respostas do motor, cartão 150; `-n 4`) 1272 passed, 56 skipped, 0 falhas (8 min 41 s); `ruff check` nos arquivos
  tocados ok; `python scripts/catraca.py` exit 0 (complexidade do `_narrar` sem subir). Suíte completa: veredito do CI
- [x] Push (`93a0806e`, depois este checkpoint) + relatório `../conta3-338-grupo-resultado.md`

## Correção do CI (01/01/2027, vigia 16:56 e retomada 17:11)

O CI do head `891b2064` ficou vermelho no `python 3.12 · grupo 2`, no `python 3.13` e no portão. O log pede login,
então o teste exato não aparece (anotação só diz "exit code 1").

- [x] Rebase na main `bae6b669` (20 PRs à frente da base antiga; sem conflito)
- [x] Vizinhança da mesa (81 arquivos: grupo, mesa, rodada, turno, técnica, motor, narração; `-n 2`) na main nova:
  884 passed, 43 skipped, 0 falhas (19 min)
- [ ] `--splits 2 --group 2` da 3.12 como o job, log em `../338-tmp/grupo-g2.log`
- Retomada 2 (01/01 18:26): nada pushado (remoto ainda `891b2064`); a VM reinicia e matou as suítes. O log parcial do
  grupo 2 (`../338g-tmp/grupo-g2.log`) tinha 1 `F` a 97%, sem nome. Gates rápidos: `ruff check .` ok, catraca exit 0,
  focados em 3.13 23/23
- [x] `--splits 2 --group 2` (3.12) com `-rf`: **causa achada** — `1 failed, 4208 passed, 129 skipped` (19 min),
  `tests/test_modulos_divididos.py::test_arquivos_ficaram_menores`: `app/grupo_narracao.py` foi de 780 para 817 linhas
  (teto < 800). O 3.13 roda a suíte inteira, então o mesmo teste derruba os dois jobs
- [x] Correção sem subir o teto: as 3 peças novas (`linhas_da_resposta`, `devolver_turnos`, `responder_sem_rodada`)
  saíram para `app/grupo_resposta_motor.py`; `grupo_narracao.py` 798 linhas. ruff ok, catraca exit 0,
  `test_modulos_divididos` + `test_cartao338_tecnica_mesa` 27/27 em 3.12 e 3.13
- [x] Push `11646011` (force-with-lease sobre `891b2064`; rebase na main `bae6b669`). Veredito: CI do PR #846
- [x] CI do `a554bb20`: `python 3.12 · grupo 2` e `python 3.13` **verdes** (correção confirmada). Vermelho novo só em
  `testes de tela (paineis)`, passo "Loja na tela cheia" (cartão 272). A branch não toca `static/` nem a Loja.
  Local (porta própria, `RPG_LLM_FAKE=1`): as mesmas 2 FALHAs do 360 R21 ("tocar nas moedas durante o carregamento
  abre a Loja como tela da cidade" e "abas de Runas à vista") saem 3/3 no head do PR **e 2/2 na main `bae6b669`**:
  é a corrida R21 da main (nota do cartão 200), fora desta frente. No CI é intermitente (passou no #785). Pedido à
  mesa: `rerun --failed` do job paineis e cartão próprio para a R21
- [x] Retomada 3 (23:00Z): remoto = local `1336c83b`, main `bae6b669`. CI do `1336c83b`: 3.13, 3.12 g1 verdes;
  `paineis` (Loja na tela cheia, R21 da main) e **`python 3.12 · grupo 2` vermelho** — o diff para o `a554bb20`
  (g2 verde) é só este doc e nenhum teste lê `docs/fases`. g2 local no mesmo head (`--splits 2 --group 2`, 3.12): **4209 passed, 0 failed** (18 min 37 s) → flake do runner.
  ruff 0.16.9 ok, catraca exit 0. Push para rerodar o CI
