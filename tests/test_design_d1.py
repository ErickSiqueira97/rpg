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


def _aventuras() -> str:
    return (RAIZ / "static" / "aventuras.js").read_text(encoding="utf-8")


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
        # Portão do jogador novo: antes da primeira missão, o requisito é a primeira missão (depois, a Prova).
        assert "concluir a primeira missão" in ato1["requisito"]
        assert not [n for n in colmeia["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "abrirAto"]
        # Saga de trava None (Cicatriz) também fecha pro herói sob o portão, sem "Jogar" no mapa.
        livre = next(n for n in sagas[CICATRIZ.id]["mapa"]["nos"] if n["id"] == "ato-1")
        assert livre["estado"] == "bloqueado" and (livre.get("acao") or {}).get("tipo") != "abrirAto"
        # O servidor continua sendo o juiz: tentar jogar o ato travado é recusado.
        r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "colmeia-ato-1"})
        assert r.status_code == 409 and r.json()["codigo"] == "rank_insuficiente", r.text
        # Com rank (passou na Prova), a Cicatriz volta a ter o Ato I aberto no mapa.
        store = app.state.store
        ficha = store.get_character(store.user_by_username("d1_saga").id, pid)
        ficha.sheet = {**(ficha.sheet or {}), "guilda": {**((ficha.sheet or {}).get("guilda") or {}), "rank": "E"}}
        store.update_character_sheet(ficha)
        sagas = {s["id"]: s for s in (await client.get(f"/api/campanhas?personagemId={pid}", headers=h)).json()["sagas"]}
        livre = next(n for n in sagas[CICATRIZ.id]["mapa"]["nos"] if n["id"] == "ato-1")
        assert livre["estado"] == "disponivel" and livre["acao"]["tipo"] == "abrirAto"
    app.state.store.close()


# --------------------------------------------------------------------------- tela


def test_preparacao_segue_o_cartao_a_vista():
    # Aventuras por rank (20/12): não há mais uma missão "escolhida" à parte. O detalhe abre numa janela por cima da lista
    # (correção do Erick, 20/12), com os dados do mesmo item do cartão tocado, e o bloqueado não ganha o botão de começar.
    mod = _aventuras()
    abrir = mod.split("async function abrirDetalhe(id) {")[1].split("\n}\n")[0]
    # O item é o da visão atual; depois da espera do mapa da campanha ele é lido de novo (a visão pode ter mudado).
    assert "let item = itemDaVista(id);" in abrir and "    item = itemDaVista(id);\n" in abrir
    assert "preencherJanela(item, vistaAtual());" in abrir and "showModal()" in abrir
    assert 'const itemDaVista = (id) => daVista(vistaAtual(), conteudos()).find((x) => x.id === id && x.status !== "bloqueada") || null;' in mod
    assert "const d = detalhe(item, vista);" in mod.split("function preencherJanela(item, vista) {")[1].split("\n}\n")[0]
    acao = mod.split("function blocoDaAcao(item, vista) {")[1].split("\n}\n")[0]
    assert 'item.status !== "bloqueada" && item.iniciar && comHeroi' in acao and "() => iniciar(item.iniciar, principal, item.campanhaSolo)" in acao
    assert "liberada: m.liberada !== false" in mod and 'if (!item.liberada) return "bloqueada";' in mod
    assert "Escolhida para a preparação" not in _js() + mod  # regra 7: não repetir o que o detalhe já mostra


def test_bloqueado_nunca_oferece_jogar_nos_detalhes_da_saga():
    mod = _aventuras()
    # O ato da vez travado pelo rank bloqueia a saga inteira: sem Iniciar nem Abrir mesa no detalhe.
    saga = mod.split("function daSaga(s) {")[1].split("\n}\n")[0]
    assert "const travado = Boolean(proximo && proximo.liberada === false);" in saga
    assert "liberada: s.liberada !== false && !travado" in saga and "faltam: (travado ? proximo.faltam : s.faltam)" in saga
    acao = mod.split("function blocoDaAcao(item, vista) {")[1].split("\n}\n")[0]
    assert acao.count('item.status !== "bloqueada"') == 1 and "item.mesa && item.liberada" in acao
    # UX5-02 (R3): o cartão bloqueado não tem botão. O banner da Prova no topo saiu na emenda do portão (decisão do
    # Erick, 20/12/2026 19:04): com a régua única, o cadeado e a sequência mostram o caminho; nenhum banner do
    # modelo antigo convive com o portão.
    assert "desbloquear: null" in mod and "caminhoParaDestravar(" not in _js() + mod
    for superficie in (_js(), mod, Path("static/index.html").read_text(encoding="utf-8"),
                       Path("static/ux.css").read_text(encoding="utf-8")):
        assert "avisoDaProva" not in superficie and "aviso-prova" not in superficie
        assert "Faça a Prova da Guilda para liberar" not in superficie


