"""Banners das histórias: gerados do texto público, estáveis, e ato fechado vira névoa (nada vaza)."""

from pathlib import Path

import httpx
import pytest

from app.banners import banner
from app.config import Settings
from app.factory import create_app
from app.sagas import SAGAS, publica


def test_banner_sai_do_texto_e_e_estavel():
    b = banner("x", "O sinal do farol", "Porto de Véspera", "decidir o destino da caixa lacrada")
    assert b["cena"] == "torre" and b["motivos"][:2] == ["farol", "caixa"] and b["paleta"] == "vespera"
    assert banner("x", "O sinal do farol") == banner("x", "O sinal do farol")  # mesma história, mesmo banner
    assert banner("a", "nada")["semente"] != banner("b", "nada")["semente"]  # variação por história
    assert banner("c", "Uma maré de cinza traz os mortos")["paleta"] == "cinza"
    assert len(banner("d", "farol sino navio serpente livro coroa")["motivos"]) == 3


def test_ato_fechado_vira_nevoa_sem_pistas():
    saga = next(iter(SAGAS.values()))
    atos = publica(saga, {})["atos"]
    assert atos[0]["banner"].get("fechado") is None and atos[0]["banner"]["motivos"]
    for ato in atos[1:]:
        assert ato["banner"] == {**ato["banner"], "cena": "nevoa", "motivos": [], "paleta": "nevoa", "fechado": True}


@pytest.mark.asyncio
async def test_apis_mandam_o_banner(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        missoes = (await client.get("/api/missoes")).json()["missoes"]
        assert all(m["banner"]["motivos"] for m in missoes)
        token = (await client.post("/api/cadastro", json={"usuario": "bia", "senha": "segredo"})).json()["token"]
        aventuras = (await client.get("/api/aventuras", headers={"Authorization": f"Bearer {token}"})).json()
        contencao = next(h for h in aventuras["campanhas"] if h["id"] == "grupo-grande-contencao")
        assert contencao["banner"] and len(contencao["listaAtos"]) == 3 and contencao["listaAtos"][1]["banner"]["fechado"]
    app.state.store.close()


def test_tela_usa_os_cartoes_com_banner():
    html = Path("static/index.html").read_text(encoding="utf-8")
    # Aventuras por rank (20/12): um cartão só para tudo, o de carrossel.js, com o banner na capa.
    assert html.index("static/banner.js") < html.index("static/carrossel.js") < html.index("static/app.js")
    assert 'id="aventuras-lista"' in html and "rpgCarrossel.carta({" in Path("static/aventuras.js").read_text(encoding="utf-8")
    assert "window.rpgBanner.desenhar(o.banner" in Path("static/carrossel.js").read_text(encoding="utf-8") and "innerHTML" not in Path("static/banner.js").read_text(encoding="utf-8")


def test_ilustracao_pintada_entra_so_quando_existe_e_nunca_em_ato_fechado():
    from app.banners import IMAGENS, PASTA_IMAGENS

    b = banner("grupo-grande-contencao", "A Grande Contenção")
    assert b["imagem"] == PASTA_IMAGENS + "grupo-grande-contencao.webp"
    assert Path("static/art/banners/grupo-grande-contencao.webp").is_file()
    assert all(Path("static/art/banners", arq).is_file() for arq in IMAGENS.values())
    assert "imagem" not in banner("grupo-grande-contencao", "x", fechado=True)
    assert "imagem" not in banner("historia-sem-pintura", "O sinal do farol")
    assert "b.imagem" in Path("static/banner.js").read_text(encoding="utf-8")


def test_pintura_leva_a_versao_do_arquivo_que_o_cartao_baixa(tmp_path, monkeypatch):
    """Arte trocada é URL nova: sem isto o navegador mostrava a antiga por até uma semana (stale-while-revalidate)."""
    import hashlib

    from app import banners

    leve = Path("static/art/banners/grupo-grande-contencao-768.webp").read_bytes()
    assert banner("grupo-grande-contencao", "x")["versao"] == hashlib.sha256(leve).hexdigest()[:10]
    svg = Path("static/art/banners/cripta-de-khorval.svg").read_bytes()  # .svg: o cartão baixa o próprio arquivo
    assert banner("cripta-de-khorval", "x")["versao"] == hashlib.sha256(svg).hexdigest()[:10]
    assert "versao" not in banner("historia-sem-pintura", "O sinal do farol")
    # Trocar o arquivo troca a versão (no servidor, a cada deploy).
    monkeypatch.setattr(banners, "_DISCO", tmp_path)
    banners.versao_da_imagem.cache_clear()
    (tmp_path / "x.webp").write_bytes(b"cheia")
    (tmp_path / "x-768.webp").write_bytes(b"antiga")
    antes = banners.versao_da_imagem("x.webp")
    (tmp_path / "x-768.webp").write_bytes(b"nova")
    banners.versao_da_imagem.cache_clear()
    assert banners.versao_da_imagem("x.webp") != antes
    banners.versao_da_imagem.cache_clear()


# Pendência explícita: estas sagas entraram antes das pinturas (cota do gerador de imagens).
# Quando as 7 imagens de uma delas chegarem em static/art/banners/, tire o id daqui;
# o teste logo abaixo falha para lembrar.
# As cinco sagas que estavam aqui foram pintadas no plano de 15/12, segunda rodada, item 2.
PINTURAS_PENDENTES: set[str] = set()  # Fase 1d+1e: as 7 pinturas da Descida chegaram


def test_toda_saga_tem_ilustracao_pintada_na_capa_e_em_cada_ato():
    """As sagas seguem o padrão da primeira: capa e todos os atos pintados, com a versão leve de 768 px."""
    from app.banners import IMAGENS
    from app.sagas import SAGAS

    for saga in SAGAS.values():
        if saga.id in PINTURAS_PENDENTES:
            continue
        chaves = [saga.id] + [f"{saga.id}:{ato.numero}" for ato in saga.atos]
        for chave in chaves:
            assert chave in IMAGENS, chave
            arq = Path("static/art/banners", IMAGENS[chave])
            assert arq.is_file() and arq.with_name(arq.stem + "-768.webp").is_file(), chave


def test_pendencia_de_pintura_so_vale_enquanto_falta_a_pintura():
    """A lista de pendências não pode esconder saga já pintada nem saga que não existe."""
    from app.banners import IMAGENS
    from app.sagas import SAGAS

    for saga_id in PINTURAS_PENDENTES:
        assert saga_id in SAGAS, f"{saga_id} não é saga: tire de PINTURAS_PENDENTES"
        saga = SAGAS[saga_id]
        chaves = [saga.id] + [f"{saga.id}:{ato.numero}" for ato in saga.atos]
        assert not all(chave in IMAGENS for chave in chaves), f"{saga_id} já está pintada: tire de PINTURAS_PENDENTES"


def test_capa_das_eras_mostra_o_arquivo_em_vez_do_barco():
    eras = banner("seis-eras-de-vespera")
    assert eras["imagem"].endswith("/seis-eras-de-vespera-1.webp")
    assert eras["imagem"] != banner("grupo-corvo-marinho")["imagem"]
