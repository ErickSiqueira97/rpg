"""Voz do narrador, Fase 0 (docs/voz-do-narrador.md): a voz do aparelho lê a narração.

O servidor só guarda a escolha (ligada, voz, velocidade e tom) nas preferências da conta; a fala é toda do
navegador. O módulo static/voz.js fica fora da primeira tela e o turno nunca depende dele."""

import re
from pathlib import Path

import pytest

from app.rotas_comum import validar_voz
from tests.test_feedback_jogadores import _cliente, _entrar

STATIC = Path(__file__).resolve().parent.parent / "static"
PADRAO = {"ligada": False, "voz": "", "velocidade": 1.0, "tom": 1.0}


def test_validar_voz():
    assert validar_voz({"ligada": True, "voz": " Luciana ", "velocidade": 1.2, "tom": 0.9}) == {
        "ligada": True, "voz": "Luciana", "velocidade": 1.2, "tom": 0.9}
    assert validar_voz({"ligada": True}) == {**PADRAO, "ligada": True}
    for ruim in (None, "sim", {"ligada": "sim"}, {"velocidade": 2}, {"velocidade": 0.5}, {"tom": 1.6},
                 {"tom": True}, {"voz": 3}, {"voz": "x" * 121}, {"outra": 1}):
        assert validar_voz(ruim) is None, ruim


@pytest.mark.asyncio
async def test_voz_fica_no_perfil(tmp_path):
    app, client = await _cliente(tmp_path)
    async with client:
        headers = await _entrar(client)
        assert (await client.get("/api/eu", headers=headers)).json()["preferencias"]["voz"] == PADRAO
        voz = {"ligada": True, "voz": "Google português do Brasil", "velocidade": 1.1, "tom": 0.8}
        salvo = await client.post("/api/eu/preferencias", headers=headers, json={"voz": voz})
        assert salvo.status_code == 200 and salvo.json()["voz"] == voz
        login = await client.post("/api/entrar", json={"usuario": "lia", "senha": "segredo"})
        assert login.json()["jogador"]["preferencias"]["voz"] == voz
        # Outras preferências não mexem na voz.
        outra = await client.post("/api/eu/preferencias", headers=headers, json={"somMudo": True})
        assert outra.json()["voz"] == voz
        for ruim in ({"ligada": "sim"}, {"velocidade": 3}, {"tom": -1}, {"hack": True}, "ligada"):
            assert (await client.post("/api/eu/preferencias", headers=headers, json={"voz": ruim})).status_code == 400, ruim
    app.state.store.close()


def test_voz_fora_da_primeira_tela():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "voz.js" not in html
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    # Só por import() dinâmico, quando a voz liga ou os ajustes abrem.
    assert re.search(r'import\("/static/voz\.js\?v=\d+"\)', app_js)


def test_controles_da_voz_na_tela():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    for id_ in ("voz-alternar", "voz-faixa", "voz-pausar", "voz-parar", "voz-ajustes", "voz-escolha",
                "voz-velocidade", "voz-tom", "voz-exemplo", "voz-sem-pt"):
        assert f'id="{id_}"' in html, id_
    # Começa escondido e desligado: o app só mostra o botão se o navegador fala.
    assert re.search(r'id="voz-alternar"[^>]*aria-pressed="false"[^>]*hidden', html)
    assert re.search(r'id="voz-faixa"[^>]*hidden', html)
    assert 'min="0.8" max="1.3"' in html


def test_turno_chama_a_voz_sem_esperar_por_ela():
    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    leitura = app_js.split("async function lerEventos")[1].split("\n}\n")[0]
    assert 'voz("rascunho", atual.textContent)' in leitura
    assert 'voz("final",' in leitura
    assert leitura.count('voz("parar")') >= 2  # narrador recomeça e erro
    # A voz nunca é aguardada: o turno não trava por causa dela.
    assert "await voz" not in app_js and "await carregarVoz" not in app_js
    envio = app_js.split("async function enviarTurno")[1].split("\n}\n")[0]
    assert 'voz("parar")' in envio
