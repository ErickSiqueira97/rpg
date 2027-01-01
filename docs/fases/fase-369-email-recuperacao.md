# Cartão 369 — E-mail opcional para recuperar a conta

Branch `caju/cartao369-email-recuperacao` (conta3). O PR é aberto pela mesa (brief).

## Desenho

- **E-mail opcional** em `users.email_recuperacao` (nulo = sem e-mail). Entra no cadastro (campo opcional) ou
  depois, na aba "Editar perfil" (`GET/POST /api/eu/email`; vazio apaga). Nunca obrigatório; conta antiga segue
  igual. O e-mail não é único: a mesma pessoa pode ter mais de uma conta.
- **Pedir** (`POST /api/recuperar/pedir`, `{email}`): resposta sempre a mesma (200, texto neutro), exista ou
  não conta com esse e-mail. Para cada conta com o e-mail, gera um código de uso único (12 caracteres, alfabeto
  sem letras ambíguas), guarda só o sha256 dele (`recuperacoes_senha`), validade de 30 min, e manda o e-mail.
  Pedido novo anula o código anterior ainda não usado. Limite por IP e por e-mail (tabela
  `tentativas_acesso`, mesma do login).
- **Trocar** (`POST /api/recuperar/trocar`, `{codigo, senha}`): código válido, não usado e no prazo → grava a
  senha nova (PBKDF2 de sempre), marca o código como usado, apaga os outros da conta e derruba todas as
  sessões. Código errado, vencido ou já usado → o mesmo 400. Limite de tentativas por IP.
- **Envio**: não havia infraestrutura de e-mail. `app/correio.py::enviar` é a função única; a implementação
  de desenvolvimento registra a mensagem no log (corpo inteiro só em localhost/debug/fake — em produção sem
  provedor, registra só que não enviou, sem o código).
- **Link**: só com `RPG_SITE_URL` configurado (nunca do cabeçalho Host, que um atacante controla). Sem ele, o
  e-mail leva só o código, digitado na tela "Esqueci a senha".

## Passos

- [x] 1. Store: coluna, tabela, funções (criar/validar/consumir código, gravar e-mail)
- [x] 2. Correio (dev) e rotas (pedir, trocar, e-mail do perfil, cadastro com e-mail)
- [x] 3. Tela: campo no cadastro, "Esqueci a senha" com pedir/trocar, e-mail no perfil; privacidade
- [x] 4. Testes do fluxo inteiro (`tests/test_recuperacao_email.py`, 12 verdes)
- [x] 5. Gates (ruff, catraca, focados + vizinhança), push, relatório (`comentarios/369-conta3-20270101-1430.md`)

## Estado (01/01/2027, conta3)

- Commits: fase → backend+testes → tela → PG no CI. Gates locais: ruff ok; catraca ok (54 funções acima de 12,
  igual à base; mypy 0); `test_recuperacao_email.py` 14 verdes; PG 16 local (`test_postgresql_*`, 4 arquivos) verde;
  trava anti-IA sem piora; `checar-termo-a1` ok; primeira tela com 530 B de folga após o rebase em ed752d45 (a mudança usa ~210 B); vizinhança 3 767 verdes; checar-ci ok.
- Divergência do plano: o job `postgresql` do CI ganhou `tests/test_postgresql_recuperacao.py` na lista.
- O que falta para produção: provedor de e-mail em `app/correio.py::_entregar` + credencial em variável de
  ambiente, e `RPG_SITE_URL` no `.env` para o e-mail levar o link.
