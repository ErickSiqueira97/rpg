# Torre Infinita — PR 07: subida em grupo (entrada e escala)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr07-grupo`, empilhada no head do PR 06
(`9a73db4`: a pilha 01–06, a Torre solo completa). Passo 7 do checklist do Astra (Missão 9), complexidade alta. Sem
interface e sem rota pública (PR 11). Sem push e sem PR: a publicação é da mesa.

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`, 21/12/2026, 22:39), "Modo grupo": abrir mesa na Torre reaproveitando
  a maquinaria de mesas (saguão, assentos, anfitrião) e a escala que já existe (`app/mesa_escala.py`); (a) vida sem
  reset **por herói**; (b) o chefe **não reescala pra baixo**; (e) 2 a 8 heróis, "o chefe acompanha o número de
  jogadores", escala a **dificuldade**, não o ataque.
- Lote piloto, "No grupo": o chefe escala pela mesa (vida do chefe e capangas, `app/mesa_escala.py`).
- Checklist do Astra, item 7: "convites/assentos 2–8, escala aplicada uma única vez e registrada, modalidade Grupo
  preservada". Riscos **R08** (reescala após queda), R02 (marco Solo×Grupo), R03 (poção), R13 (farm das missões),
  R14 (catálogo muda), R16 (escoltas indevidas).
- Peças prontas: `torre_subidas` modalidade grupo + `mesa_id` + `escala_json` gravada uma vez (`AND escala_json IS
  NULL`) e a trava "um herói, uma subida ativa" no banco (PR 02); o guardião congelado e o mundo da luta sem roteiro
  (PR 03); a continuidade de PV/PE/consumíveis e o que atravessa (PR 04); o alcance de marcos por herói (PR 05).

## Plano

1. **Módulo novo `app/torre_grupo.py`** (o nome que o checklist dá). A Torre **consome** a maquinaria das mesas e
   não muda nada nela:
   - lê a mesa das tabelas da maquinaria (`grupos`/`grupo_membros`): mesa em `lobby`, membros `aceito` com herói,
     na ordem dos assentos, o anfitrião sentado;
   - reusa as peças puras da mesa: `_visao`/`_devolver` (o mundo comum + os números de cada herói),
     `entregar_auxilios`, `mesa_escala` (a tabela) e `mover_escolta`, e o `_invocar` da narração (o reforço do
     invocador), sem LLM.
2. **Entrada** (`abrir_subida_grupo`): todos entram com a ficha real e o retrato de consumíveis de cada um (a regra do
   PR 04, por participante; a construção do participante sai do solo para uma função só, `participante_da_ficha`).
   A escala é a linha da tabela da casa para o número de heróis da entrada (`escala_da_mesa`) e é gravada **na
   mesma transação** da abertura (`torre_abrir_subida(..., escala=)`): não há janela de subida de grupo sem escala.
3. **Escala congelada** (R08): `abrir_andar` aplica ao guardião os números do `escala_json` (vida × fator, CA +, dano
   +, capangas a mais), nunca os de quem está de pé agora. O `n` do mundo da mesa é o da entrada, como o
   `mundo["grupo"]["n"]` fixo do ato nas mesas.
4. **Combate em grupo** (`rodada`): uma rodada da mesa resolve a ação de cada herói de pé, **na ordem dos assentos**
   (a "iniciativa" das mesas: o motor não rola iniciativa com `heroiChave`), cada um com a própria ficha, o próprio
   PV/PE e os próprios consumíveis, contra o guardião comum. Depois de todos: escolta e reforço, como o
   `_motor_da_mesa`. Sem roteiro, sem conclusão de missão (R13), fuga e descanso por texto recusados (como no solo).
5. **Turnos** (decisão aberta nº 5): ver "Leituras".
6. **Vitória do andar**: a mesa inteira avança; PV/PE/consumíveis/ficha/estado que atravessa de cada um seguem como
   terminaram (a continuidade do PR 04, por participante), gravados na mesma transação da subida.
7. **Ganchos, sem antecipar regra**: herói a 0 PV fica com a **queda pendente individual** (não age mais; a mesa
   segue); todos a 0 PV = derrota do andar. Aplicar a queda é do PR 08. Descanso (votação) é do PR 09 e ranking de
   grupo do PR 10.
8. **Testes** (`tests/test_torre_grupo.py`, SQLite e PG): entrada 2–8 grava participantes e escala uma vez; a escala é
   a da tabela e não muda quando alguém sai de `ativo` (saída simulada pelo estado); vitória preserva os recursos de
   cada um; R13 em grupo; a trava cruzada solo × grupo.

## Leituras (com a fonte)

_(preenchido conforme o código fica pronto)_

## Andamento

- [x] Doc da fase (este arquivo).
- [ ] Store: `escala` na abertura e `recursos` de vários participantes na mesma transação.
- [ ] `app/torre_grupo.py`: entrada, escala, abertura do andar, rodada, vitória e ganchos.
- [ ] Testes (SQLite + PG) e vizinhança.
- [ ] RESUMO e checkpoint final.
