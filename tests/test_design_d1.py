"""Fase D1 do design: sistema de design (docs/ux/sistema-de-design.md) e os três bloqueadores:
sugestões da cena inteiras no celular, cada missão com o próprio objetivo na preparação, e um bloqueio
só (saga ou missão bloqueada nunca oferece Jogar), com o caminho visível até a Guilda.
O cartão do carrossel (Ir à Prova + Detalhes) está em tests/js/carrossel-carta.test.mjs."""

from pathlib import Path

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.factory import create_app
from app.mapas import travar_atos_pelo_rank
from app.saga_colmeia import COLMEIA
from app.sagas import CICATRIZ

RAIZ = Path(__file__).resolve().parent.parent
FICHA = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


def _js() -> str:
    return (RAIZ / "static" / "app.js").read_text(encoding="utf-8")


def _css() -> str:
    return (RAIZ / "static" / "ux.css").read_text(encoding="utf-8")


def _html() -> str:
    return (RAIZ / "static" / "index.html").read_text(encoding="utf-8")


def _secao_d1() -> str:
    return _css().split("Fase D1 — sistema de design")[1]


# --------------------------------------------------------------------------- mapa: um bloqueio só


def _mapa(*estados):
    return {"nos": [{"id": f"ato-{i}", "estado": e, "acao": {"tipo": "abrirAto", "id": f"r{i}"}, "requisito": ""}
                    for i, e in enumerate(estados, start=1)]}


def test_ato_travado_pelo_rank_vira_bloqueado_no_mapa():
    atos = [{"numero": 1, "liberada": False, "rankMinimo": "E", "faltam": ["fazer a Prova da Guilda"]},
            {"numero": 2, "liberada": True}]
    mapa = travar_atos_pelo_rank(_mapa("disponivel", "bloqueado"), atos)
    no1, no2 = mapa["nos"]
    assert no1["estado"] == "bloqueado" and no1["rotuloEstado"] == "Bloqueado"
    assert no1["acao"] == {"tipo": "detalhe", "id": "ato-1"}
    assert no1["requisito"] == "Rank E: falta fazer a Prova da Guilda"  # Fase 1d: guilda.rotulo_rank
    assert no2["estado"] == "bloqueado" and no2["acao"]["tipo"] == "abrirAto"  # nada muda no que já estava fechado


def test_ato_em_andamento_e_liberado_continuam_jogaveis():
    atos = [{"numero": 1, "liberada": False, "faltam": []}, {"numero": 2, "liberada": True}]
    mapa = travar_atos_pelo_rank(_mapa("atual", "disponivel"), atos)
    assert [n["estado"] for n in mapa["nos"]] == ["atual", "disponivel"]
    assert travar_atos_pelo_rank(None, atos) is None


@pytest.mark.guilda
@pytest.mark.asyncio
async def test_api_saga_bloqueada_sem_abrir_ato_no_mapa(tmp_path, monkeypatch):
    monkeypatch.setattr(guilda, "PROVA_DISPONIVEL", True)
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "d1_saga", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
        sagas = {s["id"]: s for s in (await client.get(f"/api/campanhas?personagemId={pid}", headers=h)).json()["sagas"]}
        colmeia = sagas[COLMEIA.id]
        assert colmeia["liberada"] is False
        ato1 = next(n for n in colmeia["mapa"]["nos"] if n["id"] == "ato-1")
        assert ato1["estado"] == "bloqueado" and ato1["acao"]["tipo"] != "abrirAto"
        assert "Prova da Guilda" in ato1["requisito"]
        assert not [n for n in colmeia["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "abrirAto"]
        # Saga livre (Cicatriz) continua com o Ato I aberto no mapa.
        livre = next(n for n in sagas[CICATRIZ.id]["mapa"]["nos"] if n["id"] == "ato-1")
        assert livre["estado"] == "disponivel" and livre["acao"]["tipo"] == "abrirAto"
        # O servidor continua sendo o juiz: tentar jogar o ato travado é recusado.
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "colmeia-ato-1"})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente", r.text
    app.state.store.close()


# --------------------------------------------------------------------------- tela


