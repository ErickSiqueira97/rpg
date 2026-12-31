"""Cartão 324 (D8 do playtest do Quati, 29/12): a régua de rank e nível vale igual para missão normal e de evento.

O defeito: herói nível 2 abria a mesa de evento rank A "Os Sinos da Noite Longa" (nível 15) sem nenhum aviso,
enquanto as missões A e B normais travavam. A abertura do evento é decisão do Erick (22/12: a mesa do evento é da
comunidade inteira, e o perigo dela anda com o nível — app/mesa_escala.py); o que faltava era a régua de AVISO de
nível, que só existia nos atos de saga (Fase 1d). Agora ela mora em `guilda.acesso` e vale para todo conteúdo.
"""

from __future__ import annotations

import pytest

from app import aventuras, guilda
from app.config import Settings
from app.grupo_historias import HISTORIAS
from app.grupo_krampus import ID as KRAMPUS
from app.missions import CATALOG
from app.sagas import SAGAS, aviso_de_nivel as aviso_do_ato, publica
from tests.test_evento_krampus_aberto import JANELA, SESSAO, _abrir_app, _jogador, _ts

QUATI = {"nivel": 2, "guilda": {"rank": "E"}}  # o herói do playtest: nível 2, rank E


class _Ficha:
    def __init__(self, sheet: dict):
        self.sheet, self.attributes = sheet, {}


def _krampus(campanhas: list[dict]) -> dict:
    return next(c for c in campanhas if c["id"] == KRAMPUS)


# ------------------------------------------------------------------ a régua (unidade)


def test_mesma_regua_para_missao_normal_e_de_evento():
    """Mesmo rank e nível dão a mesma decisão; o evento no ar só tira a trava de rank, não o aviso de nível."""
    normal = guilda.acesso(QUATI, "A", alvo="campanha", roteiro_id="grupo-cerco-bastiao", nivel_sugerido=13)
    missao = guilda.acesso(QUATI, "A", roteiro_id="missao-correio-que-entrega-ontem", nivel_sugerido=13)
    evento_fora = guilda.acesso(QUATI, "A", alvo="campanha", roteiro_id=KRAMPUS, nivel_sugerido=15, escala=True)
    assert not normal["liberada"] and not missao["liberada"] and not evento_fora["liberada"]
    assert normal["faltam"] == missao["faltam"] == evento_fora["faltam"]
    # Trancada, o motivo da trava basta: o aviso de nível não se repete.
    assert "avisoNivel" not in normal and "avisoNivel" not in evento_fora

    evento = guilda.acesso(QUATI, "A", alvo="campanha", roteiro_id=KRAMPUS, evento_no_ar=True,
                           nivel_sugerido=15, escala=True)
    assert evento["liberada"] is True
    assert evento["avisoNivel"] == ("Acima do seu nível: campanha para o nível 15, seu herói está no 2. "
                                    "O perigo se ajusta ao nível da mesa, mas o chefe não encolhe.")


def test_aviso_e_o_mesmo_dos_atos_de_saga():
    """Uma régua só: o aviso do ato de saga (Fase 1d) e o da missão saem da mesma conta."""
    assert aviso_do_ato(5, {"nivel": 2}) == guilda.aviso_de_nivel(5, {"nivel": 2}, alvo="ato")
    assert guilda.aviso_de_nivel(5, {"nivel": 2}, alvo="missão")["avisoNivel"] == (
        "Acima do seu nível: missão para o nível 5, seu herói está no 2. Os inimigos batem mais forte.")
    for sugerido, nivel in ((3, 3), (2, 5), (None, 1)):  # no nível ou abaixo dele: nada a avisar
        assert guilda.aviso_de_nivel(sugerido, {"nivel": nivel}, alvo="missão") == {}
    assert guilda.acesso(QUATI, "E", nivel_sugerido=None) == {"rankMinimo": "E", "liberada": True, "faltam": [],
                                                               "motivo": ""}


def test_rank_c_com_heroi_nivel_1_segue_a_regua():
    """As três sagas rank C abrem no Ato 1 do nível 1: o herói de nível 1 joga conteúdo do nível dele (sem aviso);
    os atos acima do nível dele avisam. Missão rank C (nível 6–7) para herói rank C abaixo do nível: aviso."""
    novato = {"nivel": 1, "guilda": {"rank": "E"}}
    for saga_id in ("cicatriz-do-multiverso", "colmeia-de-bronze", "cidade-sem-retrato"):
        saga = SAGAS[saga_id]
        assert guilda.rank_da_saga(saga) == "C"
        assert guilda.acesso(novato, saga.rank_minimo, roteiro_id=saga.atos[0].script.id)["liberada"]
        atos = publica(saga, novato)["atos"]
        assert atos[0]["nivelSugerido"] == 1 and "avisoNivel" not in atos[0]
        assert all("avisoNivel" in a for a in atos if a["nivelSugerido"] > 1)

    rufino = CATALOG["missao-familia-de-rufino"]
    assert rufino.rank_minimo == "C" and rufino.recommended_level == 7
    cedo = guilda.acesso({"nivel": 5, "guilda": {"rank": "C"}}, rufino.rank_minimo, roteiro_id=rufino.id,
                         nivel_sugerido=rufino.recommended_level)
    assert cedo["liberada"] and "missão para o nível 7, seu herói está no 5" in cedo["avisoNivel"]


