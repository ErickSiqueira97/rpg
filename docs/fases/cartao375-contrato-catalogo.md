# Cartão 375 · Contrato dos dados de missão

**418 roteiros** · Prova 1 · Missão 42 · Rotina 231 · Saga 96 · Grupo 48

**Roteiros com violações · 0**  |  **Para revisão · 0**  |  **Exceções nomeadas · 8**. Um roteiro pode aparecer em mais de uma família.

O verificador aplica `app.validar_historias.validar_roteiro` também às rotinas, à Prova e aos atos de grupo. Confere IDs, ranks, marcos, extras, referências de atores e pontos, além do progresso de `initial_world`. A faixa de vida é a editorial antes da escala de grupo. Um desvio não prova bloqueio em jogo.

As seções de revisão mostram o retorno de `app.desfecho` para decisões sem 3 a 4 opções ou marcos narrativos sem perícia de reserva. Outros caminhos podem resolver a ação. A Prova tem motor próprio. Marcos de escolha, viagem ou NPC bloqueados no início não exigem perícia inferida.

A exceção nomeada separa o dado ausente do dado que o motor não lê. Os atos de grupo declaram opções e perícia em `marcos_extras`, mas `app.desfecho._roteiro` usa `app.missions.mission_by_id`, que não resolve atos de grupo. O dado está no padrão e passa a valer quando o motor ler o roteiro do grupo.

Para atualizar, execute `python -m scripts.checar_catalogo_375 --gravar`. Use `--check` para comparar com o arquivo versionado e `--estrito` para falhar por violações.

## Exceção · Ato de grupo: o motor não lê marcos_extras · Roteiros 8 · Ocorrências 10

| Origem | ID | Título | Evidência |
|---|---|---|---|
| Grupo | `grupo-bastiao-2` | O Cerco do Bastião Cinzento · Noite II: A brecha | muroFechado declara a perícia atletismo; o motor não a lê |
| Grupo | `grupo-bastiao-3` | O Cerco do Bastião Cinzento · Noite III: Até o amanhecer | amanhecerAlcancado declara a perícia atletismo; o motor não a lê |
| Grupo | `grupo-cacada-2` | A Caçada do Cervo de Vidro · Noite II: O mercador desbotado | redesCortadas declara a perícia atletismo; o motor não a lê |
| Grupo | `grupo-contencao-3` | A Grande Contenção · Noite III: O Sino do Relento | ponteSegura declara a perícia atletismo; o motor não a lê |
| Grupo | `grupo-krampus` | Os Sinos da Noite Longa | couracaRompida declara a perícia atletismo; o motor não a lê |
| Grupo | `grupo-krampus` | Os Sinos da Noite Longa | destinoDoKrampus declara 3 opções; o motor gera 1 |
| Grupo | `grupo-krampus` | Os Sinos da Noite Longa | levadaTestemunhada declara a perícia sobrevivencia; o motor não a lê |
| Grupo | `grupo-leilao-2` | O Leilão da Casa Ponteiro · Noite II: A décima terceira badalada | portaoAberto declara a perícia percepcao; o motor não a lê |
| Grupo | `grupo-lentes-1` | As Seis Lentes do Rasgo · Noite I: A cidade que paga com lembranças | lembrancaPaga declara 4 opções; o motor gera 1 |
| Grupo | `grupo-serpe-2` | A Serpe Debaixo da Prata · Noite II: O passo das três fogueiras | gargantaSegura declara a perícia atletismo; o motor não a lê |