def test_guilda_sem_faixa_no_heroi_e_botoes_fora_de_aventuras():
    html = _html()
    hub = html.split('<section id="hub"')[1].split('role="tablist"')[0]
    # Ordem do Erick (21/12, 19:59): a faixa da Guilda saiu INTEIRA da tela do herói ("aquela notificação encima"),
    # sem contêiner vazio.
    for velho in ("guilda-faixa", "guilda-ir", "hub-rank", "hub-reavaliar", "hub-liga", "hub-achado", "hub-achados"):
        assert f'id="{velho}"' not in html, velho
    assert "Prova" not in hub and "Livro dos Achados" not in hub and "reavaliação" not in hub
    # Decisão do Erick (21/12, 22:04): os botões que o #368 pôs no topo de Aventuras saem — a tela abre direto
    # nas vistas e nos ranks, sem cartão e sem botão "Fazer a Prova" em lugar nenhum do HTML.
    for fora in ("aventuras-proximo", "aventuras-prova", "aventuras-liga", "aventuras-reavaliar"):
        assert f'id="{fora}"' not in html, fora
    assert ">Fazer a Prova</button>" not in html and ">Pedir reavaliação</button>" not in html
    aventuras = html.split('id="tela-aventuras"')[1]
    assert aventuras.index('id="aventuras-vistas"') < aventuras.index('id="aventuras-ranks"')
    # Zero redundância: o Livro dos Achados segue com a entrada de cada rank, uma só.
    assert html.count(">Livro dos Achados</button>") == 1
    js = _js()
    assert "atualizarProximoPasso" not in js and "#aventuras-prova" not in js and "#aventuras-reavaliar" not in js
    ir = js.split("async function irAGuilda()")[1].split("\n}\n")[0]
    # Aventuras por rank (20/12): a Guilda abre em Aventuras, já no rank e no detalhe da Prova ou do primeiro contrato livre.
    assert "irParaAventuras();" in ir and "(await painelAventuras()).abrirGuilda();" in ir
    escolha = _aventuras().split("export async function abrirGuilda() {")[1].split("\n}\n")[0]
    assert "m.sugerida" in escolha and "m.contrato" in escolha and "m.liberada !== false" in escolha
    # Recruta e reavaliação moram na aba Rankings (a mesma decisão): o progresso da liga em Minha posição
    # (Fragmentos x/y) e o bloco da Guilda com o botão, pelas pontes do app.js. A pílula saiu de rankings-entrada.
    assert "window.rpgGuildaDoHeroi" in js and "window.rpgPedirReavaliacao" in js
    rk = (Path("static") / "rankings.js").read_text(encoding="utf-8")
    assert "export function blocoGuilda()" in rk and '"Pedir reavaliação"' in rk
    assert 'liga.fragmentos + "/" + liga.fragmentosPorDivisao' in rk
    entrada = (Path("static") / "rankings-entrada.js").read_text(encoding="utf-8")
    assert "aventuras-liga" not in entrada and "atualizarPilula" not in entrada and "rpgProximoPasso" not in entrada


def test_sugestoes_em_coluna_no_celular():
    d1 = _secao_d1()
    celular = d1.split("@media (max-width: 40rem) {\n  :is(#jogo, #grupo-partida, #torre) .atalhos")[1].split("\n}\n")[0]
    assert "flex-direction: column" in celular and "width: 100%" in celular
    assert ":is(#jogo, #grupo-partida, #torre) .atalhos:not([hidden]) {\n  flex-wrap: wrap; overflow: visible" in d1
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
