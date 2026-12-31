"""Cartão 335 (prova do Bambu, 30/12): a poção saía da mochila e o PV não subia o que os dados rolaram.

Causa: o botão Usar da missão curava até o `vidaMax` GRAVADO no mundo, que só aprende o máximo da ficha no turno
seguinte (bug 11). Quem rolou a vida do nível no meio da missão via 8/26 na tela; a poção gastava, o PV parava no
máximo velho (9) e o turno seguinte mostrava 9/26. Regra daqui: consumo e efeito andam juntos. Ou a poção cura o
valor rolado (até o máximo de verdade) e sai da mochila, ou não sai."""

import pytest

from tests.test_novato_fluxo_3 import _heroi_com_pocao


def _soma_da_mesa(resposta: dict) -> int:
    grupos = (resposta.get("mesa") or {}).get("grupos") or []
    pocao = next(g for g in grupos if g["rotulo"] == "Poção")
    return sum(d["valor"] for d in pocao["dados"])


@pytest.mark.asyncio
async def test_pocao_no_botao_cura_o_rolado_com_o_maximo_da_ficha(tmp_path):
    import httpx

    from app.config import Settings
    from app.factory import create_app

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
        headers, heroi, user_id = await _heroi_com_pocao(http, store, "bambu335")
        saga_id = (await http.post("/api/sagas", headers=headers, json={"personagemId": heroi})).json()["id"]
        mundo = store.saga_memory(user_id, saga_id)["mundo"]
        maximo_velho = int(mundo["vidaMax"])
        # Rolou a vida do nível no meio da missão: a ficha já tem 26; o mundo gravado ainda tem o máximo antigo.
        ficha = store.get_character(user_id, heroi)
        ficha.sheet = {**ficha.sheet, "vidaMax": 26}
        store.update_character_sheet(ficha)
        mundo["vida"] = maximo_velho - 1
        store.save_world(user_id, saga_id, mundo)
        tela = (await http.get(f"/api/sagas/{saga_id}", headers=headers)).json()["mundo"]
        assert (tela["vida"], tela["vidaMax"]) == (maximo_velho - 1, 26)  # o que o jogador vê antes de beber

        r = await http.post(f"/api/sagas/{saga_id}/usar", headers=headers, json={"item": "Poção de Cura", "chave": "p1"})
        assert r.status_code == 200, r.text
        rolado = _soma_da_mesa(r.json()) + 2  # 2d4 + 2
        depois = store.saga_memory(user_id, saga_id)["mundo"]
        assert depois["inventario"].count("Poção de Cura") == 0
        assert depois["vida"] == maximo_velho - 1 + rolado  # sobe o valor rolado, não para no máximo velho
        assert depois["vidaMax"] == 26
        linha = " ".join(r.json()["linhas"])
        assert f"Cura {rolado}." in linha and f"Vida {maximo_velho - 1} → {depois['vida']}/26" in linha
    store.close()


def test_cura_cortada_no_maximo_diz_o_que_aplicou_e_o_antes_depois():
    from app.engine.dados import montar_pedido
    from app.engine.rng import registrar_dados
    from app.engine.world import consumable_effect

    world = {"vida": 8, "vidaMax": 10}
    with registrar_dados() as registro:
        linhas = consumable_effect(world, (2, 4, 2), "", "s335")
    rolado = sum(d["valor"] for d in montar_pedido(registro, "s335")["grupos"][0]["dados"]) + 2
    assert world["vida"] == 10
    texto = " ".join(linhas)
    assert "Cura 2" in texto and f"rolou {rolado}" in texto and "Vida 8 → 10/10" in texto


def test_amaldicoado_a_pocao_de_cura_nao_pega_e_nao_e_gasta():
    from app.inventory import usar

    world = {"vida": 5, "vidaMax": 20, "inventario": ["Poção de Cura"], "condicoes": ["amaldicoado"]}
    r = usar(world, "Poção de Cura", "s", "k1")
    assert not r["ok"] and "amaldiçoado" in r["linhas"][0].lower()
    assert world["inventario"] == ["Poção de Cura"] and world["vida"] == 5


def test_pocao_pelo_texto_sai_como_linha_de_mecanica_com_parcelas():
    """Na luta, a linha da poção entra no bloco de mecânica (glifo no início, como o ataque) e diz que é ação bônus,
    as parcelas da rolagem e o PV antes → depois."""
    from tests.test_bug05_tecnicas import _mundo, _turno

    inimigo = {"id": "r1", "nome": "Rato", "vida": 30, "vidaMax": 30, "ca": 10, "zona": "corpo", "ativo": True}
    res = _turno("Bebo a poção de cura", {"tipo": "nenhum", "intencao": "narrar"},
                 _mundo(vida=5, vidaMax=40, inventario=["Poção de Cura"], inimigos=[inimigo], emCombate=True))
    linha = next(linha for linha in res["linhas"] if "Poção de Cura" in linha)
    assert linha.startswith("🧪 Ação bônus · Poção de Cura usada.")
    assert "2d4 + 2: " in linha and "Vida 5 → " in linha
