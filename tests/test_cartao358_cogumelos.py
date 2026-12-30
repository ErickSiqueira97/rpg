"""Cartão 358 (Bambu, 30/12; reteste do trio QA 17:37, pós-#755): na Caverna dos Cogumelos Cantores a narração entra
na câmara da gruta, mas o objetivo "Seguir o canto até a gruta ao pé do morro" fica 0/1 para sempre.

Fase: docs/fases/fase-cartao358-cogumelos.md. Sem rede e sem IA: a API com o narrador roteirizado."""

from __future__ import annotations

import json

import httpx
import pytest
import yaml

from app import dados_missoes
from app.config import Settings
from app.engine import passo_da_cena, rng
from app.factory import create_app
from app.mapas import destino_declarado, pontos_da_missao
from app.missions import CATALOG
from app.story import initial_world
from scripts.gerador import entrada, portao
from tests.test_geada_conclusao import NarradorRoteirizado, _heroi, _p

MISSAO = "caverna-dos-cogumelos-cantores"
CAMARA = "Primeira câmara da gruta"


def _passos(marca: bool):
    estado = {"local": CAMARA, **({"marcos": {"bocaDaGruta": True}} if marca else {})}
    return [
        # A abertura (o prompt dela traz a missão inteira, com o "canto"): a cena começa na ponte de Brejo Claro.
        ("abra a miss", None, {"local": "Brejo Claro"}, "Nena Junco espera na ponte das palafitas, de lampião aceso."),
        ("canto", None, estado, "Você segue o canto e entra na primeira câmara: cogumelos enormes brilham e cantam."),
        ("examino", _p("investigacao", "intelecto"), {"pistas": ["Lama roxa e brilhante na beira do lago."]},
         "Entre os cogumelos, você acha lama roxa e brilhante."),
    ]


async def _jogar(tmp_path, usuario, marca, textos):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(_passos(marca))
    mundos = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Alexandrina", "origem": "Porto", "arquetipo": "Errante", "conceito": "andarilha do brejo",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": MISSAO})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
            assert r.status_code == 200, r.text
            return r.json()

        mundo = (await agir({"abertura": True}))["mundo"]
        for texto in textos:
            if texto is None:  # o botão do mapa: "seguir" até o próximo ponto
                texto = next(n["acao"]["texto"] for n in mundo["mapa"]["nos"]
                             if (n.get("acao") or {}).get("tipo") == "seguir")
            mundo = (await agir(texto))["mundo"]
            mundos.append(mundo)
    app.state.store.close()
    return mundos


@pytest.mark.asyncio
@pytest.mark.parametrize("marca", [False, True])
@pytest.mark.parametrize("textos", [
    [None],  # o botão do mapa
    ["Sigo o canto até a gruta ao pé do morro e entro na primeira câmara."],  # a frase livre
], ids=["botao", "frase"])
async def test_chegar_a_camara_cumpre_seguir_o_canto(tmp_path, d20, marca, textos):
    """O caso exato: a narração entra na câmara e "Seguir o canto" fica 0/1. Na main d080027c as 4 variantes reprovam:
    o botão do mapa nem move o herói (nenhum ponto da Caverna tinha chave) e o crédito ``local_alcancado`` não era
    lido (o narrador que manda o marco é recusado: chegar não é teste)."""
    mundo = (await _jogar(tmp_path, f"bambu358{int(marca)}{len(textos[0] or '')}", marca, textos))[-1]
    assert mundo["local"] == CAMARA
    assert mundo["progressoConclusao"]["bocaDaGruta"] is True


PASSOS_INTEIROS = [
    ("abra a miss", None, {"local": "Brejo Claro"}, "Nena Junco espera na ponte das palafitas, de lampião aceso."),
    ("seguir o canto", None, {}, "Você segue o canto e entra na primeira câmara: cogumelos enormes brilham e cantam."),
    ("golpe direto", {"tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio"}, {},
     "Você rompe a fila de esporos-zumbi a golpes."),
    ("convencer os aldeões", None, {}, "Você chega à beira do lago luminoso; os aldeões ouvem, sentados."),
    ("canto junto", None, {}, "Você senta com os aldeões e canta junto."),
    ("convenço", _p("persuasao", "essencia"), {}, "Os aldeões se levantam devagar e aceitam sair."),
    ("botas", _p("percepcao", "percepcao"), {}, "As botas de Ivo brilham de lama roxa."),
    ("bancada", _p("investigacao", "intelecto"), {}, "No fundo da bancada há raízes brancas cortadas."),
    ("enfrentar ou acalmar", None, {}, "Na ilha do lago, a Madre Esporácia canta mais alto."),
    ("última nota", _p("atuacao", "essencia"), {}, "A Madre se cala e escuta a última nota da cantiga."),
    ("decido", None, {}, "A Madre baixa o canto, e a raiz volta a pulsar devagar."),
]


