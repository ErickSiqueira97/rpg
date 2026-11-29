# NPCs vivos: comportamento, percepção, investigação e furtividade

Código: `app/engine/npcs.py`. Tudo é determinístico e funciona sem IA. O narrador recebe o resultado pronto e só conta a cena.

## Quem sabe o quê

| Camada | Onde fica | Quem vê |
| --- | --- | --- |
| A verdade da missão (identidade, segredo, pistas, estado do NPC) | `mundo.segredos.atores` | Só o servidor e o narrador (marcada como SEGREDO). `mundo_publico` remove essa chave de tudo que vai ao navegador. |
| O que o NPC percebe do protagonista | `percebe`, `suspeita`, `estado` do ator | Só o servidor. |
| O que o jogador descobriu | `mundo.pistas` e o nome público do NPC | Jogador. |
| Situação do protagonista | `mundo.furtivo` (escondido, posição favorável) | Jogador. |
| Ambiente | `mundo.ambiente` (luz, cobertura, ruído) | Jogador e narrador. |

Até o motor revelar, o inimigo ligado ao NPC usa o **nome público** (ex.: "Homem de capa encerada"). Se o narrador escrever a identidade secreta, o servidor pede uma reescrita. Se ele insistir, o servidor troca o termo pela aparência na prosa, no resumo e no `<estado>`.

## Estados de comportamento

`normal`, `desconfiado`, `alerta`, `evasivo`, `hostil`. Não é uma escada.

- A **suspeita** (0 a 10) sobe com estímulos: ruído, movimento, alguém bisbilhotando, perguntas sobre o segredo.
- **Ameaça concreta** pula etapas conforme a coragem e a hostilidade do perfil. Ameaças concretas: um ataque visto, ou uma acusação ou intimidação com evidência.
  - Civil, comerciante e contrabandista com rota de fuga ficam **evasivos**.
  - Guarda e assassino ficam **hostis**.
  - Quem está encurralado (já fugiu uma vez) também fica **hostil**.
- **Sem estímulo**, a suspeita esfria 1 ponto a cada 2 turnos. Então o NPC fica desconfiado por vários turnos.
- **Hostil** não esfria sozinho.

### Perfis (`PERFIS`)

Os perfis são `contrabandista`, `guarda`, `comerciante`, `civil` e `assassino`. Cada um tem:
- coragem, hostilidade e percepção;
- reações por estado e reações a ruído;
- o que faz ao ser atacado e quando encurralado;
- o tom da conversa por estado (mentir, desviar, nervosismo, fazer perguntas).

Uma missão declara seus NPCs em `MissionScript.atores` e pode sobrescrever qualquer campo do perfil.

### Reações e efeitos que ficam salvos

| Reação | Efeito |
| --- | --- |
| `esconder_mercadoria` | Pistas de carga ficam com CD +5. |
| `investigar_ruido` | No turno seguinte ele encontra o protagonista, a menos que ele se esconda de novo. |
| `fugir` | Sai de cena pela rota de fuga e deixa um rastro em `pistas`. Muda de local, e a missão segue por lá. Quando é encontrado de novo, está encurralado. |
| `chamar_aliado` | Põe o comparsa entre os inimigos, inativo até haver hostilidade. |
| `atacar` / `emboscada` | O próprio motor ativa o combate. A emboscada dá Vantagem no primeiro ataque dele. |
| `proteger_area` | Pistas de investigar e de arredores ficam com CD +2. |

O jogador só vê o que dá para perceber, por exemplo "👁 Ele cobre parte da carga com uma lona". Ele nunca vê o estado interno do NPC.

## Percepção e furtividade

**Percepção passiva do NPC** = 10 + percepção do perfil, com estes ajustes:

| Fator | Ajuste |
| --- | --- |
| Meia-luz, névoa ou escuro | −5 (desvantagem passiva, 5e) |
| Ruído alto no lugar | −2 |
| Distância longa | −2 |
| Distraído | −5 |
| Desconfiado | +2 |
| Alerta, hostil ou procurando | +5 |
| Insistência (a partir da 3ª tentativa furtiva) | +1 por tentativa, até +3 |

