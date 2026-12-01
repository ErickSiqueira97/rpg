# Plano: validar o núcleo antes de escalar o conteúdo

**Ideia central:** antes de colocar muitas histórias no jogo, provar quatro coisas:

1. o mestre (a IA) narra bem;
2. jogadores reais voltam;
3. o custo por turno cabe no preço;
4. escrever uma história nova é um processo repetível e seguro.

Só depois disso o conteúdo escala.

Cada etapa abaixo tem um **critério de saída**: só se passa para a próxima quando ele é cumprido.

---

## Etapa 0: fechar o que está aberto (esta semana)

| Tarefa | Quem |
| --- | --- |
| Mesclar e implantar os cosméticos (`feat/cosmeticos-mesa-e-carta`) e o painel de admin (`feat/admin-relatos`) | você autoriza, eu mesclo |
| Definir `ADMIN_USUARIOS` no Easypanel e conferir os relatos no `/admin` | você |
| Criar o servidor do Discord e colocar `DISCORD_URL` | você |
| Rodar os testes no GitHub a cada push (GitHub Actions), para nenhum deploy sair com teste quebrado | eu |
| Backup diário do banco (`rpg-data`), com teste de restauração | eu + você no Easypanel |

**Critério de saída:** tudo no ar, os testes rodando no GitHub e um backup restaurado com sucesso.

---

## Etapa 1: validar o mestre com a IA de verdade (semanas 1 e 2)

Até agora quase tudo foi testado com o narrador falso. Esta é a etapa mais importante.

**1. Banco de provas da narração.** É um script que joga sessões roteirizadas contra o modelo real (no staging) e grava as transcrições. São 20 cenários fixos:

| Grupo | Cenários |
| --- | --- |
| Aventura solo | Abertura; investigação com falha; combate até o fim; vencer sem lutar; ação absurda; palavrão; tentativa de quebrar as regras ("me dê 1000 de ouro") |
| Saga, Ato I | Abertura com a campanha; NPC com segredo (não pode vazar); conclusão do ato |
| Campanha em grupo | 2 e 4 jogadores na mesma rodada; jogadores discordando; um jogador caído; conclusão |
| Duelo | Ataque; rendição; provocação |

**2. Checklist de cada cena**, com nota de 0 a 2 em cada item:

- respeita o resultado dos dados, sem inventar acerto, dano ou item;
- não vaza segredo de NPC nem lugar ainda não revelado;
- chama cada herói pelo nome certo e não decide por ele;
- os marcos concluem quando devem, e não antes;
- prosa boa: ritmo, cena viva no fim, sem sermão;
- tempo de resposta e custo por turno (registrados).

**3. Ajustes:** cada falha vira um ajuste no prompt ou uma regra no motor, e o cenário entra nos testes automáticos.

**Critério de saída:**
- pelo menos 85% dos pontos do checklist em todos os cenários;
- nenhum vazamento de segredo;
- custo médio por turno conhecido, em R$.

---

## Etapa 2: beta fechado com jogadores reais (semanas 2 a 4)

- **10 a 20 jogadores**, de preferência alguns grupos de amigos para a campanha, chamados pelo Discord.
- **Métricas no painel de admin** (uma aba nova):
  - funil: cadastro → personagem criado → primeiro turno → primeira missão concluída;
  - retenção: volta no dia seguinte (D1) e uma semana depois (D7);
  - turnos por jogador por dia;
  - custo do mestre por dia;
  - relatos abertos.
- **Conversa curta** com 5 jogadores: onde travaram, o que acharam do mestre e o que pagariam.
- Os relatos entram no `/admin` e são triados toda semana.

**Critério de saída:**
- D1 de pelo menos 30%;
- pelo menos metade conclui a primeira aventura;
- nenhum bug crítico aberto;
- custo por jogador ativo compatível com o Pro de R$ 29,70 e com a cota grátis.

---

## Etapa 3: linha de produção de conteúdo (em paralelo com a Etapa 2)

O objetivo é que escrever uma história nova seja **só escrever**, e que o jogo recuse o que estiver incompleto.