@pytest.fixture
def d20(monkeypatch):
    """Como o d20_em_15 da Geada, mas o valor muda no meio do jogo: a Madre só se acalma com 20 natural (regra do
    chefe) e, na luta, derruba a heroína de nível 1 antes de cair."""
    valor = {"d20": 15}
    original = rng._Gerador.randint

    def fixo(self, a, b):
        original(self, a, b)
        v = valor["d20"] if (a, b) == (1, 20) else b
        registro = rng._REGISTRO.get()
        if registro:
            registro[-1]["valor"] = v
        return v

    monkeypatch.setattr(rng._Gerador, "randint", fixo)
    return valor


@pytest.mark.asyncio
async def test_a_caverna_joga_da_ponte_ate_as_recompensas(tmp_path, d20):
    """A missão inteira pelos botões do mapa e por frases livres, sem o narrador mandar marco nenhum: cada passo dá
    baixa no motor e a decisão conclui e paga. Na main, trava no primeiro botão (o herói fica em Brejo Claro)."""
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(PASSOS_INTEIROS)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "bambu358f", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Alexandrina", "origem": "Porto", "arquetipo": "Errante", "conceito": "andarilha do brejo",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": MISSAO})).json()
        url = f"/api/sagas/{saga['id']}/turnos"

        async def agir(corpo):
            r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
            assert r.status_code == 200, r.text
            return r.json()["mundo"]

        def seguir(mundo):
            return next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "seguir")

        def feitos(mundo):
            return [k for k, v in mundo["progressoConclusao"].items() if v]

        mundo = await agir({"abertura": True})
        assert mundo["local"] == "Brejo Claro" and feitos(mundo) == []
        mundo = await agir(seguir(mundo))
        assert mundo["local"] == CAMARA and feitos(mundo) == ["bocaDaGruta"]
        mundo = await agir("ataco golpe direto")  # o passo da cena agora é o dos esporos (cartão 345)
        assert feitos(mundo) == ["bocaDaGruta", "esporosDaEntrada"]
        mundo = await agir(seguir(mundo))
        assert mundo["local"] == "Beira do lago luminoso" and len(feitos(mundo)) == 2  # chegar não convence ninguém
        mundo = await agir("Sento com os aldeões, canto junto e ouço a melodia até o fim.")
        mundo = await agir("Convenço os aldeões a sair da gruta comigo.")
        assert mundo["progressoConclusao"]["aldeoesEncantados"] is True
        mundo = await agir("Observo as botas de Ivo.")
        mundo = await agir("Examino a bancada de Ivo.")
        assert mundo["progressoConclusao"]["notaCerta"] is True
        mundo = await agir(seguir(mundo))
        assert mundo["local"] == "Ilha do lago" and len(feitos(mundo)) == 4
        d20["d20"] = 20
        mundo = await agir("Canto a última nota da cantiga para acalmar a Madre Esporácia.")
        assert mundo["progressoConclusao"]["madreSuperada"] is True
        botao = next(o["texto"] for o in mundo["decisaoFinal"]["opcoes"] if "fungo" in o["texto"])
        mundo = await agir(botao)
        assert mundo["objetivoStatus"] == "concluida" and mundo["xpPago"] is True
        assert len(feitos(mundo)) == 6
        ganhos = json.dumps(mundo.get("ganhosDaConclusao"), ensure_ascii=False)
        assert "Runas" in ganhos and "Ampola de Seiva Cantora" in ganhos
    app.state.store.close()


# --------------------------------------------------------------- motor puro: todas as missões com o crédito


def _missoes_com(credito: str) -> list[tuple[str, str]]:
    return [(mid, marco) for mid in sorted(CATALOG) for marco, molde in dados_missoes.marcos_do_molde(mid).items()
            if molde.get("credito") == credito]