O teste de Furtividade é o d20 do motor. Ele usa o atributo, a proficiência e os efeitos de equipamento que já existiam (armadura pesada, botas élficas), e a CD é a percepção passiva. Em plena luz e sem cobertura, o teste é com Desvantagem.

O que o NPC percebe depende da margem do teste:

| Margem | Resultado |
| --- | --- |
| ≥ 0 | Nada. O protagonista fica escondido. |
| −1 a −3 | Ruído. Chega aonde queria, mas faz barulho. |
| −4 a −7 | Movimento. |
| −8 ou pior | Presença. Sabe que há alguém, mas não onde. |

**Ver o protagonista** ("localizado") só acontece quando:
- o NPC vai conferir um barulho e o encontra;
- o protagonista fala com ele;
- o protagonista ataca.

Um ruído nunca vira detecção automática.

## Investigação por pistas

Cada NPC tem pistas com método (`observar`, `investigar`, `arredores`, `conversar`, `seguir`), CD e peso. O método sai do texto do jogador e da perícia que o árbitro escolheu.

| Grau do teste | O que acontece |
| --- | --- |
| Sucesso | Libera a próxima pista daquele método. |
| Crítico | Libera mais uma pista. |
| Parcial | Libera a pista, mas chama a atenção do NPC. |
| Falha | Não libera nada. |
| Desastre | A CD daquela pista sobe +2. Se o NPC estiver vendo, a suspeita sobe. |

Quando o peso das pistas reveladas chega ao limite, o motor revela a identidade e cumpre o marco da missão (ex.: `ladraoIdentificado`). O narrador não consegue marcar esse marco sozinho. A identidade também aparece se o NPC cair, se render ou for superado.

Conversar nunca arranca confissão, nem num crítico. O NPC responde conforme o perfil e o estado.

## Graus do resultado

O sucesso e a falha continuam sendo os do motor: o 1 natural não falha um teste (regra 5.2). O grau só gradua a consequência:

| Grau | Quando |
| --- | --- |
| `critico` | Sucesso com 20 natural ou margem ≥ 10. |
| `sucesso` | Sucesso. |
| `parcial` | Falha por 1 a 3: parte do objetivo, com complicação. |
| `falha` | Falha comum. |
| `desastre` | Falha com 1 natural ou margem ≤ −10. |

**Desastre é proporcional.** Ele pode ser ruído, rastro, oportunidade perdida ou desconfiança. Nunca é dano sem rolagem, condição, morte nem fim da missão. A condição sugerida pela IA só vale em teste de perigo (salvaguarda, Atletismo, Acrobacia, Força, Agilidade ou Vigor), a mesma regra do dano de falha.

## Ataque surpresa

`surpresa(mundo, inimigo)`:

| Categoria | Situação | Efeito |
| --- | --- | --- |
| 1 | Escondido, o NPC não percebe nada e está normal | Vantagem (atacante não visto). |
| 2 | Escondido, o NPC desconfia mas não sabe onde | Vantagem, sem surpresa. |
| 3 | O NPC percebeu movimento ou presença | Nada mecânico. |
| 4 | O NPC sabe onde o protagonista está e está preparado | Nada mecânico. |

Não há dano extra. O Golpe Oculto da Sombra já dispara com Vantagem, pela regra dele.

Atacar revela a posição e é ameaça para o alvo e para quem viu. Enquanto o protagonista está escondido, os inimigos o atacam com Desvantagem.

Sem NPC da missão, esconder-se com sucesso também dá Vantagem no próximo ataque. Esse estado acaba quando o jogador faz qualquer ação que não seja furtiva.

## Compatibilidade

- Missões salvas antes desta versão, e sagas livres, não têm `segredos`. Nelas o módulo não faz nada, e tudo segue como antes.
- A missão "O livro-caixa do Mercado de Sal" passa a usar o NPC com segredo nas missões **novas**.
- O marco "inimigo" dessa missão agora se chama `suspeitoVencido` ("Suspeito superado"), para não entregar a identidade no painel.
