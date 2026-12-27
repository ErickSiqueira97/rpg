# Cartão 279: Farol concluído não revela o chefe nem as opções da caixa

Achado do trio QA (Sol, 26/12; registrado em `noite-25-12-relatorio.md`): com o Farol de Véspera **já concluído**,
a tela revela o chefe e as opções da caixa (o destino final). O #572 (cartão 159) cobriu Ideias, objetivos e banner
**antes** da revelação; o estado concluído ficou de fora. Parente do 131 (#516), sem duplicar.

Branch `conta3/cartao279-farol-concluido`, base `origin/main` b1a51055.

## Plano

1. Reproduzir pela API (roteiro do Bambu até o fim) e registrar o que vaza e por qual caminho.
2. Corrigir na causa: o Farol concluído mostra o estado de concluído, sem chefe nem opções.
3. Conferir que quem ainda não concluiu não perde nada do fluxo normal.
4. Testes nos dois estados; vizinhança; `ruff check` e `scripts/catraca.py`.
5. Provas nas 3 réguas (360×640, 412×892, 1366×768) nos dois estados.

## Reprodução (27/12)

O roteiro do Bambu foi jogado pela API até concluir. Depois, as telas foram capturadas com o Playwright num servidor
próprio, em dois estados: uma conta que concluiu o Farol e uma que ainda não jogou. A mesa encerrada também foi capturada.

| Onde | O que aparece | Caminho |
|---|---|---|
| Detalhe do Farol em Aventuras (Histórico e Todas) | "Passar pelo Guardião" (o chefe) e "Decidir o destino da caixa", riscados como cumpridos. Antes de concluir, os mesmos dois aparecem. | `/api/missoes` → `previa.objetivos_publicos`. O corte do 131 só vale para missões com texto em `OBJETIVOS`. O Farol, o Livro do Sal, o Labirinto, a Longa Geada e a Prova ficam fora e listam todos os passos. |
| Diário da missão, "Objetivos da história" | Desde o 1º turno: "Passar pelo Guardião (Galeria da lanterna)" e "Decidir o destino da caixa (Topo do farol). A caixa de Maíra está nas suas mãos: entregue a quem a espera, esconda, abra ou use…" (as opções da caixa). | `pontos.objetivos_da_historia` só guarda o marco "guardado" da régua do Krampus. Ele ignora o marco que o mapa ainda cobre com a névoa. |

O mapa dos dois lugares põe esses passos sob a névoa, e `tests/test_nevoa.py` proíbe esses textos nele. **Causa:** as
listas de objetivos não seguem a névoa do mapa.

Sem vazamento: o Rever solo da missão concluída e o Rever da mesa encerrada (a tela só mostra o que o jogador viveu).
Jogar o Farol de novo depois de concluir também não muda nada: a 2ª corrida mostra o mesmo que a 1ª.

Achados fora do escopo, registrados para a mesa:

- O cartão "O que vem depois" diz "No fundo da caixa, um recibo…" mesmo quando o herói entregou a caixa lacrada. A
  frase é fixa em `data/ganchos.json`.
- No Rever solo concluído, o chip "Falar com Elói Varela" continua ativo no painel.
- O mapa do detalhe concluído diz "0 de 3 objetivos" com os 3 passos riscados.

## Checkpoint

- [x] Branch e documento da fase (este arquivo).
- [x] Reprodução (acima; ferramentas em `~/workspace/orquestracao-claude/cartao279-tmp/`).
- [ ] Correção.
- [ ] Testes.
- [ ] Vizinhança, ruff, catraca.
- [ ] Provas de tela.