@pytest.mark.parametrize("missao,marco", _missoes_com(passo_da_cena.LOCAL_ALCANCADO))
def test_todo_marco_local_alcancado_credita_na_chegada_e_o_mapa_leva_ate_la(missao, marco):
    """A máquina de missão (diretiva do Erick, 30/12): toda missão importada com ``local_alcancado`` chega saudável.
    O botão do mapa leva ao ponto do marco e chegar lá dá baixa; antes de chegar, e na abertura, não."""
    world = initial_world(_heroi(), CATALOG[missao])
    ponto = next(p for p in pontos_da_missao(missao) if p["id"] == f"obj-{marco}")
    assert destino_declarado(world, f"Sigo para {ponto['nome']}.")["nomes"] == ponto["nomes"]
    aceito: dict = {}
    passo_da_cena.credita_chegada(world, "", aceito, False)
    assert aceito == {}  # ainda na entrada
    passo_da_cena.credita_chegada(world, ponto["nome"], aceito, True)
    assert aceito == {}  # a abertura não cumpre passo
    passo_da_cena.credita_chegada(world, ponto["nome"], aceito, False)
    assert aceito == {marco: True}


def test_dois_marcos_no_mesmo_lugar_so_o_da_chegada_credita():
    """Na primeira câmara moram a origem do canto (chegada) e os esporos (teste do motor): chegar cumpre só o primeiro."""
    world = initial_world(_heroi(), CATALOG[MISSAO])
    aceito: dict = {}
    passo_da_cena.credita_chegada(world, CAMARA, aceito, False)
    assert aceito == {"bocaDaGruta": True}
    world["progressoConclusao"]["bocaDaGruta"] = True
    aceito = {}
    passo_da_cena.credita_chegada(world, CAMARA, aceito, False)
    assert aceito == {}
    assert passo_da_cena.passo_aqui({**world, "local": CAMARA})["id"] == "esporosDaEntrada"


def test_dois_lugares_citados_seguem_com_a_narracao():
    """Guarda: os pontos irmãos (mesmo nome) contam como um lugar só, mas citar dois lugares diferentes não move."""
    world = initial_world(_heroi(), CATALOG[MISSAO])
    assert destino_declarado(world, "Vou até a beira do lago luminoso.")["nome"] == "Beira do lago luminoso"
    assert destino_declarado(world, "Vou até a ilha do lago.")["nome"] == "Ilha do lago"
    assert destino_declarado(world, "Vou da primeira câmara até a ilha.") is None


# --------------------------------------------------------------- a máquina de missão: a mesma trava não nasce de novo


@pytest.mark.parametrize("missao", sorted({mid for mid, _ in _missoes_com(passo_da_cena.LOCAL_ALCANCADO)}))
def test_importador_e_portao_aceitam_as_missoes_de_chegada_do_repositorio(missao):
    with open(f"scripts/gerador/entradas/{missao}.yaml", encoding="utf-8") as f:
        e = yaml.safe_load(f)
    erros: list[str] = []
    entrada._nevoa(e, e["marcos"], erros)
    assert erros == []
    with open(f"data/missoes/{missao}.json", encoding="utf-8") as f, \
            open(f"data/mapas/missao-{missao}.json", encoding="utf-8") as g:
        assert portao.marcos_alcancaveis(json.load(f), json.load(g)) == []


@pytest.mark.parametrize("lugar", ["Poço seco", "Boca da mina"])
def test_importador_e_portao_recusam_chegada_num_ponto_sem_nome_proprio(lugar):
    """O que o Labirinto e as Minas tinham antes deste cartão: o lugar da chegada cabe no da partida."""
    with open("scripts/gerador/entradas/labirinto-dos-espelhos-quebrados.yaml", encoding="utf-8") as f:
        e = yaml.safe_load(f)
    e["mapa_entrada"]["titulo"] = "Boca da mina" if lugar == "Boca da mina" else "Poço seco da praça"
    e["marcos"][0]["lugar"] = lugar
    erros: list[str] = []
    entrada._nevoa(e, e["marcos"], erros)
    assert any("não tem palavra só dele no mapa" in x for x in erros), erros
    with open("data/missoes/labirinto-dos-espelhos-quebrados.json", encoding="utf-8") as f, \
            open("data/mapas/missao-labirinto-dos-espelhos-quebrados.json", encoding="utf-8") as g:
        missao, mapa = json.load(f), json.load(g)
    mapa["entrada"]["titulo"] = e["mapa_entrada"]["titulo"]
    mapa["objetivos"][0]["subtitulo"] = lugar
    defeitos = portao.marcos_alcancaveis(missao, mapa)
    assert [d.onde for d in defeitos] == ["marco entradaDoLabirinto"] and "sem nome próprio" in defeitos[0].motivo