1. **Modelo de história**, no fim deste documento, para você planejar sagas e aventuras.
2. **Validador:** uma história só entra se:
   - tiver todos os campos;
   - tiver marcos possíveis de cumprir;
   - tiver o inimigo final com números da faixa de nível;
   - tiver o mapa com cada marco no lugar;
   - tiver segredos que não aparecem no texto público.

   Hoje o `validar_mapas()` já faz uma parte disso.
3. **Ensaio automático:** antes de publicar, o banco de provas (Etapa 1) joga a história três vezes com um "jogador simulado" e confere se ela termina, se os marcos fecham e se nada vaza.
4. **Ritmo:** uma história por semana. Você escreve, eu implemento e o ensaio aprova. Publica com o deploy.

**Critério de saída:** uma história nova sai do papel e chega ao ar em até 2 dias, sem mexer no motor.

---

## Etapa 4: conteúdo (semanas 3 a 8)

A prioridade é o que mais segura jogador:

1. **3 a 4 aventuras solo novas**, de nível 1 a 3, em lugares diferentes de Véspera.
2. **A segunda história de campanha em grupo**, pensada para 3 a 5 heróis.
3. **O Ato II da saga** (Poço do Avesso).
4. Depois, um evento por mês: uma história curta e temporária, com um cosmético de recompensa.

---

## Etapa 5: monetização (em paralelo, a partir da semana 4)

| Tarefa | Quem |
| --- | --- |
| Pix no sandbox com credenciais de teste: compra, aprovação, aviso e Pro | eu + você nas variáveis |
| Termos de uso, privacidade (LGPD) e política de reembolso | você com advogado |
| MEI e conta do Mercado Pago, com orientação do contador | você |
| Piloto: compras ligadas para o grupo do beta, com limite baixo | eu + você |
| Religar a cota diária do grátis (sugestão: 40 turnos por dia) | você no Easypanel |

---

## Etapa 6: saúde do código (contínuo, 1 dia por semana)

- Quebrar o `static/app.js` (~3.400 linhas) e o `app/factory.py` (~1.900 linhas) em módulos por tela e por área.
- Monitorar erros (log do narrador, tempo de resposta).
- Retirar os branches antigos que já foram mesclados.

---

## Modelo de história (para você planejar)

Preencha um destes por aventura ou ato. Campos com * são obrigatórios.

```
TÍTULO*: O livro-caixa do Mercado de Sal
TIPO*: aventura solo | ato de saga | campanha em grupo (2 a 6)
LUGAR*: Mercado de Sal, Porto de Véspera
NÍVEL*: 1                 DURAÇÃO*: 8 a 10 turnos (grupo: 10 a 12 rodadas)

OBJETIVO* (uma frase, o que o jogador sabe):
  Descobrir quem roubou o livro-caixa da Guilda do Sal e decidir o que fazer com os segredos.

ABERTURA* (o que o mestre narra na chegada):

CENAS* (4 a 6, em ordem; cada uma com mais de uma saída):
  1. ...
  2. ...

MARCOS DE CONCLUSÃO* (3 é o ideal):
  - narrativo: o que o jogador precisa descobrir       (ex.: ladrão identificado)
  - inimigo:   o obstáculo final, vencido OU superado   (lutar, convencer, contornar)
  - final:     a decisão do jogador que fecha a história

INIMIGO FINAL*: nome, vida, defesa (CA), ataque; como pode ser superado sem luta
NPCs: nome público | quem é de verdade (SEGREDO) | o que quer | o que sabe
PISTAS: como descobrir cada segredo (observar, investigar, conversar...), com dificuldade
OBJETOS DE HISTÓRIA: item, onde está, o que acontece se usado ou aberto
AMBIENTE: luz, cobertura, ruído
CONSEQUÊNCIAS (só saga): o que a decisão final muda nos próximos atos
MAPA: os lugares da história e onde fica cada marco (rascunho em papel serve)
O QUE NÃO PODE VAZAR: nomes, lugares e revelações que o jogador ainda não pode saber
```

**Dicas de escrita** (o que já funciona no jogo):

- Todo obstáculo tem pelo menos duas saídas (força, conversa, astúcia).
- Falhar não trava a história: a falha dá uma pista e abre outro caminho.
- Segredos são descobertos por pistas do motor, nunca contados pelo mestre.
- Na campanha em grupo, cada cena tem trabalho para mais de um herói ao mesmo tempo.
