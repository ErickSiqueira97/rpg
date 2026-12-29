# Cartão 152 · Textos
Verificar o diálogo de abertura, nomes, objetivos, ações, rolagens, crônica e fim da mesa nas três larguras.

Chromium em 360×640, 412×892 e 1366×768, com o nome Alexandrina Constantinopla do Farol Apagado. Em 360 px, faltavam 44 px na rolagem e 43 px na linha da rodada. O assento estreito também cortava o nome. Agora as linhas crescem conforme o texto. Com fonte a 200%, o diálogo em 360 px abria 305 px abaixo do início. Agora abre no topo e mantém o foco em Voltar.

O campo cortava o último caractere ao colar 1.501. Agora mantém o texto editável e informa o limite. O servidor já recusa o excesso sem alterar a ação salva. Não houve corrupção até 1.500 caracteres. Nome da missão, objetivo, recompensa, crônica e banner final apareceram completos antes e depois.

Passaram 51 testes de grupo, mesa e paleta e o teste novo de limite. O trio confere o Farol jogado após o merge.

Uma segunda prova reproduziu o nome sem espaço nas duas pontas antes de uma fala, como em “aMaíraresponde”. Agora a fala se separa e o nome maior entre dois conhecidos, como Maria e Mariana, fica inteiro. Mais 118 testes passaram.

Após atualizar a base, sincronizei as versões de ux.css e mesa.css nas páginas auxiliares. Os nove testes de arte passaram. O teste do Correntado falhou uma vez localmente por falta de golpe dele e passou em três repetições sem alteração nas regras de combate.

28/12 · CI vermelho após o rebase (portão, pytest 3.12 grupo 1 e 3.13). Na main 28b26a43 limpa, `test_cartao293_texto_missao.py` passa; nesta branch falhava em `test_nome_do_elenco_que_ainda_nao_entrou_em_cena_se_descola`: "verDalvaGamboge" ficava "verDalva Gamboge". Causa: a trava Maria/Mariana também barrava "Dalva" diante de "Dalva Gamboge", que é o mesmo nome com sobrenome. Agora a trava só vale para final colado (letra logo após o nome curto). Os testes de texto e de nomes passaram, assim como ruff e catraca.
