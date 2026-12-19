"""Fase 1: as duas sagas novas jogadas de ponta a ponta pela API, ato por ato, com o narrador falso.

O narrador é roteirizado: devolve um teste de perícia e o marco narrativo da vez. Quem decide o resto é o
motor (inimigo superado por teste social, decisão final pelas palavras do jogador, marcas da campanha,
o que um ato leva ao próximo). Os dados saem todos 20, para não depender da sorte.
"""

import json

import httpx
import pytest

from app.config import Settings
from app.engine import rng
from app.factory import create_app
from app.llm import FakeGateway, Piece
from app import mapas
from app.sagas import SAGAS

SEM_TESTE = {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}


def _pericia(pericia, atributo):
    return {"tipo": "pericia", "atributo": atributo, "pericia": pericia, "dificuldade": "facil", "vantagem": "nenhuma"}


def _passo(teste=None, estado=None, cena="A cena segue."):
    return {"teste": teste or SEM_TESTE, "estado": {"beat": cena, **(estado or {})}, "cena": cena}


class NarradorRoteirizado(FakeGateway):
    """roteiro: trecho da ação do jogador -> passo. Sem trecho conhecido (ou na abertura), um passo neutro."""

    roteiro: dict = {}

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        self.calls.append((route, messages))
        texto = (messages[-1].get("content") or "").lower()
        passo = next((p for chave, p in self.roteiro.items() if chave in texto), _passo())
        if expect == "json":
            com_teste = passo["teste"]["tipo"] != "nenhum"
            yield Piece(text=json.dumps({
                "intencao": "agir", "teste": passo["teste"],
                "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                "ganchos": {"sucesso": "", "falha": ""},
                "narrativa": {"cena": "" if com_teste else passo["cena"],
                              "sucesso": passo["cena"] if com_teste else "", "falha": passo["cena"] if com_teste else ""},
                "estado": passo["estado"],
            }, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\n{passo['cena']}\n</narrativa>\n<estado>\n{json.dumps(passo['estado'], ensure_ascii=False)}\n</estado>",
                    model="fake")


@pytest.fixture
def dados_no_maximo(monkeypatch):
    original = rng._Gerador.randint

    def maximo(self, a, b):
        original(self, a, b)
        registro = rng._REGISTRO.get()
        if registro and a == 1:
            registro[-1]["valor"] = int(b)
        return b

    monkeypatch.setattr(rng._Gerador, "randint", maximo)


# Ações fixas de cada ato: uma por marco narrativo e uma para o inimigo final. A decisão vem da rota.
_INVESTIGA = ("investigo com cuidado", "observo de perto")


def _roteiro_do_ato(script) -> dict:
    narrativos = [m[0] for m in script.markers if m[2] == "narrativo"]
    roteiro = {}
    for chave, marco in zip(_INVESTIGA, narrativos):
        roteiro[chave] = _passo(_pericia("investigacao", "intelecto"), {"marcos": {marco: True}})
    # Pistas do NPC com segredo: o motor escolhe a pista pelo método do teste.
    roteiro["examino as pistas"] = _passo(_pericia("investigacao", "intelecto"))
    roteiro["reparo bem"] = _passo(_pericia("percepcao", "percepcao"))
    roteiro["pergunto com jeito"] = _passo(_pericia("persuasao", "essencia"))
    roteiro["olho em volta"] = _passo(_pericia("percepcao", "percepcao"))
    inimigo = next((m[0] for m in script.markers if m[2] == "inimigo"), None)
    if inimigo:
        roteiro["proponho uma trégua"] = _passo(_pericia("persuasao", "essencia"), {"marcos": {inimigo: True}})
    return roteiro


async def _jogar_saga(tmp_path, saga_id, rota, rank=None, campanhas_antes=None):
    """rota: por ato, (ações extras antes da decisão, texto da decisão final). Devolve (campanha, respostas).

    rank: o rank da Guilda posto na ficha (sagas das Fases C4 em diante pedem C, B, A ou S).
    campanhas_antes: campanhas já concluídas pelo personagem (os fios entre sagas)."""
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              trial_turns_per_day=400, narrador_turnos_ia_dia=400))  # a ida a cada marco (item 15) gasta turnos
    narrador = NarradorRoteirizado()
    app.state.narrator.gateway = app.state.gateway = narrador
    respostas = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "ensaio_fase1", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha curiosa",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=h, json=ficha)).json()
        if rank or campanhas_antes:
            store = app.state.store
            salvo = store.get_character(store.user_by_username("ensaio_fase1").id, personagem["id"])
            sheet = dict(salvo.sheet or {})
            if rank:
                sheet["guilda"] = {**(sheet.get("guilda") or {}), "rank": rank}
            if campanhas_antes:
                sheet["campanhas"] = {**(sheet.get("campanhas") or {}), **campanhas_antes}
            salvo.sheet = sheet
            store.update_character_sheet(salvo)
        for ato, (extras, decisao) in zip(SAGAS[saga_id].atos, rota):
            script = ato.script
            narrador.roteiro = _roteiro_do_ato(script)
            r = await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"], "roteiroId": script.id})
            assert r.status_code == 200, (script.id, r.text)
            url = f"/api/sagas/{r.json()['id']}/turnos"

            async def agir(texto, url=url):
                resp = await client.post(url, headers=h, json={"texto": texto})
                assert resp.status_code == 200, (script.id, texto, resp.text)
                return resp.json()

            abertura = (await client.post(url, headers=h, json={"abertura": True})).json()
            respostas[(script.id, "abertura")] = abertura
            narrativos = [m[0] for m in script.markers if m[2] == "narrativo"]
            # A ação mira o passo: olhar geral ("o que há por aqui") não conta como progresso (Observar a cena).
            # Fase 2, item 15: o marco só vem da ação no lugar dele; o herói vai ao ponto do mapa antes de investigar.
            for chave, marco in zip(_INVESTIGA, narrativos):
                ponto = next((p for p in mapas.pontos_da_missao(script.id) if p["id"] == f"obj-{marco}"), None)
                if ponto:
                    narrador.roteiro["vou até"] = _passo(estado={"local": ponto["nome"]})
                    await agir(f"Vou até {ponto['nome']}.")
                await agir(f"Eu {chave} os detalhes do objetivo.")
            # Quem tem segredo é desmascarado pelas pistas (o narrador não marca isso sozinho).
            for ator in script.atores or ():
                marco, tentativas = ator.get("marcoAoIdentificar"), 0
                # Vai ao ponto do mapa onde fica esse objetivo (o NPC está lá).
                ponto = next(p for p in mapas.pontos_da_missao(script.id) if p["id"] == f"obj-{marco}")
                narrador.roteiro["vou até"] = _passo(estado={"local": ponto["nome"]})
                r = await agir(f"Vou até {ponto['nome']}.")
                assert r["mundo"]["local"] == ponto["nome"], (script.id, r["mundo"]["local"])
                jeitos = ("examino as pistas sobre", "reparo bem em", "pergunto com jeito a", "olho em volta de")
                feito = False
                while marco and not feito and tentativas < 8:
                    r = await agir(f"Eu {jeitos[tentativas % 4]} {ator['referencia']}.")
                    feito = bool(r["mundo"]["progressoConclusao"].get(marco))
                    tentativas += 1
                assert not marco or feito, (script.id, ator["id"])
            for texto in extras:
                respostas[(script.id, texto)] = await agir(texto)
            if script.final_enemy:
                # O teste social vale contra o inimigo quando o jogador se dirige a ele pelo nome.
                r = await agir(f"Baixo a arma e proponho uma trégua a {script.final_enemy[1]}.")
                inimigo = next(m[0] for m in script.markers if m[2] == "inimigo")
                assert r["mundo"]["progressoConclusao"][inimigo] is True, (script.id, r["mundo"]["progressoConclusao"])
            final = await agir(decisao)
            respostas[(script.id, "final")] = final
            assert final["mundo"]["objetivoStatus"] == "concluida", (script.id, final["mundo"]["progressoConclusao"])
        campanhas = (await client.get(f"/api/campanhas?personagemId={personagem['id']}", headers=h)).json()
    # A campanha (marcas e contadores) é segredo do servidor: lida direto da ficha.
    store = app.state.store
    ficha_salva = store.get_character(store.user_by_username("ensaio_fase1").id, personagem["id"]).sheet
    app.state.store.close()
    publica = next(s for s in campanhas["sagas"] if s["id"] == saga_id)
    return {**publica, "campanha": (ficha_salva.get("campanhas") or {}).get(saga_id) or {}}, respostas


