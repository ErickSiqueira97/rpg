# Fase 147 (parte 1) — o convite da própria sala no bloco da sala

Cartão 147, decisão 1 do Erick (24/12): quem abre a sala também recebe o convite da própria sala, no
bloco da sala (não no aviso flutuante), e entra pelo mesmo fluxo dos convidados (`aceitar()`).
Branch `caju/147-convite-sala`, base `2e2c05d6`. Brief: `brief-147-convite-sala-conta3.md` (conta 3).

Fora desta parte: o link copiável pelo convidado (parte 2, `app/link_sala.py` intocado) e a
coexistência do próprio convite com o convite de outra mesa (teste deliberado do Quati).

## Checkpoint (fonte da verdade)

- [x] 1. Leitura do brief, do Padrão Anti-IA e das âncoras; linha de base dos testes de mesa (283 verdes na base).
- [x] 2. Servidor: `criar()` grava o anfitrião como `"convidado"` com o herói guardado; `aceitar()` é o único
      caminho para entrar; `iniciar()` exige o anfitrião aceito; "Agora não" do anfitrião segue 409 (sem pausa);
      recusar = fechar a sala; o próprio convite não vence nem entra no aviso flutuante e no contador; a sala
      própria pendente segue contando como a mesa dele (uma cláusula no `_exigir_mesa_unica`, divergência nomeada).
- [x] 3. Tela: o bloco da sala mostra o próprio convite (herói pré-escolhido, "Entrar com este herói",
      "Recusar" = "Fechar a sala"); "Começar" espera o anfitrião entrar; Aventuras trata a sala própria como dele.
- [x] 4. Testes (19 arquivos) e scripts (10) que abriam a sala e já começavam: o anfitrião aceita o próprio convite.
- [x] 5. Testes novos do desenho (`tests/test_convite_propria_sala.py`, 9).
- [x] 6. ruff e catraca limpos; vizinhança de mesa com 449 verdes; JS com 356/356; peso de 238,80 KB (+80 B).
- [x] 7. Prova nas 3 telas (fluxo próprio + `checar-saguao-link` + `checar-aventuras`, todos "Tudo certo").
- [x] 8. Relatório `147-convite-sala-resultado.md`. Pendente fora daqui: cruzar com os critérios do Duet (doc não lido).
