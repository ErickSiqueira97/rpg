"""Sistema de eventos mínimo (docs/fases/fase-sistema-eventos.md): registro em data/eventos, janela em Brasília,
liga/desliga por RPG_EVENTOS (sem deploy), portal no catálogo da Guilda e o aviso no sininho do topo só com o
evento no ar (docs/fases/fase-eventos-sininho.md). Fora do ar, /api/aventuras e /api/topo saem idênticos aos de
antes do sistema."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

from app import eventos
from app.config import Settings, load_settings
from app.factory import create_app

RAIZ = Path(__file__).resolve().parents[1]
BRT = timezone(timedelta(hours=-3))
MISSAO = "caverna-dos-cogumelos-cantores"  # uma missão que já está no catálogo
TESTE = {"id": "teste-natal", "titulo": "Teste", "chamada": "Participe do evento de teste", "inicio": "2026-12-24",
         "fim": "2027-01-06", "missoes": [MISSAO], "portal": {"titulo": "Portal de Teste", "subtitulo": "Só no teste"}}


def _ts(dia: str, hora: str = "12:00") -> int:
    return int(datetime.fromisoformat(f"{dia}T{hora}").replace(tzinfo=BRT).timestamp())


def _cfg(valor: str) -> Settings:
    return Settings(eventos=valor)


@pytest.fixture
def com_teste(monkeypatch):
    """O registro com o evento de teste ao lado dos reais (o Grimdale ainda sem missão nesta fase)."""
    reais = dict(eventos.registro())
    monkeypatch.setattr(eventos, "registro", lambda: {**reais, TESTE["id"]: TESTE})


# ------------------------------------------------------------------ registro


def test_registro_real_valido_e_o_grimdale_esta_nele():
    reg = eventos.registro()
    assert "grimdale-natal" in reg
    for arquivo in sorted((RAIZ / "data" / "eventos").glob("*.json")):
        assert eventos.problemas(json.loads(arquivo.read_text(encoding="utf-8")), arquivo.name) == []
    g = reg["grimdale-natal"]
    assert g["titulo"] == "Grimdale" and g["chamada"] == "Participe do evento de Natal"
    assert g["inicio"] <= "2026-12-25" <= g["fim"]


def test_problemas_pega_campos_datas_e_id():
    assert any("falta o campo" in e for e in eventos.problemas({"id": "x"}))
    ruim = {**TESTE, "inicio": "2027-02-01", "fim": "2027-01-01"}
    assert any("inicio depois do fim" in e for e in eventos.problemas(ruim))
    assert any("AAAA-MM-DD" in e for e in eventos.problemas({**TESTE, "fim": "06/01/2027"}))
    assert any("nome do arquivo" in e for e in eventos.problemas(TESTE, "outro.json"))
    assert any("minúsculo" in e for e in eventos.problemas({**TESTE, "id": "Natal Grande"}))
    assert any("portal" in e for e in eventos.problemas({**TESTE, "portal": {}}))
    assert eventos.problemas(TESTE, "teste-natal.json") == []


def test_arquivo_ruim_fica_de_fora_sem_derrubar(tmp_path, monkeypatch):
    (tmp_path / "quebrado.json").write_text("{ não é json", encoding="utf-8")
    (tmp_path / "incompleto.json").write_text('{"id": "incompleto"}', encoding="utf-8")
    (tmp_path / "teste-natal.json").write_text(json.dumps(TESTE), encoding="utf-8")
    monkeypatch.setattr(eventos, "PASTA", tmp_path)
    eventos.registro.cache_clear()
    try:
        assert list(eventos.registro()) == ["teste-natal"]
    finally:
        eventos.registro.cache_clear()


def test_gitignore_deixa_o_registro_entrar_no_repositorio():
    # data/* é ignorado; sem a exceção, data/eventos nunca chegaria ao servidor.
    assert "!data/eventos/" in (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()


# ------------------------------------------------------------------ liga/desliga e janela


def test_rpg_eventos_vem_do_ambiente():
    assert load_settings({}).eventos == ""
    assert load_settings({"RPG_EVENTOS": " grimdale-natal "}).eventos == "grimdale-natal"


def test_ligados_le_ids_e_janela_trocada():
    assert eventos.ligados("") == {}
    assert eventos.ligados("a, b") == {"a": None, "b": None}
    assert eventos.ligados("Grimdale-Natal@2026-12-25..2027-01-10") == {"grimdale-natal": ("2026-12-25", "2027-01-10")}
    # Janela inválida: o evento fica desligado, a subida nunca cai.
    assert eventos.ligados("a@2027-01-10..2026-12-25,b@ontem..hoje,c") == {"c": None}


def test_no_ar_so_ligado_e_dentro_da_janela(com_teste):
    natal = _ts("2026-12-25")
    assert eventos.no_ar(_cfg(""), natal) == []  # desligado
    assert eventos.no_ar(_cfg("outro"), natal) == []  # ligado outro id
    assert [e["id"] for e in eventos.no_ar(_cfg("teste-natal"), natal)] == ["teste-natal"]
    # Bordas em horário de Brasília: 00:00 do início e 23:59 do fim estão no ar; um minuto fora, não.
    assert eventos.no_ar(_cfg("teste-natal"), _ts("2026-12-24", "00:00"))
    assert not eventos.no_ar(_cfg("teste-natal"), _ts("2026-12-23", "23:59"))
    assert eventos.no_ar(_cfg("teste-natal"), _ts("2027-01-06", "23:59"))
    assert not eventos.no_ar(_cfg("teste-natal"), _ts("2027-01-07", "00:00"))


def test_janela_trocada_pelo_ambiente_vale_no_lugar_da_do_arquivo(com_teste):
    cfg = _cfg("teste-natal@2027-01-01..2027-01-20")
    assert not eventos.no_ar(cfg, _ts("2026-12-25"))
    no_ar = eventos.no_ar(cfg, _ts("2027-01-15"))
    assert no_ar and no_ar[0]["fim"] == "2027-01-20"
    assert eventos.do_topo(cfg, _ts("2027-01-15"))["ate"] == "até 20/01"


def test_sem_missao_no_catalogo_nao_ha_portal(monkeypatch):
    # O Grimdale desta fase ainda não lista missão: ligado e na janela, continua fora do ar.
    if not eventos.registro()["grimdale-natal"]["missoes"]:
        assert eventos.no_ar(_cfg("grimdale-natal"), _ts("2026-12-25")) == []
    fantasma = {**TESTE, "missoes": ["missao-que-nao-existe"]}
    monkeypatch.setattr(eventos, "registro", lambda: {TESTE["id"]: fantasma})
    assert eventos.no_ar(_cfg("teste-natal"), _ts("2026-12-25")) == []


def test_portal_no_contrato_do_mapa(com_teste):
    guilda = eventos.da_guilda(_cfg("teste-natal"), _ts("2026-12-25"))
    portal = guilda["portal"]
    assert portal["tipo"] == "portal" and portal["id"] == "portal-teste-natal" and portal["evento"] == "teste-natal"
    assert portal["acao"] == {"tipo": "abrirMissao", "id": MISSAO}
    assert portal["estado"] == "disponivel" and "segredo" not in portal
    assert {"titulo", "subtitulo", "x", "y", "icone", "rotuloEstado", "requisito", "objetivos"} <= set(portal)
    assert guilda["missaoId"] == MISSAO and guilda["chamada"] == "Participe do evento de teste"


# ------------------------------------------------------------------ API


async def _payloads(settings: Settings, agora: int, tmp_path: Path) -> tuple[dict, dict, dict]:
    app = create_app(settings, now=lambda: agora)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "eventos_" + str(agora % 100000), "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Neve Clara", "origem": "Porto", "arquetipo": "Errante", "conceito": "andarilha",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        aventuras = (await client.get(f"/api/aventuras?personagemId={pid}", headers=h)).json()
        topo = (await client.get(f"/api/topo?personagemId={pid}", headers=h)).json()
        missoes = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()
    app.state.store.close()
    return aventuras, topo, missoes


def _base(tmp_path: Path, nome: str, eventos_env: str) -> Settings:
    return Settings(database_path=str(tmp_path / f"{nome}.sqlite"), fake=True, moderation="off", eventos=eventos_env)


async def test_api_com_evento_no_ar_tem_portal_e_chamada(tmp_path, com_teste):
    aventuras, topo, _ = await _payloads(_base(tmp_path, "no-ar", "teste-natal"), _ts("2026-12-25"), tmp_path)
    assert aventuras["evento"]["portal"]["acao"] == {"tipo": "abrirMissao", "id": MISSAO}
    from app.missions import CATALOG

    assert topo["evento"] == {"id": "teste-natal", "titulo": "Teste", "chamada": "Participe do evento de teste",
                              "sigla": "ES", "missaoId": MISSAO,
                              "missoes": [{"id": MISSAO, "titulo": CATALOG[MISSAO].title}],
                              "fim": "2027-01-06", "ate": "até 06/01"}
    # A lista do sininho (todos os eventos no ar) acompanha a chamada: é ela que o painel do sino mostra.
    assert topo["eventos"] == [topo["evento"]]
    # O portal também carrega a marca do evento.
    assert aventuras["evento"]["portal"]["sigla"] == "ES" and aventuras["evento"]["sigla"] == "ES"
    # A missão do evento é uma aventura normal do catálogo (o portal não a duplica nem a tira de lá).
    assert sum(1 for i in aventuras["itens"] if i["id"] == MISSAO) == 1


async def test_fora_do_ar_payload_identico_ao_de_hoje(tmp_path, com_teste):
    """Guarda: desligado, ligado fora da janela ou ligado sem missão, nada muda nas respostas."""
    natal, fevereiro = _ts("2026-12-25"), _ts("2027-02-10")
    for nome, env, agora in (("fora-da-janela", "teste-natal", fevereiro), ("outro-id", "nao-existe", natal),
                             ("grimdale-sem-missao", "grimdale-natal", natal)):
        if nome == "grimdale-sem-missao" and eventos.registro()["grimdale-natal"]["missoes"]:
            continue  # quando o Grimdale ganhar missão, o caso vira "no ar" e é coberto acima
        # A base é o mesmo instante com RPG_EVENTOS vazio (as rotinas do quadro mudam com o dia).
        base = await _payloads(_base(tmp_path, nome + "-base", ""), agora, tmp_path)
        assert "evento" not in base[0] and "evento" not in base[1]
        outro = await _payloads(_base(tmp_path, nome, env), agora, tmp_path)
        assert outro[0] == base[0], nome
        assert set(outro[1]) == set(base[1]), nome
        # As rotinas do quadro sorteiam pelo id do herói (um por app): o resto do /api/missoes é comparado inteiro.
        fixas = [[m for m in r["missoes"] if not m.get("rotina")] for r in (outro[2], base[2])]
        assert fixas[0] == fixas[1], nome


async def test_missao_do_evento_continua_jogavel_fora_do_evento(tmp_path, com_teste):
    # Fase beta: a missão fica no catálogo depois do evento; o portal é destaque, não trava.
    aventuras, _, missoes = await _payloads(_base(tmp_path, "depois", ""), _ts("2027-02-10"), tmp_path)
    assert any(i["id"] == MISSAO for i in aventuras["itens"])
    assert any(m["id"] == MISSAO for m in missoes["missoes"])


# ------------------------------------------------------------------ front


def test_front_evento_so_no_sininho_sem_faixa():
    """Desenho do Erick (21/12): a faixa do evento saiu da tela; quem avisa é o sininho do topo."""
    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    app_js = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
    mod = (RAIZ / "static" / "aventuras.js").read_text(encoding="utf-8")
    duelos_js = (RAIZ / "static" / "duelos.js").read_text(encoding="utf-8")
    ux = (RAIZ / "static" / "ux.css").read_text(encoding="utf-8")
    # Nenhuma faixa de evento em tela nenhuma.
    assert 'id="evento-chamada"' not in html and ".evento-chamada" not in ux
    # A lista de eventos mora no painel do sino, escondida até haver evento no ar.
    painel = html.split('<div class="avisos-painel">')[1].split("</details>")[0]
    assert 'id="avisos-eventos"' in painel and 'id="avisos-eventos-lista"' in painel
    assert 'class="avisos-eventos" aria-labelledby="avisos-eventos-titulo" hidden>' in painel
    # O sino é alimentado pelo servidor: o /api/topo manda a lista; o catálogo da Guilda, o evento em destaque.
    assert "if (topo) mostrarEvento(topo.eventos || []);" in app_js
    assert "window.rpgMostrarEvento(d.evento)" in mod
    # O topo da mesa (rpgTopoDaMesa) não mexe no sininho.
    aplicar = app_js.split("function aplicarTopo(t) {")[1].split("\n}\n")[0]
    assert "mostrarEvento" not in aplicar
    # Com evento no ar, o sino pulsa e o painel lista cada evento com o botão do portal.
    assert "com-evento" in app_js and ".avisos.com-evento .avisos-icone" in ux and "@keyframes sino-pulsa" in ux
    assert "window.rpgEventosNoAr" in duelos_js and '"Entrar no portal"' in duelos_js
    assert "window.rpgRenderizarSino = renderizarSino;" in duelos_js