def _marcas(saga) -> set[str]:
    return set(saga["campanha"].get("marcas") or [])


@pytest.mark.asyncio
async def test_colmeia_de_bronze_de_ponta_a_ponta(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido proteger o aprendiz e guardar o segredo dele."),
        ((), "Decido: entrego o mapa do ninho a Brígida e aos limadores."),
        ((), "Decido fechar a fundição e apagar o forno."),
        ((), "Decido ouvir a herdeira e conversar sobre o encontro."),
        ((), "Decido sabotar a Ordem de Parar e desafinar o carrilhão."),
        ((), "Decido destruir o Mecanismo-Mãe de vez."),
    ]
    saga, respostas = await _jogar_saga(tmp_path, "colmeia-de-bronze", rota)
    marcas = _marcas(saga)
    assert {"aprendiz_protegido", "mapa_com_limadores", "zangao_poupado", "fundicao_fechada", "soldado_poupado",
            "herdeira_ouvida", "guarda_poupado", "ordem_sabotada", "carrilhao_poupado", "mecanismo_destruido",
            "herdeira_poupada"} <= marcas
    assert not marcas & {"zangao_destruido", "herdeira_atacada", "ordem_cumprida"}
    assert all(a["estado"] == "concluido" for a in saga["atos"])
    # Sem dano, o enxame não aprendeu nada: a Pêndula não escala e a negociação fica aberta.
    abertura = respostas[("colmeia-ato-6", "abertura")]["mundo"]
    pendula = next(e for e in abertura["inimigos"] if e["id"] == "pendula_desperta")
    assert pendula["vida"] == 45


