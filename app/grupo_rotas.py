"""Rotas HTTP da mesa em grupo (/api/grupos/...)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import Request
from fastapi.responses import JSONResponse

if TYPE_CHECKING:
    from app.grupo import GrupoService
from app.grupo_comum import (
    GrupoErro,
)


def _rota_criar_grupo(app, servico: GrupoService, run, read_body) -> None:
    @app.post("/api/grupos")
    async def grupos_criar(request: Request):
        body = await read_body(request)

        async def fn(user):
            historia = str(body.get("historiaId") or "")
            personagem = str(body.get("personagemId") or "")
            if body.get("solo") is True:
                return await servico.jogar_solo(user, historia, personagem)
            convidados = body.get("convidados")
            return servico.criar(user, historia, personagem, convidados if isinstance(convidados, list) else [])
        return await run(request, fn)


def _rotas_aviso_convite(app, servico: GrupoService, run) -> None:
    """Aviso de convite na tela do amigo: convites ainda não vistos e o "Agora não (5 min)"."""
    @app.get("/api/grupos/convites-novos")
    async def grupos_convites_novos(request: Request):
        async def fn(user):
            return servico.convites_novos(user)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/adiar")
    async def grupos_adiar(grupo_id: str, request: Request):
        async def fn(user):
            return servico.adiar(user, grupo_id)
        return await run(request, fn)


def _rotas_das_salas(app, servico: GrupoService, run, read_body) -> None:
    """Salas públicas (cartão 351) e o "Pedir pra entrar" de amigo (cartão 349): app/grupo_salas.py."""
    @app.get("/api/grupos/salas")
    async def grupos_salas(request: Request):
        async def fn(user):
            return servico.salas_publicas(user)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/publica")
    async def grupos_publica(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.publica(user, grupo_id, bool(body.get("ligada")))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/entrar")
    async def grupos_entrar(grupo_id: str, request: Request):
        async def fn(user):
            return servico.entrar_publica(user, grupo_id)
        return await run(request, fn)

    _rotas_dos_pedidos(app, servico, run, read_body)


def _rotas_dos_pedidos(app, servico: GrupoService, run, read_body) -> None:
    """"Pedir pra entrar" (cartão 349): quem pede, quem acompanha a resposta e o anfitrião que aceita ou recusa."""
    @app.post("/api/grupos/{grupo_id}/pedir")
    async def grupos_pedir(grupo_id: str, request: Request):
        async def fn(user):
            return servico.pedir(user, grupo_id)
        return await run(request, fn)

    @app.get("/api/grupos/{grupo_id}/pedido")
    async def grupos_pedido(grupo_id: str, request: Request):
        async def fn(user):
            return servico.pedido(user, grupo_id)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/pedidos/{acao}")
    async def grupos_responder_pedido(grupo_id: str, acao: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            if acao not in {"aceitar", "recusar"}:
                raise GrupoErro(404, "pedido", "Ação desconhecida.")
            return servico.responder_pedido(user, grupo_id, str(body.get("usuario") or ""), acao == "aceitar")
        return await run(request, fn)


def _rotas_da_pausa(app, servico: GrupoService, run) -> None:
    """Fase 1d: o anfitrião pausa a campanha; qualquer jogador sentado retoma de onde parou."""

    @app.post("/api/grupos/{grupo_id}/pausar")
    async def grupos_pausar(grupo_id: str, request: Request):
        async def fn(user):
            return servico.pausar(user, grupo_id)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/retomar")
    async def grupos_retomar(grupo_id: str, request: Request):
        async def fn(user):
            servico.retomar(user, grupo_id)
            await servico.seguir_rodada_pendente(grupo_id)  # cartão 353: a ação guardada na pausa não se perde
            return servico.ver(user, grupo_id)
        return await run(request, fn)


def _rotas_da_votacao(app, servico: GrupoService, run, read_body) -> None:
    """Fase 4.2+4.4: a escolha da missão por votação; o anfitrião pode encerrar com os votos que chegaram."""

    @app.post("/api/grupos/{grupo_id}/votar")
    async def grupos_votar(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.votar(user, grupo_id, str(body.get("opcao") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/encerrar-votacao")
    async def grupos_encerrar_votacao(grupo_id: str, request: Request):
        async def fn(user):
            return servico.encerrar_votacao(user, grupo_id)
        return await run(request, fn)


def _rota_novo_link(app, servico: GrupoService, run) -> None:
    """"Gerar novo link" (cartão 147, parte 2): o anfitrião invalida todos os links da sala e ganha um novo."""
    @app.post("/api/grupos/{grupo_id}/novo-link")
    async def grupos_novo_link(grupo_id: str, request: Request):
        async def fn(user):
            return servico.novo_link(user, grupo_id)
        return await run(request, fn)


def _rota_encerrar(app, servico: GrupoService, run) -> None:
    """A anfitriã encerra a campanha em jogo para todos (Bambu, cartões 140/11): sair no meio passa a mesa adiante."""
    @app.post("/api/grupos/{grupo_id}/encerrar")
    async def grupos_encerrar(grupo_id: str, request: Request):
        async def fn(user):
            return servico.encerrar_para_todos(user, grupo_id)
        return await run(request, fn)


def instalar_rotas(app, servico: GrupoService, *, authenticate, error, read_body) -> None:
    async def run(request: Request, fn):
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return await fn(user)
        except GrupoErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)

    _rota_usar_item(app, servico, run, read_body)

    @app.get("/api/grupos")
    async def grupos_lista(request: Request):
        async def fn(user):
            return servico.listar(user)
        return await run(request, fn)

    _rota_criar_grupo(app, servico, run, read_body)
    _rotas_aviso_convite(app, servico, run)  # antes de /api/grupos/{grupo_id}, que pegaria "convites-novos"
    _rotas_das_salas(app, servico, run, read_body)  # idem: "salas"

    @app.get("/api/grupos/{grupo_id}")
    async def grupos_ver(grupo_id: str, request: Request):
        async def fn(user):
            return servico.ver(user, grupo_id)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/convidar")
    async def grupos_convidar(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.convidar(user, grupo_id, str(body.get("usuario") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/aceitar")
    async def grupos_aceitar(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.aceitar(user, grupo_id, str(body.get("personagemId") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/sair")
    async def grupos_sair(grupo_id: str, request: Request):
        async def fn(user):
            resposta = servico.sair(user, grupo_id)
            await servico.depois_de_sair(grupo_id)  # quem ficou não espera por quem saiu
            return resposta
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/sozinho")
    async def grupos_sozinho(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.sozinho(user, grupo_id, str(body.get("escolha") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/iniciar")
    async def grupos_iniciar(grupo_id: str, request: Request):
        async def fn(user):
            return await servico.iniciar(user, grupo_id)
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/acao")
    async def grupos_acao(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return await servico.acao(user, grupo_id, str(body.get("texto") or ""), bool(body.get("pronto")), str(body.get("frente") or ""),
                                      rodada_esperada=body.get("rodadaGeral"))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/remover")
    async def grupos_remover(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.remover(user, grupo_id, str(body.get("usuario") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/anfitriao")
    async def grupos_anfitriao(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.passar_anfitriao(user, grupo_id, str(body.get("usuario") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/heroi")
    async def grupos_heroi(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.trocar_heroi(user, grupo_id, str(body.get("personagemId") or ""))
        return await run(request, fn)

    @app.post("/api/grupos/{grupo_id}/chat")
    async def grupos_chat(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return await servico.chat(user, grupo_id, str(body.get("texto") or ""))
        return await run(request, fn)

    _rotas_da_pausa(app, servico, run)
    _rota_novo_link(app, servico, run)
    _rota_encerrar(app, servico, run)
    _rotas_da_votacao(app, servico, run, read_body)

    @app.post("/api/grupos/{grupo_id}/narrar")
    async def grupos_narrar(grupo_id: str, request: Request):
        async def fn(user):
            return await servico.narrar_agora(user, grupo_id)
        return await run(request, fn)


def instalar_rota_ranqueado(app, servico: GrupoService, *, authenticate, error, read_body) -> None:
    """Liga Ranqueada (Painel de Rankings, Fase 0): o anfitrião liga ou desliga o modo no saguão."""
    @app.post("/api/grupos/{grupo_id}/ranqueado")
    async def grupos_ranqueado(grupo_id: str, request: Request):
        body = await read_body(request)
        user = authenticate(request, servico.store)
        if isinstance(user, JSONResponse):
            return user
        try:
            return servico.ranqueado(user, grupo_id, bool(body.get("ligado")))
        except GrupoErro as exc:
            return error(exc.status, exc.codigo, exc.mensagem)


def _rota_usar_item(app, servico: GrupoService, run, read_body) -> None:
    """Consumível da mochila pela tela da mesa (Fase 0, plano de 15/12), à parte para a catraca de complexidade."""
    @app.post("/api/grupos/{grupo_id}/usar")
    async def grupos_usar(grupo_id: str, request: Request):
        body = await read_body(request)

        async def fn(user):
            return servico.usar_item(user, grupo_id, str(body.get("item") or ""), str(body.get("chave") or ""))
        return await run(request, fn)