def test_preparacao_segue_o_cartao_a_vista():
    js = _js()
    catalogo = js.split("function renderizarCatalogoMissoes()")[1].split("function cartaCarrosselMissao")[0]
    muda = catalogo.split("aoMudar: (i) => {")[1].split("},")[0]
    assert "select.value = itens[i].m.id" in muda and "renderizarPreparacao()" in muda
    assert "!missoesEscolhaPeloJogador && itens[inicio]" not in catalogo
    prep = js.split("function renderizarPreparacao()")[1].split("\n}\n")[0]
    assert 'missao.liberada === false' in prep
    assert "iniciar.disabled = !cidadePersonagemId || bloqueada;" in prep
    assert "Escolhida para a preparação" not in js  # regra 7: não repetir o que a preparação já mostra


def test_bloqueado_nunca_oferece_jogar_nos_detalhes_da_saga():
    js = _js()
    assert "function atoJogavel(saga, ato)" in js
    saga = js.split("function cartaoSaga(")[1].split("async function criarMissao")[0]
    assert "botao: atoJogavel(saga, ato) ?" in saga
    assert 'travadoPeloRank ? "Bloqueado"' in saga
    assert saga.index("if (travadoPeloRank)") < saga.index('"Jogar o Ato "')
    # UX5-02 (R3): o cartão bloqueado não tem botão; o caminho até a Prova é um aviso único no topo da tela
    # (static/aventuras.js; eram três, um por seção, até a auditoria de 19/12).
    assert "desbloquear: caminhoParaDestravar(" not in js
    aventuras = Path("static/aventuras.js").read_text(encoding="utf-8")
    assert "avisoDaProva(" not in js and aventuras.count('"Faça a Prova da Guilda para liberar "') == 1


def test_faixa_da_guilda_no_hub_a_um_toque():
    html = _html()
    hub = html.split('<section id="hub"')[1].split('role="tablist"')[0]
    assert 'id="guilda-faixa"' in hub and "Guilda do Arremate" in hub
    assert 'id="guilda-ir"' in hub and 'id="hub-rank"' in hub and 'id="hub-reavaliar"' in hub
    js = _js()
    assert 'document.querySelector("#guilda-ir").addEventListener("click"' in js
    ir = js.split("async function irAGuilda()")[1].split("\n}\n")[0]
    # Fase 4.1: a Guilda abre em Aventuras, no cartão da Guilda (a aba Missão do herói saiu).
    assert 'irParaAventuras("guilda")' in ir and "missaoDaGuilda(missoesCatalogo)" in ir
    escolha = js.split("function missaoDaGuilda(lista)")[1].split("\n}\n")[0]
    assert "m.sugerida" in escolha and "m.contrato" in escolha and "m.liberada !== false" in escolha


def test_sugestoes_em_coluna_no_celular():
    d1 = _secao_d1()
    celular = d1.split("@media (max-width: 40rem) {\n  #jogo .atalhos")[1].split("\n}\n")[0]
    assert "flex-direction: column" in celular and "width: 100%" in celular
    assert "#jogo .atalhos:not([hidden]) {\n  flex-wrap: wrap; overflow: visible" in d1
    assert "mask-image: none" in d1  # sem a máscara que escondia a 3ª sugestão


def test_sistema_de_design_botoes_e_numeros():
    d1 = _secao_d1()
    # Os tokens moraram na seção D1 do ux.css até a Fase 3 (P), que os juntou na camada única do styles.css.
    assert "--botao-altura: var(--toque)" in (RAIZ / "static" / "styles.css").read_text(encoding="utf-8")
    assert "body, .gravura, #ficha-dialog { font-variant-numeric: lining-nums; }" in d1
    assert "#lobby .card-personagem p.ficha-arquetipo { font-family: var(--texto)" in d1
    assert "#lobby .carta-acoes > .carta-acao {" in d1 and "#lobby .carta-acoes > .carta-detalhes {" in d1
    carrossel = (RAIZ / "static" / "carrossel.js").read_text(encoding="utf-8")
    assert "Ver detalhes" not in carrossel and '"carta-detalhes" + (acao ? " link"' not in carrossel
    assert (RAIZ / "docs" / "ux" / "sistema-de-design.md").exists()