@pytest.mark.asyncio
async def test_cidade_sem_retrato_de_ponta_a_ponta(tmp_path, dados_no_maximo):
    rota = [
        ((), "Decido entregar o pigmento adulterado a Sépia e à greve."),
        (("Bebo uma dose da tinta de poder.",), "Decido ajudar o grevista disfarçado a passar."),
        (("Digo em voz alta o meu plano: amanhã vou subir ao ateliê.",),
         "Decido contar a Íris para que servem os ouvidos pintados."),
        ((), "Decido negociar uma trégua na ponte de vidro."),
        ((), "Decido poupar Tancredo em segredo, em troca das lembranças."),
        ((), "Decido quebrar os potes de tinta."),
    ]
    saga, respostas = await _jogar_saga(tmp_path, "cidade-sem-retrato", rota)
    marcas = _marcas(saga)
    assert {"pigmento_com_greve", "grevista_ajudado", "guardiao_poupado", "iris_avisada", "borrao_saciado",
            "tregua_na_ponte", "tancredo_poupado", "retrato_convencido", "potes_quebrados", "ouvinte_convencido"} <= marcas
    contadores = saga["campanha"].get("contadores") or {}
    assert contadores.get("tintaNaPele") == 1
    assert contadores.get("planosOuvidos") == 1
    # A tinta bebida deu vantagem e apagou uma lembrança; o plano dito em Vitrália chegou ao Ouvinte.
    tinta = respostas[("retrato-ato-2", "Bebo uma dose da tinta de poder.")]
    assert tinta["mundo"].get("tintaBebida")
    # O Ouvinte chega ao fim mais forte: +5 pela tinta, +5 pelo plano ouvido.
    abertura = respostas[("retrato-ato-6", "abertura")]["mundo"]
    ouvinte = next(e for e in abertura["inimigos"] if e["id"] == "ouvinte")
    assert ouvinte["vida"] == 55
