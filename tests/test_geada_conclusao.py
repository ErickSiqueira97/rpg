"""A Longa Geada conclui, na ordem e sem spoiler (bateria do Bambu, 23/12, conta de teste; cartão 112).

Três defeitos:

1. A decisão final falhou 4 vezes e a missão não concluiu nem pagou. Duas causas em série:
   a. o marco "travessiaEscolhida" credita por "escolha_resolvida" (molde), mas o motor nunca ligou a escolha ao marco:
      a escolha era feita e o marco seguia pendente, o desfecho nunca abria (e o fim liberado também não, porque o
      marco não ficava "impossível");
   b. a decisão que casava o eco da missão ("devolvo o lume") derrubava o turno com KeyError em app/ganchos.py
      (eco sem "proximo"), depois da narração: o jogador via a narração falhar a cada tentativa.
2. A abertura oferecia a escolha da travessia (passo 2) e a rota da encosta feria o chefe já ali ("Rimo-Pardo vai
   chegar à luta com 1 PV a menos"): o chefe entrava em cena antes da hora e machucado.
3. Objetivo, painel e Diário entregavam o altar, o cervo e o Lume de Degelo desde o começo.

Sem rede e sem IA: o motor puro e um ponta a ponta pela API com um narrador roteirizado (molde das rotinas e do
Farol)."""

from __future__ import annotations

import json

import httpx
import pytest

from app import escolhas, ganchos
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import rng
from app.engine.npcs import marco_bloqueado
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app.mapas import mapa_da_missao, objetivo_do_marco
from app.missions import CATALOG
from app.pontos import objetivos_da_historia
from app.story import Character, initial_world

