"""Rotas da Árvore de Habilidades (PR4 do Lote A1), atrás de `settings.feature_arvore`.

- `GET  /api/personagens/{id}/arvore[?alvo=<no>]` — o estado da teia (`app/arvore_tela.estado_arvore`);
- `POST /api/personagens/{id}/arvore/aprender` `{"no": id, "chave"?}` — `arvore.aprender_no` na mesma transação da
  carteira (a taxa do Mestre, quando a camada cruza um portão, sai das Runas do herói junto com o ponto);
- `POST /api/personagens/{id}/arvore/mestre` `{"mestre": "1"|"2"|"3", "chave"?}` — `arvore.concluir_mestre` (A12: o
  1º Mestre se conclui na formação, sem camada; é o que abre o dip para o marcial).
- `POST /api/personagens/{id}/arvore/maestria` `{"tecnica": id, "chave"?}` — cartão 122: Maestria I/II/III da técnica
  acesa (500/1.500/3.000 Runas), pela mesma carteira;
- `POST /api/personagens/{id}/arvore/respec/previa` — `arvore.previa_respec`: pontos que voltam, custo, o que apaga e os
  Mestres que deixam de valer. Não muda nada (PR4b);
- `POST /api/personagens/{id}/arvore/respec` `{"chave"?}` — `arvore.respec`: só fora de missão (409 `em_missao` se o
  herói tem aventura em andamento, o mesmo sinal de `rotas_comum._missao_ativa`); 1º grátis, depois Runas (PR4b).

Flag desligada: as três nem são registradas (`instalar` não faz nada), então respondem como qualquer rota que não
existe — nada do jogo de hoje muda. Recusa do motor = 400 `arvore` com o motivo dele, sem mutar a ficha nem a carteira.

PR6 (a virada): toda rota passa pela porta `garantir_arvore` — com a Árvore ligada, o herói sem Árvore migra
na primeira visita (herança com teto max(PR + 11, 14); técnica sem nó vira Runas na carteira, uma vez só).
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app.engine import habilidades
from app.rotas_comum import _body, _erro, _missao_ativa, _user
from app.wallet import WalletError, chave_unica


def _fechada() -> JSONResponse:
    return _erro(404, "nao_encontrado", "Rota não encontrada.")


def garantir_arvore(c, user_id: str, character) -> None:
    """A porta da virada (PR6): com a Árvore ligada, o herói que ainda não tem Árvore migra na primeira vez
    que encosta numa rota dela — uma vez só. A conferência roda DENTRO da transação da casa
    (`store.mutate_character`): quem já migrou não remigra. As Runas das técnicas sem nó na tabela são
    creditadas na carteira com chave de idempotência (`migracao-arvore:<heroi>`), então nem uma corrida
    entre dois pedidos paga duas vezes. Herói novo passa pela mesma porta: nasce com a Árvore apagada e os
    pontos retroativos pra escolher."""
    from app import arvore

    if not c.settings.feature_arvore or character is None:
        return
    if arvore.tem_arvore(character.sheet or {}):
        acertar_pergaminhos(c, user_id, character)
        return
    relatorio: dict = {}

    def mudar(sheet, satchel):
        if arvore.tem_arvore(sheet):
            return {"ok": False}
        resultado = arvore.migrar(sheet, satchel, c.clock())
        sheet.clear()
        sheet.update(resultado["sheet"])
        satchel.clear()
        satchel.update(resultado["satchel"])
        relatorio.update(resultado["relatorio"])
        return {"ok": True}

    c.store.mutate_character(user_id, character.id, mudar)
    runas = int(relatorio.get("runas") or 0)
    if runas > 0:
        c.store.wallet_apply("personagem", character.id, "runas", runas,
                             reason="Migração para a Árvore de Habilidades: técnica sem nó virou Runas",
                             source_type="migracao_arvore", source_id=character.id,
                             key=f"migracao-arvore:{character.id}", now=c.clock())


def acertar_pergaminhos(c, user_id: str, character) -> bool:
    """Uma vez por herói com Árvore, fora de missão (a mochila da missão volta para a ficha no fim): a técnica
    aprendida por pergaminho no sistema antigo continua dele. True = a ficha mudou e quem chama deve ler de novo."""
    from app import arvore

    if not c.settings.feature_arvore or not arvore.falta_acertar_pergaminhos(character.sheet or {}):
        return False
    if _missao_ativa(c.store, user_id, character.id):
        return False
    resultado, _ficha, _mochila = c.store.mutate_character(
        user_id, character.id,
        lambda sheet, satchel: arvore.acertar_pergaminhos_antigos(sheet, satchel, c.clock(), c.settings))
    return bool(resultado.get("ok"))


def _heroi(c, request: Request, character_id: str):
    """(usuário, personagem) ou a resposta de erro pronta. Flag desligada = a rota não existe."""
    if not c.settings.feature_arvore:
        return None, _fechada()
    user = _user(request, c.store)
    if isinstance(user, JSONResponse):
        return None, user
    character = c.store.get_character(user.id, character_id)
    if character is None:
        return None, _erro(404, "nao_encontrado", "Ficha não encontrada.")
    garantir_arvore(c, user.id, character)
    return (user, character), None


def payload_arvore(c, user_id: str, character_id: str, alvo: str | None = None) -> dict:
    from app.arvore_tela import estado_arvore

    character = c.store.get_character(user_id, character_id)
    runas = c.store.wallet_balance("personagem", character_id, "runas", c.clock())
    sheet = character.sheet or {}
    estado = estado_arvore(sheet, character.attributes, runas, alvo)
    # O centro da teia é o retrato do herói (QA do Erick, 22/12): a mesma foto do topo da ficha — o envio dele, a
    # gravura da raça ou, sem nenhuma, a inicial do nome (static/retrato.js decide, como no topo).
    estado["heroi"] = {"nome": character.name, "retrato": sheet.get("retrato"),
                       "racaId": str(sheet.get("racaId") or ""), "corpo": str(sheet.get("corpo") or "")}
    # Os dons do herói (item 9 do QA, 22/12): as habilidades sem PE (classe, subclasse, nível, kit) ficam à vista em
    # volta da foto, só leitura — nome, origem, o que faz e como usar. Não viram nó: o motor delas não muda.
    estado["dons"] = habilidades.publicas(sheet)
    return estado


def _rota_estado(app, c) -> None:
    @app.get("/api/personagens/{character_id}/arvore")
    async def arvore_estado(character_id: str, request: Request, alvo: str = ""):
        achado, erro = _heroi(c, request, character_id)
        if erro is not None:
            return erro
        user, _character = achado
        return payload_arvore(c, user.id, character_id, alvo[:80] or None)


async def _acao(c, request: Request, character_id: str, motivo: str, acao) -> dict | JSONResponse:
    """Roda `acao(sheet, satchel, attributes, body)` pela carteira (Runas e ficha juntas, ou nada)."""
    achado, erro = _heroi(c, request, character_id)
    if erro is not None:
        return erro
    user, character = achado
    body = await _body(request)
    chave = str(body.get("chave") or "")[:80]
    key = f"arvore:{character_id}:{chave}" if chave else chave_unica(f"arvore:{character_id}")
    attributes = dict(character.attributes or {})

    def mudar(sheet, satchel):
        return acao(sheet, satchel, attributes, body)

    try:
        result = c.store.spend_runas_on_character(user.id, character_id, key, c.clock(), mudar, motivo)
    except WalletError as exc:
        return _erro(400, "arvore", exc.message)
    if not result["ok"]:
        return _erro(400, "arvore", result["linhas"][0])
    alvo = str(body.get("no") or body.get("tecnica") or "")[:80] or None
    return {"ok": True, "linhas": result["linhas"], "no": result.get("no"), "mestre": result.get("mestre"),
            "runasCobradas": int(result.get("runasCobradas") or 0),
            "arvore": payload_arvore(c, user.id, character_id, alvo)}


def _rota_aprender(app, c) -> None:
    from app.arvore import aprender_no

    @app.post("/api/personagens/{character_id}/arvore/aprender")
    async def arvore_aprender(character_id: str, request: Request):
        def acao(sheet, satchel, attributes, body):
            return aprender_no(sheet, satchel, attributes, str(body.get("no") or ""), agora=c.clock(),
                               settings=c.settings)

        return await _acao(c, request, character_id, "Árvore: Mestre da camada", acao)


def _rota_mestre(app, c) -> None:
    from app.arvore import concluir_mestre

    @app.post("/api/personagens/{character_id}/arvore/mestre")
    async def arvore_mestre(character_id: str, request: Request):
        def acao(sheet, satchel, _attributes, body):
            return concluir_mestre(sheet, satchel, str(body.get("mestre") or ""), agora=c.clock(), settings=c.settings)

        return await _acao(c, request, character_id, "Árvore: Mestre", acao)


def _rota_maestria(app, c) -> None:
    from app.arvore import utilizaveis
    from app.evolucao import aprimorar_tecnica

    @app.post("/api/personagens/{character_id}/arvore/maestria")
    async def arvore_maestria(character_id: str, request: Request):
        def acao(sheet, satchel, _attributes, body):
            return aprimorar_tecnica(sheet, satchel, str(body.get("tecnica") or "")[:80], c.clock(),
                                     set(utilizaveis(sheet)))

        return await _acao(c, request, character_id, "Árvore: maestria de técnica", acao)


def _rota_respec_previa(app, c) -> None:
    from app.arvore import previa_respec

    @app.post("/api/personagens/{character_id}/arvore/respec/previa")
    async def arvore_respec_previa(character_id: str, request: Request):
        achado, erro = _heroi(c, request, character_id)
        if erro is not None:
            return erro
        user, character = achado
        runas = c.store.wallet_balance("personagem", character_id, "runas", c.clock())
        em_missao = _missao_ativa(c.store, user.id, character_id) is not None
        return previa_respec(character.sheet or {}, {"runas": runas}, em_missao=em_missao, settings=c.settings)


def _rota_respec(app, c) -> None:
    from app.arvore import respec

    @app.post("/api/personagens/{character_id}/arvore/respec")
    async def arvore_respec(character_id: str, request: Request):
        achado, erro = _heroi(c, request, character_id)
        if erro is not None:
            return erro
        user, _character = achado
        if _missao_ativa(c.store, user.id, character_id) is not None:
            return _erro(409, "em_missao", "Refazer a Árvore só fora da missão.")

        def acao(sheet, satchel, _attributes, _body):
            return respec(sheet, satchel, agora=c.clock(), settings=c.settings)

        return await _acao(c, request, character_id, "Árvore: refazer", acao)


def instalar(app, c) -> None:
    """Flag desligada: nenhuma rota é registrada (o jogo de hoje, byte a byte)."""
    if not c.settings.feature_arvore:
        return
    _rota_estado(app, c)
    _rota_aprender(app, c)
    _rota_mestre(app, c)
    _rota_maestria(app, c)
    _rota_respec_previa(app, c)
    _rota_respec(app, c)
