"""Painel de Rankings (Fase 1): Minha vitrine (o servidor confere cada peça), perfil público e o botão de amizade."""

import pytest

from tests.test_rankings_api import _get, _liga, painel  # noqa: F401  (fixture)


async def _salvar(client, p, nome, corpo):
    return await client.post("/api/rankings/vitrine", headers=p[nome]["h"], json=corpo)


def _achar(opcoes, chave, peca):
    return next(o for o in opcoes[chave] if o["id"] == peca)


@pytest.mark.asyncio
async def test_vitrine_comeca_com_o_basico_e_mostra_condicao_sem_preco(painel):  # noqa: F811
    client, p, _clock, _app = painel
    v = await _get(client, p, "ana", "/api/rankings/vitrine")
    assert v["usuario"] == "ana" and v["limites"] == {"destaques": 3, "cosmeticos": 3}
    assert v["atual"]["banner"]["id"] == "lasca" and v["atual"]["moldura"]["id"] == "simples"
    assert _achar(v["opcoes"], "banners", "lasca")["possui"] is True
    trono = _achar(v["opcoes"], "banners", "trono")
    assert trono["possui"] is False and trono["condicao"] == "Sente no Trono Vazio numa temporada." and trono["requisito"] == "Trono"
    fenda = _achar(v["opcoes"], "molduras", "fenda")
    assert fenda["possui"] is False and fenda["condicao"] == "Alcance Guardião das Fendas." and fenda["requisito"] == "Liga Guardião"
    for lista in v["opcoes"].values():
        for o in lista:
            assert not {"preco", "diamantes", "runas"} & set(o), o
    # Peça da Loja que a conta não tem nem aparece.
    assert v["opcoes"]["cosmeticos"] == []


@pytest.mark.asyncio
async def test_vitrine_recusa_o_que_nao_e_seu_e_nao_grava_nada(painel):  # noqa: F811
    client, p, _clock, _app = painel
    r = await _salvar(client, p, "ana", {"banner": "trono"})
    assert r.status_code == 400 and r.json()["codigo"] == "vitrine_banner"
    assert "ainda não é sua" in r.json()["mensagem"] and "Trono Vazio" in r.json()["mensagem"]
    r = await _salvar(client, p, "ana", {"moldura": "fenda"})
    assert r.status_code == 400 and r.json()["codigo"] == "vitrine_moldura" and "Alcance Guardião das Fendas" in r.json()["mensagem"]
    r = await _salvar(client, p, "ana", {"cosmeticos": ["moldura:coroa-de-ouro"]})
    assert r.status_code == 400 and r.json()["codigo"] == "vitrine_cosmeticos"
    r = await _salvar(client, p, "ana", {"titulo": "liga_lenda"})
    assert r.status_code == 400 and r.json()["codigo"] == "vitrine_titulo"
    assert (await _get(client, p, "ana", "/api/rankings/vitrine"))["atual"]["banner"]["id"] == "lasca"


@pytest.mark.asyncio
async def test_vitrine_no_maximo_tres_e_titulos_diferentes(painel):  # noqa: F811
    client, p, _clock, app = painel
    r = await _salvar(client, p, "ana", {"destaques": ["a", "b", "c", "d"]})
    assert r.status_code == 400 and r.json()["codigo"] == "vitrine_destaques" and "no máximo 3" in r.json()["mensagem"]
    r = await _salvar(client, p, "ana", {"cosmeticos": ["a", "b", "c", "d"]})
    assert r.status_code == 400 and r.json()["codigo"] == "vitrine_cosmeticos"
    _liga(app, p, "ana", liga=3)
    r = await _salvar(client, p, "ana", {"titulo": "liga_guardiao", "titulo2": "liga_guardiao"})
    assert r.status_code == 400 and r.json()["codigo"] == "vitrine_titulo2"


@pytest.mark.asyncio
async def test_vitrine_aceita_o_que_a_liga_deu_e_o_perfil_publico_mostra(painel):  # noqa: F811
    client, p, _clock, app = painel
    _liga(app, p, "ana", liga=3)
    r = await _salvar(client, p, "ana", {"moldura": "fenda", "titulo": "liga_veterano", "titulo2": "liga_andarilho"})
    assert r.status_code == 200, r.text
    atual = r.json()["atual"]
    assert atual["moldura"]["id"] == "fenda" and atual["titulo"]["nome"] == "Veterano da Guilda"
    assert atual["titulo2"]["nome"] == "Andarilho dos Mundos"
    assert _achar(r.json()["opcoes"], "molduras", "mesa")["possui"] is False
    perfil = await _get(client, p, "bia", "/api/rankings/perfil/ana")
    assert perfil["vitrine"]["moldura"]["id"] == "fenda" and perfil["vitrine"]["titulo"]["nome"] == "Veterano da Guilda"
    linha = next(l for l in (await _get(client, p, "bia", "/api/rankings/liga"))["linhas"] if l["usuario"] == "ana")
    assert linha["moldura"] == "fenda"


@pytest.mark.asyncio
async def test_perfil_publico_nunca_mostra_a_ficha(painel):  # noqa: F811
    client, p, _clock, _app = painel
    perfil = await _get(client, p, "bia", "/api/rankings/perfil/ana")
    texto = str(perfil)
    for proibido in ("atributos", "forca", "agilidade", "inventario", "itens", "poderes", "tecnicas"):
        assert proibido not in texto, proibido
    assert set(perfil["historico"]) == {"ultimasRanqueadas", "herois", "liga", "duelos"}
    assert set(perfil["historico"]["herois"][0]) == {"nome", "classe", "nivel", "partidas"}
    assert perfil["voce"] is False and (await _get(client, p, "ana", "/api/rankings/perfil/ana"))["voce"] is True


