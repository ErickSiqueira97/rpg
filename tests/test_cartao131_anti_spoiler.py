"""Cartão 131 (brief da Sol, QA): nada de nomear ou mostrar personagem/criatura antes da revelação.

1. Farol: o Guardião e a caixa da Maíra não aparecem antes da hora (objetivo, Diário, painel, ideias, narrador).
2. Livro-caixa: Tico e Odete não aparecem antes de a narração apresentá-los (a escolha não se oferece sozinha).
3. Longa Geada: a pintura do cervo não sai em nenhuma resposta antes de o herói viver a revelação.

Onde cada vazamento nascia: docs/fases/fase-cartao131-anti-spoiler.md.
"""

import json

import httpx
import pytest

from app import escolhas
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.apresentacao import registrar
from app.engine.npcs import contexto_narrador, mundo_publico
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.missions import SAL, STARTER
from app.previa import objetivo_publico, objetivos_publicos
from app.story import Character, format_world, initial_world

ATTRS = {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}


def _heroi():
    return Character("c", "u", "Sol", "Porto", "cacador", "", dict(ATTRS), ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _visivel(publico: dict) -> str:
    """Tudo o que a tela do jogo desenha do mundo: objetivo, painel Missão, Diário, mapa, ideias e chips."""
    marcos = [{"objetivo": m.get("objetivo"), "como": m.get("como")} for m in publico.get("marcosConclusao") or []]
    nos = [{k: n.get(k) for k in ("titulo", "subtitulo", "objetivos", "acao")} for n in (publico.get("mapa") or {}).get("nos") or []]
    partes = [publico.get("objetivo"), marcos, publico.get("pontosDeInteresse"), nos, publico.get("ideiasDaCena"),
              publico.get("escolhaAberta"), publico.get("dicaPendente"), publico.get("decisaoFinal"),
              publico.get("opcoesRepeticao")]
    return json.dumps(partes, ensure_ascii=False)


# ------------------------------------------------------------------ 1. Farol: o Guardião e a caixa da Maíra


def test_farol_antes_de_jogar_nao_nomeia_maira_a_caixa_nem_o_guardiao():
    textos = json.dumps([STARTER.title, objetivo_publico(STARTER), objetivos_publicos(STARTER)], ensure_ascii=False)
    for proibido in ("Maíra", "Guardião", "caixa"):
        assert proibido not in textos, proibido


def test_farol_no_1o_turno_a_tela_e_o_narrador_so_tem_ganchos():
    world = initial_world(_heroi(), STARTER)
    tela = _visivel(mundo_publico(world))
    assert "Guardi" not in tela and "Maíra" not in tela, tela
    assert "Passar pela figura da lanterna azul" in tela
    narrador = "\n".join(contexto_narrador(world))
    assert '"a figura da lanterna azul"' in narrador and "Guardião" not in narrador
    presentes = next(linha for linha in format_world(world).splitlines() if linha.startswith("NPCs presentes na cena"))
    assert "Guardião" not in presentes and "a figura da lanterna azul" in presentes


def test_farol_depois_da_causa_descoberta_o_guardiao_tem_nome():
    world = initial_world(_heroi(), STARTER)
    world["progressoConclusao"]["causaDescoberta"] = True
    assert "Passar pelo Guardião" in _visivel(mundo_publico(world))
    assert 'Chame-o só de "Guardião do Farol de Véspera"' in "\n".join(contexto_narrador(world))


def test_farol_o_encontro_em_luta_tambem_revela_o_titulo():
    world = initial_world(_heroi(), STARTER)
    chefe = next(e for e in world["inimigos"] if e.get("final"))
    chefe["ativo"] = True
    assert 'Chame-o só de "Guardião do Farol de Véspera"' in "\n".join(contexto_narrador(world))


def test_efeito_da_escolha_nao_diz_o_nome_do_chefe_antes_do_encontro():
    """Padrão de todas as missões (app/escolhas._aplicar_efeito): a linha "X vai chegar à luta" saía no 1º turno."""
    world = initial_world(_heroi(), STARTER)
    escolhas.registrar(world, "", abertura=True)
    linhas = escolhas.registrar(world, "Deixo o guarda para os colegas e sigo o símbolo do poste.")
    assert any("vai chegar à luta com" in linha for linha in linhas), linhas
    assert not any("Guardi" in linha for linha in linhas), linhas


# ------------------------------------------------------------------ 2. Livro-caixa: Tico e Odete


def test_livro_caixa_nada_nomeia_tico_nem_conta_o_papel_dele_antes_da_narracao():
    world = initial_world(_heroi(), SAL)
    linhas = escolhas.registrar(world, "", abertura=True)
    registrar(world, *linhas, "Na sala da Guilda do Sal, a mestra Odete Varra conta o roubo do livro-caixa.")
    linhas += escolhas.registrar(world, "Examino o chão perto do cofre.")
    tela = _visivel(mundo_publico(world)) + json.dumps(linhas, ensure_ascii=False)
    assert "Tico" not in tela and "deixou o cofre aberto" not in tela, tela
    assert "Tico" not in escolhas.linha_para_o_narrador(world)


# ------------------------------------------------------------------ 3. Longa Geada: a criatura no banner


@pytest.mark.asyncio
async def test_nenhuma_resposta_do_pre_jogo_manda_a_pintura_do_cervo(tmp_path):
    """A pintura (static/art/banners/longa-geada-…webp) mostra o cervo inteiro: antes da revelação, nenhuma rota a
    cita (nem a versão leve de 768 px). O cartão, a Guilda, as campanhas e o topo servem a gravura da vila."""
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "sol_131", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = {"nome": "Sol", "origem": "Porto", "arquetipo": "Errante", "conceito": "", "atributos": ATTRS}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        rotas = ["/api/missoes", f"/api/missoes?personagemId={pid}", f"/api/aventuras?personagemId={pid}",
                 "/api/campanhas", "/api/topo", "/api/catalogo"]
        for rota in rotas:
            r = await client.get(rota, headers=h)
            assert r.status_code == 200, (rota, r.status_code)
            assert "longa-geada-de-vau-das-candeias.webp" not in r.text and "longa-geada-de-vau-das-candeias-768" not in r.text, rota
        cartao = next(m for m in (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
                      if m["id"] == "longa-geada-de-vau-das-candeias")
        assert "imagem" not in cartao["banner"] and cartao["banner"]["motivos"] == ["chama", "lua"]
        assert cartao["banner"]["previaGeada"] is True
    app.state.store.close()