def test_so_a_mesa_com_eixo_nivel_diz_que_se_ajusta():
    """O texto do 'se ajusta' só sai onde a escala por nível existe (AtoGrupo.nivel_referencia)."""
    com_eixo = {h.id for h in HISTORIAS.values() if any(a.nivel_referencia for a in h.atos)}
    assert KRAMPUS in com_eixo
    cfg = Settings(eventos=JANELA)
    lista = aventuras.campanhas(_Ficha({"nivel": 1, "guilda": {"rank": "S"}}), settings=cfg, agora=_ts(SESSAO))
    for item in lista:
        if item["nivel"] <= 1:
            assert "avisoNivel" not in item, item["id"]
            continue
        assert item["liberada"] and item["avisoNivel"].startswith(f"Acima do seu nível: campanha para o nível {item['nivel']}")
        assert ("se ajusta" in item["avisoNivel"]) == (item["id"] in com_eixo), item["id"]


# ------------------------------------------------------------------ pela API, como o Quati jogou


@pytest.mark.asyncio
async def test_lobby_do_quati_evento_aberto_com_aviso_e_normais_travadas(tmp_path):
    app, client = await _abrir_app(tmp_path, "quati", SESSAO)
    async with client:
        quati = await _jogador(client, app, "quati", rank="E", nivel=2)
        dados = (await client.get(f"/api/aventuras?personagemId={quati['c']}", headers=quati["h"])).json()
        sinos = _krampus(dados["campanhas"])
        assert sinos["liberada"] is True and sinos["nivel"] == 15
        assert "campanha para o nível 15, seu herói está no 2" in sinos["avisoNivel"]
        for normal in (c for c in dados["campanhas"] if c["rankMinimo"] in {"A", "B"} and c["id"] != KRAMPUS):
            assert normal["liberada"] is False and "avisoNivel" not in normal, normal["id"]

        missoes = (await client.get(f"/api/missoes?personagemId={quati['c']}", headers=quati["h"])).json()
        por_id = {m["id"]: m for m in missoes["missoes"]}
        for m in missoes["missoes"]:
            if m["rankMinimo"] in {"A", "B"}:
                assert m["liberada"] is False and "avisoNivel" not in m, m["id"]
        caverna = por_id["caverna-dos-cogumelos-cantores"]  # rank E, nível 2: no nível do herói
        assert caverna["liberada"] is True and "avisoNivel" not in caverna
    app.state.store.close()


@pytest.mark.asyncio
async def test_fora_do_evento_a_mesa_trava_como_as_normais(tmp_path):
    app, client = await _abrir_app(tmp_path, "fora", "2027-01-07")
    async with client:
        quati = await _jogador(client, app, "quati", rank="E", nivel=2)
        dados = (await client.get(f"/api/aventuras?personagemId={quati['c']}", headers=quati["h"])).json()
        sinos = _krampus(dados["campanhas"])
        bastiao = next(c for c in dados["campanhas"] if c["id"] == "grupo-cerco-bastiao")
        assert sinos["liberada"] is False and sinos["faltam"] == bastiao["faltam"]
        assert "avisoNivel" not in sinos
    app.state.store.close()


@pytest.mark.asyncio
async def test_missao_acima_do_nivel_avisa_no_cartao(tmp_path):
    app, client = await _abrir_app(tmp_path, "acima", SESSAO)
    async with client:
        heroi = await _jogador(client, app, "rufo", rank="C", nivel=5)
        missoes = (await client.get(f"/api/missoes?personagemId={heroi['c']}", headers=heroi["h"])).json()
        rufino = next(m for m in missoes["missoes"] if m["id"] == "missao-familia-de-rufino")
        assert rufino["liberada"] is True
        assert rufino["avisoNivel"] == ("Acima do seu nível: missão para o nível 7, seu herói está no 5. "
                                        "Os inimigos batem mais forte.")
    app.state.store.close()


def test_tela_mostra_o_aviso_no_cartao_de_missao_e_de_campanha():
    from pathlib import Path

    js = (Path(__file__).resolve().parents[1] / "static" / "aventuras.js").read_text(encoding="utf-8")
    assert '"Duração: " + m.duracao : "", m.avisoNivel]' in js
    assert "c.avisoNivel]" in js