@pytest.mark.asyncio
async def test_botao_de_amizade_nos_quatro_estados(painel):  # noqa: F811
    client, p, _clock, _app = painel

    async def rel(eu, outro):
        perfil = await _get(client, p, eu, "/api/rankings/perfil/" + outro)
        return perfil["amizade"], perfil["pedidoId"]

    assert await rel("ana", "bia") == ("", None)
    assert (await client.post("/api/amigos/pedidos", headers=p["ana"]["h"], json={"usuario": "bia"})).status_code == 200
    estado, pedido = await rel("ana", "bia")
    assert estado == "enviado" and pedido
    assert await rel("bia", "ana") == ("recebido", pedido)
    # Desfazer o convite volta ao começo.
    assert (await client.post(f"/api/amigos/pedidos/{pedido}/cancelar", headers=p["ana"]["h"])).status_code == 200
    assert await rel("ana", "bia") == ("", None)
    # Recusar também.
    await client.post("/api/amigos/pedidos", headers=p["ana"]["h"], json={"usuario": "bia"})
    _, pedido = await rel("bia", "ana")
    assert (await client.post(f"/api/amigos/pedidos/{pedido}/recusar", headers=p["bia"]["h"])).status_code == 200
    assert (await rel("ana", "bia"))[0] == ""
    # Aceitar vira amizade.
    await client.post("/api/amigos/pedidos", headers=p["ana"]["h"], json={"usuario": "bia"})
    _, pedido = await rel("bia", "ana")
    assert (await client.post(f"/api/amigos/pedidos/{pedido}/aceitar", headers=p["bia"]["h"])).status_code == 200
    assert (await rel("ana", "bia"))[0] == "amigo" and (await rel("bia", "ana"))[0] == "amigo"


@pytest.mark.asyncio
async def test_ranqueada_do_perfil_fala_a_lingua_da_liga(painel):  # noqa: F811
    client, p, _clock, app = painel
    _liga(app, p, "ana", liga=2, divisao=1, fragmentos=1)
    jogador = await _get(client, p, "ana", "/api/perfil/ana")
    assert jogador["ranqueada"]["divisao"] == "Guardião das Fendas II" and jogador["ranqueada"]["fragmentos"] == 1
    texto = str(jogador["ranqueada"])
    for velho in ("Bronze", "Prata", "Ouro", "gema"):
        assert velho not in texto, velho
    textos = [c["descricao"] for c in jogador["conquistas"] if "ranquead" in c["descricao"]]
    contadas = [t for t in textos if any(ch.isdigit() for ch in t)]
    assert len(contadas) == 3 and all("numa temporada" in t for t in contadas)


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.mark.asyncio
async def test_foto_de_perfil_upload_galeria_e_remover(painel):  # noqa: F811
    client, p, _clock, app = painel
    url = "/api/rankings/vitrine/foto"
    # O servidor confere a assinatura do arquivo, não o Content-Type.
    r = await client.post(url, headers={**p["ana"]["h"], "content-type": "image/png"}, content=b"<svg>nao</svg>")
    assert r.status_code == 400 and r.json()["codigo"] == "foto"
    r = await client.post(url, headers={**p["ana"]["h"], "content-type": "image/png"}, content=PNG[:8] + b"\x00" * (2 * 1024 * 1024))
    assert r.status_code == 413
    r = await client.post(url, headers={**p["ana"]["h"], "content-type": "image/png"}, content=PNG)
    assert r.status_code == 200, r.text
    foto = r.json()["atual"]["foto"]
    assert foto["tipo"] == "upload" and foto["url"].startswith("/api/retratos/") and foto["url"].endswith(".png")
    arquivo = await client.get(foto["url"])
    assert arquivo.status_code == 200 and arquivo.content == PNG
    # Aparece nas listas e no perfil público.
    nivel = await _get(client, p, "bia", "/api/rankings/nivel")
    assert next(l for l in nivel["linhas"] if l["usuario"] == "ana")["foto"] == foto
    assert (await _get(client, p, "bia", "/api/rankings/perfil/ana"))["vitrine"]["foto"] == foto
    # Trocar pela galeria apaga o upload antigo; id fora da galeria é recusado.
    r = await client.post(url, headers=p["ana"]["h"], json={"galeria": "raca:nada"})
    assert r.status_code == 400
    r = await client.post(url, headers=p["ana"]["h"], json={"galeria": "raca:humano"})
    assert r.json()["atual"]["foto"] == {"tipo": "galeria", "id": "raca:humano"}
    assert (await client.get(foto["url"])).status_code == 404
    # Salvar o resto da vitrine não perde a foto; remover volta ao herói.
    await _salvar(client, p, "ana", {"banner": "lasca"})
    assert (await _get(client, p, "ana", "/api/rankings/vitrine"))["atual"]["foto"]["id"] == "raca:humano"
    r = await client.post(url, headers=p["ana"]["h"], json={"remover": True})
    assert r.json()["atual"]["foto"] is None
    assert {o["id"] for o in r.json()["opcoes"]["fotos"]} >= {"neutro", "raca:humano"}
