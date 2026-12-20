"""Termo de conduta (Fase 2, item 24): aceite registrado com data e versão, antes de jogar.

Conta nova aceita no cadastro; conta antiga vê o termo no próximo login e aceita com um toque. Sem o aceite da
versão em vigor, o servidor recusa o turno (missão, mesa em grupo e duelo) com o código ``termo``.
Mudou o texto de um jeito que importa: suba ``VERSAO`` e todos aceitam de novo.
"""

from __future__ import annotations

VERSAO = "2026-12-19"
TITULO = "Termo de conduta"
TEXTO = (
    "O RPG Multiverso é ficção para adultos e adolescentes a partir de 16 anos. Ao jogar, você concorda com isto:",
    "Seu herói pode tentar qualquer coisa, inclusive crimes. O mundo reage: quem vê recusa, foge, chama a guarda ou "
    "põe uma recompensa pela sua cabeça, e isso fica registrado.",
    "Romance entre adultos que consentem pode acontecer, mas a cena corta antes de qualquer ato sexual.",
    "Falta de consentimento nunca é tratada como erótica. Personagem menor de idade é intocável em qualquer contexto "
    "romântico ou sexual. Pedidos assim são recusados.",
    "Nada de ódio contra grupos reais de pessoas, assédio a outros jogadores ou instruções perigosas do mundo real.",
    "Na mesa em grupo e no duelo, trate os outros jogadores com respeito. Abuso pode levar à suspensão da conta.",
)
# Os testes antigos cadastram e jogam sem o aceite; os do termo marcam @pytest.mark.termo (tests/conftest.py).
TERMO_OBRIGATORIO = True
ERRO = {"codigo": "termo", "mensagem": "Aceite o termo de conduta para jogar."}


def pendente(store, user_id: str) -> bool:
    return TERMO_OBRIGATORIO and not store.termo_aceito(user_id, VERSAO)


def exigir(store, user_id: str, erro) -> None:
    """Levanta ``erro(403, "termo", mensagem)`` quando falta o aceite (a mesa em grupo e o duelo usam)."""
    if pendente(store, user_id):
        raise erro(403, ERRO["codigo"], ERRO["mensagem"])


def barrar(store, user):
    """Rota HTTP: devolve o próprio usuário, ou a resposta 403 quando falta o aceite (erro de login passa direto)."""
    from fastapi.responses import JSONResponse

    if isinstance(user, JSONResponse) or not pendente(store, user.id):
        return user
    return JSONResponse(status_code=403, content=dict(ERRO))


def publico(store, user_id: str) -> dict:
    return {"versao": VERSAO, "titulo": TITULO, "texto": list(TEXTO), "pendente": pendente(store, user_id)}


def aceitar(store, user_id: str, agora: int) -> None:
    store.registrar_aceite_termo(user_id, VERSAO, agora)
