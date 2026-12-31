"""Fase 0 (Plano Master, 19/12) — hotfix A1: o termo de conduta não trava mais a mesa.

Playtest de 19/12: depois do deploy do #287 (versão nova do termo), quem já estava com o jogo aberto
caía no 403 "termo" em toda ação, com o aviso só em texto. O servidor continua o juiz: recusa com o
código ``termo`` e a mensagem; o aceite vale na hora, para a mesma sessão (mesmo token), e a ação
recusada passa ao ser reenviada. O cliente (static/app.js ``api()``) abre o modal com esse código.
"""

import re
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.missions import STARTER

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
RAIZ = Path(__file__).resolve().parent.parent / "static"


@pytest.mark.termo
@pytest.mark.asyncio
async def test_a1_versao_nova_no_meio_da_sessao_recusa_com_codigo_e_aceite_destrava_a_mesma_acao(tmp_path, monkeypatch):
    from app import termo_conduta

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        conta = (await client.post("/api/cadastro", json={"usuario": "jogavaontem", "senha": "segredo", "termo": True})).json()
        h = {"Authorization": f"Bearer {conta['token']}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ATTRS}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": STARTER.id})).json()
        assert (await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})).status_code == 200

        # O deploy sobe a versão do termo com a sessão aberta (o jogador não passa pelo login de novo).
        monkeypatch.setattr(termo_conduta, "VERSAO", "2099-01-01")
        acao = {"texto": "Olho em volta do cais.", "idTurno": "a1-teste"}
        recusa = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json=acao)
        assert recusa.status_code == 403
        assert recusa.json() == {"codigo": "termo", "mensagem": "Aceite o termo de conduta para jogar."}
        # O cliente busca o texto em vigor para o modal (rota pública) e vê a pendência na conta.
        termo = (await client.get("/api/termo")).json()
        assert termo["versao"] == "2099-01-01" and termo["texto"]
        assert (await client.get("/api/eu", headers=h)).json()["termo"]["pendente"] is True

        aceito = await client.post("/api/eu/termo", headers=h, json={"versao": termo["versao"]})
        assert aceito.status_code == 200 and aceito.json()["termo"]["pendente"] is False
        # Mesma sessão, mesmo token, a mesma ação: passa.
        liberada = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json=acao)
        assert liberada.status_code == 200


def test_a1_cliente_abre_o_modal_no_codigo_termo_e_repete_a_acao():
    app = (RAIZ / "app.js").read_text(encoding="utf-8")
    inicio = app.index("async function api(")
    api = app[inicio:app.index("\n}\n", inicio)]
    # A recusa pelo termo abre o modal e, aceito, repete a mesma requisição uma vez só.
    assert 'response.status === 403 && data.codigo === "termo" && !repetida' in api
    assert "await exigirTermo()" in api and "return api(path, outra, true)" in api
    # Um modal só para várias recusas juntas; recusado, fica o aviso com o botão de aceite.
    assert "rpgTermo.pedir(termo, api, { adiar: true })" in app
    assert "window.rpgTermo.aviso(() => exigirTermo())" in app


def test_a1_todo_aviso_de_bloqueio_tem_o_botao_de_aceite():
    acao = (RAIZ / "acao.js").read_text(encoding="utf-8")
    assert 'resultado.codigo === "termo"' in acao and '"Ler e aceitar o termo"' in acao
    termo = (RAIZ / "termo.js").read_text(encoding="utf-8")
    assert '"Agora não"' in termo and '"Ler e aceitar o termo"' in termo
    assert "window.rpgTermo = { mostrar, pedir, aviso, tirarAviso }" in termo
    # O turno recusado devolve o código para o aviso da ação, em vez de só o texto.
    app = (RAIZ / "app.js").read_text(encoding="utf-8")
    assert "return { ok: false, mensagem, codigo };" in app


def test_cadastro_termo_e_link_de_texto_na_linha_do_aceite():
    """QA de 23/12: "termo de conduta" no cadastro é link de texto na linha do aceite, não um botão com caixa."""
    html = Path("static/index.html").read_text(encoding="utf-8")
    assert re.search(r'<span>Li e aceito o <button type="button" id="ver-termo"[^>]*>termo de conduta</button></span></label>', html)
    css = Path("static/gravura.css").read_text(encoding="utf-8")
    regra = re.search(r"#auth-form #ver-termo \{([^}]*)\}", css).group(1)
    for trecho in ("display: inline;", "min-height: 0;", "margin: 0;", "padding: 0;", "border: 0;", "background: none;", "color: var(--carmim);"):
        assert trecho in regra, trecho