MISSAO = "longa-geada-de-vau-das-candeias"
ROTEIRO = CATALOG[MISSAO]
ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
SEM_TESTE = {"tipo": "nenhum", "intencao": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio"}
# O que o herói só descobre em cena: o chefe (nome e o que ele é), o altar e o Lume.
SPOILERS = ("rimo-pardo", "rimo pardo", "cervo", "altar", "lume")


def _p(pericia, atributo):
    return {"tipo": "pericia", "atributo": atributo, "pericia": pericia, "dificuldade": "medio"}


def _heroi():
    return Character("c", "u", "Luna Bambu", "Porto", "cacador", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _mundo():
    return initial_world(_heroi(), ROTEIRO)


def _chefe(mundo):
    return next(e for e in mundo["inimigos"] if e.get("final"))


def _sem_spoiler(textos, onde):
    for texto in textos:
        baixo = str(texto or "").lower()
        for termo in SPOILERS:
            assert termo not in baixo, f"spoiler {termo!r} em {onde}: {texto!r}"


# --------------------------------------------------------------- defeito 1: a escolha cumpre o marco; o eco não derruba


def test_a_escolha_cumpre_o_marco_da_travessia():
    mundo = _mundo()
    mundo["progressoConclusao"]["matilhaRepelida"] = True
    linhas = escolhas.registrar(mundo, "Cruzo o lago gelado pelo meio.")
    assert linhas[0].startswith("⚖️ Escolha feita")
    assert mundo["progressoConclusao"]["travessiaEscolhida"] is True
    assert "travessiaEscolhida" in [m["id"] for m in mundo["marcosOrdem"]]


def test_so_a_escolha_cumpre_o_marco_da_travessia():
    """Chegar ao campo de neve com um teste vencido fechava o marco por fora e a escolha nunca era oferecida."""
    mundo = _mundo()
    assert marco_bloqueado(mundo, "travessiaEscolhida") is True
    assert marco_bloqueado(mundo, "gargantaVencida") is False


def test_decisao_que_casa_o_eco_sem_proximo_nao_derruba_a_conclusao():
    """O eco da Longa Geada não aponta sequência (o importador omite "proximo"): antes, KeyError."""
    mundo = _mundo()
    mundo.update({"objetivoStatus": "concluida"})
    mundo["progressoConclusao"]["destinoDoInverno"] = "Devolvo o Lume de Degelo ao altar."
    ficha = ganchos.registrar_eco({}, mundo)
    eco = ficha[ganchos.CAMPO_ECOS]["eco-lume-devolvido"]
    assert eco["para"] is None and eco["narrador"].startswith("Eco: em Vau das Candeias")
    publico = ganchos.publico(mundo)
    assert publico["frase"].startswith("Gerlo Cardo agora sobe a serra") and publico["proximo"] is None


# --------------------------------------------------------------- defeito 2: a ordem das cenas vale; o chefe intacto


def test_a_escolha_nao_abre_na_abertura_e_sim_no_passo_dela():
    mundo = _mundo()
    assert escolhas.aberta(mundo) is None
    assert escolhas.registrar(mundo, "", abertura=True) == []
    assert escolhas.registrar(mundo, "Subo pela encosta longa.") == []  # antes da matilha, a encosta não existe
    assert not escolhas.feita(mundo) and _chefe(mundo)["vida"] == _chefe(mundo)["vidaMax"]
    mundo["progressoConclusao"]["matilhaRepelida"] = True
    assert escolhas.aberta(mundo)["opcoes"][0]["id"] == "lago"


def test_a_encosta_deixa_o_chefe_mais_forte_e_inteiro_sem_dizer_o_nome():
    """A rota da encosta custa caminho ("a nevasca teve horas a mais para crescer"): antes, ela FERIA o chefe."""
    mundo = _mundo()
    mundo["progressoConclusao"]["matilhaRepelida"] = True
    vida = _chefe(mundo)["vida"]
    linhas = escolhas.registrar(mundo, "Subo pela encosta longa e paro na cabana dos pastores.")
    chefe = _chefe(mundo)
    assert chefe["vida"] == chefe["vidaMax"] > vida
    assert mundo["runasDaEscolha"] == 10
    _sem_spoiler(linhas, "linhas da escolha")


# --------------------------------------------------------------- defeito 3: objetivo e Diário sem spoiler


def test_objetivos_e_diario_antes_da_descoberta_nao_citam_o_chefe_nem_o_destino():
    from app.engine.npcs import mundo_publico

    mundo = _mundo()
    publico = mundo_publico(mundo)
    textos = [ROTEIRO.objective, publico["objetivo"], *[m["resumo"] for m in publico.get("missoes") or []]]
    for marco in publico["marcosConclusao"]:
        if not mundo["progressoConclusao"].get(marco["id"]):
            textos += [marco.get("objetivo"), marco.get("como")]
    for o in objetivos_da_historia(mundo):
        textos += [o["texto"], o["onde"], o["como"]]
    textos += [objetivo_do_marco(MISSAO, k, r) for k, r, _t in ROTEIRO.markers]  # o cartão da missão (prévia)
    textos += [n["titulo"] for n in mapa_da_missao(MISSAO, mundo)["nos"]]
    _sem_spoiler(textos, "objetivos/Diário no começo")
    # Com a trilha andada até a garganta: ainda nada. As marcas no chão é que levam ao altar e ao cervo.
    for chave in ("matilhaRepelida", "travessiaEscolhida", "gargantaVencida"):
        mundo["progressoConclusao"][chave] = True
    _sem_spoiler([t for o in objetivos_da_historia(mundo) for t in (o["texto"], o["onde"], o["como"])], "antes das marcas")


def test_a_cena_das_marcas_revela_o_cervo_e_o_encontro_revela_a_decisao():
    mundo = _mundo()
    progresso = mundo["progressoConclusao"]
    for chave in ("matilhaRepelida", "travessiaEscolhida", "gargantaVencida", "marcasNoChao"):
        progresso[chave] = True
    diario = {o["id"]: o for o in objetivos_da_historia(mundo)}
    assert diario["cervoSuperado"]["texto"] == "Enfrentar ou acalmar o cervo da geada no Altar de Gelo"
    assert diario["cervoSuperado"]["onde"] == "Clareira do Altar de Gelo"
    assert diario["destinoDoInverno"]["texto"] == "O alto da serra, na noite mais longa"
    assert diario["destinoDoInverno"]["onde"] == diario["destinoDoInverno"]["como"] == ""
    progresso["cervoSuperado"] = True
    diario = {o["id"]: o for o in objetivos_da_historia(mundo)}
    assert diario["destinoDoInverno"]["texto"] == "Decidir o que fazer com o Lume de Degelo e com o inverno"
    assert "Lume de Degelo" in diario["destinoDoInverno"]["como"]


def test_objetivo_do_narrador_nao_nomeia_chefe_nem_solucao_antes_da_cena():
    """Cartão 159 (Sol, auditoria 141): o <estado> do narrador trocava o objetivo da tela ("Ativa: ...") por um que
    nomeava o chefe e a solução. O narrador conhece o roteiro inteiro; a troca só vale com o que a cena já mostrou."""
    from app.engine.apresentacao import registrar
    from app.story import apply_patch

    mundo = _mundo()
    original = mundo["objetivo"]
    for spoiler in ("Enfrentar Rimo-Pardo e devolver o Lume de Degelo", "Achar o cervo da geada no Altar de Gelo",
                    "Convencer Gerlo Cardo a subir a serra"):
        assert apply_patch(mundo, {"objetivo": spoiler})["objetivo"] == original, spoiler
    # O que a cena já mostrou pode virar objetivo.
    assert apply_patch(mundo, {"objetivo": "Romper o cerco da matilha na orla do bosque"})["objetivo"].startswith("Romper")
    registrar(mundo, "Gerlo ergue o lampião e acena para você.")
    assert apply_patch(mundo, {"objetivo": "Seguir Gerlo pela trilha da serra"})["objetivo"].startswith("Seguir Gerlo")
    # As marcas no chão revelam o cervo e o altar; o nome dele espera o encontro, o Lume espera o fim da luta.
    for chave in ("matilhaRepelida", "travessiaEscolhida", "gargantaVencida", "marcasNoChao"):
        mundo["progressoConclusao"][chave] = True
    assert apply_patch(mundo, {"objetivo": "Achar o cervo da geada no Altar de Gelo"})["objetivo"].startswith("Achar o cervo")
    assert "Rimo" not in apply_patch(mundo, {"objetivo": "Acalmar Rimo-Pardo"})["objetivo"]
    _chefe(mundo)["ativo"] = True
    assert apply_patch(mundo, {"objetivo": "Acalmar Rimo-Pardo"})["objetivo"] == "Acalmar Rimo-Pardo"
    assert "Lume" not in apply_patch(mundo, {"objetivo": "Devolver o Lume de Degelo"})["objetivo"]
    mundo["progressoConclusao"]["cervoSuperado"] = True
    assert apply_patch(mundo, {"objetivo": "Devolver o Lume de Degelo"})["objetivo"] == "Devolver o Lume de Degelo"


def test_objetivo_do_narrador_no_livro_caixa_nao_entrega_o_ladrao():
    from app.missions import SAL
    from app.story import apply_patch

    mundo = initial_world(_heroi(), SAL)
    original = mundo["objetivo"]
    for spoiler in ("Tomar o livro-caixa do contrabandista no armazém", "Fazer Tico contar o que viu no cofre"):
        assert apply_patch(mundo, {"objetivo": spoiler})["objetivo"] == original, spoiler
    assert apply_patch(mundo, {"objetivo": "Seguir os grãos de sal até o cais"})["objetivo"] == "Seguir os grãos de sal até o cais"


# --------------------------------------------------------------- ponta a ponta: a Longa Geada pela API


def _acao_do_jogador(messages):
    texto = messages[-1].get("content") or ""
    return texto.rsplit("AÇÃO", 1)[-1].lower() if "AÇÃO" in texto else texto.lower()


class NarradorRoteirizado(FakeGateway):
    """Classifica cada ação pela primeira chave que casar em ``passos``: (chave, teste ou None, estado, cena)."""

    def __init__(self, passos):
        super().__init__()
        self.passos = passos

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        acao = _acao_do_jogador(messages)
        teste, estado, cena = next(((t, e, c) for chave, t, e, c in self.passos if chave in acao),
                                   (None, {}, "A neve cai sobre a serra."))
        teste = {**(teste or SEM_TESTE)}
        if expect == "json":
            com = teste["tipo"] != "nenhum"
            yield Piece(text=json.dumps({
                "intencao": "agir", "teste": teste, "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                "ganchos": {"sucesso": "", "falha": ""},
                "narrativa": {"cena": "" if com else cena, "sucesso": cena if com else "", "falha": cena if com else ""},
                "estado": {"beat": cena, **estado}}, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\n{cena}\n</narrativa>\n<estado>\n{json.dumps({'beat': cena, **estado}, ensure_ascii=False)}\n</estado>",
                    model="fake")


# O narrador do pior caso: marca a travessia sem teste (o motor recusa; quem cumpre é a escolha) e a decisão final
# como o prompt manda.
PASSOS = [
    ("matilha", _p("atletismo", "forca"), {"marcos": {"matilhaRepelida": True}}, "Os lobos brancos recuam para a bruma."),
    ("lago", None, {"marcos": {"travessiaEscolhida": True}}, "O gelo do lago estala sob as botas."),
    ("ponte de gelo com", _p("acrobacia", "agilidade"), {"marcos": {"gargantaVencida": True}}, "A ponte de gelo range."),
    ("botas", _p("percepcao", "percepcao"), {}, "As botas do lenhador brilham de gelo azul."),
    ("pegadas", _p("sobrevivencia", "percepcao"), {}, "As pegadas sobem e descem a trilha."),
    ("ataco", None, {}, "O cervo baixa a galhada."),
    ("devolvo", None, {"marcos": {"destinoDoInverno": "devolveu o lume"}}, "A brasa volta às pedras."),
]


@pytest.fixture
def d20_em_15(monkeypatch):
    """Todo d20 sai 15 (passa as CDs da missão, 12 e 13, sem crítico) e os outros dados saem no máximo: a semente é
    da saga (uuid), e sem isso a luta com o chefe variava de jogo para jogo."""
    original = rng._Gerador.randint

    def quinze(self, a, b):
        original(self, a, b)
        valor = 15 if (a, b) == (1, 20) else b
        registro = rng._REGISTRO.get()
        if registro:
            registro[-1]["valor"] = valor
        return valor

    monkeypatch.setattr(rng._Gerador, "randint", quinze)


@pytest.mark.asyncio
@pytest.mark.parametrize("retomar", [False, True])
async def test_a_longa_geada_joga_ate_as_recompensas(tmp_path, d20_em_15, retomar):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(PASSOS)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "bambu_local", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Luna Bambu", "origem": "Porto", "arquetipo": "Errante", "conceito": "batedora da serra",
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

        def intacto(mundo):
            chefe = next(e for e in mundo["inimigos"] if e.get("final"))
            assert chefe["vida"] == chefe["vidaMax"] and not chefe.get("ativo"), chefe

        # Abertura: na casa das candeias, sem escolha da travessia e com o chefe longe e inteiro.
        mundo = await agir({"abertura": True})
        assert mundo["local"] == "Casa das candeias" and not any(mundo["progressoConclusao"].values())
        assert not mundo.get("escolhaAberta")
        _sem_spoiler(mundo.get("ultimaLinhas") or [], "linhas da abertura")
        intacto(mundo)

        mundo = await agir(seguir(mundo))
        assert mundo["local"] == "Orla do bosque na bruma" and not mundo.get("escolhaAberta")
        mundo = await agir("Enfrento a matilha, brandindo o lampião para romper o cerco.")
        assert mundo["progressoConclusao"]["matilhaRepelida"] is True
        intacto(mundo)

        # O campo de neve: chegar não cumpre a travessia; a escolha aparece ali e é ela que cumpre o marco.
        mundo = await agir(seguir(mundo))
        assert mundo["local"] == "Campo de neve funda" and mundo["progressoConclusao"]["travessiaEscolhida"] is False
        assert mundo["escolhaAberta"]["opcoes"][0]["id"] == "lago"
        mundo = await agir("Cruzo o lago gelado pelo meio, testando o gelo.")
        assert mundo["progressoConclusao"]["travessiaEscolhida"] is True and not mundo.get("escolhaAberta")
        intacto(mundo)

        mundo = await agir(seguir(mundo))
        assert mundo["local"] == "Ponte de gelo da Garganta Branca"
        mundo = await agir("Atravesso a ponte de gelo com cuidado, segurando as cordas.")
        assert mundo["progressoConclusao"]["gargantaVencida"] is True
        mundo = await agir("Observo as botas de Gerlo.")
        mundo = await agir("Examino as pegadas na neve depois da garganta.")
        assert mundo["progressoConclusao"]["marcasNoChao"] is True
        intacto(mundo)

        # O encontro: só agora o chefe entra, no lugar dele.
        mundo = await agir(seguir(mundo))
        assert mundo["local"] == "Clareira do Altar de Gelo"
        intacto(mundo)
        for _ in range(6):
            if mundo["progressoConclusao"]["cervoSuperado"]:
                break
            mundo = await agir("Ataco Rimo-Pardo com a espada.")
        assert mundo["progressoConclusao"]["cervoSuperado"] is True

        if retomar:
            salvo = await client.get(f"/api/sagas/{saga['id']}", headers=h)
            assert salvo.status_code == 200
            mundo = salvo.json()["mundo"]
            assert sum(map(bool, mundo["progressoConclusao"].values())) == 5
            assert not mundo.get("xpPago")

        # A decisão final conclui e paga, na primeira tentativa.
        mundo = await agir("Devolvo o Lume de Degelo ao altar.")
        assert mundo["objetivoStatus"] == "concluida" and mundo["xpPago"] is True
        assert sum(map(bool, mundo["progressoConclusao"].values())) == 6
        assert mundo["progressoConclusao"]["destinoDoInverno"] == "Devolvo o Lume de Degelo ao altar."
        assert any("Runas" in str(linha) for linha in mundo.get("ganhosDaConclusao") or [])
        assert "Lanterna de Brasa Fria" in json.dumps(mundo.get("ganhosDaConclusao"), ensure_ascii=False)
    app.state.store.close()


# --------------------------------------------------------------- cartão 159: o banner antes de jogar (Sol, auditoria 141)
# "Abrir a Longa Geada" mostrava a pintura do cervo luminoso no lago: a criatura da revelação ao lado do cartão. A régua
# é a do Krampus (PINTURAS_GUARDADAS): a pintura fica registrada, mas antes da revelação o cartão mostra a gravura da vila.


def test_banner_da_geada_antes_de_jogar_nao_mostra_o_cervo():
    from app.banners import IMAGENS, PINTURAS_GUARDADAS, banner

    assert MISSAO in IMAGENS and MISSAO in PINTURAS_GUARDADAS  # o arquivo segue no repositório
    antes = banner(MISSAO, ROTEIRO.title, ROTEIRO.place, ROTEIRO.objective)
    assert "imagem" not in antes and "versao" not in antes
    assert antes["cena"] == "cidade" and antes["motivos"] == ["chama", "lua"]  # as velas na noite mais longa
    # Depois da revelação (quem concluiu a missão), a pintura aprovada volta ao cartão.
    depois = banner(MISSAO, ROTEIRO.title, ROTEIRO.place, ROTEIRO.objective, revelado=True)
    assert depois["imagem"].endswith(IMAGENS[MISSAO]) and depois["versao"]
    # O Krampus segue na mesma régua: revelado só pela mesma porta.
    assert "imagem" not in banner("grupo-krampus") and banner("grupo-krampus", revelado=True).get("imagem")


@pytest.mark.asyncio
async def test_catalogo_mostra_o_cervo_no_cartao_liberado_antes_e_depois_da_conclusao(tmp_path):
    from app.progressao import marcar_conclusao

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        anonimo = {m["id"]: m for m in (await client.get("/api/missoes")).json()["missoes"]}
        assert "imagem" not in anonimo[MISSAO]["banner"]
        token = (await client.post("/api/cadastro", json={"usuario": "geada_banner", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = {"nome": "Sol", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]

        async def cartao():
            missoes = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
            return next(m for m in missoes if m["id"] == MISSAO)

        assert (await cartao())["banner"]["imagem"].endswith(MISSAO + ".webp")
        uid = store._db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()[0]
        heroi = store.get_character(uid, pid)
        heroi.sheet = marcar_conclusao(heroi.sheet or {}, MISSAO)
        store.update_character_sheet(heroi)
        assert (await cartao())["banner"]["imagem"].startswith("/static/art/banners/")
    store.close()
