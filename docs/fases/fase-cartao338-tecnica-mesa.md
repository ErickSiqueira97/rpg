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
- [ ] Testes de regressão (solo × mesa, frases da barra)
- [ ] Correção: o turno em grupo honra a resposta do motor (`repetida`) como o solo
- [ ] Gates: testes focados + vizinhança, ruff, catraca
- [ ] Push + relatório `conta3-338-grupo-resultado.md`
